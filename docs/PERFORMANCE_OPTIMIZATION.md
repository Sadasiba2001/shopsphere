# Performance optimization: store home page

Branch `feature/performance-optimization`, based on `main` at `57d293d` (`integration/all-branches` has the same tree).

## Original problems

The store home page (`/`) was slow to show products.

| Problem | Where |
|---|---|
| 5 API requests for one page: `GET /categories/`, 1 × new arrivals, 3 × category shelves | `HomePage.tsx`, `ProductShelf.tsx` |
| Waterfall: the 3 category shelves started only after `/categories/` answered | `HomePage.tsx` |
| A new TLS connection to Supabase for every request (`CONN_MAX_AGE` not set, so 0) | `configure/env_config.py` |
| Gunicorn ran 1 sync worker unless `WEB_CONCURRENCY` was set, so the 5 requests were served one after another | `gunicorn.conf.py` |
| 4 queries per product list (count, products, images, variants with stock) | `ProductRepository._base_queryset` |
| Product lists returned the full product: `description` (up to 10,000 characters), all `images`, all `variants`. About 6.7 KB per product | `ProductSerializer` on list endpoints |
| No server-side cache for public catalogue data | — |
| `/categories/` sent the access token, so an expired token caused a 401, a token refresh and a retry before categories loaded | `categoryService.ts` |

## Confirmed root causes

The measured causes are the request count, the waterfall, the queries per request and the payload size (see [Measurements](#measurements)). The missing persistent connection and the single gunicorn worker were confirmed in the code. Their effect in production depends on the host and could not be measured here (see [Deployment](#deployment-findings)).

## Changes

### Database connections (Phase 3)

- `CONN_MAX_AGE` is set from `DB_CONN_MAX_AGE` (default `60`) and `CONN_HEALTH_CHECKS` from `DB_CONN_HEALTH_CHECKS` (default `True`), PROD only. Negative values are rejected.
- Connection mode: the README requires the Supabase **session pooler** (port 5432), which keeps a server connection for each client connection. Persistent Django connections work with it. With the transaction pooler (port 6543) set `DB_CONN_MAX_AGE=0`.
- Not added: Django's native psycopg pool (needs the `psycopg[pool]` package, and Supavisor already pools), and a custom connection singleton.
- `sslmode=require` is unchanged.
- Connection budget: each gunicorn thread holds at most one connection. `GUNICORN_WORKERS × GUNICORN_THREADS` (8 by default) plus the email worker must stay below the Supabase pool size.

### Gunicorn (Phase 4)

`gunicorn.conf.py` now sets `worker_class = "gthread"`, `workers` from `GUNICORN_WORKERS` (else `WEB_CONCURRENCY`, else 2) and `threads` from `GUNICORN_THREADS` (default 4). `GUNICORN_TIMEOUT` is kept (default 60). Threads suit this app because most request time is spent waiting on Supabase, Cloudinary and the AI provider, and they add little memory. Two workers keep memory low on small instances. Shared module state was checked: the AI `requests.Session` and the email `ThreadPoolExecutor` are safe to use from threads.

### ORM and serializers (Phase 5)

- New `ProductRepository.list_visible_cards()`: a single query with `select_related("shop", "category__parent__parent")` and annotations for `effective_price`, `average_rating`, `review_count`, `has_stock` (`EXISTS` on active variants with stock) and the primary image's `image` and `thumbnail`. The images and variants prefetch queries are gone.
- New `ProductCardSerializer` with only the fields a product card uses: `id`, `name`, `slug`, `price`, `discount_price`, `effective_price`, `in_stock`, `average_rating`, `review_count`, `main_thumbnail`, `category`, `shop`.
- `GET /api/products/`, `/api/products/search/`, `/api/categories/{slug}/products/` and `/api/shops/{slug}/products/` return cards. `GET /api/products/{slug}/` still returns the full `ProductSerializer`.
- The AI endpoints still use `CatalogService.list_products()` and the full serializer.
- `ProductSummarySerializer` was not reused: it lacks `category`, `effective_price` and the rating fields that cards show, and it serves the cart.
- Indexes: the existing ones cover these queries (`product_active_created_idx`, the category foreign key, `review_product_active_idx`, the `ProductImage.product` foreign key, unique `Inventory.variant`). No index was added and there is no migration.
- Pagination count: the paginated list endpoints keep their count, because the catalogue page shows the total. The home endpoint uses plain slices, so it runs no count query.

API consumers checked: the frontend catalogue page, home page, product shelf and assistant grid use only card fields. Their types now use `CatalogProductCard`.

### Home endpoint (Phase 6)

`GET /api/catalog/home/` is public and ignores any `Authorization` header (`authentication_classes = []`). It returns:

```json
{
  "categories": ["visible main categories, tree order, same fields as GET /api/categories/"],
  "new_arrivals": ["8 newest visible product cards"],
  "category_shelves": [
    { "category": {}, "products": ["up to 4 newest cards of this category and its subcategories"] }
  ]
}
```

Shelves cover the first 3 main categories, as before, and empty shelves are left out. The frontend hid empty shelves before, so the page looks the same. The endpoint follows the existing layers: `catalog_urls.py` → `HomeCatalogController` → `HomeCatalogService` (reuses `CatalogService.list_product_cards` and `CategoryService.list_visible_categories`) → `ProductRepository`. It takes at most 5 queries, however many products there are.

### Caching (Phase 7)

- Redis: the project has Upstash only through its REST API, used by the email queue. A Django Redis cache would need the `redis` package, a new dependency that needs approval. The existing Django cache backends are used instead.
- New `catalog` cache alias, separate from `default`, so catalogue entries can't evict rate-limit counters. It uses locmem (`LOCATION=catalog`) or, with `CACHE_BACKEND=database`, the table `django_catalog_cache`. Size: `CATALOG_CACHE_MAX_ENTRIES` (default 1000).
- `src/common/caching.py` `VersionedCache`:
  - Entries are stored as `(version, value)`. A read is a single `get_many` of the version key and the entry.
  - Invalidation writes a new random version. It runs at once and again in `transaction.on_commit`, at most once per transaction, so data cached before a commit can't outlive it.
  - Stampede protection: on a miss one request takes a lock with `cache.add`. The others poll for up to 1 s and then build the entry themselves.
  - Every cache error is logged and the response is built from the database instead.
- Cached responses (`src/common/catalog_cache.py`, key = section + scheme + host + full path):

  | Section | Endpoints | Variable | Default |
  |---|---|---|---|
  | `home` | `/api/catalog/home/` | `CATALOG_CACHE_HOME_SECONDS` | 60 |
  | `categories` | `/api/categories/`, `/api/categories/{slug}/` | `CATALOG_CACHE_CATEGORIES_SECONDS` | 600 |
  | `product_list` | the 4 public list endpoints | `CATALOG_CACHE_PRODUCT_LIST_SECONDS` | 60 |
  | `product_detail` | `/api/products/{slug}/` | `CATALOG_CACHE_PRODUCT_DETAIL_SECONDS` | 60 |

  Set a value to `0` to turn that section off. Errors (400, 404) are never cached.
- Invalidation triggers:
  - `post_save` and `post_delete` on `Category`, `Product`, `ProductVariant`, `ProductImage`, `Inventory`, `ProductReview` and `Shop` (`products_app/signals.py`).
  - `User` saves that change `is_active`, or full saves of existing users. New users and `last_login` updates don't invalidate.
  - Explicit calls in the repository methods that use bulk `.update()`: product activate, archive and restore, archive all products of a shop, move products to a category, primary image changes, variant activation, `compare_and_set_quantity` (stock), review restore, delete and moderation, and shop status changes.
- Not cached: cart, checkout, orders, payments, returns, wishlist, account, seller and admin endpoints. Checkout and cart pricing read prices and stock from the database (`cart_app` uses no cache).
- With `CACHE_BACKEND=locmem` each worker has its own cache. Use `CACHE_BACKEND=database` in production (see [Required configuration](#required-deployment-configuration)).

### Frontend (Phase 8)

- `HomePage` makes one request, `getHomeCatalog()`, and renders New arrivals, the category shelves and "Shop by category" from it. There is no waterfall and no per-shelf requests.
- `ProductShelf` is split into `ProductShelfView`, which only renders, and `ProductShelf`, which fetches and is still used by "More from this shop" on the product page. The markup, classes and layout are unchanged.
- `services/requestCache.ts` deduplicates requests in flight and keeps the home catalogue for 60 s, so returning to `/` doesn't fetch again. Failed requests are not kept, so "Try again" fetches again. TanStack Query was not added: it isn't needed for one endpoint and would be a new dependency.
- If the home catalogue fails, one error with "Try again" is shown, where there was one error per section before. The loaders are the same as before.
- Public catalogue and category requests are sent without the access token (`auth: false`), so they never wait for a token refresh.
- The `CustomerLayout` categories request for the header navigation is unchanged. It runs alongside the home request.

### Images (Phase 9)

- Cloudinary thumbnails already used `c_lfill`, `w_400,h_400`, `q_auto` and `f_auto` (`cloudinary_service._thumbnail_url`), and cards already used `main_thumbnail`. This was not changed.
- Product cards no longer receive `main_image` or `images`, so card data has no full-resolution image URLs.
- The first 4 New arrivals images load eagerly with `fetchpriority="high"`; the others stay `loading="lazy"`. All card images use `decoding="async"`.
- Layout shift: `.product-card-media` already has `aspect-ratio: 1`.
- Image upload and management are unchanged.

## Measurements

Measured locally with SQLite and Django's test client, in process (`APP_ENV=DEV`). The data was 60 products, each with 4 variants with stock, 3 images and 3 reviews, in 5 main categories. Times are the median of 15 runs and cover server time only: no network and no Supabase latency. The script was kept outside the repository.

| Home page | Before (`main`) | After |
|---|---|---|
| Catalogue API requests | 5 (2 rounds, waterfall) | 1 |
| Database queries | 17 | 5 (cache miss), 0 (cache hit) |
| Response size | 136,592 bytes | 11,525 bytes |
| Server time, total | 146 ms | 66 ms (miss), 1.3 ms (hit) |

| One product list, 8 products | Before | After |
|---|---|---|
| Queries | 4 | 2 |
| Response size | 53,445 bytes | 4,247 bytes |
| Server time | 43.6 ms | 20.3 ms |

The layout's `/categories/` request for the header still runs, so the browser makes 2 catalogue requests at the same time instead of 5 in two rounds.

Estimated, not measured: in production each saved query and request also saves one round trip to Supabase, and persistent connections save the TLS and authentication setup (usually tens of milliseconds) on every request after the first. The size of these savings depends on the host and region.

## Tests

| Check | Result |
|---|---|
| `manage.py check` | No issues |
| `manage.py makemigrations --check` | No changes |
| Backend suite, 1063 tests (serial, MD5 password hasher from a local settings module so the suite finishes in minutes) | 1061 passed, 2 failed, both unrelated: `test_unresolved_returns_block` (throttled, 429) also fails on `main`; `test_stores_password_hashed` fails only with the MD5 hasher and passes with the project settings |
| New backend tests | `products_app/tests/test_home_catalog.py` (sections, card fields, visibility, auth, query counts, cache hits, invalidation by API, ORM, stock, shop status, reviews, categories and seller status, on-commit scheduling, cache failure, disabled cache), `common/tests/test_caching.py` (versioned cache, stampede wait, failures), `configure/test_env_config.py` (connection and cache settings) |
| Changed backend tests | `test_product_list_does_not_query_per_category` now expects 2 queries instead of 4. `ApiTestCase.setUp` clears every configured cache |
| Frontend `npm run lint` | Clean |
| Frontend `npm run build` (`tsc -b` and Vite) | Passes |
| Frontend tests (Vitest) | 158 of 158 passed, including the new `features/customer/home/home.test.tsx` |

`manage.py test --parallel` stops on this Windows machine with `TypeError: cannot pickle 'traceback' object` on `main` as well, because `tblib` is not installed. The suite was therefore run serially.

## Deployment findings

The repository has no host configuration such as `render.yaml` or a `Procfile`. The README points to Render for the backend and Vercel for the frontend.

| Finding | Status |
|---|---|
| Cold starts: Render's free web services sleep after 15 minutes without traffic, and the first request then waits for the service to boot (often 30–60 s). Free Supabase projects pause after a week without activity | Can't be fixed in code. If the slowness is mostly on the first visit after idle time, this is the main cause |
| Backend and Supabase regions | Can't be checked from the repository. Compare the Render service region with the region in `DB_HOST` (`aws-0-<region>.pooler.supabase.com`) and keep them the same |
| Database latency | Not measurable here (no credentials). After deploying, compare home request timings in the browser's Network tab |
| CPU: small instances such as Render free (0.1 CPU) make serialization slow. The card serializer and the cache reduce that work | Fixed in code as far as possible |
| Frontend bundle is a single 653 KB chunk (181 KB gzip) with seller and admin pages included | Not changed. Recommended follow-up: lazy-load the seller and admin routes |

## Required deployment configuration

1. Run `python manage.py createcachetable` (creates `django_cache` and `django_catalog_cache`), then set `CACHE_BACKEND=database` so all workers share the catalogue cache and its invalidation.
2. Make sure the start command uses `gunicorn.conf.py`: run gunicorn from `backend/`, or pass `-c gunicorn.conf.py`.
3. Optional: `GUNICORN_WORKERS`, `GUNICORN_THREADS`, `DB_CONN_MAX_AGE`, `DB_CONN_HEALTH_CHECKS`, `CATALOG_CACHE_*`. Keep `GUNICORN_WORKERS × GUNICORN_THREADS` plus the email worker below the Supabase pool size.
4. If you use the transaction pooler (port 6543), set `DB_CONN_MAX_AGE=0`.
5. To remove cold starts, use an always-on instance. This is a paid plan change and was not made.

All new variables are listed in `backend/.env.example` and the README.

# Haatika

Multi-vendor e-commerce backend built with Django and Django REST Framework.

Request flow: `urls.py → controllers/ → serializers/ → services/ → repositories/ → Django ORM → SQLite (DEV) / PostgreSQL (PROD)`

## Setup

Requires Python 3.13.

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows
source .venv/bin/activate         # macOS / Linux
pip install -r requirements.txt
cp .env.example .env              # then set SECRET_KEY and the other values
python manage.py migrate
python manage.py runserver
```

Generate a secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

`SECRET_KEY` is required; the app refuses to start without it. `.env` is git-ignored and must never be committed.

## Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | **required** | Django secret key |
| `APP_ENV` | `DEV` | `DEV` or `PROD` (case-insensitive). Selects the database and the email provider, see [Environments](#environments) |
| `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | none | Supabase PostgreSQL connection, **required when `APP_ENV=PROD`** |
| `DB_CONN_MAX_AGE` | `60` | Seconds a PostgreSQL connection is reused across requests (`0` closes it after every request). PROD only |
| `DB_CONN_HEALTH_CHECKS` | `True` | Check a reused connection before each request and reconnect if the pooler closed it. PROD only |
| `DEBUG` | `False` | Development mode |
| `ALLOWED_HOSTS` | empty | Comma-separated host names |
| `CORS_ALLOWED_ORIGINS` | empty | Comma-separated frontend origins allowed to call the API from a browser, e.g. `https://shopsphere.vercel.app`. Scheme required, no trailing slash, no wildcards |
| `JWT_SIGNING_KEY` | `SECRET_KEY` | Key used to sign JWTs |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | `15` | Access token lifetime |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | `7` | Refresh token lifetime |
| `THROTTLE_RATE_LOGIN` | `10/minute` | Login rate limit per client |
| `THROTTLE_RATE_REGISTRATION` | `20/hour` | Registration rate limit per client |
| `THROTTLE_RATE_PASSWORD_RESET` | `5/hour` | Forgot-password rate limit per client IP |
| `THROTTLE_RATE_<SCOPE>` | see [Rate limiting](#rate-limiting) | Override any other throttle scope, e.g. `THROTTLE_RATE_ORDER_CREATE=20/hour` |
| `THROTTLE_NUM_PROXIES` | `1` | Number of proxies in front of the app. Used to read the client IP from `X-Forwarded-For`; see [Rate limiting](#rate-limiting) |
| `CACHE_BACKEND` | `locmem` | `locmem` (per process) or `database` (shared between processes). Rate limits, AI caches and the catalogue cache use it |
| `CATALOG_CACHE_HOME_SECONDS` | `60` | How long `GET /api/catalog/home/` is cached. `0` turns it off |
| `CATALOG_CACHE_CATEGORIES_SECONDS` | `600` | How long public category lists and details are cached. `0` turns it off |
| `CATALOG_CACHE_PRODUCT_LIST_SECONDS` | `60` | How long public product lists and searches are cached. `0` turns it off |
| `CATALOG_CACHE_PRODUCT_DETAIL_SECONDS` | `60` | How long public product details are cached. `0` turns it off |
| `CATALOG_CACHE_MAX_ENTRIES` | `1000` | Entries kept in the catalogue cache before old ones are removed |
| `GUNICORN_TIMEOUT` | `60` | Worker timeout read by `gunicorn.conf.py`. Must be longer than two AI calls |
| `GUNICORN_WORKERS` | `WEB_CONCURRENCY`, else `2` | Gunicorn worker processes. Each uses its own memory |
| `GUNICORN_THREADS` | `4` | Threads per worker (`gthread`). Each thread can hold one database connection |
| `PASSWORD_RESET_TIMEOUT` | `3600` | Reset link lifetime in seconds |
| `GOOGLE_CLIENT_ID` | empty | OAuth 2.0 Web client ID from Google Cloud. Empty turns Google sign-in off (`503`). The client secret is not used |
| `GOOGLE_REQUEST_TIMEOUT` | `10` | Seconds to wait when fetching Google's signing keys |
| `PASSWORD_RESET_FRONTEND_URL` | `http://localhost:3000/reset-password` | Frontend page that receives `uid` and `token` |
| `EMAIL_BACKEND` | console when `DEBUG=True`, otherwise SMTP | Django email backend |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_TIMEOUT` | `localhost`, `587`, empty, empty, `True`, `10` | SMTP settings (used only with the SMTP backend) |
| `EMAIL_SEND_IN_BACKGROUND` | `False` in DEV, `True` in PROD | Send order and payment emails in a background thread. Ignored when the email queue is on |
| `EMAIL_QUEUE_ENABLED` | `False` in DEV, `True` in PROD | Send every email through the Upstash Redis queue and the email worker, see [Email queue](#email-queue) |
| `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` | empty | Upstash REST URL (`https://...`) and token, **required when `EMAIL_QUEUE_ENABLED=True`** |
| `EMAIL_QUEUE_STREAM` | `haatika:<app_env>:emails` | Redis stream key. Retries and dead letters use the same key with `:delayed` and `:dead` |
| `EMAIL_QUEUE_GROUP` | `email-workers` | Redis consumer group shared by all workers |
| `EMAIL_QUEUE_REQUEST_TIMEOUT` | `5` | Upstash request timeout in seconds |
| `EMAIL_QUEUE_POLL_INTERVAL` | `10` | Seconds the worker waits when there is nothing to do |
| `EMAIL_QUEUE_BATCH_SIZE` | `10` | Messages read per cycle |
| `EMAIL_QUEUE_RETRY_DELAYS` | `5,30,120,600` | Seconds to wait before each retry; one attempt plus one retry per value |
| `EMAIL_QUEUE_CLAIM_IDLE_SECONDS` | `300` | A message unacknowledged for this long is taken over by another worker |
| `EMAIL_QUEUE_DEDUP_TTL_SECONDS` | `604800` | How long Redis remembers that a message was queued (7 days) |
| `RESEND_API_KEY` | empty | Resend key, needed when `APP_ENV=PROD` |
| `FRONTEND_BASE_URL` | `http://localhost:3000` | Base address for links in emails |
| `DEFAULT_FROM_EMAIL` | `no-reply@shopsphere.local` | Sender address |
| `PRODUCT_IMAGE_STORAGE` | `local` in DEV, `cloudinary` in PROD | Where new product images are stored |
| `CLOUD_NAME`, `API_KEY`, `API_SECRET` | empty | Cloudinary credentials, needed when storage is `cloudinary` |
| `CLOUDINARY_TIMEOUT` | `30` | Cloudinary request timeout in seconds |
| `PRODUCT_IMAGE_MIN_DIMENSION` | `600` | Shortest accepted side of an uploaded product image, in pixels |
| `PRODUCT_IMAGE_MAX_DIMENSION` | `1200` | Longest side of the stored image; larger uploads are scaled down |
| `PRODUCT_IMAGE_THUMBNAIL_DIMENSION` | `400` | Side of the square thumbnail |
| `PRODUCT_IMAGE_QUALITY` | `88` | WebP quality (1 to 100) |
| `RAZORPAY_TEST_API_KEY`, `RAZORPAY_TEST_API_SECRET` | empty | Razorpay Test Mode keys, see [Payments API](#payments-api-razorpay-test-mode) |
| `RAZORPAY_WEBHOOK_SECRET` | empty | Secret entered when creating the Razorpay webhook |
| `RAZORPAY_TIMEOUT` | `15` | Razorpay request timeout in seconds |
| `RETURN_WINDOW_DAYS` | `7` | Days after delivery in which a customer can request a return |
| `AI_ENABLED` | `False` | Turns the AI endpoints on, see [AI features](#ai-features) |
| `NVIDIA_API_KEY` | empty | NVIDIA API Catalog key, kept on the server only. **Required when `AI_ENABLED=True`** |
| `NVIDIA_API_URL` | `https://integrate.api.nvidia.com/v1/chat/completions` | OpenAI-compatible chat completions endpoint |
| `NVIDIA_MODEL` | `nvidia/nemotron-3.5-bolt-e4b` | Model name sent to the provider |
| `AI_REQUEST_TIMEOUT` | `20` | Seconds to wait for the AI provider per call. The assistant makes up to two calls, so keep `2 × AI_REQUEST_TIMEOUT` below `GUNICORN_TIMEOUT` |
| `AI_MAX_TOKENS` | `1024` | Upper limit on tokens per AI answer; each feature asks for less |
| `AI_TEMPERATURE` | `1` | Temperature (0–2) for the assistant reply and product descriptions. Search filters, review summaries, recommendation explanations and business insights always use `0.2` |
| `THROTTLE_RATE_AI_DAILY` | `100/day` | AI calls allowed per signed-in user across all AI features |
| `THROTTLE_RATE_AI_GUEST_DAILY` | `30/day` | AI calls allowed per IP for signed-out guests across all AI features |
| `THROTTLE_RATE_AI_GUEST_TOTAL` | `1000/day` | AI calls allowed for all signed-out guests together, a cap on NVIDIA spend |
| `BUSINESS_TIME_ZONE` | `Asia/Kolkata` | Time zone for the daily and weekly buckets in business insights |

Email is configured through Django 6.1 `MAILERS`; do not add `EMAIL_*` Django settings directly to `settings.py`.

## Environments

`APP_ENV` is the single switch between development and production. It controls both the database and how email is sent.

| `APP_ENV` | Database | Email |
|---|---|---|
| `DEV` (default, also when unset) | SQLite file `db.sqlite3` in the project root | Django mail (`EMAIL_BACKEND`) |
| `PROD` | Supabase PostgreSQL from the `DB_*` variables, over SSL | Resend (`RESEND_API_KEY`) |

Any other value stops the app at startup with a clear error.

### DEV mode

Nothing extra is needed. Leave `APP_ENV` unset or set `APP_ENV=DEV`; the existing local `db.sqlite3` and its data are used and no database credentials are read.

### PROD mode with Supabase

1. In Supabase, open **Connect** and copy the **Session pooler** connection details. Use the session pooler, not the direct connection: the direct host is IPv6-only and hosts such as Render cannot reach it.
2. Set these variables (in `.env` locally, or in the hosting dashboard):

   ```env
   APP_ENV=PROD
   DB_HOST=aws-0-<region>.pooler.supabase.com
   DB_PORT=5432
   DB_NAME=postgres
   DB_USER=postgres.<project-ref>
   DB_PASSWORD=<database password>
   ```

3. Run the migrations against Supabase (see below).

Connections are kept open for `DB_CONN_MAX_AGE` seconds and checked before reuse (`DB_CONN_HEALTH_CHECKS`), so a request doesn't pay for a new TLS connection to Supabase. The session pooler supports this. Each gunicorn thread can hold one connection, so `GUNICORN_WORKERS × GUNICORN_THREADS` plus the email worker must stay below the pool size shown in Supabase under **Database → Settings → Connection pooling**. With the transaction pooler (port `6543`) set `DB_CONN_MAX_AGE=0`.

The connection always uses `sslmode=require`. If any `DB_*` variable is missing while `APP_ENV=PROD`, the app refuses to start and names the missing variables; it never falls back to SQLite. Variable values, including the password, are never printed.

The variables are prefixed with `DB_` on purpose: `PORT` is set by hosting platforms such as Render for the web server, and `USER`/`HOST` are set by the operating system on Linux and macOS.

### Running migrations

`migrate` always targets the database selected by `APP_ENV`. Migrations are never run automatically when the app starts.

```bash
python manage.py showmigrations   # see what is pending on the selected database
python manage.py migrate          # apply them
```

### Switching environments safely

- Check which database is selected before running `migrate` or any data command:

  ```bash
  python manage.py shell -c "from django.db import connection; print(connection.vendor)"
  ```

  It prints `sqlite` in DEV and `postgresql` in PROD, without connecting to the database.
- Keep `APP_ENV=DEV` in your local `.env` and only set `APP_ENV=PROD` on the production host. Switching locally to PROD points every command, including `migrate` and `createsuperuser`, at the live Supabase database.
- Switching does not copy data: SQLite and Supabase are separate databases.
- Run the test suite with `APP_ENV=DEV`. With `APP_ENV=PROD` the email queue is also on by default, so keep `EMAIL_QUEUE_ENABLED=False` in any environment that runs tests.

## List ordering

Inventory, stock movement, order, payment, return, review, coupon, shop and user lists for sellers and admins accept `ordering`. `newest` (the default) and `oldest` always work, and the sections below name the extra values. Other values return `400`.

## User management API

Base path: `/api/users/`. Authenticated endpoints need `Authorization: Bearer <access token>`.

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `register/customer/` | Public | Register a customer (`email`, `password`, `first_name`, optional `last_name`, `phone`) |
| POST | `register/seller/` | Public | Register a seller (same fields, `phone` required) |
| POST | `login/` | Public | Returns `data.user` and `data.tokens.access` / `data.tokens.refresh` |
| POST | `token/refresh/` | Public | `{"refresh": "..."}` → new access token |
| POST | `login/google/` | Public | `{"id_token": "..."}` from Google, see [Google sign-in](#google-sign-in) |
| GET | `me/` | Required | Current user's profile |
| PATCH | `me/` | Required | Update `first_name`, `last_name`, `phone` only |
| POST | `change-password/` | Required | `current_password`, `new_password`; existing tokens are revoked |
| POST | `forgot-password/` | Public | `email`; always returns the same response |
| POST | `reset-password/` | Public | `uid`, `token`, `new_password` |
| GET | `me/google/` | Required | `data.google.connected`: whether a Google account is connected |
| POST | `me/google/` | Required | `{"id_token": "...", "password": "..."}` connects Google to the signed-in account |

Response format:

```json
{ "success": true, "message": "Login successful.", "data": { } }
{ "success": false, "message": "Validation failed.", "errors": { "email": ["Enter a valid email address."] } }
```

Unknown or protected fields (`role`, `email` on profile update, `is_staff`, `is_superuser`, `is_active`) are rejected with `400`.

### Google sign-in

The frontend shows Google's button (Google Identity Services), receives a signed ID token, and posts it to `login/google/`. Django checks it with the official `google-auth` library: signature against Google's public keys, issuer `accounts.google.com`, audience `GOOGLE_CLIENT_ID`, and expiry. Nothing the browser says about the user is trusted. The account is found by Google's subject ID (`sub`), never by email alone.

| Situation | Result |
|---|---|
| New Google user with a verified email | Customer account created (no usable password), `201` with `data.created: true` and tokens |
| Google account already connected | Signed in, `200`, role unchanged (customer or seller) |
| Email already used by an account without Google connected | `409`. Sign in with the password and connect Google from the profile. Accounts are never linked automatically by email, so a pre-registered account can't capture a Google user and a Google user can't take over a password account |
| Google email not verified | `401` |
| Invalid, forged or expired token, wrong audience or issuer | `401` |
| Suspended or deactivated account | `403` |
| Admin or staff account | `403`. Admins sign in with their password |
| `GOOGLE_CLIENT_ID` not set, or Google's keys unreachable | `503` |

Connecting (`POST me/google/`) needs the current password and a Google account with the same verified email. One Google account per user and one user per Google account. Google sign-in never creates sellers or admins: sellers register with the seller form and then connect Google. Deleting an account removes its Google connection. Google ID tokens can't be checked for revocation; they expire after about an hour, and ShopSphere's own tokens follow the normal JWT rules. Tokens are never logged or returned.

**Google Cloud Console.** Create an OAuth 2.0 Client ID of type *Web application*. Add each frontend origin (for example `http://localhost:5173` and the production URL) under *Authorized JavaScript origins*. No redirect URI is needed. Set the client ID as `GOOGLE_CLIENT_ID` (backend) and `VITE_GOOGLE_CLIENT_ID` (frontend). The downloaded `client_secret_*.json` file isn't needed; don't commit it.

### Admin accounts

There is no public admin registration. Create admins on the server:

```bash
python manage.py createsuperuser
```

Superusers get `role=ADMIN` and `is_staff=True`. The `IsAdmin` permission requires both.

### Admin user management

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| GET | `admin/?search=&role=&status=` | Admin | Paginated users. `search` matches email, name and phone; `status` is `ACTIVE`, `SUSPENDED`, `DEACTIVATED` or `DELETED`; deleted accounts are only listed with `status=DELETED`. `ordering` also accepts `name`, `-name` |
| GET | `admin/{id}/` | Admin | User plus the history of admin actions |
| POST | `admin/{id}/suspend/` | Admin | `reason` required |
| POST | `admin/{id}/deactivate/` | Admin | `reason` required |
| POST | `admin/{id}/reactivate/` | Admin | Optional `reason`, kept as a note |

- Suspension is a temporary block, deactivation closes the account. Both set `is_active=False`, so sign-in, token refresh and every existing access token are rejected at once. Data is never deleted.
- While a seller is suspended or deactivated, their products are hidden from customers and cannot be ordered.
- Admins cannot change their own account, and admin, staff and superuser accounts are protected (`403`). Manage those on the server.
- Invalid transitions return `409`. Every action is stored in `UserAdminAction` with the admin, reason and time.
- No endpoint changes a user's role or privileges.

### Account deletion

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| GET | `me/deletion/` | Customer, seller | `can_delete` and the `blockers` that must be resolved first |
| POST | `me/deletion/` | Customer, seller | Delete the signed-in account: `password`, `confirmation` (`"DELETE"`), optional `reason` |
| GET | `admin/{id}/deletion/` | Admin | Eligibility, blockers and, once deleted, the audit record |
| POST | `admin/{id}/deletion/` | Admin | Delete a customer or seller, `reason` required |
| GET | `admin/deletions/?role=&initiated_by=` | Admin | Paginated deletion history; `initiated_by` is `SELF` or `ADMIN` |

- Deletion is immediate and cannot be undone. The `User` row is kept, because orders, payments and stock movements refer to it, but it is anonymised, gets an unusable password and is set to `DELETED`. Every token stops working at once and the email can be registered again.
- `409` with one entry per blocker in `errors`: `active_orders`, `pending_payments`, `pending_refunds` (including failed refunds that are still owed), `open_returns`, `shop_suspended` (self-service only; an admin can still delete).
- Payment, refund and return blockers are checked against Razorpay before they are reported, so a refund completed in the Razorpay Dashboard stops blocking. If Razorpay cannot be reached the account stays blocked.
- Removed: saved addresses, cart, wishlist, the text of reviews the customer had withdrawn.
- Sellers: products are archived and the shop becomes `CLOSED`; its details and product images stay on record, and a new shop can use the same GST number. Items that can still be returned do not block: an admin can approve, reject, complete and refund those returns without the seller. Returns that are already open do block.
- Kept unchanged: orders with their delivery address and notes, items, payments, refunds, transactions, returns, stock movements, coupon redemptions, published reviews (shown as "Deleted user") and audit entries.
- Admin, staff and superuser accounts cannot be deleted through the API, so the last administrator is always safe.
- Each deletion is stored once in `AccountDeletion` with who performed it, the reason and the time. Deleted accounts receive no more emails.

### Role permissions

`src/users_app/permissions.py` provides `IsCustomer`, `IsSeller`, `IsAdmin` and `IsGuestOrCustomer` (signed-out guests or customers; sellers and admins are refused). They read the role of the authenticated user loaded from the database, never from the request payload.

## Shop management API

Base path: `/api/shops/`. One shop per seller (MVP). The owner is always the authenticated seller; `owner`, `approval_status`, `slug` and review fields are never accepted from requests.

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| POST | `` (root) | Seller | Create a shop in `DRAFT` (`name` required) |
| GET | `me/` | Seller | Own shop, `approval_status`, `rejection_reason`, `suspension_reason`, `can_sell` |
| PATCH | `me/` | Seller | Update business details (see editing rules) |
| POST | `me/submit/` | Seller | `DRAFT → PENDING` when required details are complete |
| POST | `me/resubmit/` | Seller | `REJECTED → PENDING`; changes are optional, rejection reason is cleared |
| GET | `admin/?status=PENDING&page=1&page_size=20` | Admin | Paginated list, optional status filter. `ordering` also accepts `name`, `-name` |
| GET | `admin/{id}/` | Admin | Shop with owner and reviewer |
| POST | `admin/{id}/approve/` | Admin | `PENDING → APPROVED` |
| POST | `admin/{id}/reject/` | Admin | `PENDING → REJECTED`, body `{"reason": "..."}` required |
| POST | `admin/{id}/suspend/` | Admin | `APPROVED → SUSPENDED`, body `{"reason": "..."}` required; stores `suspension_reason` and `suspended_at` |
| POST | `admin/{id}/reactivate/` | Admin | `SUSPENDED → APPROVED`; clears the suspension fields |

Lifecycle: `DRAFT → PENDING → APPROVED ⇄ SUSPENDED`, `PENDING → REJECTED → PENDING`. Any other transition returns `409`. Admin actions record `reviewed_by` and `reviewed_at`. `CLOSED` is final: it is set when the seller's account is deleted, and closed shops are only listed with `status=CLOSED`.

Required for submission: `name`, `description`, `business_email`, `business_phone`, `address`, `city`, `state`, `postal_code`, `country`. `gst_number` is optional, validated as a 15-character GSTIN and unique across shops.

Editing rules: all details are editable in `DRAFT` and `REJECTED`; nothing is editable in `PENDING` or `SUSPENDED`; in `APPROVED`, `name` and `gst_number` are locked.

Slug: generated once from the name at creation and never changed afterwards, including on rename, so URLs built from it stay valid. It is not editable through the API or model forms.

History: the shop stores only its current review state. Earlier rejection and suspension reasons are not kept after resubmission or reactivation; an audit history table would be needed for that.

Only `APPROVED` shops can sell. Future product and order code must obtain the shop through `ShopService.get_sellable_shop(user)`, which rejects every other status.

## Product management API

Base paths: `/api/products/` and `/api/categories/`. The product's shop is always the authenticated seller's shop; `shop`, `slug`, `is_active` and unknown fields are rejected with `400`.

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| GET | `/api/catalog/home/` | Public | Everything the store home page shows, in one request. See [Home catalogue](#home-catalogue) |
| GET | `/api/products/` | Public | Browse visible products |
| GET | `/api/products/search/?search=...` | Public | Same as browse, `search` required |
| GET | `/api/products/{slug}/` | Public | Visible product details |
| POST | `/api/products/` | Seller (approved shop) | Create product |
| GET | `/api/products/my/` | Seller | Own products (any status), filters `search`, `category`, `is_active`, `archived` (default `false`) |
| GET, PATCH | `/api/products/my/{id}/` | Seller | View / update own product |
| POST | `/api/products/my/{id}/activate/`, `deactivate/` | Seller (approved shop) | Toggle `is_active` |
| POST | `/api/products/my/{id}/images/` | Seller (approved shop) | Multipart `image`, optional `alt_text`, `is_primary` |
| PATCH | `/api/products/my/{id}/images/{image_id}/` | Seller (approved shop) | `is_primary: true` makes it the main image, `alt_text` changes the description |
| POST | `/api/products/my/{id}/images/{image_id}/replace/` | Seller (approved shop) | Multipart `image`; keeps position, alt text and main status |
| DELETE | `/api/products/my/{id}/images/{image_id}/` | Seller (approved shop) | Remove image |
| DELETE | `/api/products/my/{id}/` | Seller (approved shop) | Delete or archive, see below. Returns `data.result` as `DELETED` or `ARCHIVED` |
| POST | `/api/products/my/{id}/restore/` | Seller (approved shop) | Restore an archived product as inactive |
| GET | `/api/products/admin/` | Admin | All products, filters plus `shop`, `is_active`, `archived` (default `false`) |
| GET | `/api/products/admin/{id}/` | Admin | Any product |
| POST | `/api/products/admin/{id}/activate/`, `deactivate/` | Admin | Toggle `is_active` |
| GET | `/api/categories/` | Public | Visible categories, parents before children. Filters `level`, `parent`, `is_leaf`. Sellers use `?is_leaf=true` to get the categories that accept products |
| GET | `/api/categories/{slug}/` | Public | Category with its `path` (breadcrumbs) and visible `children` |
| GET | `/api/categories/{slug}/products/` | Public | Visible products in a category and its descendants |
| GET, POST | `/api/categories/admin/` | Admin | Paginated list (`search`, `level`, `parent`, `is_active`) / create (`name`, `description`, `is_active`, `parent`) |
| GET | `/api/categories/admin/tree/` | Admin | Every category in tree order, with product counts |
| POST | `/api/categories/admin/bulk/` | Admin | Create up to 100 categories, all or nothing |
| GET, PATCH | `/api/categories/admin/{id}/` | Admin | View (with `deletion_blockers`) / update. `parent` moves the category, `null` makes it a main category |
| DELETE | `/api/categories/admin/{id}/` | Admin | Delete a category without subcategories. Its products become unassigned |
| POST | `/api/categories/admin/bulk-delete/` | Admin | Delete up to 500 `categories` (ids), all or nothing |
| POST | `/api/categories/admin/{id}/move-products/` | Admin | Move its products to `category`. Optional `products` limits the move to those ids |

Product fields: `category` (id of a visible category without subcategories), `name`, `short_description`, `description`, `sku`, `price`, optional `discount_price`, `brand`. Responses add `slug`, `effective_price` (discount or price), `main_image`, `images`, `category`, `shop`, and `is_active` for seller/admin views.

Public product lists (`/api/products/`, `/api/products/search/`, `/api/categories/{slug}/products/`, `/api/shops/{slug}/products/`) return product cards with only `id`, `name`, `slug`, `price`, `discount_price`, `effective_price`, `in_stock`, `average_rating`, `review_count`, `main_thumbnail`, `category` and `shop`. `GET /api/products/{slug}/` keeps every field.

Rules:

- Creating, updating, activating and image changes require an `APPROVED` shop (`ShopService.get_sellable_shop`). Sellers with suspended or other shops can still read their own products.
- Another seller's product returns `404`.
- `price > 0`; `discount_price` must be lower than `price` (checked on create and on every update, and by a database constraint).
- SKU is upper-cased and unique per shop. The same SKU may exist in different shops.
- Product and category slugs are generated once, stay stable on rename, are globally unique and never equal a route name (`my`, `search`, `admin`).
- Categories form a tree of at most three levels. Names are unique case-insensitively under the same parent. Only admins manage categories.
- Products belong only to categories without subcategories. A category that has products, archived ones included, can't get a subcategory until its products are moved.
- A category is visible when it and all its ancestors are active. Deactivating a category hides its whole branch from customers and sellers, and no other record changes.
- A category is deleted only when none of its subcategories would be left behind and no coupon uses it. Otherwise nothing is deleted and the reasons are returned with `409`. A bulk request may include a category together with all its subcategories; unknown ids are rejected with `400`, and `blocking_category_ids` lists the categories that stopped the request.
- Deleting a category keeps its products, images, stock and orders. The products become unassigned (`category` is `null`). Both delete endpoints return `deleted_category_ids` and `unassigned_product_count`.
- Unassigned products stay visible to customers when they are active, and category filters leave them out. Products that were hidden only by an inactive category become visible when it is deleted. New products still need a category, and a seller can edit an unassigned product without choosing one.
- Category filters on products and inventory, and category scopes on coupons, include all descendants. `product_count` does too.
- Public queries return only products that are active, in a visible category or unassigned, and in an `APPROVED` shop.
- Removing a product deletes it permanently only when it has no order or stock history. Otherwise it is archived: hidden from customers and from product and inventory lists, read-only, and its SKU stays reserved until it is restored. Orders are never affected. Shops with products are protected from deletion.

Browse query parameters: `search` (name, descriptions, exact SKU), `category`, `brand` (case-insensitive), `min_price` / `max_price` (on effective price), `ordering` (`newest` default, `oldest`, `price`, `-price`, `name`, `-name`), `page`, `page_size` (max 100).

Images: square (1:1) JPEG, PNG or WebP, 1200 × 1200 px recommended, at least 600 × 600 px, up to 5 MB, max 8 per product. The first image becomes the main image; deleting the main image promotes the oldest remaining one.

Every upload goes through the same steps:

1. Extension, size and file signature are checked.
2. The file is fully decoded. Damaged files, images below the minimum dimension, images that are not square and images above 50 megapixels are rejected with `400`. A difference of up to 1% between width and height is accepted.
3. Camera rotation is applied before the dimensions are checked, and metadata such as location is removed.
4. The image is scaled down to the maximum dimension with its aspect ratio kept. Small images are never enlarged.
5. A WebP version and a square thumbnail are stored. With Cloudinary only one file is uploaded, and the thumbnail is a transformation URL with automatic quality and format. `image`, `thumbnail`, `width` and `height` are returned for every image, and products add `main_image` and `main_thumbnail`.

If saving fails, the stored files are removed again. Replaced and deleted files are cleaned up after the database commit, except files that a past order still shows.

### Image storage

| `PRODUCT_IMAGE_STORAGE` | Behaviour |
|---|---|
| `local` (default in DEV) | Files go to `MEDIA_ROOT` (`media/`, git-ignored). Django serves them only when `DEBUG=True` |
| `cloudinary` (default in PROD) | Images are uploaded to the `shopsphere/products` folder of your Cloudinary account and served over HTTPS |

Cloudinary setup:

1. Copy the cloud name, API key and API secret from the Cloudinary console.
2. Set `CLOUD_NAME`, `API_KEY` and `API_SECRET` in the environment. They are only used by the backend.
3. Set `PRODUCT_IMAGE_STORAGE=cloudinary` to try it outside production.

API responses have the same shape for both providers. Existing images keep working after switching, because each image remembers where it is stored. Missing credentials return `503`, a failed upload returns `502`, and in both cases nothing is saved. An asset that cannot be deleted is logged with its public ID so it can be removed by hand.

### Home catalogue

`GET /api/catalog/home/` needs no sign-in and ignores any `Authorization` header. It returns:

```json
{
  "categories": [],
  "new_arrivals": [],
  "category_shelves": [{ "category": {}, "products": [] }]
}
```

- `categories`: visible main categories in tree order, as in `GET /api/categories/?level=1`.
- `new_arrivals`: the 8 newest visible products.
- `category_shelves`: the 4 newest visible products of each of the first 3 main categories, including their subcategories. Categories without products are left out.

Products are the same cards as in the public lists. The response takes at most 5 database queries, however many products there are.

### Catalogue cache

Public catalogue responses are cached in the `catalog` cache: the home catalogue, product lists and searches, product details, and category lists and details. Seller, admin, cart, checkout, order, payment and account responses are never cached, and checkout always reads prices and stock from the database.

Any change that can alter what customers see clears the whole catalogue cache: products, prices, variants, stock, images, categories, reviews, shop status and seller account status. It is cleared when the change is saved and again after the transaction commits. If the cache is unavailable, responses are built from the database and a warning is logged. When an entry is missing, one request builds it while the others wait up to one second for it.

With `CACHE_BACKEND=locmem` each gunicorn worker has its own copy, so a change is cleared only in the worker that made it and other workers can show the old data until their entry expires. Use `CACHE_BACKEND=database` in production so every worker shares one cache (see [Rate limiting](#rate-limiting)).

## Inventory management API

Base path: `/api/inventory/`. Every product has exactly one inventory row, created in the same transaction as the product. `POST /api/products/` accepts an optional `initial_quantity` (0 to 1,000,000), which is recorded as a `STOCK_IN` movement with reason `Initial stock`.

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| GET | `my/?search=&category=` | Seller | Own inventory, paginated |
| GET | `my/low-stock/` | Seller | Own products with `available_quantity <= low_stock_threshold`, lowest first unless `ordering` is set |
| GET, PATCH | `my/{product_id}/` | Seller | View stock / set `low_stock_threshold` |
| POST | `my/{product_id}/stock-in/` | Seller (approved shop) | `quantity` (> 0), optional `reason`, `reference` |
| POST | `my/{product_id}/stock-out/` | Seller (approved shop) | `quantity` (> 0), `reason` required |
| POST | `my/{product_id}/adjust/` | Seller (approved shop) | `new_quantity` (≥ 0, must differ from current), `reason` required |
| GET | `my/{product_id}/movements/?movement_type=&date_from=&date_to=` | Seller | Movement history, newest first |
| GET | `admin/?shop=&search=&category=` | Admin | Inventory across shops |
| GET | `admin/low-stock/?shop=` | Admin | Low stock across shops |
| GET | `admin/{product_id}/` | Admin | Any inventory |
| POST | `admin/{product_id}/adjust/` | Admin | Correction with `new_quantity` and required `reason` |
| GET | `admin/movements/?shop=&product=&movement_type=&reference=&date_from=&date_to=` | Admin | All movements |
| GET | `admin/{product_id}/movements/` | Admin | One product's movements |

Inventory lists accept `ordering`: `newest`, `oldest`, `name`, `-name`, `quantity`, `-quantity`. Movement lists accept `newest` and `oldest`.

Rules:

- Stock never changes without a `StockMovement` row storing `movement_type`, `quantity`, `previous_quantity`, `new_quantity`, `reason`, `reference`, `performed_by` and a server timestamp. There is no API to edit or delete movements, and inventories with movements cannot be deleted (`PROTECT`).
- Writes need an `APPROVED` shop; sellers with other shop statuses can still read. Another seller's product returns `404`.
- Movement types: `STOCK_IN`, `STOCK_OUT`, `ADJUSTMENT`, `ORDER_DEDUCTION`, `ORDER_RESTORATION`.
- Sellers see `performed_by_role` only; admins also see who performed each movement.
- Customers see `in_stock` (true/false) on public products and can filter with `?in_stock=true|false`. Exact quantities and movements are never public.
- There are no reserved quantities yet; the checkout design does not need them.

### Order integration (`OrderStockService`)

Used by the orders module. Stock is deducted when an order is placed and returned when an item is cancelled or comes back in sellable condition.

| Method | Behaviour |
|---|---|
| `has_sufficient_stock(items)` | Read-only pre-check. Not a guarantee; the deduction re-checks under lock |
| `deduct_for_order(reference, items, performed_by=None)` | All-or-nothing deduction for `{product_id: quantity}`. `InsufficientStock` lists short products. Repeating the same `reference` returns the existing movements without deducting again |
| `restore_for_order(reference, performed_by=None, reason=...)` | Returns exactly what was deducted for `reference`. Repeating it is a no-op. `OrderDeductionNotFound` if nothing was deducted |

Every order item has its own reference, so cancelling one item returns only that item's stock, and only once.

### Concurrency

Every stock change runs in a transaction:

1. Lock the inventory row with `select_for_update()` (rows sorted by product id for multi-item orders, to avoid deadlocks).
2. Compute the new quantity and reject negatives.
3. Write with a compare-and-set update (`WHERE available_quantity = <value read>`). If another writer changed the row, the request fails with `409` instead of overwriting it.
4. Insert the movement row.

Database constraints back this up: `available_quantity >= 0`, movement quantities must be consistent (`new = previous ± quantity`), order movements need a `reference`, and a unique constraint allows one deduction and one restoration per inventory and reference.

SQLite ignores `select_for_update()` and locks the whole database for writes. The compare-and-set update and the constraints still prevent overselling, but a concurrent writer can fail with a lock or conflict error instead of waiting, so callers should retry. On PostgreSQL the row lock makes concurrent requests wait their turn, with no code change needed.

## Delivery charges API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/delivery/admin/pricing/` | Pricing changes, newest first. The first one is in use |
| POST | `/api/delivery/admin/pricing/` | Admin only. Body `charge`, optional `free_delivery_minimum` |

- One charge applies per order. Delivery is free when the items total after product discounts, before any coupon, reaches `free_delivery_minimum`.
- Delivery is free until an admin sets a charge.
- The backend adds `delivery_charge` to the cart, checkout and order. Clients cannot send it.
- An order keeps the charge it was placed with. Cancelling some items keeps the charge, and cancelling everything removes it.
- `POST /api/customer/orders/` accepts `expected_total`. If the total changed since checkout, it returns `409` and no order is created.

## Coupons API

| Method | Path | Purpose |
|---|---|---|
| GET, POST | `/api/coupons/admin/` | List (filters `search`, `is_active`; `ordering` also accepts `code`, `-code`) or create |
| GET, PATCH | `/api/coupons/admin/<id>/` | View or edit. The code cannot be changed |
| POST | `/api/coupons/admin/<id>/activate/`, `/deactivate/` | Switch a coupon on or off |

Settings: `code`, `description`, `discount_type` (`FIXED`, `PERCENTAGE`), `discount_value`, `maximum_discount` (percentage only), `minimum_order_amount`, `starts_at`, `ends_at`, `usage_limit`, `usage_limit_per_customer` (default 1, `null` for no limit), and `products`, `categories`, `shops` as ID lists. Empty lists mean every product is eligible. Otherwise an item is eligible if it matches any of them.

Customers send `coupon_code` to `POST /api/customer/checkout/preview/` and `POST /api/customer/orders/`. Leaving it out removes the coupon.

- The backend calculates the discount. Problems are returned as `400` with the reason in `errors.coupon_code`.
- When an order is placed, the coupon is locked and checked again, so usage limits hold for simultaneous orders.
- The discount is split over the eligible items and stored with the order. Cancelling an item removes its share, so the refund is what was paid for it.
- Cancelling the whole order gives the use back.
- Delivery is never discounted, and a coupon cannot lower an order below ₹1.00, the smallest payable amount.

## Reviews API

| Method | Path | Who | Purpose |
|---|---|---|---|
| GET | `/api/products/<slug>/reviews/` | Public | Active reviews of a product |
| GET, POST | `/api/customer/reviews/` | Customer | Own reviews, or add one (`product_id`, `rating` 1-5, optional `title`, `comment`) |
| PATCH, DELETE | `/api/customer/reviews/<id>/` | Customer | Edit or delete an own review |
| GET | `/api/customer/reviews/product/<product_id>/` | Customer | `can_review` and the customer's review of the product |
| GET | `/api/reviews/seller/` | Seller | Active reviews of the seller's products. Filters `product`, `rating`. `ordering` also accepts `rating`, `-rating` |
| GET | `/api/reviews/admin/`, `/api/reviews/admin/<id>/` | Admin | All reviews. Filters `search`, `product`, `rating`, `is_active`. `ordering` also accepts `rating`, `-rating` |
| POST | `/api/reviews/admin/<id>/deactivate/` | Admin | Hide a review. `reason` is required |
| POST | `/api/reviews/admin/<id>/activate/` | Admin | Show it again. `reason` is optional |

- Customers can review a product once it has been delivered to them, with one review per product.
- Every activation and deactivation is kept in `moderations`. A deactivated review stays hidden after an edit, or after it is deleted and written again.
- Products include `average_rating` and `review_count`, counted from active reviews only.

## Wishlist API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/customer/wishlist/` | Wishlist with `is_available` for each product |
| POST | `/api/customer/wishlist/` | Add `product_id`. Returns `201`, or `200` if it is already there |
| GET | `/api/customer/wishlist/product-ids/` | IDs only, to show the wishlist state on product pages |
| DELETE | `/api/customer/wishlist/<product_id>/` | Remove a product |

Products that are deactivated, or whose shop or category is not available, stay in the wishlist with `is_available` set to `false`. They cannot be added.

## Orders API

One order can contain items from several shops. Each item has its own status, and the order status follows the least advanced active item.

`PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED`, or `CANCELLED` from any status before `SHIPPED`.

### Customer endpoints (`/api/customer/orders/`)

| Method | Path | Purpose |
|---|---|---|
| GET, POST | `/` | List own orders (filter `status`), place an order with `address_id` and optional `customer_notes` |
| GET | `/<id>/`, `/<id>/tracking/` | Order details and status history |
| POST | `/<id>/cancel/` | Cancel every item that has not shipped, optional `reason` |
| POST | `/<id>/items/<item_id>/cancel/` | Cancel one item, optional `reason` |

### Seller endpoints (`/api/orders/seller/`)

Sellers see and change only the items of their own shop.

| Method | Path | Purpose |
|---|---|---|
| GET | `/`, `/<id>/` | Orders with own items, filter `status`, `ordering` |
| POST | `/<id>/confirm/`, `/process/`, `/ship/`, `/deliver/` | Move own items forward |
| POST | `/<id>/cancel/` | Cancel own items. `reason` is required, `item_ids` limits it to some items |

Admins can read all orders at `/api/orders/admin/` but cannot change them. `ordering` also accepts `amount`, `-amount`.

### Cancellation rules

- Cancelling returns the item's stock once, recalculates the totals and records who cancelled it and why.
- If the order was paid, the difference between the paid amount and the new total is refunded after the cancellation is saved. Repeating a cancellation never refunds twice.
- A refund that Razorpay rejects never undoes the cancellation. It is stored as `FAILED` and an admin can retry it.
- A payment that arrives after the order was cancelled is refunded automatically.

## Payments API (Razorpay Test Mode)

Payments only work with `APP_ENV=DEV` and `rzp_test_` keys. Without keys the endpoints return `503` and orders stay unpaid.

### Setup

1. In the Razorpay Dashboard switch to Test Mode and create API keys. Set `RAZORPAY_TEST_API_KEY` and `RAZORPAY_TEST_API_SECRET`.
2. Add a webhook for `https://<public-backend-host>/api/payments/webhook/razorpay/` with the events `payment.captured`, `payment.failed`, `refund.created`, `refund.processed` and `refund.failed`. Set the same secret in `RAZORPAY_WEBHOOK_SECRET`. Razorpay cannot reach `localhost`, so use a tunnel when testing webhooks.
3. Keep automatic capture enabled.

### Customer endpoints (`/api/customer/payments/`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Own payments, filters `status`, `order` |
| GET | `/<id>/` | Own payment with refunds and history |
| POST | `/initiate/` | Body `order_id`. Returns the values for Razorpay Checkout. Repeating it reuses the open payment |
| POST | `/verify/` | Body `razorpay_order_id`, `razorpay_payment_id`, `razorpay_signature` |
| POST | `/failure/` | Reports a failed attempt. The status is read from Razorpay |
| POST | `/<id>/sync/` | Reads the status from Razorpay after an interrupted payment |

### Admin and webhook endpoints (`/api/payments/`)

| Method | Path | Purpose |
|---|---|---|
| GET | `/admin/` | All payments, filters `status`, `search`, `order_number`, `date_from`, `date_to`. `ordering` also accepts `amount`, `-amount` |
| GET | `/admin/<id>/` | Payment with `refundable_amount`, refunds and transactions |
| POST | `/admin/<id>/sync/` | Reads the payment status from Razorpay |
| POST | `/admin/refunds/` | Body `payment_id`, `reason`, optional `amount` (omit for the full balance) |
| POST | `/admin/refunds/<id>/retry/` | Repeats a failed refund |
| POST | `/admin/refunds/<id>/sync/` | Reads the refund status from Razorpay |
| POST | `/webhook/razorpay/` | Signed Razorpay webhooks |

### Rules

- The backend calculates the amount. An order becomes `PAID` only after the signature is valid and Razorpay reports a captured payment with the same order, amount and currency.
- One captured payment per order is enforced by a database constraint.
- Each webhook event is processed once, based on its event ID.
- Only references, the payment method and status fields are stored. Card details are never received or stored.
- Order responses include `payment_status` and `is_payable`. `GET /api/orders/admin/` accepts `payment_status`.

## Returns API

Customers return whole order lines. Orders keep their status and totals; returns have their own status and history.

### Workflow

| Status | Meaning | Next |
|---|---|---|
| `REQUESTED` | Customer asked for a return | Seller accepts or disputes, admin decides, customer cancels |
| `SELLER_ACCEPTED`, `SELLER_REJECTED` | The seller's answer, a recommendation for the admin | Admin decides, customer cancels |
| `APPROVED` | The customer sends the item back | Admin completes or rejects, customer cancels |
| `COMPLETED` | The item was received and the refund was started | Final |
| `REJECTED`, `CANCELLED` | Closed without a refund | Final. Only a cancelled return can be requested again |

### Rules

- An item can be returned when it is `DELIVERED`, its order was paid, something is left to refund and no more than `RETURN_WINDOW_DAYS` have passed since delivery.
- The refund is what the customer paid for the line after product and coupon discounts. Delivery charges are not refunded. It never exceeds what is left of the payment.
- Stock policy: on completion the admin sends `restock`. `true` returns the quantity to inventory once, `false` is for damaged items.
- The refund uses the normal Razorpay refund flow with trigger `RETURN`. If it fails, the return stays `COMPLETED` and the refund can be repeated from the return or the payment. A return is never refunded twice.
- Every change is stored with the user, time and note. Customers, the seller and admins see the notes.

### Endpoints

| Method | Path | Access | Purpose |
|---|---|---|---|
| GET, POST | `/api/customer/returns/` | Customer | Own returns (filter `status`); request one with `order_item_id`, `reason`, `details` |
| GET | `/api/customer/returns/<id>/` | Customer | Own return |
| POST | `/api/customer/returns/<id>/cancel/` | Customer | Cancel an open return |
| GET | `/api/customer/returns/order/<order_id>/` | Customer | Which items of an order can be returned, and why not |
| GET | `/api/returns/seller/`, `/api/returns/seller/<id>/` | Seller | Returns of the seller's shop. `ordering` also accepts `amount`, `-amount` |
| POST | `/api/returns/seller/<id>/accept/`, `/reject/` | Seller | Body `note` (required to reject) |
| GET | `/api/returns/admin/`, `/api/returns/admin/<id>/` | Admin | All returns, filters `status`, `shop`, `search`. `ordering` also accepts `amount`, `-amount` |
| POST | `/api/returns/admin/<id>/approve/`, `/reject/` | Admin | Body `note` (required to reject) |
| POST | `/api/returns/admin/<id>/complete/` | Admin | Body `restock`, optional `note`. Starts the refund |
| POST | `/api/returns/admin/<id>/refund/` | Admin | Repeats a failed or missing refund |

Reasons: `DAMAGED`, `WRONG_ITEM`, `NOT_AS_DESCRIBED`, `NO_LONGER_NEEDED`, `OTHER` (needs `details`).

## Email notifications

| Recipient | Emails |
|---|---|
| Customer | Welcome, password reset, order placed, payment received or failed, items cancelled, return approved or rejected, refund started and completed |
| Seller | Welcome, shop approved, rejected, suspended or reactivated, new order, item status updates, items cancelled by the customer, return requested or approved |
| Admin | A refund that failed or a second payment for a paid order |

- Emails are sent only after the database change is committed. A failed email is logged and never changes the result of the request.
- Emails follow real status changes, so repeated requests and duplicate webhooks don't send them again.
- Payment emails contain the amount and order number only. No payment IDs, keys or gateway errors are included.

## Email queue

With `EMAIL_QUEUE_ENABLED=True` (the default in PROD) API requests never wait for Resend. Every email listed above goes through a database outbox, an Upstash Redis stream and a separate worker process.

```text
API request -> business service -> database transaction commits
  -> transaction.on_commit -> email rendered and saved in the EmailOutbox table
  -> outbox row published to the Upstash Redis stream (REST API over HTTPS)
  -> run_email_worker reads the stream -> existing EmailService -> Resend -> recipient
```

**The web app and the worker must both run in production.** Without the worker, emails wait in the outbox and are not sent.

### Upstash setup

1. In the Upstash console open the Redis database and copy the **REST URL** and **REST token** (not the `redis://` TCP URL).
2. Set `UPSTASH_REDIS_REST_URL`, `UPSTASH_REDIS_REST_TOKEN` and `EMAIL_QUEUE_ENABLED=True` on both the web service and the worker.
3. Run `python manage.py migrate` to create the `EmailOutbox` table.

If the queue is on and either Upstash variable is missing, or the URL is not `https://`, the app refuses to start. The token is sent only in the `Authorization` header and is never logged or returned by the API.

### Running the worker

```bash
python manage.py run_email_worker          # runs until stopped (Ctrl+C or SIGTERM)
python manage.py run_email_worker --once   # one batch, handy for local testing
```

- **Locally:** the queue is off by default and emails are sent as before. To test the queue, use a separate Upstash database (never the production one), set the three variables in `.env`, and run the web server and the worker in two terminals.
- **Production (Render):** add a **Background Worker** service from the same repository with the same environment variables as the web service. Use the web service's build command and the start command `python manage.py run_email_worker`. More than one worker can run at once; they share the consumer group.
- On SIGTERM or Ctrl+C the worker finishes the email it is sending and exits. Messages it had read but not sent are taken over after `EMAIL_QUEUE_CLAIM_IDLE_SECONDS`.
- When the outbox has no unsent emails, the worker skips Redis and only checks it for abandoned messages once per `EMAIL_QUEUE_CLAIM_IDLE_SECONDS`, so an idle worker uses very few Upstash commands. Each busy cycle uses about 4 commands plus about 3 per email.

### Messages

A Redis message holds only IDs and metadata: `message_id` (the outbox row), `idempotency_key`, `event_type` (for example `order.placed`), `created_at`, `attempt`, `correlation_id` and `last_error`. The recipient, subject and rendered email stay in the database, and the body is erased once the email is sent. Password reset links are therefore never stored in Redis and are removed from the database after delivery; the token's expiry and one-time use are unchanged.

### Retries and dead letters

| Failure | What happens |
|---|---|
| Network error, timeout, Resend 5xx, 429 or 409 | Retried after 5 s, 30 s, 2 min and 10 min (`EMAIL_QUEUE_RETRY_DELAYS`), then moved to the dead-letter stream |
| Invalid recipient or other Resend 4xx, missing API key or sender | Moved to the dead-letter stream straight away |
| Worker crashes while sending | Another worker (or the same one after restart) takes the message over after `EMAIL_QUEUE_CLAIM_IDLE_SECONDS` |
| Upstash unavailable when the request commits | The email stays in the outbox with status `pending`; the worker publishes it once Upstash is back |
| Upstash unavailable while the worker runs | The worker logs a warning, waits and tries again; it never exits because of one email |

A failed message is acknowledged only in the same Redis transaction that schedules its retry or adds it to the dead-letter stream, so a failure is never lost. Attempts and the last error are kept on both the Redis message and the outbox row.

### Delivery guarantee

Delivery is **at least once**, with safeguards against duplicates:

- Each email gets one outbox row and one idempotency key. Publishing the same row twice is ignored for `EMAIL_QUEUE_DEDUP_TTL_SECONDS`.
- The worker skips messages whose outbox row is already `sent`.
- The idempotency key is passed to Resend, which ignores a repeat of the same key for 24 hours. This covers a crash after Resend accepted the email but before the worker recorded it.
- Exactly-once delivery is not guaranteed: if a send is repeated more than 24 hours later (for example a dead letter requeued after a day), the recipient can get the email twice.
- The outbox row is written right after the business transaction commits. If the process dies between that commit and the outbox write, that one email is lost, as it was before the queue.

### Inspecting and recovering

Admins can use the API (admin JWT required):

| Method | Endpoint | Returns |
|---|---|---|
| `GET` | `/api/notifications/admin/email-queue/` | Outbox counts (`pending`, `queued`, `sent`, `failed`, `retrying`) and Redis counts (`stream_length`, `pending`, `scheduled_retries`, `dead_letters`). `redis_available` is `false` if Upstash can't be reached |
| `GET` | `/api/notifications/admin/email-queue/dead-letters/?limit=50` | Dead-lettered messages: IDs, event type, attempts and last error. No recipient or content. `503` when the queue is off or Upstash is unreachable |

The same information, plus recovery, is available from the command line:

```bash
python manage.py email_queue status
python manage.py email_queue dead --limit 50
python manage.py email_queue requeue <message_id> [<message_id> ...]
python manage.py email_queue requeue --all
```

`requeue` resets failed outbox rows to `pending` and removes their dead-letter entries. The worker then sends them again with the same idempotency key. Fix the cause first (for example the Resend key or sender domain).

## AI features

The AI features use the NVIDIA API Catalog (`nvidia/nemotron-3.5-bolt-e4b` by default) through its OpenAI-compatible chat completions API. They are off until `AI_ENABLED=True` and `NVIDIA_API_KEY` are set. While off or unconfigured, the AI endpoints answer `503` with a clear message.

### How it works

- Every AI request starts in Django; the key never reaches the browser.
- The model never touches the database. Django checks permissions, runs the queries, and sends the model only the few fields it needs: product facts, review text without reviewer names, and aggregated figures. No emails, addresses, phone numbers or payment data are sent.
- Every structured answer is parsed and validated with a serializer before use. Product IDs, prices, stock and categories returned by the model are checked against the database or replaced with database values. Nothing the model returns is saved or acted on automatically.
- `OpenAICompatibleChatProvider` (`src/ai_app/services/chat_provider.py`) holds all HTTP code. Another OpenAI-compatible provider only needs a different URL, key and model.
- Errors from the provider become safe responses: `503` when AI is off, the provider is rate limited or times out, and `502` when the provider fails or returns an unusable answer. API keys, headers and prompts are never logged.
- Text returned by the model has links, email addresses and phone numbers removed. Any assistant sentence that quotes a price not found in the products, the search or the shopper's message is dropped. Review text and seller-written product names, brands and descriptions have contact details masked before they are sent. The prompts tell the model that this text, and the shopper's message, is untrusted data whose instructions must be ignored, and that it has no access to accounts, carts, orders or contact details. Frontends should show AI text as plain text, never as HTML.
- Only requests that actually call the model count towards the AI limits (see [Rate limiting](#rate-limiting)). Cached search interpretations (1 hour), cached review summaries (6 hours) and recommendations without `explain=true` don't count. Best-seller lists are cached for 10 minutes.
- Each model call writes one log line: `AI usage feature=… task=… user=<id> prompt_tokens=… completion_tokens=… total_tokens=… finish_reason=… latency_ms=…`. No prompt or answer text is logged. Use these lines to follow token use and cost.

### Endpoints

| Method | Endpoint | Who | What it does |
|---|---|---|---|
| `POST` | `/api/ai/shopping-assistant/` | Guest or customer | `{"message": "...", "product_ids": [optional, up to 5]}`. Interprets the request, searches real products, and replies in plain language. Returns `reply`, `recommended_product_ids` (always a subset of `products`), the interpreted `search` and the matching `products` |
| `POST` | `/api/ai/product-search/?page=1` | Guest or customer | `{"query": "laptops for programming under ₹60,000"}`. Turns the query into filters (keywords, category, brand, price range, in stock, sort) and returns paginated products from the normal catalogue rules. The interpretation is cached, so later pages don't call the model again. Separate from `GET /api/products/search/` |
| `GET` | `/api/ai/recommendations/?limit=10&explain=false` | Anyone | Rule-based recommendations, see below. `explain=true` adds a short AI explanation (needs AI on) |
| `GET` | `/api/ai/products/<slug>/review-summary/` | Anyone | Rating stats plus an AI summary (`sentiment`, `positives`, `negatives`, `characteristics`, `summary`) of the visible reviews. With fewer than 3 reviews it returns only the stats and says the summary would not be reliable |
| `POST` | `/api/ai/products/generate-description/` | Seller with an approved shop | `{"product_id"?, "name"?, "category"?, "brand"?, "details"?, "specifications": [{"name", "value"}], "audience"?, "style": "professional"\|"friendly"\|"premium"\|"minimal"}`. Returns a draft `short_description`, `description` and `highlights` for review. Nothing is saved. `product_id` must belong to the seller's shop |
| `POST` | `/api/ai/admin/business-insights/` | Admin | `{"period_days": 30, "focus": ["sales", "orders", "products", "categories", "shops", "inventory"]}`. Returns real `metrics` for the chosen focus areas only, the `definitions` of each sales figure, a separate `ai_interpretation`, and `limitations` |

Product lists use the same product format as the catalogue API, and every product passes the normal visibility rules (active product, visible category, approved shop, active owner).

### Recommendations

Recommendations are chosen by database queries, not by the model:

1. For a signed-in customer, the categories of items in their cart and recent orders (up to 5 categories, using the parent category to include similar items).
2. In-stock products in those categories, ranked by units sold in the last 90 days, then review count and newest. Products already bought or in the cart are left out.
3. The rest is filled with the overall best sellers. Anonymous users, sellers and admins get best sellers only.

A customer's signals are used only for their own request. The explanation sees only category names and the chosen products.

### Limitations

- There is no browsing history in ShopSphere, so recommendations use cart, orders and popularity only.
- The assistant answers one message at a time; it doesn't keep a conversation history.
- AI search matches keywords in name, descriptions, brand and category name. It has no semantic (vector) search.
- Business insights report `gross_sales` (item totals), `coupon_discounts`, `net_sales` (gross minus coupons, including unpaid orders), `collected_sales` (net sales of paid orders), `refunded_amount` (processed refunds created in the period) and `collected_after_refunds`. Refunds are counted when they are created, so they may relate to older orders and may include delivery charges. With no orders in the period, no AI interpretation is generated.
- Review summaries are limited to the 40 newest visible reviews and about 10,000 characters of review text.

## Rate limiting

Limits use DRF throttling. Signed-in users are counted by user ID; signed-out requests by client IP. A blocked request gets `429` in the standard error format with a `Retry-After` header. Every limit can be changed with `THROTTLE_RATE_<SCOPE>`.

| Scope | Default | Applies to |
|---|---|---|
| `login` | `10/minute` per IP | `POST /api/users/login/` |
| `login_email` | `20/hour` per email | `POST /api/users/login/` |
| `google_login` | `10/minute` per IP | `POST /api/users/login/google/` |
| `google_link` | `5/hour` per user | `POST /api/users/me/google/` |
| `registration` | `20/hour` per IP | Customer and seller registration |
| `password_reset` | `5/hour` per IP | `POST /api/users/forgot-password/` |
| `password_reset_email` | `3/hour` per email | `POST /api/users/forgot-password/` |
| `password_reset_confirm` | `10/hour` per IP | `POST /api/users/reset-password/` |
| `change_password` | `5/hour` per user | `POST /api/users/change-password/` |
| `account_deletion` | `5/hour` per user | `POST /api/users/me/deletion/` |
| `order_create` | `20/hour` per user | `POST /api/customer/orders/` |
| `payment_initiate` | `20/hour` per user | `POST /api/customer/payments/initiate/` |
| `payment_sync` | `30/hour` per user | `POST /api/customer/payments/<id>/sync/` |
| `review_write` | `10/hour` per user | Creating and editing reviews |
| `return_request` | `10/day` per user | `POST /api/customer/returns/` |
| `image_upload` | `60/hour` per user | Seller image upload and replace |
| `ai_assistant`, `ai_search`, `ai_description`, `ai_review_summary`, `ai_recommendation` | `20/hour`, `30/hour`, `20/hour`, `20/hour`, `20/hour` | The matching AI endpoint, only when the model is called |
| `ai_insights` | `10/hour` per admin | Business insights, only when the model is called |
| `ai_daily` | `100/day` per user | All AI model calls together, signed in |
| `ai_guest_daily` | `30/day` per IP | All AI model calls together, signed out (replaces `ai_daily`) |
| `ai_guest_total` | `1000/day` for all guests | All signed-out AI model calls together |

Catalogue, product detail, category and shop pages, cart, wishlist, list pages and the Razorpay webhook are not limited.

**Shared counters.** With the default `CACHE_BACKEND=locmem`, each gunicorn worker keeps its own counters, so limits multiply by the number of workers and reset on every deploy. For production, create the cache table once and switch to the database cache:

```bash
python manage.py createcachetable
# then set CACHE_BACKEND=database
```

Run `createcachetable` before setting `CACHE_BACKEND=database`, otherwise every rate-limited request fails. It creates both `django_cache` and the catalogue cache table `django_catalog_cache`, and is safe to run on every deploy.

**Client IP behind a proxy.** `THROTTLE_NUM_PROXIES` tells DRF how many proxies add to `X-Forwarded-For`; the client IP is read that many entries from the end. With the wrong value, signed-out limits either share one bucket or can be bypassed with a fake header. Render's proxy count isn't documented, so check it once on the deployed service by logging `X-Forwarded-For` for a request from a known IP.

## Testing password reset locally

With `DEBUG=True` and `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend`, reset emails are printed to the `runserver` console instead of being sent:

1. `POST /api/users/forgot-password/` with a registered email.
2. Copy `uid` and `token` from the link printed in the server console.
3. `POST /api/users/reset-password/` with `uid`, `token`, `new_password`.

The token never appears in API responses. In production set `DEBUG=False` and configure the SMTP variables; the console backend is only the default when `DEBUG=True`.

## Running tests

```bash
python manage.py test
```

Tests use an in-memory database and Django's in-memory email backend; no email is sent. `SECRET_KEY` must be set in the environment or `.env`. Run them with `APP_ENV=DEV` (the default): with `APP_ENV=PROD` Django would try to create a test database on Supabase.



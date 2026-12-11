# ShopSphere frontend

React 19, TypeScript, Vite and React Router 7 client for the ShopSphere API, with customer, seller and admin areas.

## Setup

```bash
npm install
npm run dev
```

Start the backend first. In development, `/api` is proxied to `http://127.0.0.1:8000`.

| Variable | Default | Purpose |
|---|---|---|
| `VITE_API_BASE_URL` | `/api` | API base URL used by the browser |
| `VITE_API_PROXY_TARGET` | `http://127.0.0.1:8000` | Backend address for the development proxy |

Every `VITE_*` value ends up in the public bundle, so never put a secret in one.

## Commands

| Command | Purpose |
|---|---|
| `npm run dev` | Development server |
| `npm test` | Run the tests once (Vitest, Testing Library) |
| `npm run test:watch` | Run the tests in watch mode |
| `npm run lint` | ESLint |
| `npm run build` | Type check and production build |

Tests render real routes with `renderApp` and replace the network with `mockApi`, both in `src/test/`.

## Structure

| Path | Contents |
|---|---|
| `src/app/routes` | Route table and role guards |
| `src/layouts` | Customer, seller and admin shells |
| `src/features` | Pages grouped by area (`customer`, `seller`, `admin`, `auth`, `common`) |
| `src/components` | Reusable UI |
| `src/services` | API calls |
| `src/hooks`, `src/utils`, `src/types` | Shared hooks, formatting helpers and API types |

## Customer pages

| Route | Purpose |
|---|---|
| `/products` | Every visible product with search, filters and sorting |
| `/categories/:slug` | Products of a category and everything under it, with breadcrumbs, its subcategories and the same filters |
| `/checkout` | Choose an address, apply or remove a coupon, review the totals and place the order |
| `/my-orders/:orderId/payment` | Pay with Razorpay Checkout, retry a failed payment or check its status |
| `/my-orders/:orderId` | Order details, payments, refunds and tracking. Cancel the order or a single item, and review delivered products |
| `/my-returns`, `/my-returns/:returnId` | Own returns with status, refund and history. Cancel an open return. Returns start from a delivered order |
| `/my-wishlist` | Saved products. Add them to the cart or remove them. Product pages and cards have a wishlist button |
| `/my-reviews` | Edit or delete own reviews |

Razorpay Checkout is loaded from `checkout.razorpay.com` when the customer pays. The Razorpay key comes from the backend, so the frontend needs no payment variables. A payment is shown as paid only after the backend confirms it.

## Seller pages

Seller and admin lists open their filters from an icon button in the page header. The badge shows how many filters are applied. A sort button next to it changes the order, and the first option is the default. Categories are sorted in the browser within each level, the other lists by the backend.

The category field in the product form lists only active categories without subcategories, with their full path. Products whose category was deleted are shown as `Unassigned` and can be edited without choosing a new one.

| Route | Purpose |
|---|---|
| `/seller/shop` | The seller's shop in a table, or an empty state. `Add new shop` opens the registration dialog. Each seller can have one shop |
| `/seller/shop/:shopId` | Shop details and status. Edit, submit or resubmit for approval |
| `/seller/products` | Product list. The status filter includes archived products |
| `/seller/products/:productId` | Edit, activate, delete or archive, restore, and manage images (upload with a square crop, replace, set as main, remove) |
| `/seller/reviews` | Read reviews of own products |
| `/seller/orders/:orderId` | Move own items forward, or cancel some of them with a reason |
| `/seller/returns`, `/seller/returns/:returnId` | Returns for the shop. Accept or dispute a request |

## Admin pages

| Route | Purpose |
|---|---|
| `/admin/categories` | Category tree with search, level and status filters. Create at any level, edit, move, activate, deactivate and delete one or several at once. The selection is kept while searching, filtering and collapsing |
| `/admin/categories/:categoryId` | Category details, subcategories and products. Move its products to another category |
| `/admin/users` | Search and filter users. Deleted accounts are listed only with the `Deleted` filter |
| `/admin/reviews`, `/admin/reviews/:reviewId` | Search reviews, deactivate or activate them, and see the moderation history |
| `/admin/coupons`, `/admin/coupons/new`, `/admin/coupons/:couponId` | Create, edit, activate and deactivate coupons, with dates, limits and eligible items |\n| `/admin/delivery` | Set the delivery charge and the free delivery minimum, with a history of changes |
| `/admin/returns`, `/admin/returns/:returnId` | Approve or reject returns, complete them with a stock choice, repeat a failed refund |
| `/admin/payments` | Search and filter payments |
| `/admin/payments/:paymentId` | Payment details, refunds (full or partial, retry, status check) and transaction history |
| `/admin/users/:userId` | User details, account history, suspend, deactivate and reactivate |


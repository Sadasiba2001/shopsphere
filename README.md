# ShopSphere

Multi-vendor e-commerce backend built with Django and Django REST Framework.

Request flow: `urls.py → controllers/ → serializers/ → services/ → repositories/ → Django ORM → SQLite`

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
| `DEBUG` | `False` | Development mode |
| `ALLOWED_HOSTS` | empty | Comma-separated host names |
| `JWT_SIGNING_KEY` | `SECRET_KEY` | Key used to sign JWTs |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | `15` | Access token lifetime |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | `7` | Refresh token lifetime |
| `THROTTLE_RATE_LOGIN` | `10/minute` | Login rate limit per client |
| `THROTTLE_RATE_REGISTRATION` | `20/hour` | Registration rate limit per client |
| `THROTTLE_RATE_PASSWORD_RESET` | `5/hour` | Forgot/reset password rate limit per client |
| `PASSWORD_RESET_TIMEOUT` | `3600` | Reset link lifetime in seconds |
| `PASSWORD_RESET_FRONTEND_URL` | `http://localhost:3000/reset-password` | Frontend page that receives `uid` and `token` |
| `EMAIL_BACKEND` | console when `DEBUG=True`, otherwise SMTP | Django email backend |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `EMAIL_TIMEOUT` | `localhost`, `587`, empty, empty, `True`, `10` | SMTP settings (used only with the SMTP backend) |
| `DEFAULT_FROM_EMAIL` | `no-reply@shopsphere.local` | Sender address |

Email is configured through Django 6.1 `MAILERS`; do not add `EMAIL_*` Django settings directly to `settings.py`.

## User management API

Base path: `/api/users/`. Authenticated endpoints need `Authorization: Bearer <access token>`.

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| POST | `register/customer/` | Public | Register a customer (`email`, `password`, `first_name`, optional `last_name`, `phone`) |
| POST | `register/seller/` | Public | Register a seller (same fields, `phone` required) |
| POST | `login/` | Public | Returns `data.user` and `data.tokens.access` / `data.tokens.refresh` |
| POST | `token/refresh/` | Public | `{"refresh": "..."}` → new access token |
| GET | `me/` | Required | Current user's profile |
| PATCH | `me/` | Required | Update `first_name`, `last_name`, `phone` only |
| POST | `change-password/` | Required | `current_password`, `new_password`; existing tokens are revoked |
| POST | `forgot-password/` | Public | `email`; always returns the same response |
| POST | `reset-password/` | Public | `uid`, `token`, `new_password` |

Response format:

```json
{ "success": true, "message": "Login successful.", "data": { } }
{ "success": false, "message": "Validation failed.", "errors": { "email": ["Enter a valid email address."] } }
```

Unknown or protected fields (`role`, `email` on profile update, `is_staff`, `is_superuser`, `is_active`) are rejected with `400`.

### Admin accounts

There is no public admin registration. Create admins on the server:

```bash
python manage.py createsuperuser
```

Superusers get `role=ADMIN` and `is_staff=True`. The `IsAdmin` permission requires both.

### Role permissions

`src/users_app/permissions.py` provides `IsCustomer`, `IsSeller` and `IsAdmin`. They read the role of the authenticated user loaded from the database, never from the request payload.

## Shop management API

Base path: `/api/shops/`. One shop per seller (MVP). The owner is always the authenticated seller; `owner`, `approval_status`, `slug` and review fields are never accepted from requests.

| Method | Endpoint | Role | Purpose |
|---|---|---|---|
| POST | `` (root) | Seller | Create a shop in `DRAFT` (`name` required) |
| GET | `me/` | Seller | Own shop, `approval_status`, `rejection_reason`, `suspension_reason`, `can_sell` |
| PATCH | `me/` | Seller | Update business details (see editing rules) |
| POST | `me/submit/` | Seller | `DRAFT → PENDING` when required details are complete |
| POST | `me/resubmit/` | Seller | `REJECTED → PENDING`; changes are optional, rejection reason is cleared |
| GET | `admin/?status=PENDING&page=1&page_size=20` | Admin | Paginated list, optional status filter |
| GET | `admin/{id}/` | Admin | Shop with owner and reviewer |
| POST | `admin/{id}/approve/` | Admin | `PENDING → APPROVED` |
| POST | `admin/{id}/reject/` | Admin | `PENDING → REJECTED`, body `{"reason": "..."}` required |
| POST | `admin/{id}/suspend/` | Admin | `APPROVED → SUSPENDED`, body `{"reason": "..."}` required; stores `suspension_reason` and `suspended_at` |
| POST | `admin/{id}/reactivate/` | Admin | `SUSPENDED → APPROVED`; clears the suspension fields |

Lifecycle: `DRAFT → PENDING → APPROVED ⇄ SUSPENDED`, `PENDING → REJECTED → PENDING`. Any other transition returns `409`. Admin actions record `reviewed_by` and `reviewed_at`.

Required for submission: `name`, `description`, `business_email`, `business_phone`, `address`, `city`, `state`, `postal_code`, `country`. `gst_number` is optional, validated as a 15-character GSTIN and unique across shops.

Editing rules: all details are editable in `DRAFT` and `REJECTED`; nothing is editable in `PENDING` or `SUSPENDED`; in `APPROVED`, `name` and `gst_number` are locked.

Slug: generated once from the name at creation and never changed afterwards, including on rename, so URLs built from it stay valid. It is not editable through the API or model forms.

History: the shop stores only its current review state. Earlier rejection and suspension reasons are not kept after resubmission or reactivation; an audit history table would be needed for that.

Only `APPROVED` shops can sell. Future product and order code must obtain the shop through `ShopService.get_sellable_shop(user)`, which rejects every other status.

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

Tests use an in-memory database and Django's in-memory email backend; no email is sent. `SECRET_KEY` must be set in the environment or `.env`.

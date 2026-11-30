# API Specification — Phase 2 Auth & Users

Base prefix: `/api/v1`

Success responses use `{ "success": true, "data": ... }` (list endpoints may include `meta`).

Errors use the centralized exception envelope (`code`, `message`, HTTP status).

## Auth

| Method | Path | Auth | Notes |
|---|---|---|---|
| POST | `/auth/otp/request` | — | Body: `phone_number`, `purpose` (`customer_login` \| `professional_login` \| `admin_login`). Redis rate limits by phone + IP. Dev provider may return `debug_otp`. |
| POST | `/auth/otp/verify` | — | Body: `phone_number`, `purpose`, `otp`. Returns `access_token` + user; sets HttpOnly refresh cookie. |
| POST | `/auth/refresh` | Refresh cookie + CSRF | Single-use rotation. Concurrent duplicate of a just-rotated parent → **409** `refresh_already_processed` (no token re-issue). Reuse outside the conflict window revokes the token family (401). |
| POST | `/auth/logout` | Refresh cookie + CSRF | Family-scoped revoke (including active successor if parent already rotated); clears cookie; idempotent. |
| POST | `/auth/logout-all` | Bearer | Revokes all refresh tokens for the user. |
| GET | `/auth/me` | Bearer | Current active user profile + roles. |

### Purpose / role rules

- `customer_login` — creates user + `CUSTOMER` role when new.
- `professional_login` — requires existing `PROFESSIONAL` role (no public self-promotion).
- `admin_login` — requires `ADMIN` or `SUPER_ADMIN` (CLI bootstrap only for super admin).

### Cookies & CSRF

- Refresh cookie: HttpOnly, `SameSite=Lax`, `Secure` outside development, path `/api/v1/auth`.
- Cookie mutating routes require CSRF checks: an explicit `Origin` must match exactly one configured portal origin and be listed in `CORS_ORIGINS`; `Referer` is used only when `Origin` is absent and is compared by parsed origin.
- Access JWTs carry `purpose`, roles, and `tv` (token version). Admin APIs require `admin_login` purpose in addition to ADMIN/SUPER_ADMIN roles. Authorization changes bump `users.token_version` and revoke refresh sessions so old bearers fail immediately.
- OTP verification locks the OTP row, consumes a correct code before role checks, and applies a separate verification rate limit.
- Production OTP delivery uses MSG91 (`docs/otp-provider-setup.md`); development provider cannot be selected in production and never returns OTP values outside development. Live SMS delivery remains unverified until exercised with real MSG91 credentials.
- Refresh concurrency / logout family revocation: `docs/refresh-concurrency.md`.
- Client IP trust model: `docs/trusted-proxy.md`.
- SUPER_ADMIN bootstrap: create leaves `PENDING` + unverified phone; `--promote --yes` is required to promote an existing verified ACTIVE account.
- Phase 3 catalogue/pricing APIs: see `docs/phase-3-api-reference.md`.

## Users (self)

| Method | Path | Auth |
|---|---|---|
| GET | `/users/me` | Bearer |
| PATCH | `/users/me` | Bearer |
| GET | `/users/me/addresses` | Bearer |
| POST | `/users/me/addresses` | Bearer |
| PATCH | `/users/me/addresses/{id}` | Bearer |
| DELETE | `/users/me/addresses/{id}` | Bearer |

## Admin

Requires `ADMIN` or `SUPER_ADMIN`.

| Method | Path | Notes |
|---|---|---|
| GET | `/admin/users` | Query: `q`, `status`, `page`, `page_size` |
| GET | `/admin/users/{id}` | Detail |
| PATCH | `/admin/users/{id}/status` | Body: `status` (+ optional `reason`) |
| GET | `/admin/users/{id}/login-history` | Paginated login events |

## Health (Phase 1)

Unchanged: `/health`, `/api/v1/health`, `/api/v1/health/ready`.

### Portal refresh sessions

Set `CUSTOMER_PORTAL_ORIGIN`, `PROFESSIONAL_PORTAL_ORIGIN`, and `ADMIN_PORTAL_ORIGIN`
to distinct origins listed in `CORS_ORIGINS`. The API selects the refresh cookie
from the validated origin and verifies that the token's stored authentication
purpose matches that portal. Rotation preserves the purpose. Browser OTP requests
must match their portal. The prior shared cookie is ignored, so existing browser
sessions must sign in again. Existing token rows are preserved.

Logout clears the current portal cookie and revokes its token family. Logout-all
revokes the authenticated user's refresh sessions and clears the browser's three
portal refresh cookies.

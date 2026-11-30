# Refresh-token concurrency policy

## Problem

Customer (`:5173`), professional (`:5174`), and admin (`:5175`) are different browser origins. `navigator.locks` only coordinates same-origin contexts, so Web Locks are an optimization, not a security boundary.

## Backend policy (source of truth)

Refresh tokens are **single-use**. The backend is authoritative:

1. Look up the presented refresh token with `SELECT … FOR UPDATE`.
2. If **active**: claim/revoke the parent, insert exactly one successor, mint a new access JWT (with current `token_version`), commit.
3. If **already revoked** with `replaced_by_token_id` and age ≤ `REFRESH_CONCURRENT_CONFLICT_SECONDS`: return **HTTP 409** `refresh_already_processed`. Do **not** mint an access token, do **not** return the successor, and do **not** revoke the family.
4. Otherwise treat presentation of a rotated parent as **reuse**: revoke the entire token family (including the newest successor), record `refresh_reuse` without logging token values, return 401.

Setting `REFRESH_CONCURRENT_CONFLICT_SECONDS=0` disables the conflict window (strict reuse detection immediately).

### Trade-offs

- The conflict window absorbs cross-portal races without re-issuing credentials to a spent parent.
- Frontends that receive 409 must wait briefly and retry using the updated HttpOnly cookie (never read from JavaScript).
- After the window, replaying the parent is a security event and kills the session family.

## Frontend behaviour

All three apps:

- Keep same-origin Web Locks / single-flight as an optimization.
- On `409 refresh_already_processed`, bounded backoff retry of `/auth/refresh` with credentials.
- On exhausted retries or hard 401, clear in-memory access state and redirect to login.
- Never expose the refresh token to JavaScript.

## Logout

Logout is idempotent and family-scoped:

- Looking up the supplied refresh hash (even if already revoked) revokes **all** active tokens in that family.
- `logout-all` revokes every active refresh token for the authenticated user.
- Lookup by token hash prevents affecting unrelated users.

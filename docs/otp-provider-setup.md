# OTP Provider Setup (MSG91)

HomeAssist delivers OTPs through a provider abstraction (`backend/app/modules/auth/otp_provider.py`).

| `OTP_PROVIDER` | Environment | Behaviour |
|---|---|---|
| `development` | development only | Accepts OTP creation locally; may return `debug_otp` in API responses. **Forbidden in production.** |
| `msg91` / `production` | staging/production | Sends SMS via MSG91 Send OTP API v5. |
| `stub` | non-production tests | Always fails with 503. Forbidden in production. |

## MSG91 API (documented)

Implementation follows MSG91 Send OTP API v5:

- **Method:** `POST`
- **URL:** `https://control.msg91.com/api/v5/otp`
- **Query params:** `mobile` (country code + number, no `+`), `template_id`, `otp`, `otp_length`, `otp_expiry` (minutes), optional `sender`, `realTimeResponse=1`
- **Header:** `authkey: <MSG91_AUTH_KEY>`
- **Success:** JSON `{"type":"success","request_id":"..."}`
- **Failure:** HTTP errors **or** HTTP 200 with `{"type":"error",...}` / `code=201` — treated as delivery failure

Template content must include `##OTP##` per MSG91 OTP template rules.

Live delivery requires a real MSG91 account, DLT-compliant template (India), and funded credits. Unit tests mock HTTP and do not send SMS.

## Environment variables

```bash
OTP_PROVIDER=msg91
MSG91_AUTH_KEY=...          # required for msg91/production
MSG91_TEMPLATE_ID=...       # required OTP template id
MSG91_SENDER_ID=...         # optional; often bound in the template
MSG91_TIMEOUT_SECONDS=10
```

Production (`APP_ENV=production`) requires `OTP_PROVIDER=msg91` (or alias `production`) and rejects development/stub providers and placeholder secrets.

## Delivery semantics

1. Normalize phone to E.164, then strip `+` for MSG91 `mobile`.
2. Persist OTP hash in MySQL.
3. Call MSG91; **only commit the OTP request as successful after provider acceptance**.
4. On provider rejection/timeout/transport error: roll back the OTP row and return a sanitized API error (no provider body, no credentials, no OTP value).

# Database Design Conventions

## Platform

- Engine: MySQL 8.0
- Database: `homeassist_db`
- User: `homeassist`
- Character set: `utf8mb4`
- Collation: `utf8mb4_0900_ai_ci`
- Storage engine: InnoDB

## Naming

- Tables: `snake_case`, plural nouns (`user_addresses`)
- Columns: `snake_case`
- Boolean columns: `is_` / `has_` prefixes when clarity helps
- Foreign keys: `<referenced_table_singular>_id`
- Indexes: `ix_<table>_<columns>`
- Unique constraints: `uq_<table>_<columns>`

## Keys and relationships

- Prefer surrogate `BIGINT` primary keys
- Foreign keys must be explicit and indexed
- Soft deletes use `deleted_at` where applicable (`users`)

## Money and precision

- Store monetary amounts as `DECIMAL` (never float) when payments arrive later

## Time

- Persist timestamps in **UTC** (`DateTime(timezone=True)` / MySQL `DATETIME`)
- Application display timezone is `Asia/Kolkata`
- Compare naive MySQL values as UTC in application code (`as_utc`)

## Migration strategy

- All schema changes go through Alembic under `backend/migrations`
- Phase 2 revision: `0001_auth_user_management`

## Phase 2 tables

| Table | Purpose |
|---|---|
| `users` | Account identity (unique E.164 `phone_number`); `token_version` for immediate bearer invalidation |
| `roles` | Seeded: `CUSTOMER`, `PROFESSIONAL`, `ADMIN`, `SUPER_ADMIN` |
| `user_roles` | Unique `(user_id, role_id)` |
| `user_addresses` | Customer service addresses (scoped by `user_id`) |
| `otp_verifications` | HMAC OTP hashes (never plaintext); single-consume under row lock |
| `refresh_tokens` | SHA-256 refresh hashes + family/session rotation (`auth_purpose`) |
| `login_history` | Auth event audit trail (includes CLI `superadmin_created` / `superadmin_promoted`) |

Migrations: `0001_auth_user_management`, `0002_auth_purpose_and_hardening`, `0003_user_token_version`.

## Explicit non-goals (later phases)

Service catalogue, bookings, payments, KYC documents, reviews, complaints, analytics tables.

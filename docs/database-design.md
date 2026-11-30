# Database Design Conventions

## Platform

- Engine: MySQL 8.0
- Database: `homeassist_db`
- User: `homeassist`
- Character set: `utf8mb4`
- Collation: `utf8mb4_0900_ai_ci`
- Storage engine: InnoDB

## Naming

- Tables: `snake_case`, plural nouns (`service_categories`)
- Columns: `snake_case`
- Boolean columns: `is_` / `has_` prefixes when clarity helps
- Foreign keys: `<referenced_table_singular>_id`
- Indexes: `ix_<table>_<columns>`
- Unique constraints: `uq_<table>_<columns>`

## Keys and relationships

- Prefer surrogate integer/`BIGINT` primary keys unless a natural key is clearly better
- Foreign keys must be explicit
- Index foreign key columns used in joins/filters
- Soft deletes, when introduced, should use `deleted_at` rather than hard deletes for operational records

## Money and precision

- Store monetary amounts as `DECIMAL(12,2)` (or domain-specific precision)
- Never use floating-point types for money

## Time

- Persist timestamps in **UTC**
- Application display timezone is `Asia/Kolkata`
- Prefer `DATETIME(6)` / timezone-aware application handling via UTC convention

## Migration strategy

- All schema changes go through Alembic under `backend/migrations`
- Phase 1 initializes an empty migration history (no business tables)
- Business schema arrives in later phases with reviewed migrations
- Do not hand-edit production databases

## Phase 1 boundary

Do not create tables for users, bookings, services, professionals, payments, or assignments yet.

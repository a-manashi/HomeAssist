# Phase 3 — Service Catalogue

## Architecture

Module: `backend/app/modules/catalog/`

Hierarchy: Category → Subcategory → Service → Variants / Add-ons / Pricing / Areas.

Public APIs under `/api/v1/catalog`. Admin APIs under `/api/v1/admin/catalog` (ADMIN / SUPER_ADMIN + `admin_login` purpose).

## Visibility

A service is public when:

- `services.is_active` and `is_published`
- parent subcategory and category are active
- area rule: `available_everywhere` **or** linked to ≥1 active service area  
  (when `?area=` is set, must match that area or be everywhere)

### Area eligibility on detail / estimate (MVP)

Listings and search enforce area rules. **Service detail by slug and pricing estimates do not require an area context in Phase 3**, so deep links remain usable for discovery. Phase 4+ booking creation **must** re-check area eligibility before confirming a booking. Do not treat catalogue estimates as booking authorization.

## Soft deactivation

Prefer `is_active=false` / `is_published=false`. Hard delete categories/subcategories only when no dependent services exist.

## Media

Local uploads land under `MEDIA_ROOT/catalog` (default `var/media/catalog`) and are served **only** at `MEDIA_URL_PREFIX/catalog` (`/media/catalog/...`). FastAPI and Nginx never expose the parent media root or private uploads.

Uploads validate **actual image bytes** (JPEG/PNG/WebP/GIF via Pillow), not client MIME alone. Extension is derived from detected content. Filenames are UUID-prefixed and treated as immutable for caching.

### Public URL resolution

- API responses may include relative `/media/catalog/...` paths, or absolute URLs when `MEDIA_PUBLIC_BASE_URL` is set.
- Admin and customer apps resolve media via `VITE_MEDIA_BASE_URL` (falls back to the origin of `VITE_API_BASE_URL`).
- Stored DB values remain relative catalogue paths; absolute URLs are normalized before save.

### Development vs production storage

| Mode | Backend writes | Nginx reads |
|------|----------------|-------------|
| Local Compose / Mode B | `./backend/var/media` (host) | Same host path mounted read-only at `/var/www/media` |
| Production overlay | Named volume `homeassist_media_data` → `/app/var/media` | Same volume → `/var/www/media` (ro) |

Container recreation does not delete the named volume or the host `var/media` tree.

### Backup and restore

- **Backup:** copy `MEDIA_ROOT/catalog/` (or the Docker volume contents) alongside database dumps. Catalogue rows reference `/media/catalog/<file>` paths.
- **Restore:** restore files into `MEDIA_ROOT/catalog/` (or remount the volume) before serving traffic; do not place private files under `catalog/`.
- Nginx serves only `/media/catalog/`; other `/media/*` paths return 404.

## Destructive downgrade warning

Alembic revision `0005_service_catalogue` **downgrade drops all catalogue tables and data**. Never run it against a database with valuable catalogue content. Use a disposable database only.

## Seed

```bash
cd backend
python -m app.cli.seed_catalog
```

Idempotent; refused in production.

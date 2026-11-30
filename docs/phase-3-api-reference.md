# Phase 3 — API Reference

## Public

| Method | Path | Auth |
|---|---|---|
| GET | `/api/v1/catalog/categories` | none |
| GET | `/api/v1/catalog/categories/{slug}` | none |
| GET | `/api/v1/catalog/categories/{slug}/subcategories` | none |
| GET | `/api/v1/catalog/subcategories/{slug}` | none |
| GET | `/api/v1/catalog/services` | none |
| GET | `/api/v1/catalog/services/{slug}` | none |
| GET | `/api/v1/catalog/featured` | none |
| GET | `/api/v1/catalog/search?q=` | none |
| GET | `/api/v1/catalog/areas` | none |
| POST | `/api/v1/catalog/pricing/estimate` | none |

Estimate body: `service_id`, optional `variant_id`, `addon_ids`, `duration_minutes`.

## Admin (privileged admin session)

CRUD under `/api/v1/admin/catalog/` for categories, subcategories, services, variants, pricing, add-ons, areas, plus `POST /media`.

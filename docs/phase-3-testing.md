# Phase 3 — Testing

## Backend

```bash
cd backend
# Mode B env
pytest tests/test_pricing_engine.py tests/test_catalog_api.py -q
pytest -q
ruff check app tests
mypy app
alembic upgrade head
alembic downgrade -1   # optional on disposable DB only
```

## Frontends

```bash
cd apps/customer-web && npm run lint && npm run typecheck && npm run build
cd apps/admin-web && npm run lint && npm run typecheck && npm run build
cd apps/professional-web && npm run lint && npm run typecheck && npm run build
```

## Compose

```bash
docker compose config --quiet
# Production overlay requires TLS path placeholders (see docs/trusted-proxy.md):
NGINX_TLS_CERT_FILE=./infrastructure/docker/nginx/certs/fullchain.pem \
NGINX_TLS_KEY_FILE=./infrastructure/docker/nginx/certs/privkey.pem \
  docker compose -f docker-compose.yml -f docker-compose.production.yml config --quiet
```

## Remediation regression focus

- Category filter uniqueness / `meta.total`
- Published pricing deactivation rejected
- Concurrent pricing mutations (`tests/test_pricing_concurrency.py`)
- Media content validation (fake JPEG bytes)
- Media URL resolution / catalog-only static mount
- PROFESSIONAL denied on admin catalogue
- Hourly variant duration required
- Inspection fee credit messaging fields
- Customer estimate generation race (`apps/customer-web` `npm test`)

## Media browser checks (manual when E2E unavailable)

1. Admin: upload primary + gallery → preview via resolved media URL.
2. Save service → reload editor → images persist.
3. Customer service detail → gallery loads from same `/media/catalog/...` paths.
4. Hit Nginx `:8080/media/catalog/<file>` and confirm `Cache-Control` immutable.
5. Confirm `/media/` and non-catalog paths 404.
6. Recreate backend/nginx containers → assets still present on shared storage.

## Seed

```bash
python -m app.cli.seed_catalog
```

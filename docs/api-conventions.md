# API Conventions

## Versioning

- All versioned endpoints live under `/api/v1`
- Breaking changes require a new version prefix
- Unversioned `/health` exists for basic process liveness

## Response style

Success responses should be JSON objects. Health endpoints return explicit status payloads.

Error responses use:

```json
{
  "success": false,
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": []
  }
}
```

## HTTP status codes

- `200` success
- `201` created (future)
- `400` domain/application validation failures
- `401` / `403` authentication/authorization (Phase 2+)
- `404` missing resource
- `422` request schema validation failure
- `500` unexpected server error (no stack traces)
- `503` dependency not ready

## Validation

- Use Pydantic models for request and response bodies
- Prefer explicit field constraints
- Keep route handlers thin

## Pagination (future)

Recommended query params:

- `page` (1-based)
- `page_size` (default 20, max 100)

Recommended envelope:

```json
{
  "success": true,
  "data": [],
  "meta": {
    "page": 1,
    "page_size": 20,
    "total": 0
  }
}
```

## Documentation

- OpenAPI via FastAPI (`/docs`, `/redoc`, `/openapi.json`)
- Keep endpoint summaries short and accurate
- Do not document unimplemented business APIs as if they exist

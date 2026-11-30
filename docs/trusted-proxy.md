# Trusted client IP model

## Design

1. **Nginx** is the single authoritative reverse proxy that observes `$remote_addr`.
2. Nginx **overwrites** (does not append) `X-Real-IP` and `X-Forwarded-For` with `$remote_addr`, discarding client-supplied forwarding headers.
3. **Uvicorn** runs with `--no-proxy-headers` so `request.client` is always the TCP peer.
4. **FastAPI** (`get_client_ip`) accepts the canonical header (`TRUSTED_CLIENT_IP_HEADER`, default `X-Real-IP`) **only** when the TCP peer is listed in `TRUSTED_PROXY_IPS`.
5. Multi-value canonical headers are rejected (fall back to peer).
6. Direct untrusted requests to the backend cannot spoof client identity via forwarding headers.

## Compose topology

| Service | Address (compose network) |
|---|---|
| nginx | `172.28.0.10` (published `${NGINX_PORT:-8080}`) |
| backend | `172.28.0.20` (published `${API_PORT:-8000}` for local Mode A only) |

Set `TRUSTED_PROXY_IPS=172.28.0.10` when traffic enters through nginx.

**Production:** do not publish the backend port; expose only nginx. Do not list broad private CIDRs in `TRUSTED_PROXY_IPS`.

## Local Mode A note

Vite apps often call `localhost:8000` directly. Those peers are not nginx, so forwarding headers are ignored and the peer IP (`testclient` in pytest, host gateway otherwise) is used — which is correct for untrusted direct access.

## Production ingress

Use Docker Compose 2.24.4 or newer with the production override:

```bash
docker compose -f docker-compose.yml -f docker-compose.production.yml config --quiet
```

Set the three distinct HTTPS portal origins and list them in CORS_ORIGINS. Use
same-site HTTPS portal and API hosts for the default SameSite=Lax cookie policy.
Set NGINX_TLS_CERT_FILE and NGINX_TLS_KEY_FILE to real certificate and key paths
outside the checkout. Keep the key readable only by the deployment operator and
the container process. Set production database, JWT, OTP and MSG91 credentials
through the deployment environment. Frontend VITE_API_BASE_URL must use the HTTPS API.

The override publishes Nginx TLS only, defaults to port 443, removes backend,
MySQL and Redis host mappings, and keeps internal Docker DNS and health checks.
Allow the TLS port through the host firewall and confirm external access is
restricted to that ingress. The fixed Nginx peer is 172.28.0.10 on the Compose
network. Use an ingress topology that preserves the client TCP address at Nginx.
For operator access to internal services, use authenticated Docker host access
and docker compose exec.

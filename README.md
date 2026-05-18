# API Gateway (FastAPI)

A **production-style API Gateway** for learning backend architecture. It sits in front of five mock microservices and demonstrates patterns used at real startups: JWT auth, dynamic routing, Redis rate limiting & caching, circuit breakers, structured logging, and Docker-based local development.

> **Not for production as-is** — this is a learning codebase with intentional simplifications called out in comments.

## Tech stack

| Layer | Choice |
|-------|--------|
| Runtime | Python 3.13+ |
| Framework | FastAPI + Pydantic v2 |
| DB | PostgreSQL + Async SQLAlchemy 2.0 + Alembic |
| Cache / limits | Redis |
| HTTP upstream | httpx (async) |
| Auth | JWT (access + refresh), RBAC, API keys |
| Tooling | UV, Ruff, Pytest, Docker Compose |

## Architecture

```
Client
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│  Middleware (outer → inner)                             │
│  Error → Correlation ID → Auth Context → Timing →       │
│  Logging → Security Headers → Rate Limit → CORS           │
└─────────────────────────────────────────────────────────┘
  │
  ▼
┌──────────────────┐     ┌─────────────────────────────┐
│ Gateway routes   │     │ Proxy (/api/v1/*)           │
│ /gateway/auth/*  │     │ → route_registry → httpx    │
│ /health, /metrics│     │ → circuit breaker + cache   │
└──────────────────┘     └─────────────────────────────┘
  │                                    │
  ▼                                    ▼
PostgreSQL (users, tokens)      Mock services :8001-8005
Redis (rate limit, cache, CB)
```

### Request lifecycle

1. **CorrelationIdMiddleware** — assigns `X-Request-ID` for distributed tracing.
2. **AuthContextMiddleware** — optionally decodes JWT → `request.state.user_id` for rate limits.
3. **TimingMiddleware** — records duration → `X-Response-Time-Ms`.
4. **LoggingMiddleware** — structured access log (method, path, status, ms).
5. **RateLimitMiddleware** — Redis counters per IP / user.
6. **Route handler** — local auth or `GatewayProxyService.forward()`.
7. **Proxy** — match route registry → circuit breaker → httpx with retry → cache GET responses.

### Why a route registry?

Adding a new upstream service means editing `app/gateway/route_registry.py`, not the proxy engine. This mirrors Kong/Envoy route tables at a teachable scale.

## Project structure

```
app/
├── api/           # HTTP routers (thin)
├── auth/          # JWT, RBAC, API key dependencies
├── cache/         # Redis response cache
├── core/          # Config, security, logging, exceptions
├── db/            # Async session + Alembic models base
├── gateway/       # Proxy, routing, circuit breaker, retry
├── middleware/    # Cross-cutting concerns
├── models/        # SQLAlchemy ORM
├── monitoring/    # Prometheus metrics
├── schemas/       # Pydantic DTOs
├── services/      # Business logic layer
├── tests/
└── main.py
mock_services/     # Lightweight upstream mocks
alembic/           # Migrations
```

## Quick start

### Prerequisites

- Python 3.13+
- [UV](https://docs.astral.sh/uv/)
- Docker & Docker Compose (recommended)

### Option A — Docker (full stack)

```bash
cp .env.example .env
make docker-up
```

- Gateway: http://localhost:8000/docs
- Postgres: `localhost:5432`
- Redis: `localhost:6379`
- Mock services: ports `8001`–`8005`

### Option B — Local development

```bash
cp .env.example .env
make install

# Start infrastructure
docker compose up -d postgres redis

# Run migrations
make migrate

# Terminal 1 — gateway
make dev

# Terminals 2-6 — mock services (or use docker compose for mocks only)
make mock-auth    # :8001
make mock-users   # :8002
# ... course, payment, notification on 8003-8005
```

## API overview

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Gateway liveness |
| `GET /health/services` | Upstream health aggregation |
| `GET /metrics` | Prometheus metrics |
| `POST /api/v1/gateway/auth/register` | Register (gateway DB) |
| `POST /api/v1/gateway/auth/login` | JWT access + refresh |
| `POST /api/v1/gateway/auth/refresh` | Rotate refresh token |
| `GET /api/v1/gateway/auth/me` | Current user (Bearer) |
| `GET/POST /api/v1/users/*` | Proxied → User service |
| `GET /api/v1/courses/*` | Proxied → Course service (cached GET) |
| `GET /internal/registry` | Service URLs (`X-API-Key` required) |

### Example: login and proxy

```bash
# Register
curl -s -X POST http://localhost:8000/api/v1/gateway/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"securepass123","full_name":"You"}'

# Login
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/gateway/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"you@example.com","password":"securepass123"}' \
  | jq -r .access_token)

# Proxy to courses (cached)
curl -s http://localhost:8000/api/v1/courses -H "Authorization: Bearer $TOKEN"
```

## Configuration

All settings live in `app/core/config.py` and map to environment variables (see `.env.example`).

**Service discovery** is environment-based:

```python
settings.service_registry
# → {"auth": "http://...", "users": "http://...", ...}
```

## Development commands

```bash
make install    # uv sync
make dev        # hot-reload gateway
make migrate    # alembic upgrade head
make test       # pytest
make lint       # ruff
make format     # ruff fix + format
```

## Learning phases (how this repo was built)

1. **Folder structure** — layered `app/` package
2. **Config** — Pydantic Settings, `.env`
3. **Gateway core** — httpx client, proxy service
4. **Auth** — JWT, refresh rotation, RBAC
5. **Middleware** — correlation, timing, logging, errors
6. **Redis** — cache + rate limit + circuit state
7. **Service routing** — `route_registry.py`
8. **Rate limiting** — per-IP and per-user
9. **Circuit breaker** — failure threshold + recovery
10. **Tests** — unit tests with fakeredis
11. **Docker** — Compose stack with mocks

## What to study next

- Add OpenTelemetry tracing (propagate `X-Request-ID` to spans)
- Replace in-memory circuit state with a dedicated library if needed
- Externalize `ROUTE_REGISTRY` to YAML for ops-owned config
- Add integration tests with `testcontainers-python`

## License

MIT — use freely for learning and portfolios.

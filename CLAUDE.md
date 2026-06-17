# Affiliate Platform - FastAPI Microservices

FastAPI-based affiliate platform with 4 core services (auth, campaign, tracking, postback), event worker, and full observability stack.

## Progress

### ✅ Completed
- **Shared library** (`affiliate_shared`): logging, metrics, telemetry, auth, Kafka, errors, schemas
- **Infrastructure**: docker-compose with PostgreSQL, MongoDB, Redis, Redpanda (Kafka), Jaeger, Prometheus, Grafana, OTEL Collector
- **auth-service** (port 8001): complete with JWT auth, user management, refresh tokens, tests
- **campaign-service** (port 8002): complete with campaigns, publisher applications, auto-approval, Kafka events, alembic migrations
- **tracking-service** (port 8003): click tracking, redirect logic, MongoDB storage, Kafka events, Redis caching
- **postback-service** (port 8004): conversion tracking, idempotency, payout calculation, PostgreSQL storage

### 🚧 Next Steps
- **event-worker**: consume Kafka events, persist to MongoDB/PostgreSQL, stats aggregation
- **report-service** (optional): analytics and reporting APIs
- **API Gateway**: unified entry point with routing and rate limiting

## Service Features

### Campaign Service (8002)
- Campaign CRUD with status management (draft/active/paused/ended)
- Public/private campaign visibility
- Publisher application workflow with auto-approval for public campaigns
- Tracking token generation on approval
- Role-based access control (advertiser/publisher/admin)
- Kafka event publishing for approved applications
- Full observability (traces, metrics, structured logs)

### Tracking Service (8003)
- Click tracking with `/click` redirect endpoint
- Tracking link generation with token-based validation
- Click data stored in MongoDB for scalability
- Redis caching for fast token validation and click lookups
- Kafka event publishing for async processing
- Low-latency 302 redirects to advertiser landing pages

### Postback Service (8004)
- S2S postback endpoint for conversion tracking
- Idempotency support to prevent duplicate payouts
- Automatic payout calculation based on commission rates
- Click-to-conversion mapping via click_id
- Conversion status management (pending/approved/rejected)
- Kafka event publishing for conversion events
- Admin endpoints for conversion approval workflow

## Architecture
See `workflow.md` for detailed microservices architecture and API flows.

## Quick Start

### Infrastructure
```bash
docker-compose up -d postgres redis redpanda mongodb
```

### Auth Service (8001)
```bash
cd services/auth-service
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

### Campaign Service (8002)
```bash
cd services/campaign-service
alembic upgrade head
uvicorn app.main:app --reload --port 8002
```

### Tracking Service (8003)
```bash
cd services/tracking-service
uvicorn app.main:app --reload --port 8003
```

### Postback Service (8004)
```bash
cd services/postback-service
alembic upgrade head
uvicorn app.main:app --reload --port 8004
```

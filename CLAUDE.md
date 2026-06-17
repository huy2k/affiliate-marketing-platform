# Affiliate Platform - FastAPI Microservices

FastAPI-based affiliate platform with 4 core services (auth, campaign, tracking, postback), event worker, and full observability stack.

## Progress

### ✅ Completed
- **Shared library** (`affiliate_shared`): logging, metrics, telemetry, auth, Kafka, errors, schemas
- **Infrastructure**: docker-compose with PostgreSQL, MongoDB, Redis, Redpanda (Kafka), Jaeger, Prometheus, Grafana, OTEL Collector
- **auth-service**: complete with JWT auth, user management, refresh tokens, tests
- **campaign-service**: complete with campaigns, publisher applications, auto-approval, Kafka events, alembic migrations

### 🚧 Next Steps
- **tracking-service**: click tracking, redirect logic, Kafka producer
- **postback-service**: conversion tracking, idempotency, payout calculation
- **event-worker**: consume Kafka events, persist to MongoDB/PostgreSQL, stats aggregation
- **report-service** (optional): analytics and reporting APIs

## Campaign Service Features
- Campaign CRUD with status management (draft/active/paused/ended)
- Public/private campaign visibility
- Publisher application workflow with auto-approval for public campaigns
- Tracking token generation on approval
- Role-based access control (advertiser/publisher/admin)
- Kafka event publishing for approved applications
- Full observability (traces, metrics, structured logs)

## Architecture
See `workflow.md` for detailed microservices architecture and API flows.

## Quick Start
```bash
docker-compose up -d postgres redis redpanda
cd services/campaign-service
alembic upgrade head
uvicorn app.main:app --reload --port 8002
```

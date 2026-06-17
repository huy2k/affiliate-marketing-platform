# Affiliate Platform - Services Overview

## Architecture Summary

This is a FastAPI-based microservices platform for affiliate marketing with 4 core services plus shared infrastructure.

```
┌─────────────────────────────────────────────────────────────┐
│                     Client / Frontend                       │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
┌───────▼────────┐      ┌────────▼────────┐
│  Auth Service  │      │ Campaign Service│
│    (8001)      │      │     (8002)      │
└───────┬────────┘      └────────┬────────┘
        │                        │
        │       ┌────────────────┘
        │       │
┌───────▼───────▼─────┐      ┌─────────────────┐
│  Tracking Service   │      │ Postback Service│
│      (8003)         │      │     (8004)      │
└──────┬──────────────┘      └────────┬────────┘
       │                              │
       └──────────┬───────────────────┘
                  │
          ┌───────▼────────┐
          │  Kafka/Redpanda│
          └───────┬────────┘
                  │
          ┌───────▼────────┐
          │  Event Worker  │
          │   (Future)     │
          └────────────────┘
```

## Services

### 1. Auth Service (Port 8001)
**Tech Stack:** FastAPI + PostgreSQL + Redis + JWT

**Features:**
- User registration and login
- JWT access token + refresh token
- Password hashing with bcrypt
- Role-based access control (admin, advertiser, publisher)
- Token blacklist in Redis
- Full test coverage

**API Endpoints:**
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - Login with JWT
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - Logout (blacklist token)
- `GET /api/v1/users/me` - Get current user

**Database:** PostgreSQL (`affiliate_auth` database)

---

### 2. Campaign Service (Port 8002)
**Tech Stack:** FastAPI + PostgreSQL + Redis + Kafka

**Features:**
- Campaign CRUD operations
- Campaign status management (draft/active/paused/ended)
- Public/private campaign visibility
- Publisher application workflow
- Auto-approval for public campaigns
- Tracking token generation on approval
- Kafka event publishing for approved applications

**API Endpoints:**
- `POST /api/v1/campaigns` - Create campaign (advertiser/admin)
- `GET /api/v1/campaigns` - List campaigns
- `GET /api/v1/campaigns/{id}` - Get campaign details
- `PATCH /api/v1/campaigns/{id}` - Update campaign
- `DELETE /api/v1/campaigns/{id}` - Delete campaign
- `POST /api/v1/applications` - Publisher applies to campaign
- `GET /api/v1/applications` - List applications
- `PATCH /api/v1/applications/{id}` - Update application status (admin)

**Database:** PostgreSQL (`affiliate_campaigns` database)
**Events:** Publishes `campaign_application_approved` to Kafka

---

### 3. Tracking Service (Port 8003)
**Tech Stack:** FastAPI + MongoDB + Redis + Kafka

**Features:**
- Click tracking with `/click` redirect endpoint
- Tracking link generation with secure tokens
- Click metadata capture (IP, user-agent, referer)
- Low-latency 302 redirects to advertiser landing pages
- Redis caching for token validation
- MongoDB storage for click data
- Kafka event publishing for async processing

**API Endpoints:**
- `GET /click?pub_id={}&camp_id={}&tid={}` - Click redirect (public)
- `POST /api/v1/tracking-links` - Generate tracking link (protected)
- `GET /api/v1/clicks/{click_id}` - Get click data (protected)

**Storage:**
- MongoDB (`affiliate_tracking` database) - Click events
- Redis - Token cache and click cache

**Events:** Publishes click events to Kafka `clicks` topic

**Flow:**
1. User clicks affiliate link
2. Service validates tracking token
3. Generates unique `click_id`
4. Caches click data in Redis
5. Publishes to Kafka for async processing
6. Redirects user to advertiser landing page with `click_id`

---

### 4. Postback Service (Port 8004)
**Tech Stack:** FastAPI + PostgreSQL + Redis + Kafka

**Features:**
- Server-to-server postback endpoint
- Conversion tracking with click-to-conversion mapping
- Idempotency support (prevent duplicate payouts)
- Automatic payout calculation
- Conversion status management (pending/approved/rejected)
- Admin approval workflow
- Statistics aggregation per publisher

**API Endpoints:**
- `POST /api/v1/postback` - Receive conversion postback (public)
- `GET /api/v1/conversions/{id}` - Get conversion (protected)
- `PATCH /api/v1/conversions/{id}/status` - Update status (admin)
- `GET /api/v1/publishers/{id}/stats` - Get publisher stats

**Database:** PostgreSQL (`affiliate_postback` database)
**Events:** Publishes conversion events to Kafka `conversions` topic

**Idempotency:** Redis-backed with 24-hour TTL

**Flow:**
1. Advertiser sends postback with `click_id` and `order_id`
2. Service checks idempotency key (if provided)
3. Fetches click data to map publisher/campaign
4. Calculates payout based on commission rate
5. Creates conversion record (status: pending)
6. Publishes to Kafka for reporting
7. Returns conversion details

---

## Shared Library (`affiliate_shared`)

All services depend on the shared library which provides:

- **Logging:** Structured logging with `structlog`
- **Metrics:** Prometheus metrics with FastAPI integration
- **Telemetry:** OpenTelemetry distributed tracing
- **Auth:** JWT encode/decode utilities
- **Kafka:** Kafka producer/consumer helpers
- **Errors:** Common exception handlers
- **Schemas:** Shared Pydantic models

---

## Infrastructure Dependencies

### PostgreSQL
- `affiliate_auth` - Auth service database
- `affiliate_campaigns` - Campaign service database
- `affiliate_postback` - Postback service database

### MongoDB
- `affiliate_tracking` - Click event storage

### Redis
- Database 0: Auth tokens, campaign cache
- Database 1: Postback idempotency keys

### Kafka/Redpanda
- Topics: `clicks`, `conversions`, `campaign_events`

### Observability Stack
- **Jaeger:** Distributed tracing UI (port 16686)
- **Prometheus:** Metrics collection (port 9090)
- **Grafana:** Metrics visualization (port 3000)
- **OTEL Collector:** Telemetry aggregation (port 4317)

---

## End-to-End Flow

### 1. Publisher Onboarding
```
Publisher → Campaign Service → Auto-approve (if public)
                             → Generate tracking_token
                             → Kafka event
```

### 2. Click Tracking
```
User → /click → Tracking Service → Validate token
                                 → Generate click_id
                                 → Cache in Redis
                                 → Publish to Kafka
                                 → 302 Redirect + click_id
```

### 3. Conversion Postback
```
Advertiser → Postback Service → Check idempotency
                              → Map click_id → publisher/campaign
                              → Calculate payout
                              → Store conversion
                              → Publish to Kafka
```

### 4. Event Processing (Future)
```
Kafka → Event Worker → Persist to MongoDB
                     → Update stats in PostgreSQL
                     → Aggregate reporting data
```

---

## Quick Start

### 1. Start Infrastructure
```bash
docker-compose up -d postgres redis redpanda mongodb
```

### 2. Install Shared Library
```bash
pip install -e shared/
```

### 3. Start Services

**Auth Service:**
```bash
cd services/auth-service
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

**Campaign Service:**
```bash
cd services/campaign-service
alembic upgrade head
uvicorn app.main:app --reload --port 8002
```

**Tracking Service:**
```bash
cd services/tracking-service
uvicorn app.main:app --reload --port 8003
```

**Postback Service:**
```bash
cd services/postback-service
alembic upgrade head
uvicorn app.main:app --reload --port 8004
```

### 4. Health Checks
```bash
curl http://localhost:8001/api/v1/health
curl http://localhost:8002/api/v1/health
curl http://localhost:8003/health
curl http://localhost:8004/api/v1/health
```

---

## Testing

Each service includes tests:

```bash
cd services/{service-name}
pytest tests/
```

---

## Next Steps

### Event Worker
Consume Kafka events and persist data:
- Click events → MongoDB (long-term storage)
- Conversion events → PostgreSQL (reporting aggregation)
- Stats aggregation and caching

### Report Service
Analytics and reporting APIs:
- Publisher dashboards (clicks, conversions, earnings)
- Advertiser dashboards (campaign performance)
- Admin analytics (platform metrics)

### API Gateway
Unified entry point:
- Request routing
- Rate limiting
- Request/response transformation
- Authentication middleware

---

## Environment Configuration

Each service has an `.env.example` file. Copy to `.env` and adjust:

```bash
cp services/auth-service/.env.example services/auth-service/.env
cp services/campaign-service/.env.example services/campaign-service/.env
cp services/tracking-service/.env.example services/tracking-service/.env
cp services/postback-service/.env.example services/postback-service/.env
```

---

## Key Design Decisions

1. **MongoDB for Tracking:** High write throughput for click events
2. **PostgreSQL for Transactions:** ACID compliance for campaigns/conversions
3. **Redis Caching:** Fast token validation and click lookups
4. **Kafka for Events:** Async processing without blocking main flow
5. **Idempotency Keys:** Prevent duplicate conversions/payouts
6. **JWT Auth:** Stateless authentication across services
7. **OpenTelemetry:** Distributed tracing across all services

---

## Service Independence

Each service can be:
- Developed independently
- Tested independently
- Deployed independently
- Scaled independently

Communication via:
- HTTP REST (synchronous)
- Kafka events (asynchronous)
- Redis cache (shared state)

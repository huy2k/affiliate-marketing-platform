# Affiliate Platform - FastAPI Microservices

A complete affiliate marketing platform built with FastAPI microservices, featuring click tracking, conversion tracking, and commission management with full observability.

## 🎯 Features

- **4 Core Microservices:** Auth, Campaign, Tracking, Postback
- **Event-Driven Architecture:** Kafka/Redpanda for async processing
- **Multiple Data Stores:** PostgreSQL, MongoDB, Redis
- **Full Observability:** OpenTelemetry, Jaeger, Prometheus, Grafana
- **Production-Ready:** Structured logging, metrics, distributed tracing
- **Test Coverage:** Pytest with async support

## 📋 Services

| Service | Port | Tech Stack | Purpose |
|---------|------|------------|---------|
| **Auth Service** | 8001 | FastAPI + PostgreSQL + Redis | User authentication, JWT tokens |
| **Campaign Service** | 8002 | FastAPI + PostgreSQL + Kafka | Campaign management, publisher applications |
| **Tracking Service** | 8003 | FastAPI + MongoDB + Redis | Click tracking, redirect logic |
| **Postback Service** | 8004 | FastAPI + PostgreSQL + Redis | Conversion tracking, payout calculation |

See [SERVICES.md](./SERVICES.md) for detailed service documentation.

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Docker & Docker Compose
- PostgreSQL, MongoDB, Redis, Kafka (via docker-compose)

### 1. Start Infrastructure

```bash
docker-compose up -d postgres redis redpanda mongodb
```

### 2. Install Shared Library

```bash
pip install -e shared/
```

### 3. Start Services

**Terminal 1 - Auth Service:**
```bash
cd services/auth-service
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8001
```

**Terminal 2 - Campaign Service:**
```bash
cd services/campaign-service
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8002
```

**Terminal 3 - Tracking Service:**
```bash
cd services/tracking-service
cp .env.example .env
uvicorn app.main:app --reload --port 8003
```

**Terminal 4 - Postback Service:**
```bash
cd services/postback-service
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8004
```

### 4. Verify Services

```bash
curl http://localhost:8001/api/v1/health  # Auth
curl http://localhost:8002/api/v1/health  # Campaign
curl http://localhost:8003/health         # Tracking
curl http://localhost:8004/api/v1/health  # Postback
```

## 📊 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Client / Frontend                       │
└────────────────────┬────────────────────────────────────────┘
                     │
        ┌────────────┴────────────┐
        │                         │
┌───────▼────────┐      ┌────────▼────────┐
│  Auth Service  │      │ Campaign Service│
│    (8001)      │◄─────┤     (8002)      │
└────────────────┘      └────────┬────────┘
                                 │
        ┌────────────────────────┘
        │
┌───────▼───────────┐      ┌─────────────────┐
│ Tracking Service  │      │ Postback Service│
│     (8003)        │◄─────┤     (8004)      │
└────────┬──────────┘      └────────┬────────┘
         │                          │
         └──────────┬───────────────┘
                    │
            ┌───────▼────────┐
            │  Kafka/Redpanda│
            └────────────────┘
```

## 🔄 End-to-End Flow

### 1. Publisher Onboarding
```
Publisher → Campaign Service → Auto-approve → Generate tracking_token
```

### 2. Click Tracking
```
User clicks link → Tracking Service → Record click → Redirect to advertiser
```

### 3. Conversion Tracking
```
Advertiser → Postback Service → Match click → Calculate payout → Store conversion
```

## 🧪 Testing

Run tests for a specific service:

```bash
cd services/{service-name}
pytest tests/ -v
```

Run all tests:

```bash
./scripts/verify-services.sh
```

## 📁 Project Structure

```
affiliate-platform/
├── shared/                    # Shared library (affiliate_shared)
│   ├── affiliate_shared/
│   │   ├── auth.py           # JWT utilities
│   │   ├── logging.py        # Structured logging
│   │   ├── metrics.py        # Prometheus metrics
│   │   ├── telemetry.py      # OpenTelemetry setup
│   │   └── ...
│   └── pyproject.toml
│
├── services/
│   ├── auth-service/         # Port 8001
│   ├── campaign-service/     # Port 8002
│   ├── tracking-service/     # Port 8003
│   └── postback-service/     # Port 8004
│
├── scripts/
│   └── verify-services.sh    # Service verification
│
├── docker-compose.yml        # Infrastructure
├── CLAUDE.md                 # Project status
├── SERVICES.md               # Detailed service docs
├── workflow.md               # Architecture diagrams
└── README.md                 # This file
```

## 🛠️ Technology Stack

### Backend
- **FastAPI** - Modern async web framework
- **SQLAlchemy** - ORM with async support
- **Pydantic** - Data validation
- **Alembic** - Database migrations

### Data Stores
- **PostgreSQL** - Transactional data (users, campaigns, conversions)
- **MongoDB** - High-throughput click events
- **Redis** - Caching and token blacklist

### Messaging
- **Redpanda/Kafka** - Event streaming

### Observability
- **OpenTelemetry** - Distributed tracing
- **Prometheus** - Metrics collection
- **Grafana** - Metrics visualization
- **Jaeger** - Trace visualization
- **Structlog** - Structured logging

## 🔒 Security Features

- JWT-based authentication with refresh tokens
- Password hashing with bcrypt
- Token blacklist on logout
- Role-based access control (admin/advertiser/publisher)
- Idempotency keys for conversion tracking
- Input validation with Pydantic

## 📈 Observability

All services include:
- **Structured Logs:** JSON-formatted with correlation IDs
- **Metrics:** Request latency, error rates, custom business metrics
- **Traces:** Distributed tracing across service boundaries

Access observability tools:
- Jaeger UI: http://localhost:16686
- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000

## 🔮 Next Steps

- [ ] **Event Worker:** Background processing of Kafka events
- [ ] **Report Service:** Analytics and reporting APIs
- [ ] **API Gateway:** Unified entry point with rate limiting
- [ ] **Admin Dashboard:** Web UI for platform management
- [ ] **Publisher Dashboard:** Self-service portal for publishers

## 📝 Configuration

Each service uses environment variables. Copy `.env.example` to `.env` in each service directory and adjust:

```bash
# Auth Service
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/affiliate_auth
JWT_SECRET_KEY=your-secret-key

# Campaign Service
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/affiliate_campaigns

# Tracking Service
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=affiliate_tracking

# Postback Service
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/affiliate_postback
```

## 🤝 Contributing

1. Each service is independent - develop and test in isolation
2. Use the shared library for common functionality
3. Follow FastAPI best practices
4. Write tests for new features
5. Update SERVICES.md for significant changes

## 📄 License

MIT License

## 📚 Documentation

- [SERVICES.md](./SERVICES.md) - Detailed service documentation
- [workflow.md](./workflow.md) - Architecture and flow diagrams
- [CLAUDE.md](./CLAUDE.md) - Development progress tracker

## 🎓 Learning Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Async](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [OpenTelemetry Python](https://opentelemetry.io/docs/instrumentation/python/)
- [Kafka/Redpanda](https://redpanda.com/documentation)

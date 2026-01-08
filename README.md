# Pharmacy Mall Platform

A multi-tenant pharmacy marketplace platform that transforms fragmented standalone digital pharmacies into a unified, scalable, and compliance-by-design ecosystem.

## Features

- **Multi-Tenant Architecture**: Each pharmacy gets its own secure e-premise within a shared marketplace
- **Medicine Classification**: ATC (Anatomical Therapeutic Chemical) + POM/P/GSL categories
- **Prescription Workflows**: Hybrid verification (manual upload + EHR API integration)
- **GPS-Aware Routing**: Smart pharmacy search considering both proximity and inventory availability
- **Offline-First Dashboard**: PWA for pharmacies with IndexedDB sync
- **Compliance by Design**: GDPR tools, audit logs, Row-Level Security
- **EU Compliance**: EMA regulations, data protection

## Technology Stack

- **Backend**: Python (FastAPI + Django)
- **Database**: PostgreSQL 15 + PostGIS
- **Cache/Queue**: Redis + Celery
- **Storage**: MinIO (S3-compatible)
- **Frontend**: React Native (mobile) + React PWA (pharmacy dashboard)
- **Deployment**: Docker Compose

## Project Structure

```
pharmacy-mall-platform/
├── services/
│   ├── fastapi/          # Core API service
│   └── django/           # Admin service
├── clients/
│   ├── mobile/           # React Native customer app
│   └── pharmacy-dashboard/  # React PWA for pharmacies
├── infrastructure/
│   └── nginx.conf        # Nginx configuration
├── scripts/
│   └── init_db.sql       # Database initialization
├── docs/                 # Documentation
└── docker-compose.yml    # Docker services orchestration
```

## Prerequisites

- Docker Desktop (with WSL2 on Windows)
- Docker Compose v2.x
- Minimum 8GB RAM (16GB recommended)
- 20GB free disk space
- Git

## Quick Start

### 1. Clone the Repository

```bash
cd pharmacy-mall-platform
```

### 2. Setup Environment

```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Start Services

```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Initialize Database

```bash
# Run Django migrations
docker-compose exec django python manage.py migrate

# Create superuser
docker-compose exec django python manage.py createsuperuser

# Load initial medicine catalog (optional)
docker-compose exec django python manage.py load_medicines
```

### 5. Access Services

- **FastAPI Core API**: http://localhost:8000
- **FastAPI Documentation**: http://localhost:8000/docs
- **Django Admin**: http://localhost:8001/admin
- **MinIO Console**: http://localhost:9001
- **PostgreSQL**: localhost:5432

## Development

### FastAPI Service

```bash
# Install dependencies
cd services/fastapi
pip install -r requirements.txt

# Run tests
pytest

# Run linter
flake8 app/
```

### Django Service

```bash
# Install dependencies
cd services/django
pip install -r requirements.txt

# Run tests
python manage.py test

# Create new Django app
python manage.py startapp <app_name>

# Make migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate
```

### Database Commands

```bash
# Access PostgreSQL shell
docker-compose exec postgres psql -U pharma_user -d pharmacy_mall

# Backup database
docker-compose exec postgres pg_dump -U pharma_user pharmacy_mall > backup.sql

# Restore database
docker-compose exec -T postgres psql -U pharma_user pharmacy_mall < backup.sql
```

### Redis Commands

```bash
# Access Redis CLI
docker-compose exec redis redis-cli

# Monitor Redis commands
docker-compose exec redis redis-cli MONITOR

# Clear Redis cache
docker-compose exec redis redis-cli FLUSHALL
```

## Architecture

### Multi-Tenancy

The platform uses a **hybrid multi-tenancy** approach:

- **Shared tables**: medicines, orders, prescriptions, audit_logs (with tenant_id + RLS)
- **Schema-per-tenant**: pharmacy-specific inventory, pricing, staff, offline sync queue
- **Isolation**: PostgreSQL Row-Level Security enforces tenant boundaries

### Security

- JWT authentication for API access
- PostgreSQL Row-Level Security for data isolation
- Tenant middleware for automatic context switching
- Pharmacist license verification
- Customer identity verification for controlled medicines

### GPS Routing Algorithm

Smart pharmacy search uses composite scoring:
- **60% weight**: Stock availability (has all requested medicines)
- **40% weight**: Geographic proximity (distance in km)
- Results cached in Redis for 5 minutes

## API Endpoints

### Customer APIs
- `POST /api/v1/auth/register` - Customer registration
- `GET /api/v1/pharmacies/nearby` - Find nearby pharmacies
- `POST /api/v1/prescriptions/upload` - Upload prescription
- `POST /api/v1/orders` - Create order

### Pharmacy APIs
- `GET /api/v1/pharmacy/orders` - List pharmacy orders
- `PUT /api/v1/pharmacy/inventory/{id}` - Update inventory
- `POST /api/v1/pharmacy/prescriptions/{id}/verify` - Verify prescription
- `POST /api/v1/sync/operations` - Sync offline operations

### Admin APIs
- `POST /api/admin/tenants` - Create pharmacy tenant
- `POST /api/admin/medicines` - Add medicine to catalog
- `GET /api/admin/audit-logs` - View audit logs

## Testing

### Run All Tests

```bash
# FastAPI tests
docker-compose exec fastapi pytest

# Django tests
docker-compose exec django python manage.py test

# Integration tests
docker-compose exec fastapi pytest tests/integration/

# Load tests
locust -f tests/load/locustfile.py
```

### Test Coverage

```bash
# FastAPI coverage
docker-compose exec fastapi pytest --cov=app --cov-report=html

# Django coverage
docker-compose exec django coverage run manage.py test
docker-compose exec django coverage report
```

## Troubleshooting

### Services Won't Start

```bash
# Check logs
docker-compose logs

# Restart services
docker-compose restart

# Rebuild services
docker-compose build --no-cache
docker-compose up -d
```

### Database Connection Issues

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
docker-compose logs postgres

# Test connection
docker-compose exec postgres pg_isready -U pharma_user
```

### Port Conflicts

If ports are already in use, edit `docker-compose.yml` to use different ports:

```yaml
ports:
  - "5433:5432"  # Changed from 5432
```

## Contributing

1. Create a feature branch
2. Make your changes
3. Run tests: `pytest` and `python manage.py test`
4. Submit a pull request

## License

Proprietary - All rights reserved

## Support

For issues and questions, please contact the development team.

## Implementation Status

- [x] Phase 1: Foundation (Infrastructure, Multi-tenancy, Admin)
- [ ] Phase 2: Core Features (Inventory, Orders, Prescriptions)
- [ ] Phase 3: GPS & Routing
- [ ] Phase 4: Offline Support
- [ ] Phase 5: Compliance & Security
- [ ] Phase 6: MVP Polish

---

**Version**: 0.1.0 (MVP in development)
**Last Updated**: 2026-01-08

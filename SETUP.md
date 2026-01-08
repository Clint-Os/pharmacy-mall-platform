# Pharmacy Mall Platform - Setup Guide

Complete setup instructions for local development environment.

## Prerequisites

- **Docker Desktop** (latest version with WSL2 on Windows)
- **Git** (for version control)
- **Python 3.11+** (optional, for local development without Docker)
- **Node.js 18+** (for frontend - Phase 2+)
- **8GB RAM minimum** (16GB recommended)
- **20GB free disk space**

## Quick Start (5 minutes)

### 1. Navigate to Project Directory

```bash
cd pharmacy-mall-platform
```

### 2. Setup Environment

```bash
# Copy environment template
cp .env.example .env

# Edit .env if needed (defaults work for local development)
# Optional: Change passwords, API keys, etc.
```

### 3. Start All Services

```bash
# Start Docker services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 4. Initialize Database

```bash
# Wait for PostgreSQL to be ready (check logs)
docker-compose logs postgres

# Create Django migrations
docker-compose exec django python manage.py makemigrations

# Run migrations
docker-compose exec django python manage.py migrate

# Create superuser (for Django admin)
docker-compose exec django python manage.py createsuperuser
# Enter: username, email, password
```

### 5. Access Services

- **FastAPI Core API**: http://localhost:8000
- **FastAPI Documentation**: http://localhost:8000/docs
- **Django Admin**: http://localhost:8001/admin
- **MinIO Console**: http://localhost:9001 (user: minioadmin, pass: minioadmin123)
- **PostgreSQL**: localhost:5432 (user: pharma_user, db: pharmacy_mall)

## Detailed Setup

### Service Architecture

```
┌─────────────────────────────────────────────────────────┐
│                   Docker Services                        │
├──────────────┬──────────────┬──────────────┬────────────┤
│  PostgreSQL  │    Redis     │    MinIO     │   Django   │
│  + PostGIS   │   (Cache)    │   (S3)       │   (Admin)  │
│  Port: 5432  │  Port: 6379  │  Port: 9000  │ Port: 8001 │
└──────────────┴──────────────┴──────────────┴────────────┘
        ▲              ▲              ▲              ▲
        └──────────────┴──────────────┴──────────────┘
                         │
                    ┌────▼────┐
                    │ FastAPI │
                    │  (Core) │
                    │Port:8000│
                    └─────────┘
```

### Environment Variables

Key variables in `.env`:

```bash
# Database
DB_PASSWORD=pharma_dev_password

# MinIO (S3 storage)
MINIO_USER=minioadmin
MINIO_PASSWORD=minioadmin123

# Django Secret (change in production!)
DJANGO_SECRET_KEY=your-secret-key-here

# JWT (change in production!)
JWT_SECRET_KEY=your-jwt-secret-key-here
JWT_EXPIRATION_MINUTES=1440  # 24 hours
```

### Database Initialization

The database is automatically initialized with:
- **PostGIS extension** (geospatial support)
- **UUID extension** (for UUID primary keys)
- **pg_trgm extension** (fuzzy text search)
- **Row-Level Security functions** (multi-tenancy)

Check initialization:
```bash
docker-compose exec postgres psql -U pharma_user -d pharmacy_mall -c "SELECT PostGIS_Version();"
```

### Creating Test Data

#### 1. Create Tenant (Pharmacy)

```bash
docker-compose exec django python manage.py shell
```

```python
from tenants.models import Tenant, PharmacyStaff
from django.contrib.gis.geos import Point

# Create pharmacy tenant
tenant = Tenant.objects.create(
    name="Green Valley Pharmacy",
    legal_entity="Green Valley Health Ltd",
    schema_name="greenvalley",
    license_number="UK-PHARM-001234",
    ema_registration="EMA-2024-001",
    location=Point(-0.1278, 51.5074),  # London coordinates (lng, lat)
    address={
        "street": "123 High Street",
        "city": "London",
        "postal_code": "SW1A 1AA",
        "country": "UK"
    },
    service_radius_km=15.0,
    phone_number="+442071234567",
    email="info@greenvalley.pharmacy",
    gdpr_data_officer="dpo@greenvalley.pharmacy",
    opening_hours={
        "monday": {"open": "09:00", "close": "18:00"},
        "tuesday": {"open": "09:00", "close": "18:00"},
        "wednesday": {"open": "09:00", "close": "18:00"},
        "thursday": {"open": "09:00", "close": "18:00"},
        "friday": {"open": "09:00", "close": "18:00"},
        "saturday": {"open": "09:00", "close": "14:00"},
        "sunday": {"closed": True}
    }
)

# Activate tenant
tenant.license_verified = True
tenant.activate()
tenant.save()

print(f"Created tenant: {tenant.name} ({tenant.id})")
```

#### 2. Create Pharmacist Staff

```python
from django.contrib.auth.models import User
from tenants.models import PharmacyStaff

# Create user
user = User.objects.create_user(
    username="john.pharmacist",
    email="john@greenvalley.pharmacy",
    password="SecurePassword123!",
    first_name="John",
    last_name="Smith"
)

# Create pharmacist staff
staff = PharmacyStaff.objects.create(
    tenant=tenant,
    user=user,
    role="PHARMACIST",
    pharmacist_license="GPhC-1234567",
    pharmacist_license_country="GB",
    license_verified=True
)

print(f"Created pharmacist: {staff.user.get_full_name()}")
```

#### 3. Add Medicines to Catalog

```python
from medicines.models import Medicine
import uuid

# Example: Paracetamol (GSL - Over the counter)
paracetamol = Medicine.objects.create(
    name="Paracetamol 500mg Tablets",
    generic_name="Paracetamol",
    brand_name="",
    atc_code="N02BE01",
    atc_level1="N",
    atc_level2="Nervous system",
    uk_classification="GSL",
    controlled_substance=False,
    gtin="5000123456789",
    dosage_form="TABLET",
    strength="500mg",
    active_ingredients=[{"name": "Paracetamol", "strength": "500mg"}],
    indications="Pain relief and fever reduction",
    contraindications="Severe liver disease",
    warnings="Do not exceed stated dose. Contains paracetamol.",
    requires_prescription=False,
    storage_conditions="Store below 25°C in a dry place",
    is_active=True
)

print(f"Created medicine: {paracetamol.name}")

# Example: Amoxicillin (POM - Prescription only)
amoxicillin = Medicine.objects.create(
    name="Amoxicillin 500mg Capsules",
    generic_name="Amoxicillin",
    atc_code="J01CA04",
    atc_level1="J",
    atc_level2="Antiinfectives for systemic use",
    uk_classification="POM",
    controlled_substance=False,
    gtin="5000987654321",
    dosage_form="CAPSULE",
    strength="500mg",
    active_ingredients=[{"name": "Amoxicillin", "strength": "500mg"}],
    indications="Bacterial infections",
    contraindications="Penicillin allergy",
    warnings="Complete the full course of treatment",
    requires_prescription=True,
    requires_pharmacist_consultation=True,
    is_active=True
)

print(f"Created medicine: {amoxicillin.name}")
```

### Testing the APIs

#### 1. Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "app_name": "Pharmacy Mall API",
  "version": "1.0.0",
  "environment": "development"
}
```

#### 2. Register Customer

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "email": "john@example.com",
    "password": "SecurePass123!",
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "+447700900000"
  }'
```

#### 3. Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "johndoe",
    "password": "SecurePass123!"
  }'
```

Save the `access_token` from response.

#### 4. Search Nearby Pharmacies

```bash
# London coordinates: 51.5074° N, 0.1278° W
curl "http://localhost:8000/api/v1/pharmacies/nearby?lat=51.5074&lng=-0.1278&radius=20"
```

#### 5. Search Medicines

```bash
curl "http://localhost:8000/api/v1/medicines/search?q=paracetamol"
```

### Common Commands

#### Docker Management

```bash
# Start services
docker-compose up -d

# Stop services
docker-compose down

# Restart specific service
docker-compose restart fastapi

# View logs
docker-compose logs -f fastapi
docker-compose logs -f django

# Rebuild services (after code changes)
docker-compose build
docker-compose up -d

# Remove all data (⚠️ WARNING: Deletes database!)
docker-compose down -v
```

#### Django Commands

```bash
# Django shell
docker-compose exec django python manage.py shell

# Create migrations
docker-compose exec django python manage.py makemigrations

# Run migrations
docker-compose exec django python manage.py migrate

# Create superuser
docker-compose exec django python manage.py createsuperuser

# Collect static files
docker-compose exec django python manage.py collectstatic --noinput

# Load fixtures
docker-compose exec django python manage.py loaddata fixtures/medicines.json
```

#### Database Commands

```bash
# Access PostgreSQL shell
docker-compose exec postgres psql -U pharma_user -d pharmacy_mall

# List tables
\dt

# Check PostGIS
SELECT PostGIS_Version();

# Check tenants
SELECT id, name, location FROM tenants;

# Exit
\q

# Backup database
docker-compose exec postgres pg_dump -U pharma_user pharmacy_mall > backup.sql

# Restore database
docker-compose exec -T postgres psql -U pharma_user pharmacy_mall < backup.sql
```

#### Redis Commands

```bash
# Access Redis CLI
docker-compose exec redis redis-cli

# Check keys
KEYS *

# Get value
GET key_name

# Clear all
FLUSHALL

# Exit
exit
```

## Troubleshooting

### Services won't start

```bash
# Check ports
netstat -an | findstr "5432 6379 8000 8001 9000"

# Check Docker
docker ps
docker-compose ps

# View detailed logs
docker-compose logs --tail=100
```

### Database connection errors

```bash
# Check PostgreSQL is running
docker-compose ps postgres

# Check PostgreSQL logs
docker-compose logs postgres

# Test connection
docker-compose exec postgres pg_isready -U pharma_user
```

### Permission denied errors (Windows)

```bash
# Run Docker Desktop as Administrator
# Ensure WSL2 is enabled
wsl --set-default-version 2

# Check Docker integration
docker info
```

### Port already in use

```bash
# Option 1: Change port in docker-compose.yml
# Change: "5432:5432" to "5433:5432"

# Option 2: Stop conflicting service
# Find process using port
netstat -ano | findstr :5432
# Kill process (replace PID)
taskkill /PID <PID> /F
```

## Next Steps

After completing setup:

1. **Explore Django Admin**: http://localhost:8001/admin
   - Create more tenants
   - Add medicines to catalog
   - Manage staff permissions

2. **Test APIs**: http://localhost:8000/docs
   - Interactive Swagger documentation
   - Test all endpoints

3. **Phase 2 Implementation**:
   - Complete order processing logic
   - Implement prescription upload to S3
   - Add inventory management APIs

4. **Phase 3 Implementation**:
   - Build React PWA pharmacy dashboard
   - Implement offline sync
   - Create React Native mobile app

## Development Workflow

1. **Make code changes** in `services/django/` or `services/fastapi/`
2. **Hot reload**: Both services auto-reload on file changes
3. **Run tests**: `docker-compose exec fastapi pytest`
4. **Commit changes**: `git add .` && `git commit -m "message"`

## Support

For issues or questions:
- Check logs: `docker-compose logs -f`
- Review documentation: `README.md`
- Check implementation plan: `.claude/plans/hidden-squishing-widget.md`

---

**Version**: 1.0.0
**Last Updated**: 2026-01-08

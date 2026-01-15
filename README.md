# High-Volume Reimbursement Processing System

A production-level microservices-based reimbursement processing system with Django, Node.js, React, and comprehensive testing.

## 🏗️ Architecture

### System Components

```
┌─────────────┐     ┌─────────────┐     ┌──────────────┐
│   React     │────▶│   Django    │────▶│    MySQL     │
│  Frontend   │     │   Backend   │     │   Database   │
└─────────────┘     └─────────────┘     └──────────────┘
                           │
                           ├────▶┌──────────────┐
                           │     │   Celery     │
                           │     │   Workers    │
                           │     └──────────────┘
                           │
                           ├────▶┌──────────────┐
                           │     │    Redis     │
                           │     │ Broker/Cache │
                           │     └──────────────┘
                           │
                           └────▶┌──────────────┐
                                 │  Validation  │
                                 │   Service    │
                                 └──────────────┘
```

### Technology Stack

**Backend (Django):**
- Django 4.2+ with Django REST Framework
- MySQL 8.0 for data persistence
- Celery + Redis for async processing
- Pandas for CSV processing
- Gunicorn as WSGI server

**Validation Service (Node.js):**
- Express.js framework
- TypeScript for type safety
- Rules engine for validation logic
- Stateless microservice design

**Frontend (React):**
- React 18 with Hooks
- Tailwind CSS for styling
- Lucide React for icons
- Real-time status updates

**Infrastructure:**
- Docker & Docker Compose
- Nginx for reverse proxy
- Kubernetes manifests (future deployment)

## 🚀 Quick Start

### Prerequisites

- Docker & Docker Compose
- Git
- 4GB+ RAM recommended
- 10GB+ disk space

### Installation

1. **Clone the repository:**
```bash
git clone <repository-url>
cd reimbursement-system
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your settings
```

3. **Build and start services:**
```bash
make build
make up
```

4. **Run migrations:**
```bash
make migrate
```

5. **Create superuser:**
```bash
make createsuperuser
```

6. **Access the application:**
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000/api
- Admin Panel: http://localhost:8000/admin
- Validation Service: http://localhost:3001

## 📋 Features

### Core Functionality

#### 1. **Chunked File Processing**
- Process CSV files up to 100MB
- Memory-efficient streaming (1000 rows/chunk)
- Real-time progress tracking
- Handles malformed data gracefully

```python
# Example: Processing large file
processor = FileProcessorService(batch)
result = processor.process_file(file_path)
```

#### 2. **Validation Engine**
- Rule-based validation system
- Configurable validation rules
- Category-specific rules
- Department-specific limits

**Built-in Rules:**
- Amount limits (global and category-specific)
- Date range validation (max 90 days old)
- Future date prevention
- Receipt requirements
- Department-category combinations

#### 3. **Idempotent APIs**
- Safe retry mechanism
- Duplicate detection via idempotency keys
- Prevents duplicate processing

```bash
# Example: Idempotent upload
curl -X POST http://localhost:8000/api/reimbursements/batches/upload/ \
  -H "Authorization: Bearer <token>" \
  -F "file=@reimbursements.csv" \
  -F "idempotency_key=upload_$(date +%s)"
```

#### 4. **Batch Processing & Status Tracking**
- Async processing via Celery
- Real-time status updates
- Progress percentage calculation
- Detailed error reporting

**Batch Statuses:**
- `PENDING`: Initial state
- `PROCESSING`: File being processed
- `VALIDATING`: Records being validated
- `COMPLETED`: All records processed
- `FAILED`: Processing error occurred
- `PARTIALLY_COMPLETED`: Some records failed

#### 5. **Dead Letter Queue**
- Automatic retry with exponential backoff
- Max 3 retry attempts
- Failed tasks moved to DLQ
- Manual intervention capability

```python
# Celery retry configuration
autoretry_for = (Exception,)
retry_kwargs = {'max_retries': 3}
retry_backoff = True
retry_backoff_max = 600  # 10 minutes
retry_jitter = True
```

#### 6. **Transaction Management**
- ACID compliance
- Atomic operations
- Rollback on failure
- Database-level constraints

```python
@transaction.atomic
def approve_records(record_ids):
    records = ReimbursementRecord.objects.select_for_update().filter(
        id__in=record_ids
    )
    # All or nothing
```

#### 7. **Query Optimization**
- Strategic database indexing
- Bulk operations
- Query result caching
- Select/prefetch related

**Indexes:**
```python
indexes = [
    models.Index(fields=['status', 'created_at']),
    models.Index(fields=['employee_id', 'status']),
    models.Index(fields=['batch', 'status']),
]
```

## 📊 API Documentation

### Authentication

All API endpoints require authentication via JWT tokens.

```bash
# Obtain token
curl -X POST http://localhost:8000/api/auth/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "admin", "password": "your_password"}'

# Use token
curl -H "Authorization: Bearer <your_token>" \
  http://localhost:8000/api/reimbursements/batches/
```

### Endpoints

#### Batches

**List Batches**
```
GET /api/reimbursements/batches/
Query params: ?status=PROCESSING&uploaded_by=<user_id>
```

**Upload File**
```
POST /api/reimbursements/batches/upload/
Body: multipart/form-data
  - file: CSV file
  - idempotency_key: Unique key
```

**Get Batch Details**
```
GET /api/reimbursements/batches/<batch_id>/
```

**Get Batch Records**
```
GET /api/reimbursements/batches/<batch_id>/records/
Query params: ?status=VALID&department=IT
```

#### Records

**List Records**
```
GET /api/reimbursements/records/
Query params: ?status=APPROVED&employee_id=EMP001
```

**Approve Records**
```
POST /api/reimbursements/records/approve/
Body: {"record_ids": ["<uuid1>", "<uuid2>"]}
```

**Mark as Paid**
```
POST /api/reimbursements/records/mark-paid/
Body: {
  "record_ids": ["<uuid1>"],
  "payment_reference": "PAY123456"
}
```

#### Dashboard

**Get Statistics**
```
GET /api/reimbursements/dashboard/stats/
Response: {
  "total_batches": 10,
  "pending_approval": 150,
  "approved_records": 300,
  "total_amount_approved": "50000.00"
}
```

#### Export

**Create Export Job**
```
POST /api/reimbursements/export/
Body: {
  "export_type": "APPROVED",
  "filters": {
    "date_from": "2024-01-01",
    "department": "IT"
  }
}
```

**Get Export Status**
```
GET /api/reimbursements/export/<job_id>/
```

## 🧪 Testing

### Run All Tests

```bash
# Backend tests with coverage
make test-backend

# Validation service tests
make test-validation

# Integration tests
docker-compose -f docker/docker-compose.yml exec backend pytest tests/integration/

# Load tests
make load-test
```

### Test Coverage

The project includes comprehensive tests:

- **Unit Tests**: Models, serializers, services
- **Integration Tests**: API endpoints, workflows
- **Load Tests**: Performance under high volume
- **E2E Tests**: Complete user flows

```bash
# Generate coverage report
docker-compose exec backend pytest --cov=apps --cov-report=html
# View report at htmlcov/index.html
```

### Sample Test Data

```bash
# Generate sample CSV
make generate-sample-csv

# Seed database
make seed
```

## 🔧 Development

### Local Development Setup

```bash
# Start development environment
make dev

# Watch logs
make logs

# Access Django shell
make shell

# Create migrations
make makemigrations

# Run migrations
make migrate
```

### Code Quality

```bash
# Lint code
make lint

# Format code
make format

# Type checking
docker-compose exec validation-service npm run type-check
```

### Database Management

```bash
# Backup database
make db-backup

# Restore database
make db-restore FILE=backup.sql

# Access MySQL CLI
docker-compose exec db mysql -u root -p
```

## 📁 Project Structure

```
reimbursement-system/
├── backend/
│   ├── core/                    # Django project
│   │   ├── apps/
│   │   │   └── reimbursements/
│   │   │       ├── models.py          # Database models
│   │   │       ├── serializers.py     # DRF serializers
│   │   │       ├── views.py           # API views
│   │   │       ├── tasks.py           # Celery tasks
│   │   │       ├── services/          # Business logic
│   │   │       └── tests/             # Test suite
│   │   ├── config/                    # Django settings
│   │   └── requirements/              # Dependencies
│   │
│   └── validation-service/      # Node.js microservice
│       ├── src/
│       │   ├── controllers/
│       │   ├── services/
│       │   ├── rules/
│       │   └── tests/
│       └── package.json
│
├── frontend/                    # React application
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   └── package.json
│
├── docker/                      # Docker configuration
│   ├── docker-compose.yml
│   └── nginx/
│
├── tests/                       # Integration tests
│   ├── integration/
│   └── load/
│
├── docs/                        # Documentation
├── Makefile                     # Development commands
└── README.md
```

## 🔐 Security

### Best Practices Implemented

1. **Authentication & Authorization**
   - JWT token-based authentication
   - Role-based access control
   - User permissions

2. **Data Protection**
   - SQL injection prevention (ORM)
   - XSS protection (React)
   - CSRF tokens
   - Secure headers (Helmet.js)

3. **API Security**
   - Rate limiting
   - Request validation
   - Idempotency keys
   - CORS configuration

4. **Infrastructure**
   - Non-root Docker containers
   - Environment variables for secrets
   - Database connection pooling
   - Encrypted connections

### Environment Variables

Required environment variables:

```bash
# Database
DB_NAME=reimbursement_db
DB_USER=reimbursement_user
DB_PASSWORD=secure_password
DB_ROOT_PASSWORD=root_password

# Django
SECRET_KEY=your-secret-key
DEBUG=False
ALLOWED_HOSTS=yourdomain.com

# Redis
REDIS_URL=redis://redis:6379/0

# Services
VALIDATION_SERVICE_URL=http://validation-service:3001
```

## 📈 Performance Optimization

### Database Optimization

1. **Indexing Strategy**
   - Status + timestamp indexes
   - Foreign key indexes
   - Composite indexes for common queries

2. **Query Optimization**
   - Bulk operations (bulk_create, bulk_update)
   - Select/prefetch related
   - Only() for field selection
   - Database connection pooling

3. **Caching**
   - Redis for frequently accessed data
   - Query result caching
   - API response caching

### Application Performance

1. **Async Processing**
   - Celery for heavy operations
   - Multiple worker queues
   - Task prioritization

2. **File Processing**
   - Streaming CSV reading
   - Chunked processing (1000 rows)
   - Memory-efficient operations

3. **API Performance**
   - Pagination (default: 50 items)
   - Response compression
   - Efficient serialization

## 🚀 Deployment

### Production Deployment

#### Docker Compose (Simple)

```bash
# Use production compose file
docker-compose -f docker/docker-compose.prod.yml up -d

# Or using Makefile
make deploy-prod
```

#### Kubernetes (Recommended for Scale)

```bash
# Apply Kubernetes manifests
kubectl apply -f k8s/

# Check deployment status
kubectl get pods -n reimbursement-system

# View logs
kubectl logs -f deployment/backend -n reimbursement-system
```

### Environment-Specific Settings

**Development:**
- DEBUG=True
- Local file storage
- SQLite for quick testing (optional)

**Staging:**
- DEBUG=False
- S3 for file storage
- MySQL database
- Limited resources

**Production:**
- DEBUG=False
- S3/Cloud storage
- MySQL with replication
- Auto-scaling enabled
- Monitoring & logging

### Monitoring & Logging

**Application Monitoring:**
```bash
# Celery Flower (Task monitoring)
make celery-flower
# Access at http://localhost:5555
```

**Log Aggregation:**
- Centralized logging with ELK stack
- Application logs in JSON format
- Error tracking with Sentry

**Health Checks:**
```bash
make check-health
```

## 🐛 Troubleshooting

### Common Issues

**1. Database connection errors**
```bash
# Check database is running
docker-compose ps db

# Check database logs
docker-compose logs db

# Reset database
make clean
make up
make migrate
```

**2. Celery tasks not processing**
```bash
# Check worker status
docker-compose logs celery_worker

# Restart workers
docker-compose restart celery_worker

# Check Redis connection
make redis-cli
> PING
```

**3. File upload fails**
```bash
# Check file permissions
ls -la backend/core/media/

# Check disk space
df -h

# Increase upload size limit
# Edit nginx.conf: client_max_body_size
```

**4. Validation service not responding**
```bash
# Check service status
curl http://localhost:3001/health

# Restart service
docker-compose restart validation-service

# Check logs
docker-compose logs validation-service
```

## 📝 CSV File Format

### Required Columns

```csv
employee_id,employee_name,employee_email,department,category,amount,currency,date_of_expense,description
EMP001,John Doe,john@example.com,IT,SUPPLIES,150.00,USD,2024-01-15,Office supplies
EMP002,Jane Smith,jane@example.com,HR,TRAVEL,1500.00,USD,2024-01-10,Conference travel
```

### Optional Columns
- `receipt_number`: Receipt reference
- `project_code`: Project allocation

### Validation Rules

| Rule | Description |
|------|-------------|
| Max Amount | $10,000 per reimbursement |
| Travel Max | $5,000 for travel expenses |
| Meals Max | $100 for meals |
| Date Range | Must be within last 90 days |
| Receipt Required | For amounts over $50 |
| Future Dates | Not allowed |

## 📄 Version

V 1.0.0

## 📄 License

This project is licensed under the MIT License - see [LICENSE](LICENSE) file.

## 📞 Support

For issues and questions:
- Create an issue on GitHub
- Email: reachhasaan@gmail.com
- Slack: #reimbursement-system

## 🗺️ Roadmap Future

- [ ] Email notifications
- [ ] Approval workflows
- [ ] Multi-currency support
- [ ] Advanced analytics dashboard
- [ ] Mobile app (React Native)
- [ ] OCR for receipt scanning
- [ ] Integration with payroll systems
- [ ] Blockchain audit trail

## Fix/Troubleshoot

Option 1: Install make on Windows (Recommended if you want minimal changes)
Using Chocolatey (fastest)
```bash
choco install make
```

Restart PyCharm after installation.

Verify:
```bash
make --version
```
Using MSYS2 (more complete Unix tooling)

Install MSYS2

Open MSYS2 MinGW64

Run:
```bash
pacman -S make
```

Then add MSYS2 bin to PATH, e.g.:
```bash
C:\msys64\mingw64\bin
```
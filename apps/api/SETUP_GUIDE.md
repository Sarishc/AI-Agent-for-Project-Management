# Setup Guide for PM Agent API

This guide walks you through setting up and running the PM Agent API with the new database schema.

## Prerequisites

- Python 3.11+
- PostgreSQL 14+ with pgvector extension
- Redis 7+
- Virtual environment tool (venv or conda)

## Step-by-Step Setup

### 1. Start Infrastructure

From the project root:

```bash
# Start PostgreSQL and Redis using Docker Compose
npm run docker:up

# Or manually:
docker-compose -f infra/docker-compose.yml up -d

# Verify services are running
docker ps
```

You should see `pm-agent-postgres` and `pm-agent-redis` containers running.

### 2. Set Up Python Environment

```bash
cd apps/api

# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies (optional)
pip install -r requirements-dev.txt
```

### 3. Configure Environment

```bash
# Copy the example environment file
cp api.env.example .env

# Edit .env if needed (default values should work with Docker setup)
# The default DATABASE_URL and REDIS_URL are configured for Docker
```

### 4. Run Database Migrations

```bash
# Apply all migrations to create the database schema
alembic upgrade head
```

This will create the following tables:
- `users` - User information
- `projects` - Project information
- `tasks` - Task/work items
- `task_dependencies` - Task dependency relationships
- `events` - Raw ingested events
- `audit_logs` - Audit trail of all changes

### 5. Start the API Server

```bash
# Start the development server with auto-reload
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# Or use the npm script from project root:
# npm run dev:api
```

The API will be available at:
- **API**: http://localhost:8000
- **Interactive Docs (Swagger)**: http://localhost:8000/docs
- **Alternative Docs (ReDoc)**: http://localhost:8000/redoc
- **OpenAPI Schema**: http://localhost:8000/openapi.json

## Verify Installation

### 1. Check Health Endpoint

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2024-12-26T14:30:00.000000",
  "app_name": "PM Agent API",
  "version": "1.0.0",
  "environment": "development",
  "checks": {
    "database": "healthy",
    "api": "healthy"
  }
}
```

### 2. Test API Endpoints

Visit http://localhost:8000/docs to access the interactive API documentation.

Try creating a project:

```bash
curl -X POST "http://localhost:8000/projects" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Project",
    "description": "My first project"
  }'
```

### 3. Verify Database

Connect to the database to verify tables were created:

```bash
psql -h localhost -p 5432 -U pmuser -d pmdb
# Password: pmpassword

# List tables
\dt

# Should show:
# - users
# - projects
# - tasks
# - task_dependencies
# - events
# - audit_logs
# - alembic_version
```

## Testing the API

### Create a Complete Workflow

```bash
# 1. Create a project
PROJECT_ID=$(curl -s -X POST "http://localhost:8000/projects" \
  -H "Content-Type: application/json" \
  -d '{"name": "Website Redesign", "description": "Q1 2024"}' | jq -r '.id')

# 2. Create tasks
TASK1_ID=$(curl -s -X POST "http://localhost:8000/tasks" \
  -H "Content-Type: application/json" \
  -d "{\"project_id\": $PROJECT_ID, \"title\": \"Design mockups\", \"priority\": \"high\"}" | jq -r '.id')

TASK2_ID=$(curl -s -X POST "http://localhost:8000/tasks" \
  -H "Content-Type: application/json" \
  -d "{\"project_id\": $PROJECT_ID, \"title\": \"Implement frontend\", \"priority\": \"medium\"}" | jq -r '.id')

# 3. Add task dependency (Task 2 depends on Task 1)
curl -X POST "http://localhost:8000/tasks/$TASK2_ID/dependencies/$TASK1_ID"

# 4. View tasks for the project
curl "http://localhost:8000/tasks?project_id=$PROJECT_ID"

# 5. View audit logs
curl "http://localhost:8000/audit?limit=10"
```

## Project Structure

```
apps/api/
├── src/
│   ├── models/           # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── task.py
│   │   ├── event.py
│   │   └── audit_log.py
│   ├── schemas/          # Pydantic validation schemas
│   │   ├── user.py
│   │   ├── project.py
│   │   ├── task.py
│   │   └── audit_log.py
│   ├── services/         # Business logic layer
│   │   ├── user_service.py
│   │   ├── project_service.py
│   │   ├── task_service.py
│   │   └── audit_service.py
│   ├── routers/          # API endpoint definitions
│   │   ├── health.py
│   │   ├── projects.py
│   │   ├── tasks.py
│   │   └── audit.py
│   ├── config.py         # Application configuration
│   ├── database.py       # Database connection setup
│   ├── logging_config.py # Structured logging setup
│   └── main.py           # FastAPI application
├── alembic/              # Database migrations
│   └── versions/
│       └── 2024_12_26_1430-001_initial_schema.py
├── SCHEMA.md             # Database schema documentation
└── SETUP_GUIDE.md        # This file
```

## Common Issues

### Issue: "alembic command not found"

Solution:
```bash
# Make sure you're in the virtual environment
source venv/bin/activate
pip install alembic
```

### Issue: "Can't connect to database"

Solution:
```bash
# Check if PostgreSQL container is running
docker ps | grep postgres

# Check PostgreSQL logs
docker logs pm-agent-postgres

# Verify connection settings in .env file
cat .env | grep DATABASE_URL
```

### Issue: "Port 8000 already in use"

Solution:
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process or use a different port
uvicorn src.main:app --reload --port 8001
```

## Development Workflow

### Making Schema Changes

1. Modify the SQLAlchemy models in `src/models/`
2. Create a new migration:
   ```bash
   alembic revision --autogenerate -m "description of changes"
   ```
3. Review the generated migration in `alembic/versions/`
4. Apply the migration:
   ```bash
   alembic upgrade head
   ```

### Code Quality

```bash
# Format code
black src/
isort src/

# Type checking
mypy src/

# Linting
flake8 src/

# Run all quality checks
black src/ && isort src/ && mypy src/ && flake8 src/
```

## Next Steps

1. Implement authentication and authorization
2. Add user management endpoints
3. Implement webhook receivers for external integrations
4. Add real-time notifications with WebSockets
5. Implement AI agent features for task management
6. Add comprehensive test suite

## Documentation

- **API Documentation**: http://localhost:8000/docs
- **Schema Documentation**: [SCHEMA.md](SCHEMA.md)
- **Project README**: [README.md](README.md)

## Support

For issues or questions, refer to:
- API logs: Check terminal output or logs directory
- Database logs: `docker logs pm-agent-postgres`
- Redis logs: `docker logs pm-agent-redis`


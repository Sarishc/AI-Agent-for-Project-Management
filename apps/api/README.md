# PM Agent API

FastAPI-based backend for the PM Agent application.

## Features

- **FastAPI** with async/await support
- **SQLAlchemy** ORM with async support
- **Alembic** for database migrations
- **Pydantic Settings** for configuration management
- **Structured Logging** with structlog
- **PostgreSQL** with pgvector extension
- **Redis** for caching and queues
- **Type Safety** with mypy
- **Code Quality** with black, isort, flake8

## Project Structure

```
apps/api/
├── src/
│   ├── __init__.py
│   ├── main.py              # FastAPI application entry point
│   ├── config.py            # Pydantic settings
│   ├── database.py          # Database configuration
│   ├── logging_config.py    # Structured logging setup
│   ├── models/              # SQLAlchemy models
│   │   ├── __init__.py
│   │   └── base.py          # Base model mixins
│   └── routers/             # API endpoints
│       ├── __init__.py
│       └── health.py        # Health check endpoints
├── alembic/                 # Database migrations
│   ├── versions/
│   └── env.py
├── tests/                   # Test suite
├── requirements.txt         # Production dependencies
├── requirements-dev.txt     # Development dependencies
├── alembic.ini             # Alembic configuration
└── pyproject.toml          # Tool configuration

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Redis 7+

### Installation

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt  # For development
```

3. Copy `.env.example` to `.env` and update the values:
```bash
cp .env.example .env
```

4. Run database migrations:
```bash
alembic upgrade head
```

## Running

### Development Server

You need **3 terminals** for full functionality:

**Terminal 1: API Server**
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2: Celery Worker (Background Jobs)**
```bash
celery -A src.celery_app worker --loglevel=info
```

**Terminal 3: Celery Beat (Scheduler)**
```bash
celery -A src.celery_app beat --loglevel=info
```

**Optional: Flower (Task Monitoring UI)**
```bash
celery -A src.celery_app flower --port=5555
```

The services will be available at:
- API: http://localhost:8000
- Interactive docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Flower (if running): http://localhost:5555

## Database Migrations

### Create a new migration

```bash
alembic revision --autogenerate -m "description of changes"
```

### Apply migrations

```bash
alembic upgrade head
```

### Rollback migrations

```bash
alembic downgrade -1  # Rollback one migration
alembic downgrade base  # Rollback all migrations
```

## Code Quality

### Format code

```bash
black src/
isort src/
```

### Lint code

```bash
flake8 src/
mypy src/
```

### Run tests

```bash
pytest
pytest --cov=src  # With coverage
```

## Features

- **Project & Task Management**: Full CRUD operations for projects and tasks
- **GitHub Integration**: Sync PRs, issues, and comments from GitHub
- **Audit Logging**: Track all changes and actions
- **Background Jobs**: Celery-based scheduled synchronization
- **AI-Powered Reports**: Generate intelligent status reports using LLMs

## API Endpoints

### AI Reports

- `POST /projects/{id}/reports?days=7` - Generate AI-powered status report
- `GET /projects/{id}/reports/latest` - Get the most recent report
- `GET /projects/{id}/reports` - List all reports for a project
- `GET /projects/{id}/reports/{report_id}` - Get a specific report

For detailed information, see [AI_AGENT_QUICK_START.md](../../AI_AGENT_QUICK_START.md).

### Health Checks

- `GET /` - Root endpoint with API information
- `GET /health` - Comprehensive health check
- `GET /health/ready` - Readiness probe (for Kubernetes)
- `GET /health/live` - Liveness probe (for Kubernetes)

### Projects

- `POST /projects` - Create a new project
- `GET /projects` - List all projects (paginated)
- `GET /projects/{project_id}` - Get a specific project
- `PUT /projects/{project_id}` - Update a project
- `DELETE /projects/{project_id}` - Delete a project

### Tasks

- `POST /tasks` - Create a new task
- `GET /tasks` - List tasks with optional filters (project_id, status, assignee_id, priority)
- `GET /tasks/{task_id}` - Get a specific task
- `PUT /tasks/{task_id}` - Update a task
- `DELETE /tasks/{task_id}` - Delete a task
- `POST /tasks/{task_id}/dependencies/{depends_on_task_id}` - Add task dependency
- `DELETE /tasks/{task_id}/dependencies/{depends_on_task_id}` - Remove task dependency

### Audit Logs

- `GET /audit` - Get recent audit logs with filters
- `GET /audit/entity/{entity_type}/{entity_id}` - Get complete audit history for an entity

### GitHub Integration

- `POST /integrations/github/ingest` - Ingest GitHub pull requests
  - Query params: `repo` (owner/repo), `state` (open/closed/all), `hours` (updated since)
- `POST /integrations/github/ingest/issues` - Ingest GitHub issues
- `POST /integrations/github/ingest/batch` - Batch ingest multiple repos
- `POST /integrations/github/webhook` - Webhook receiver for real-time updates
- `POST /integrations/github/sync-to-github` - Sync task changes back to GitHub
- `GET /integrations/github/health` - Check GitHub integration health

### Integration Config (Automated Sync)

- `POST /integrations/github/config` - Add repo to automated sync schedule
- `GET /integrations/github/config` - List all sync configs
- `PUT /integrations/github/config/{id}` - Update sync config
- `DELETE /integrations/github/config/{id}` - Remove from sync schedule
- `POST /integrations/github/config/{id}/sync-now` - Trigger immediate sync

See [SCHEMA.md](SCHEMA.md) for detailed schema documentation.
See [GITHUB_INTEGRATION.md](GITHUB_INTEGRATION.md) for GitHub integration guide.
See [CELERY_BACKGROUND_JOBS.md](../../../CELERY_BACKGROUND_JOBS.md) for background jobs guide.

## Environment Variables

See `.env.example` for all available environment variables.


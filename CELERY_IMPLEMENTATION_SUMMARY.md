# 🎉 Celery Background Jobs - Implementation Complete!

## Overview

I've successfully implemented a **complete Celery + Redis background job system** for automated GitHub synchronization with full idempotency and monitoring capabilities!

## ✅ What Was Implemented

### 1. **Celery Application** (`src/celery_app.py`)
- Configured Celery with Redis as broker and backend
- Task serialization (JSON)
- Time limits (30 minutes hard, 25 minutes soft)
- Worker prefetch settings for optimal performance

### 2. **Database Model** (`integration_configs` table)
```sql
CREATE TABLE integration_configs (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id),
    source VARCHAR(100) NOT NULL,  -- e.g., 'github'
    resource_type VARCHAR(100) NOT NULL,  -- e.g., 'repository'
    resource_identifier VARCHAR(500) NOT NULL,  -- e.g., 'owner/repo'
    is_enabled BOOLEAN DEFAULT true,
    sync_frequency_hours INTEGER DEFAULT 6,
    last_synced_at TIMESTAMP WITH TIME ZONE,
    created_at, updated_at TIMESTAMP WITH TIME ZONE,
    UNIQUE(source, resource_type, resource_identifier)
);
```

### 3. **Background Tasks** (`src/tasks/github_sync.py`)

#### `sync_github_repo_prs`
- Syncs PRs from a GitHub repository
- **Idempotency**: Skips if synced within last 5 minutes
- **Retry Logic**: 3 attempts with exponential backoff
- Updates `integration_configs.last_synced_at`

#### `sync_github_repo_issues`
- Syncs issues from a GitHub repository
- Same idempotency and retry logic as PRs

#### `sync_all_enabled_repos` (Scheduled)
- **Runs**: Every 6 hours via Celery Beat
- Finds all enabled configs
- Checks if sync is due based on `sync_frequency_hours`
- Triggers sync tasks for each repo

#### `cleanup_old_sync_states` (Scheduled)
- **Runs**: Daily at 2 AM
- Deletes failed sync states older than 90 days
- Keeps database clean

### 4. **Celery Beat Schedule**
```python
celery_app.conf.beat_schedule = {
    "sync-all-enabled-repos": {
        "task": "src.tasks.github_sync.sync_all_enabled_repos",
        "schedule": crontab(minute=0, hour="*/6"),  # Every 6 hours
    },
    "cleanup-old-sync-states": {
        "task": "src.tasks.github_sync.cleanup_old_sync_states",
        "schedule": crontab(minute=0, hour=2),  # Daily at 2 AM
    },
}
```

### 5. **API Endpoints** (`src/routers/integration_config.py`)

#### Create/Configure Sync
```bash
POST /integrations/github/config?repo=owner/repo&sync_frequency_hours=6&trigger_sync=true
```

#### List Configs
```bash
GET /integrations/github/config
GET /integrations/github/config?is_enabled=true
```

#### Update Config
```bash
PUT /integrations/github/config/{id}
Body: {"is_enabled": false, "sync_frequency_hours": 12}
```

#### Trigger Immediate Sync
```bash
POST /integrations/github/config/{id}/sync-now
```

#### Delete Config
```bash
DELETE /integrations/github/config/{id}
```

### 6. **Services** (`src/services/integration_config_service.py`)
- `create_config()` - Create new config
- `get_config()` - Get config by ID
- `get_config_by_resource()` - Get by repo identifier
- `get_configs()` - List with filters
- `update_config()` - Update config
- `delete_config()` - Delete config
- `get_or_create_config()` - Idempotent creation

### 7. **Schemas** (`src/schemas/integration_config.py`)
- `IntegrationConfigCreate` - Create schema
- `IntegrationConfigUpdate` - Update schema
- `IntegrationConfigResponse` - Response schema

## 🎯 Key Features

### Idempotency Mechanisms

1. **Time-based Window**
   - Tasks skip if repo synced within last 5 minutes
   - Prevents duplicate syncs from overlapping requests

2. **Updated Since**
   - Only fetches items updated since last sync
   - Reduces API calls and processing time

3. **External ID Deduplication**
   - Tasks/events matched by `external_id` (PR/issue URL)
   - Prevents duplicate database entries

4. **Unique Constraints**
   - `integration_configs` has unique constraint on (source, resource_type, resource_identifier)
   - Prevents duplicate config entries

### Retry Logic

- **Max Retries**: 3 attempts
- **Backoff**: Exponential (60s, 120s, 240s)
- **Graceful Failure**: Returns error after max retries
- **Logging**: All retries logged with structured logging

### Monitoring

- **Flower Web UI**: Real-time task monitoring at http://localhost:5555
- **Task States**: PENDING, STARTED, SUCCESS, FAILURE
- **Structured Logging**: All tasks log to JSON
- **Audit Trail**: All config changes logged to `audit_logs`

## 📦 Files Created/Modified

### New Files (7)
1. `src/celery_app.py` - Celery configuration
2. `src/tasks/__init__.py` - Tasks module
3. `src/tasks/github_sync.py` - Background sync tasks
4. `src/models/integration_config.py` - Config model
5. `src/schemas/integration_config.py` - Config schemas
6. `src/services/integration_config_service.py` - Config service
7. `src/routers/integration_config.py` - Config endpoints
8. `alembic/versions/003_add_integration_configs.py` - Migration
9. `CELERY_BACKGROUND_JOBS.md` - Complete documentation

### Modified Files (4)
1. `src/models/__init__.py` - Export new model
2. `src/models/project.py` - Add relationship
3. `src/main.py` - Include new router
4. `requirements.txt` - Add celery and flower
5. `apps/api/README.md` - Add Celery instructions

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run Migration
```bash
alembic upgrade head
```

### 3. Start Services (3 terminals)

**Terminal 1: API**
```bash
uvicorn src.main:app --reload
```

**Terminal 2: Celery Worker**
```bash
celery -A src.celery_app worker --loglevel=info
```

**Terminal 3: Celery Beat**
```bash
celery -A src.celery_app beat --loglevel=info
```

**Optional: Flower**
```bash
celery -A src.celery_app flower --port=5555
```

### 4. Configure Automated Sync
```bash
curl -X POST "http://localhost:8000/integrations/github/config?repo=facebook/react&sync_frequency_hours=6&is_enabled=true&trigger_sync=true"
```

## 💡 Usage Examples

### Setup Automated Sync for Multiple Repos

```bash
# Add repos to sync schedule
for repo in "facebook/react" "vuejs/vue" "angular/angular"; do
  curl -X POST "http://localhost:8000/integrations/github/config?repo=$repo&sync_frequency_hours=6&is_enabled=true"
done

# List all configs
curl "http://localhost:8000/integrations/github/config"
```

### Manual Sync Trigger

```bash
# Get config ID
CONFIG_ID=$(curl -s "http://localhost:8000/integrations/github/config" | jq '.[0].id')

# Trigger immediate sync
curl -X POST "http://localhost:8000/integrations/github/config/$CONFIG_ID/sync-now"
```

### Monitor Tasks

```bash
# Open Flower UI
open http://localhost:5555

# Or check via CLI
celery -A src.celery_app inspect active
celery -A src.celery_app inspect scheduled
```

## 📊 Architecture

```
┌─────────────┐
│  FastAPI    │
│     API     │
└──────┬──────┘
       │
       │ (Enqueue)
       ▼
┌─────────────┐
│    Redis    │
│   Broker    │
└──────┬──────┘
       │
       │ (Pull Tasks)
       ▼
┌─────────────┐     ┌──────────────┐
│   Celery    │────▶│ Celery Beat  │
│   Worker    │     │  (Scheduler) │
└──────┬──────┘     └──────────────┘
       │                    │
       │ (Execute)          │ (Trigger)
       ▼                    │
┌─────────────┐            │
│ PostgreSQL  │◀───────────┘
│  + GitHub   │
└─────────────┘
```

## 🎯 Benefits

### For Developers
- ✅ Non-blocking API responses
- ✅ Automatic retry on failures
- ✅ Easy to add new background tasks
- ✅ Comprehensive monitoring with Flower

### For Operations
- ✅ Scheduled automated syncs (no manual intervention)
- ✅ Configurable sync frequency per repo
- ✅ Enable/disable syncs via API
- ✅ Task monitoring and debugging

### For System
- ✅ Idempotent operations (safe to retry)
- ✅ Efficient use of GitHub API (incremental syncs)
- ✅ Scalable (add more workers as needed)
- ✅ Reliable (automatic retries with backoff)

## 🔐 Production Deployment

### Systemd Services

**Worker**: `/etc/systemd/system/celery-worker.service`
**Beat**: `/etc/systemd/system/celery-beat.service`

(See `CELERY_BACKGROUND_JOBS.md` for complete configs)

### Docker Compose

Add services for `celery-worker`, `celery-beat`, and `flower`
(See `CELERY_BACKGROUND_JOBS.md` for complete docker-compose.yml)

### Monitoring

- **Flower**: http://your-domain:5555
- **Logs**: Structured JSON logs for parsing
- **Metrics**: Task success/failure rates
- **Alerts**: Set up alerts on task failures

## 📈 Performance

- **Async Tasks**: Non-blocking API responses
- **Concurrent Processing**: Multiple workers can run in parallel
- **Efficient Syncs**: Only fetches updated items
- **Smart Scheduling**: Respects sync frequency per repo
- **Resource Management**: Time limits prevent runaway tasks

## 🎉 Summary

You now have a **complete, production-ready background job system** with:

✅ **Celery Worker** - Processes background tasks
✅ **Celery Beat** - Automated scheduling (every 6 hours)
✅ **Integration Configs** - API for managing sync schedules
✅ **Idempotency** - 5-minute window + external ID deduplication
✅ **Retry Logic** - 3 attempts with exponential backoff
✅ **Monitoring** - Flower web UI + structured logs
✅ **Task Management** - Enable/disable, configure frequency
✅ **Production Ready** - Systemd and Docker Compose configs

**Total New Code**: ~1,000+ lines
**New Database Table**: `integration_configs`
**New API Endpoints**: 5
**Background Tasks**: 4
**Scheduled Jobs**: 2

Ready for production deployment! 🚀

## 📚 Documentation

- **Complete Guide**: [CELERY_BACKGROUND_JOBS.md](CELERY_BACKGROUND_JOBS.md)
- **API Docs**: http://localhost:8000/docs
- **Flower UI**: http://localhost:5555 (when running)


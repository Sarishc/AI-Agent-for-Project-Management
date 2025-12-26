# Celery Background Jobs - Complete Guide

## Overview

The PM Agent API now includes **Celery** for background job processing with **Redis** as the message broker. This enables:

- **Automated GitHub Sync** - Scheduled syncs every 6 hours
- **Background Processing** - Non-blocking API responses
- **Retry Logic** - Automatic retries with exponential backoff
- **Idempotency** - Prevents duplicate syncs
- **Task Monitoring** - Track job status with Flower

## Architecture

```
FastAPI API
    ↓
Redis (Broker)
    ↓
Celery Worker(s)
    ↓
PostgreSQL
    ↓
GitHub API
```

## Setup

### 1. Install Dependencies

Already included in `requirements.txt`:
```bash
celery[redis]==5.3.6
flower==2.0.1
```

### 2. Ensure Redis is Running

```bash
# Check if Redis is running
docker ps | grep redis

# Or start with docker-compose
docker-compose -f infra/docker-compose.yml up -d redis
```

### 3. Run Database Migration

```bash
cd apps/api
alembic upgrade head
```

This creates the `integration_configs` table.

## Running Locally

You need **3 terminals** running simultaneously:

### Terminal 1: API Server
```bash
cd apps/api
source venv/bin/activate
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Terminal 2: Celery Worker
```bash
cd apps/api
source venv/bin/activate
celery -A src.celery_app worker --loglevel=info
```

**Options:**
- `--concurrency=4` - Number of worker processes (default: CPU count)
- `--pool=solo` - Use single-threaded pool (good for development on Mac)
- `-Q default,priority` - Listen to specific queues

### Terminal 3: Celery Beat (Scheduler)
```bash
cd apps/api
source venv/bin/activate
celery -A src.celery_app beat --loglevel=info
```

### Optional: Flower (Web UI for Monitoring)
```bash
cd apps/api
source venv/bin/activate
celery -A src.celery_app flower --port=5555
```

Then visit: http://localhost:5555

## Background Tasks

### 1. `sync_github_repo_prs`

Syncs pull requests from a GitHub repository.

**Features:**
- Idempotency: Skips if synced within last 5 minutes
- Retry: 3 attempts with exponential backoff
- Updates `integration_configs.last_synced_at`

**Usage:**
```python
from src.tasks.github_sync import sync_github_repo_prs

# Trigger async
result = sync_github_repo_prs.delay("facebook/react", state="open")
print(f"Task ID: {result.id}")

# Check status
from celery.result import AsyncResult
task = AsyncResult(result.id)
print(f"Status: {task.state}")
print(f"Result: {task.result}")
```

### 2. `sync_github_repo_issues`

Syncs issues from a GitHub repository.

Similar to PRs but for issues.

### 3. `sync_all_enabled_repos` (Scheduled)

**Runs:** Every 6 hours via Celery Beat

**What it does:**
1. Finds all enabled integration configs
2. Checks if sync is due based on `sync_frequency_hours`
3. Triggers sync tasks for each repo
4. Skips if recently synced

**Manual trigger:**
```python
from src.tasks.github_sync import sync_all_enabled_repos
result = sync_all_enabled_repos.delay()
```

### 4. `cleanup_old_sync_states` (Scheduled)

**Runs:** Daily at 2 AM

**What it does:**
- Deletes failed sync states older than 90 days
- Keeps database clean

## API Endpoints

### Create Sync Config

```bash
POST /integrations/github/config?repo=facebook/react&sync_frequency_hours=6&trigger_sync=true
```

**Response:**
```json
{
  "id": 1,
  "source": "github",
  "resource_type": "repository",
  "resource_identifier": "facebook/react",
  "is_enabled": true,
  "sync_frequency_hours": 6,
  "last_synced_at": "2024-12-26T10:00:00Z",
  "created_at": "2024-12-26T09:00:00Z",
  "updated_at": "2024-12-26T10:00:00Z"
}
```

### List Sync Configs

```bash
GET /integrations/github/config
GET /integrations/github/config?is_enabled=true
```

### Update Sync Config

```bash
PUT /integrations/github/config/1
Content-Type: application/json

{
  "is_enabled": false,
  "sync_frequency_hours": 12
}
```

### Trigger Immediate Sync

```bash
POST /integrations/github/config/1/sync-now
```

Returns task IDs:
```json
{
  "success": true,
  "config_id": 1,
  "repo": "facebook/react",
  "tasks": {
    "prs": "abc-123-def",
    "issues": "xyz-789-ghi"
  },
  "message": "Sync tasks enqueued successfully"
}
```

### Delete Sync Config

```bash
DELETE /integrations/github/config/1
```

## Idempotency

### How It Works

1. **5-Minute Window**: If a repo was synced within the last 5 minutes, subsequent sync requests are skipped
2. **Updated Since**: Only fetches items updated since last sync
3. **External ID Deduplication**: Tasks are matched by `external_id` (PR/issue URL)
4. **Sync State Tracking**: `sync_states` table tracks every sync

### Example

```bash
# First sync - processes all items
sync_github_repo_prs.delay("facebook/react")

# Second sync within 5 minutes - skipped
sync_github_repo_prs.delay("facebook/react")
# Returns: {"skipped": true, "reason": "Recently synced"}

# After 5 minutes - processes only updated items
sync_github_repo_prs.delay("facebook/react")
# Only syncs PRs updated since last sync
```

## Celery Beat Schedule

Configured in `src/celery_app.py`:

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

**Modify schedule:**
```python
# Every hour
schedule=crontab(minute=0, hour="*")

# Every day at 9 AM
schedule=crontab(minute=0, hour=9)

# Every Monday at 8 AM
schedule=crontab(minute=0, hour=8, day_of_week=1)

# Every 30 minutes
schedule=crontab(minute="*/30")
```

## Monitoring

### Flower Web UI

```bash
celery -A src.celery_app flower --port=5555
```

Visit http://localhost:5555 to see:
- Active tasks
- Task history
- Worker status
- Task success/failure rates
- Real-time graphs

### Check Task Status (Python)

```python
from celery.result import AsyncResult

# Get task by ID
task = AsyncResult("task-id-here")

print(f"State: {task.state}")  # PENDING, STARTED, SUCCESS, FAILURE
print(f"Result: {task.result}")

# Wait for result (blocking)
result = task.get(timeout=60)
print(result)
```

### Check Task Status (CLI)

```bash
# List active tasks
celery -A src.celery_app inspect active

# List scheduled tasks
celery -A src.celery_app inspect scheduled

# Worker stats
celery -A src.celery_app inspect stats

# Registered tasks
celery -A src.celery_app inspect registered
```

## Production Deployment

### Systemd Service (Linux)

**Worker Service** (`/etc/systemd/system/celery-worker.service`):
```ini
[Unit]
Description=Celery Worker
After=network.target redis.target postgresql.target

[Service]
Type=forking
User=pm-agent
Group=pm-agent
WorkingDirectory=/opt/pm-agent/apps/api
Environment="PATH=/opt/pm-agent/apps/api/venv/bin"
ExecStart=/opt/pm-agent/apps/api/venv/bin/celery -A src.celery_app worker \
    --loglevel=info \
    --logfile=/var/log/celery/worker.log \
    --pidfile=/var/run/celery/worker.pid \
    --concurrency=4

[Install]
WantedBy=multi-user.target
```

**Beat Service** (`/etc/systemd/system/celery-beat.service`):
```ini
[Unit]
Description=Celery Beat
After=network.target redis.target

[Service]
Type=simple
User=pm-agent
Group=pm-agent
WorkingDirectory=/opt/pm-agent/apps/api
Environment="PATH=/opt/pm-agent/apps/api/venv/bin"
ExecStart=/opt/pm-agent/apps/api/venv/bin/celery -A src.celery_app beat \
    --loglevel=info \
    --logfile=/var/log/celery/beat.log \
    --pidfile=/var/run/celery/beat.pid

[Install]
WantedBy=multi-user.target
```

**Enable and start:**
```bash
sudo systemctl enable celery-worker celery-beat
sudo systemctl start celery-worker celery-beat
sudo systemctl status celery-worker celery-beat
```

### Docker Compose

Add to `infra/docker-compose.yml`:

```yaml
  celery-worker:
    build: ../apps/api
    command: celery -A src.celery_app worker --loglevel=info --concurrency=4
    environment:
      - DATABASE_URL=postgresql://pmuser:pmpassword@postgres:5432/pmdb
      - REDIS_URL=redis://redis:6379/0
      - GITHUB_TOKEN=${GITHUB_TOKEN}
    depends_on:
      - postgres
      - redis
    networks:
      - pm-agent-network
    restart: unless-stopped

  celery-beat:
    build: ../apps/api
    command: celery -A src.celery_app beat --loglevel=info
    environment:
      - DATABASE_URL=postgresql://pmuser:pmpassword@postgres:5432/pmdb
      - REDIS_URL=redis://redis:6379/0
      - GITHUB_TOKEN=${GITHUB_TOKEN}
    depends_on:
      - postgres
      - redis
    networks:
      - pm-agent-network
    restart: unless-stopped

  flower:
    build: ../apps/api
    command: celery -A src.celery_app flower --port=5555
    ports:
      - "5555:5555"
    environment:
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - redis
    networks:
      - pm-agent-network
    restart: unless-stopped
```

## Troubleshooting

### Worker not processing tasks

```bash
# Check if worker is running
ps aux | grep celery

# Check Redis connection
redis-cli ping

# Check worker logs
tail -f /var/log/celery/worker.log

# Restart worker
systemctl restart celery-worker
```

### Tasks stuck in PENDING

- Worker not running
- Worker crashed
- Wrong broker URL
- Network issues

**Solution:**
```bash
# Check worker is connected
celery -A src.celery_app inspect active

# Purge stuck tasks
celery -A src.celery_app purge
```

### Beat not triggering scheduled tasks

```bash
# Check beat is running
ps aux | grep "celery.*beat"

# Check beat logs
tail -f /var/log/celery/beat.log

# Restart beat
systemctl restart celery-beat
```

### Import errors

Make sure `PYTHONPATH` includes the app directory:
```bash
export PYTHONPATH=/opt/pm-agent/apps/api:$PYTHONPATH
```

## Best Practices

1. **Use Delays**: Always use `.delay()` or `.apply_async()`, never call tasks directly
2. **Monitor**: Use Flower to monitor task health
3. **Logging**: Tasks log to structured logging (JSON)
4. **Idempotency**: Tasks check for recent syncs to avoid duplicates
5. **Retries**: Tasks retry on failure with exponential backoff
6. **Timeouts**: Tasks have 30-minute time limits
7. **Concurrency**: Adjust based on your server resources
8. **Queues**: Use separate queues for different priorities if needed

## Example Workflow

### Setup Automated Sync

```bash
# 1. Add repo to sync schedule
curl -X POST "http://localhost:8000/integrations/github/config?repo=facebook/react&sync_frequency_hours=6&is_enabled=true&trigger_sync=true"

# 2. Worker picks up the task (if trigger_sync=true)
# 3. Syncs PRs and issues
# 4. Every 6 hours, Celery Beat triggers automatic sync
# 5. View task status in Flower at http://localhost:5555

# Manually trigger sync
curl -X POST "http://localhost:8000/integrations/github/config/1/sync-now"

# Disable sync
curl -X PUT "http://localhost:8000/integrations/github/config/1" \
  -H "Content-Type: application/json" \
  -d '{"is_enabled": false}'
```

## Summary

✅ **Celery Worker** - Processes background tasks
✅ **Celery Beat** - Schedules periodic tasks
✅ **Redis** - Message broker and result backend
✅ **Flower** - Web UI for monitoring
✅ **Idempotency** - Prevents duplicate syncs
✅ **Retry Logic** - Automatic retries on failure
✅ **Config Management** - API endpoints for managing sync schedules
✅ **Production Ready** - Systemd services and Docker Compose configs

You now have a complete background job system for automated GitHub synchronization! 🚀


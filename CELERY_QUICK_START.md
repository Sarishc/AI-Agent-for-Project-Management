# Celery Background Jobs - Quick Start

## 5-Minute Setup

### 1. Install & Migrate

```bash
cd apps/api
pip install -r requirements.txt
alembic upgrade head
```

### 2. Start Services (3 Terminals)

**Terminal 1: API**
```bash
uvicorn src.main:app --reload
```

**Terminal 2: Worker**
```bash
celery -A src.celery_app worker --loglevel=info
```

**Terminal 3: Beat**
```bash
celery -A src.celery_app beat --loglevel=info
```

### 3. Add Repo to Sync Schedule

```bash
curl -X POST "http://localhost:8000/integrations/github/config?repo=facebook/react&sync_frequency_hours=6&is_enabled=true&trigger_sync=true"
```

✅ **Done!** Your repo will now sync automatically every 6 hours.

---

## Essential Commands

### Manage Sync Configs

```bash
# Add repo
POST /integrations/github/config?repo=owner/repo&sync_frequency_hours=6

# List all configs
GET /integrations/github/config

# Trigger manual sync
POST /integrations/github/config/{id}/sync-now

# Disable sync
PUT /integrations/github/config/{id}
Body: {"is_enabled": false}

# Delete config
DELETE /integrations/github/config/{id}
```

### Monitor Tasks

```bash
# Start Flower UI
celery -A src.celery_app flower --port=5555
# Visit: http://localhost:5555

# Check active tasks
celery -A src.celery_app inspect active

# Check scheduled tasks
celery -A src.celery_app inspect scheduled
```

---

## What Happens?

1. **You configure a repo** → Saved in `integration_configs` table
2. **Celery Beat runs every 6 hours** → Checks configs
3. **Worker processes sync tasks** → Fetches PRs & issues
4. **Tasks are idempotent** → Skips if synced within 5 minutes
5. **Only fetches updates** → Uses `updated_since` for efficiency

---

## Scheduled Tasks

- **Every 6 hours**: Syncs all enabled repos
- **Daily at 2 AM**: Cleans up old sync states

---

## API Response Example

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

---

## Troubleshooting

### Worker not processing?
```bash
# Check if running
ps aux | grep celery

# Restart
pkill -9 celery
celery -A src.celery_app worker --loglevel=info
```

### Tasks stuck?
```bash
# Purge queue
celery -A src.celery_app purge

# Check logs
tail -f logs/celery.log
```

### Redis connection issues?
```bash
# Check Redis
redis-cli ping

# Start Redis (Docker)
docker-compose -f infra/docker-compose.yml up -d redis
```

---

## Full Documentation

- **Complete Guide**: [CELERY_BACKGROUND_JOBS.md](CELERY_BACKGROUND_JOBS.md)
- **Implementation Summary**: [CELERY_IMPLEMENTATION_SUMMARY.md](CELERY_IMPLEMENTATION_SUMMARY.md)
- **API Docs**: http://localhost:8000/docs

---

## That's It! 🎉

Your GitHub repos will now sync automatically in the background!


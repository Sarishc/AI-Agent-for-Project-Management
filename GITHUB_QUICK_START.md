# GitHub Integration - Quick Start

Get up and running with GitHub PR ingestion in 5 minutes.

## Step 1: Get GitHub Token

1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Name it: "PM Agent"
4. Select scopes:
   - ✅ `repo` (Full control of private repositories)
   - ✅ `read:org` (Read org membership - optional)
5. Click "Generate token"
6. **Copy the token** (you won't see it again!)

## Step 2: Configure

Add token to your `.env` file:

```bash
cd apps/api
echo "GITHUB_TOKEN=ghp_your_token_here" >> .env
```

## Step 3: Restart API

```bash
# Stop the API if running (Ctrl+C)
# Then restart:
uvicorn src.main:app --reload
```

## Step 4: Verify

```bash
curl http://localhost:8000/integrations/github/health
```

You should see:
```json
{
  "status": "healthy",
  "github_configured": true
}
```

## Step 5: Sync Your First Repo

```bash
# Replace with your repo
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=facebook/react&state=open"
```

Response:
```json
{
  "success": true,
  "message": "Successfully ingested 15 PRs...",
  "stats": {
    "prs_fetched": 15,
    "events_created": 15,
    "tasks_created": 10,
    "tasks_updated": 5,
    "errors": 0
  }
}
```

## Step 6: View Synced Tasks

Visit http://localhost:8000/docs and try:

```bash
# Get all GitHub tasks
curl "http://localhost:8000/tasks?source=github"

# Get tasks for a specific project
curl "http://localhost:8000/projects"  # Get project ID
curl "http://localhost:8000/tasks?project_id=1&source=github"
```

## Common Commands

### Sync Multiple Repos

```bash
# Your repos
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/repo1&state=open"
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/repo2&state=open"
```

### Incremental Sync (for cron)

```bash
# Only PRs updated in last 2 hours
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&hours=2"
```

### Sync All PRs (including closed)

```bash
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&state=all"
```

## Troubleshooting

### "GitHub token is required"

Make sure you added the token to `.env`:
```bash
cat .env | grep GITHUB_TOKEN
```

### "403 Forbidden" or "Rate limit exceeded"

- Check token hasn't expired
- Wait for rate limit reset (response includes retry_after)
- GitHub allows 5,000 requests per hour

### No tasks created

Check:
1. Does the repo exist and do you have access?
2. Are there any open PRs?
3. Check logs for errors

### Duplicates

Don't worry! The system uses `external_id` (PR URL) to prevent duplicates. Re-syncing will update existing tasks.

## What Happens When You Sync?

1. **Fetches PRs** from GitHub API
2. **Creates Events** - Records in `events` table (type='github_pr')
3. **Creates/Updates Tasks** - Upserts to `tasks` table
4. **Auto-creates Projects** - One project per repo
5. **Maps Status**:
   - Open PR → `IN_PROGRESS`
   - Draft PR → `TODO`
   - Merged PR → `DONE`
   - Closed PR → `CANCELLED`
6. **Derives Priority** from labels:
   - `urgent`, `critical` → `URGENT`
   - `high`, `important` → `HIGH`
   - `low`, `minor` → `LOW`
   - Default → `MEDIUM`
7. **Logs Everything** to `audit_logs`

## Next Steps

- [Full Documentation](apps/api/GITHUB_INTEGRATION.md)
- [Code Examples](apps/api/INTEGRATION_EXAMPLES.md)
- [API Documentation](http://localhost:8000/docs)

## Automation

Add to crontab for hourly syncs:

```bash
# Edit crontab
crontab -e

# Add this line (replace with your repo)
0 * * * * curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&hours=2"
```

## Help

- **API Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/integrations/github/health
- **Logs**: Check terminal output for structured logs

Happy syncing! 🚀


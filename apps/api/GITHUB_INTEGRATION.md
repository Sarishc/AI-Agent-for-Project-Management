# GitHub Integration

Complete GitHub integration for ingesting pull requests into the PM Agent system.

## Features

- **Typed GitHub Client** - Fully typed wrapper around GitHub REST API v3
- **PR Ingestion** - Automatic conversion of PRs to tasks and events
- **Rate Limit Handling** - Automatic detection and graceful handling of rate limits
- **Error Handling** - Comprehensive error handling with retries
- **Audit Trail** - All changes logged to audit_logs table

## Setup

### 1. Create GitHub Personal Access Token

1. Go to GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. Click "Generate new token (classic)"
3. Give it a descriptive name (e.g., "PM Agent Integration")
4. Select scopes:
   - `repo` - Full control of private repositories
   - `read:org` - Read org and team membership (if using org repos)
5. Generate token and copy it

### 2. Configure Environment

Add the token to your `.env` file:

```bash
GITHUB_TOKEN=ghp_your_token_here
GITHUB_API_URL=https://api.github.com
```

### 3. Verify Configuration

Check integration health:

```bash
curl http://localhost:8000/integrations/github/health
```

Expected response:
```json
{
  "status": "healthy",
  "github_configured": true,
  "api_url": "https://api.github.com"
}
```

## API Endpoints

### POST /integrations/github/ingest

Ingest GitHub pull requests into the system.

**Query Parameters:**
- `repo` (required) - Repository in format 'owner/repo' (e.g., 'facebook/react')
- `state` (optional) - PR state: 'open', 'closed', or 'all' (default: 'open')
- `hours` (optional) - Only ingest PRs updated in last N hours

**Example Requests:**

```bash
# Ingest all open PRs from a repository
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=facebook/react&state=open"

# Ingest PRs updated in last 24 hours
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=facebook/react&hours=24"

# Ingest all PRs (open and closed)
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=facebook/react&state=all"
```

**Response:**

```json
{
  "success": true,
  "message": "Successfully ingested 15 PRs from facebook/react. Created 10 tasks, updated 5 tasks.",
  "stats": {
    "repo": "facebook/react",
    "prs_fetched": 15,
    "events_created": 15,
    "tasks_created": 10,
    "tasks_updated": 5,
    "errors": 0
  }
}
```

### GET /integrations/github/health

Check GitHub integration health status.

```bash
curl http://localhost:8000/integrations/github/health
```

## How It Works

### 1. Event Creation

Each PR is recorded as an event:
- **Type**: `github_pr`
- **Payload**: Complete PR metadata (JSON)
- **Project**: Automatically created/retrieved based on repo name

### 2. Task Creation/Update

PRs are converted to tasks with intelligent mapping:

| GitHub PR | Task Field | Mapping Logic |
|-----------|------------|---------------|
| PR Title | title | Direct copy |
| PR Body + Metadata | description | Body + GitHub URL + Author + Labels |
| PR State | status | See status mapping below |
| PR Labels | priority | See priority mapping below |
| PR URL | external_id | For deduplication |
| "github" | source | Identifies source system |

### 3. Status Mapping

| PR State | Merged | Draft | Task Status |
|----------|--------|-------|-------------|
| Open | No | Yes | TODO |
| Open | No | No | IN_PROGRESS |
| Closed | Yes | - | DONE |
| Closed | No | - | CANCELLED |

### 4. Priority Mapping

Priority is determined from PR labels:

| Label Contains | Task Priority |
|----------------|---------------|
| critical, urgent, p0 | URGENT |
| high, p1, important | HIGH |
| low, p3, minor | LOW |
| (default) | MEDIUM |

## GitHub Client Usage

The GitHub client can be used programmatically:

```python
from src.integrations.github import GitHubClient

async with GitHubClient() as github:
    # List repositories
    repos = await github.list_repos(org="facebook")
    
    # List pull requests
    prs = await github.list_pull_requests(
        owner="facebook",
        repo="react",
        state="open",
    )
    
    # Get PR details
    pr = await github.get_pull_request(
        owner="facebook",
        repo="react",
        pr_number=12345,
    )
    
    # Get check runs (CI/CD status)
    checks = await github.get_check_runs(
        owner="facebook",
        repo="react",
        ref="abc123",  # commit SHA
    )
    
    # Get PR reviews
    reviews = await github.get_pr_reviews(
        owner="facebook",
        repo="react",
        pr_number=12345,
    )
```

## Available Client Methods

### `list_repos(org=None, user=None, per_page=30)`
List repositories for an organization or user.

### `list_pull_requests(owner, repo, state="open", updated_since=None, per_page=30)`
List pull requests for a repository with optional filtering.

### `get_pull_request(owner, repo, pr_number)`
Get detailed information about a specific pull request.

### `get_check_runs(owner, repo, ref)`
Get CI/CD check runs for a commit/PR.

### `get_pr_reviews(owner, repo, pr_number)`
Get reviews for a pull request.

## Error Handling

### Rate Limiting

The client automatically detects and handles GitHub rate limits:

```json
{
  "error": "GitHub API rate limit exceeded",
  "retry_after": 3600,
  "message": "Please wait before retrying"
}
```

**Response Code**: 429 Too Many Requests

**GitHub Rate Limits:**
- Authenticated requests: 5,000 per hour
- Unauthenticated: 60 per hour

The client:
- Reads `X-RateLimit-Remaining` and `X-RateLimit-Reset` headers
- Logs warnings when approaching limits (< 100 remaining)
- Raises `GitHubRateLimitError` with retry-after time

### API Errors

```json
{
  "error": "GitHub API request failed",
  "message": "404: Not Found",
  "status_code": 404
}
```

Common errors:
- **401 Unauthorized** - Invalid or expired token
- **403 Forbidden** - Rate limit or insufficient permissions
- **404 Not Found** - Repository doesn't exist or no access
- **422 Unprocessable Entity** - Invalid parameters

### Configuration Errors

```json
{
  "error": "GitHub integration not configured",
  "message": "GitHub token is required. Set GITHUB_TOKEN environment variable."
}
```

## Data Flow

```
┌─────────────┐
│   GitHub    │
│     API     │
└──────┬──────┘
       │ 1. Fetch PRs
       │
       ▼
┌─────────────────┐
│  GitHub Client  │
│   (typed API)   │
└──────┬──────────┘
       │ 2. Parse to Pydantic models
       │
       ▼
┌──────────────────┐
│ Ingestion Service│
│  (transformation)│
└──────┬───────────┘
       │ 3. Create Event
       │ 4. Upsert Task
       │
       ▼
┌──────────────────┐
│    Database      │
│ - events         │
│ - tasks          │
│ - audit_logs     │
└──────────────────┘
```

## Example Workflow

### 1. Initial Repository Sync

```bash
# Sync all open PRs
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&state=open"
```

### 2. Incremental Updates

```bash
# Sync PRs updated in last hour (for cron job)
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&hours=1"
```

### 3. Query Synced Tasks

```bash
# Get all GitHub tasks for a project
curl "http://localhost:8000/tasks?project_id=1&source=github"

# Get only open GitHub PRs
curl "http://localhost:8000/tasks?source=github&status=in_progress"
```

### 4. View Ingestion History

```bash
# View GitHub ingestion events
curl "http://localhost:8000/audit?entity_type=task&actor=github_integration"
```

## Automation

### Scheduled Sync (Cron)

Add to crontab for hourly syncs:

```bash
# Sync every hour
0 * * * * curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&hours=2" >> /var/log/github-sync.log 2>&1
```

### Webhook Integration (Future)

For real-time updates, implement webhook receiver:

```python
@router.post("/integrations/github/webhook")
async def github_webhook(payload: dict, db: AsyncSession = Depends(get_db)):
    # Verify webhook signature
    # Parse webhook event
    # Trigger ingestion for specific PR
    pass
```

## Monitoring

### Check Integration Health

```bash
curl http://localhost:8000/integrations/github/health
```

### View Recent Ingestions

```bash
# Get last 50 GitHub ingestion events
curl "http://localhost:8000/audit?entity_type=event&limit=50"
```

### Monitor Rate Limit Usage

Check logs for rate limit warnings:

```bash
tail -f logs/app.log | grep "github_rate_limit"
```

## Troubleshooting

### Issue: "GitHub token is required"

**Solution:** Add token to `.env`:
```bash
GITHUB_TOKEN=ghp_your_token_here
```

### Issue: "403 Forbidden" or rate limit errors

**Solutions:**
1. Check token hasn't expired
2. Verify token has correct scopes (`repo`, `read:org`)
3. Wait for rate limit reset (check `retry_after` in response)
4. Consider using GitHub App instead of PAT for higher limits

### Issue: Tasks not updating

**Solution:** Tasks are matched by `external_id` (PR URL). Check:
```sql
SELECT * FROM tasks WHERE source = 'github' AND external_id LIKE '%pull/123%';
```

### Issue: Duplicate projects created

**Solution:** Projects are matched by exact name. Ensure consistent repo naming:
- Use full name: `owner/repo`
- Case-sensitive matching

## Best Practices

1. **Use incremental syncs** - Use `hours` parameter for regular updates
2. **Handle rate limits** - Implement exponential backoff for automated syncs
3. **Monitor token expiration** - Rotate tokens before expiry
4. **Filter by state** - Use `state=open` for active work, `state=all` for historical data
5. **Batch processing** - GitHub API returns up to 100 items per request
6. **Audit trail** - Check `audit_logs` table for all changes

## Security Considerations

1. **Token Storage** - Store token in environment variables, never in code
2. **Token Permissions** - Use minimum required scopes
3. **Token Rotation** - Rotate tokens regularly
4. **Access Control** - Restrict who can trigger ingestion
5. **Rate Limiting** - Implement request throttling to avoid hitting limits

## Performance

- **Typical Performance**: 10-20 PRs per second
- **Bottleneck**: GitHub API rate limits (5000 req/hour)
- **Optimization**: Use `updated_since` to reduce API calls
- **Concurrency**: Client uses async/await for non-blocking I/O

## Future Enhancements

1. **Webhook Support** - Real-time updates via GitHub webhooks
2. **Issue Integration** - Sync GitHub issues as tasks
3. **Comment Sync** - Import PR comments
4. **CI/CD Status** - Track check runs and deployment status
5. **Bi-directional Sync** - Update GitHub from PM Agent
6. **GitHub App** - Use GitHub App for better rate limits
7. **Batch Operations** - Bulk import multiple repositories
8. **Incremental Sync State** - Track last sync timestamp per repo


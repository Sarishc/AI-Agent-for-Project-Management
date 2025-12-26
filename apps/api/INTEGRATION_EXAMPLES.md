# GitHub Integration Examples

Practical examples for using the GitHub integration.

## Quick Start

### 1. Configure Token

```bash
# Add to .env file
echo "GITHUB_TOKEN=ghp_your_token_here" >> .env
```

### 2. Test Connection

```bash
curl http://localhost:8000/integrations/github/health
```

### 3. Sync Your First Repository

```bash
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=facebook/react&state=open"
```

## Common Use Cases

### Sync Open PRs from Multiple Repositories

```bash
#!/bin/bash
# sync-repos.sh

REPOS=(
  "facebook/react"
  "vuejs/vue"
  "angular/angular"
)

for repo in "${REPOS[@]}"; do
  echo "Syncing $repo..."
  curl -X POST "http://localhost:8000/integrations/github/ingest?repo=$repo&state=open"
  echo ""
done
```

### Incremental Sync (Hourly Cron Job)

```bash
#!/bin/bash
# sync-recent.sh - Run every hour

REPO="myorg/myrepo"
HOURS=2  # Overlap to ensure no gaps

curl -X POST \
  "http://localhost:8000/integrations/github/ingest?repo=$REPO&hours=$HOURS" \
  -H "Content-Type: application/json"
```

### Full Historical Sync

```bash
# Sync all PRs (open and closed)
curl -X POST "http://localhost:8000/integrations/github/ingest?repo=myorg/myrepo&state=all"
```

### Query Synced Data

```bash
# Get all GitHub-sourced tasks
curl "http://localhost:8000/tasks?source=github"

# Get GitHub tasks for a specific project
curl "http://localhost:8000/tasks?project_id=1&source=github"

# Get in-progress PRs (open PRs)
curl "http://localhost:8000/tasks?source=github&status=in_progress"

# Get completed PRs (merged)
curl "http://localhost:8000/tasks?source=github&status=done"
```

## Python Examples

### Basic Ingestion

```python
import asyncio
import httpx

async def sync_github_repo(repo: str):
    """Sync a GitHub repository."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/integrations/github/ingest",
            params={"repo": repo, "state": "open"},
        )
        response.raise_for_status()
        return response.json()

# Usage
result = asyncio.run(sync_github_repo("facebook/react"))
print(f"Synced {result['stats']['prs_fetched']} PRs")
```

### Sync with Rate Limit Handling

```python
import asyncio
import httpx
from datetime import datetime, timedelta

async def sync_with_retry(repo: str, max_retries: int = 3):
    """Sync with automatic retry on rate limit."""
    async with httpx.AsyncClient() as client:
        for attempt in range(max_retries):
            try:
                response = await client.post(
                    "http://localhost:8000/integrations/github/ingest",
                    params={"repo": repo},
                    timeout=60.0,
                )
                response.raise_for_status()
                return response.json()
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429:
                    # Rate limited
                    retry_after = e.response.json().get("retry_after", 3600)
                    print(f"Rate limited. Waiting {retry_after} seconds...")
                    await asyncio.sleep(retry_after)
                else:
                    raise
        
        raise Exception(f"Failed after {max_retries} retries")

# Usage
result = asyncio.run(sync_with_retry("facebook/react"))
```

### Batch Sync Multiple Repos

```python
import asyncio
import httpx
from typing import List

async def sync_repository(client: httpx.AsyncClient, repo: str):
    """Sync a single repository."""
    response = await client.post(
        "http://localhost:8000/integrations/github/ingest",
        params={"repo": repo, "state": "open"},
    )
    response.raise_for_status()
    return repo, response.json()

async def sync_multiple_repos(repos: List[str]):
    """Sync multiple repositories concurrently."""
    async with httpx.AsyncClient(timeout=120.0) as client:
        tasks = [sync_repository(client, repo) for repo in repos]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for repo, result in zip(repos, results):
            if isinstance(result, Exception):
                print(f"❌ {repo}: {result}")
            else:
                _, data = result
                print(f"✅ {repo}: {data['stats']['prs_fetched']} PRs synced")

# Usage
repos = ["facebook/react", "vuejs/vue", "angular/angular"]
asyncio.run(sync_multiple_repos(repos))
```

### Monitor Sync Status

```python
import httpx

def get_github_tasks():
    """Get all GitHub-sourced tasks."""
    response = httpx.get("http://localhost:8000/tasks?source=github")
    response.raise_for_status()
    return response.json()

def get_sync_stats():
    """Get sync statistics."""
    tasks = get_github_tasks()
    
    stats = {
        "total": len(tasks),
        "by_status": {},
        "by_priority": {},
    }
    
    for task in tasks:
        status = task["status"]
        priority = task["priority"]
        
        stats["by_status"][status] = stats["by_status"].get(status, 0) + 1
        stats["by_priority"][priority] = stats["by_priority"].get(priority, 0) + 1
    
    return stats

# Usage
stats = get_sync_stats()
print(f"Total GitHub tasks: {stats['total']}")
print(f"By status: {stats['by_status']}")
print(f"By priority: {stats['by_priority']}")
```

## Direct Client Usage

### List Repositories

```python
from src.integrations.github import GitHubClient

async def list_my_repos():
    """List repositories for authenticated user."""
    async with GitHubClient() as github:
        result = await github.list_repos(per_page=50)
        for repo in result.repos:
            print(f"{repo.full_name}: {repo.description}")

asyncio.run(list_my_repos())
```

### Get PR Details

```python
from src.integrations.github import GitHubClient

async def get_pr_info(owner: str, repo: str, pr_number: int):
    """Get detailed PR information."""
    async with GitHubClient() as github:
        pr = await github.get_pull_request(owner, repo, pr_number)
        
        print(f"Title: {pr.title}")
        print(f"Author: {pr.user.login}")
        print(f"State: {pr.state}")
        print(f"Merged: {pr.merged}")
        print(f"Labels: {[label.name for label in pr.labels]}")
        print(f"Assignees: {[a.login for a in pr.assignees]}")

asyncio.run(get_pr_info("facebook", "react", 12345))
```

### Custom Ingestion Logic

```python
from src.integrations.github import GitHubClient
from src.integrations.github.ingestion import GitHubIngestionService
from src.database import get_db_context

async def custom_sync(owner: str, repo: str):
    """Custom sync with filtering."""
    async with GitHubClient() as github, get_db_context() as db:
        # Get PRs
        prs = await github.list_pull_requests(owner, repo, state="open")
        
        # Filter PRs (e.g., only high priority)
        high_priority_prs = []
        for pr_summary in prs.prs:
            pr = await github.get_pull_request(owner, repo, pr_summary.number)
            
            # Check labels
            labels = [label.name.lower() for label in pr.labels]
            if any("high" in label or "urgent" in label for label in labels):
                high_priority_prs.append(pr)
        
        # Ingest filtered PRs
        for pr in high_priority_prs:
            await GitHubIngestionService.ingest_pr(
                db=db,
                pr=pr,
                repo_full_name=f"{owner}/{repo}",
            )
        
        await db.commit()
        print(f"Ingested {len(high_priority_prs)} high-priority PRs")

asyncio.run(custom_sync("myorg", "myrepo"))
```

## Advanced Patterns

### Sync with Custom Status Mapping

```python
from src.integrations.github.ingestion import GitHubIngestionService
from src.models.task import TaskStatus

# Override status mapping
original_method = GitHubIngestionService._pr_state_to_task_status

@staticmethod
def custom_status_mapping(pr):
    """Custom status logic."""
    # If PR has "ready for review" label, mark as in_review
    labels = [label.name.lower() for label in pr.labels]
    if "ready for review" in labels:
        return TaskStatus.IN_REVIEW
    
    # Otherwise use default logic
    return original_method(pr)

# Apply custom mapping
GitHubIngestionService._pr_state_to_task_status = custom_status_mapping
```

### Webhook Handler (Template)

```python
from fastapi import APIRouter, Request, HTTPException
import hmac
import hashlib

router = APIRouter()

@router.post("/integrations/github/webhook")
async def github_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Handle GitHub webhook events."""
    # Verify signature
    signature = request.headers.get("X-Hub-Signature-256")
    payload = await request.body()
    
    secret = os.getenv("GITHUB_WEBHOOK_SECRET")
    expected_sig = "sha256=" + hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    if not hmac.compare_digest(signature, expected_sig):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Parse payload
    event = await request.json()
    event_type = request.headers.get("X-GitHub-Event")
    
    if event_type == "pull_request":
        # Extract PR data
        pr_data = event["pull_request"]
        repo = event["repository"]["full_name"]
        
        # Convert to our PR model and ingest
        # ... ingestion logic ...
        
        return {"status": "processed"}
    
    return {"status": "ignored"}
```

## Monitoring and Debugging

### Check Last Sync Time

```python
def get_last_sync_time(repo: str):
    """Get the last sync time for a repository."""
    # Query events table
    response = httpx.get(
        "http://localhost:8000/audit",
        params={
            "entity_type": "event",
            "limit": 1,
        }
    )
    events = response.json()
    
    if events:
        last_event = events[0]
        return last_event["created_at"]
    
    return None
```

### Debug Failed Ingestions

```python
def check_ingestion_errors():
    """Check for ingestion errors in audit logs."""
    response = httpx.get(
        "http://localhost:8000/audit",
        params={
            "actor": "github_integration",
            "hours": 24,
        }
    )
    
    logs = response.json()
    
    # Look for error patterns
    for log in logs:
        if log["action"] == "error":
            print(f"Error at {log['created_at']}: {log['after_json']}")
```

## Testing

### Test with Mock Data

```python
from src.integrations.github.schemas import GitHubPRDetail, GitHubUser

# Create mock PR
mock_pr = GitHubPRDetail(
    id=12345,
    number=123,
    title="Test PR",
    body="Test description",
    state="open",
    html_url="https://github.com/test/repo/pull/123",
    created_at=datetime.utcnow(),
    updated_at=datetime.utcnow(),
    merged=False,
    user=GitHubUser(login="testuser", id=1),
)

# Test ingestion
async with get_db_context() as db:
    event, task = await GitHubIngestionService.ingest_pr(
        db=db,
        pr=mock_pr,
        repo_full_name="test/repo",
    )
    await db.commit()
    
    print(f"Created task: {task.id}")
    print(f"Created event: {event.id}")
```

## Production Deployment

### Docker Compose Service

```yaml
services:
  github-sync:
    image: pm-agent-api:latest
    environment:
      - GITHUB_TOKEN=${GITHUB_TOKEN}
    command: >
      sh -c "while true; do
        curl -X POST 'http://api:8000/integrations/github/ingest?repo=myorg/myrepo&hours=2';
        sleep 3600;
      done"
```

### Kubernetes CronJob

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: github-sync
spec:
  schedule: "0 * * * *"  # Every hour
  jobTemplate:
    spec:
      template:
        spec:
          containers:
          - name: sync
            image: curlimages/curl:latest
            env:
            - name: API_URL
              value: "http://pm-agent-api:8000"
            command:
            - /bin/sh
            - -c
            - |
              curl -X POST "$API_URL/integrations/github/ingest?repo=myorg/myrepo&hours=2"
          restartPolicy: OnFailure
```


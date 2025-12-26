"""Enhanced GitHub integration endpoints with all features."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.integrations.github.client import GitHubAPIError, GitHubRateLimitError
from src.integrations.github.ingestion import GitHubIngestionService
from src.integrations.github.enhanced_ingestion import EnhancedGitHubIngestion, BiDirectionalSync
from src.integrations.github.webhook import GitHubWebhookHandler
from src.models.task import Task
from src.services.task_service import TaskService
from src.services.sync_state_service import SyncStateService
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/integrations/github", tags=["integrations", "github"])


class IngestResponse(BaseModel):
    """Response from ingestion endpoints."""

    success: bool
    message: str
    stats: dict


class BatchIngestRequest(BaseModel):
    """Request for batch ingestion."""

    repos: list[str]
    state: str = "open"
    hours: int | None = None


class BatchIngestResponse(BaseModel):
    """Response from batch ingestion."""

    success: bool
    total_repos: int
    successful: int
    failed: int
    results: list[dict]


class SyncToGitHubRequest(BaseModel):
    """Request to sync task to GitHub."""

    task_id: int


class SyncToGitHubResponse(BaseModel):
    """Response from sync to GitHub."""

    success: bool
    task_id: int
    synced: bool
    details: dict


# Issue ingestion endpoint
@router.post("/ingest/issues", response_model=IngestResponse)
async def ingest_github_issues(
    repo: str = Query(..., description="Repository in format 'owner/repo'"),
    state: str = Query("open", description="Issue state: 'open', 'closed', or 'all'"),
    hours: int | None = Query(None, ge=1, description="Only ingest issues updated in last N hours"),
    db: AsyncSession = Depends(get_db),
):
    """
    Ingest GitHub issues into the system.
    
    Similar to PR ingestion but for issues.
    """
    # Validate repository format
    if "/" not in repo or len(repo.split("/")) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository must be in format 'owner/repo'",
        )
    
    owner, repo_name = repo.split("/")
    
    # Calculate updated_since
    updated_since = None
    if hours:
        updated_since = datetime.utcnow() - timedelta(hours=hours)
    
    logger.info("github_issues_ingestion_requested", repo=repo, state=state, hours=hours)
    
    try:
        stats = await EnhancedGitHubIngestion.ingest_repository_issues(
            db=db,
            owner=owner,
            repo=repo_name,
            state=state,
            updated_since=updated_since,
        )
        
        message = (
            f"Successfully ingested {stats['issues_fetched']} issues from {repo}. "
            f"Created {stats['tasks_created']} tasks, updated {stats['tasks_updated']} tasks."
        )
        
        return IngestResponse(success=True, message=message, stats=stats)
        
    except (GitHubRateLimitError, GitHubAPIError, ValueError) as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": "GitHub API error", "message": str(e)},
        )
    except Exception as e:
        logger.error("github_issues_ingestion_error", repo=repo, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Ingestion failed", "message": str(e)},
        )


# Batch ingestion endpoint
@router.post("/ingest/batch", response_model=BatchIngestResponse)
async def batch_ingest_repos(
    request: BatchIngestRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Batch ingest multiple repositories.
    
    Ingests PRs and issues from multiple repositories in one request.
    """
    logger.info("github_batch_ingestion_started", repos=request.repos)
    
    results = []
    successful = 0
    failed = 0
    
    updated_since = None
    if request.hours:
        updated_since = datetime.utcnow() - timedelta(hours=request.hours)
    
    for repo in request.repos:
        try:
            if "/" not in repo or len(repo.split("/")) != 2:
                results.append({
                    "repo": repo,
                    "success": False,
                    "error": "Invalid format",
                })
                failed += 1
                continue
            
            owner, repo_name = repo.split("/")
            
            # Ingest PRs
            pr_stats = await GitHubIngestionService.ingest_repository_prs(
                db=db,
                owner=owner,
                repo=repo_name,
                state=request.state,
                updated_since=updated_since,
            )
            
            # Ingest issues
            issue_stats = await EnhancedGitHubIngestion.ingest_repository_issues(
                db=db,
                owner=owner,
                repo=repo_name,
                state=request.state,
                updated_since=updated_since,
            )
            
            results.append({
                "repo": repo,
                "success": True,
                "prs": pr_stats,
                "issues": issue_stats,
            })
            successful += 1
            
        except Exception as e:
            logger.error("github_batch_ingestion_repo_failed", repo=repo, error=str(e))
            results.append({
                "repo": repo,
                "success": False,
                "error": str(e),
            })
            failed += 1
    
    return BatchIngestResponse(
        success=failed == 0,
        total_repos=len(request.repos),
        successful=successful,
        failed=failed,
        results=results,
    )


# Webhook endpoint
@router.post("/webhook")
async def github_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """
    GitHub webhook receiver.
    
    Handles real-time updates from GitHub for PRs, issues, and comments.
    Configure this URL in your GitHub repository settings:
    Settings → Webhooks → Add webhook
    
    Webhook URL: https://your-domain.com/integrations/github/webhook
    Content type: application/json
    Secret: Your GITHUB_WEBHOOK_SECRET
    
    Events to subscribe to:
    - Pull requests
    - Issues
    - Issue comments
    """
    result = await GitHubWebhookHandler.handle_webhook(request, db)
    return result


# Bi-directional sync endpoint
@router.post("/sync-to-github", response_model=SyncToGitHubResponse)
async def sync_task_to_github(
    request: SyncToGitHubRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Sync a task back to GitHub.
    
    Updates the corresponding GitHub issue/PR based on task changes.
    Currently syncs:
    - Task status → GitHub state (open/closed)
    """
    task = await TaskService.get_task(db, request.task_id)
    
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task {request.task_id} not found",
        )
    
    if task.source != "github":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Task is not from GitHub",
        )
    
    try:
        result = await BiDirectionalSync.sync_task_to_github(db, task)
        
        return SyncToGitHubResponse(
            success=result["synced"],
            task_id=request.task_id,
            synced=result["synced"],
            details=result,
        )
        
    except Exception as e:
        logger.error("github_sync_failed", task_id=request.task_id, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Sync failed: {str(e)}",
        )


# Sync state endpoints
@router.get("/sync-state/{repo}")
async def get_sync_state(
    repo: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get sync state for a repository.
    
    Returns last sync time and status for PRs and issues.
    """
    if "/" not in repo or len(repo.split("/")) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository must be in format 'owner/repo'",
        )
    
    pr_sync_time = await SyncStateService.get_last_sync_time(
        db=db,
        source="github",
        resource_type="pull_requests",
        resource_identifier=repo,
    )
    
    issue_sync_time = await SyncStateService.get_last_sync_time(
        db=db,
        source="github",
        resource_type="issues",
        resource_identifier=repo,
    )
    
    return {
        "repo": repo,
        "pull_requests": {
            "last_sync": pr_sync_time.isoformat() if pr_sync_time else None,
        },
        "issues": {
            "last_sync": issue_sync_time.isoformat() if issue_sync_time else None,
        },
    }


# Smart sync endpoint (uses sync state for incremental updates)
@router.post("/smart-sync")
async def smart_sync(
    repo: str = Query(..., description="Repository in format 'owner/repo'"),
    db: AsyncSession = Depends(get_db),
):
    """
    Smart incremental sync using last sync state.
    
    Only syncs items updated since last successful sync.
    """
    if "/" not in repo or len(repo.split("/")) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository must be in format 'owner/repo'",
        )
    
    owner, repo_name = repo.split("/")
    
    # Get last sync times
    pr_last_sync = await SyncStateService.get_last_sync_time(
        db=db,
        source="github",
        resource_type="pull_requests",
        resource_identifier=repo,
    )
    
    issue_last_sync = await SyncStateService.get_last_sync_time(
        db=db,
        source="github",
        resource_type="issues",
        resource_identifier=repo,
    )
    
    logger.info(
        "github_smart_sync_started",
        repo=repo,
        pr_last_sync=pr_last_sync.isoformat() if pr_last_sync else None,
        issue_last_sync=issue_last_sync.isoformat() if issue_last_sync else None,
    )
    
    try:
        # Sync PRs
        pr_stats = await GitHubIngestionService.ingest_repository_prs(
            db=db,
            owner=owner,
            repo=repo_name,
            state="all",
            updated_since=pr_last_sync,
        )
        
        # Sync issues
        issue_stats = await EnhancedGitHubIngestion.ingest_repository_issues(
            db=db,
            owner=owner,
            repo=repo_name,
            state="all",
            updated_since=issue_last_sync,
        )
        
        return {
            "success": True,
            "repo": repo,
            "prs": pr_stats,
            "issues": issue_stats,
        }
        
    except Exception as e:
        logger.error("github_smart_sync_failed", repo=repo, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Smart sync failed: {str(e)}",
        )


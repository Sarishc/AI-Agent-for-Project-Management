"""GitHub integration API endpoints."""
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.integrations.github.client import GitHubAPIError, GitHubRateLimitError
from src.integrations.github.ingestion import GitHubIngestionService
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/integrations/github", tags=["integrations", "github"])


class IngestResponse(BaseModel):
    """Response from GitHub ingestion endpoint."""

    success: bool
    message: str
    stats: dict


class ErrorResponse(BaseModel):
    """Error response."""

    success: bool = False
    error: str
    details: dict | None = None


@router.post("/ingest", response_model=IngestResponse)
async def ingest_github_prs(
    repo: str = Query(..., description="Repository in format 'owner/repo'"),
    state: str = Query("open", description="PR state: 'open', 'closed', or 'all'"),
    hours: int | None = Query(None, ge=1, description="Only ingest PRs updated in last N hours"),
    db: AsyncSession = Depends(get_db),
):
    """
    Ingest GitHub pull requests into the system.
    
    This endpoint:
    1. Fetches PRs from the specified GitHub repository
    2. Creates event records for each PR (type='github_pr')
    3. Creates or updates task records with:
       - source='github'
       - external_id=PR URL
       - title/description from PR
       - status derived from PR state
       - priority derived from PR labels
    
    Args:
        repo: Repository in format 'owner/repo' (e.g., 'facebook/react')
        state: PR state to fetch ('open', 'closed', 'all')
        hours: Only ingest PRs updated in the last N hours
        db: Database session
        
    Returns:
        Ingestion statistics
        
    Raises:
        400: Invalid repository format
        429: GitHub rate limit exceeded
        500: Ingestion failed
    """
    # Validate repository format
    if "/" not in repo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository must be in format 'owner/repo'",
        )
    
    parts = repo.split("/")
    if len(parts) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository must be in format 'owner/repo'",
        )
    
    owner, repo_name = parts
    
    # Validate state
    if state not in ["open", "closed", "all"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="State must be 'open', 'closed', or 'all'",
        )
    
    # Calculate updated_since if hours provided
    updated_since = None
    if hours:
        updated_since = datetime.utcnow() - timedelta(hours=hours)
    
    logger.info(
        "github_ingestion_requested",
        repo=repo,
        state=state,
        hours=hours,
        updated_since=updated_since.isoformat() if updated_since else None,
    )
    
    try:
        # Perform ingestion
        stats = await GitHubIngestionService.ingest_repository_prs(
            db=db,
            owner=owner,
            repo=repo_name,
            state=state,
            updated_since=updated_since,
        )
        
        message = (
            f"Successfully ingested {stats['prs_fetched']} PRs from {repo}. "
            f"Created {stats['tasks_created']} tasks, updated {stats['tasks_updated']} tasks."
        )
        
        if stats["errors"] > 0:
            message += f" {stats['errors']} errors occurred."
        
        return IngestResponse(
            success=True,
            message=message,
            stats=stats,
        )
        
    except GitHubRateLimitError as e:
        logger.error(
            "github_rate_limit_error",
            repo=repo,
            retry_after=e.retry_after,
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "GitHub API rate limit exceeded",
                "retry_after": e.retry_after,
                "message": "Please wait before retrying",
            },
        )
        
    except GitHubAPIError as e:
        logger.error(
            "github_api_error",
            repo=repo,
            status_code=e.status_code,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={
                "error": "GitHub API request failed",
                "message": str(e),
                "status_code": e.status_code,
            },
        )
        
    except ValueError as e:
        logger.error("github_config_error", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "GitHub integration not configured",
                "message": str(e),
            },
        )
        
    except Exception as e:
        logger.error(
            "github_ingestion_error",
            repo=repo,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "error": "Ingestion failed",
                "message": str(e),
            },
        )


@router.get("/health")
async def github_integration_health():
    """
    Check GitHub integration health.
    
    Returns:
        Health status
    """
    from src.config import get_settings
    
    settings = get_settings()
    
    has_token = bool(settings.github_token)
    
    return {
        "status": "healthy" if has_token else "not_configured",
        "github_configured": has_token,
        "api_url": settings.github_api_url,
    }


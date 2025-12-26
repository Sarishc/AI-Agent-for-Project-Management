"""GitHub sync background tasks."""
import asyncio
from datetime import datetime, timedelta

from sqlalchemy import select

from src.celery_app import celery_app
from src.database import get_db_context
from src.models.integration_config import IntegrationConfig
from src.models.sync_state import SyncState
from src.integrations.github.ingestion import GitHubIngestionService
from src.integrations.github.enhanced_ingestion import EnhancedGitHubIngestion
from src.services.sync_state_service import SyncStateService
from src.logging_config import get_logger

logger = get_logger(__name__)


@celery_app.task(name="src.tasks.github_sync.sync_github_repo_prs", bind=True, max_retries=3)
def sync_github_repo_prs(self, repo: str, state: str = "open"):
    """
    Sync GitHub repository PRs as a background task.
    
    Args:
        repo: Repository in format 'owner/repo'
        state: PR state ('open', 'closed', 'all')
        
    Returns:
        Sync statistics
    """
    logger.info("celery_task_started", task="sync_github_repo_prs", repo=repo, state=state)
    
    try:
        # Validate repo format
        if "/" not in repo or len(repo.split("/")) != 2:
            logger.error("invalid_repo_format", repo=repo)
            return {"success": False, "error": "Invalid repo format"}
        
        owner, repo_name = repo.split("/")
        
        # Run async code in sync context
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If there's already a running loop, create a new one
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        async def run_sync():
            async with get_db_context() as db:
                # Check for duplicate/recent sync to ensure idempotency
                last_sync = await SyncStateService.get_last_sync_time(
                    db=db,
                    source="github",
                    resource_type="pull_requests",
                    resource_identifier=repo,
                )
                
                # Skip if synced within last 5 minutes (idempotency window)
                if last_sync and datetime.utcnow() - last_sync < timedelta(minutes=5):
                    logger.info(
                        "sync_skipped_recent",
                        repo=repo,
                        last_sync=last_sync.isoformat(),
                    )
                    return {
                        "success": True,
                        "skipped": True,
                        "reason": "Recently synced",
                        "last_sync": last_sync.isoformat(),
                    }
                
                # Perform sync
                stats = await GitHubIngestionService.ingest_repository_prs(
                    db=db,
                    owner=owner,
                    repo=repo_name,
                    state=state,
                    updated_since=last_sync,
                )
                
                # Update integration config last_synced_at
                result = await db.execute(
                    select(IntegrationConfig).where(
                        IntegrationConfig.source == "github",
                        IntegrationConfig.resource_identifier == repo,
                    )
                )
                config = result.scalar_one_or_none()
                if config:
                    config.last_synced_at = datetime.utcnow()
                    await db.commit()
                
                logger.info("celery_task_completed", task="sync_github_repo_prs", repo=repo, stats=stats)
                return {"success": True, "stats": stats}
        
        result = loop.run_until_complete(run_sync())
        return result
        
    except Exception as e:
        logger.error("celery_task_failed", task="sync_github_repo_prs", repo=repo, error=str(e))
        
        # Retry with exponential backoff
        try:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        except self.MaxRetriesExceededError:
            return {"success": False, "error": str(e), "max_retries_exceeded": True}


@celery_app.task(name="src.tasks.github_sync.sync_github_repo_issues", bind=True, max_retries=3)
def sync_github_repo_issues(self, repo: str, state: str = "open"):
    """
    Sync GitHub repository issues as a background task.
    
    Args:
        repo: Repository in format 'owner/repo'
        state: Issue state ('open', 'closed', 'all')
        
    Returns:
        Sync statistics
    """
    logger.info("celery_task_started", task="sync_github_repo_issues", repo=repo, state=state)
    
    try:
        if "/" not in repo or len(repo.split("/")) != 2:
            logger.error("invalid_repo_format", repo=repo)
            return {"success": False, "error": "Invalid repo format"}
        
        owner, repo_name = repo.split("/")
        
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        async def run_sync():
            async with get_db_context() as db:
                # Check for recent sync (idempotency)
                last_sync = await SyncStateService.get_last_sync_time(
                    db=db,
                    source="github",
                    resource_type="issues",
                    resource_identifier=repo,
                )
                
                if last_sync and datetime.utcnow() - last_sync < timedelta(minutes=5):
                    logger.info("sync_skipped_recent", repo=repo, last_sync=last_sync.isoformat())
                    return {
                        "success": True,
                        "skipped": True,
                        "reason": "Recently synced",
                        "last_sync": last_sync.isoformat(),
                    }
                
                stats = await EnhancedGitHubIngestion.ingest_repository_issues(
                    db=db,
                    owner=owner,
                    repo=repo_name,
                    state=state,
                    updated_since=last_sync,
                )
                
                # Update config
                result = await db.execute(
                    select(IntegrationConfig).where(
                        IntegrationConfig.source == "github",
                        IntegrationConfig.resource_identifier == repo,
                    )
                )
                config = result.scalar_one_or_none()
                if config:
                    config.last_synced_at = datetime.utcnow()
                    await db.commit()
                
                logger.info("celery_task_completed", task="sync_github_repo_issues", repo=repo, stats=stats)
                return {"success": True, "stats": stats}
        
        result = loop.run_until_complete(run_sync())
        return result
        
    except Exception as e:
        logger.error("celery_task_failed", task="sync_github_repo_issues", repo=repo, error=str(e))
        try:
            raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
        except self.MaxRetriesExceededError:
            return {"success": False, "error": str(e), "max_retries_exceeded": True}


@celery_app.task(name="src.tasks.github_sync.sync_all_enabled_repos")
def sync_all_enabled_repos():
    """
    Sync all enabled repositories (scheduled task).
    
    This runs periodically via Celery Beat to sync all configured repos.
    """
    logger.info("celery_task_started", task="sync_all_enabled_repos")
    
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        async def run_sync_all():
            async with get_db_context() as db:
                # Get all enabled configs
                result = await db.execute(
                    select(IntegrationConfig).where(
                        IntegrationConfig.source == "github",
                        IntegrationConfig.is_enabled == True,
                    )
                )
                configs = result.scalars().all()
                
                logger.info("sync_all_enabled_repos_found", count=len(configs))
                
                results = []
                for config in configs:
                    repo = config.resource_identifier
                    
                    # Check if sync is due based on frequency
                    if config.last_synced_at:
                        next_sync_time = config.last_synced_at + timedelta(hours=config.sync_frequency_hours)
                        if datetime.utcnow() < next_sync_time:
                            logger.info(
                                "sync_skipped_not_due",
                                repo=repo,
                                next_sync=next_sync_time.isoformat(),
                            )
                            continue
                    
                    # Trigger sync tasks
                    pr_task = sync_github_repo_prs.delay(repo, state="all")
                    issue_task = sync_github_repo_issues.delay(repo, state="all")
                    
                    results.append({
                        "repo": repo,
                        "pr_task_id": pr_task.id,
                        "issue_task_id": issue_task.id,
                    })
                
                return {
                    "success": True,
                    "configs_processed": len(configs),
                    "syncs_triggered": len(results),
                    "results": results,
                }
        
        result = loop.run_until_complete(run_sync_all())
        logger.info("celery_task_completed", task="sync_all_enabled_repos", result=result)
        return result
        
    except Exception as e:
        logger.error("celery_task_failed", task="sync_all_enabled_repos", error=str(e))
        return {"success": False, "error": str(e)}


@celery_app.task(name="src.tasks.github_sync.cleanup_old_sync_states")
def cleanup_old_sync_states(days_to_keep: int = 90):
    """
    Clean up old sync states (maintenance task).
    
    Args:
        days_to_keep: Number of days of sync states to keep
    """
    logger.info("celery_task_started", task="cleanup_old_sync_states", days_to_keep=days_to_keep)
    
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        async def run_cleanup():
            async with get_db_context() as db:
                cutoff_date = datetime.utcnow() - timedelta(days=days_to_keep)
                
                # Delete old failed sync states
                result = await db.execute(
                    select(SyncState).where(
                        SyncState.status == "failed",
                        SyncState.last_sync_at < cutoff_date,
                    )
                )
                old_states = result.scalars().all()
                
                for state in old_states:
                    await db.delete(state)
                
                await db.commit()
                
                logger.info("cleanup_completed", deleted_count=len(old_states))
                return {"success": True, "deleted_count": len(old_states)}
        
        result = loop.run_until_complete(run_cleanup())
        return result
        
    except Exception as e:
        logger.error("celery_task_failed", task="cleanup_old_sync_states", error=str(e))
        return {"success": False, "error": str(e)}


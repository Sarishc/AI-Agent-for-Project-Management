"""Integration config management endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.integration_config import (
    IntegrationConfigCreate,
    IntegrationConfigResponse,
    IntegrationConfigUpdate,
)
from src.services.integration_config_service import IntegrationConfigService
from src.services.audit_service import AuditService
from src.tasks.github_sync import sync_github_repo_prs, sync_github_repo_issues
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/integrations/github/config", tags=["integrations", "config"])


@router.post("/", response_model=IntegrationConfigResponse, status_code=status.HTTP_201_CREATED)
async def create_integration_config(
    repo: str = Query(..., description="Repository in format 'owner/repo'"),
    sync_frequency_hours: int = Query(6, ge=1, le=168, description="Sync frequency in hours"),
    is_enabled: bool = Query(True, description="Enable automatic sync"),
    trigger_sync: bool = Query(False, description="Trigger immediate sync after creation"),
    db: AsyncSession = Depends(get_db),
):
    """
    Add a repository to the automatic sync schedule.
    
    Creates an integration config that will be used by Celery Beat
    to automatically sync PRs and issues from the specified repository.
    
    Args:
        repo: Repository in format 'owner/repo'
        sync_frequency_hours: How often to sync (in hours)
        is_enabled: Whether sync is enabled
        trigger_sync: Whether to trigger an immediate sync
        db: Database session
        
    Returns:
        Created integration config
    """
    # Validate repo format
    if "/" not in repo or len(repo.split("/")) != 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Repository must be in format 'owner/repo'",
        )
    
    logger.info("integration_config_create_requested", repo=repo)
    
    config_data = IntegrationConfigCreate(
        source="github",
        resource_type="repository",
        resource_identifier=repo,
        is_enabled=is_enabled,
        sync_frequency_hours=sync_frequency_hours,
    )
    
    try:
        # Get or create config
        config, created = await IntegrationConfigService.get_or_create_config(db, config_data)
        
        if not created:
            # Update existing config
            update_data = IntegrationConfigUpdate(
                is_enabled=is_enabled,
                sync_frequency_hours=sync_frequency_hours,
            )
            config = await IntegrationConfigService.update_config(db, config.id, update_data)
        
        # Log audit
        await AuditService.log_action(
            db=db,
            actor="system",
            action="create" if created else "update",
            entity_type="integration_config",
            entity_id=config.id,
            after={
                "repo": repo,
                "is_enabled": is_enabled,
                "sync_frequency_hours": sync_frequency_hours,
            },
        )
        
        await db.commit()
        
        # Trigger immediate sync if requested
        if trigger_sync and is_enabled:
            pr_task = sync_github_repo_prs.delay(repo, state="all")
            issue_task = sync_github_repo_issues.delay(repo, state="all")
            
            logger.info(
                "immediate_sync_triggered",
                repo=repo,
                pr_task_id=pr_task.id,
                issue_task_id=issue_task.id,
            )
        
        logger.info(
            "integration_config_created",
            config_id=config.id,
            repo=repo,
            created=created,
        )
        
        return config
        
    except Exception as e:
        logger.error("integration_config_creation_failed", repo=repo, error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create config: {str(e)}",
        )


@router.get("/", response_model=list[IntegrationConfigResponse])
async def list_integration_configs(
    source: str | None = Query(None, description="Filter by source (e.g., 'github')"),
    is_enabled: bool | None = Query(None, description="Filter by enabled status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """
    List all integration configs.
    
    Returns all configured repositories that are set up for automatic sync.
    
    Args:
        source: Filter by source system
        is_enabled: Filter by enabled status
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        List of integration configs
    """
    configs = await IntegrationConfigService.get_configs(
        db=db,
        source=source,
        is_enabled=is_enabled,
        skip=skip,
        limit=limit,
    )
    
    logger.info("integration_configs_retrieved", count=len(configs))
    return configs


@router.get("/{config_id}", response_model=IntegrationConfigResponse)
async def get_integration_config(
    config_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific integration config by ID."""
    config = await IntegrationConfigService.get_config(db, config_id)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Config with id {config_id} not found",
        )
    
    return config


@router.put("/{config_id}", response_model=IntegrationConfigResponse)
async def update_integration_config(
    config_id: int,
    config_data: IntegrationConfigUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update an integration config.
    
    Allows enabling/disabling sync or changing sync frequency.
    """
    config = await IntegrationConfigService.update_config(db, config_id, config_data)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Config with id {config_id} not found",
        )
    
    # Log audit
    await AuditService.log_action(
        db=db,
        actor="system",
        action="update",
        entity_type="integration_config",
        entity_id=config.id,
        after=config_data.model_dump(exclude_unset=True),
    )
    
    await db.commit()
    
    logger.info("integration_config_updated", config_id=config_id)
    return config


@router.delete("/{config_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_integration_config(
    config_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete an integration config (stops automatic sync)."""
    config = await IntegrationConfigService.get_config(db, config_id)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Config with id {config_id} not found",
        )
    
    # Log audit before deletion
    await AuditService.log_action(
        db=db,
        actor="system",
        action="delete",
        entity_type="integration_config",
        entity_id=config.id,
        before={
            "repo": config.resource_identifier,
            "is_enabled": config.is_enabled,
        },
    )
    
    deleted = await IntegrationConfigService.delete_config(db, config_id)
    
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete config",
        )
    
    await db.commit()
    logger.info("integration_config_deleted", config_id=config_id)


@router.post("/{config_id}/sync-now")
async def trigger_sync_now(
    config_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger an immediate sync for a specific config.
    
    Enqueues background tasks to sync PRs and issues immediately.
    """
    config = await IntegrationConfigService.get_config(db, config_id)
    
    if not config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Config with id {config_id} not found",
        )
    
    if not config.is_enabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Config is disabled. Enable it first.",
        )
    
    repo = config.resource_identifier
    
    # Trigger sync tasks
    pr_task = sync_github_repo_prs.delay(repo, state="all")
    issue_task = sync_github_repo_issues.delay(repo, state="all")
    
    logger.info(
        "manual_sync_triggered",
        config_id=config_id,
        repo=repo,
        pr_task_id=pr_task.id,
        issue_task_id=issue_task.id,
    )
    
    return {
        "success": True,
        "config_id": config_id,
        "repo": repo,
        "tasks": {
            "prs": pr_task.id,
            "issues": issue_task.id,
        },
        "message": "Sync tasks enqueued successfully",
    }


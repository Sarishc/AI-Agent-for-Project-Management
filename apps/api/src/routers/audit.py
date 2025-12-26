"""Audit log API endpoints."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.audit_log import AuditLogResponse
from src.services.audit_service import AuditService
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("/", response_model=list[AuditLogResponse])
async def get_audit_logs(
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of logs to return"),
    entity_type: str | None = Query(None, description="Filter by entity type"),
    entity_id: int | None = Query(None, description="Filter by entity ID"),
    actor: str | None = Query(None, description="Filter by actor"),
    hours: int | None = Query(None, ge=1, description="Filter logs from the last N hours"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get recent audit logs with optional filters.
    
    Args:
        limit: Maximum number of logs to return
        entity_type: Filter by entity type (e.g., "task", "project")
        entity_id: Filter by entity ID
        actor: Filter by actor (user email or system identifier)
        hours: Filter logs from the last N hours
        db: Database session
        
    Returns:
        List of audit logs
    """
    logs = await AuditService.get_recent_logs(
        db=db,
        limit=limit,
        entity_type=entity_type,
        entity_id=entity_id,
        actor=actor,
        hours=hours,
    )
    logger.info("audit_logs_retrieved", count=len(logs))
    return logs


@router.get("/entity/{entity_type}/{entity_id}", response_model=list[AuditLogResponse])
async def get_entity_history(
    entity_type: str,
    entity_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get the complete audit history for a specific entity.
    
    Args:
        entity_type: Entity type (e.g., "task", "project")
        entity_id: Entity ID
        db: Database session
        
    Returns:
        List of audit logs for the entity
    """
    logs = await AuditService.get_entity_history(db, entity_type, entity_id)
    logger.info("entity_history_retrieved", entity_type=entity_type, entity_id=entity_id, count=len(logs))
    return logs


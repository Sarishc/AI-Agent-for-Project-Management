"""Sync state service for tracking integration sync status."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.sync_state import SyncState
from src.logging_config import get_logger

logger = get_logger(__name__)


class SyncStateService:
    """Service for managing sync state."""

    @staticmethod
    async def get_or_create_sync_state(
        db: AsyncSession,
        source: str,
        resource_type: str,
        resource_identifier: str,
        project_id: int | None = None,
    ) -> SyncState:
        """
        Get existing sync state or create new one.
        
        Args:
            db: Database session
            source: Source system (e.g., "github")
            resource_type: Type of resource (e.g., "pull_requests", "issues")
            resource_identifier: Resource identifier (e.g., "owner/repo")
            project_id: Project ID (optional)
            
        Returns:
            Sync state
        """
        result = await db.execute(
            select(SyncState).where(
                SyncState.source == source,
                SyncState.resource_type == resource_type,
                SyncState.resource_identifier == resource_identifier,
            )
        )
        sync_state = result.scalar_one_or_none()
        
        if not sync_state:
            sync_state = SyncState(
                project_id=project_id,
                source=source,
                resource_type=resource_type,
                resource_identifier=resource_identifier,
                last_sync_at=datetime.utcnow(),
                status="success",
                items_synced=0,
            )
            db.add(sync_state)
            await db.flush()
            logger.info("sync_state_created", sync_state_id=sync_state.id)
        
        return sync_state

    @staticmethod
    async def update_sync_state(
        db: AsyncSession,
        sync_state_id: int,
        status: str,
        items_synced: int,
        error_message: str | None = None,
        cursor: str | None = None,
    ) -> SyncState:
        """
        Update sync state after sync operation.
        
        Args:
            db: Database session
            sync_state_id: Sync state ID
            status: Sync status ("success", "failed", "in_progress")
            items_synced: Number of items synced
            error_message: Error message (if failed)
            cursor: Cursor for pagination (optional)
            
        Returns:
            Updated sync state
        """
        result = await db.execute(
            select(SyncState).where(SyncState.id == sync_state_id)
        )
        sync_state = result.scalar_one_or_none()
        
        if sync_state:
            sync_state.last_sync_at = datetime.utcnow()
            sync_state.status = status
            sync_state.items_synced = items_synced
            sync_state.error_message = error_message
            if cursor is not None:
                sync_state.last_cursor = cursor
            
            await db.flush()
            logger.info(
                "sync_state_updated",
                sync_state_id=sync_state_id,
                status=status,
                items=items_synced,
            )
        
        return sync_state

    @staticmethod
    async def get_last_sync_time(
        db: AsyncSession,
        source: str,
        resource_type: str,
        resource_identifier: str,
    ) -> datetime | None:
        """
        Get last successful sync time.
        
        Args:
            db: Database session
            source: Source system
            resource_type: Resource type
            resource_identifier: Resource identifier
            
        Returns:
            Last sync time or None
        """
        result = await db.execute(
            select(SyncState).where(
                SyncState.source == source,
                SyncState.resource_type == resource_type,
                SyncState.resource_identifier == resource_identifier,
                SyncState.status == "success",
            )
        )
        sync_state = result.scalar_one_or_none()
        
        return sync_state.last_sync_at if sync_state else None


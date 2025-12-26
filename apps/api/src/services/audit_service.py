"""Audit service for logging operations."""
import json
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.audit_log import AuditLog


class AuditService:
    """Service for audit log operations."""

    @staticmethod
    async def log_action(
        db: AsyncSession,
        actor: str,
        action: str,
        entity_type: str,
        entity_id: int,
        before: dict | None = None,
        after: dict | None = None,
    ) -> AuditLog:
        """Log an action to the audit log."""
        audit_log = AuditLog(
            actor=actor,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            before_json=json.dumps(before) if before else None,
            after_json=json.dumps(after) if after else None,
        )
        db.add(audit_log)
        await db.commit()
        await db.refresh(audit_log)
        return audit_log

    @staticmethod
    async def get_audit_log(db: AsyncSession, log_id: int) -> AuditLog | None:
        """Get an audit log entry by ID."""
        result = await db.execute(select(AuditLog).where(AuditLog.id == log_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_recent_logs(
        db: AsyncSession,
        limit: int = 100,
        entity_type: str | None = None,
        entity_id: int | None = None,
        actor: str | None = None,
        hours: int | None = None,
    ) -> list[AuditLog]:
        """Get recent audit logs with optional filters."""
        query = select(AuditLog)

        # Apply filters
        if entity_type:
            query = query.where(AuditLog.entity_type == entity_type)
        if entity_id is not None:
            query = query.where(AuditLog.entity_id == entity_id)
        if actor:
            query = query.where(AuditLog.actor == actor)
        if hours:
            cutoff = datetime.utcnow() - timedelta(hours=hours)
            query = query.where(AuditLog.created_at >= cutoff)

        query = query.order_by(AuditLog.created_at.desc()).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def get_entity_history(
        db: AsyncSession,
        entity_type: str,
        entity_id: int,
    ) -> list[AuditLog]:
        """Get all audit logs for a specific entity."""
        result = await db.execute(
            select(AuditLog)
            .where(
                AuditLog.entity_type == entity_type,
                AuditLog.entity_id == entity_id,
            )
            .order_by(AuditLog.created_at.desc())
        )
        return list(result.scalars().all())


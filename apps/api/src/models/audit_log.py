"""Audit log model."""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class AuditLog(Base):
    """Audit log model for tracking changes."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)  # User email or system identifier
    action: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., "create", "update", "delete"
    entity_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., "task", "project", "user"
    entity_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    before_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string of state before change
    after_json: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON string of state after change
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    def __repr__(self) -> str:
        return f"<AuditLog(id={self.id}, actor={self.actor}, action={self.action}, entity_type={self.entity_type})>"


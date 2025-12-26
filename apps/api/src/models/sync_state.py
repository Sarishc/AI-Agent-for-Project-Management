"""Sync state model for tracking integration sync status."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class SyncState(Base):
    """Sync state for tracking integration sync status."""

    __tablename__ = "sync_states"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., "github"
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., "pull_requests", "issues"
    resource_identifier: Mapped[str] = mapped_column(String(500), nullable=False)  # e.g., "owner/repo"
    last_sync_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    last_cursor: Mapped[str | None] = mapped_column(Text, nullable=True)  # For pagination/cursor-based sync
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="success")  # success, failed, in_progress
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    items_synced: Mapped[int] = mapped_column(nullable=False, default=0)

    # Relationships
    project: Mapped["Project | None"] = relationship("Project", back_populates="sync_states")

    def __repr__(self) -> str:
        return f"<SyncState(source={self.source}, resource={self.resource_identifier}, last_sync={self.last_sync_at})>"


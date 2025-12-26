"""Integration configuration model for storing sync settings."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class IntegrationConfig(Base):
    """Configuration for external integrations."""

    __tablename__ = "integration_configs"
    __table_args__ = (
        UniqueConstraint("source", "resource_type", "resource_identifier", name="uix_source_resource"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., "github"
    resource_type: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., "repository"
    resource_identifier: Mapped[str] = mapped_column(String(500), nullable=False)  # e.g., "owner/repo"
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, index=True)
    sync_frequency_hours: Mapped[int] = mapped_column(nullable=False, default=6)  # How often to sync
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    project: Mapped["Project | None"] = relationship("Project", back_populates="integration_configs")

    def __repr__(self) -> str:
        return f"<IntegrationConfig(source={self.source}, resource={self.resource_identifier}, enabled={self.is_enabled})>"


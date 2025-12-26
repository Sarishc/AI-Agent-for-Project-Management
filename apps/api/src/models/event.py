"""Event model for raw ingested events."""
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base
from src.models.base import TimestampMixin


class Event(Base, TimestampMixin):
    """Event model for storing raw ingested events."""

    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int | None] = mapped_column(
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., "task.created", "webhook.received"
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)  # JSON string of event data

    # Relationships
    project: Mapped["Project | None"] = relationship("Project", back_populates="events")

    def __repr__(self) -> str:
        return f"<Event(id={self.id}, type={self.type}, project_id={self.project_id})>"


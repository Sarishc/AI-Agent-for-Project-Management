"""Insight model for storing risk and blocker detections."""
from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class InsightType(str, Enum):
    """Insight type enum."""

    RISK = "risk"
    BLOCKER = "blocker"


class Insight(Base):
    """Insight model for risk and blocker detection."""

    __tablename__ = "insights"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    type: Mapped[str] = mapped_column(String, nullable=False, index=True)  # 'risk' or 'blocker'
    severity: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    title: Mapped[str] = mapped_column(String, nullable=False)
    details_json: Mapped[str] = mapped_column(Text, nullable=False)  # Structured JSON details
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="insights")

    def __repr__(self) -> str:
        return f"<Insight(id={self.id}, type={self.type}, severity={self.severity}, title={self.title})>"


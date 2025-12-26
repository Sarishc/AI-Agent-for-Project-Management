"""Action proposal model for AI-suggested actions requiring human approval."""
from datetime import datetime
from enum import Enum

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, Float, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base


class ActionProposalStatus(str, Enum):
    """Action proposal status enum."""

    PROPOSED = "proposed"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXECUTED = "executed"
    FAILED = "failed"


class ActionProposal(Base):
    """Action proposal model for AI-suggested actions."""

    __tablename__ = "action_proposals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tool_name: Mapped[str] = mapped_column(String, nullable=False, index=True)  # e.g., 'assign_task', 'comment_pr', 'request_clarification'
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)  # Tool-specific parameters
    rationale: Mapped[str] = mapped_column(Text, nullable=False)  # Why this action is suggested
    confidence: Mapped[float] = mapped_column(Float, nullable=False)  # 0.0-1.0
    status: Mapped[str] = mapped_column(String, nullable=False, index=True, default=ActionProposalStatus.PROPOSED)  # proposed/approved/rejected/executed/failed
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="action_proposals")

    def __repr__(self) -> str:
        return f"<ActionProposal(id={self.id}, tool_name={self.tool_name}, status={self.status})>"

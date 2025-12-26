"""Comment model for PR/Issue comments."""
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base
from src.models.base import TimestampMixin


class Comment(Base, TimestampMixin):
    """Comment model for storing PR and issue comments."""

    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    author: Mapped[str] = mapped_column(String(255), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g., "github"
    external_id: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    external_url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Relationships
    task: Mapped["Task"] = relationship("Task", back_populates="comments")

    def __repr__(self) -> str:
        return f"<Comment(id={self.id}, task_id={self.task_id}, author={self.author})>"


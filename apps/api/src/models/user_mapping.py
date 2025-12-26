"""User mapping model for external identity mapping."""
from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database import Base
from src.models.base import TimestampMixin


class UserMapping(Base, TimestampMixin):
    """User mapping for external identities (e.g., GitHub users)."""

    __tablename__ = "user_mappings"
    __table_args__ = (
        UniqueConstraint("source", "external_id", name="uix_source_external_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(100), nullable=False, index=True)  # e.g., "github"
    external_id: Mapped[str] = mapped_column(String(255), nullable=False)  # External user ID
    external_username: Mapped[str] = mapped_column(String(255), nullable=False)  # External username

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="mappings")

    def __repr__(self) -> str:
        return f"<UserMapping(user_id={self.user_id}, source={self.source}, external_username={self.external_username})>"


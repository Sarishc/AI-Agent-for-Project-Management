"""User mapping service for external identity management."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.user import User
from src.models.user_mapping import UserMapping
from src.logging_config import get_logger

logger = get_logger(__name__)


class UserMappingService:
    """Service for managing user mappings to external systems."""

    @staticmethod
    async def get_or_create_mapping(
        db: AsyncSession,
        source: str,
        external_id: str,
        external_username: str,
        user_email: str | None = None,
    ) -> tuple[UserMapping, bool]:
        """
        Get existing mapping or create new one with user.
        
        Args:
            db: Database session
            source: Source system (e.g., "github")
            external_id: External user ID
            external_username: External username
            user_email: Email for new user (optional)
            
        Returns:
            Tuple of (mapping, created)
        """
        # Check if mapping exists
        result = await db.execute(
            select(UserMapping).where(
                UserMapping.source == source,
                UserMapping.external_id == external_id,
            )
        )
        mapping = result.scalar_one_or_none()
        
        if mapping:
            return mapping, False
        
        # Find or create user
        email = user_email or f"{external_username}@{source}.local"
        
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(
                name=external_username,
                email=email,
            )
            db.add(user)
            await db.flush()
            logger.info("user_created_for_mapping", user_id=user.id, source=source)
        
        # Create mapping
        mapping = UserMapping(
            user_id=user.id,
            source=source,
            external_id=external_id,
            external_username=external_username,
        )
        db.add(mapping)
        await db.flush()
        
        logger.info(
            "user_mapping_created",
            mapping_id=mapping.id,
            user_id=user.id,
            source=source,
            external_username=external_username,
        )
        
        return mapping, True

    @staticmethod
    async def get_user_by_external_id(
        db: AsyncSession,
        source: str,
        external_id: str,
    ) -> User | None:
        """
        Get user by external ID.
        
        Args:
            db: Database session
            source: Source system
            external_id: External user ID
            
        Returns:
            User or None
        """
        result = await db.execute(
            select(UserMapping).where(
                UserMapping.source == source,
                UserMapping.external_id == external_id,
            )
        )
        mapping = result.scalar_one_or_none()
        
        if mapping:
            result = await db.execute(select(User).where(User.id == mapping.user_id))
            return result.scalar_one_or_none()
        
        return None

    @staticmethod
    async def get_user_mappings(
        db: AsyncSession,
        user_id: int,
    ) -> list[UserMapping]:
        """
        Get all mappings for a user.
        
        Args:
            db: Database session
            user_id: User ID
            
        Returns:
            List of user mappings
        """
        result = await db.execute(
            select(UserMapping).where(UserMapping.user_id == user_id)
        )
        return list(result.scalars().all())


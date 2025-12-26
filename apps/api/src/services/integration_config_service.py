"""Integration config service."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.integration_config import IntegrationConfig
from src.schemas.integration_config import IntegrationConfigCreate, IntegrationConfigUpdate


class IntegrationConfigService:
    """Service for integration config operations."""

    @staticmethod
    async def create_config(
        db: AsyncSession,
        config_data: IntegrationConfigCreate,
    ) -> IntegrationConfig:
        """Create a new integration config."""
        config = IntegrationConfig(**config_data.model_dump())
        db.add(config)
        await db.commit()
        await db.refresh(config)
        return config

    @staticmethod
    async def get_config(
        db: AsyncSession,
        config_id: int,
    ) -> IntegrationConfig | None:
        """Get a config by ID."""
        result = await db.execute(
            select(IntegrationConfig).where(IntegrationConfig.id == config_id)
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_config_by_resource(
        db: AsyncSession,
        source: str,
        resource_type: str,
        resource_identifier: str,
    ) -> IntegrationConfig | None:
        """Get a config by resource identifier."""
        result = await db.execute(
            select(IntegrationConfig).where(
                IntegrationConfig.source == source,
                IntegrationConfig.resource_type == resource_type,
                IntegrationConfig.resource_identifier == resource_identifier,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_configs(
        db: AsyncSession,
        source: str | None = None,
        is_enabled: bool | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[IntegrationConfig]:
        """Get a list of configs with optional filters."""
        query = select(IntegrationConfig)

        if source:
            query = query.where(IntegrationConfig.source == source)
        if is_enabled is not None:
            query = query.where(IntegrationConfig.is_enabled == is_enabled)

        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def update_config(
        db: AsyncSession,
        config_id: int,
        config_data: IntegrationConfigUpdate,
    ) -> IntegrationConfig | None:
        """Update a config."""
        config = await IntegrationConfigService.get_config(db, config_id)
        if not config:
            return None

        update_data = config_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(config, field, value)

        await db.commit()
        await db.refresh(config)
        return config

    @staticmethod
    async def delete_config(db: AsyncSession, config_id: int) -> bool:
        """Delete a config."""
        config = await IntegrationConfigService.get_config(db, config_id)
        if not config:
            return False

        await db.delete(config)
        await db.commit()
        return True

    @staticmethod
    async def get_or_create_config(
        db: AsyncSession,
        config_data: IntegrationConfigCreate,
    ) -> tuple[IntegrationConfig, bool]:
        """Get existing config or create new one."""
        existing = await IntegrationConfigService.get_config_by_resource(
            db=db,
            source=config_data.source,
            resource_type=config_data.resource_type,
            resource_identifier=config_data.resource_identifier,
        )

        if existing:
            return existing, False

        config = await IntegrationConfigService.create_config(db, config_data)
        return config, True


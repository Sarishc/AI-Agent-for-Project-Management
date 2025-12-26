"""Integration config Pydantic schemas."""
from datetime import datetime
from pydantic import BaseModel, Field


class IntegrationConfigBase(BaseModel):
    """Base integration config schema."""

    source: str = Field(..., max_length=100)
    resource_type: str = Field(..., max_length=100)
    resource_identifier: str = Field(..., max_length=500)
    is_enabled: bool = True
    sync_frequency_hours: int = Field(6, ge=1, le=168)  # 1 hour to 7 days


class IntegrationConfigCreate(IntegrationConfigBase):
    """Schema for creating an integration config."""

    project_id: int | None = None


class IntegrationConfigUpdate(BaseModel):
    """Schema for updating an integration config."""

    is_enabled: bool | None = None
    sync_frequency_hours: int | None = Field(None, ge=1, le=168)


class IntegrationConfigResponse(IntegrationConfigBase):
    """Schema for integration config response."""

    id: int
    project_id: int | None
    last_synced_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


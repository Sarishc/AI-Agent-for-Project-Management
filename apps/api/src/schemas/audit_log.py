"""Audit log Pydantic schemas."""
from datetime import datetime
from pydantic import BaseModel


class AuditLogResponse(BaseModel):
    """Schema for audit log response."""

    id: int
    actor: str
    action: str
    entity_type: str
    entity_id: int
    before_json: str | None
    after_json: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


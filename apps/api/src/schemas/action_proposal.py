"""Pydantic schemas for action proposals."""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class ActionProposalCreate(BaseModel):
    """Request schema for creating an action proposal."""

    tool_name: str = Field(..., description="Name of the tool/action to execute")
    payload: Dict[str, Any] = Field(..., description="Tool-specific parameters as JSON")
    rationale: str = Field(..., description="Explanation of why this action is suggested")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score 0.0-1.0")


class ActionProposalResponse(BaseModel):
    """Response schema for an action proposal."""

    id: int
    project_id: int
    tool_name: str
    payload: Dict[str, Any]
    rationale: str
    confidence: float
    status: str  # proposed/approved/rejected/executed/failed
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ActionProposalSummary(BaseModel):
    """Summary information about an action proposal."""

    id: int
    project_id: int
    tool_name: str
    rationale: str
    confidence: float
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class ActionProposalListResponse(BaseModel):
    """Response for listing action proposals."""

    proposals: List[ActionProposalResponse]
    total: int
    proposed: int
    approved: int
    rejected: int
    executed: int

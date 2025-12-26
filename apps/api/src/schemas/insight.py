"""Pydantic schemas for insights."""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class Signal(BaseModel):
    """A detected signal (risk or issue indicator)."""

    signal_type: str = Field(..., description="Type of signal detected")
    severity: int = Field(..., ge=1, le=5, description="Severity level 1-5")
    title: str = Field(..., description="Brief title of the signal")
    description: str = Field(..., description="Detailed description")
    affected_items: List[str] = Field(default_factory=list, description="List of affected tasks/PRs/etc")
    metrics: Dict[str, Any] = Field(default_factory=dict, description="Relevant metrics")


class InsightDetails(BaseModel):
    """Structured details for an insight."""

    root_cause: str = Field(..., description="Identified root cause of the issue")
    impact: str = Field(..., description="Impact description")
    suggested_actions: List[str] = Field(..., description="List of suggested actions")
    affected_items: List[str] = Field(default_factory=list, description="List of affected items")
    metrics: Dict[str, Any] = Field(default_factory=dict, description="Relevant metrics")
    confidence: float = Field(default=0.8, ge=0.0, le=1.0, description="Confidence score")


class InsightResponse(BaseModel):
    """Response schema for an insight."""

    id: int
    project_id: int
    type: str  # 'risk' or 'blocker'
    severity: int  # 1-5
    title: str
    details: InsightDetails
    created_at: datetime

    class Config:
        from_attributes = True


class InsightSummary(BaseModel):
    """Summary information about an insight."""

    id: int
    project_id: int
    type: str
    severity: int
    title: str
    created_at: datetime

    class Config:
        from_attributes = True


class InsightRunRequest(BaseModel):
    """Request schema for running insight detection."""

    stale_task_days: int = Field(default=7, ge=1, description="Days to consider task stale")
    max_in_progress_per_assignee: int = Field(default=5, ge=1, description="Max in-progress tasks per assignee")
    stale_pr_days: int = Field(default=3, ge=1, description="Days to consider PR stale")
    analyze_with_llm: bool = Field(default=True, description="Use LLM to analyze signals")


class InsightRunResponse(BaseModel):
    """Response schema for insight detection run."""

    insights_created: int = Field(..., description="Number of insights created")
    signals_detected: int = Field(..., description="Number of signals detected")
    insights: List[InsightResponse] = Field(..., description="Created insights")


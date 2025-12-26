"""Pydantic schemas for reports."""
from datetime import datetime
from typing import List

from pydantic import BaseModel, Field


class ReportHighlight(BaseModel):
    """A highlight item in the report."""

    text: str = Field(..., description="The highlight text")


class ReportTask(BaseModel):
    """A task item in the report."""

    title: str = Field(..., description="Task title")
    details: str = Field(default="", description="Additional details or context")


class ReportBlocker(BaseModel):
    """A blocker or impediment."""

    issue: str = Field(..., description="Description of the blocker")
    impact: str = Field(default="", description="Impact of this blocker")


class ReportRisk(BaseModel):
    """A risk or concern."""

    risk: str = Field(..., description="Description of the risk")
    severity: str = Field(default="medium", description="Severity level (low/medium/high)")


class ReportNextStep(BaseModel):
    """A recommended next step or action item."""

    action: str = Field(..., description="The action to take")
    priority: str = Field(default="medium", description="Priority (low/medium/high)")


class ReportQuestion(BaseModel):
    """An open question or clarification needed."""

    question: str = Field(..., description="The question being asked")


class ReportContent(BaseModel):
    """The structured content of a project status report."""

    highlights: List[str] = Field(
        default_factory=list,
        description="Key highlights and achievements during this period",
    )
    completed: List[str] = Field(
        default_factory=list,
        description="Tasks and work items that were completed",
    )
    in_progress: List[str] = Field(
        default_factory=list,
        description="Tasks currently being worked on",
    )
    blockers: List[str] = Field(
        default_factory=list,
        description="Current blockers and impediments",
    )
    risks: List[str] = Field(
        default_factory=list,
        description="Identified risks and concerns",
    )
    next_steps: List[str] = Field(
        default_factory=list,
        description="Recommended next steps and action items",
    )
    questions: List[str] = Field(
        default_factory=list,
        description="Open questions and clarifications needed",
    )

    class Config:
        json_schema_extra = {
            "example": {
                "highlights": [
                    "Successfully merged 15 pull requests",
                    "Completed authentication module ahead of schedule",
                ],
                "completed": [
                    "User login flow with OAuth",
                    "Database schema migration",
                    "API documentation",
                ],
                "in_progress": [
                    "Payment integration (80% complete)",
                    "Email notification system (in review)",
                ],
                "blockers": [
                    "Waiting on third-party API access approval",
                    "Database performance issues on staging",
                ],
                "risks": [
                    "Timeline may slip if DB performance not resolved by EOW",
                    "Dependencies on external team for testing resources",
                ],
                "next_steps": [
                    "Complete payment integration testing",
                    "Deploy authentication module to production",
                    "Schedule team sync on DB optimization",
                ],
                "questions": [
                    "Should we proceed with Option A or B for caching strategy?",
                    "When is the feature freeze date for next release?",
                ],
            }
        }


class ReportCreate(BaseModel):
    """Request schema for creating a report."""

    days: int = Field(
        default=7,
        ge=1,
        le=90,
        description="Number of days to include in the report (1-90)",
    )


class ReportResponse(BaseModel):
    """Response schema for a report."""

    id: int
    project_id: int
    period_start: datetime
    period_end: datetime
    report: ReportContent
    created_at: datetime

    class Config:
        from_attributes = True


class ReportSummary(BaseModel):
    """Summary information about a report."""

    id: int
    project_id: int
    period_start: datetime
    period_end: datetime
    created_at: datetime

    class Config:
        from_attributes = True


"""Task Pydantic schemas."""
from datetime import datetime
from pydantic import BaseModel, Field

from src.models.task import TaskStatus, TaskPriority


class TaskBase(BaseModel):
    """Base task schema."""

    title: str = Field(..., min_length=1, max_length=500)
    description: str | None = None
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee_id: int | None = None
    due_date: datetime | None = None
    source: str | None = Field(None, max_length=100)
    external_id: str | None = Field(None, max_length=255)


class TaskCreate(TaskBase):
    """Schema for creating a task."""

    project_id: int


class TaskUpdate(BaseModel):
    """Schema for updating a task."""

    title: str | None = Field(None, min_length=1, max_length=500)
    description: str | None = None
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    assignee_id: int | None = None
    due_date: datetime | None = None
    source: str | None = Field(None, max_length=100)
    external_id: str | None = Field(None, max_length=255)


class TaskResponse(TaskBase):
    """Schema for task response."""

    id: int
    project_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskFilter(BaseModel):
    """Schema for filtering tasks."""

    project_id: int | None = None
    status: TaskStatus | None = None
    assignee_id: int | None = None
    priority: TaskPriority | None = None


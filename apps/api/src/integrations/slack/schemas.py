"""Pydantic schemas for Slack integration."""
from typing import List, Optional
from pydantic import BaseModel, Field


class SlackMessage(BaseModel):
    """Slack message representation."""

    ts: str = Field(..., description="Message timestamp")
    text: str = Field(..., description="Message text")
    user: Optional[str] = Field(None, description="User ID")
    user_name: Optional[str] = Field(None, description="User display name")
    channel: str = Field(..., description="Channel ID")
    channel_name: Optional[str] = Field(None, description="Channel name")


class SlackChannel(BaseModel):
    """Slack channel representation."""

    id: str = Field(..., description="Channel ID")
    name: str = Field(..., description="Channel name")
    is_private: bool = Field(default=False, description="Is private channel")
    num_members: Optional[int] = Field(None, description="Number of members")


class ExtractTasksRequest(BaseModel):
    """Request to extract tasks from Slack messages."""

    messages: List[SlackMessage] = Field(..., description="Messages to extract tasks from")
    project_id: int = Field(..., description="Project ID to associate tasks with")


class ExtractedTask(BaseModel):
    """A task extracted from Slack messages."""

    title: str = Field(..., description="Task title")
    description: str = Field(..., description="Task description")
    priority: str = Field(default="medium", description="Priority (low/medium/high)")
    source_message_ts: str = Field(..., description="Timestamp of source message")
    source_user: Optional[str] = Field(None, description="User who wrote the message")


class ExtractTasksResponse(BaseModel):
    """Response from task extraction."""

    tasks: List[ExtractedTask] = Field(..., description="Extracted tasks")
    messages_processed: int = Field(..., description="Number of messages processed")


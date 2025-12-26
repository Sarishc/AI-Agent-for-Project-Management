"""Extended GitHub API schemas for issues and comments."""
from datetime import datetime
from pydantic import BaseModel, Field

from src.integrations.github.schemas import GitHubUser, GitHubLabel


class GitHubIssue(BaseModel):
    """GitHub issue schema."""

    id: int
    number: int
    title: str
    body: str | None = None
    state: str  # "open", "closed"
    html_url: str
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    user: GitHubUser
    assignees: list[GitHubUser] = Field(default_factory=list)
    labels: list[GitHubLabel] = Field(default_factory=list)
    comments: int = 0  # Comment count


class GitHubComment(BaseModel):
    """GitHub comment schema (for issues and PRs)."""

    id: int
    body: str
    user: GitHubUser
    created_at: datetime
    updated_at: datetime
    html_url: str


class GitHubIssueResponse(BaseModel):
    """Response from issue list endpoint."""

    issues: list[GitHubIssue]
    total_count: int


"""GitHub API response schemas."""
from datetime import datetime
from pydantic import BaseModel, Field


class GitHubUser(BaseModel):
    """GitHub user schema."""

    login: str
    id: int
    avatar_url: str | None = None
    html_url: str | None = None
    type: str | None = None


class GitHubLabel(BaseModel):
    """GitHub label schema."""

    name: str
    color: str
    description: str | None = None


class GitHubRepo(BaseModel):
    """GitHub repository schema."""

    id: int
    name: str
    full_name: str
    description: str | None = None
    html_url: str
    default_branch: str = "main"
    owner: GitHubUser


class GitHubPullRequest(BaseModel):
    """GitHub pull request schema."""

    id: int
    number: int
    title: str
    state: str  # "open", "closed"
    html_url: str
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    merged_at: datetime | None = None
    user: GitHubUser
    draft: bool = False


class GitHubCheckRun(BaseModel):
    """GitHub check run schema."""

    name: str
    status: str  # "queued", "in_progress", "completed"
    conclusion: str | None = None  # "success", "failure", "neutral", "cancelled", "skipped", etc.


class GitHubPRDetail(BaseModel):
    """Detailed GitHub pull request schema."""

    id: int
    number: int
    title: str
    body: str | None = None
    state: str  # "open", "closed"
    html_url: str
    created_at: datetime
    updated_at: datetime
    closed_at: datetime | None = None
    merged_at: datetime | None = None
    merged: bool = False
    user: GitHubUser
    assignees: list[GitHubUser] = Field(default_factory=list)
    requested_reviewers: list[GitHubUser] = Field(default_factory=list)
    labels: list[GitHubLabel] = Field(default_factory=list)
    draft: bool = False
    head: dict | None = None  # Branch info
    base: dict | None = None  # Target branch info


class GitHubPRResponse(BaseModel):
    """Response from PR list endpoint."""

    prs: list[GitHubPullRequest]
    total_count: int


class GitHubRepoResponse(BaseModel):
    """Response from repo list endpoint."""

    repos: list[GitHubRepo]
    total_count: int


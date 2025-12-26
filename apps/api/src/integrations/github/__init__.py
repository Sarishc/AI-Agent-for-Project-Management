"""GitHub integration module."""
from src.integrations.github.client import GitHubClient
from src.integrations.github.schemas import (
    GitHubRepo,
    GitHubPullRequest,
    GitHubPRDetail,
    GitHubUser,
)

__all__ = [
    "GitHubClient",
    "GitHubRepo",
    "GitHubPullRequest",
    "GitHubPRDetail",
    "GitHubUser",
]


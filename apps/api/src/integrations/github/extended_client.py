"""Extended GitHub client with additional methods for issues, comments, and updates."""
from datetime import datetime
from typing import Any

from src.integrations.github.client import GitHubClient
from src.integrations.github.extended_schemas import GitHubIssue, GitHubComment, GitHubIssueResponse
from src.logging_config import get_logger

logger = get_logger(__name__)


class ExtendedGitHubClient(GitHubClient):
    """Extended GitHub client with additional functionality."""

    async def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        updated_since: datetime | None = None,
        per_page: int = 30,
    ) -> GitHubIssueResponse:
        """
        List issues for a repository.
        
        Args:
            owner: Repository owner
            repo: Repository name
            state: Issue state ("open", "closed", "all")
            updated_since: Only return issues updated after this date
            per_page: Number of results per page (max 100)
            
        Returns:
            List of issues
        """
        endpoint = f"/repos/{owner}/{repo}/issues"
        params: dict[str, Any] = {
            "state": state,
            "per_page": min(per_page, 100),
            "sort": "updated",
            "direction": "desc",
        }
        
        if updated_since:
            params["since"] = updated_since.isoformat()
        
        logger.info(
            "github_list_issues",
            owner=owner,
            repo=repo,
            state=state,
            updated_since=updated_since.isoformat() if updated_since else None,
        )
        
        data = await self._request("GET", endpoint, params=params)
        
        # Filter out pull requests (GitHub issues API includes PRs)
        issues_only = [item for item in data if "pull_request" not in item]
        issues = [GitHubIssue(**issue) for issue in issues_only]
        
        logger.info("github_issues_retrieved", count=len(issues), owner=owner, repo=repo)
        return GitHubIssueResponse(issues=issues, total_count=len(issues))

    async def get_issue(
        self,
        owner: str,
        repo: str,
        issue_number: int,
    ) -> GitHubIssue:
        """
        Get detailed information about an issue.
        
        Args:
            owner: Repository owner
            repo: Repository name
            issue_number: Issue number
            
        Returns:
            Issue details
        """
        endpoint = f"/repos/{owner}/{repo}/issues/{issue_number}"
        
        logger.info("github_get_issue", owner=owner, repo=repo, issue_number=issue_number)
        
        data = await self._request("GET", endpoint)
        issue = GitHubIssue(**data)
        
        logger.info("github_issue_retrieved", owner=owner, repo=repo, issue_number=issue_number)
        return issue

    async def get_issue_comments(
        self,
        owner: str,
        repo: str,
        issue_number: int,
    ) -> list[GitHubComment]:
        """
        Get comments for an issue.
        
        Args:
            owner: Repository owner
            repo: Repository name
            issue_number: Issue number
            
        Returns:
            List of comments
        """
        endpoint = f"/repos/{owner}/{repo}/issues/{issue_number}/comments"
        
        logger.info("github_get_issue_comments", owner=owner, repo=repo, issue_number=issue_number)
        
        data = await self._request("GET", endpoint)
        comments = [GitHubComment(**comment) for comment in data]
        
        logger.info("github_comments_retrieved", count=len(comments))
        return comments

    async def get_pr_comments(
        self,
        owner: str,
        repo: str,
        pr_number: int,
    ) -> list[GitHubComment]:
        """
        Get comments for a pull request (issue comments, not review comments).
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: Pull request number
            
        Returns:
            List of comments
        """
        # PR comments are accessed via issues endpoint
        return await self.get_issue_comments(owner, repo, pr_number)

    async def create_issue_comment(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        body: str,
    ) -> GitHubComment:
        """
        Create a comment on an issue or PR.
        
        Args:
            owner: Repository owner
            repo: Repository name
            issue_number: Issue/PR number
            body: Comment body (Markdown)
            
        Returns:
            Created comment
        """
        endpoint = f"/repos/{owner}/{repo}/issues/{issue_number}/comments"
        
        logger.info("github_create_comment", owner=owner, repo=repo, issue_number=issue_number)
        
        data = await self._request("POST", endpoint, json_data={"body": body})
        comment = GitHubComment(**data)
        
        logger.info("github_comment_created", comment_id=comment.id)
        return comment

    async def update_issue(
        self,
        owner: str,
        repo: str,
        issue_number: int,
        title: str | None = None,
        body: str | None = None,
        state: str | None = None,
        labels: list[str] | None = None,
        assignees: list[str] | None = None,
    ) -> GitHubIssue:
        """
        Update an issue.
        
        Args:
            owner: Repository owner
            repo: Repository name
            issue_number: Issue number
            title: New title
            body: New body
            state: New state ("open" or "closed")
            labels: List of label names
            assignees: List of assignee usernames
            
        Returns:
            Updated issue
        """
        endpoint = f"/repos/{owner}/{repo}/issues/{issue_number}"
        
        update_data: dict[str, Any] = {}
        if title is not None:
            update_data["title"] = title
        if body is not None:
            update_data["body"] = body
        if state is not None:
            update_data["state"] = state
        if labels is not None:
            update_data["labels"] = labels
        if assignees is not None:
            update_data["assignees"] = assignees
        
        logger.info(
            "github_update_issue",
            owner=owner,
            repo=repo,
            issue_number=issue_number,
            updates=list(update_data.keys()),
        )
        
        data = await self._request("PATCH", endpoint, json_data=update_data)
        issue = GitHubIssue(**data)
        
        logger.info("github_issue_updated", issue_number=issue_number)
        return issue

    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: str | None = None,
        labels: list[str] | None = None,
        assignees: list[str] | None = None,
    ) -> GitHubIssue:
        """
        Create a new issue.
        
        Args:
            owner: Repository owner
            repo: Repository name
            title: Issue title
            body: Issue body (Markdown)
            labels: List of label names
            assignees: List of assignee usernames
            
        Returns:
            Created issue
        """
        endpoint = f"/repos/{owner}/{repo}/issues"
        
        issue_data: dict[str, Any] = {"title": title}
        if body is not None:
            issue_data["body"] = body
        if labels:
            issue_data["labels"] = labels
        if assignees:
            issue_data["assignees"] = assignees
        
        logger.info("github_create_issue", owner=owner, repo=repo, title=title)
        
        data = await self._request("POST", endpoint, json_data=issue_data)
        issue = GitHubIssue(**data)
        
        logger.info("github_issue_created", issue_number=issue.number)
        return issue


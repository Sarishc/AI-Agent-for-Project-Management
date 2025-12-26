"""GitHub API client wrapper."""
import asyncio
from datetime import datetime
from typing import Any

import httpx
from httpx import HTTPStatusError, RequestError

from src.config import get_settings
from src.integrations.github.schemas import (
    GitHubRepo,
    GitHubPullRequest,
    GitHubPRDetail,
    GitHubRepoResponse,
    GitHubPRResponse,
)
from src.logging_config import get_logger

logger = get_logger(__name__)


class GitHubAPIError(Exception):
    """GitHub API error."""

    def __init__(self, message: str, status_code: int | None = None, retry_after: int | None = None):
        self.message = message
        self.status_code = status_code
        self.retry_after = retry_after
        super().__init__(self.message)


class GitHubRateLimitError(GitHubAPIError):
    """GitHub rate limit exceeded."""

    pass


class GitHubClient:
    """
    GitHub API client with typed methods.
    
    Handles authentication, rate limiting, and error handling.
    """

    def __init__(self, token: str | None = None):
        """
        Initialize GitHub client.
        
        Args:
            token: GitHub personal access token. If not provided, uses settings.
        """
        settings = get_settings()
        self.token = token or settings.github_token
        self.api_url = settings.github_api_url
        
        if not self.token:
            raise ValueError("GitHub token is required. Set GITHUB_TOKEN environment variable.")
        
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        
        self.client = httpx.AsyncClient(
            base_url=self.api_url,
            headers=self.headers,
            timeout=30.0,
        )
        
        logger.info("github_client_initialized", api_url=self.api_url)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def __aenter__(self):
        """Async context manager entry."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()

    def _handle_rate_limit(self, response: httpx.Response) -> None:
        """
        Handle GitHub rate limiting.
        
        Args:
            response: HTTP response
            
        Raises:
            GitHubRateLimitError: If rate limit is exceeded
        """
        remaining = int(response.headers.get("X-RateLimit-Remaining", 1))
        reset_timestamp = int(response.headers.get("X-RateLimit-Reset", 0))
        
        if remaining == 0:
            retry_after = max(0, reset_timestamp - int(datetime.utcnow().timestamp()))
            logger.warning(
                "github_rate_limit_exceeded",
                retry_after=retry_after,
                reset_timestamp=reset_timestamp,
            )
            raise GitHubRateLimitError(
                f"GitHub API rate limit exceeded. Retry after {retry_after} seconds.",
                status_code=429,
                retry_after=retry_after,
            )
        
        # Log if we're getting close to the limit
        if remaining < 100:
            logger.warning("github_rate_limit_low", remaining=remaining)

    async def _request(
        self,
        method: str,
        endpoint: str,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> dict[str, Any] | list[dict[str, Any]]:
        """
        Make a request to the GitHub API.
        
        Args:
            method: HTTP method
            endpoint: API endpoint
            params: Query parameters
            json_data: JSON body
            
        Returns:
            Response data
            
        Raises:
            GitHubAPIError: If the request fails
            GitHubRateLimitError: If rate limit is exceeded
        """
        try:
            response = await self.client.request(
                method=method,
                url=endpoint,
                params=params,
                json=json_data,
            )
            
            # Check rate limiting before raising for status
            self._handle_rate_limit(response)
            
            # Raise for HTTP errors
            response.raise_for_status()
            
            return response.json()
            
        except HTTPStatusError as e:
            if e.response.status_code == 403:
                # Check if it's a rate limit error
                if "rate limit" in e.response.text.lower():
                    retry_after = int(e.response.headers.get("Retry-After", 3600))
                    raise GitHubRateLimitError(
                        "GitHub API rate limit exceeded",
                        status_code=403,
                        retry_after=retry_after,
                    )
            
            logger.error(
                "github_api_error",
                status_code=e.response.status_code,
                endpoint=endpoint,
                error=str(e),
            )
            raise GitHubAPIError(
                f"GitHub API request failed: {e.response.status_code}",
                status_code=e.response.status_code,
            )
            
        except RequestError as e:
            logger.error("github_request_error", endpoint=endpoint, error=str(e))
            raise GitHubAPIError(f"GitHub API request failed: {str(e)}")

    async def list_repos(
        self,
        org: str | None = None,
        user: str | None = None,
        per_page: int = 30,
    ) -> GitHubRepoResponse:
        """
        List repositories for an organization or user.
        
        Args:
            org: Organization name
            user: User login
            per_page: Number of results per page (max 100)
            
        Returns:
            List of repositories
        """
        if org:
            endpoint = f"/orgs/{org}/repos"
        elif user:
            endpoint = f"/users/{user}/repos"
        else:
            endpoint = "/user/repos"
        
        params = {"per_page": min(per_page, 100)}
        
        logger.info("github_list_repos", endpoint=endpoint, per_page=per_page)
        
        data = await self._request("GET", endpoint, params=params)
        repos = [GitHubRepo(**repo) for repo in data]
        
        logger.info("github_repos_retrieved", count=len(repos))
        return GitHubRepoResponse(repos=repos, total_count=len(repos))

    async def list_pull_requests(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        updated_since: datetime | None = None,
        per_page: int = 30,
    ) -> GitHubPRResponse:
        """
        List pull requests for a repository.
        
        Args:
            owner: Repository owner
            repo: Repository name
            state: PR state ("open", "closed", "all")
            updated_since: Only return PRs updated after this date
            per_page: Number of results per page (max 100)
            
        Returns:
            List of pull requests
        """
        endpoint = f"/repos/{owner}/{repo}/pulls"
        params: dict[str, Any] = {
            "state": state,
            "per_page": min(per_page, 100),
            "sort": "updated",
            "direction": "desc",
        }
        
        logger.info(
            "github_list_prs",
            owner=owner,
            repo=repo,
            state=state,
            updated_since=updated_since.isoformat() if updated_since else None,
        )
        
        data = await self._request("GET", endpoint, params=params)
        prs = [GitHubPullRequest(**pr) for pr in data]
        
        # Filter by updated_since if provided
        if updated_since:
            prs = [pr for pr in prs if pr.updated_at >= updated_since]
        
        logger.info("github_prs_retrieved", count=len(prs), owner=owner, repo=repo)
        return GitHubPRResponse(prs=prs, total_count=len(prs))

    async def get_pull_request(
        self,
        owner: str,
        repo: str,
        pr_number: int,
    ) -> GitHubPRDetail:
        """
        Get detailed information about a pull request.
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: Pull request number
            
        Returns:
            Pull request details
        """
        endpoint = f"/repos/{owner}/{repo}/pulls/{pr_number}"
        
        logger.info("github_get_pr", owner=owner, repo=repo, pr_number=pr_number)
        
        data = await self._request("GET", endpoint)
        pr = GitHubPRDetail(**data)
        
        logger.info("github_pr_retrieved", owner=owner, repo=repo, pr_number=pr_number)
        return pr

    async def get_check_runs(
        self,
        owner: str,
        repo: str,
        ref: str,
    ) -> list[dict[str, Any]]:
        """
        Get check runs for a commit/PR.
        
        Args:
            owner: Repository owner
            repo: Repository name
            ref: Git reference (commit SHA, branch, or tag)
            
        Returns:
            List of check runs
        """
        endpoint = f"/repos/{owner}/{repo}/commits/{ref}/check-runs"
        
        logger.info("github_get_check_runs", owner=owner, repo=repo, ref=ref)
        
        data = await self._request("GET", endpoint)
        check_runs = data.get("check_runs", [])
        
        logger.info("github_check_runs_retrieved", count=len(check_runs))
        return check_runs

    async def get_pr_reviews(
        self,
        owner: str,
        repo: str,
        pr_number: int,
    ) -> list[dict[str, Any]]:
        """
        Get reviews for a pull request.
        
        Args:
            owner: Repository owner
            repo: Repository name
            pr_number: Pull request number
            
        Returns:
            List of reviews
        """
        endpoint = f"/repos/{owner}/{repo}/pulls/{pr_number}/reviews"
        
        logger.info("github_get_pr_reviews", owner=owner, repo=repo, pr_number=pr_number)
        
        data = await self._request("GET", endpoint)
        
        logger.info("github_reviews_retrieved", count=len(data))
        return data


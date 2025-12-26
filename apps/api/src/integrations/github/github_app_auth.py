"""GitHub App authentication support."""
import time
import jwt
from datetime import datetime, timedelta

from src.config import get_settings
from src.integrations.github.client import GitHubClient
from src.logging_config import get_logger

logger = get_logger(__name__)


class GitHubAppAuth:
    """GitHub App authentication handler."""

    @staticmethod
    def generate_jwt() -> str:
        """
        Generate JWT for GitHub App authentication.
        
        Returns:
            JWT token
        """
        settings = get_settings()
        
        if not settings.github_app_id or not settings.github_app_private_key:
            raise ValueError("GitHub App ID and private key are required")
        
        # GitHub requires time to be in seconds
        now = int(time.time())
        
        # JWT expires after 10 minutes (GitHub's maximum)
        payload = {
            "iat": now,  # Issued at time
            "exp": now + (10 * 60),  # Expiration time (10 minutes)
            "iss": settings.github_app_id,  # Issuer (GitHub App ID)
        }
        
        # Sign JWT with private key
        token = jwt.encode(
            payload,
            settings.github_app_private_key,
            algorithm="RS256",
        )
        
        logger.info("github_app_jwt_generated", app_id=settings.github_app_id)
        return token

    @staticmethod
    async def get_installation_token(installation_id: str) -> str:
        """
        Get installation access token for a GitHub App installation.
        
        Args:
            installation_id: GitHub App installation ID
            
        Returns:
            Installation access token
        """
        # Generate JWT
        jwt_token = GitHubAppAuth.generate_jwt()
        
        # Create temporary client with JWT
        settings = get_settings()
        temp_client = GitHubClient(token=jwt_token)
        
        try:
            # Request installation token
            endpoint = f"/app/installations/{installation_id}/access_tokens"
            data = await temp_client._request("POST", endpoint)
            
            installation_token = data["token"]
            expires_at = data["expires_at"]
            
            logger.info(
                "github_app_installation_token_obtained",
                installation_id=installation_id,
                expires_at=expires_at,
            )
            
            return installation_token
            
        finally:
            await temp_client.close()

    @staticmethod
    async def list_installations() -> list[dict]:
        """
        List all installations of the GitHub App.
        
        Returns:
            List of installations
        """
        # Generate JWT
        jwt_token = GitHubAppAuth.generate_jwt()
        
        # Create temporary client with JWT
        temp_client = GitHubClient(token=jwt_token)
        
        try:
            endpoint = "/app/installations"
            data = await temp_client._request("GET", endpoint)
            
            logger.info("github_app_installations_listed", count=len(data))
            return data
            
        finally:
            await temp_client.close()


class GitHubAppClient(GitHubClient):
    """GitHub client that uses GitHub App authentication."""

    def __init__(self, installation_id: str):
        """
        Initialize client with GitHub App installation.
        
        Args:
            installation_id: GitHub App installation ID
        """
        self.installation_id = installation_id
        self._installation_token = None
        self._token_expires_at = None
        
        # Don't call parent __init__ yet, we'll set token dynamically
        settings = get_settings()
        self.api_url = settings.github_api_url
        
        logger.info("github_app_client_initialized", installation_id=installation_id)

    async def _ensure_token(self):
        """Ensure we have a valid installation token."""
        now = datetime.utcnow()
        
        # Refresh token if it's None or expires within 5 minutes
        if (
            not self._installation_token
            or not self._token_expires_at
            or self._token_expires_at < now + timedelta(minutes=5)
        ):
            self._installation_token = await GitHubAppAuth.get_installation_token(
                self.installation_id
            )
            # GitHub installation tokens are valid for 1 hour
            self._token_expires_at = now + timedelta(hours=1)
            
            # Update client headers
            self.headers = {
                "Authorization": f"Bearer {self._installation_token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
            }
            
            # Reinitialize httpx client
            import httpx
            if hasattr(self, 'client'):
                await self.client.aclose()
            
            self.client = httpx.AsyncClient(
                base_url=self.api_url,
                headers=self.headers,
                timeout=30.0,
            )
            
            logger.info("github_app_token_refreshed", installation_id=self.installation_id)

    async def _request(self, method: str, endpoint: str, params=None, json_data=None):
        """Override _request to ensure token is valid."""
        await self._ensure_token()
        return await super()._request(method, endpoint, params, json_data)


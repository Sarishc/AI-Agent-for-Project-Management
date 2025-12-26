"""GitHub App specific endpoints."""
from fastapi import APIRouter, HTTPException, status

from src.integrations.github.github_app_auth import GitHubAppAuth, GitHubAppClient
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/integrations/github/app", tags=["integrations", "github-app"])


@router.get("/installations")
async def list_installations():
    """
    List all GitHub App installations.
    
    Requires GitHub App configuration (APP_ID and PRIVATE_KEY).
    """
    try:
        installations = await GitHubAppAuth.list_installations()
        return {
            "success": True,
            "count": len(installations),
            "installations": installations,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "GitHub App not configured", "message": str(e)},
        )
    except Exception as e:
        logger.error("github_app_installations_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Failed to list installations", "message": str(e)},
        )


@router.get("/installations/{installation_id}/repos")
async def list_installation_repos(installation_id: str):
    """
    List repositories accessible by a GitHub App installation.
    
    Args:
        installation_id: GitHub App installation ID
    """
    try:
        async with GitHubAppClient(installation_id) as client:
            repos = await client.list_repos()
            return {
                "success": True,
                "installation_id": installation_id,
                "repos": [
                    {
                        "full_name": repo.full_name,
                        "description": repo.description,
                        "html_url": repo.html_url,
                    }
                    for repo in repos.repos
                ],
            }
    except Exception as e:
        logger.error(
            "github_app_repos_failed",
            installation_id=installation_id,
            error=str(e),
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={"error": "Failed to list repos", "message": str(e)},
        )


@router.get("/health")
async def github_app_health():
    """Check GitHub App configuration."""
    from src.config import get_settings
    
    settings = get_settings()
    
    has_app_id = bool(settings.github_app_id)
    has_private_key = bool(settings.github_app_private_key)
    
    return {
        "configured": has_app_id and has_private_key,
        "has_app_id": has_app_id,
        "has_private_key": has_private_key,
        "status": "healthy" if (has_app_id and has_private_key) else "not_configured",
    }


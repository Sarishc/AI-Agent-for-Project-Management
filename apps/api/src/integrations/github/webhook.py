"""GitHub webhook handler with signature verification."""
import hashlib
import hmac
import json
from typing import Any

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import get_settings
from src.integrations.github.extended_schemas import GitHubIssue
from src.integrations.github.schemas import GitHubPRDetail
from src.integrations.github.ingestion import GitHubIngestionService
from src.integrations.github.enhanced_ingestion import EnhancedGitHubIngestion
from src.logging_config import get_logger

logger = get_logger(__name__)


class GitHubWebhookHandler:
    """Handler for GitHub webhook events."""

    @staticmethod
    def verify_signature(payload_body: bytes, signature_header: str | None) -> bool:
        """
        Verify GitHub webhook signature.
        
        Args:
            payload_body: Raw webhook payload
            signature_header: X-Hub-Signature-256 header value
            
        Returns:
            True if signature is valid
        """
        settings = get_settings()
        
        if not settings.github_webhook_secret:
            logger.warning("github_webhook_secret_not_configured")
            # In development, allow webhooks without signature
            if settings.environment == "development":
                return True
            return False
        
        if not signature_header:
            return False
        
        # GitHub sends signature as "sha256=<hash>"
        if not signature_header.startswith("sha256="):
            return False
        
        expected_signature = signature_header[7:]  # Remove "sha256=" prefix
        
        # Compute HMAC
        mac = hmac.new(
            settings.github_webhook_secret.encode(),
            msg=payload_body,
            digestmod=hashlib.sha256,
        )
        computed_signature = mac.hexdigest()
        
        # Compare signatures
        is_valid = hmac.compare_digest(computed_signature, expected_signature)
        
        if not is_valid:
            logger.warning("github_webhook_signature_invalid")
        
        return is_valid

    @staticmethod
    async def handle_webhook(
        request: Request,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """
        Handle GitHub webhook event.
        
        Args:
            request: FastAPI request
            db: Database session
            
        Returns:
            Processing result
        """
        # Get headers
        event_type = request.headers.get("X-GitHub-Event")
        signature = request.headers.get("X-Hub-Signature-256")
        delivery_id = request.headers.get("X-GitHub-Delivery")
        
        # Get payload
        payload_body = await request.body()
        
        # Verify signature
        if not GitHubWebhookHandler.verify_signature(payload_body, signature):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid webhook signature",
            )
        
        # Parse payload
        try:
            payload = json.loads(payload_body)
        except json.JSONDecodeError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid JSON payload",
            )
        
        logger.info(
            "github_webhook_received",
            event_type=event_type,
            delivery_id=delivery_id,
            action=payload.get("action"),
        )
        
        # Handle different event types
        result = {"event": event_type, "action": payload.get("action"), "processed": False}
        
        try:
            if event_type == "pull_request":
                result.update(await GitHubWebhookHandler._handle_pull_request(db, payload))
            elif event_type == "issues":
                result.update(await GitHubWebhookHandler._handle_issue(db, payload))
            elif event_type == "issue_comment":
                result.update(await GitHubWebhookHandler._handle_comment(db, payload))
            elif event_type == "ping":
                result["processed"] = True
                result["message"] = "Webhook configured successfully"
            else:
                logger.info("github_webhook_ignored", event_type=event_type)
                result["message"] = f"Event type '{event_type}' not handled"
            
            await db.commit()
            
        except Exception as e:
            await db.rollback()
            logger.error("github_webhook_processing_failed", error=str(e))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Webhook processing failed: {str(e)}",
            )
        
        return result

    @staticmethod
    async def _handle_pull_request(db: AsyncSession, payload: dict) -> dict:
        """Handle pull_request webhook event."""
        action = payload.get("action")
        pr_data = payload.get("pull_request", {})
        repo_data = payload.get("repository", {})
        
        repo_full_name = repo_data.get("full_name")
        
        # Parse PR data
        pr = GitHubPRDetail(**pr_data)
        
        # Ingest PR
        event, task = await GitHubIngestionService.ingest_pr(
            db=db,
            pr=pr,
            repo_full_name=repo_full_name,
        )
        
        logger.info(
            "github_webhook_pr_processed",
            action=action,
            pr_number=pr.number,
            task_id=task.id,
        )
        
        return {
            "processed": True,
            "pr_number": pr.number,
            "task_id": task.id,
            "event_id": event.id,
        }

    @staticmethod
    async def _handle_issue(db: AsyncSession, payload: dict) -> dict:
        """Handle issues webhook event."""
        action = payload.get("action")
        issue_data = payload.get("issue", {})
        repo_data = payload.get("repository", {})
        
        repo_full_name = repo_data.get("full_name")
        
        # Parse issue data
        issue = GitHubIssue(**issue_data)
        
        # Ingest issue
        event, task = await EnhancedGitHubIngestion.ingest_issue(
            db=db,
            issue=issue,
            repo_full_name=repo_full_name,
        )
        
        logger.info(
            "github_webhook_issue_processed",
            action=action,
            issue_number=issue.number,
            task_id=task.id,
        )
        
        return {
            "processed": True,
            "issue_number": issue.number,
            "task_id": task.id,
            "event_id": event.id,
        }

    @staticmethod
    async def _handle_comment(db: AsyncSession, payload: dict) -> dict:
        """Handle issue_comment webhook event."""
        action = payload.get("action")
        comment_data = payload.get("comment", {})
        issue_data = payload.get("issue", {})
        
        issue_url = issue_data.get("html_url")
        
        # Find task by external_id
        from sqlalchemy import select
        from src.models.task import Task
        from src.integrations.github.extended_schemas import GitHubComment
        
        result = await db.execute(
            select(Task).where(
                Task.source == "github",
                Task.external_id == issue_url,
            )
        )
        task = result.scalar_one_or_none()
        
        if not task:
            logger.warning("github_webhook_task_not_found", issue_url=issue_url)
            return {"processed": False, "reason": "task not found"}
        
        # Parse comment
        gh_comment = GitHubComment(**comment_data)
        
        # Ingest comment
        await EnhancedGitHubIngestion.ingest_comments(db, task, [gh_comment])
        
        logger.info(
            "github_webhook_comment_processed",
            action=action,
            task_id=task.id,
        )
        
        return {
            "processed": True,
            "task_id": task.id,
            "comment_id": gh_comment.id,
        }


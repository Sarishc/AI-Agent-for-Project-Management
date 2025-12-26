"""Action executors for different tool types."""
import json
import logging
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.models.comment import Comment
from src.models.task import Task
from src.schemas.action_proposal import (
    AssignTaskPayload,
    CommentOnPRPayload,
    RequestClarificationPayload,
)

logger = logging.getLogger(__name__)


class ActionExecutionError(Exception):
    """Exception raised when action execution fails."""

    pass


class ActionExecutor:
    """Base class for action executors."""

    def __init__(self, db: AsyncSession):
        """Initialize executor.

        Args:
            db: Database session
        """
        self.db = db

    async def execute(self, payload_json: str) -> Dict[str, Any]:
        """Execute the action.

        Args:
            payload_json: JSON string with action payload

        Returns:
            Dict with execution result

        Raises:
            ActionExecutionError: If execution fails
        """
        raise NotImplementedError()


class AssignTaskExecutor(ActionExecutor):
    """Executor for assigning tasks to users."""

    async def execute(self, payload_json: str) -> Dict[str, Any]:
        """Assign a task to a user."""
        try:
            payload = AssignTaskPayload.model_validate_json(payload_json)

            # Get the task
            from sqlalchemy import select

            result = await self.db.execute(
                select(Task).where(Task.id == payload.task_id)
            )
            task = result.scalar_one_or_none()

            if not task:
                raise ActionExecutionError(f"Task {payload.task_id} not found")

            # Update assignment
            task.assignee_id = payload.assignee_id
            await self.db.commit()
            await self.db.refresh(task)

            logger.info(
                f"Assigned task {task.id} to user {payload.assignee_id}"
            )

            return {
                "task_id": task.id,
                "task_title": task.title,
                "assignee_id": payload.assignee_id,
                "assignee_name": task.assignee.name if task.assignee else None,
                "success": True,
            }

        except Exception as e:
            logger.error(f"Failed to assign task: {e}", exc_info=True)
            raise ActionExecutionError(f"Failed to assign task: {str(e)}")


class CommentOnPRExecutor(ActionExecutor):
    """Executor for commenting on pull requests."""

    async def execute(self, payload_json: str) -> Dict[str, Any]:
        """Comment on a pull request (via GitHub API)."""
        try:
            payload = CommentOnPRPayload.model_validate_json(payload_json)

            # In a real implementation, this would call GitHub API
            # For now, we'll simulate by creating a comment record

            # Create a comment record
            comment = Comment(
                task_id=None,  # Would need to look up task by PR number
                user_id=None,  # System comment
                content=payload.comment_body,
                source="system",
                external_id=f"pr-{payload.pr_number}",
            )
            self.db.add(comment)
            await self.db.commit()
            await self.db.refresh(comment)

            logger.info(
                f"Created comment on PR #{payload.pr_number} in {payload.repo}"
            )

            # TODO: Actual GitHub API call would go here
            # github_client.create_comment(payload.repo, payload.pr_number, payload.comment_body)

            return {
                "pr_number": payload.pr_number,
                "repo": payload.repo,
                "comment_id": comment.id,
                "success": True,
                "note": "Comment created in database (GitHub API integration pending)",
            }

        except Exception as e:
            logger.error(f"Failed to comment on PR: {e}", exc_info=True)
            raise ActionExecutionError(f"Failed to comment on PR: {str(e)}")


class RequestClarificationExecutor(ActionExecutor):
    """Executor for requesting clarification on tasks."""

    async def execute(self, payload_json: str) -> Dict[str, Any]:
        """Request clarification by adding a comment to the task."""
        try:
            payload = RequestClarificationPayload.model_validate_json(payload_json)

            # Get the task
            from sqlalchemy import select

            result = await self.db.execute(
                select(Task).where(Task.id == payload.task_id)
            )
            task = result.scalar_one_or_none()

            if not task:
                raise ActionExecutionError(f"Task {payload.task_id} not found")

            # Create a comment with the question
            comment = Comment(
                task_id=task.id,
                user_id=payload.assignee_id,  # Directed to assignee if specified
                content=f"🤖 **Clarification Needed**\n\n{payload.question}",
                source="system",
            )
            self.db.add(comment)
            await self.db.commit()
            await self.db.refresh(comment)

            logger.info(
                f"Requested clarification on task {task.id}"
            )

            return {
                "task_id": task.id,
                "task_title": task.title,
                "comment_id": comment.id,
                "question": payload.question,
                "success": True,
            }

        except Exception as e:
            logger.error(f"Failed to request clarification: {e}", exc_info=True)
            raise ActionExecutionError(
                f"Failed to request clarification: {str(e)}"
            )


def get_executor(tool_name: str, db: AsyncSession) -> Optional[ActionExecutor]:
    """Get the appropriate executor for a tool.

    Args:
        tool_name: Name of the tool
        db: Database session

    Returns:
        ActionExecutor instance or None if tool not supported
    """
    executors = {
        "assign_task": AssignTaskExecutor,
        "comment_on_pr": CommentOnPRExecutor,
        "request_clarification": RequestClarificationExecutor,
    }

    executor_class = executors.get(tool_name)
    if executor_class:
        return executor_class(db)

    logger.warning(f"No executor found for tool: {tool_name}")
    return None


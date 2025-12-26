"""Service layer for action proposals."""
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.action_proposal import ActionProposal, ActionProposalStatus
from src.models.audit_log import AuditLog
from src.schemas.action_proposal import ActionProposalCreate

logger = logging.getLogger(__name__)


class ActionProposalService:
    """Service for action proposal CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_proposal(
        self, project_id: int, proposal_data: ActionProposalCreate, actor: str = "system"
    ) -> ActionProposal:
        """Create a new action proposal."""
        proposal = ActionProposal(
            project_id=project_id,
            tool_name=proposal_data.tool_name,
            payload_json=json.dumps(proposal_data.payload),
            rationale=proposal_data.rationale,
            confidence=proposal_data.confidence,
            status=ActionProposalStatus.PROPOSED,
        )

        self.db.add(proposal)
        await self.db.flush()  # Get the ID

        # Create audit log entry
        audit_log = AuditLog(
            actor=actor,
            action="create",
            entity_type="action_proposal",
            entity_id=proposal.id,
            after_json=json.dumps({
                "project_id": project_id,
                "tool_name": proposal_data.tool_name,
                "status": ActionProposalStatus.PROPOSED,
            }),
        )
        self.db.add(audit_log)

        await self.db.commit()
        await self.db.refresh(proposal)

        logger.info(f"Created action proposal {proposal.id} for project {project_id}")
        return proposal

    async def get_proposal(self, proposal_id: int) -> Optional[ActionProposal]:
        """Get an action proposal by ID."""
        result = await self.db.execute(
            select(ActionProposal).where(ActionProposal.id == proposal_id)
        )
        return result.scalar_one_or_none()

    async def get_proposals_by_project(
        self, project_id: int, status: Optional[str] = None, limit: int = 50
    ) -> List[ActionProposal]:
        """Get action proposals for a project, optionally filtered by status."""
        query = select(ActionProposal).where(ActionProposal.project_id == project_id)

        if status:
            query = query.where(ActionProposal.status == status)

        query = query.order_by(ActionProposal.created_at.desc()).limit(limit)

        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def approve_proposal(self, proposal_id: int, actor: str = "user") -> Optional[ActionProposal]:
        """Approve an action proposal."""
        proposal = await self.get_proposal(proposal_id)
        if not proposal:
            return None

        if proposal.status != ActionProposalStatus.PROPOSED:
            raise ValueError(f"Proposal {proposal_id} is not in 'proposed' status (current: {proposal.status})")

        old_status = proposal.status
        proposal.status = ActionProposalStatus.APPROVED
        proposal.updated_at = datetime.utcnow()

        # Create audit log entry
        audit_log = AuditLog(
            actor=actor,
            action="approve",
            entity_type="action_proposal",
            entity_id=proposal.id,
            before_json=json.dumps({"status": old_status}),
            after_json=json.dumps({"status": ActionProposalStatus.APPROVED}),
        )
        self.db.add(audit_log)

        await self.db.commit()
        await self.db.refresh(proposal)

        logger.info(f"Approved action proposal {proposal_id}")
        return proposal

    async def reject_proposal(self, proposal_id: int, actor: str = "user") -> Optional[ActionProposal]:
        """Reject an action proposal."""
        proposal = await self.get_proposal(proposal_id)
        if not proposal:
            return None

        if proposal.status != ActionProposalStatus.PROPOSED:
            raise ValueError(f"Proposal {proposal_id} is not in 'proposed' status (current: {proposal.status})")

        old_status = proposal.status
        proposal.status = ActionProposalStatus.REJECTED
        proposal.updated_at = datetime.utcnow()

        # Create audit log entry
        audit_log = AuditLog(
            actor=actor,
            action="reject",
            entity_type="action_proposal",
            entity_id=proposal.id,
            before_json=json.dumps({"status": old_status}),
            after_json=json.dumps({"status": ActionProposalStatus.REJECTED}),
        )
        self.db.add(audit_log)

        await self.db.commit()
        await self.db.refresh(proposal)

        logger.info(f"Rejected action proposal {proposal_id}")
        return proposal

    async def execute_proposal(self, proposal_id: int, actor: str = "user") -> Optional[ActionProposal]:
        """Execute an approved action proposal."""
        proposal = await self.get_proposal(proposal_id)
        if not proposal:
            return None

        if proposal.status != ActionProposalStatus.APPROVED:
            raise ValueError(f"Proposal {proposal_id} must be 'approved' before execution (current: {proposal.status})")

        old_status = proposal.status

        try:
            # Execute the action based on tool_name
            await self._execute_action(proposal)

            proposal.status = ActionProposalStatus.EXECUTED
            proposal.updated_at = datetime.utcnow()

            # Create audit log entry
            audit_log = AuditLog(
                actor=actor,
                action="execute",
                entity_type="action_proposal",
                entity_id=proposal.id,
                before_json=json.dumps({"status": old_status}),
                after_json=json.dumps({"status": ActionProposalStatus.EXECUTED}),
            )
            self.db.add(audit_log)

            await self.db.commit()
            await self.db.refresh(proposal)

            logger.info(f"Executed action proposal {proposal_id}")

        except Exception as e:
            proposal.status = ActionProposalStatus.FAILED
            proposal.updated_at = datetime.utcnow()

            # Create audit log entry for failure
            audit_log = AuditLog(
                actor=actor,
                action="execute_failed",
                entity_type="action_proposal",
                entity_id=proposal.id,
                before_json=json.dumps({"status": old_status}),
                after_json=json.dumps({"status": ActionProposalStatus.FAILED, "error": str(e)}),
            )
            self.db.add(audit_log)

            await self.db.commit()
            await self.db.refresh(proposal)

            logger.error(f"Failed to execute action proposal {proposal_id}: {e}", exc_info=True)
            raise

        return proposal

    async def _execute_action(self, proposal: ActionProposal) -> None:
        """Execute the actual action based on tool_name."""
        payload = json.loads(proposal.payload_json)
        tool_name = proposal.tool_name

        if tool_name == "assign_task":
            await self._assign_task(payload)
        elif tool_name == "comment_pr":
            await self._comment_pr(payload)
        elif tool_name == "request_clarification":
            await self._request_clarification(payload)
        else:
            raise ValueError(f"Unknown tool_name: {tool_name}")

    async def _assign_task(self, payload: Dict[str, Any]) -> None:
        """Assign a task to a user."""
        from src.models.task import Task
        from sqlalchemy import update

        task_id = payload.get("task_id")
        assignee_id = payload.get("assignee_id")

        if not task_id or not assignee_id:
            raise ValueError("task_id and assignee_id are required for assign_task")

        stmt = (
            update(Task)
            .where(Task.id == task_id)
            .values(assignee_id=assignee_id)
        )
        await self.db.execute(stmt)
        await self.db.commit()

        logger.info(f"Assigned task {task_id} to user {assignee_id}")

    async def _comment_pr(self, payload: Dict[str, Any]) -> None:
        """Add a comment to a PR (creates a comment record)."""
        from src.models.comment import Comment
        from src.models.task import Task

        task_id = payload.get("task_id")
        comment_text = payload.get("comment_text")

        if not task_id or not comment_text:
            raise ValueError("task_id and comment_text are required for comment_pr")

        # Find the task
        result = await self.db.execute(
            select(Task).where(Task.id == task_id)
        )
        task = result.scalar_one_or_none()

        if not task:
            raise ValueError(f"Task {task_id} not found")

        # Create comment
        comment = Comment(
            task_id=task_id,
            author_id=None,  # System comment
            content=comment_text,
            source="system",
        )
        self.db.add(comment)
        await self.db.commit()

        logger.info(f"Added comment to task {task_id}")

    async def _request_clarification(self, payload: Dict[str, Any]) -> None:
        """Request clarification (creates a task comment)."""
        from src.models.comment import Comment

        task_id = payload.get("task_id")
        question = payload.get("question")

        if not task_id or not question:
            raise ValueError("task_id and question are required for request_clarification")

        comment_text = f"[Clarification Request] {question}"

        comment = Comment(
            task_id=task_id,
            author_id=None,  # System comment
            content=comment_text,
            source="system",
        )
        self.db.add(comment)
        await self.db.commit()

        logger.info(f"Requested clarification for task {task_id}")

    async def get_proposal_stats(self, project_id: int) -> Dict[str, int]:
        """Get statistics for action proposals in a project."""
        result = await self.db.execute(
            select(
                ActionProposal.status,
                func.count(ActionProposal.id).label("count")
            )
            .where(ActionProposal.project_id == project_id)
            .group_by(ActionProposal.status)
        )

        stats = {status.value: 0 for status in ActionProposalStatus}
        for row in result.all():
            stats[row.status] = row.count

        return stats

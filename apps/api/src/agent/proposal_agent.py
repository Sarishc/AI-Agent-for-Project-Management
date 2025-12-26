"""AI Agent for generating actionable proposals from insights."""
import json
import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.llm_provider import LLMProvider
from src.models.action_proposal import ActionProposal, ActionStatus
from src.models.insight import Insight
from src.models.task import Task, TaskPriority, TaskStatus
from src.schemas.action_proposal import (
    AssignTaskPayload,
    CommentOnPRPayload,
    RequestClarificationPayload,
)

logger = logging.getLogger(__name__)


class ProposalAgent:
    """AI Agent for generating action proposals from insights."""

    def __init__(self, db: AsyncSession, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize the proposal agent.

        Args:
            db: Database session
            llm_provider: LLM provider (optional)
        """
        self.db = db
        self.llm = llm_provider

    async def generate_proposals(
        self,
        project_id: int,
        insight_id: Optional[int] = None,
        max_proposals: int = 5,
    ) -> List[ActionProposal]:
        """
        Generate action proposals for a project.

        Args:
            project_id: ID of the project
            insight_id: Specific insight to generate proposals for (optional)
            max_proposals: Maximum number of proposals to generate

        Returns:
            List of generated action proposals
        """
        logger.info(f"Generating action proposals for project {project_id}")

        # Get insights to analyze
        if insight_id:
            insight = await self._get_insight(insight_id)
            insights = [insight] if insight else []
        else:
            insights = await self._get_recent_insights(project_id, limit=10)

        if not insights:
            logger.info("No insights found to generate proposals from")
            return []

        proposals: List[ActionProposal] = []

        # Generate proposals from insights
        for insight in insights:
            if len(proposals) >= max_proposals:
                break

            insight_proposals = await self._generate_proposals_from_insight(
                project_id, insight
            )
            proposals.extend(insight_proposals)

        # Store proposals in database
        for proposal in proposals[:max_proposals]:
            self.db.add(proposal)

        await self.db.commit()

        # Refresh to get IDs
        for proposal in proposals[:max_proposals]:
            await self.db.refresh(proposal)

        logger.info(f"Generated {len(proposals[:max_proposals])} action proposals")
        return proposals[:max_proposals]

    async def _get_insight(self, insight_id: int) -> Optional[Insight]:
        """Get a specific insight."""
        result = await self.db.execute(
            select(Insight).where(Insight.id == insight_id)
        )
        return result.scalar_one_or_none()

    async def _get_recent_insights(
        self, project_id: int, limit: int = 10
    ) -> List[Insight]:
        """Get recent high-severity insights."""
        result = await self.db.execute(
            select(Insight)
            .where(Insight.project_id == project_id)
            .where(Insight.severity >= 3)  # Only medium-high severity
            .order_by(Insight.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def _generate_proposals_from_insight(
        self, project_id: int, insight: Insight
    ) -> List[ActionProposal]:
        """Generate action proposals from a single insight."""
        proposals: List[ActionProposal] = []

        # Parse insight details
        try:
            details = json.loads(insight.details_json)
        except Exception as e:
            logger.error(f"Failed to parse insight {insight.id}: {e}")
            return proposals

        # Generate proposals based on insight type and metrics
        metrics = details.get("metrics", {})

        # 1. Unassigned high-priority tasks → Assign owner
        if "unassigned_count" in metrics and metrics["unassigned_count"] > 0:
            assign_proposals = await self._generate_assignment_proposals(
                project_id, insight
            )
            proposals.extend(assign_proposals)

        # 2. Stale PRs → Comment requesting review
        if "stale_pr_count" in metrics and metrics["stale_pr_count"] > 0:
            pr_proposals = await self._generate_pr_comment_proposals(
                project_id, insight
            )
            proposals.extend(pr_proposals)

        # 3. Tasks with unclear requirements → Request clarification
        clarification_proposals = await self._generate_clarification_proposals(
            project_id, insight
        )
        proposals.extend(clarification_proposals)

        return proposals

    async def _generate_assignment_proposals(
        self, project_id: int, insight: Insight
    ) -> List[ActionProposal]:
        """Generate proposals to assign unassigned tasks."""
        proposals: List[ActionProposal] = []

        # Get unassigned high-priority tasks
        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.assignee_id.is_(None))
            .where(Task.priority.in_([TaskPriority.HIGH, TaskPriority.URGENT]))
            .where(Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]))
            .limit(3)  # Limit to top 3
        )
        tasks = list(result.scalars().all())

        # Get available users (simplified - in real app, consider workload)
        from src.models.user import User

        users_result = await self.db.execute(select(User).limit(10))
        users = list(users_result.scalars().all())

        if not users:
            return proposals

        # Create proposals for each task
        for task in tasks:
            # Simple assignment: round-robin or first available
            assignee = users[0] if users else None
            if not assignee:
                continue

            payload = AssignTaskPayload(
                task_id=task.id,
                assignee_id=assignee.id,
            )

            rationale = (
                f"Task '{task.title}' is {task.priority.value} priority but has no assignee. "
                f"Assigning to {assignee.name} to ensure it gets attention."
            )

            proposal = ActionProposal(
                project_id=project_id,
                tool_name="assign_task",
                payload_json=payload.model_dump_json(),
                rationale=rationale,
                confidence=0.7,  # Medium confidence for auto-assignment
                status=ActionStatus.PROPOSED.value,
            )
            proposals.append(proposal)

        return proposals

    async def _generate_pr_comment_proposals(
        self, project_id: int, insight: Insight
    ) -> List[ActionProposal]:
        """Generate proposals to comment on stale PRs."""
        proposals: List[ActionProposal] = []

        # Get stale PR tasks
        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.source == "github")
            .where(Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]))
            .limit(2)  # Limit to top 2
        )
        pr_tasks = list(result.scalars().all())

        for task in pr_tasks:
            if not task.external_id:
                continue

            # Parse external_id to get PR number and repo
            # Assuming external_id format: "owner/repo#123" or just "123"
            external_id = task.external_id
            pr_number = None
            repo = "unknown/repo"

            if "#" in external_id:
                parts = external_id.split("#")
                repo = parts[0] if len(parts) > 1 else repo
                pr_number = int(parts[-1])
            elif external_id.isdigit():
                pr_number = int(external_id)

            if not pr_number:
                continue

            comment_body = (
                f"👋 This PR has been open for a while without recent activity. "
                f"Could someone please review? cc: @reviewers"
            )

            payload = CommentOnPRPayload(
                pr_number=pr_number,
                repo=repo,
                comment_body=comment_body,
            )

            rationale = (
                f"PR #{pr_number} '{task.title}' has been open for an extended period. "
                f"Commenting to request review and keep it on the team's radar."
            )

            proposal = ActionProposal(
                project_id=project_id,
                tool_name="comment_on_pr",
                payload_json=payload.model_dump_json(),
                rationale=rationale,
                confidence=0.8,  # High confidence for PR reminders
                status=ActionStatus.PROPOSED.value,
            )
            proposals.append(proposal)

        return proposals

    async def _generate_clarification_proposals(
        self, project_id: int, insight: Insight
    ) -> List[ActionProposal]:
        """Generate proposals to request clarification on tasks."""
        proposals: List[ActionProposal] = []

        # Get tasks with short or no description
        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.status.in_([TaskStatus.TODO, TaskStatus.BLOCKED]))
            .where(Task.priority.in_([TaskPriority.HIGH, TaskPriority.URGENT]))
            .limit(2)
        )
        tasks = list(result.scalars().all())

        for task in tasks:
            # Check if task needs clarification (short/no description)
            if task.description and len(task.description) > 50:
                continue  # Has decent description

            question = (
                "Could you please provide more details about this task? "
                "Specifically: acceptance criteria, expected outcome, and any dependencies."
            )

            payload = RequestClarificationPayload(
                task_id=task.id,
                question=question,
                assignee_id=task.assignee_id,
            )

            rationale = (
                f"Task '{task.title}' is {task.priority.value} priority but lacks detailed requirements. "
                f"Requesting clarification to prevent delays and ensure clear expectations."
            )

            proposal = ActionProposal(
                project_id=project_id,
                tool_name="request_clarification",
                payload_json=payload.model_dump_json(),
                rationale=rationale,
                confidence=0.75,
                status=ActionStatus.PROPOSED.value,
            )
            proposals.append(proposal)

        return proposals


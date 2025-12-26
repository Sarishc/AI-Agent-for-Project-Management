"""Agent for generating action proposals from insights."""
import json
import logging
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.llm_provider import LLMProvider
from src.models.action_proposal import ActionProposalStatus
from src.models.insight import Insight
from src.schemas.action_proposal import ActionProposalCreate
from src.services.action_proposal_service import ActionProposalService

logger = logging.getLogger(__name__)


class ActionProposalGenerator:
    """Generates actionable proposals from insights."""

    def __init__(self, db: AsyncSession, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize the action proposal generator.

        Args:
            db: Database session
            llm_provider: LLM provider for generating proposals (optional)
        """
        self.db = db
        self.llm = llm_provider
        self.proposal_service = ActionProposalService(db)

    async def generate_proposals_from_insights(
        self, project_id: int, insights: List[Insight], max_proposals: int = 5
    ) -> List[ActionProposalCreate]:
        """
        Generate action proposals from insights.

        Args:
            project_id: ID of the project
            insights: List of insights to generate proposals from
            max_proposals: Maximum number of proposals to generate

        Returns:
            List of action proposal schemas
        """
        logger.info(f"Generating action proposals for project {project_id} from {len(insights)} insights")

        if not insights:
            return []

        # Sort insights by severity (highest first) and take top ones
        sorted_insights = sorted(insights, key=lambda i: i.severity, reverse=True)
        top_insights = sorted_insights[:max_proposals]

        proposals: List[ActionProposalCreate] = []

        for insight in top_insights:
            try:
                if self.llm:
                    # Use LLM to generate proposal
                    proposal = await self._generate_proposal_with_llm(project_id, insight)
                else:
                    # Use rule-based generation
                    proposal = self._generate_proposal_rule_based(project_id, insight)

                if proposal:
                    proposals.append(proposal)

            except Exception as e:
                logger.error(f"Failed to generate proposal for insight {insight.id}: {e}", exc_info=True)
                continue

        logger.info(f"Generated {len(proposals)} action proposals for project {project_id}")
        return proposals

    async def _generate_proposal_with_llm(
        self, project_id: int, insight: Insight
    ) -> Optional[ActionProposalCreate]:
        """Use LLM to generate an action proposal from an insight."""
        if not self.llm:
            return None

        # Parse insight details
        from src.services.insight_service import InsightService
        insight_service = InsightService(self.db)
        details = insight_service.parse_insight_details(insight)

        # Prepare context
        context = f"""
Insight Type: {insight.type}
Severity: {insight.severity}/5
Title: {insight.title}
Root Cause: {details.root_cause}
Impact: {details.impact}
Suggested Actions: {', '.join(details.suggested_actions[:3])}
"""

        system_prompt = """You are an expert project management assistant.
Your job is to generate specific, actionable proposals based on insights.

For each insight, suggest ONE concrete action that can be executed immediately.
Actions should be specific and actionable (e.g., assign a task, comment on a PR, request clarification).

Available action types:
1. assign_task - Assign a task to a user
   Payload: {"task_id": int, "assignee_id": int}

2. comment_pr - Add a comment to a PR/task asking for review or clarification
   Payload: {"task_id": int, "comment_text": string}

3. request_clarification - Request clarification on a task
   Payload: {"task_id": int, "question": string}

Return ONLY valid JSON with:
- tool_name: One of the action types above
- payload: Object with required fields for that action type
- rationale: Brief explanation of why this action helps (1-2 sentences)
- confidence: Confidence score 0.0-1.0
"""

        user_prompt = f"""Generate a specific action proposal for this insight:

{context}

Generate a proposal that:
1. Addresses the root cause or impact
2. Is immediately actionable
3. Uses one of the available action types
4. Includes all required payload fields

If you cannot generate a valid action, return null.
"""

        try:
            from pydantic import BaseModel

            class ProposalSchema(BaseModel):
                tool_name: str
                payload: dict
                rationale: str
                confidence: float

            result = await self.llm.generate_structured_output(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=ProposalSchema,
            )

            proposal_data = ProposalSchema(**result)

            # Validate tool_name
            valid_tools = ["assign_task", "comment_pr", "request_clarification"]
            if proposal_data.tool_name not in valid_tools:
                logger.warning(f"Invalid tool_name from LLM: {proposal_data.tool_name}")
                return None

            # Create proposal
            return ActionProposalCreate(
                tool_name=proposal_data.tool_name,
                payload=proposal_data.payload,
                rationale=proposal_data.rationale,
                confidence=proposal_data.confidence,
            )

        except Exception as e:
            logger.error(f"LLM proposal generation failed: {e}", exc_info=True)
            return None

    def _generate_proposal_rule_based(
        self, project_id: int, insight: Insight
    ) -> Optional[ActionProposalCreate]:
        """Generate proposal using rule-based logic."""
        from src.services.insight_service import InsightService

        insight_service = InsightService(self.db)
        details = insight_service.parse_insight_details(insight)

        # Extract first affected item if available
        affected_item = details.affected_items[0] if details.affected_items else None

        # Try to extract task_id from affected items
        task_id = None
        if affected_item:
            # Look for "Task #123" pattern
            import re
            match = re.search(r'Task #(\d+)', affected_item)
            if match:
                task_id = int(match.group(1))

        # Determine action based on insight type
        if "unassigned" in insight.title.lower() and task_id:
            # Propose assigning the task (need assignee_id from context - would need to fetch)
            # For now, just propose a comment
            return ActionProposalCreate(
                tool_name="request_clarification",
                payload={
                    "task_id": task_id,
                    "question": f"Who should be assigned to this task? This is a {insight.type}.",
                },
                rationale=details.suggested_actions[0] if details.suggested_actions else "Assign ownership",
                confidence=0.7,
            )

        elif "stale" in insight.title.lower() or "review" in insight.title.lower():
            if task_id:
                return ActionProposalCreate(
                    tool_name="comment_pr",
                    payload={
                        "task_id": task_id,
                        "comment_text": f"This {insight.type} needs attention. {details.suggested_actions[0] if details.suggested_actions else 'Please review.'}",
                    },
                    rationale=f"Alert about {insight.type}",
                    confidence=0.75,
                )

        elif task_id:
            # Default: request clarification
            return ActionProposalCreate(
                tool_name="request_clarification",
                payload={
                    "task_id": task_id,
                    "question": f"What is needed to resolve this {insight.type}?",
                },
                rationale=details.suggested_actions[0] if details.suggested_actions else "Get more information",
                confidence=0.7,
            )

        return None


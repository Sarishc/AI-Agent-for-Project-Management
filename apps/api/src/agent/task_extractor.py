"""Agent for extracting action items/tasks from Slack messages."""
import json
import logging
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.llm_provider import LLMProvider
from src.integrations.slack.schemas import SlackMessage, ExtractedTask, ExtractTasksResponse

logger = logging.getLogger(__name__)


class TaskExtractorAgent:
    """Agent for extracting actionable tasks from Slack messages."""

    def __init__(self, db: AsyncSession, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize the task extractor agent.

        Args:
            db: Database session
            llm_provider: LLM provider for extraction (optional)
        """
        self.db = db
        self.llm = llm_provider

    async def extract_tasks(
        self,
        messages: List[SlackMessage],
        project_id: int,
    ) -> ExtractTasksResponse:
        """
        Extract actionable tasks from Slack messages.

        Args:
            messages: List of Slack messages to analyze
            project_id: Project ID to associate tasks with

        Returns:
            ExtractTasksResponse with extracted tasks

        Raises:
            ValueError: If LLM is not configured or extraction fails
        """
        if not self.llm:
            raise ValueError("LLM provider is required for task extraction")

        logger.info(f"Extracting tasks from {len(messages)} Slack messages for project {project_id}")

        # Prepare context from messages
        context = self._prepare_message_context(messages)

        # Generate extraction prompt
        system_prompt = """You are an expert at extracting actionable tasks and action items from conversation messages.

Your job is to identify specific, actionable tasks from Slack messages. A task should be:
1. Specific and well-defined
2. Actionable (has a clear action verb)
3. Assignable (could be assigned to someone)
4. Has clear completion criteria

Ignore:
- General discussions
- Questions without action items
- Completed tasks
- Non-actionable statements

Return ONLY valid JSON with an array of tasks."""

        user_prompt = f"""Extract actionable tasks from these Slack messages:

{context}

Return a JSON array of tasks. Each task should have:
- title: Brief, specific task title
- description: Detailed description from the message context
- priority: "low", "medium", or "high" based on urgency/importance
- source_message_ts: The timestamp (ts) of the message this task came from
- source_user: The user_id or user_name from the message (if available)

Return format:
{{
  "tasks": [
    {{
      "title": "Task title",
      "description": "Full description",
      "priority": "medium",
      "source_message_ts": "1234567890.123456",
      "source_user": "U12345"
    }}
  ]
}}

Only extract tasks that are clearly actionable. If no tasks can be extracted, return an empty tasks array."""

        try:
            # Use a schema for validation
            from pydantic import BaseModel

            class TaskExtractionSchema(BaseModel):
                tasks: List[ExtractedTask]

            result = await self.llm.generate_structured_output(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=TaskExtractionSchema,
            )

            extraction = TaskExtractionSchema(**result)

            logger.info(f"Extracted {len(extraction.tasks)} tasks from {len(messages)} messages")

            return ExtractTasksResponse(
                tasks=extraction.tasks,
                messages_processed=len(messages),
            )

        except Exception as e:
            logger.error(f"Task extraction failed: {e}", exc_info=True)
            raise ValueError(f"Failed to extract tasks: {str(e)}")

    def _prepare_message_context(self, messages: List[SlackMessage]) -> str:
        """Prepare message context string for LLM."""
        context_parts = []

        for msg in messages:
            timestamp = msg.ts
            user = msg.user_name or msg.user or "Unknown"
            text = msg.text
            channel = msg.channel_name or msg.channel

            context_parts.append(f"[{timestamp}] {user} in #{channel}:")
            context_parts.append(f"  {text}")
            context_parts.append("")

        return "\n".join(context_parts)


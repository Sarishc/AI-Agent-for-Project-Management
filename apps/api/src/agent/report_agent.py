"""AI Agent for generating project status reports."""
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.agent.llm_provider import LLMProvider
from src.models.event import Event
from src.models.project import Project
from src.models.report import Report
from src.models.task import Task, TaskStatus
from src.schemas.report import ReportContent

logger = logging.getLogger(__name__)


class ReportGenerationError(Exception):
    """Exception raised when report generation fails."""

    pass


class ReportAgent:
    """AI Agent for generating intelligent project status reports."""

    def __init__(self, db: AsyncSession, llm_provider: LLMProvider):
        """
        Initialize the report agent.

        Args:
            db: Database session
            llm_provider: LLM provider for generating reports
        """
        self.db = db
        self.llm = llm_provider

    async def generate_report(
        self,
        project_id: int,
        days: int = 7,
        max_retries: int = 1,
    ) -> Report:
        """
        Generate a status report for a project.

        Args:
            project_id: ID of the project
            days: Number of days to include in the report
            max_retries: Maximum number of retries for validation failures

        Returns:
            Report: The generated report

        Raises:
            ReportGenerationError: If report generation fails
        """
        logger.info(f"Generating report for project {project_id} covering last {days} days")

        # Define time window
        period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=days)

        # Fetch project data
        project = await self._get_project(project_id)
        if not project:
            raise ReportGenerationError(f"Project {project_id} not found")

        # Fetch tasks and events
        tasks = await self._fetch_tasks(project_id, period_start, period_end)
        events = await self._fetch_events(project_id, period_start, period_end)

        # Prepare context for LLM
        context = self._prepare_context(project, tasks, events, period_start, period_end)

        # Generate report with LLM
        report_data = await self._generate_with_retry(context, max_retries)

        # Store report in database
        report = await self._store_report(
            project_id=project_id,
            period_start=period_start,
            period_end=period_end,
            report_data=report_data,
        )

        logger.info(f"Successfully generated report {report.id} for project {project_id}")
        return report

    async def _get_project(self, project_id: int) -> Optional[Project]:
        """Fetch project details."""
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        return result.scalar_one_or_none()

    async def _fetch_tasks(
        self,
        project_id: int,
        period_start: datetime,
        period_end: datetime,
    ) -> List[Task]:
        """Fetch tasks updated within the time window."""
        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.updated_at >= period_start)
            .where(Task.updated_at <= period_end)
            .options(selectinload(Task.assignee))
            .order_by(Task.updated_at.desc())
        )
        return list(result.scalars().all())

    async def _fetch_events(
        self,
        project_id: int,
        period_start: datetime,
        period_end: datetime,
    ) -> List[Event]:
        """Fetch events within the time window."""
        result = await self.db.execute(
            select(Event)
            .where(Event.project_id == project_id)
            .where(Event.created_at >= period_start)
            .where(Event.created_at <= period_end)
            .order_by(Event.created_at.desc())
            .limit(100)  # Limit to avoid overwhelming context
        )
        return list(result.scalars().all())

    def _prepare_context(
        self,
        project: Project,
        tasks: List[Task],
        events: List[Event],
        period_start: datetime,
        period_end: datetime,
    ) -> str:
        """Prepare context string for LLM."""
        # Group tasks by status
        completed_tasks = [t for t in tasks if t.status == TaskStatus.DONE]
        in_progress_tasks = [t for t in tasks if t.status == TaskStatus.IN_PROGRESS]
        blocked_tasks = [t for t in tasks if t.status == TaskStatus.BLOCKED]
        todo_tasks = [t for t in tasks if t.status == TaskStatus.TODO]

        context_parts = []

        # Project information
        context_parts.append(f"PROJECT: {project.name}")
        if project.description:
            context_parts.append(f"DESCRIPTION: {project.description}")
        context_parts.append(
            f"REPORTING PERIOD: {period_start.strftime('%Y-%m-%d')} to {period_end.strftime('%Y-%m-%d')}"
        )
        context_parts.append("")

        # Task statistics
        context_parts.append("=== TASK SUMMARY ===")
        context_parts.append(f"Total tasks updated: {len(tasks)}")
        context_parts.append(f"Completed: {len(completed_tasks)}")
        context_parts.append(f"In Progress: {len(in_progress_tasks)}")
        context_parts.append(f"Blocked: {len(blocked_tasks)}")
        context_parts.append(f"To Do: {len(todo_tasks)}")
        context_parts.append("")

        # Completed tasks details
        if completed_tasks:
            context_parts.append("=== COMPLETED TASKS ===")
            for task in completed_tasks[:20]:  # Limit to prevent context overflow
                assignee_name = task.assignee.name if task.assignee else "Unassigned"
                context_parts.append(
                    f"- [{task.status.value}] {task.title} (Assignee: {assignee_name})"
                )
                if task.description:
                    context_parts.append(f"  Description: {task.description[:200]}")
            context_parts.append("")

        # In-progress tasks
        if in_progress_tasks:
            context_parts.append("=== IN-PROGRESS TASKS ===")
            for task in in_progress_tasks[:20]:
                assignee_name = task.assignee.name if task.assignee else "Unassigned"
                priority = task.priority.value if task.priority else "none"
                context_parts.append(
                    f"- [{task.status.value}] {task.title} (Priority: {priority}, Assignee: {assignee_name})"
                )
                if task.description:
                    context_parts.append(f"  Description: {task.description[:200]}")
            context_parts.append("")

        # Blocked tasks
        if blocked_tasks:
            context_parts.append("=== BLOCKED TASKS ===")
            for task in blocked_tasks:
                assignee_name = task.assignee.name if task.assignee else "Unassigned"
                context_parts.append(
                    f"- [BLOCKER] {task.title} (Assignee: {assignee_name})"
                )
                if task.description:
                    context_parts.append(f"  Description: {task.description[:200]}")
            context_parts.append("")

        # Recent events
        if events:
            context_parts.append("=== RECENT EVENTS ===")
            for event in events[:30]:  # Limit events
                event_time = event.created_at.strftime("%Y-%m-%d %H:%M")
                context_parts.append(f"- [{event_time}] {event.type}")
                if event.payload:
                    # Try to extract meaningful info from payload
                    try:
                        payload = json.loads(event.payload) if isinstance(event.payload, str) else event.payload
                        if isinstance(payload, dict):
                            title = payload.get("title", "")
                            if title:
                                context_parts.append(f"  Title: {title[:100]}")
                    except (json.JSONDecodeError, TypeError):
                        pass
            context_parts.append("")

        return "\n".join(context_parts)

    async def _generate_with_retry(
        self,
        context: str,
        max_retries: int,
    ) -> ReportContent:
        """
        Generate report with LLM, retrying once if validation fails.

        Args:
            context: Prepared context string
            max_retries: Maximum number of retries

        Returns:
            ReportContent: Validated report content

        Raises:
            ReportGenerationError: If generation fails after retries
        """
        system_prompt = """You are an expert project manager and technical analyst.
Your job is to analyze project data and generate insightful status reports.

Focus on:
- Concrete achievements and completed work
- Current work in progress with context
- Actual blockers and impediments (not generic)
- Real risks based on the data provided
- Actionable next steps
- Relevant questions for stakeholders

Be specific and data-driven. Avoid generic statements.
Provide context where helpful, but keep items concise."""

        user_prompt = f"""Based on the following project data, generate a comprehensive status report.

{context}

Generate a status report that includes:
1. highlights: Key achievements and notable progress (3-5 items)
2. completed: Specific completed tasks (up to 10 items)
3. in_progress: Tasks currently being worked on (up to 10 items)
4. blockers: Current impediments and blockers (if any)
5. risks: Identified risks or concerns (if any)
6. next_steps: Recommended actions and priorities (3-7 items)
7. questions: Open questions or clarifications needed (if any)

Be specific and reference actual tasks/events from the data.
"""

        attempt = 0
        last_error: Optional[Exception] = None
        raw_response: Optional[str] = None

        while attempt <= max_retries:
            try:
                if attempt == 0:
                    # First attempt: normal generation
                    logger.info(f"Generating report (attempt {attempt + 1}/{max_retries + 1})")
                    result = await self.llm.generate_structured_output(
                        system_prompt=system_prompt,
                        user_prompt=user_prompt,
                        response_schema=ReportContent,
                    )
                else:
                    # Retry attempt: try to fix previous output
                    logger.warning(
                        f"Validation failed on attempt {attempt}, retrying with fix prompt. Error: {last_error}"
                    )
                    result = await self.llm.fix_json(
                        broken_json=raw_response or "{}",
                        error_message=str(last_error),
                        expected_schema=ReportContent,
                    )

                # Validate with Pydantic
                report_content = ReportContent(**result)
                logger.info("Report validation successful")
                return report_content

            except ValidationError as e:
                last_error = e
                raw_response = json.dumps(result) if 'result' in locals() else "{}"
                attempt += 1
                logger.warning(f"Validation error on attempt {attempt}: {e}")

                if attempt > max_retries:
                    logger.error(f"Failed to generate valid report after {max_retries + 1} attempts")
                    raise ReportGenerationError(
                        f"Failed to generate valid report after {max_retries + 1} attempts. "
                        f"Last error: {last_error}"
                    )

            except Exception as e:
                logger.error(f"Unexpected error during report generation: {e}", exc_info=True)
                raise ReportGenerationError(f"Report generation failed: {e}")

        raise ReportGenerationError("Unexpected exit from retry loop")

    async def _store_report(
        self,
        project_id: int,
        period_start: datetime,
        period_end: datetime,
        report_data: ReportContent,
    ) -> Report:
        """Store generated report in database."""
        report = Report(
            project_id=project_id,
            period_start=period_start,
            period_end=period_end,
            report_json=report_data.model_dump_json(),
        )

        self.db.add(report)
        await self.db.commit()
        await self.db.refresh(report)

        logger.info(f"Stored report {report.id} in database")
        return report

    async def get_latest_report(self, project_id: int) -> Optional[Report]:
        """
        Get the most recent report for a project.

        Args:
            project_id: ID of the project

        Returns:
            Report or None if no reports exist
        """
        result = await self.db.execute(
            select(Report)
            .where(Report.project_id == project_id)
            .order_by(Report.created_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def list_reports(
        self,
        project_id: int,
        skip: int = 0,
        limit: int = 10,
    ) -> List[Report]:
        """
        List reports for a project.

        Args:
            project_id: ID of the project
            skip: Number of records to skip
            limit: Maximum number of records to return

        Returns:
            List of reports
        """
        result = await self.db.execute(
            select(Report)
            .where(Report.project_id == project_id)
            .order_by(Report.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())


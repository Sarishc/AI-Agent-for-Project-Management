"""Rule-based signal detection for risks and blockers."""
import logging
from datetime import datetime, timedelta
from typing import List

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.task import Task, TaskStatus, TaskPriority
from src.models.event import Event
from src.schemas.insight import Signal

logger = logging.getLogger(__name__)


class SignalDetector:
    """Detects risks and blockers using rule-based heuristics."""

    def __init__(self, db: AsyncSession):
        """Initialize the signal detector.

        Args:
            db: Database session
        """
        self.db = db

    async def detect_signals(
        self,
        project_id: int,
        stale_task_days: int = 7,
        max_in_progress_per_assignee: int = 5,
        stale_pr_days: int = 3,
    ) -> List[Signal]:
        """
        Detect all signals for a project.

        Args:
            project_id: ID of the project
            stale_task_days: Days to consider task stale
            max_in_progress_per_assignee: Max in-progress tasks per assignee
            stale_pr_days: Days to consider PR stale

        Returns:
            List of detected signals
        """
        logger.info(f"Running signal detection for project {project_id}")

        signals: List[Signal] = []

        # 1. Detect stale tasks
        stale_signals = await self._detect_stale_tasks(project_id, stale_task_days)
        signals.extend(stale_signals)

        # 2. Detect overloaded assignees
        overload_signals = await self._detect_overloaded_assignees(
            project_id, max_in_progress_per_assignee
        )
        signals.extend(overload_signals)

        # 3. Detect stale PRs
        stale_pr_signals = await self._detect_stale_prs(project_id, stale_pr_days)
        signals.extend(stale_pr_signals)

        # 4. Detect unassigned high-priority tasks
        unassigned_signals = await self._detect_unassigned_high_priority(project_id)
        signals.extend(unassigned_signals)

        logger.info(f"Detected {len(signals)} signals for project {project_id}")
        return signals

    async def _detect_stale_tasks(
        self, project_id: int, stale_days: int
    ) -> List[Signal]:
        """Detect tasks with no recent updates."""
        cutoff_date = datetime.utcnow() - timedelta(days=stale_days)

        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]))
            .where(Task.updated_at < cutoff_date)
            .order_by(Task.updated_at.asc())
        )
        stale_tasks = list(result.scalars().all())

        if not stale_tasks:
            return []

        # Calculate severity based on how many tasks are stale
        severity = min(5, max(1, len(stale_tasks) // 3))

        signal = Signal(
            signal_type="stale_tasks",
            severity=severity,
            title=f"{len(stale_tasks)} stale task(s) with no updates in {stale_days}+ days",
            description=f"Found {len(stale_tasks)} tasks that haven't been updated in over {stale_days} days. "
            f"This may indicate blocked work, forgotten tasks, or unclear ownership.",
            affected_items=[
                f"Task #{task.id}: {task.title} (last updated {(datetime.utcnow() - task.updated_at).days} days ago)"
                for task in stale_tasks[:10]  # Limit to first 10
            ],
            metrics={
                "stale_count": len(stale_tasks),
                "threshold_days": stale_days,
                "oldest_task_days": (datetime.utcnow() - stale_tasks[0].updated_at).days
                if stale_tasks
                else 0,
            },
        )

        return [signal]

    async def _detect_overloaded_assignees(
        self, project_id: int, max_in_progress: int
    ) -> List[Signal]:
        """Detect assignees with too many in-progress tasks."""
        # Query to count in-progress tasks per assignee
        result = await self.db.execute(
            select(Task.assignee_id, func.count(Task.id))
            .where(Task.project_id == project_id)
            .where(Task.status == TaskStatus.IN_PROGRESS)
            .where(Task.assignee_id.isnot(None))
            .group_by(Task.assignee_id)
            .having(func.count(Task.id) > max_in_progress)
        )
        overloaded = result.all()

        if not overloaded:
            return []

        signals: List[Signal] = []

        for assignee_id, count in overloaded:
            # Get assignee details and their tasks
            tasks_result = await self.db.execute(
                select(Task)
                .where(Task.project_id == project_id)
                .where(Task.assignee_id == assignee_id)
                .where(Task.status == TaskStatus.IN_PROGRESS)
            )
            tasks = list(tasks_result.scalars().all())

            assignee_name = tasks[0].assignee.name if tasks and tasks[0].assignee else f"User {assignee_id}"

            severity = min(5, max(2, (count - max_in_progress) // 2 + 2))

            signal = Signal(
                signal_type="overloaded_assignee",
                severity=severity,
                title=f"{assignee_name} has {count} in-progress tasks (>{max_in_progress})",
                description=f"{assignee_name} is assigned to {count} in-progress tasks, "
                f"which exceeds the threshold of {max_in_progress}. "
                f"This may lead to context switching and reduced productivity.",
                affected_items=[
                    f"Task #{task.id}: {task.title}" for task in tasks[:10]
                ],
                metrics={
                    "assignee_id": assignee_id,
                    "assignee_name": assignee_name,
                    "in_progress_count": count,
                    "threshold": max_in_progress,
                },
            )
            signals.append(signal)

        return signals

    async def _detect_stale_prs(
        self, project_id: int, stale_days: int
    ) -> List[Signal]:
        """Detect GitHub PRs that have been open too long without review."""
        cutoff_date = datetime.utcnow() - timedelta(days=stale_days)

        # Get PR events that are old
        result = await self.db.execute(
            select(Event)
            .where(Event.project_id == project_id)
            .where(Event.type == "github_pr")
            .where(Event.created_at < cutoff_date)
            .order_by(Event.created_at.asc())
            .limit(50)
        )
        old_pr_events = list(result.scalars().all())

        # Get PR tasks (source='github')
        tasks_result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.source == "github")
            .where(Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]))
            .where(Task.updated_at < cutoff_date)
        )
        stale_pr_tasks = list(tasks_result.scalars().all())

        if not stale_pr_tasks and not old_pr_events:
            return []

        stale_count = len(stale_pr_tasks)
        severity = min(5, max(2, stale_count // 2))

        signal = Signal(
            signal_type="stale_prs",
            severity=severity,
            title=f"{stale_count} open PR(s) without recent activity",
            description=f"Found {stale_count} pull requests that have been open for over {stale_days} days "
            f"without recent updates. This may indicate review bottlenecks or abandoned work.",
            affected_items=[
                f"PR #{task.external_id}: {task.title} (open for {(datetime.utcnow() - task.created_at).days} days)"
                for task in stale_pr_tasks[:10]
            ],
            metrics={
                "stale_pr_count": stale_count,
                "threshold_days": stale_days,
                "oldest_pr_days": (datetime.utcnow() - stale_pr_tasks[0].created_at).days
                if stale_pr_tasks
                else 0,
            },
        )

        return [signal]

    async def _detect_unassigned_high_priority(
        self, project_id: int
    ) -> List[Signal]:
        """Detect high-priority tasks with no assignee."""
        result = await self.db.execute(
            select(Task)
            .where(Task.project_id == project_id)
            .where(Task.assignee_id.is_(None))
            .where(Task.priority.in_([TaskPriority.HIGH, TaskPriority.URGENT]))
            .where(Task.status.in_([TaskStatus.TODO, TaskStatus.IN_PROGRESS]))
        )
        unassigned_tasks = list(result.scalars().all())

        if not unassigned_tasks:
            return []

        urgent_count = sum(1 for t in unassigned_tasks if t.priority == TaskPriority.URGENT)
        severity = 5 if urgent_count > 0 else 4

        signal = Signal(
            signal_type="unassigned_high_priority",
            severity=severity,
            title=f"{len(unassigned_tasks)} high-priority task(s) without assignee",
            description=f"Found {len(unassigned_tasks)} high or urgent priority tasks that have no assignee. "
            f"These tasks may be at risk of being overlooked or delayed.",
            affected_items=[
                f"Task #{task.id}: {task.title} (Priority: {task.priority.value})"
                for task in unassigned_tasks
            ],
            metrics={
                "unassigned_count": len(unassigned_tasks),
                "urgent_count": urgent_count,
                "high_count": len(unassigned_tasks) - urgent_count,
            },
        )

        return [signal]


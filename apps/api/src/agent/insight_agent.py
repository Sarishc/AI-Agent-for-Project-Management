"""AI Agent for analyzing signals and generating actionable insights."""
import json
import logging
from typing import List, Optional

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.llm_provider import LLMProvider
from src.agent.signal_detector import SignalDetector
from src.models.insight import Insight
from src.models.project import Project
from src.schemas.insight import Signal, InsightDetails

logger = logging.getLogger(__name__)


class InsightGenerationError(Exception):
    """Exception raised when insight generation fails."""

    pass


class InsightAgent:
    """AI Agent for generating insights from detected signals."""

    def __init__(self, db: AsyncSession, llm_provider: Optional[LLMProvider] = None):
        """
        Initialize the insight agent.

        Args:
            db: Database session
            llm_provider: LLM provider for generating insights (optional)
        """
        self.db = db
        self.llm = llm_provider
        self.signal_detector = SignalDetector(db)

    async def run_detection(
        self,
        project_id: int,
        stale_task_days: int = 7,
        max_in_progress_per_assignee: int = 5,
        stale_pr_days: int = 3,
        analyze_with_llm: bool = True,
    ) -> List[Insight]:
        """
        Run signal detection and generate insights.

        Args:
            project_id: ID of the project
            stale_task_days: Days to consider task stale
            max_in_progress_per_assignee: Max in-progress tasks per assignee
            stale_pr_days: Days to consider PR stale
            analyze_with_llm: Whether to use LLM for analysis

        Returns:
            List of generated insights

        Raises:
            InsightGenerationError: If insight generation fails
        """
        logger.info(f"Running insight detection for project {project_id}")

        # 1. Detect signals using rule-based system
        signals = await self.signal_detector.detect_signals(
            project_id=project_id,
            stale_task_days=stale_task_days,
            max_in_progress_per_assignee=max_in_progress_per_assignee,
            stale_pr_days=stale_pr_days,
        )

        if not signals:
            logger.info(f"No signals detected for project {project_id}")
            return []

        # 2. Analyze signals with LLM if enabled and available
        insights: List[Insight] = []

        if analyze_with_llm and self.llm:
            # Group signals by severity and analyze top ones
            sorted_signals = sorted(signals, key=lambda s: s.severity, reverse=True)
            top_signals = sorted_signals[:5]  # Analyze top 5 signals

            for signal in top_signals:
                try:
                    insight = await self._analyze_signal_with_llm(project_id, signal)
                    if insight:
                        insights.append(insight)
                except Exception as e:
                    logger.error(f"Failed to analyze signal with LLM: {e}", exc_info=True)
                    # Fall back to rule-based insight
                    insight = self._create_insight_from_signal(project_id, signal)
                    insights.append(insight)
        else:
            # Create insights directly from signals (rule-based)
            for signal in signals:
                insight = self._create_insight_from_signal(project_id, signal)
                insights.append(insight)

        # 3. Store insights in database
        for insight in insights:
            self.db.add(insight)

        await self.db.commit()

        # Refresh to get IDs
        for insight in insights:
            await self.db.refresh(insight)

        logger.info(f"Generated {len(insights)} insights for project {project_id}")
        return insights

    async def _analyze_signal_with_llm(
        self, project_id: int, signal: Signal
    ) -> Optional[Insight]:
        """
        Use LLM to analyze a signal and generate detailed insights.

        Args:
            project_id: ID of the project
            signal: Detected signal

        Returns:
            Insight with LLM-generated analysis
        """
        if not self.llm:
            return None

        # Prepare context for LLM
        context = self._prepare_signal_context(signal)

        system_prompt = """You are an expert project management analyst.
Your job is to analyze detected signals (risks and blockers) and provide actionable insights.

Focus on:
- Identifying the root cause of the issue
- Explaining the potential impact
- Providing specific, actionable recommendations
- Being concise but thorough

Provide structured analysis in JSON format."""

        user_prompt = f"""Analyze this project management signal and provide insights:

Signal Type: {signal.signal_type}
Severity: {signal.severity}/5
Title: {signal.title}
Description: {signal.description}

Affected Items:
{chr(10).join(f"- {item}" for item in signal.affected_items[:5])}

Metrics:
{json.dumps(signal.metrics, indent=2)}

Provide:
1. root_cause: What is causing this issue?
2. impact: What are the consequences if not addressed?
3. suggested_actions: List of 3-5 specific actions to resolve this (as array)
4. confidence: Your confidence in this analysis (0.0-1.0)

Return ONLY valid JSON matching the expected schema."""

        try:
            # Generate analysis with LLM
            result = await self.llm.generate_structured_output(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                response_schema=InsightDetails,
            )

            # Validate with Pydantic
            details = InsightDetails(**result)

            # Add original signal data
            details.affected_items = signal.affected_items
            details.metrics = signal.metrics

            # Determine insight type (risk vs blocker)
            insight_type = self._determine_insight_type(signal)

            # Create insight
            insight = Insight(
                project_id=project_id,
                type=insight_type,
                severity=signal.severity,
                title=signal.title,
                details_json=details.model_dump_json(),
            )

            logger.info(f"Generated LLM insight for signal: {signal.title}")
            return insight

        except ValidationError as e:
            logger.warning(f"LLM output validation failed: {e}")
            # Try to fix with LLM
            try:
                fixed_result = await self.llm.fix_json(
                    broken_json=json.dumps(result) if 'result' in locals() else "{}",
                    error_message=str(e),
                    expected_schema=InsightDetails,
                )
                details = InsightDetails(**fixed_result)
                details.affected_items = signal.affected_items
                details.metrics = signal.metrics

                insight_type = self._determine_insight_type(signal)
                insight = Insight(
                    project_id=project_id,
                    type=insight_type,
                    severity=signal.severity,
                    title=signal.title,
                    details_json=details.model_dump_json(),
                )
                return insight
            except Exception as fix_error:
                logger.error(f"Failed to fix LLM output: {fix_error}")
                return None

        except Exception as e:
            logger.error(f"LLM analysis failed: {e}", exc_info=True)
            return None

    def _create_insight_from_signal(
        self, project_id: int, signal: Signal
    ) -> Insight:
        """
        Create an insight directly from a signal (rule-based, no LLM).

        Args:
            project_id: ID of the project
            signal: Detected signal

        Returns:
            Insight created from signal
        """
        # Generate rule-based details
        details = self._generate_rule_based_details(signal)

        insight_type = self._determine_insight_type(signal)

        insight = Insight(
            project_id=project_id,
            type=insight_type,
            severity=signal.severity,
            title=signal.title,
            details_json=details.model_dump_json(),
        )

        return insight

    def _generate_rule_based_details(self, signal: Signal) -> InsightDetails:
        """Generate insight details using rule-based logic."""
        signal_type = signal.signal_type

        # Predefined root causes and actions based on signal type
        templates = {
            "stale_tasks": {
                "root_cause": "Tasks are not being actively worked on or updated, indicating potential blockers, unclear priorities, or lack of ownership.",
                "impact": "Stale tasks can lead to missed deadlines, reduced team morale, and accumulation of technical debt.",
                "suggested_actions": [
                    "Review each stale task with the team to identify blockers",
                    "Reassign tasks that are not actively being worked on",
                    "Close or archive tasks that are no longer relevant",
                    "Set up regular check-ins to ensure tasks are progressing",
                ],
            },
            "overloaded_assignee": {
                "root_cause": "Assignee has too many concurrent in-progress tasks, likely causing context switching and reduced productivity.",
                "impact": "Overloaded team members may experience burnout, reduced code quality, and delayed deliveries.",
                "suggested_actions": [
                    "Redistribute some tasks to other team members",
                    "Review task priorities and defer lower-priority items",
                    "Implement WIP limits to prevent overload",
                    "Consider if tasks can be broken down into smaller units",
                ],
            },
            "stale_prs": {
                "root_cause": "Pull requests are not being reviewed or merged in a timely manner, indicating review bottlenecks or lack of reviewer availability.",
                "impact": "Stale PRs lead to merge conflicts, delayed features, and reduced developer productivity.",
                "suggested_actions": [
                    "Assign specific reviewers to pending PRs",
                    "Set up PR review rotation to distribute review load",
                    "Review and merge or close outdated PRs",
                    "Consider implementing automated review reminders",
                ],
            },
            "unassigned_high_priority": {
                "root_cause": "High-priority tasks lack clear ownership, indicating unclear responsibilities or resource constraints.",
                "impact": "Critical work may be overlooked or delayed, risking project timelines and deliverables.",
                "suggested_actions": [
                    "Immediately assign owners to urgent tasks",
                    "Review team capacity and reallocate resources if needed",
                    "Clarify task requirements and acceptance criteria",
                    "Set up daily standups to track high-priority work",
                ],
            },
        }

        template = templates.get(signal_type, {
            "root_cause": "Issue detected based on project metrics and activity patterns.",
            "impact": "This may negatively impact project velocity and team productivity.",
            "suggested_actions": [
                "Review the affected items and assess the situation",
                "Discuss with the team to identify root causes",
                "Create an action plan to address the issue",
            ],
        })

        return InsightDetails(
            root_cause=template["root_cause"],
            impact=template["impact"],
            suggested_actions=template["suggested_actions"],
            affected_items=signal.affected_items,
            metrics=signal.metrics,
            confidence=0.7,  # Lower confidence for rule-based
        )

    def _determine_insight_type(self, signal: Signal) -> str:
        """Determine if a signal is a risk or blocker."""
        # Blockers are immediate issues (severity >= 4)
        # Risks are potential issues (severity < 4)
        if signal.severity >= 4:
            return "blocker"
        else:
            return "risk"

    def _prepare_signal_context(self, signal: Signal) -> str:
        """Prepare context string for LLM."""
        context_parts = [
            f"Signal Type: {signal.signal_type}",
            f"Severity: {signal.severity}/5",
            f"Title: {signal.title}",
            f"Description: {signal.description}",
            "",
            "Affected Items:",
        ]

        for item in signal.affected_items[:10]:
            context_parts.append(f"  - {item}")

        context_parts.append("")
        context_parts.append("Metrics:")
        context_parts.append(json.dumps(signal.metrics, indent=2))

        return "\n".join(context_parts)

    async def get_latest_insights(
        self, project_id: int, limit: int = 10
    ) -> List[Insight]:
        """
        Get the latest insights for a project.

        Args:
            project_id: ID of the project
            limit: Maximum number of insights to return

        Returns:
            List of insights
        """
        from sqlalchemy import select

        result = await self.db.execute(
            select(Insight)
            .where(Insight.project_id == project_id)
            .order_by(Insight.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())


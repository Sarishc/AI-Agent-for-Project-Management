"""API router for insights (risk and blocker detection)."""
import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.insight_agent import InsightAgent, InsightGenerationError
from src.agent.llm_provider import get_llm_provider
from src.config import get_settings
from src.database import get_db
from src.schemas.insight import (
    InsightResponse,
    InsightRunRequest,
    InsightRunResponse,
    InsightSummary,
)
from src.services.insight_service import InsightService

router = APIRouter(prefix="/projects", tags=["Insights"])
logger = logging.getLogger(__name__)


def get_insight_agent(db: AsyncSession = Depends(get_db)) -> InsightAgent:
    """Dependency to create an InsightAgent instance."""
    settings = get_settings()
    llm_provider = None

    if settings.openai_api_key:
        try:
            llm_provider = get_llm_provider(
                provider_name=settings.llm_provider,
                api_key=settings.openai_api_key,
                model=settings.openai_model,
                temperature=settings.openai_temperature,
            )
        except Exception as e:
            logger.warning(f"Failed to initialize LLM provider: {e}")
            # Continue without LLM - will use rule-based only

    return InsightAgent(db=db, llm_provider=llm_provider)


@router.post(
    "/{project_id}/insights/run",
    response_model=InsightRunResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Run risk and blocker detection",
    description="""Run automated risk and blocker detection for a project.
    
This endpoint:
1. Detects signals using rule-based heuristics
2. Analyzes signals with AI (if LLM is configured)
3. Generates actionable insights
4. Stores insights in the database

Signal types detected:
- Stale tasks (no updates in N days)
- Overloaded assignees (too many in-progress tasks)
- Stale PRs (open too long without review)
- Unassigned high-priority tasks
""",
)
async def run_insight_detection(
    project_id: int,
    request: InsightRunRequest = InsightRunRequest(),
    agent: InsightAgent = Depends(get_insight_agent),
    insight_service: InsightService = Depends(lambda db=Depends(get_db): InsightService(db)),
):
    """Run insight detection for a project."""
    try:
        logger.info(f"Running insight detection for project {project_id}")

        # Run detection
        insights = await agent.run_detection(
            project_id=project_id,
            stale_task_days=request.stale_task_days,
            max_in_progress_per_assignee=request.max_in_progress_per_assignee,
            stale_pr_days=request.stale_pr_days,
            analyze_with_llm=request.analyze_with_llm,
        )

        # Parse insights for response
        insight_responses = []
        for insight in insights:
            details = insight_service.parse_insight_details(insight)
            insight_responses.append(
                InsightResponse(
                    id=insight.id,
                    project_id=insight.project_id,
                    type=insight.type,
                    severity=insight.severity,
                    title=insight.title,
                    details=details,
                    created_at=insight.created_at,
                )
            )

        return InsightRunResponse(
            insights_created=len(insights),
            signals_detected=len(insights),  # Each signal -> 1 insight
            insights=insight_responses,
        )

    except InsightGenerationError as e:
        logger.error(f"Insight generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate insights: {str(e)}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error during insight detection: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during insight detection",
        )


@router.get(
    "/{project_id}/insights",
    response_model=List[InsightResponse],
    summary="Get latest insights",
    description="Retrieve the latest insights for a project, ordered by creation date (newest first).",
)
async def get_insights(
    project_id: int,
    limit: int = Query(default=10, ge=1, le=50, description="Maximum number of insights to return"),
    insight_type: Optional[str] = Query(default=None, description="Filter by type ('risk' or 'blocker')"),
    min_severity: Optional[int] = Query(default=None, ge=1, le=5, description="Minimum severity level"),
    db: AsyncSession = Depends(get_db),
):
    """Get insights for a project."""
    insight_service = InsightService(db)

    # Apply filters
    if min_severity:
        insights = await insight_service.get_high_severity_insights(
            project_id, min_severity=min_severity, limit=limit
        )
    elif insight_type:
        insights = await insight_service.get_insights_by_type(
            project_id, insight_type=insight_type, limit=limit
        )
    else:
        insights = await insight_service.get_latest_insights(project_id, limit=limit)

    # Parse and return
    result = []
    for insight in insights:
        details = insight_service.parse_insight_details(insight)
        result.append(
            InsightResponse(
                id=insight.id,
                project_id=insight.project_id,
                type=insight.type,
                severity=insight.severity,
                title=insight.title,
                details=details,
                created_at=insight.created_at,
            )
        )

    return result


@router.get(
    "/{project_id}/insights/summary",
    response_model=List[InsightSummary],
    summary="Get insight summaries",
    description="Retrieve summary information for insights (without full details).",
)
async def get_insight_summaries(
    project_id: int,
    limit: int = Query(default=20, ge=1, le=100, description="Maximum number of summaries to return"),
    db: AsyncSession = Depends(get_db),
):
    """Get insight summaries for a project."""
    insight_service = InsightService(db)
    insights = await insight_service.get_latest_insights(project_id, limit=limit)

    return [
        InsightSummary(
            id=insight.id,
            project_id=insight.project_id,
            type=insight.type,
            severity=insight.severity,
            title=insight.title,
            created_at=insight.created_at,
        )
        for insight in insights
    ]


@router.get(
    "/{project_id}/insights/{insight_id}",
    response_model=InsightResponse,
    summary="Get a specific insight",
    description="Retrieve a specific insight by its ID.",
)
async def get_insight(
    project_id: int,
    insight_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific insight by ID."""
    insight_service = InsightService(db)
    insight = await insight_service.get_insight(insight_id)

    if not insight:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Insight {insight_id} not found",
        )

    if insight.project_id != project_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Insight {insight_id} does not belong to project {project_id}",
        )

    details = insight_service.parse_insight_details(insight)

    return InsightResponse(
        id=insight.id,
        project_id=insight.project_id,
        type=insight.type,
        severity=insight.severity,
        title=insight.title,
        details=details,
        created_at=insight.created_at,
    )


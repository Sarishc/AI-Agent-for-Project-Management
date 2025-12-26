"""API router for AI-generated reports."""
import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.agent.llm_provider import get_llm_provider
from src.agent.report_agent import ReportAgent, ReportGenerationError
from src.config import get_settings
from src.database import get_db
from src.schemas.report import ReportCreate, ReportResponse, ReportSummary, ReportContent
from src.services.report_service import ReportService

router = APIRouter(prefix="/projects", tags=["Reports"])
logger = logging.getLogger(__name__)


def get_report_agent(db: AsyncSession = Depends(get_db)) -> ReportAgent:
    """Dependency to create a ReportAgent instance."""
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="LLM provider not configured. Please set OPENAI_API_KEY environment variable.",
        )

    llm_provider = get_llm_provider(
        provider_name=settings.llm_provider,
        api_key=settings.openai_api_key,
        model=settings.openai_model,
        temperature=settings.openai_temperature,
    )

    return ReportAgent(db=db, llm_provider=llm_provider)


@router.post(
    "/{project_id}/reports",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Generate a status report for a project",
    description="""Generate an AI-powered status report for a project based on recent tasks and events.
    
The report will analyze:
- Completed tasks and achievements
- Work in progress
- Blockers and impediments
- Risks and concerns
- Recommended next steps
- Open questions

The AI will provide intelligent insights based on the project's activity during the specified time period.
""",
)
async def generate_report(
    project_id: int,
    days: int = Query(
        default=7,
        ge=1,
        le=90,
        description="Number of days to include in the report (1-90)",
    ),
    agent: ReportAgent = Depends(get_report_agent),
    report_service: ReportService = Depends(lambda db=Depends(get_db): ReportService(db)),
):
    """Generate a new status report for a project."""
    try:
        logger.info(f"Generating report for project {project_id} with {days} days of data")

        # Generate report using AI agent
        report = await agent.generate_report(project_id=project_id, days=days)

        # Parse report content
        report_content = report_service.parse_report_content(report)

        return ReportResponse(
            id=report.id,
            project_id=report.project_id,
            period_start=report.period_start,
            period_end=report.period_end,
            report=report_content,
            created_at=report.created_at,
        )

    except ReportGenerationError as e:
        logger.error(f"Report generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate report: {str(e)}",
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error generating report: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while generating the report",
        )


@router.get(
    "/{project_id}/reports/latest",
    response_model=ReportResponse,
    summary="Get the latest report for a project",
    description="Retrieve the most recently generated report for a project.",
)
async def get_latest_report(
    project_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get the most recent report for a project."""
    report_service = ReportService(db)
    report = await report_service.get_latest_report(project_id)

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No reports found for project {project_id}",
        )

    report_content = report_service.parse_report_content(report)

    return ReportResponse(
        id=report.id,
        project_id=report.project_id,
        period_start=report.period_start,
        period_end=report.period_end,
        report=report_content,
        created_at=report.created_at,
    )


@router.get(
    "/{project_id}/reports",
    response_model=List[ReportSummary],
    summary="List all reports for a project",
    description="Retrieve a paginated list of all reports for a project, ordered by creation date (newest first).",
)
async def list_reports(
    project_id: int,
    skip: int = Query(default=0, ge=0, description="Number of records to skip"),
    limit: int = Query(default=10, ge=1, le=100, description="Maximum number of records to return"),
    db: AsyncSession = Depends(get_db),
):
    """List all reports for a project."""
    report_service = ReportService(db)
    reports = await report_service.list_reports(project_id, skip=skip, limit=limit)

    return [
        ReportSummary(
            id=report.id,
            project_id=report.project_id,
            period_start=report.period_start,
            period_end=report.period_end,
            created_at=report.created_at,
        )
        for report in reports
    ]


@router.get(
    "/{project_id}/reports/{report_id}",
    response_model=ReportResponse,
    summary="Get a specific report by ID",
    description="Retrieve a specific report by its ID.",
)
async def get_report(
    project_id: int,
    report_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get a specific report by ID."""
    report_service = ReportService(db)
    report = await report_service.get_report(report_id)

    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report {report_id} not found",
        )

    if report.project_id != project_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report {report_id} does not belong to project {project_id}",
        )

    report_content = report_service.parse_report_content(report)

    return ReportResponse(
        id=report.id,
        project_id=report.project_id,
        period_start=report.period_start,
        period_end=report.period_end,
        report=report_content,
        created_at=report.created_at,
    )


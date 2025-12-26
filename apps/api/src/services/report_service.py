"""Service layer for reports."""
import json
import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.report import Report
from src.schemas.report import ReportContent

logger = logging.getLogger(__name__)


class ReportService:
    """Service for report CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_report(self, report_id: int) -> Optional[Report]:
        """Get a report by ID."""
        result = await self.db.execute(
            select(Report).where(Report.id == report_id)
        )
        return result.scalar_one_or_none()

    async def get_latest_report(self, project_id: int) -> Optional[Report]:
        """Get the most recent report for a project."""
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
        """List reports for a project."""
        result = await self.db.execute(
            select(Report)
            .where(Report.project_id == project_id)
            .order_by(Report.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    def parse_report_content(self, report: Report) -> ReportContent:
        """Parse report JSON into ReportContent schema."""
        try:
            data = json.loads(report.report_json)
            return ReportContent(**data)
        except Exception as e:
            logger.error(f"Failed to parse report {report.id}: {e}")
            # Return empty report content as fallback
            return ReportContent()


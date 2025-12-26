"""Service layer for insights."""
import json
import logging
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.insight import Insight
from src.schemas.insight import InsightDetails

logger = logging.getLogger(__name__)


class InsightService:
    """Service for insight CRUD operations."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_insight(self, insight_id: int) -> Optional[Insight]:
        """Get an insight by ID."""
        result = await self.db.execute(
            select(Insight).where(Insight.id == insight_id)
        )
        return result.scalar_one_or_none()

    async def get_latest_insights(
        self, project_id: int, limit: int = 10
    ) -> List[Insight]:
        """Get the latest insights for a project."""
        result = await self.db.execute(
            select(Insight)
            .where(Insight.project_id == project_id)
            .order_by(Insight.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_insights_by_type(
        self, project_id: int, insight_type: str, limit: int = 10
    ) -> List[Insight]:
        """Get insights by type (risk or blocker)."""
        result = await self.db.execute(
            select(Insight)
            .where(Insight.project_id == project_id)
            .where(Insight.type == insight_type)
            .order_by(Insight.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_high_severity_insights(
        self, project_id: int, min_severity: int = 4, limit: int = 10
    ) -> List[Insight]:
        """Get high-severity insights."""
        result = await self.db.execute(
            select(Insight)
            .where(Insight.project_id == project_id)
            .where(Insight.severity >= min_severity)
            .order_by(Insight.severity.desc(), Insight.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    def parse_insight_details(self, insight: Insight) -> InsightDetails:
        """Parse insight JSON into InsightDetails schema."""
        try:
            data = json.loads(insight.details_json)
            return InsightDetails(**data)
        except Exception as e:
            logger.error(f"Failed to parse insight {insight.id}: {e}")
            # Return minimal details as fallback
            return InsightDetails(
                root_cause="Unable to parse details",
                impact="Unknown impact",
                suggested_actions=["Review insight details manually"],
            )


"""Health check endpoints."""
from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import Settings, get_settings
from src.database import get_db
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["health"])


@router.get("/health", status_code=status.HTTP_200_OK)
async def health_check(
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """
    Health check endpoint.
    
    Returns application status and dependency health.
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "app_name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "checks": {
            "database": "unknown",
            "api": "healthy",
        },
    }
    
    # Check database connectivity
    try:
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        health_status["checks"]["database"] = "healthy"
        logger.info("health_check_passed", checks=health_status["checks"])
    except Exception as e:
        health_status["status"] = "degraded"
        health_status["checks"]["database"] = "unhealthy"
        logger.error("health_check_failed", error=str(e), database="unhealthy")
    
    return health_status


@router.get("/health/ready", status_code=status.HTTP_200_OK)
async def readiness_check(db: AsyncSession = Depends(get_db)):
    """
    Readiness check endpoint for Kubernetes/orchestration.
    
    Returns 200 if the application is ready to serve traffic.
    """
    try:
        # Verify database connection
        result = await db.execute(text("SELECT 1"))
        result.scalar()
        return {"status": "ready"}
    except Exception as e:
        logger.error("readiness_check_failed", error=str(e))
        return {"status": "not_ready", "error": str(e)}


@router.get("/health/live", status_code=status.HTTP_200_OK)
async def liveness_check():
    """
    Liveness check endpoint for Kubernetes/orchestration.
    
    Returns 200 if the application is alive.
    """
    return {"status": "alive"}


"""Celery application configuration."""
from celery import Celery
from celery.schedules import crontab

from src.config import get_settings

settings = get_settings()

# Create Celery app
celery_app = Celery(
    "pm_agent",
    broker=str(settings.redis_url),
    backend=str(settings.redis_url),
    include=["src.tasks.github_sync"],
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# Celery Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    "sync-all-enabled-repos": {
        "task": "src.tasks.github_sync.sync_all_enabled_repos",
        "schedule": crontab(minute=0, hour="*/6"),  # Every 6 hours
    },
    "cleanup-old-sync-states": {
        "task": "src.tasks.github_sync.cleanup_old_sync_states",
        "schedule": crontab(minute=0, hour=2),  # Daily at 2 AM
    },
}


"""GitHub PR ingestion service."""
import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.integrations.github.client import GitHubClient
from src.integrations.github.schemas import GitHubPRDetail
from src.models.event import Event
from src.models.project import Project
from src.models.task import Task, TaskStatus, TaskPriority
from src.services.audit_service import AuditService
from src.logging_config import get_logger

logger = get_logger(__name__)


class GitHubIngestionService:
    """Service for ingesting GitHub PRs into the system."""

    @staticmethod
    def _pr_state_to_task_status(pr: GitHubPRDetail) -> TaskStatus:
        """
        Convert GitHub PR state to task status.
        
        Args:
            pr: GitHub PR details
            
        Returns:
            Task status
        """
        if pr.merged:
            return TaskStatus.DONE
        elif pr.state == "closed":
            return TaskStatus.CANCELLED
        elif pr.draft:
            return TaskStatus.TODO
        else:
            # Open PR
            return TaskStatus.IN_PROGRESS

    @staticmethod
    def _determine_priority(pr: GitHubPRDetail) -> TaskPriority:
        """
        Determine task priority from PR labels and other factors.
        
        Args:
            pr: GitHub PR details
            
        Returns:
            Task priority
        """
        # Check labels for priority indicators
        label_names = [label.name.lower() for label in pr.labels]
        
        if any(word in " ".join(label_names) for word in ["critical", "urgent", "p0"]):
            return TaskPriority.URGENT
        elif any(word in " ".join(label_names) for word in ["high", "p1", "important"]):
            return TaskPriority.HIGH
        elif any(word in " ".join(label_names) for word in ["low", "p3", "minor"]):
            return TaskPriority.LOW
        
        # Default to medium
        return TaskPriority.MEDIUM

    @staticmethod
    async def _get_or_create_project(
        db: AsyncSession,
        repo_full_name: str,
    ) -> Project:
        """
        Get or create a project for the GitHub repository.
        
        Args:
            db: Database session
            repo_full_name: Repository full name (owner/repo)
            
        Returns:
            Project instance
        """
        # Try to find existing project by name
        result = await db.execute(
            select(Project).where(Project.name == repo_full_name)
        )
        project = result.scalar_one_or_none()
        
        if not project:
            # Create new project
            project = Project(
                name=repo_full_name,
                description=f"GitHub repository: {repo_full_name}",
            )
            db.add(project)
            await db.flush()
            logger.info("project_created_for_repo", project_id=project.id, repo=repo_full_name)
        
        return project

    @staticmethod
    async def ingest_pr(
        db: AsyncSession,
        pr: GitHubPRDetail,
        repo_full_name: str,
    ) -> tuple[Event, Task]:
        """
        Ingest a GitHub PR into the system.
        
        Creates an event record and upserts a task.
        
        Args:
            db: Database session
            pr: GitHub PR details
            repo_full_name: Repository full name (owner/repo)
            
        Returns:
            Tuple of (event, task)
        """
        # Get or create project
        project = await GitHubIngestionService._get_or_create_project(db, repo_full_name)
        
        # Create event record
        event_payload = {
            "pr_number": pr.number,
            "pr_id": pr.id,
            "title": pr.title,
            "state": pr.state,
            "merged": pr.merged,
            "html_url": pr.html_url,
            "author": pr.user.login,
            "created_at": pr.created_at.isoformat(),
            "updated_at": pr.updated_at.isoformat(),
            "labels": [label.name for label in pr.labels],
            "assignees": [assignee.login for assignee in pr.assignees],
            "reviewers": [reviewer.login for reviewer in pr.requested_reviewers],
        }
        
        event = Event(
            project_id=project.id,
            type="github_pr",
            payload_json=json.dumps(event_payload),
        )
        db.add(event)
        await db.flush()
        
        logger.info(
            "github_event_created",
            event_id=event.id,
            pr_number=pr.number,
            repo=repo_full_name,
        )
        
        # Check if task already exists (by external_id)
        external_id = pr.html_url
        result = await db.execute(
            select(Task).where(
                Task.source == "github",
                Task.external_id == external_id,
            )
        )
        existing_task = result.scalar_one_or_none()
        
        # Determine status and priority
        status = GitHubIngestionService._pr_state_to_task_status(pr)
        priority = GitHubIngestionService._determine_priority(pr)
        
        # Build description from PR body and metadata
        description_parts = []
        if pr.body:
            description_parts.append(pr.body)
        
        description_parts.append(f"\n---\n**GitHub PR:** {pr.html_url}")
        description_parts.append(f"**Author:** {pr.user.login}")
        
        if pr.labels:
            labels_str = ", ".join([label.name for label in pr.labels])
            description_parts.append(f"**Labels:** {labels_str}")
        
        description = "\n".join(description_parts)
        
        if existing_task:
            # Update existing task
            old_status = existing_task.status
            old_priority = existing_task.priority
            
            existing_task.title = pr.title
            existing_task.description = description
            existing_task.status = status
            existing_task.priority = priority
            
            # Log audit if status or priority changed
            if old_status != status or old_priority != priority:
                await AuditService.log_action(
                    db=db,
                    actor="github_integration",
                    action="update",
                    entity_type="task",
                    entity_id=existing_task.id,
                    before={
                        "status": old_status.value,
                        "priority": old_priority.value,
                    },
                    after={
                        "status": status.value,
                        "priority": priority.value,
                    },
                )
            
            await db.flush()
            logger.info(
                "github_task_updated",
                task_id=existing_task.id,
                pr_number=pr.number,
                status=status.value,
            )
            task = existing_task
        else:
            # Create new task
            task = Task(
                project_id=project.id,
                title=pr.title,
                description=description,
                status=status,
                priority=priority,
                source="github",
                external_id=external_id,
            )
            db.add(task)
            await db.flush()
            
            # Log audit for creation
            await AuditService.log_action(
                db=db,
                actor="github_integration",
                action="create",
                entity_type="task",
                entity_id=task.id,
                after={
                    "title": task.title,
                    "status": status.value,
                    "priority": priority.value,
                    "source": "github",
                    "external_id": external_id,
                },
            )
            
            logger.info(
                "github_task_created",
                task_id=task.id,
                pr_number=pr.number,
                status=status.value,
            )
        
        return event, task

    @staticmethod
    async def ingest_repository_prs(
        db: AsyncSession,
        owner: str,
        repo: str,
        state: str = "open",
        updated_since: datetime | None = None,
    ) -> dict[str, any]:
        """
        Ingest all PRs from a GitHub repository.
        
        Args:
            db: Database session
            owner: Repository owner
            repo: Repository name
            state: PR state to fetch ("open", "closed", "all")
            updated_since: Only ingest PRs updated after this date
            
        Returns:
            Ingestion statistics
        """
        repo_full_name = f"{owner}/{repo}"
        
        logger.info(
            "github_ingestion_started",
            repo=repo_full_name,
            state=state,
            updated_since=updated_since.isoformat() if updated_since else None,
        )
        
        stats = {
            "repo": repo_full_name,
            "prs_fetched": 0,
            "events_created": 0,
            "tasks_created": 0,
            "tasks_updated": 0,
            "errors": 0,
        }
        
        try:
            async with GitHubClient() as github:
                # Fetch PRs
                pr_response = await github.list_pull_requests(
                    owner=owner,
                    repo=repo,
                    state=state,
                    updated_since=updated_since,
                    per_page=100,
                )
                
                stats["prs_fetched"] = len(pr_response.prs)
                
                # Ingest each PR
                for pr_summary in pr_response.prs:
                    try:
                        # Fetch detailed PR information
                        pr_detail = await github.get_pull_request(
                            owner=owner,
                            repo=repo,
                            pr_number=pr_summary.number,
                        )
                        
                        # Check if task exists to determine if it's create or update
                        result = await db.execute(
                            select(Task).where(
                                Task.source == "github",
                                Task.external_id == pr_detail.html_url,
                            )
                        )
                        is_new = result.scalar_one_or_none() is None
                        
                        # Ingest the PR
                        event, task = await GitHubIngestionService.ingest_pr(
                            db=db,
                            pr=pr_detail,
                            repo_full_name=repo_full_name,
                        )
                        
                        stats["events_created"] += 1
                        if is_new:
                            stats["tasks_created"] += 1
                        else:
                            stats["tasks_updated"] += 1
                        
                    except Exception as e:
                        stats["errors"] += 1
                        logger.error(
                            "github_pr_ingestion_failed",
                            pr_number=pr_summary.number,
                            error=str(e),
                        )
                
                # Commit all changes
                await db.commit()
                
                logger.info(
                    "github_ingestion_completed",
                    repo=repo_full_name,
                    stats=stats,
                )
                
        except Exception as e:
            await db.rollback()
            logger.error(
                "github_ingestion_failed",
                repo=repo_full_name,
                error=str(e),
            )
            raise
        
        return stats


"""Enhanced GitHub ingestion with issues, comments, and bi-directional sync."""
import json
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.integrations.github.extended_client import ExtendedGitHubClient
from src.integrations.github.extended_schemas import GitHubIssue, GitHubComment
from src.integrations.github.ingestion import GitHubIngestionService
from src.models.comment import Comment
from src.models.event import Event
from src.models.project import Project
from src.models.task import Task, TaskStatus, TaskPriority
from src.services.audit_service import AuditService
from src.services.user_mapping_service import UserMappingService
from src.services.sync_state_service import SyncStateService
from src.logging_config import get_logger

logger = get_logger(__name__)


class EnhancedGitHubIngestion:
    """Enhanced ingestion service with issues, comments, and more."""

    @staticmethod
    async def ingest_issue(
        db: AsyncSession,
        issue: GitHubIssue,
        repo_full_name: str,
    ) -> tuple[Event, Task]:
        """
        Ingest a GitHub issue into the system.
        
        Args:
            db: Database session
            issue: GitHub issue
            repo_full_name: Repository full name (owner/repo)
            
        Returns:
            Tuple of (event, task)
        """
        # Get or create project
        project = await GitHubIngestionService._get_or_create_project(db, repo_full_name)
        
        # Create event record
        event_payload = {
            "issue_number": issue.number,
            "issue_id": issue.id,
            "title": issue.title,
            "state": issue.state,
            "html_url": issue.html_url,
            "author": issue.user.login,
            "created_at": issue.created_at.isoformat(),
            "updated_at": issue.updated_at.isoformat(),
            "labels": [label.name for label in issue.labels],
            "assignees": [assignee.login for assignee in issue.assignees],
        }
        
        event = Event(
            project_id=project.id,
            type="github_issue",
            payload_json=json.dumps(event_payload),
        )
        db.add(event)
        await db.flush()
        
        logger.info(
            "github_issue_event_created",
            event_id=event.id,
            issue_number=issue.number,
            repo=repo_full_name,
        )
        
        # Check if task already exists
        external_id = issue.html_url
        result = await db.execute(
            select(Task).where(
                Task.source == "github",
                Task.external_id == external_id,
            )
        )
        existing_task = result.scalar_one_or_none()
        
        # Determine status
        status = TaskStatus.DONE if issue.state == "closed" else TaskStatus.TODO
        priority = GitHubIngestionService._determine_priority_from_labels(issue.labels)
        
        # Map assignees
        assignee_id = None
        if issue.assignees:
            # Use first assignee
            first_assignee = issue.assignees[0]
            mapping, _ = await UserMappingService.get_or_create_mapping(
                db=db,
                source="github",
                external_id=str(first_assignee.id),
                external_username=first_assignee.login,
            )
            assignee_id = mapping.user_id
        
        # Build description
        description_parts = []
        if issue.body:
            description_parts.append(issue.body)
        
        description_parts.append(f"\n---\n**GitHub Issue:** {issue.html_url}")
        description_parts.append(f"**Author:** {issue.user.login}")
        
        if issue.labels:
            labels_str = ", ".join([label.name for label in issue.labels])
            description_parts.append(f"**Labels:** {labels_str}")
        
        description = "\n".join(description_parts)
        
        if existing_task:
            # Update existing task
            existing_task.title = issue.title
            existing_task.description = description
            existing_task.status = status
            existing_task.priority = priority
            existing_task.assignee_id = assignee_id
            
            await db.flush()
            logger.info("github_issue_task_updated", task_id=existing_task.id)
            task = existing_task
        else:
            # Create new task
            task = Task(
                project_id=project.id,
                title=issue.title,
                description=description,
                status=status,
                priority=priority,
                assignee_id=assignee_id,
                source="github",
                external_id=external_id,
            )
            db.add(task)
            await db.flush()
            logger.info("github_issue_task_created", task_id=task.id)
        
        return event, task

    @staticmethod
    async def ingest_comments(
        db: AsyncSession,
        task: Task,
        comments: list[GitHubComment],
        source: str = "github",
    ) -> list[Comment]:
        """
        Ingest comments for a task.
        
        Args:
            db: Database session
            task: Task to add comments to
            comments: List of GitHub comments
            source: Source system
            
        Returns:
            List of created/updated comments
        """
        created_comments = []
        
        for gh_comment in comments:
            external_id = f"github_comment_{gh_comment.id}"
            
            # Check if comment already exists
            result = await db.execute(
                select(Comment).where(Comment.external_id == external_id)
            )
            existing_comment = result.scalar_one_or_none()
            
            if existing_comment:
                # Update existing comment
                existing_comment.body = gh_comment.body
                existing_comment.author = gh_comment.user.login
                await db.flush()
                created_comments.append(existing_comment)
                logger.info("comment_updated", comment_id=existing_comment.id)
            else:
                # Create new comment
                comment = Comment(
                    task_id=task.id,
                    author=gh_comment.user.login,
                    body=gh_comment.body,
                    source=source,
                    external_id=external_id,
                    external_url=gh_comment.html_url,
                )
                db.add(comment)
                await db.flush()
                created_comments.append(comment)
                logger.info("comment_created", comment_id=comment.id, task_id=task.id)
        
        return created_comments

    @staticmethod
    async def ingest_repository_issues(
        db: AsyncSession,
        owner: str,
        repo: str,
        state: str = "open",
        updated_since: datetime | None = None,
    ) -> dict:
        """
        Ingest all issues from a GitHub repository.
        
        Args:
            db: Database session
            owner: Repository owner
            repo: Repository name
            state: Issue state ("open", "closed", "all")
            updated_since: Only ingest issues updated after this date
            
        Returns:
            Ingestion statistics
        """
        repo_full_name = f"{owner}/{repo}"
        
        logger.info("github_issues_ingestion_started", repo=repo_full_name, state=state)
        
        stats = {
            "repo": repo_full_name,
            "issues_fetched": 0,
            "events_created": 0,
            "tasks_created": 0,
            "tasks_updated": 0,
            "errors": 0,
        }
        
        # Get or create sync state
        sync_state = await SyncStateService.get_or_create_sync_state(
            db=db,
            source="github",
            resource_type="issues",
            resource_identifier=repo_full_name,
        )
        
        try:
            async with ExtendedGitHubClient() as github:
                # Fetch issues
                issue_response = await github.list_issues(
                    owner=owner,
                    repo=repo,
                    state=state,
                    updated_since=updated_since,
                    per_page=100,
                )
                
                stats["issues_fetched"] = len(issue_response.issues)
                
                # Ingest each issue
                for issue in issue_response.issues:
                    try:
                        # Check if task exists
                        result = await db.execute(
                            select(Task).where(
                                Task.source == "github",
                                Task.external_id == issue.html_url,
                            )
                        )
                        is_new = result.scalar_one_or_none() is None
                        
                        # Ingest the issue
                        event, task = await EnhancedGitHubIngestion.ingest_issue(
                            db=db,
                            issue=issue,
                            repo_full_name=repo_full_name,
                        )
                        
                        stats["events_created"] += 1
                        if is_new:
                            stats["tasks_created"] += 1
                        else:
                            stats["tasks_updated"] += 1
                        
                        # Ingest comments if any
                        if issue.comments > 0:
                            comments = await github.get_issue_comments(owner, repo, issue.number)
                            await EnhancedGitHubIngestion.ingest_comments(db, task, comments)
                        
                    except Exception as e:
                        stats["errors"] += 1
                        logger.error(
                            "github_issue_ingestion_failed",
                            issue_number=issue.number,
                            error=str(e),
                        )
                
                # Update sync state
                await SyncStateService.update_sync_state(
                    db=db,
                    sync_state_id=sync_state.id,
                    status="success",
                    items_synced=stats["issues_fetched"],
                )
                
                await db.commit()
                logger.info("github_issues_ingestion_completed", repo=repo_full_name, stats=stats)
                
        except Exception as e:
            # Update sync state with error
            await SyncStateService.update_sync_state(
                db=db,
                sync_state_id=sync_state.id,
                status="failed",
                items_synced=0,
                error_message=str(e),
            )
            await db.rollback()
            logger.error("github_issues_ingestion_failed", repo=repo_full_name, error=str(e))
            raise
        
        return stats

    @staticmethod
    def _determine_priority_from_labels(labels: list) -> TaskPriority:
        """Determine priority from labels (same logic as PRs)."""
        return GitHubIngestionService._determine_priority(type('PR', (), {'labels': labels})())


class BiDirectionalSync:
    """Bi-directional sync: update GitHub from PM Agent."""

    @staticmethod
    async def sync_task_to_github(
        db: AsyncSession,
        task: Task,
    ) -> dict:
        """
        Sync task changes back to GitHub.
        
        Args:
            db: Database session
            task: Task to sync
            
        Returns:
            Sync result
        """
        if task.source != "github" or not task.external_id:
            return {"synced": False, "reason": "not a GitHub task"}
        
        # Parse external_id to get owner/repo/number
        # Format: https://github.com/owner/repo/pull/123 or /issues/123
        try:
            parts = task.external_id.split("/")
            owner = parts[3]
            repo = parts[4]
            issue_type = parts[5]  # "pull" or "issues"
            number = int(parts[6])
            
            async with ExtendedGitHubClient() as github:
                # Map task status to GitHub state
                gh_state = "closed" if task.status == TaskStatus.DONE else "open"
                
                # Update issue/PR
                await github.update_issue(
                    owner=owner,
                    repo=repo,
                    issue_number=number,
                    state=gh_state,
                )
                
                logger.info(
                    "task_synced_to_github",
                    task_id=task.id,
                    github_number=number,
                )
                
                return {"synced": True, "github_number": number}
                
        except Exception as e:
            logger.error("github_sync_failed", task_id=task.id, error=str(e))
            return {"synced": False, "error": str(e)}


"""Project service for CRUD operations."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.project import Project
from src.schemas.project import ProjectCreate, ProjectUpdate


class ProjectService:
    """Service for project operations."""

    @staticmethod
    async def create_project(db: AsyncSession, project_data: ProjectCreate) -> Project:
        """Create a new project."""
        project = Project(**project_data.model_dump())
        db.add(project)
        await db.commit()
        await db.refresh(project)
        return project

    @staticmethod
    async def get_project(db: AsyncSession, project_id: int) -> Project | None:
        """Get a project by ID."""
        result = await db.execute(select(Project).where(Project.id == project_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_projects(
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Project]:
        """Get a list of projects."""
        result = await db.execute(select(Project).offset(skip).limit(limit))
        return list(result.scalars().all())

    @staticmethod
    async def update_project(
        db: AsyncSession,
        project_id: int,
        project_data: ProjectUpdate,
    ) -> Project | None:
        """Update a project."""
        project = await ProjectService.get_project(db, project_id)
        if not project:
            return None

        update_data = project_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)

        await db.commit()
        await db.refresh(project)
        return project

    @staticmethod
    async def delete_project(db: AsyncSession, project_id: int) -> bool:
        """Delete a project."""
        project = await ProjectService.get_project(db, project_id)
        if not project:
            return False

        await db.delete(project)
        await db.commit()
        return True


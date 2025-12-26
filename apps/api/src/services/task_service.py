"""Task service for CRUD operations."""
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.task import Task, TaskStatus, TaskPriority
from src.schemas.task import TaskCreate, TaskUpdate, TaskFilter


class TaskService:
    """Service for task operations."""

    @staticmethod
    async def create_task(db: AsyncSession, task_data: TaskCreate) -> Task:
        """Create a new task."""
        task = Task(**task_data.model_dump())
        db.add(task)
        await db.commit()
        await db.refresh(task)
        return task

    @staticmethod
    async def get_task(db: AsyncSession, task_id: int) -> Task | None:
        """Get a task by ID."""
        result = await db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_tasks(
        db: AsyncSession,
        filters: TaskFilter | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Task]:
        """Get a list of tasks with optional filters."""
        query = select(Task)

        # Apply filters
        if filters:
            if filters.project_id is not None:
                query = query.where(Task.project_id == filters.project_id)
            if filters.status is not None:
                query = query.where(Task.status == filters.status)
            if filters.assignee_id is not None:
                query = query.where(Task.assignee_id == filters.assignee_id)
            if filters.priority is not None:
                query = query.where(Task.priority == filters.priority)

        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())

    @staticmethod
    async def update_task(
        db: AsyncSession,
        task_id: int,
        task_data: TaskUpdate,
    ) -> Task | None:
        """Update a task."""
        task = await TaskService.get_task(db, task_id)
        if not task:
            return None

        update_data = task_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(task, field, value)

        await db.commit()
        await db.refresh(task)
        return task

    @staticmethod
    async def delete_task(db: AsyncSession, task_id: int) -> bool:
        """Delete a task."""
        task = await TaskService.get_task(db, task_id)
        if not task:
            return False

        await db.delete(task)
        await db.commit()
        return True

    @staticmethod
    async def add_dependency(
        db: AsyncSession,
        task_id: int,
        depends_on_task_id: int,
    ) -> Task | None:
        """Add a dependency between tasks."""
        task = await TaskService.get_task(db, task_id)
        depends_on_task = await TaskService.get_task(db, depends_on_task_id)

        if not task or not depends_on_task:
            return None

        if depends_on_task not in task.dependencies:
            task.dependencies.append(depends_on_task)
            await db.commit()
            await db.refresh(task)

        return task

    @staticmethod
    async def remove_dependency(
        db: AsyncSession,
        task_id: int,
        depends_on_task_id: int,
    ) -> Task | None:
        """Remove a dependency between tasks."""
        task = await TaskService.get_task(db, task_id)
        depends_on_task = await TaskService.get_task(db, depends_on_task_id)

        if not task or not depends_on_task:
            return None

        if depends_on_task in task.dependencies:
            task.dependencies.remove(depends_on_task)
            await db.commit()
            await db.refresh(task)

        return task


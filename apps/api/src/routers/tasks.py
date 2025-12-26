"""Task API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.models.task import TaskStatus, TaskPriority
from src.schemas.task import TaskCreate, TaskResponse, TaskUpdate, TaskFilter
from src.services.task_service import TaskService
from src.services.audit_service import AuditService
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.post("/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new task.
    
    Args:
        task_data: Task creation data
        db: Database session
        
    Returns:
        Created task
    """
    try:
        task = await TaskService.create_task(db, task_data)
        
        # Log the action
        await AuditService.log_action(
            db=db,
            actor="system",  # TODO: Replace with actual user from auth
            action="create",
            entity_type="task",
            entity_id=task.id,
            after={
                "title": task.title,
                "status": task.status.value,
                "priority": task.priority.value,
                "project_id": task.project_id,
            },
        )
        
        logger.info("task_created", task_id=task.id, title=task.title)
        return task
    except Exception as e:
        logger.error("task_creation_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create task",
        )


@router.get("/", response_model=list[TaskResponse])
async def get_tasks(
    project_id: int | None = Query(None, description="Filter by project ID"),
    status_filter: TaskStatus | None = Query(None, alias="status", description="Filter by task status"),
    assignee_id: int | None = Query(None, description="Filter by assignee ID"),
    priority: TaskPriority | None = Query(None, description="Filter by priority"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a list of tasks with optional filters.
    
    Args:
        project_id: Filter by project ID
        status_filter: Filter by task status
        assignee_id: Filter by assignee ID
        priority: Filter by priority
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        List of tasks
    """
    try:
        filters = TaskFilter(
            project_id=project_id,
            status=status_filter,
            assignee_id=assignee_id,
            priority=priority,
        )
        tasks = await TaskService.get_tasks(db, filters=filters, skip=skip, limit=limit)
        logger.info("tasks_retrieved", count=len(tasks), filters=filters.model_dump(exclude_none=True))
        return tasks
    except Exception as e:
        logger.error("tasks_retrieval_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve tasks",
        )


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a task by ID.
    
    Args:
        task_id: Task ID
        db: Database session
        
    Returns:
        Task details
    """
    task = await TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )
    return task


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_data: TaskUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update a task.
    
    Args:
        task_id: Task ID
        task_data: Task update data
        db: Database session
        
    Returns:
        Updated task
    """
    # Get the task before update for audit log
    old_task = await TaskService.get_task(db, task_id)
    if not old_task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )
    
    before_data = {
        "title": old_task.title,
        "status": old_task.status.value,
        "priority": old_task.priority.value,
        "assignee_id": old_task.assignee_id,
    }
    
    # Update the task
    task = await TaskService.update_task(db, task_id, task_data)
    
    after_data = {
        "title": task.title,
        "status": task.status.value,
        "priority": task.priority.value,
        "assignee_id": task.assignee_id,
    }
    
    # Log the action
    await AuditService.log_action(
        db=db,
        actor="system",  # TODO: Replace with actual user from auth
        action="update",
        entity_type="task",
        entity_id=task.id,
        before=before_data,
        after=after_data,
    )
    
    logger.info("task_updated", task_id=task_id)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a task.
    
    Args:
        task_id: Task ID
        db: Database session
    """
    # Get the task before deletion for audit log
    task = await TaskService.get_task(db, task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found",
        )
    
    before_data = {
        "title": task.title,
        "status": task.status.value,
        "project_id": task.project_id,
    }
    
    # Delete the task
    deleted = await TaskService.delete_task(db, task_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete task",
        )
    
    # Log the action
    await AuditService.log_action(
        db=db,
        actor="system",  # TODO: Replace with actual user from auth
        action="delete",
        entity_type="task",
        entity_id=task_id,
        before=before_data,
    )
    
    logger.info("task_deleted", task_id=task_id)


@router.post("/{task_id}/dependencies/{depends_on_task_id}", response_model=TaskResponse)
async def add_task_dependency(
    task_id: int,
    depends_on_task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Add a dependency between tasks.
    
    Args:
        task_id: Task ID
        depends_on_task_id: ID of the task this task depends on
        db: Database session
        
    Returns:
        Updated task
    """
    if task_id == depends_on_task_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A task cannot depend on itself",
        )
    
    task = await TaskService.add_dependency(db, task_id, depends_on_task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both tasks not found",
        )
    
    logger.info("task_dependency_added", task_id=task_id, depends_on=depends_on_task_id)
    return task


@router.delete("/{task_id}/dependencies/{depends_on_task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_task_dependency(
    task_id: int,
    depends_on_task_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Remove a dependency between tasks.
    
    Args:
        task_id: Task ID
        depends_on_task_id: ID of the task this task depends on
        db: Database session
    """
    task = await TaskService.remove_dependency(db, task_id, depends_on_task_id)
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or both tasks not found",
        )
    
    logger.info("task_dependency_removed", task_id=task_id, depends_on=depends_on_task_id)


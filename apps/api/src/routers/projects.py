"""Project API endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.database import get_db
from src.schemas.project import ProjectCreate, ProjectResponse, ProjectUpdate
from src.services.project_service import ProjectService
from src.services.audit_service import AuditService
from src.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new project.
    
    Args:
        project_data: Project creation data
        db: Database session
        
    Returns:
        Created project
    """
    try:
        project = await ProjectService.create_project(db, project_data)
        
        # Log the action
        await AuditService.log_action(
            db=db,
            actor="system",  # TODO: Replace with actual user from auth
            action="create",
            entity_type="project",
            entity_id=project.id,
            after={"name": project.name, "description": project.description},
        )
        
        logger.info("project_created", project_id=project.id, name=project.name)
        return project
    except Exception as e:
        logger.error("project_creation_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create project",
        )


@router.get("/", response_model=list[ProjectResponse])
async def get_projects(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a list of projects.
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        List of projects
    """
    try:
        projects = await ProjectService.get_projects(db, skip=skip, limit=limit)
        logger.info("projects_retrieved", count=len(projects))
        return projects
    except Exception as e:
        logger.error("projects_retrieval_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve projects",
        )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a project by ID.
    
    Args:
        project_id: Project ID
        db: Database session
        
    Returns:
        Project details
    """
    project = await ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found",
        )
    return project


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update a project.
    
    Args:
        project_id: Project ID
        project_data: Project update data
        db: Database session
        
    Returns:
        Updated project
    """
    # Get the project before update for audit log
    old_project = await ProjectService.get_project(db, project_id)
    if not old_project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found",
        )
    
    before_data = {"name": old_project.name, "description": old_project.description}
    
    # Update the project
    project = await ProjectService.update_project(db, project_id, project_data)
    
    after_data = {"name": project.name, "description": project.description}
    
    # Log the action
    await AuditService.log_action(
        db=db,
        actor="system",  # TODO: Replace with actual user from auth
        action="update",
        entity_type="project",
        entity_id=project.id,
        before=before_data,
        after=after_data,
    )
    
    logger.info("project_updated", project_id=project_id)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a project.
    
    Args:
        project_id: Project ID
        db: Database session
    """
    # Get the project before deletion for audit log
    project = await ProjectService.get_project(db, project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with id {project_id} not found",
        )
    
    before_data = {"name": project.name, "description": project.description}
    
    # Delete the project
    deleted = await ProjectService.delete_project(db, project_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete project",
        )
    
    # Log the action
    await AuditService.log_action(
        db=db,
        actor="system",  # TODO: Replace with actual user from auth
        action="delete",
        entity_type="project",
        entity_id=project_id,
        before=before_data,
    )
    
    logger.info("project_deleted", project_id=project_id)


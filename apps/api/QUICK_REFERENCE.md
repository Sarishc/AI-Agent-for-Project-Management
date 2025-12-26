# PM Agent API - Quick Reference

## Database Tables

```
┌──────────────┐
│    users     │
├──────────────┤
│ id           │──┐
│ name         │  │
│ email        │  │
│ created_at   │  │
│ updated_at   │  │
└──────────────┘  │
                  │
                  │ assignee_id
                  │
┌──────────────┐  │     ┌─────────────────┐
│   projects   │  │     │      tasks      │
├──────────────┤  │     ├─────────────────┤
│ id           │──┼────▶│ id              │
│ name         │  │     │ project_id      │
│ description  │  │     │ title           │
│ created_at   │  │     │ description     │
│ updated_at   │  └────▶│ assignee_id     │
└──────────────┘        │ status          │
       │                │ priority        │
       │                │ due_date        │
       │                │ source          │
       │                │ external_id     │
       │                │ created_at      │
       │                │ updated_at      │
       │                └─────────────────┘
       │                        │
       │                        │ (self-referential)
       │                        ▼
       │                ┌─────────────────────┐
       │                │ task_dependencies   │
       │                ├─────────────────────┤
       │                │ task_id             │
       │                │ depends_on_task_id  │
       │                └─────────────────────┘
       │
       │
       ▼
┌──────────────┐        ┌─────────────────┐
│    events    │        │   audit_logs    │
├──────────────┤        ├─────────────────┤
│ id           │        │ id              │
│ project_id   │        │ actor           │
│ type         │        │ action          │
│ payload_json │        │ entity_type     │
│ created_at   │        │ entity_id       │
│ updated_at   │        │ before_json     │
└──────────────┘        │ after_json      │
                        │ created_at      │
                        └─────────────────┘
```

## API Endpoints

### Projects
```
POST   /projects              Create new project
GET    /projects              List all projects
GET    /projects/{id}         Get project details
PUT    /projects/{id}         Update project
DELETE /projects/{id}         Delete project
```

### Tasks
```
POST   /tasks                           Create new task
GET    /tasks?project_id=X&status=Y     List tasks (with filters)
GET    /tasks/{id}                      Get task details
PUT    /tasks/{id}                      Update task
DELETE /tasks/{id}                      Delete task
POST   /tasks/{id}/dependencies/{did}   Add dependency
DELETE /tasks/{id}/dependencies/{did}   Remove dependency
```

### Audit
```
GET /audit                       Get recent audit logs
GET /audit/entity/{type}/{id}    Get entity history
```

## Task Status Flow

```
       ┌─────────────────────────────┐
       │                             │
   ┌───▼──┐    ┌─────────────┐   ┌──▼──────┐
   │ TODO │───▶│ IN_PROGRESS │──▶│  DONE   │
   └──────┘    └──────┬──────┘   └─────────┘
                      │
                      │
                ┌─────▼─────┐
                │  BLOCKED  │
                └───────────┘
                      │
                      │
                ┌─────▼──────┐
                │ IN_REVIEW  │
                └────────────┘
                      │
                      │
                ┌─────▼────────┐
                │  CANCELLED   │
                └──────────────┘
```

## Task Priority Levels

```
┌─────────┐
│ URGENT  │ ▓▓▓▓▓▓▓▓▓▓
├─────────┤
│  HIGH   │ ▓▓▓▓▓▓▓
├─────────┤
│ MEDIUM  │ ▓▓▓▓
├─────────┤
│   LOW   │ ▓
└─────────┘
```

## Example API Calls

### Create a Project
```bash
curl -X POST http://localhost:8000/projects \
  -H "Content-Type: application/json" \
  -d '{"name": "Website Redesign", "description": "Q1 2024"}'
```

### Create a Task
```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": 1,
    "title": "Design homepage",
    "status": "in_progress",
    "priority": "high"
  }'
```

### Query Tasks
```bash
# All tasks for a project
GET /tasks?project_id=1

# High priority tasks
GET /tasks?priority=high

# Tasks assigned to user 5
GET /tasks?assignee_id=5

# Combine filters
GET /tasks?project_id=1&status=in_progress&priority=urgent
```

### Add Task Dependency
```bash
# Make task 2 depend on task 1
curl -X POST http://localhost:8000/tasks/2/dependencies/1
```

### View Audit Trail
```bash
# Recent changes
GET /audit?limit=50

# Last 24 hours
GET /audit?hours=24

# All changes to task 123
GET /audit/entity/task/123
```

## Service Layer Usage

```python
from src.services import ProjectService, TaskService, AuditService
from src.database import get_db

# Create a project
async with get_db() as db:
    project = await ProjectService.create_project(
        db, 
        ProjectCreate(name="My Project")
    )
    
    # Create a task
    task = await TaskService.create_task(
        db,
        TaskCreate(
            project_id=project.id,
            title="First task",
            priority=TaskPriority.HIGH
        )
    )
    
    # Get project tasks
    tasks = await TaskService.get_tasks(
        db,
        filters=TaskFilter(project_id=project.id, status=TaskStatus.TODO)
    )
    
    # Log an action
    await AuditService.log_action(
        db,
        actor="user@example.com",
        action="create",
        entity_type="task",
        entity_id=task.id,
        after={"title": task.title}
    )
```

## Common Query Patterns

### Find Blocked Tasks
```python
tasks = await TaskService.get_tasks(
    db,
    filters=TaskFilter(status=TaskStatus.BLOCKED)
)
```

### Find Overdue Tasks (Custom Query)
```python
from datetime import datetime
from sqlalchemy import select

query = select(Task).where(
    Task.due_date < datetime.utcnow(),
    Task.status != TaskStatus.DONE
)
result = await db.execute(query)
overdue_tasks = list(result.scalars().all())
```

### Get Tasks with Dependencies
```python
task = await TaskService.get_task(db, task_id)
dependencies = task.dependencies  # Tasks this depends on
dependents = task.dependent_tasks  # Tasks that depend on this
```

## Migration Commands

```bash
# Apply all migrations
alembic upgrade head

# Rollback one migration
alembic downgrade -1

# Create new migration
alembic revision --autogenerate -m "description"

# Show current version
alembic current

# Show migration history
alembic history
```

## File Locations

```
apps/api/
├── src/
│   ├── models/          # ORM definitions
│   ├── schemas/         # Request/response validation
│   ├── services/        # Business logic
│   └── routers/         # API endpoints
├── alembic/
│   └── versions/        # Database migrations
├── SCHEMA.md            # Detailed schema docs
├── SETUP_GUIDE.md       # Setup instructions
└── QUICK_REFERENCE.md   # This file
```

## Testing Endpoints

Visit http://localhost:8000/docs for interactive API documentation with built-in request builder.

## Health Check

```bash
curl http://localhost:8000/health
```

Returns database status, version, and environment info.


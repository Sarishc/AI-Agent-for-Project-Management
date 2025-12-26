# Database Schema Documentation

## Overview

This document describes the database schema for the PM Agent API, including all tables, relationships, and usage patterns.

## Tables

### Users

Stores user information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, Index | User ID |
| name | String(255) | NOT NULL | User's full name |
| email | String(255) | NOT NULL, UNIQUE, Index | User's email address |
| created_at | DateTime(TZ) | NOT NULL, Default: now() | Record creation timestamp |
| updated_at | DateTime(TZ) | NOT NULL, Default: now() | Record update timestamp |

**Relationships:**
- One-to-many with Tasks (as assignee)

### Projects

Stores project information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, Index | Project ID |
| name | String(255) | NOT NULL | Project name |
| description | Text | NULL | Project description |
| created_at | DateTime(TZ) | NOT NULL, Default: now() | Record creation timestamp |
| updated_at | DateTime(TZ) | NOT NULL, Default: now() | Record update timestamp |

**Relationships:**
- One-to-many with Tasks
- One-to-many with Events

### Tasks

Stores task/work item information.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, Index | Task ID |
| project_id | Integer | FK(projects.id), NOT NULL, Index | Associated project |
| title | String(500) | NOT NULL | Task title |
| description | Text | NULL | Task description |
| status | Enum(String(50)) | NOT NULL, Index, Default: 'todo' | Task status |
| priority | Enum(String(50)) | NOT NULL, Index, Default: 'medium' | Task priority |
| assignee_id | Integer | FK(users.id), NULL, Index | Assigned user |
| due_date | DateTime(TZ) | NULL | Task due date |
| source | String(100) | NULL | Source system (e.g., "jira", "github") |
| external_id | String(255) | NULL, Index | ID from external system |
| created_at | DateTime(TZ) | NOT NULL, Default: now() | Record creation timestamp |
| updated_at | DateTime(TZ) | NOT NULL, Default: now() | Record update timestamp |

**Status Values:**
- `todo` - Not started
- `in_progress` - Currently being worked on
- `blocked` - Blocked by dependencies or issues
- `in_review` - Under review
- `done` - Completed
- `cancelled` - Cancelled/Won't do

**Priority Values:**
- `low` - Low priority
- `medium` - Medium priority (default)
- `high` - High priority
- `urgent` - Urgent priority

**Relationships:**
- Many-to-one with Projects
- Many-to-one with Users (assignee)
- Many-to-many with Tasks (dependencies, self-referential)

### Task Dependencies

Association table for task dependencies (many-to-many self-referential).

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| task_id | Integer | FK(tasks.id), PK | Task that has dependencies |
| depends_on_task_id | Integer | FK(tasks.id), PK | Task that is depended upon |

**On Delete:** CASCADE

### Events

Stores raw ingested events from external systems.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, Index | Event ID |
| project_id | Integer | FK(projects.id), NULL, Index | Associated project (if any) |
| type | String(100) | NOT NULL, Index | Event type (e.g., "task.created") |
| payload_json | Text | NOT NULL | JSON string of event data |
| created_at | DateTime(TZ) | NOT NULL, Default: now() | Event timestamp |
| updated_at | DateTime(TZ) | NOT NULL, Default: now() | Record update timestamp |

**Relationships:**
- Many-to-one with Projects

**Event Type Examples:**
- `task.created`
- `task.updated`
- `task.deleted`
- `webhook.received`
- `integration.sync`

### Audit Logs

Stores audit trail of all changes.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | Integer | PK, Index | Log entry ID |
| actor | String(255) | NOT NULL | User email or system identifier |
| action | String(100) | NOT NULL, Index | Action performed |
| entity_type | String(100) | NOT NULL, Index | Type of entity changed |
| entity_id | Integer | NOT NULL, Index | ID of entity changed |
| before_json | Text | NULL | JSON string of state before change |
| after_json | Text | NULL | JSON string of state after change |
| created_at | DateTime(TZ) | NOT NULL, Index, Default: now() | Action timestamp |

**Action Values:**
- `create` - Entity created
- `update` - Entity updated
- `delete` - Entity deleted

**Entity Type Values:**
- `user`
- `project`
- `task`
- `event`

## API Endpoints

### Projects

- `POST /projects` - Create a new project
- `GET /projects` - List all projects (paginated)
- `GET /projects/{project_id}` - Get a specific project
- `PUT /projects/{project_id}` - Update a project
- `DELETE /projects/{project_id}` - Delete a project

### Tasks

- `POST /tasks` - Create a new task
- `GET /tasks` - List tasks with filters (project_id, status, assignee_id, priority)
- `GET /tasks/{task_id}` - Get a specific task
- `PUT /tasks/{task_id}` - Update a task
- `DELETE /tasks/{task_id}` - Delete a task
- `POST /tasks/{task_id}/dependencies/{depends_on_task_id}` - Add task dependency
- `DELETE /tasks/{task_id}/dependencies/{depends_on_task_id}` - Remove task dependency

**Query Parameters for GET /tasks:**
- `project_id` (int) - Filter by project
- `status` (enum) - Filter by status
- `assignee_id` (int) - Filter by assignee
- `priority` (enum) - Filter by priority
- `skip` (int) - Pagination offset
- `limit` (int) - Pagination limit (max 1000)

### Audit Logs

- `GET /audit` - Get recent audit logs with filters
- `GET /audit/entity/{entity_type}/{entity_id}` - Get complete history for an entity

**Query Parameters for GET /audit:**
- `limit` (int) - Max number of logs (default: 100, max: 1000)
- `entity_type` (string) - Filter by entity type
- `entity_id` (int) - Filter by entity ID
- `actor` (string) - Filter by actor
- `hours` (int) - Filter logs from last N hours

## Example Usage

### Creating a Project with Tasks

```python
# 1. Create a project
POST /projects
{
  "name": "New Website",
  "description": "Redesign company website"
}
# Response: { "id": 1, "name": "New Website", ... }

# 2. Create tasks
POST /tasks
{
  "project_id": 1,
  "title": "Design mockups",
  "priority": "high",
  "status": "in_progress"
}

POST /tasks
{
  "project_id": 1,
  "title": "Implement frontend",
  "priority": "medium",
  "status": "todo"
}

# 3. Add task dependencies
POST /tasks/2/dependencies/1
# Task 2 now depends on Task 1
```

### Querying Tasks

```python
# Get all tasks for a project
GET /tasks?project_id=1

# Get all high-priority tasks
GET /tasks?priority=high

# Get all tasks assigned to a user
GET /tasks?assignee_id=5

# Get all in-progress tasks for a project
GET /tasks?project_id=1&status=in_progress

# Combine filters
GET /tasks?project_id=1&status=todo&priority=urgent
```

### Viewing Audit History

```python
# Get recent actions (last 100)
GET /audit

# Get actions from last 24 hours
GET /audit?hours=24

# Get all changes to a specific task
GET /audit/entity/task/123

# Get all actions by a specific user
GET /audit?actor=user@example.com
```

## Service Layer

Each entity has a dedicated service class:

- `UserService` - User CRUD operations
- `ProjectService` - Project CRUD operations
- `TaskService` - Task CRUD operations + dependency management
- `AuditService` - Audit logging and history retrieval

Services provide:
- Type-safe operations with Pydantic schemas
- Async/await support
- Automatic audit logging for changes
- Structured logging for observability

## Schema Evolution

To create a new migration:

```bash
# After modifying models, generate a migration
alembic revision --autogenerate -m "description of changes"

# Review the generated migration in alembic/versions/

# Apply the migration
alembic upgrade head

# Rollback if needed
alembic downgrade -1
```

## Indexes

The following indexes are created for performance:

- Users: `email` (unique), `id`
- Projects: `id`
- Tasks: `id`, `project_id`, `status`, `priority`, `assignee_id`, `external_id`
- Events: `id`, `project_id`, `type`
- Audit Logs: `id`, `action`, `entity_type`, `entity_id`, `created_at`

## Foreign Key Constraints

All foreign keys have appropriate ON DELETE behaviors:

- `tasks.project_id` → CASCADE (delete tasks when project deleted)
- `tasks.assignee_id` → SET NULL (keep task when user deleted)
- `events.project_id` → SET NULL (keep event when project deleted)
- `task_dependencies` → CASCADE (delete dependencies when tasks deleted)

## Best Practices

1. **Always use services** - Don't access models directly from routers
2. **Audit important changes** - Use `AuditService.log_action()` for creates/updates/deletes
3. **Use filters effectively** - Combine multiple filters for precise queries
4. **Paginate results** - Always use `skip` and `limit` for large datasets
5. **Handle dependencies carefully** - Check for circular dependencies before adding
6. **Use appropriate status transitions** - Implement business logic for status changes
7. **Store external IDs** - Use `source` and `external_id` for integration tracking


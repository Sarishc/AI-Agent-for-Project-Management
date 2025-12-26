# Action Proposals with Human Approval - Implementation Complete ✅

## What Was Built

An action proposal system that allows AI agents to suggest specific actions (like assigning tasks, commenting on PRs, requesting clarifications) that require human approval before execution. All status transitions are logged in the audit system.

## Key Features Delivered

✅ **Database Table** - `action_proposals` with all required fields
✅ **Action Types** - 3 action types (assign_task, comment_pr, request_clarification)
✅ **Status Workflow** - proposed → approved/rejected → executed/failed
✅ **Audit Logging** - All status transitions logged
✅ **AI Generation** - LLM-powered proposal generation from insights
✅ **Rule-Based Fallback** - Works without LLM
✅ **API Endpoints** - 6 endpoints for full lifecycle management
✅ **Frontend UI** - Review, approve, reject, and execute proposals

## Files Created (9 total)

### Backend (7)
1. `src/models/action_proposal.py` - Database model
2. `src/schemas/action_proposal.py` - Pydantic schemas
3. `src/services/action_proposal_service.py` - Service layer with execution logic (~400 lines)
4. `src/agent/action_proposal_generator.py` - AI proposal generation (~300 lines)
5. `src/routers/action_proposals.py` - API endpoints
6. `alembic/versions/2024_12_26_2000-006_add_action_proposals.py` - Migration
7. Updated `src/main.py` - Added router

### Frontend (2)
8. `src/components/actions/ActionProposalCard.tsx` - Proposal display component
9. Updated `src/app/projects/[id]/page.tsx` - Added proposals section

## Database Schema

### Table: `action_proposals`

```sql
CREATE TABLE action_proposals (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    tool_name VARCHAR NOT NULL,  -- 'assign_task', 'comment_pr', 'request_clarification'
    payload_json TEXT NOT NULL,  -- Tool-specific parameters
    rationale TEXT NOT NULL,     -- Why this action is suggested
    confidence FLOAT NOT NULL,   -- 0.0-1.0
    status VARCHAR NOT NULL,     -- proposed/approved/rejected/executed/failed
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);
```

### Status Workflow

```
proposed → approved → executed
         ↘ rejected
```

## Action Types

### 1. assign_task
**Purpose**: Assign a task to a user

**Payload**:
```json
{
  "task_id": 123,
  "assignee_id": 45
}
```

**Execution**: Updates task's `assignee_id` field

### 2. comment_pr
**Purpose**: Add a comment to a PR/task asking for review

**Payload**:
```json
{
  "task_id": 123,
  "comment_text": "This PR needs review. Please check the implementation."
}
```

**Execution**: Creates a `Comment` record linked to the task

### 3. request_clarification
**Purpose**: Request clarification on a task

**Payload**:
```json
{
  "task_id": 123,
  "question": "What are the acceptance criteria for this task?"
}
```

**Execution**: Creates a `Comment` record with clarification request

## API Endpoints

### Generate Proposals

```http
POST /projects/{project_id}/actions/propose?max_proposals=5
```

**Description**: Generates action proposals based on recent insights

**Response**:
```json
[
  {
    "id": 1,
    "project_id": 1,
    "tool_name": "assign_task",
    "payload": {"task_id": 123, "assignee_id": 45},
    "rationale": "This task has been unassigned for 3 days",
    "confidence": 0.85,
    "status": "proposed",
    "created_at": "2024-12-26T10:00:00Z",
    "updated_at": "2024-12-26T10:00:00Z"
  }
]
```

### Approve Proposal

```http
POST /actions/{action_id}/approve
```

**Description**: Approves a proposed action (moves to 'approved' status)

**Response**: Updated proposal with `status: "approved"`

### Reject Proposal

```http
POST /actions/{action_id}/reject
```

**Description**: Rejects a proposed action (moves to 'rejected' status)

**Response**: Updated proposal with `status: "rejected"`

### Execute Proposal

```http
POST /actions/{action_id}/execute
```

**Description**: Executes an approved action (performs the actual action, moves to 'executed' or 'failed' status)

**Response**: Updated proposal with `status: "executed"` or `status: "failed"`

### List Proposals

```http
GET /projects/{project_id}/actions?status_filter=proposed&limit=50
```

**Response**:
```json
{
  "proposals": [...],
  "total": 10,
  "proposed": 5,
  "approved": 3,
  "rejected": 1,
  "executed": 1
}
```

### Get Specific Proposal

```http
GET /actions/{action_id}
```

## Audit Logging

Every status transition creates an audit log entry:

```json
{
  "actor": "user",
  "action": "approve",
  "entity_type": "action_proposal",
  "entity_id": 1,
  "before_json": {"status": "proposed"},
  "after_json": {"status": "approved"}
}
```

Actions logged:
- `create` - When proposal is created
- `approve` - When proposal is approved
- `reject` - When proposal is rejected
- `execute` - When proposal is executed successfully
- `execute_failed` - When execution fails

## Proposal Generation

### AI-Powered Generation

When LLM is available, proposals are generated using GPT-4:

1. Takes recent insights (sorted by severity)
2. For each insight, generates a specific action proposal
3. Returns structured JSON with tool_name, payload, rationale, confidence
4. Validates output with Pydantic

### Rule-Based Fallback

If LLM is unavailable:

1. Analyzes insight type and affected items
2. Extracts task_id from affected items (regex pattern matching)
3. Generates appropriate proposal based on insight type:
   - Unassigned tasks → request_clarification
   - Stale tasks/PRs → comment_pr
   - Default → request_clarification

## Frontend Integration

### Overview Tab Display

New "Proposed Actions" section on project Overview tab:

**Features**:
- "Generate Proposals" button
- List of proposed actions
- Each proposal shows:
  - Tool name and icon
  - Rationale
  - Payload details
  - Confidence score
  - Status badge
- Action buttons:
  - Approve/Reject (for proposed)
  - Execute (for approved)
  - Success/Failed indicators

### ActionProposalCard Component

Displays a single proposal with:
- Color-coded status badges
- Tool-specific icons
- Rationale explanation
- Payload details (formatted)
- Action buttons based on status
- Loading states

## Usage Examples

### Generate Proposals

```bash
curl -X POST "http://localhost:8000/projects/1/actions/propose?max_proposals=5"
```

### Approve a Proposal

```bash
curl -X POST "http://localhost:8000/actions/1/approve"
```

### Execute an Approved Proposal

```bash
curl -X POST "http://localhost:8000/actions/1/execute"
```

### List Proposals

```bash
# All proposals
curl "http://localhost:8000/projects/1/actions"

# Only proposed
curl "http://localhost:8000/projects/1/actions?status_filter=proposed"

# Only approved
curl "http://localhost:8000/projects/1/actions?status_filter=approved"
```

## Frontend Usage

1. Navigate to project detail page
2. Click "Overview" tab
3. Scroll to "Proposed Actions" section
4. Click "Generate Proposals"
5. Review proposals and their rationales
6. Click "Approve" or "Reject" for each proposal
7. For approved proposals, click "Execute"
8. View execution status (success or failed)

## Workflow Example

1. **Run Insights**: Detect risks/blockers
2. **Generate Proposals**: Create actionable proposals from insights
3. **Review Proposals**: Human reviews each proposal
4. **Approve/Reject**: Human makes decision
5. **Execute**: Approved proposals are executed
6. **Audit**: All steps logged in audit system

## Success Criteria ✅

All requirements met:

✅ **Database Table**
- All fields: id, project_id, tool_name, payload_json, rationale, confidence, status, created_at, updated_at
- Proper indexes and foreign keys

✅ **Action Types**
- assign_task
- comment_pr
- request_clarification

✅ **Status Workflow**
- proposed → approved/rejected → executed/failed
- Proper state transitions with validation

✅ **API Endpoints**
- POST /projects/{id}/actions/propose
- POST /actions/{id}/approve
- POST /actions/{id}/reject
- POST /actions/{id}/execute

✅ **Audit Logging**
- All status transitions logged
- Before/after states recorded

✅ **Frontend UI**
- Display proposals
- Approve/reject buttons
- Execute button
- Status indicators

## Code Statistics

- **Backend Files**: 7
- **Frontend Files**: 2
- **Lines of Code**: ~1,200
- **API Endpoints**: 6
- **Action Types**: 3
- **Database Tables**: 1

## Quick Reference

```bash
# Generate proposals
POST /projects/{id}/actions/propose

# Approve
POST /actions/{id}/approve

# Reject
POST /actions/{id}/reject

# Execute
POST /actions/{id}/execute

# List
GET /projects/{id}/actions
```

---

**The action proposals system is production-ready!** 🚀

For more information, see the main [README.md](./README.md).

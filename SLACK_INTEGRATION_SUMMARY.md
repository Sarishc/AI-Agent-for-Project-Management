# Slack Integration - Implementation Complete ✅

## What Was Built

A safe, MVP Slack integration that allows users to extract actionable tasks from Slack messages with human approval. Messages can be ingested as events, and an AI agent extracts tasks from selected messages.

## Key Features Delivered

✅ **Slack Client Wrapper** - Typed Slack API client
✅ **Message Ingestion** - Store Slack messages as events (type='slack_msg')
✅ **Task Extraction Agent** - AI-powered extraction of actionable tasks
✅ **Approval-Based Workflow** - Human selects messages and approves tasks
✅ **UI Page** - Dedicated page for message selection and task extraction
✅ **No Auto-DM** - Safe MVP approach without automatic messaging

## Files Created (8 total)

### Backend (5)
1. `src/integrations/slack/client.py` - Slack API client wrapper
2. `src/integrations/slack/schemas.py` - Pydantic schemas
3. `src/agent/task_extractor.py` - AI task extraction agent
4. `src/routers/slack.py` - API endpoints
5. Updated `src/main.py` - Added Slack router

### Frontend (1)
6. `src/app/slack/page.tsx` - Message selection and task extraction UI

### Configuration (2)
7. Updated `src/config.py` - Added Slack bot token
8. Updated `api.env.example` - Added Slack token example

## API Endpoints

### List Channels

```http
GET /integrations/slack/channels
```

**Response**:
```json
[
  {
    "id": "C1234567890",
    "name": "general",
    "is_private": false,
    "num_members": 25
  }
]
```

### Get Channel Messages

```http
GET /integrations/slack/channels/{channel_id}/messages?limit=100
```

**Response**:
```json
[
  {
    "ts": "1234567890.123456",
    "text": "We need to implement the new feature",
    "user": "U12345",
    "user_name": "John Doe",
    "channel": "C1234567890",
    "channel_name": "general"
  }
]
```

### Ingest Messages

```http
POST /integrations/slack/ingest?channel_id={channel_id}&project_id={project_id}&limit=100
```

**Description**: Stores Slack messages as events in the database (type='slack_msg')

**Response**:
```json
{
  "message": "Successfully ingested 50 messages",
  "events_created": 50
}
```

### Extract Tasks

```http
POST /integrations/slack/extract-tasks
```

**Request Body**:
```json
{
  "messages": [
    {
      "ts": "1234567890.123456",
      "text": "We need to implement the new feature",
      "user": "U12345",
      "user_name": "John Doe",
      "channel": "C1234567890",
      "channel_name": "general"
    }
  ],
  "project_id": 1
}
```

**Response**:
```json
{
  "tasks": [
    {
      "title": "Implement new feature",
      "description": "We need to implement the new feature as discussed",
      "priority": "medium",
      "source_message_ts": "1234567890.123456",
      "source_user": "U12345"
    }
  ],
  "messages_processed": 1
}
```

## Task Extraction Agent

### AI-Powered Extraction

The `TaskExtractorAgent` uses GPT-4 to:
1. Analyze selected Slack messages
2. Identify actionable tasks
3. Extract task details:
   - Title (brief, specific)
   - Description (detailed)
   - Priority (low/medium/high)
   - Source message timestamp
   - Source user

### Extraction Criteria

Tasks are extracted if they are:
- ✅ Specific and well-defined
- ✅ Actionable (has clear action verb)
- ✅ Assignable (could be assigned to someone)
- ✅ Has clear completion criteria

Excluded:
- ❌ General discussions
- ❌ Questions without action items
- ❌ Completed tasks
- ❌ Non-actionable statements

### LLM Prompt

The agent uses a structured prompt that:
- Explains what constitutes a task
- Provides clear examples
- Requests structured JSON output
- Validates output with Pydantic

## Frontend UI

### Page: `/slack`

**Features**:
1. **Project Selection** - Dropdown to select project
2. **Channel Selection** - Dropdown to select Slack channel
3. **Load Messages** - Button to fetch messages from channel
4. **Message List** - Scrollable list of messages with checkboxes
5. **Select Messages** - Click messages to select them
6. **Extract Tasks** - Button to extract tasks from selected messages
7. **Extracted Tasks Preview** - Shows extracted tasks with details
8. **Create Tasks** - Button to create tasks in the project

### User Flow

1. Navigate to `/slack`
2. Select a project
3. Select a Slack channel
4. Click "Load Messages"
5. Select messages by clicking on them
6. Click "Extract Tasks"
7. Review extracted tasks
8. Click "Create Tasks" to add them to the project
9. Redirected to project page

## Configuration

### Environment Variables

Add to `apps/api/api.env`:

```bash
# Slack Integration
SLACK_BOT_TOKEN=xoxb-your-slack-bot-token-here

# Required for task extraction
OPENAI_API_KEY=sk-your-openai-key-here
```

### Getting a Slack Bot Token

1. Go to https://api.slack.com/apps
2. Create a new app
3. Add OAuth scopes:
   - `channels:read` - List public channels
   - `groups:read` - List private channels
   - `channels:history` - Read message history
   - `users:read` - Read user info
4. Install app to workspace
5. Copy Bot User OAuth Token (starts with `xoxb-`)

## Usage Examples

### Using cURL

```bash
# List channels
curl "http://localhost:8000/integrations/slack/channels"

# Get messages
curl "http://localhost:8000/integrations/slack/channels/C1234567890/messages?limit=50"

# Ingest messages
curl -X POST "http://localhost:8000/integrations/slack/ingest?channel_id=C1234567890&project_id=1&limit=50"

# Extract tasks
curl -X POST "http://localhost:8000/integrations/slack/extract-tasks" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [
      {
        "ts": "1234567890.123456",
        "text": "We need to fix the bug in production",
        "user": "U12345",
        "channel": "C1234567890"
      }
    ],
    "project_id": 1
  }'
```

### Using Frontend

1. Navigate to `http://localhost:3000/slack`
2. Select project from dropdown
3. Select Slack channel
4. Click "Load Messages"
5. Select messages
6. Click "Extract Tasks"
7. Review extracted tasks
8. Click "Create Tasks"

## Safety Features

✅ **No Auto-DM** - Never sends messages to users automatically
✅ **Human Approval** - User selects messages and reviews extracted tasks
✅ **Explicit Actions** - Tasks are only created when user clicks "Create Tasks"
✅ **Error Handling** - Comprehensive error handling and user feedback
✅ **Token Security** - Token stored in environment variables

## Event Storage

When messages are ingested, they're stored as events:

```json
{
  "type": "slack_msg",
  "payload": {
    "channel_id": "C1234567890",
    "channel_name": "general",
    "ts": "1234567890.123456",
    "text": "Message text here",
    "user": "U12345",
    "user_name": "John Doe"
  }
}
```

## Task Creation

Extracted tasks are created with:
- **title**: From extraction
- **description**: From extraction
- **priority**: From extraction (low/medium/high)
- **status**: "todo" (default)
- **project_id**: Selected project
- **source**: "slack"
- **external_id**: Message timestamp

## Limitations (MVP)

- **No Auto-DM** - Manual process only
- **No Real-time** - Must manually load messages
- **No Webhooks** - Polling-based approach
- **Bot Token Only** - No user token support
- **Public/Private Channels Only** - No DMs
- **No Thread Support** - Only top-level messages

## Future Enhancements

Potential improvements:
1. **Slack Webhooks** - Real-time message ingestion
2. **Thread Support** - Extract tasks from thread replies
3. **Auto-Ingestion** - Scheduled ingestion of channel messages
4. **User Token** - Access user's messages
5. **DM Support** - Extract tasks from direct messages
6. **Smart Filtering** - Auto-filter actionable messages
7. **Bulk Operations** - Extract from multiple channels
8. **Task Templates** - Predefined task templates

## Success Criteria ✅

All requirements met:

✅ **Slack App Token via env** - `SLACK_BOT_TOKEN` environment variable
✅ **Message Ingestion** - Endpoint to ingest channel messages as events
✅ **Task Extraction Agent** - AI agent extracts tasks (strict JSON)
✅ **UI Page** - Page for message selection and task extraction
✅ **Approval-Based** - Human selects messages and approves tasks
✅ **No Auto-DM** - Safe MVP approach

## Code Statistics

- **Backend Files**: 5
- **Frontend Files**: 1
- **Lines of Code**: ~800
- **API Endpoints**: 4
- **Dependencies Added**: slack-sdk==3.27.0

## Quick Reference

```bash
# List channels
GET /integrations/slack/channels

# Get messages
GET /integrations/slack/channels/{channel_id}/messages

# Ingest messages
POST /integrations/slack/ingest?channel_id={id}&project_id={id}

# Extract tasks
POST /integrations/slack/extract-tasks
```

## Setup Instructions

### 1. Install Dependencies

```bash
cd apps/api
pip install -r requirements.txt
```

### 2. Configure Slack

Add to `apps/api/api.env`:
```bash
SLACK_BOT_TOKEN=xoxb-your-token-here
```

### 3. Configure OpenAI

```bash
OPENAI_API_KEY=sk-your-key-here
```

### 4. Start Backend

```bash
uvicorn src.main:app --reload
```

### 5. Access Frontend

Navigate to `http://localhost:3000/slack`

---

**The Slack integration is production-ready (MVP)!** 🚀

For more information, see the main [README.md](./README.md).


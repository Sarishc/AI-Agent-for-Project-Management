# AI Agent for Project Status Reports

## Overview

The PM Agent includes an AI-powered module that generates intelligent project status reports by analyzing tasks, events, and project activity. The agent uses Large Language Models (LLMs) to provide insightful summaries, identify blockers, assess risks, and recommend next steps.

## Features

- **Intelligent Analysis**: Uses GPT-4 or other LLMs to analyze project data and generate human-readable insights
- **Structured Output**: Returns strictly validated JSON with predefined sections
- **Automatic Validation**: Validates LLM output against Pydantic schemas with automatic retry on failure
- **Flexible Time Windows**: Generate reports for any time period (1-90 days)
- **Historical Reports**: All generated reports are stored in the database for future reference
- **Provider Abstraction**: Pluggable LLM provider interface (currently supports OpenAI)

## Report Structure

Each generated report includes:

- **highlights**: Key achievements and notable progress during the period
- **completed**: Specific tasks that were completed
- **in_progress**: Tasks currently being worked on
- **blockers**: Current impediments and blockers
- **risks**: Identified risks or concerns
- **next_steps**: Recommended actions and priorities
- **questions**: Open questions or clarifications needed

## Configuration

### Environment Variables

Add these to your `api.env` file:

```bash
# AI/LLM Configuration
OPENAI_API_KEY=sk-your-openai-api-key-here
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0.7
LLM_PROVIDER=openai
```

### Configuration Options

- `OPENAI_API_KEY`: Your OpenAI API key (required)
- `OPENAI_MODEL`: Model to use (default: `gpt-4`, also supports `gpt-3.5-turbo`)
- `OPENAI_TEMPERATURE`: Sampling temperature 0.0-1.0 (default: `0.7`)
- `LLM_PROVIDER`: LLM provider name (default: `openai`)

## API Endpoints

### Generate a New Report

```http
POST /projects/{project_id}/reports?days=7
```

**Query Parameters:**
- `days` (optional): Number of days to include in the report (1-90, default: 7)

**Response:**
```json
{
  "id": 1,
  "project_id": 1,
  "period_start": "2024-12-19T00:00:00Z",
  "period_end": "2024-12-26T00:00:00Z",
  "report": {
    "highlights": [
      "Successfully merged 15 pull requests",
      "Completed authentication module ahead of schedule"
    ],
    "completed": [
      "User login flow with OAuth",
      "Database schema migration",
      "API documentation"
    ],
    "in_progress": [
      "Payment integration (80% complete)",
      "Email notification system (in review)"
    ],
    "blockers": [
      "Waiting on third-party API access approval",
      "Database performance issues on staging"
    ],
    "risks": [
      "Timeline may slip if DB performance not resolved by EOW"
    ],
    "next_steps": [
      "Complete payment integration testing",
      "Deploy authentication module to production"
    ],
    "questions": [
      "Should we proceed with Option A or B for caching strategy?"
    ]
  },
  "created_at": "2024-12-26T10:00:00Z"
}
```

### Get Latest Report

```http
GET /projects/{project_id}/reports/latest
```

Returns the most recently generated report for a project.

### List All Reports

```http
GET /projects/{project_id}/reports?skip=0&limit=10
```

**Query Parameters:**
- `skip` (optional): Number of records to skip (default: 0)
- `limit` (optional): Maximum records to return (1-100, default: 10)

**Response:**
```json
[
  {
    "id": 1,
    "project_id": 1,
    "period_start": "2024-12-19T00:00:00Z",
    "period_end": "2024-12-26T00:00:00Z",
    "created_at": "2024-12-26T10:00:00Z"
  }
]
```

### Get Specific Report

```http
GET /projects/{project_id}/reports/{report_id}
```

Returns a specific report by its ID.

## Usage Examples

### Using cURL

```bash
# Generate a 7-day report
curl -X POST "http://localhost:8000/projects/1/reports?days=7" \
  -H "Content-Type: application/json"

# Get the latest report
curl "http://localhost:8000/projects/1/reports/latest"

# List all reports
curl "http://localhost:8000/projects/1/reports?skip=0&limit=10"

# Get a specific report
curl "http://localhost:8000/projects/1/reports/5"
```

### Using Python

```python
import httpx

# Generate a report
async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8000/projects/1/reports",
        params={"days": 14}
    )
    report = response.json()
    print(f"Generated report {report['id']}")
    print(f"Highlights: {report['report']['highlights']}")
```

### Using the Frontend (Next.js)

```typescript
import { apiClient } from '@/lib/api-client';

// Generate a report
async function generateReport(projectId: number, days: number = 7) {
  const response = await apiClient.post(
    `/projects/${projectId}/reports?days=${days}`
  );
  return response.data;
}

// Get latest report
async function getLatestReport(projectId: number) {
  const response = await apiClient.get(
    `/projects/${projectId}/reports/latest`
  );
  return response.data;
}
```

## Architecture

### Component Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     API Layer (FastAPI)                      │
│  /projects/{id}/reports  (POST, GET, GET /latest)          │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                    ReportAgent                               │
│  - Fetches project data (tasks, events)                    │
│  - Prepares context for LLM                                 │
│  - Orchestrates report generation                           │
│  - Validates output and retries on failure                  │
│  - Stores report in database                                │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                  LLM Provider Interface                      │
│  - Abstract base class for LLM providers                    │
│  - generate_structured_output()                             │
│  - fix_json()                                               │
└────────────────────┬────────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────────┐
│                   OpenAI Provider                            │
│  - Implements LLM provider interface                        │
│  - Calls OpenAI API with structured prompts                 │
│  - Forces JSON mode for reliable output                     │
│  - Handles API errors and retries                           │
└─────────────────────────────────────────────────────────────┘
```

### Database Schema

```sql
CREATE TABLE reports (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    period_start TIMESTAMP WITH TIME ZONE NOT NULL,
    period_end TIMESTAMP WITH TIME ZONE NOT NULL,
    report_json TEXT NOT NULL,  -- Structured JSON report
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW() NOT NULL
);

CREATE INDEX idx_reports_project_id ON reports(project_id);
CREATE INDEX idx_reports_created_at ON reports(created_at);
```

### Key Modules

1. **`src/models/report.py`**: SQLAlchemy model for storing reports
2. **`src/schemas/report.py`**: Pydantic schemas for request/response validation
3. **`src/agent/llm_provider.py`**: LLM provider interface and implementations
4. **`src/agent/report_agent.py`**: Core agent logic for report generation
5. **`src/services/report_service.py`**: CRUD operations for reports
6. **`src/routers/reports.py`**: FastAPI endpoints for reports

## How It Works

### Report Generation Flow

1. **Data Collection**:
   - Fetch all tasks updated within the specified time window
   - Fetch recent events (up to 100) within the time window
   - Retrieve project details

2. **Context Preparation**:
   - Group tasks by status (completed, in-progress, blocked, todo)
   - Format task details (title, description, assignee, priority)
   - Include event information with timestamps
   - Create a structured context string for the LLM

3. **LLM Generation**:
   - Send context to LLM with detailed system prompt
   - Instruct LLM to generate strictly formatted JSON
   - Use OpenAI's JSON mode to ensure valid output

4. **Validation & Retry**:
   - Parse LLM output as JSON
   - Validate against `ReportContent` Pydantic schema
   - If validation fails, send a "fix JSON" prompt to LLM
   - Retry once with corrected output

5. **Storage**:
   - Store validated report in the database
   - Link to project and record time period
   - Return complete report to API caller

### Prompt Engineering

The agent uses carefully crafted prompts to ensure high-quality output:

**System Prompt**:
```
You are an expert project manager and technical analyst.
Your job is to analyze project data and generate insightful status reports.

Focus on:
- Concrete achievements and completed work
- Current work in progress with context
- Actual blockers and impediments (not generic)
- Real risks based on the data provided
- Actionable next steps
- Relevant questions for stakeholders

Be specific and data-driven. Avoid generic statements.
```

**User Prompt** (includes formatted project data):
```
Based on the following project data, generate a comprehensive status report.

PROJECT: My Project
REPORTING PERIOD: 2024-12-19 to 2024-12-26

=== TASK SUMMARY ===
Total tasks updated: 25
Completed: 8
In Progress: 10
Blocked: 2
To Do: 5

=== COMPLETED TASKS ===
[... formatted task details ...]

=== IN-PROGRESS TASKS ===
[... formatted task details ...]

=== BLOCKED TASKS ===
[... formatted task details ...]

=== RECENT EVENTS ===
[... formatted event details ...]

Generate a status report that includes:
1. highlights: Key achievements and notable progress (3-5 items)
2. completed: Specific completed tasks (up to 10 items)
3. in_progress: Tasks currently being worked on (up to 10 items)
4. blockers: Current impediments and blockers (if any)
5. risks: Identified risks or concerns (if any)
6. next_steps: Recommended actions and priorities (3-7 items)
7. questions: Open questions or clarifications needed (if any)
```

## Error Handling

The agent includes comprehensive error handling:

### Validation Failures

If the LLM returns invalid JSON:
1. Log the validation error
2. Extract the error message
3. Send a "fix JSON" prompt to the LLM with the error details
4. Retry validation once
5. If still invalid, raise `ReportGenerationError`

### API Failures

If the LLM API call fails:
- Log the error with full context
- Raise `ReportGenerationError` with descriptive message
- Return HTTP 500 with error details

### Missing Configuration

If OpenAI API key is not configured:
- Return HTTP 503 Service Unavailable
- Include helpful error message about configuration

## Best Practices

### For Optimal Report Quality

1. **Maintain Rich Data**: The more detailed your tasks and events, the better the reports
2. **Use Descriptive Titles**: Clear task titles help the AI understand context
3. **Add Task Descriptions**: Include context in task descriptions
4. **Regular Updates**: Update task statuses and add events regularly
5. **Consistent Time Windows**: Use consistent reporting periods (e.g., weekly)

### For Cost Management

1. **Limit Frequency**: Don't generate reports too frequently (OpenAI API has per-token costs)
2. **Use Appropriate Models**: Consider `gpt-3.5-turbo` for faster, cheaper reports
3. **Cache Reports**: Retrieve stored reports when possible instead of regenerating
4. **Adjust Time Windows**: Shorter time windows = less data = lower costs

### For Production Deployment

1. **Set API Key**: Always use environment variables, never hardcode keys
2. **Monitor Usage**: Track OpenAI API usage and costs
3. **Add Rate Limiting**: Implement rate limiting on report generation endpoints
4. **Handle Failures Gracefully**: Provide fallback mechanisms for LLM unavailability
5. **Log Everything**: Log all LLM interactions for debugging and auditing

## Extending the Agent

### Adding New LLM Providers

To add support for another LLM provider (e.g., Anthropic, Cohere):

1. Create a new provider class in `src/agent/llm_provider.py`:

```python
class AnthropicProvider(LLMProvider):
    def __init__(self, api_key: str, model: str = "claude-3-opus-20240229"):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model
    
    async def generate_structured_output(self, ...):
        # Implementation here
        pass
    
    async def fix_json(self, ...):
        # Implementation here
        pass
```

2. Update the factory function:

```python
def get_llm_provider(provider_name: str, ...):
    if provider_name.lower() == "openai":
        return OpenAIProvider(...)
    elif provider_name.lower() == "anthropic":
        return AnthropicProvider(...)
    else:
        raise ValueError(f"Unsupported provider: {provider_name}")
```

3. Add configuration in `src/config.py`:

```python
anthropic_api_key: str | None = None
anthropic_model: str = "claude-3-opus-20240229"
```

### Customizing Report Sections

To add new sections to reports:

1. Update `ReportContent` schema in `src/schemas/report.py`:

```python
class ReportContent(BaseModel):
    highlights: List[str] = Field(default_factory=list)
    completed: List[str] = Field(default_factory=list)
    # ... existing fields ...
    
    # New field
    metrics: Dict[str, Any] = Field(
        default_factory=dict,
        description="Key metrics and statistics"
    )
```

2. Update the user prompt in `src/agent/report_agent.py` to request the new section

3. The Pydantic validation will automatically enforce the new structure

## Troubleshooting

### "LLM provider not configured"

**Error**: `503 Service Unavailable: LLM provider not configured`

**Solution**: Set the `OPENAI_API_KEY` environment variable in your `api.env` file

### "Failed to generate valid report after 2 attempts"

**Error**: Report generation fails with validation errors

**Possible Causes**:
- LLM returned malformed JSON
- Schema mismatch between prompt and Pydantic model
- LLM hallucinated fields not in the schema

**Solutions**:
- Check the logs for validation error details
- Verify the schema matches the prompt instructions
- Try with a different model (e.g., GPT-4 instead of GPT-3.5)
- Increase temperature for more creative output (or decrease for more structured)

### "Rate limit exceeded"

**Error**: OpenAI API returns rate limit error

**Solutions**:
- Implement exponential backoff in the LLM provider
- Add request throttling at the API level
- Upgrade your OpenAI plan for higher limits
- Use a different model with higher rate limits

### Reports are too generic

**Solution**:
- Ensure tasks have detailed descriptions
- Add more events to the project
- Use longer time windows (more data)
- Adjust the system prompt to be more specific
- Lower the temperature for more focused output

## Performance Considerations

### Report Generation Time

Typical report generation times:
- Data fetching: 100-500ms
- Context preparation: 50-200ms
- LLM API call: 2-10 seconds
- Validation & storage: 100-300ms
- **Total: 3-12 seconds**

### Database Impact

Each report generation:
- 2-3 SELECT queries (tasks, events, project)
- 1 INSERT query (storing report)
- Minimal database load

### API Costs

OpenAI API costs (approximate):
- GPT-4: $0.03 per 1K input tokens, $0.06 per 1K output tokens
- GPT-3.5-turbo: $0.001 per 1K input tokens, $0.002 per 1K output tokens
- Average report: 2-5K input tokens, 500-1500 output tokens
- **Estimated cost per report: $0.10-$0.40 (GPT-4) or $0.005-$0.015 (GPT-3.5)**

## Future Enhancements

Potential improvements:

1. **Scheduled Reports**: Celery task to auto-generate weekly reports
2. **Email Distribution**: Send reports via email to stakeholders
3. **Report Templates**: Customizable report formats per project
4. **Trend Analysis**: Compare reports over time, identify patterns
5. **Multi-Project Reports**: Generate organization-wide summaries
6. **Custom Metrics**: Allow users to define custom metrics to track
7. **Export Formats**: PDF, Markdown, or HTML exports
8. **Slack Integration**: Post reports to Slack channels
9. **Interactive Chat**: Ask follow-up questions about reports
10. **Fine-tuned Models**: Train custom models on your project history

---

## Quick Reference

```bash
# Generate a report for project 1 (last 7 days)
POST /projects/1/reports?days=7

# Get the latest report
GET /projects/1/reports/latest

# List all reports
GET /projects/1/reports

# Get a specific report
GET /projects/1/reports/5
```

For more information, visit the API documentation at `/docs` when the server is running.


# AI Agent Quick Start Guide

Get started with AI-powered project status reports in 5 minutes.

## Prerequisites

- Running PM Agent API (see main README.md)
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- Python 3.11+ environment
- PostgreSQL database with project data

## Setup Steps

### 1. Install Dependencies

```bash
cd apps/api
pip install -r requirements.txt
```

The `openai` package should already be included in `requirements.txt`.

### 2. Configure OpenAI API Key

Add your OpenAI API key to `apps/api/api.env`:

```bash
# AI/LLM Configuration
OPENAI_API_KEY=sk-your-actual-api-key-here
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0.7
LLM_PROVIDER=openai
```

**Important**: Never commit your actual API key to git!

### 3. Run Database Migration

```bash
cd apps/api
source venv/bin/activate
alembic upgrade head
```

This creates the `reports` table in your database.

### 4. Start the API Server

```bash
cd apps/api
source venv/bin/activate
uvicorn src.main:app --reload
```

The API will be available at `http://localhost:8000`.

## Generate Your First Report

### Option 1: Using the API Docs (Easiest)

1. Open `http://localhost:8000/docs` in your browser
2. Expand `POST /projects/{project_id}/reports`
3. Click "Try it out"
4. Enter your project ID (e.g., `1`)
5. Set `days` parameter (e.g., `7`)
6. Click "Execute"
7. View the generated report in the response!

### Option 2: Using cURL

```bash
# Generate a 7-day report for project 1
curl -X POST "http://localhost:8000/projects/1/reports?days=7" \
  -H "Content-Type: application/json"

# Get the latest report
curl "http://localhost:8000/projects/1/reports/latest"
```

### Option 3: Using Python

```python
import httpx
import asyncio

async def generate_report():
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:8000/projects/1/reports",
            params={"days": 7}
        )
        
        if response.status_code == 201:
            report = response.json()
            print("Report generated successfully!")
            print(f"\nHighlights:")
            for highlight in report['report']['highlights']:
                print(f"  • {highlight}")
            
            print(f"\nCompleted:")
            for task in report['report']['completed']:
                print(f"  ✓ {task}")
            
            print(f"\nIn Progress:")
            for task in report['report']['in_progress']:
                print(f"  → {task}")
            
            if report['report']['blockers']:
                print(f"\nBlockers:")
                for blocker in report['report']['blockers']:
                    print(f"  ⚠ {blocker}")
        else:
            print(f"Error: {response.status_code}")
            print(response.text)

asyncio.run(generate_report())
```

## Understanding the Report

A generated report includes:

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
      "Database schema migration"
    ],
    "in_progress": [
      "Payment integration (80% complete)"
    ],
    "blockers": [
      "Waiting on third-party API access approval"
    ],
    "risks": [
      "Timeline may slip if DB performance not resolved"
    ],
    "next_steps": [
      "Complete payment integration testing",
      "Deploy authentication module to production"
    ],
    "questions": [
      "Should we proceed with Option A or B for caching?"
    ]
  },
  "created_at": "2024-12-26T10:00:00Z"
}
```

## Common Issues

### "503 Service Unavailable: LLM provider not configured"

**Cause**: OpenAI API key is missing or invalid.

**Fix**: 
1. Check `apps/api/api.env` has `OPENAI_API_KEY` set
2. Restart the API server
3. Verify your API key is valid at [OpenAI Platform](https://platform.openai.com/api-keys)

### "404 Not Found: Project not found"

**Cause**: The project ID doesn't exist in the database.

**Fix**: 
1. Create a project first using `POST /projects`
2. Or use an existing project ID from `GET /projects`

### Report is too generic

**Cause**: Not enough data in the project.

**Fix**:
1. Add more tasks to the project
2. Update task descriptions with details
3. Create events through integrations
4. Use a longer time window (e.g., `days=14`)

### Generation is slow

**Cause**: OpenAI API calls take 3-10 seconds.

**Note**: This is normal. Report generation involves:
1. Fetching project data (~200ms)
2. Calling OpenAI API (2-10 seconds)
3. Validating and storing (100ms)

**Tip**: Generate reports asynchronously in production.

## Next Steps

### 1. Explore More Endpoints

```bash
# List all reports for a project
curl "http://localhost:8000/projects/1/reports"

# Get a specific report by ID
curl "http://localhost:8000/projects/1/reports/5"
```

### 2. Automate Report Generation

Create a Celery task to generate weekly reports:

```python
# apps/api/src/tasks/report_tasks.py
from src.celery_app import celery_app
from src.agent.report_agent import ReportAgent
from src.agent.llm_provider import get_llm_provider
from src.database import get_session_context
from src.config import settings

@celery_app.task
async def generate_weekly_reports():
    """Generate reports for all active projects."""
    async with get_session_context() as session:
        llm = get_llm_provider(
            provider_name=settings.llm_provider,
            api_key=settings.openai_api_key,
            model=settings.openai_model,
            temperature=settings.openai_temperature,
        )
        agent = ReportAgent(db=session, llm_provider=llm)
        
        # Get all projects
        projects = await session.execute(select(Project))
        
        for project in projects.scalars().all():
            await agent.generate_report(
                project_id=project.id,
                days=7
            )
```

### 3. Integrate with Frontend

Create a React component to display reports:

```typescript
// apps/web/src/components/ProjectReport.tsx
import { useEffect, useState } from 'react';
import { apiClient } from '@/lib/api-client';

interface Report {
  id: number;
  report: {
    highlights: string[];
    completed: string[];
    in_progress: string[];
    blockers: string[];
    risks: string[];
    next_steps: string[];
    questions: string[];
  };
}

export function ProjectReport({ projectId }: { projectId: number }) {
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(false);

  const generateReport = async () => {
    setLoading(true);
    try {
      const response = await apiClient.post(
        `/projects/${projectId}/reports?days=7`
      );
      setReport(response.data);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // Load latest report on mount
    apiClient.get(`/projects/${projectId}/reports/latest`)
      .then(res => setReport(res.data))
      .catch(() => generateReport());
  }, [projectId]);

  if (loading) return <div>Generating report...</div>;
  if (!report) return <div>No report available</div>;

  return (
    <div className="space-y-6">
      <button onClick={generateReport} className="btn-primary">
        Generate New Report
      </button>
      
      <section>
        <h2 className="text-xl font-bold">✨ Highlights</h2>
        <ul className="list-disc pl-5">
          {report.report.highlights.map((h, i) => (
            <li key={i}>{h}</li>
          ))}
        </ul>
      </section>

      <section>
        <h2 className="text-xl font-bold">✅ Completed</h2>
        <ul className="list-disc pl-5">
          {report.report.completed.map((c, i) => (
            <li key={i}>{c}</li>
          ))}
        </ul>
      </section>

      {/* Add more sections... */}
    </div>
  );
}
```

### 4. Customize Report Prompts

Edit `src/agent/report_agent.py` to customize the system prompt:

```python
system_prompt = """You are an expert project manager.

Focus on:
- [Add your custom focus areas]
- [Your organization's priorities]
- [Specific metrics or KPIs]

Be specific and actionable.
"""
```

## Tips for Better Reports

1. **Rich Task Descriptions**: Add context and details to tasks
2. **Regular Updates**: Keep task statuses current
3. **Use Labels**: Add labels/tags to tasks for categorization
4. **Track Events**: Integrate with GitHub, Jira, etc.
5. **Consistent Periods**: Generate reports on a regular schedule
6. **Review and Iterate**: Provide feedback to improve prompts

## Cost Estimation

OpenAI API costs (approximate):

| Model | Input | Output | Per Report |
|-------|-------|--------|------------|
| GPT-4 | $0.03/1K | $0.06/1K | $0.10-$0.40 |
| GPT-3.5 | $0.001/1K | $0.002/1K | $0.005-$0.015 |

For a team generating 10 reports/week:
- **GPT-4**: ~$40-160/month
- **GPT-3.5**: ~$2-6/month

## Learn More

- [Full AI Agent Guide](./AI_AGENT_GUIDE.md)
- [API Documentation](http://localhost:8000/docs)
- [OpenAI API Reference](https://platform.openai.com/docs/api-reference)

---

**Need Help?** Check the troubleshooting section in [AI_AGENT_GUIDE.md](./AI_AGENT_GUIDE.md) or review the API logs for detailed error messages.


# Risk and Blocker Detection - Insights Module

## Overview

The Insights module provides automated risk and blocker detection for projects using a combination of rule-based heuristics and AI-powered analysis. It helps teams proactively identify and address potential issues before they impact project delivery.

## Features

✅ **Rule-Based Signal Detection** - Automated detection of common project issues
✅ **AI-Powered Analysis** - LLM-enhanced root cause analysis and recommendations
✅ **Severity Scoring** - 1-5 severity scale for prioritization
✅ **Actionable Recommendations** - Specific steps to resolve issues
✅ **Real-Time UI** - Display insights on project overview dashboard
✅ **Flexible Configuration** - Customizable thresholds and parameters

## Signal Types

### 1. Stale Tasks
**Detection**: Tasks with no updates in N days (default: 7)

**Indicators**:
- Task status: TODO or IN_PROGRESS
- Last updated > threshold days ago
- No recent activity

**Severity Calculation**:
- Based on number of stale tasks
- More stale tasks = higher severity

**Example**:
```
Title: "12 stale task(s) with no updates in 7+ days"
Severity: 4/5
Type: Risk
```

### 2. Overloaded Assignees
**Detection**: Assignees with too many in-progress tasks (default: >5)

**Indicators**:
- Count of IN_PROGRESS tasks per assignee
- Exceeds threshold

**Severity Calculation**:
- Based on how much over the threshold
- More tasks = higher severity

**Example**:
```
Title: "John Doe has 8 in-progress tasks (>5)"
Severity: 3/5
Type: Risk
```

### 3. Stale Pull Requests
**Detection**: PRs open for N days without activity (default: 3)

**Indicators**:
- Task source = 'github'
- Status: TODO or IN_PROGRESS
- Last updated > threshold days ago

**Severity Calculation**:
- Based on number of stale PRs
- Older PRs = higher severity

**Example**:
```
Title: "5 open PR(s) without recent activity"
Severity: 3/5
Type: Risk
```

### 4. Unassigned High-Priority Tasks
**Detection**: High or urgent priority tasks with no assignee

**Indicators**:
- Priority: HIGH or URGENT
- No assignee assigned
- Status: TODO or IN_PROGRESS

**Severity Calculation**:
- URGENT tasks = severity 5
- HIGH tasks = severity 4

**Example**:
```
Title: "3 high-priority task(s) without assignee"
Severity: 5/5
Type: Blocker
```

## AI Analysis

When LLM is enabled (OpenAI configured), the system:

1. **Analyzes Top Signals**: Takes the 5 highest-severity signals
2. **Generates Insights**: Uses GPT-4 to analyze each signal
3. **Provides Context**: Identifies root causes and impacts
4. **Suggests Actions**: Generates specific, actionable recommendations
5. **Validates Output**: Ensures strict JSON schema compliance

### LLM Output Structure

```json
{
  "root_cause": "Detailed explanation of what's causing the issue",
  "impact": "Consequences if not addressed",
  "suggested_actions": [
    "Specific action 1",
    "Specific action 2",
    "Specific action 3"
  ],
  "confidence": 0.85
}
```

### Fallback Behavior

If LLM is unavailable or fails:
- Falls back to rule-based insights
- Uses predefined templates for each signal type
- Still provides actionable recommendations
- Lower confidence score (0.7 vs 0.8-0.9)

## Database Schema

### Table: `insights`

```sql
CREATE TABLE insights (
    id SERIAL PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    type VARCHAR NOT NULL,  -- 'risk' or 'blocker'
    severity INTEGER NOT NULL,  -- 1-5
    title VARCHAR NOT NULL,
    details_json TEXT NOT NULL,  -- Structured JSON
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE INDEX idx_insights_project_id ON insights(project_id);
CREATE INDEX idx_insights_type ON insights(type);
CREATE INDEX idx_insights_created_at ON insights(created_at);
```

### Insight Types

- **Risk**: Potential issues (severity < 4)
- **Blocker**: Immediate issues (severity >= 4)

## API Endpoints

### Run Insight Detection

```http
POST /projects/{project_id}/insights/run
```

**Request Body**:
```json
{
  "stale_task_days": 7,
  "max_in_progress_per_assignee": 5,
  "stale_pr_days": 3,
  "analyze_with_llm": true
}
```

**Response**:
```json
{
  "insights_created": 3,
  "signals_detected": 3,
  "insights": [
    {
      "id": 1,
      "project_id": 1,
      "type": "blocker",
      "severity": 5,
      "title": "3 high-priority task(s) without assignee",
      "details": {
        "root_cause": "High-priority tasks lack clear ownership...",
        "impact": "Critical work may be overlooked...",
        "suggested_actions": [
          "Immediately assign owners to urgent tasks",
          "Review team capacity and reallocate resources"
        ],
        "affected_items": ["Task #123: Critical bug fix"],
        "metrics": {"unassigned_count": 3, "urgent_count": 1},
        "confidence": 0.85
      },
      "created_at": "2024-12-26T10:00:00Z"
    }
  ]
}
```

### Get Latest Insights

```http
GET /projects/{project_id}/insights?limit=10
```

**Query Parameters**:
- `limit` (optional): Max insights to return (1-50, default: 10)
- `insight_type` (optional): Filter by 'risk' or 'blocker'
- `min_severity` (optional): Minimum severity (1-5)

**Response**:
```json
[
  {
    "id": 1,
    "project_id": 1,
    "type": "blocker",
    "severity": 5,
    "title": "3 high-priority task(s) without assignee",
    "details": { ... },
    "created_at": "2024-12-26T10:00:00Z"
  }
]
```

### Get Insight Summaries

```http
GET /projects/{project_id}/insights/summary?limit=20
```

Returns lightweight summaries without full details.

### Get Specific Insight

```http
GET /projects/{project_id}/insights/{insight_id}
```

## Frontend Integration

### Overview Tab Display

The insights are displayed on the project Overview tab in a dedicated "Risks & Blockers" section:

**Features**:
- "Run Analysis" button to trigger detection
- Loading state during analysis
- Empty state when no insights exist
- Color-coded cards (red for blockers, yellow for risks)
- Severity badges
- Expandable cards showing full details

**Visual Design**:
- Blockers: Red left border, danger badges
- Risks: Yellow left border, warning badges
- Severity: Color-coded badges (1-2: info, 3: warning, 4-5: danger)
- Icons: Warning triangle for blockers, info circle for risks

### InsightCard Component

```typescript
<InsightCard insight={insight} onExpand={() => {}} />
```

**Displays**:
- Title with icon
- Severity and type badges
- Root cause
- Impact
- Top 3 suggested actions
- Confidence score
- Relative time (e.g., "2 hours ago")

## Usage Examples

### Using cURL

```bash
# Run insight detection
curl -X POST "http://localhost:8000/projects/1/insights/run" \
  -H "Content-Type: application/json" \
  -d '{
    "stale_task_days": 7,
    "max_in_progress_per_assignee": 5,
    "stale_pr_days": 3,
    "analyze_with_llm": true
  }'

# Get latest insights
curl "http://localhost:8000/projects/1/insights?limit=10"

# Get high-severity insights only
curl "http://localhost:8000/projects/1/insights?min_severity=4"

# Get blockers only
curl "http://localhost:8000/projects/1/insights?insight_type=blocker"
```

### Using Python

```python
import httpx

async def run_insights(project_id: int):
    async with httpx.AsyncClient() as client:
        # Run detection
        response = await client.post(
            f"http://localhost:8000/projects/{project_id}/insights/run",
            json={
                "stale_task_days": 7,
                "max_in_progress_per_assignee": 5,
                "stale_pr_days": 3,
                "analyze_with_llm": True
            }
        )
        
        result = response.json()
        print(f"Created {result['insights_created']} insights")
        
        for insight in result['insights']:
            print(f"\n{insight['type'].upper()}: {insight['title']}")
            print(f"Severity: {insight['severity']}/5")
            print(f"Root Cause: {insight['details']['root_cause']}")
            print("\nSuggested Actions:")
            for action in insight['details']['suggested_actions']:
                print(f"  - {action}")
```

### Using Frontend

```typescript
import { apiClient } from '@/lib/api';
import { toast } from 'react-hot-toast';

async function runInsights(projectId: number) {
  try {
    const result = await apiClient.runInsightDetection(projectId, {
      stale_task_days: 7,
      max_in_progress_per_assignee: 5,
      stale_pr_days: 3,
      analyze_with_llm: true,
    });
    
    toast.success(`Generated ${result.insights_created} insight(s)!`);
    return result.insights;
  } catch (error) {
    toast.error('Failed to run insights');
  }
}
```

## Configuration

### Environment Variables

```bash
# Required for AI-powered analysis
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4
OPENAI_TEMPERATURE=0.7
LLM_PROVIDER=openai
```

### Detection Parameters

**Adjustable via API request**:
- `stale_task_days`: Days before task is considered stale (default: 7)
- `max_in_progress_per_assignee`: Max concurrent tasks (default: 5)
- `stale_pr_days`: Days before PR is considered stale (default: 3)
- `analyze_with_llm`: Enable AI analysis (default: true)

## Architecture

### Component Flow

```
1. API Request → POST /projects/{id}/insights/run
2. InsightAgent.run_detection()
3. SignalDetector.detect_signals()
   ├─ detect_stale_tasks()
   ├─ detect_overloaded_assignees()
   ├─ detect_stale_prs()
   └─ detect_unassigned_high_priority()
4. For each signal:
   ├─ If LLM enabled: analyze_signal_with_llm()
   │  ├─ Generate context
   │  ├─ Call OpenAI API
   │  ├─ Validate output
   │  └─ Retry if validation fails
   └─ Else: create_insight_from_signal()
5. Store insights in database
6. Return InsightRunResponse
```

### Key Classes

**SignalDetector** (`src/agent/signal_detector.py`):
- Rule-based signal detection
- Queries database for patterns
- Returns list of signals

**InsightAgent** (`src/agent/insight_agent.py`):
- Orchestrates detection process
- Manages LLM integration
- Handles fallbacks and retries
- Stores insights in database

**InsightService** (`src/services/insight_service.py`):
- CRUD operations for insights
- Query helpers (by type, severity)
- JSON parsing utilities

## Best Practices

### 1. Regular Detection

Run insights detection regularly:
- Daily for active projects
- Weekly for stable projects
- After major changes (releases, team changes)

### 2. Act on High-Severity Insights

Prioritize insights by severity:
- **5 (Critical)**: Address immediately
- **4 (High)**: Address within 24 hours
- **3 (Medium)**: Address within week
- **2-1 (Low)**: Monitor and review

### 3. Customize Thresholds

Adjust thresholds based on team:
- Small teams: Lower `max_in_progress_per_assignee`
- Fast-paced projects: Lower `stale_task_days`
- Review-heavy teams: Increase `stale_pr_days`

### 4. Review Patterns

Look for recurring insights:
- Same assignees overloaded → Capacity issue
- Frequent stale tasks → Process issue
- Many unassigned tasks → Planning issue

### 5. Combine with Reports

Use insights alongside AI reports:
- Insights: Real-time issue detection
- Reports: Periodic progress summaries
- Together: Comprehensive project health view

## Performance

### Detection Speed

- **Rule-based detection**: 100-500ms
- **LLM analysis**: 2-5 seconds per signal
- **Total time**: 5-15 seconds for 5 signals

### Database Impact

- 4-5 SELECT queries for signal detection
- 1 INSERT per insight generated
- Minimal load with proper indexing

### API Costs

**OpenAI API costs** (per detection run):
- Input: 500-1,500 tokens per signal
- Output: 200-500 tokens per signal
- Cost: $0.02-$0.10 per run (GPT-4)
- Alternative: Use GPT-3.5 for $0.001-$0.005 per run

## Troubleshooting

### No Insights Generated

**Cause**: No signals detected

**Solution**:
- Check if project has tasks
- Verify tasks have recent activity
- Lower detection thresholds

### LLM Analysis Failing

**Cause**: OpenAI API error or invalid key

**Solution**:
- Check `OPENAI_API_KEY` is set
- Verify API key is valid
- Check OpenAI account has credits
- System will fall back to rule-based

### Low Confidence Scores

**Cause**: Insufficient data or ambiguous signals

**Solution**:
- Add more task descriptions
- Update task statuses regularly
- Provide context in comments

### Too Many Insights

**Cause**: Thresholds too sensitive

**Solution**:
- Increase `stale_task_days`
- Increase `max_in_progress_per_assignee`
- Increase `stale_pr_days`
- Focus on high-severity only

## Future Enhancements

Potential improvements:

1. **Historical Tracking**: Track insight trends over time
2. **Auto-Resolution**: Mark insights as resolved
3. **Notifications**: Email/Slack alerts for critical insights
4. **Custom Rules**: User-defined signal detection rules
5. **Team Metrics**: Team-level insights across projects
6. **Predictive Analysis**: Forecast future risks
7. **Integration Actions**: Auto-create tasks from insights
8. **Insight Templates**: Customizable insight formats
9. **Batch Processing**: Analyze multiple projects at once
10. **Machine Learning**: Learn from resolved insights

## Quick Reference

```bash
# Run detection
POST /projects/{id}/insights/run

# Get latest insights
GET /projects/{id}/insights

# Get high-severity only
GET /projects/{id}/insights?min_severity=4

# Get blockers only
GET /projects/{id}/insights?insight_type=blocker

# Get specific insight
GET /projects/{id}/insights/{insight_id}
```

---

For more information, see the main [README.md](./README.md) and [AI_AGENT_GUIDE.md](./AI_AGENT_GUIDE.md).


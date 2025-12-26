# GitHub Integration - Quick API Reference

## 🚀 All Available Endpoints

### Original Features

#### PR Ingestion
```bash
POST /integrations/github/ingest?repo=owner/repo&state=open&hours=24
```

#### Health Check
```bash
GET /integrations/github/health
```

---

### ✨ NEW: Enhanced Features

#### 1. Issue Ingestion
```bash
POST /integrations/github/ingest/issues?repo=owner/repo&state=open&hours=24
```

#### 2. Batch Operations
```bash
POST /integrations/github/ingest/batch
Content-Type: application/json

{
  "repos": ["owner/repo1", "owner/repo2", "owner/repo3"],
  "state": "open",
  "hours": 24
}
```

#### 3. Webhooks (Real-time)
```bash
POST /integrations/github/webhook
X-Hub-Signature-256: sha256=...
X-GitHub-Event: pull_request|issues|issue_comment
```

#### 4. Bi-directional Sync
```bash
POST /integrations/github/sync-to-github
Content-Type: application/json

{
  "task_id": 123
}
```

#### 5. Sync State
```bash
# Get sync state
GET /integrations/github/sync-state/owner/repo

# Smart incremental sync
POST /integrations/github/smart-sync?repo=owner/repo
```

#### 6. GitHub App
```bash
# List installations
GET /integrations/github/app/installations

# List repos for installation
GET /integrations/github/app/installations/{installation_id}/repos

# Check App health
GET /integrations/github/app/health
```

---

## 📝 Quick Examples

### Example 1: Initial Setup
```bash
# 1. Batch sync multiple repos
curl -X POST "http://localhost:8000/integrations/github/ingest/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "repos": ["facebook/react", "vuejs/vue"],
    "state": "all"
  }'
```

### Example 2: Real-time Updates
```bash
# Configure webhook in GitHub repo settings:
# URL: https://your-domain.com/integrations/github/webhook
# Secret: Your GITHUB_WEBHOOK_SECRET
# Events: ✓ Pull requests, ✓ Issues, ✓ Issue comments
```

### Example 3: Incremental Sync (Cron Job)
```bash
#!/bin/bash
# Run hourly via cron
curl -X POST "http://localhost:8000/integrations/github/smart-sync?repo=myorg/myrepo"
```

### Example 4: Update GitHub from Task
```bash
# 1. Update task
curl -X PUT "http://localhost:8000/tasks/123" \
  -H "Content-Type: application/json" \
  -d '{"status": "done"}'

# 2. Sync to GitHub
curl -X POST "http://localhost:8000/integrations/github/sync-to-github" \
  -H "Content-Type: application/json" \
  -d '{"task_id": 123}'
```

---

## 🔧 Configuration

### Required Environment Variables

```bash
# PAT Authentication (Basic)
GITHUB_TOKEN=ghp_your_token_here

# Webhooks
GITHUB_WEBHOOK_SECRET=your_webhook_secret

# GitHub App (Optional, for better rate limits)
GITHUB_APP_ID=123456
GITHUB_APP_PRIVATE_KEY="-----BEGIN RSA PRIVATE KEY-----\n..."
```

---

## 📊 Feature Matrix

| Feature | Endpoint | Method | Description |
|---------|----------|--------|-------------|
| **PR Sync** | `/ingest` | POST | Sync pull requests |
| **Issue Sync** | `/ingest/issues` | POST | Sync issues |
| **Batch Sync** | `/ingest/batch` | POST | Multi-repo sync |
| **Webhooks** | `/webhook` | POST | Real-time updates |
| **Bi-directional** | `/sync-to-github` | POST | Update GitHub |
| **Sync State** | `/sync-state/{repo}` | GET | View sync history |
| **Smart Sync** | `/smart-sync` | POST | Incremental sync |
| **App Installations** | `/app/installations` | GET | List App installs |
| **App Repos** | `/app/installations/{id}/repos` | GET | List repos |
| **Health** | `/health` | GET | Check config |

---

## 💡 Common Workflows

### Workflow 1: Complete Initial Sync
```bash
# Sync all PRs and issues from multiple repos
curl -X POST "http://localhost:8000/integrations/github/ingest/batch" \
  -H "Content-Type: application/json" \
  -d '{"repos": ["repo1", "repo2", "repo3"], "state": "all"}'
```

### Workflow 2: Continuous Sync (Recommended)
```bash
# 1. Setup webhook for real-time updates (one-time)
# 2. Run smart sync hourly for backup (cron)

*/60 * * * * curl -X POST "http://localhost:8000/integrations/github/smart-sync?repo=myrepo"
```

### Workflow 3: Task Management
```bash
# View GitHub tasks
curl "http://localhost:8000/tasks?source=github&status=in_progress"

# Update task status
curl -X PUT "http://localhost:8000/tasks/123" \
  -H "Content-Type: application/json" \
  -d '{"status": "done"}'

# Sync back to GitHub
curl -X POST "http://localhost:8000/integrations/github/sync-to-github" \
  -H "Content-Type: application/json" \
  -d '{"task_id": 123}'
```

---

## 🔍 Monitoring

### Check Sync Status
```bash
# Get last sync time
curl "http://localhost:8000/integrations/github/sync-state/owner/repo"

# View audit logs
curl "http://localhost:8000/audit?entity_type=task&actor=github_integration&limit=50"
```

### Check Configuration
```bash
# PAT health
curl "http://localhost:8000/integrations/github/health"

# GitHub App health
curl "http://localhost:8000/integrations/github/app/health"
```

---

## 📖 Full Documentation

- **Complete Guide**: [COMPLETE_FEATURES_GUIDE.md](COMPLETE_FEATURES_GUIDE.md)
- **Implementation Details**: [IMPLEMENTATION_COMPLETE.md](IMPLEMENTATION_COMPLETE.md)
- **Setup Guide**: [GITHUB_INTEGRATION.md](apps/api/GITHUB_INTEGRATION.md)
- **Code Examples**: [INTEGRATION_EXAMPLES.md](apps/api/INTEGRATION_EXAMPLES.md)
- **Quick Start**: [GITHUB_QUICK_START.md](GITHUB_QUICK_START.md)

---

## 🎉 Summary

**8 Major Features**:
1. ✅ Webhooks
2. ✅ Issues Sync
3. ✅ Comment Sync
4. ✅ Bi-directional Sync
5. ✅ GitHub App Support
6. ✅ User Mapping
7. ✅ Batch Operations
8. ✅ Sync State Tracking

**All endpoints available at**: `http://localhost:8000/docs`

Happy integrating! 🚀


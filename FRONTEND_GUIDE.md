# Frontend Dashboard Guide

## Overview

The PM Agent frontend is a modern Next.js application with a clean, responsive dashboard UI built with Tailwind CSS. It provides a comprehensive interface for managing projects, tasks, and AI-generated reports.

## Features

✅ **Projects Management** - List, create, and view projects
✅ **Task Dashboard** - View tasks with filters by status and priority
✅ **AI Reports** - Generate and view intelligent status reports
✅ **Responsive Design** - Mobile-friendly interface
✅ **Toast Notifications** - Real-time feedback for user actions
✅ **Loading States** - Smooth loading indicators
✅ **Empty States** - Helpful messages when no data exists
✅ **Type-Safe API Client** - Fully typed API interactions

## Pages

### 1. Home Page (`/`)
- Welcome screen with feature overview
- Quick start guide
- Links to projects and API documentation

### 2. Projects List (`/projects`)
- View all projects in a grid layout
- Create new projects with name and description
- Click any project to view details
- Shows last updated time for each project
- Empty state when no projects exist

### 3. Project Detail (`/projects/[id]`)
Three tabs for comprehensive project management:

#### Overview Tab
- Task count cards (To Do, In Progress, Done, Blocked)
- Recent activity feed
- Quick status overview

#### Tasks Tab
- Full task table with all details
- Filter by status (All, To Do, In Progress, Done, Blocked)
- Filter by priority (All, Urgent, High, Medium, Low)
- Shows task title, description, status, priority, assignee, and last updated
- Color-coded status and priority badges

#### Reports Tab
- Generate new AI-powered reports
- View latest report with all sections:
  - ✨ Highlights
  - ✅ Completed
  - 🔄 In Progress
  - ⚠️ Blockers
  - ⚡ Risks
  - 🎯 Next Steps
  - ❓ Questions
- Shows report period and generation time
- Empty state with call-to-action when no reports exist

## Components

### UI Components (`src/components/ui/`)

All components are reusable, accessible, and styled with Tailwind CSS:

- **Button** - Primary, secondary, outline, ghost, and danger variants
- **Card** - Container with header, content, and footer sections
- **Badge** - Status indicators with color variants
- **Input** - Text input with label and error states
- **Textarea** - Multi-line text input
- **Select** - Dropdown with options
- **Tabs** - Tabbed interface for organizing content
- **EmptyState** - Placeholder for empty data states
- **LoadingSpinner** - Animated loading indicator

### Providers

- **ToastProvider** - Global toast notification system using `react-hot-toast`

## API Client

### Type-Safe Client (`src/lib/api.ts`)

The API client provides fully typed methods for all backend endpoints:

```typescript
// Projects
apiClient.getProjects()
apiClient.getProject(id)
apiClient.createProject(data)
apiClient.updateProject(id, data)
apiClient.deleteProject(id)

// Tasks
apiClient.getTasks(filters)
apiClient.getTask(id)
apiClient.createTask(data)
apiClient.updateTask(id, data)
apiClient.deleteTask(id)

// Reports
apiClient.generateReport(projectId, days)
apiClient.getLatestReport(projectId)
apiClient.getReports(projectId, skip, limit)
apiClient.getReport(projectId, reportId)

// Audit Logs
apiClient.getAuditLogs(limit)

// Users
apiClient.getUsers()
```

### Error Handling

The API client automatically:
- Parses error responses
- Provides user-friendly error messages
- Handles network errors
- Returns typed data

### Usage Example

```typescript
import { apiClient } from '@/lib/api';
import { toast } from 'react-hot-toast';

async function loadProjects() {
  try {
    const projects = await apiClient.getProjects();
    setProjects(projects);
  } catch (error) {
    toast.error(error instanceof Error ? error.message : 'Failed to load projects');
  }
}
```

## Type Definitions

### Complete Type System (`src/types/api.ts`)

All API types are defined with TypeScript:

```typescript
interface Project {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

interface Task {
  id: number;
  project_id: number;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: TaskPriority | null;
  assignee_id: number | null;
  assignee: User | null;
  due_date: string | null;
  source: string | null;
  external_id: string | null;
  created_at: string;
  updated_at: string;
}

interface Report {
  id: number;
  project_id: number;
  period_start: string;
  period_end: string;
  report: ReportContent;
  created_at: string;
}

interface ReportContent {
  highlights: string[];
  completed: string[];
  in_progress: string[];
  blockers: string[];
  risks: string[];
  next_steps: string[];
  questions: string[];
}
```

## Utilities

### Helper Functions (`src/lib/utils.ts`)

```typescript
// Class name merging
cn(...classes) // Combines Tailwind classes

// Date formatting
formatDate(date) // "Dec 26, 2024"
formatDateTime(date) // "Dec 26, 2024 10:30 AM"
formatRelativeTime(date) // "2 hours ago"

// Text utilities
truncate(text, maxLength)
capitalize(text)
formatStatus(status) // "in_progress" → "In Progress"
```

## Setup Instructions

### 1. Install Dependencies

```bash
cd apps/web
npm install
```

### 2. Configure Environment

Create `.env.local`:

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### 3. Start Development Server

```bash
npm run dev
```

The app will be available at `http://localhost:3000`.

### 4. Build for Production

```bash
npm run build
npm start
```

## Design System

### Colors

- **Primary**: Blue (`blue-600`, `blue-700`)
- **Success**: Green (`green-600`, `green-100`)
- **Warning**: Yellow (`yellow-600`, `yellow-100`)
- **Danger**: Red (`red-600`, `red-100`)
- **Info**: Blue (`blue-600`, `blue-100`)
- **Gray Scale**: `gray-50` to `gray-900`

### Typography

- **Headings**: Bold, gray-900
- **Body**: Regular, gray-600
- **Labels**: Medium, gray-700
- **Captions**: Small, gray-500

### Spacing

- Consistent spacing using Tailwind's spacing scale
- Cards: `p-6` (padding)
- Sections: `space-y-6` (vertical spacing)
- Grids: `gap-6` (grid gap)

### Shadows

- Cards: `shadow-sm`
- Hover: `shadow-md`
- Focus: `ring-2 ring-blue-500`

## User Experience

### Loading States

All async operations show loading indicators:
- Full-page spinner for initial loads
- Button spinners for actions
- Disabled states during operations

### Empty States

Helpful messages when no data exists:
- Icon illustration
- Clear title and description
- Call-to-action button

### Toast Notifications

Real-time feedback for all user actions:
- Success: Green toast with checkmark
- Error: Red toast with error icon
- Auto-dismiss after 4 seconds
- Positioned at top-right

### Responsive Design

- Mobile-first approach
- Responsive grid layouts
- Collapsible navigation on mobile
- Touch-friendly buttons and inputs

## Common Patterns

### Creating a New Page

```typescript
'use client';

import { useEffect, useState } from 'react';
import { toast } from 'react-hot-toast';
import { apiClient } from '@/lib/api';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';

export default function MyPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      setLoading(true);
      const result = await apiClient.getSomeData();
      setData(result);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Your content */}
    </div>
  );
}
```

### Form Handling

```typescript
const [formData, setFormData] = useState({ name: '', description: '' });
const [submitting, setSubmitting] = useState(false);

const handleSubmit = async (e: React.FormEvent) => {
  e.preventDefault();
  
  try {
    setSubmitting(true);
    await apiClient.createSomething(formData);
    toast.success('Created successfully!');
    setFormData({ name: '', description: '' });
  } catch (error) {
    toast.error(error instanceof Error ? error.message : 'Failed to create');
  } finally {
    setSubmitting(false);
  }
};
```

### Filtering Data

```typescript
const [filter, setFilter] = useState('all');

const filteredData = data.filter(item => {
  if (filter === 'all') return true;
  return item.status === filter;
});
```

## Best Practices

### 1. Always Use TypeScript Types

```typescript
// Good
const [projects, setProjects] = useState<Project[]>([]);

// Bad
const [projects, setProjects] = useState([]);
```

### 2. Handle Errors Gracefully

```typescript
try {
  await apiClient.doSomething();
  toast.success('Success!');
} catch (error) {
  toast.error(error instanceof Error ? error.message : 'An error occurred');
}
```

### 3. Show Loading States

```typescript
if (loading) {
  return <LoadingSpinner />;
}
```

### 4. Use Empty States

```typescript
if (data.length === 0) {
  return (
    <EmptyState
      title="No data yet"
      description="Get started by creating something"
      action={<Button onClick={handleCreate}>Create</Button>}
    />
  );
}
```

### 5. Keep Components Small

Break down large components into smaller, reusable pieces.

### 6. Use Semantic HTML

```typescript
// Good
<button type="button" onClick={handleClick}>Click</button>

// Bad
<div onClick={handleClick}>Click</div>
```

## Troubleshooting

### API Connection Issues

**Error**: "Network error: Unable to reach the server"

**Solution**:
1. Ensure backend is running: `cd apps/api && uvicorn src.main:app --reload`
2. Check `NEXT_PUBLIC_API_URL` in `.env.local`
3. Verify CORS is configured in backend

### TypeScript Errors

**Error**: Type errors in components

**Solution**:
1. Run `npm run type-check` to see all errors
2. Ensure all imports use correct types from `@/types/api`
3. Check that API responses match type definitions

### Styling Issues

**Error**: Tailwind classes not working

**Solution**:
1. Ensure `tailwind.config.js` includes all content paths
2. Restart dev server after config changes
3. Check for typos in class names

### Toast Not Showing

**Error**: Toast notifications don't appear

**Solution**:
1. Ensure `ToastProvider` is in layout
2. Import `toast` from `react-hot-toast`
3. Check browser console for errors

## Future Enhancements

Potential improvements:

1. **Task Creation UI** - Add modal or form to create tasks
2. **Task Editing** - Inline editing for tasks
3. **Drag & Drop** - Reorder tasks or change status
4. **Dark Mode** - Theme toggle
5. **Search** - Global search across projects and tasks
6. **Filters** - Advanced filtering options
7. **Sorting** - Sort by different columns
8. **Pagination** - For large datasets
9. **Real-time Updates** - WebSocket integration
10. **User Management** - User profiles and authentication
11. **Dashboard Analytics** - Charts and graphs
12. **Export** - Export reports as PDF or CSV
13. **Keyboard Shortcuts** - Power user features
14. **Offline Support** - Service worker for offline access

## File Structure

```
apps/web/
├── src/
│   ├── app/
│   │   ├── layout.tsx              # Root layout with nav
│   │   ├── page.tsx                # Home page
│   │   ├── globals.css             # Global styles
│   │   └── projects/
│   │       ├── page.tsx            # Projects list
│   │       └── [id]/
│   │           └── page.tsx        # Project detail
│   ├── components/
│   │   ├── ui/                     # Reusable UI components
│   │   │   ├── Button.tsx
│   │   │   ├── Card.tsx
│   │   │   ├── Badge.tsx
│   │   │   ├── Input.tsx
│   │   │   ├── Textarea.tsx
│   │   │   ├── Select.tsx
│   │   │   ├── Tabs.tsx
│   │   │   ├── EmptyState.tsx
│   │   │   └── LoadingSpinner.tsx
│   │   └── providers/
│   │       └── ToastProvider.tsx   # Toast notifications
│   ├── lib/
│   │   ├── api.ts                  # API client
│   │   └── utils.ts                # Utility functions
│   └── types/
│       └── api.ts                  # TypeScript types
├── public/                         # Static assets
├── .env.example                    # Environment template
├── package.json                    # Dependencies
├── tsconfig.json                   # TypeScript config
├── tailwind.config.js              # Tailwind config
├── next.config.js                  # Next.js config
└── README.md                       # Project README
```

## Dependencies

### Core

- `next` - React framework
- `react` - UI library
- `react-dom` - React DOM bindings
- `typescript` - Type safety

### UI

- `tailwindcss` - Utility-first CSS
- `clsx` - Class name utility
- `tailwind-merge` - Merge Tailwind classes

### Data Fetching

- `axios` - HTTP client

### Utilities

- `react-hot-toast` - Toast notifications
- `date-fns` - Date formatting

## Performance

### Optimization Tips

1. **Use Next.js Image** - For optimized images
2. **Code Splitting** - Lazy load heavy components
3. **Memoization** - Use `useMemo` and `useCallback`
4. **Debouncing** - For search and filters
5. **Virtual Scrolling** - For large lists
6. **Static Generation** - For static pages
7. **API Caching** - Cache API responses

## Accessibility

### Features

- Semantic HTML elements
- ARIA labels where needed
- Keyboard navigation support
- Focus indicators
- Color contrast compliance
- Screen reader friendly

## Testing

### Recommended Tests

1. **Unit Tests** - Test utility functions
2. **Component Tests** - Test UI components
3. **Integration Tests** - Test API client
4. **E2E Tests** - Test user flows

### Testing Stack

```bash
npm install --save-dev @testing-library/react @testing-library/jest-dom jest
```

## Deployment

### Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
cd apps/web
vercel
```

### Docker

```dockerfile
FROM node:18-alpine
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build
EXPOSE 3000
CMD ["npm", "start"]
```

### Environment Variables

Set in deployment platform:
- `NEXT_PUBLIC_API_URL` - Backend API URL

---

## Quick Reference

```bash
# Development
npm run dev          # Start dev server
npm run build        # Build for production
npm start            # Start production server
npm run lint         # Run ESLint
npm run type-check   # Check TypeScript

# Common Tasks
# Create new page: apps/web/src/app/[name]/page.tsx
# Create component: apps/web/src/components/[name].tsx
# Add API method: apps/web/src/lib/api.ts
# Add type: apps/web/src/types/api.ts
```

For more information, see the main [README.md](../../README.md).


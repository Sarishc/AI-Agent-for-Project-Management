/**
 * TypeScript types for API responses
 */

// Health status
export interface HealthStatus {
  status: 'healthy' | 'degraded' | 'unhealthy';
  version?: string;
  environment?: string;
  timestamp?: string;
  checks?: Record<string, 'healthy' | 'unhealthy'>;
}

// User types
export interface User {
  id: number;
  name: string;
  email: string;
  created_at: string;
  updated_at: string;
}

// Project types
export interface Project {
  id: number;
  name: string;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface ProjectCreate {
  name: string;
  description?: string | null;
}

// Task types
export enum TaskStatus {
  TODO = 'todo',
  IN_PROGRESS = 'in_progress',
  DONE = 'done',
  BLOCKED = 'blocked',
}

export enum TaskPriority {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  URGENT = 'urgent',
}

export interface Task {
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

export interface TaskCreate {
  project_id: number;
  title: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority | null;
  assignee_id?: number | null;
  due_date?: string | null;
}

export interface TaskUpdate {
  title?: string;
  description?: string | null;
  status?: TaskStatus;
  priority?: TaskPriority | null;
  assignee_id?: number | null;
  due_date?: string | null;
}

// Report types
export interface ReportContent {
  highlights: string[];
  completed: string[];
  in_progress: string[];
  blockers: string[];
  risks: string[];
  next_steps: string[];
  questions: string[];
}

export interface Report {
  id: number;
  project_id: number;
  period_start: string;
  period_end: string;
  report: ReportContent;
  created_at: string;
}

export interface ReportSummary {
  id: number;
  project_id: number;
  period_start: string;
  period_end: string;
  created_at: string;
}

// Audit log types
export interface AuditLog {
  id: number;
  actor: string;
  action: string;
  entity_type: string;
  entity_id: number;
  before_json: string | null;
  after_json: string | null;
  created_at: string;
}

// API Error type
export interface ApiError {
  detail: string;
}

// Pagination types
export interface PaginationParams {
  skip?: number;
  limit?: number;
}

// Task filter types
export interface TaskFilters extends PaginationParams {
  project_id?: number;
  status?: TaskStatus;
  assignee_id?: number;
  priority?: TaskPriority;
}

// Insight types
export interface InsightDetails {
  root_cause: string;
  impact: string;
  suggested_actions: string[];
  affected_items?: string[];
  metrics?: Record<string, any>;
  confidence?: number;
}

export interface Insight {
  id: number;
  project_id: number;
  type: 'risk' | 'blocker';
  severity: number; // 1-5
  title: string;
  details: InsightDetails;
  created_at: string;
}

export interface InsightSummary {
  id: number;
  project_id: number;
  type: 'risk' | 'blocker';
  severity: number;
  title: string;
  created_at: string;
}

export interface InsightRunRequest {
  stale_task_days?: number;
  max_in_progress_per_assignee?: number;
  stale_pr_days?: number;
  analyze_with_llm?: boolean;
}

export interface InsightRunResponse {
  insights_created: number;
  signals_detected: number;
  insights: Insight[];
}

// Action Proposal types
export interface ActionProposal {
  id: number;
  project_id: number;
  tool_name: string;
  payload: Record<string, any>;
  rationale: string;
  confidence: number;
  status: 'proposed' | 'approved' | 'rejected' | 'executed' | 'failed';
  created_at: string;
  updated_at: string;
}

export interface ActionProposalSummary {
  id: number;
  project_id: number;
  tool_name: string;
  rationale: string;
  confidence: number;
  status: string;
  created_at: string;
}

export interface ActionProposalListResponse {
  proposals: ActionProposal[];
  total: number;
  proposed: number;
  approved: number;
  rejected: number;
  executed: number;
}

// Slack Integration types
export interface SlackMessage {
  ts: string;
  text: string;
  user?: string | null;
  user_name?: string | null;
  channel: string;
  channel_name?: string | null;
}

export interface SlackChannel {
  id: string;
  name: string;
  is_private: boolean;
  num_members?: number | null;
}

export interface ExtractedTask {
  title: string;
  description: string;
  priority: string;
  source_message_ts: string;
  source_user?: string | null;
}

export interface ExtractTasksRequest {
  messages: SlackMessage[];
  project_id: number;
}

export interface ExtractTasksResponse {
  tasks: ExtractedTask[];
  messages_processed: number;
}

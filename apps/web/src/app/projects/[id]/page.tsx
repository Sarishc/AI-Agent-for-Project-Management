/**
 * Project detail page with tabs
 */
'use client';

import { useEffect, useState } from 'react';
import { useParams } from 'next/navigation';
import Link from 'next/link';
import { toast } from 'react-hot-toast';
import { apiClient } from '@/lib/api';
import type { Project, Task, Report, TaskStatus, TaskPriority, Insight, ActionProposal } from '@/types/api';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/Tabs';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { Badge } from '@/components/ui/Badge';
import { Select } from '@/components/ui/Select';
import { EmptyState } from '@/components/ui/EmptyState';
import { InsightCard } from '@/components/insights/InsightCard';
import { ActionProposalCard } from '@/components/actions/ActionProposalCard';
import { formatRelativeTime, formatStatus, formatDate } from '@/lib/utils';
import { 
  ArrowLeft, 
  CheckCircle2, 
  Clock, 
  AlertCircle, 
  CheckCircle,
  FileText,
  AlertTriangle,
  TrendingUp,
  Sparkles,
  Activity
} from 'lucide-react';

export default function ProjectDetailPage() {
  const params = useParams();
  const projectId = parseInt(params.id as string);

  const [project, setProject] = useState<Project | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [latestReport, setLatestReport] = useState<Report | null>(null);
  const [insights, setInsights] = useState<Insight[]>([]);
  const [actionProposals, setActionProposals] = useState<ActionProposal[]>([]);
  const [loading, setLoading] = useState(true);
  const [tasksLoading, setTasksLoading] = useState(false);
  const [reportLoading, setReportLoading] = useState(false);
  const [generatingReport, setGeneratingReport] = useState(false);
  const [runningInsights, setRunningInsights] = useState(false);
  const [generatingProposals, setGeneratingProposals] = useState(false);
  const [proposalLoading, setProposalLoading] = useState<Record<number, boolean>>({});

  // Task filters
  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [priorityFilter, setPriorityFilter] = useState<string>('all');

  useEffect(() => {
    loadProjectData();
  }, [projectId]);

  const loadProjectData = async () => {
    try {
      setLoading(true);
      const [projectData, tasksData] = await Promise.all([
        apiClient.getProject(projectId),
        apiClient.getTasks({ project_id: projectId }),
      ]);
      setProject(projectData);
      setTasks(tasksData);
      
      // Try to load latest report
      try {
        const report = await apiClient.getLatestReport(projectId);
        setLatestReport(report);
      } catch (error) {
        // No report yet, that's okay
        setLatestReport(null);
      }

      // Try to load insights
      try {
        const insightsData = await apiClient.getInsights(projectId, 5);
        setInsights(insightsData);
      } catch (error) {
        // No insights yet, that's okay
        setInsights([]);
      }

      // Try to load action proposals
      try {
        const proposalsData = await apiClient.getActionProposals(projectId, 'proposed', 10);
        setActionProposals(proposalsData.proposals.filter(p => p.status === 'proposed'));
      } catch (error) {
        // No proposals yet, that's okay
        setActionProposals([]);
      }
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to load project');
    } finally {
      setLoading(false);
    }
  };

  const loadTasks = async () => {
    try {
      setTasksLoading(true);
      const filters: any = { project_id: projectId };
      if (statusFilter !== 'all') filters.status = statusFilter;
      if (priorityFilter !== 'all') filters.priority = priorityFilter;
      
      const data = await apiClient.getTasks(filters);
      setTasks(data);
    } catch (error) {
      toast.error('Failed to load tasks');
    } finally {
      setTasksLoading(false);
    }
  };

  useEffect(() => {
    if (project) {
      loadTasks();
    }
  }, [statusFilter, priorityFilter]);

  const handleGenerateReport = async () => {
    try {
      setGeneratingReport(true);
      const report = await apiClient.generateReport(projectId, 7);
      setLatestReport(report);
      toast.success('Report generated successfully!');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to generate report');
    } finally {
      setGeneratingReport(false);
    }
  };

  const handleRunInsights = async () => {
    try {
      setRunningInsights(true);
      const result = await apiClient.runInsightDetection(projectId, {
        stale_task_days: 7,
        max_in_progress_per_assignee: 5,
        stale_pr_days: 3,
        analyze_with_llm: true,
      });
      setInsights(result.insights);
      toast.success(`Generated ${result.insights_created} insight(s)!`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to run insights');
    } finally {
      setRunningInsights(false);
    }
  };

  const handleGenerateProposals = async () => {
    try {
      setGeneratingProposals(true);
      const proposals = await apiClient.proposeActions(projectId, 5);
      setActionProposals(proposals);
      toast.success(`Generated ${proposals.length} action proposal(s)!`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to generate proposals');
    } finally {
      setGeneratingProposals(false);
    }
  };

  const handleApproveProposal = async (proposalId: number) => {
    try {
      setProposalLoading(prev => ({ ...prev, [proposalId]: true }));
      const updated = await apiClient.approveAction(proposalId);
      setActionProposals(prev => prev.map(p => p.id === proposalId ? updated : p));
      toast.success('Proposal approved!');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to approve proposal');
    } finally {
      setProposalLoading(prev => ({ ...prev, [proposalId]: false }));
    }
  };

  const handleRejectProposal = async (proposalId: number) => {
    try {
      setProposalLoading(prev => ({ ...prev, [proposalId]: true }));
      const updated = await apiClient.rejectAction(proposalId);
      setActionProposals(prev => prev.filter(p => p.id !== proposalId));
      toast.success('Proposal rejected');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to reject proposal');
    } finally {
      setProposalLoading(prev => ({ ...prev, [proposalId]: false }));
    }
  };

  const handleExecuteProposal = async (proposalId: number) => {
    try {
      setProposalLoading(prev => ({ ...prev, [proposalId]: true }));
      const updated = await apiClient.executeAction(proposalId);
      setActionProposals(prev => prev.map(p => p.id === proposalId ? updated : p));
      toast.success('Action executed successfully!');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to execute action');
    } finally {
      setProposalLoading(prev => ({ ...prev, [proposalId]: false }));
    }
  };

  const getStatusBadgeVariant = (status: TaskStatus) => {
    switch (status) {
      case 'done':
        return 'success';
      case 'in_progress':
        return 'info';
      case 'blocked':
        return 'danger';
      default:
        return 'default';
    }
  };

  const getPriorityBadgeVariant = (priority: TaskPriority | null) => {
    switch (priority) {
      case 'urgent':
        return 'danger';
      case 'high':
        return 'warning';
      case 'medium':
        return 'info';
      default:
        return 'default';
    }
  };

  const tasksByStatus = {
    todo: tasks.filter(t => t.status === 'todo').length,
    in_progress: tasks.filter(t => t.status === 'in_progress').length,
    done: tasks.filter(t => t.status === 'done').length,
    blocked: tasks.filter(t => t.status === 'blocked').length,
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center min-h-[400px]">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (!project) {
    return (
      <EmptyState
        title="Project not found"
        description="The project you're looking for doesn't exist"
        action={
          <Link href="/projects">
            <Button>Back to Projects</Button>
          </Link>
        }
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-blue-50 to-purple-50 rounded-xl p-6 border border-blue-100">
        <Link 
          href="/projects" 
          className="inline-flex items-center gap-2 text-sm text-blue-600 hover:text-blue-700 hover:underline mb-4 group"
        >
          <ArrowLeft className="h-4 w-4 group-hover:-translate-x-1 transition-transform" />
          Back to Projects
        </Link>
        <div className="flex items-start justify-between">
          <div className="flex-1">
            <h1 className="text-3xl font-bold text-gray-900 mb-2">{project.name}</h1>
            {project.description && (
              <p className="text-gray-600 mb-3 max-w-3xl">{project.description}</p>
            )}
            <div className="flex items-center gap-4 text-sm text-gray-500">
              <div className="flex items-center gap-1.5">
                <Clock className="h-4 w-4" />
                <span>Last updated {formatRelativeTime(project.updated_at)}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <Tabs defaultValue="overview">
        <TabsList>
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="tasks">Tasks</TabsTrigger>
          <TabsTrigger value="reports">Reports</TabsTrigger>
        </TabsList>

        {/* Overview Tab */}
        <TabsContent value="overview">
          {/* Stats Grid */}
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
            <Card className="border-l-4 border-l-gray-400">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between mb-2">
                  <div className="p-2 bg-gray-100 rounded-lg">
                    <Clock className="h-5 w-5 text-gray-600" />
                  </div>
                </div>
                <div className="text-3xl font-bold text-gray-900">{tasksByStatus.todo}</div>
                <div className="text-sm text-gray-600 mt-1">To Do</div>
                <div className="text-xs text-gray-500 mt-2">
                  {tasks.length > 0 
                    ? `${Math.round((tasksByStatus.todo / tasks.length) * 100)}% of total`
                    : 'No tasks yet'}
                </div>
              </CardContent>
            </Card>
            <Card className="border-l-4 border-l-blue-500">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between mb-2">
                  <div className="p-2 bg-blue-100 rounded-lg">
                    <Activity className="h-5 w-5 text-blue-600" />
                  </div>
                </div>
                <div className="text-3xl font-bold text-blue-600">{tasksByStatus.in_progress}</div>
                <div className="text-sm text-gray-600 mt-1">In Progress</div>
                <div className="text-xs text-gray-500 mt-2">
                  {tasks.length > 0 
                    ? `${Math.round((tasksByStatus.in_progress / tasks.length) * 100)}% of total`
                    : 'No tasks yet'}
                </div>
              </CardContent>
            </Card>
            <Card className="border-l-4 border-l-green-500">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between mb-2">
                  <div className="p-2 bg-green-100 rounded-lg">
                    <CheckCircle2 className="h-5 w-5 text-green-600" />
                  </div>
                </div>
                <div className="text-3xl font-bold text-green-600">{tasksByStatus.done}</div>
                <div className="text-sm text-gray-600 mt-1">Done</div>
                <div className="text-xs text-gray-500 mt-2">
                  {tasks.length > 0 
                    ? `${Math.round((tasksByStatus.done / tasks.length) * 100)}% of total`
                    : 'No tasks yet'}
                </div>
              </CardContent>
            </Card>
            <Card className="border-l-4 border-l-red-500">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between mb-2">
                  <div className="p-2 bg-red-100 rounded-lg">
                    <AlertCircle className="h-5 w-5 text-red-600" />
                  </div>
                </div>
                <div className="text-3xl font-bold text-red-600">{tasksByStatus.blocked}</div>
                <div className="text-sm text-gray-600 mt-1">Blocked</div>
                <div className="text-xs text-gray-500 mt-2">
                  {tasks.length > 0 
                    ? `${Math.round((tasksByStatus.blocked / tasks.length) * 100)}% of total`
                    : 'No tasks yet'}
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Insights Section */}
          <Card className="mt-6">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-5 w-5 text-orange-600" />
                  <CardTitle>Risks & Blockers</CardTitle>
                </div>
                <Button
                  onClick={handleRunInsights}
                  isLoading={runningInsights}
                  disabled={runningInsights}
                  size="sm"
                >
                  <Sparkles className="h-4 w-4 mr-2" />
                  {runningInsights ? 'Analyzing...' : 'Run Analysis'}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {insights.length === 0 ? (
                <EmptyState
                  icon={
                    <svg className="h-12 w-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                  }
                  title="No insights yet"
                  description="Run automated analysis to detect risks and blockers"
                  action={
                    <Button onClick={handleRunInsights} isLoading={runningInsights}>
                      Run Analysis
                    </Button>
                  }
                />
              ) : (
                <div className="space-y-4">
                  {insights.map((insight) => (
                    <InsightCard key={insight.id} insight={insight} />
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          {/* Action Proposals Section */}
          <Card className="mt-6">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-purple-600" />
                  <CardTitle>Proposed Actions</CardTitle>
                </div>
                <Button
                  onClick={handleGenerateProposals}
                  isLoading={generatingProposals}
                  disabled={generatingProposals}
                  size="sm"
                >
                  <Sparkles className="h-4 w-4 mr-2" />
                  {generatingProposals ? 'Generating...' : 'Generate Proposals'}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {actionProposals.length === 0 ? (
                <EmptyState
                  icon={
                    <svg className="h-12 w-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                    </svg>
                  }
                  title="No action proposals yet"
                  description="Generate actionable proposals based on insights"
                  action={
                    <Button onClick={handleGenerateProposals} isLoading={generatingProposals}>
                      Generate Proposals
                    </Button>
                  }
                />
              ) : (
                <div className="space-y-4">
                  {actionProposals.map((proposal) => (
                    <ActionProposalCard
                      key={proposal.id}
                      proposal={proposal}
                      onApprove={() => handleApproveProposal(proposal.id)}
                      onReject={() => handleRejectProposal(proposal.id)}
                      onExecute={() => handleExecuteProposal(proposal.id)}
                      isLoading={proposalLoading[proposal.id] || false}
                    />
                  ))}
                </div>
              )}
            </CardContent>
          </Card>

          <Card className="mt-6">
            <CardHeader>
              <div className="flex items-center gap-2">
                <Activity className="h-5 w-5 text-blue-600" />
                <CardTitle>Recent Activity</CardTitle>
              </div>
            </CardHeader>
            <CardContent>
              {tasks.length === 0 ? (
                <p className="text-sm text-gray-600">No tasks yet</p>
              ) : (
                <div className="space-y-3">
                  {tasks.slice(0, 5).map((task) => (
                    <div key={task.id} className="flex items-center justify-between py-2 border-b last:border-0">
                      <div className="flex-1">
                        <div className="font-medium text-sm">{task.title}</div>
                        <div className="text-xs text-gray-500">
                          Updated {formatRelativeTime(task.updated_at)}
                        </div>
                      </div>
                      <Badge variant={getStatusBadgeVariant(task.status)}>
                        {formatStatus(task.status)}
                      </Badge>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Tasks Tab */}
        <TabsContent value="tasks">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <CheckCircle className="h-5 w-5 text-blue-600" />
                  <CardTitle>Tasks</CardTitle>
                </div>
                <div className="flex gap-2">
                  <Select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    options={[
                      { value: 'all', label: 'All Statuses' },
                      { value: 'todo', label: 'To Do' },
                      { value: 'in_progress', label: 'In Progress' },
                      { value: 'done', label: 'Done' },
                      { value: 'blocked', label: 'Blocked' },
                    ]}
                  />
                  <Select
                    value={priorityFilter}
                    onChange={(e) => setPriorityFilter(e.target.value)}
                    options={[
                      { value: 'all', label: 'All Priorities' },
                      { value: 'urgent', label: 'Urgent' },
                      { value: 'high', label: 'High' },
                      { value: 'medium', label: 'Medium' },
                      { value: 'low', label: 'Low' },
                    ]}
                  />
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {tasksLoading ? (
                <div className="flex justify-center py-8">
                  <LoadingSpinner />
                </div>
              ) : tasks.length === 0 ? (
                <EmptyState
                  title="No tasks found"
                  description="No tasks match your filters"
                />
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50 border-b">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Task
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Status
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Priority
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Assignee
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Updated
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-200">
                      {tasks.map((task) => (
                        <tr key={task.id} className="hover:bg-gray-50">
                          <td className="px-4 py-3">
                            <div className="font-medium text-sm">{task.title}</div>
                            {task.description && (
                              <div className="text-xs text-gray-500 mt-1 line-clamp-1">
                                {task.description}
                              </div>
                            )}
                          </td>
                          <td className="px-4 py-3">
                            <Badge variant={getStatusBadgeVariant(task.status)}>
                              {formatStatus(task.status)}
                            </Badge>
                          </td>
                          <td className="px-4 py-3">
                            {task.priority ? (
                              <Badge variant={getPriorityBadgeVariant(task.priority)}>
                                {formatStatus(task.priority)}
                              </Badge>
                            ) : (
                              <span className="text-sm text-gray-400">-</span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-sm">
                            {task.assignee ? task.assignee.name : (
                              <span className="text-gray-400">Unassigned</span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500">
                            {formatRelativeTime(task.updated_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        {/* Reports Tab */}
        <TabsContent value="reports">
          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <FileText className="h-5 w-5 text-blue-600" />
                  <CardTitle>AI-Generated Reports</CardTitle>
                </div>
                <Button
                  onClick={handleGenerateReport}
                  isLoading={generatingReport}
                  disabled={generatingReport}
                >
                  <Sparkles className="h-4 w-4 mr-2" />
                  {generatingReport ? 'Generating...' : 'Generate New Report'}
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              {reportLoading ? (
                <div className="flex justify-center py-8">
                  <LoadingSpinner />
                </div>
              ) : !latestReport ? (
                <EmptyState
                  icon={
                    <svg className="h-12 w-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                    </svg>
                  }
                  title="No reports yet"
                  description="Generate your first AI-powered status report"
                  action={
                    <Button onClick={handleGenerateReport} isLoading={generatingReport}>
                      Generate Report
                    </Button>
                  }
                />
              ) : (
                <div className="space-y-6">
                  <div className="flex items-center justify-between pb-4 border-b border-gray-200">
                    <div>
                      <div className="flex items-center gap-2 mb-2">
                        <FileText className="h-5 w-5 text-blue-600" />
                        <h4 className="font-semibold text-gray-900 text-lg">Latest Report</h4>
                      </div>
                      <p className="text-sm text-gray-600 mb-1">
                        Period: {formatDate(latestReport.period_start)} - {formatDate(latestReport.period_end)}
                      </p>
                      <p className="text-xs text-gray-500 flex items-center gap-1.5">
                        <Clock className="h-3.5 w-3.5" />
                        Generated {formatRelativeTime(latestReport.created_at)}
                      </p>
                    </div>
                  </div>

                  {latestReport.report.highlights.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">✨</span> Highlights
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.highlights.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-yellow-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {latestReport.report.completed.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">✅</span> Completed
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.completed.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-green-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {latestReport.report.in_progress.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">🔄</span> In Progress
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.in_progress.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-blue-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {latestReport.report.blockers.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">⚠️</span> Blockers
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.blockers.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-red-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {latestReport.report.risks.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">⚡</span> Risks
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.risks.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-orange-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {latestReport.report.next_steps.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">🎯</span> Next Steps
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.next_steps.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-purple-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {latestReport.report.questions.length > 0 && (
                    <div>
                      <h5 className="font-semibold text-gray-900 mb-2 flex items-center">
                        <span className="mr-2">❓</span> Questions
                      </h5>
                      <ul className="space-y-2">
                        {latestReport.report.questions.map((item, idx) => (
                          <li key={idx} className="text-sm text-gray-700 pl-4 border-l-2 border-gray-400">
                            {item}
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}


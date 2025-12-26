/**
 * Slack integration page for message selection and task extraction
 */
'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { toast } from 'react-hot-toast';
import { apiClient } from '@/lib/api';
import type { SlackChannel, SlackMessage, ExtractedTask, Project } from '@/types/api';
import { TaskStatus } from '@/types/api';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Select } from '@/components/ui/Select';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { EmptyState } from '@/components/ui/EmptyState';
import { Badge } from '@/components/ui/Badge';
import { formatRelativeTime, formatDate } from '@/lib/utils';

export default function SlackIntegrationPage() {
  const router = useRouter();
  
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<number | null>(null);
  const [channels, setChannels] = useState<SlackChannel[]>([]);
  const [selectedChannelId, setSelectedChannelId] = useState<string>('');
  const [messages, setMessages] = useState<SlackMessage[]>([]);
  const [selectedMessages, setSelectedMessages] = useState<Set<string>>(new Set());
  const [extractedTasks, setExtractedTasks] = useState<ExtractedTask[]>([]);
  
  const [loadingProjects, setLoadingProjects] = useState(true);
  const [loadingChannels, setLoadingChannels] = useState(false);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [extracting, setExtracting] = useState(false);
  const [creatingTasks, setCreatingTasks] = useState(false);

  useEffect(() => {
    loadProjects();
    loadChannels();
  }, []);

  const loadProjects = async () => {
    try {
      setLoadingProjects(true);
      const data = await apiClient.getProjects();
      setProjects(data);
      if (data.length > 0) {
        setSelectedProjectId(data[0].id);
      }
    } catch (error) {
      toast.error('Failed to load projects');
    } finally {
      setLoadingProjects(false);
    }
  };

  const loadChannels = async () => {
    try {
      setLoadingChannels(true);
      const data = await apiClient.listSlackChannels();
      setChannels(data);
    } catch (error) {
      toast.error('Failed to load Slack channels');
    } finally {
      setLoadingChannels(false);
    }
  };

  const loadMessages = async () => {
    if (!selectedChannelId) return;

    try {
      setLoadingMessages(true);
      const data = await apiClient.getSlackChannelMessages(selectedChannelId, 100);
      setMessages(data);
      setSelectedMessages(new Set());
      setExtractedTasks([]);
    } catch (error) {
      toast.error('Failed to load messages');
    } finally {
      setLoadingMessages(false);
    }
  };

  const toggleMessageSelection = (messageTs: string) => {
    const newSelected = new Set(selectedMessages);
    if (newSelected.has(messageTs)) {
      newSelected.delete(messageTs);
    } else {
      newSelected.add(messageTs);
    }
    setSelectedMessages(newSelected);
  };

  const handleExtractTasks = async () => {
    if (!selectedProjectId || selectedMessages.size === 0) {
      toast.error('Please select a project and at least one message');
      return;
    }

    try {
      setExtracting(true);
      const selectedMessagesList = messages.filter(m => selectedMessages.has(m.ts));
      
      const result = await apiClient.extractTasksFromMessages({
        messages: selectedMessagesList,
        project_id: selectedProjectId,
      });
      
      setExtractedTasks(result.tasks);
      toast.success(`Extracted ${result.tasks.length} task(s) from ${result.messages_processed} message(s)`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to extract tasks');
    } finally {
      setExtracting(false);
    }
  };

  const handleCreateTasks = async () => {
    if (!selectedProjectId || extractedTasks.length === 0) {
      return;
    }

    try {
      setCreatingTasks(true);
      
      for (const task of extractedTasks) {
        await apiClient.createTask({
          project_id: selectedProjectId,
          title: task.title,
          description: task.description,
          priority: task.priority as any,
          status: TaskStatus.TODO,
        });
      }
      
      toast.success(`Created ${extractedTasks.length} task(s)!`);
      
      // Redirect to project page
      router.push(`/projects/${selectedProjectId}`);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to create tasks');
    } finally {
      setCreatingTasks(false);
    }
  };

  const getPriorityBadgeVariant = (priority: string) => {
    switch (priority) {
      case 'high':
        return 'danger';
      case 'medium':
        return 'warning';
      default:
        return 'default';
    }
  };

  const selectedMessagesList = messages.filter(m => selectedMessages.has(m.ts));

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold text-gray-900">Slack Integration</h1>
        <p className="mt-1 text-sm text-gray-600">
          Select Slack messages and extract actionable tasks
        </p>
      </div>

      {/* Project Selection */}
      <Card>
        <CardHeader>
          <CardTitle>Select Project</CardTitle>
        </CardHeader>
        <CardContent>
          {loadingProjects ? (
            <LoadingSpinner />
          ) : (
            <Select
              value={selectedProjectId?.toString() || ''}
              onChange={(e) => setSelectedProjectId(parseInt(e.target.value))}
              options={projects.map(p => ({ value: p.id.toString(), label: p.name }))}
            />
          )}
        </CardContent>
      </Card>

      {/* Channel Selection */}
      <Card>
        <CardHeader>
          <CardTitle>Select Channel</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex gap-2">
            <Select
              value={selectedChannelId}
              onChange={(e) => {
                setSelectedChannelId(e.target.value);
                setMessages([]);
                setSelectedMessages(new Set());
                setExtractedTasks([]);
              }}
              options={[
                { value: '', label: 'Select a channel...' },
                ...channels.map(c => ({ value: c.id, label: `${c.name} ${c.is_private ? '(private)' : ''}` }))
              ]}
            />
            {selectedChannelId && (
              <Button onClick={loadMessages} isLoading={loadingMessages}>
                Load Messages
              </Button>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Messages List */}
      {messages.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>
                Messages ({selectedMessages.size} selected)
              </CardTitle>
              <Button
                onClick={handleExtractTasks}
                disabled={selectedMessages.size === 0 || !selectedProjectId || extracting}
                isLoading={extracting}
              >
                Extract Tasks
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-3 max-h-96 overflow-y-auto">
              {messages.map((message) => {
                const isSelected = selectedMessages.has(message.ts);
                const timestamp = parseFloat(message.ts) * 1000;
                
                return (
                  <div
                    key={message.ts}
                    onClick={() => toggleMessageSelection(message.ts)}
                    className={`p-4 border rounded-lg cursor-pointer transition-colors ${
                      isSelected ? 'border-blue-500 bg-blue-50' : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <div className="flex items-start gap-3">
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => toggleMessageSelection(message.ts)}
                        onClick={(e) => e.stopPropagation()}
                        className="mt-1"
                      />
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="font-medium text-sm">
                            {message.user_name || message.user || 'Unknown'}
                          </span>
                          <span className="text-xs text-gray-500">
                            {formatDate(new Date(timestamp))} • {formatRelativeTime(new Date(timestamp))}
                          </span>
                        </div>
                        <p className="text-sm text-gray-700 whitespace-pre-wrap">
                          {message.text}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Extracted Tasks */}
      {extractedTasks.length > 0 && (
        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Extracted Tasks ({extractedTasks.length})</CardTitle>
              <Button
                onClick={handleCreateTasks}
                isLoading={creatingTasks}
                disabled={creatingTasks}
              >
                Create Tasks
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {extractedTasks.map((task, idx) => (
                <div key={idx} className="p-4 border border-gray-200 rounded-lg">
                  <div className="flex items-start justify-between mb-2">
                    <h4 className="font-semibold text-lg">{task.title}</h4>
                    <Badge variant={getPriorityBadgeVariant(task.priority)}>
                      {task.priority}
                    </Badge>
                  </div>
                  <p className="text-sm text-gray-600 mb-2">{task.description}</p>
                  <div className="text-xs text-gray-500">
                    From message: {formatRelativeTime(new Date(parseFloat(task.source_message_ts) * 1000))}
                    {task.source_user && ` • User: ${task.source_user}`}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Empty States */}
      {messages.length === 0 && selectedChannelId && !loadingMessages && (
        <EmptyState
          title="No messages loaded"
          description="Click 'Load Messages' to fetch messages from the selected channel"
        />
      )}

      {selectedMessages.size === 0 && messages.length > 0 && (
        <EmptyState
          title="No messages selected"
          description="Select messages by clicking on them, then click 'Extract Tasks'"
        />
      )}
    </div>
  );
}


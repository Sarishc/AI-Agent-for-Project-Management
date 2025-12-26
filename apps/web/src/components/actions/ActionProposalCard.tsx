/**
 * Action proposal display card component
 */
import { ActionProposal } from '@/types/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { formatRelativeTime } from '@/lib/utils';

interface ActionProposalCardProps {
  proposal: ActionProposal;
  onApprove?: () => void;
  onReject?: () => void;
  onExecute?: () => void;
  isLoading?: boolean;
}

export function ActionProposalCard({
  proposal,
  onApprove,
  onReject,
  onExecute,
  isLoading = false,
}: ActionProposalCardProps) {
  const getStatusBadgeVariant = (status: string) => {
    switch (status) {
      case 'proposed':
        return 'info';
      case 'approved':
        return 'success';
      case 'rejected':
        return 'default';
      case 'executed':
        return 'success';
      case 'failed':
        return 'danger';
      default:
        return 'default';
    }
  };

  const getToolIcon = (toolName: string) => {
    switch (toolName) {
      case 'assign_task':
        return (
          <svg className="h-5 w-5 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
        );
      case 'comment_pr':
        return (
          <svg className="h-5 w-5 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
          </svg>
        );
      case 'request_clarification':
        return (
          <svg className="h-5 w-5 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        );
      default:
        return null;
    }
  };

  const getToolDisplayName = (toolName: string) => {
    switch (toolName) {
      case 'assign_task':
        return 'Assign Task';
      case 'comment_pr':
        return 'Comment on PR';
      case 'request_clarification':
        return 'Request Clarification';
      default:
        return toolName;
    }
  };

  const formatPayload = (payload: Record<string, any>) => {
    if (payload.task_id) {
      return `Task #${payload.task_id}`;
    }
    return JSON.stringify(payload, null, 2);
  };

  return (
    <Card className="border-l-4 border-l-blue-500">
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-start gap-3">
            {getToolIcon(proposal.tool_name)}
            <div className="flex-1">
              <CardTitle className="text-base">{getToolDisplayName(proposal.tool_name)}</CardTitle>
              <p className="text-xs text-gray-500 mt-1">
                {formatRelativeTime(proposal.created_at)}
              </p>
            </div>
          </div>
          <div className="flex flex-col items-end gap-2">
            <Badge variant={getStatusBadgeVariant(proposal.status)}>
              {proposal.status}
            </Badge>
            <div className="text-xs text-gray-500">
              Confidence: {Math.round(proposal.confidence * 100)}%
            </div>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div>
            <h5 className="text-sm font-semibold text-gray-700 mb-1">Rationale</h5>
            <p className="text-sm text-gray-600">{proposal.rationale}</p>
          </div>

          <div>
            <h5 className="text-sm font-semibold text-gray-700 mb-1">Details</h5>
            <p className="text-sm text-gray-600 font-mono bg-gray-50 p-2 rounded">
              {formatPayload(proposal.payload)}
            </p>
          </div>

          {proposal.status === 'proposed' && (
            <div className="flex gap-2 pt-2">
              <Button
                size="sm"
                variant="primary"
                onClick={onApprove}
                disabled={isLoading}
              >
                Approve
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={onReject}
                disabled={isLoading}
              >
                Reject
              </Button>
            </div>
          )}

          {proposal.status === 'approved' && (
            <div className="pt-2">
              <Button
                size="sm"
                variant="primary"
                onClick={onExecute}
                disabled={isLoading}
                isLoading={isLoading}
              >
                Execute
              </Button>
            </div>
          )}

          {proposal.status === 'executed' && (
            <div className="text-sm text-green-600 font-medium">
              ✓ Action executed successfully
            </div>
          )}

          {proposal.status === 'failed' && (
            <div className="text-sm text-red-600 font-medium">
              ✗ Action execution failed
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}


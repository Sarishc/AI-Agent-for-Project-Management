/**
 * Insight display card component
 */
import { Insight } from '@/types/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { formatRelativeTime } from '@/lib/utils';

interface InsightCardProps {
  insight: Insight;
  onExpand?: () => void;
}

export function InsightCard({ insight, onExpand }: InsightCardProps) {
  const getSeverityColor = (severity: number) => {
    if (severity >= 4) return 'danger';
    if (severity >= 3) return 'warning';
    return 'info';
  };

  const getTypeIcon = (type: string) => {
    if (type === 'blocker') {
      return (
        <svg className="h-5 w-5 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
        </svg>
      );
    }
    return (
      <svg className="h-5 w-5 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
      </svg>
    );
  };

  return (
    <Card
      hover
      className={`cursor-pointer ${
        insight.type === 'blocker' ? 'border-l-4 border-l-red-500' : 'border-l-4 border-l-yellow-500'
      }`}
      onClick={onExpand}
    >
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-start gap-3">
            {getTypeIcon(insight.type)}
            <div className="flex-1">
              <CardTitle className="text-base">{insight.title}</CardTitle>
              <p className="text-xs text-gray-500 mt-1">
                {formatRelativeTime(insight.created_at)}
              </p>
            </div>
          </div>
          <div className="flex flex-col items-end gap-1">
            <Badge variant={getSeverityColor(insight.severity)}>
              Severity {insight.severity}/5
            </Badge>
            <Badge variant={insight.type === 'blocker' ? 'danger' : 'warning'}>
              {insight.type}
            </Badge>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          <div>
            <h5 className="text-sm font-semibold text-gray-700 mb-1">Root Cause</h5>
            <p className="text-sm text-gray-600">{insight.details.root_cause}</p>
          </div>
          
          <div>
            <h5 className="text-sm font-semibold text-gray-700 mb-1">Impact</h5>
            <p className="text-sm text-gray-600">{insight.details.impact}</p>
          </div>

          {insight.details.suggested_actions && insight.details.suggested_actions.length > 0 && (
            <div>
              <h5 className="text-sm font-semibold text-gray-700 mb-1">Suggested Actions</h5>
              <ul className="text-sm text-gray-600 list-disc pl-5 space-y-1">
                {insight.details.suggested_actions.slice(0, 3).map((action, idx) => (
                  <li key={idx}>{action}</li>
                ))}
                {insight.details.suggested_actions.length > 3 && (
                  <li className="text-blue-600">+ {insight.details.suggested_actions.length - 3} more...</li>
                )}
              </ul>
            </div>
          )}

          {insight.details.confidence && (
            <div className="text-xs text-gray-500">
              Confidence: {Math.round(insight.details.confidence * 100)}%
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}


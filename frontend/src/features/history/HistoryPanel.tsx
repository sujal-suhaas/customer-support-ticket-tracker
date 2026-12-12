import { useQuery } from '@tanstack/react-query'
import { fetchHistory, type HistoryField } from '../../api/history'
import { formatLocalDateTime } from '../../lib/dates'

interface HistoryPanelProps {
  ticketId: number
  userId: number
}

const FIELD_LABELS: Record<HistoryField, string> = {
  status: 'Status',
  priority: 'Priority',
  category: 'Category',
  assignee: 'Assignee',
}

function displayValue(value: string | null): string {
  return value ?? 'Unassigned'
}

export function HistoryPanel({ ticketId, userId }: HistoryPanelProps) {
  const historyQuery = useQuery({
    queryKey: ['history', ticketId, userId],
    queryFn: ({ signal }) => fetchHistory(ticketId, signal),
    retry: false,
  })

  const entries = historyQuery.data ?? []

  return (
    <section
      aria-labelledby="history-heading"
      className="mt-6 rounded-lg border border-slate-200 bg-white p-4 sm:p-6"
    >
      <h2 className="text-lg font-semibold tracking-tight" id="history-heading">
        History
      </h2>

      {historyQuery.isPending ? (
        <p className="mt-3 text-sm text-slate-600" role="status">
          {'Loading history\u2026'}
        </p>
      ) : historyQuery.isError ? (
        <p className="mt-3 text-sm text-red-700" role="alert">
          Could not load history.
        </p>
      ) : entries.length === 0 ? (
        <p className="mt-3 text-sm text-slate-600">No changes.</p>
      ) : (
        <ol className="mt-3 space-y-3">
          {entries.map((entry) => (
            <li
              className="border-t border-slate-100 pt-3 first:border-0 first:pt-0"
              key={entry.id}
            >
              <p className="break-words text-sm leading-6 text-slate-700">
                <span className="font-medium text-slate-900">
                  {FIELD_LABELS[entry.field]}:
                </span>{' '}
                {displayValue(entry.old_value)} {'->'} {displayValue(entry.new_value)}
              </p>
              <div className="mt-1 flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <span className="text-xs text-slate-600">{entry.changed_by.name}</span>
                <time className="text-xs text-slate-600" dateTime={entry.changed_at}>
                  {formatLocalDateTime(entry.changed_at)}
                </time>
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}

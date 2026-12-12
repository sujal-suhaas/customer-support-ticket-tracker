import { useQuery } from '@tanstack/react-query'
import {
  fetchAnalytics,
  type AnalyticsResponse,
} from '../api/analytics'
import { CATEGORIES, STATUSES } from '../api/tickets'

interface AnalyticsRow {
  label: string
  count: number
}

function statusRows(data: AnalyticsResponse): AnalyticsRow[] {
  const counts = new Map(data.by_status.map((row) => [row.status, row.count]))
  return STATUSES.map((status) => ({
    label: status,
    count: counts.get(status) ?? 0,
  }))
}

function categoryRows(data: AnalyticsResponse): AnalyticsRow[] {
  const counts = new Map(data.by_category.map((row) => [row.category, row.count]))
  return CATEGORIES.map((category) => ({
    label: category,
    count: counts.get(category) ?? 0,
  }))
}

function AnalyticsList({
  rows,
  total,
}: {
  rows: AnalyticsRow[]
  total: number
}) {
  return (
    <ul className="mt-3 space-y-4">
      {rows.map((row) => {
        const width = total > 0 ? `${(row.count / total) * 100}%` : '0%'
        return (
          <li key={row.label}>
            <div className="flex items-baseline justify-between gap-4">
              <span className="text-sm font-medium text-slate-700">{row.label}</span>
              <span className="text-sm tabular-nums text-slate-600">{row.count}</span>
            </div>
            <div
              className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200"
              aria-hidden="true"
            >
              <div
                className="h-full rounded-full bg-slate-700"
                style={{ width }}
              />
            </div>
          </li>
        )
      })}
    </ul>
  )
}

export function AnalyticsPage() {
  const analyticsQuery = useQuery({
    queryKey: ['analytics'],
    queryFn: ({ signal }) => fetchAnalytics(signal),
  })

  if (analyticsQuery.isPending) {
    return (
      <p className="text-sm text-slate-600" role="status">
        Loading analytics…
      </p>
    )
  }

  if (analyticsQuery.isError) {
    return (
      <p className="text-sm text-red-700" role="alert">
        Could not load analytics.
      </p>
    )
  }

  const data = analyticsQuery.data

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-semibold tracking-tight">Analytics</h1>
      <p className="mt-2 text-sm text-slate-600">
        Total: <span className="font-medium tabular-nums text-slate-900">{data.total}</span>
      </p>

      {data.total === 0 ? (
        <p className="mt-6 text-sm text-slate-600" role="status">
          No tickets.
        </p>
      ) : (
        <div className="mt-8 space-y-8">
          <section aria-labelledby="by-status-heading">
            <h2 className="text-lg font-semibold" id="by-status-heading">
              By status
            </h2>
            <AnalyticsList rows={statusRows(data)} total={data.total} />
          </section>

          <section aria-labelledby="by-category-heading">
            <h2 className="text-lg font-semibold" id="by-category-heading">
              By category
            </h2>
            <AnalyticsList rows={categoryRows(data)} total={data.total} />
          </section>
        </div>
      )}
    </div>
  )
}

import { apiRequest } from './client'
import type { Category, Status } from './tickets'

export interface StatusAnalyticsRow {
  status: Status
  count: number
}

export interface CategoryAnalyticsRow {
  category: Category
  count: number
}

export interface AnalyticsResponse {
  total: number
  by_status: StatusAnalyticsRow[]
  by_category: CategoryAnalyticsRow[]
}

export async function fetchAnalytics(signal?: AbortSignal): Promise<AnalyticsResponse> {
  return apiRequest<AnalyticsResponse>('/api/analytics', { signal })
}

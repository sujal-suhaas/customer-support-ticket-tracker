import { apiRequest } from './client'

export type HistoryField = 'status' | 'priority' | 'category' | 'assignee'

export interface HistoryActor {
  id: number
  name: string
}

export interface HistoryEntry {
  id: number
  field: HistoryField
  old_value: string | null
  new_value: string | null
  changed_by: HistoryActor
  changed_at: string
}

interface HistoryListResponse {
  items: HistoryEntry[]
}

export async function fetchHistory(
  ticketId: number,
  signal?: AbortSignal,
): Promise<HistoryEntry[]> {
  const response = await apiRequest<HistoryListResponse>(
    `/api/tickets/${ticketId}/history`,
    { signal },
  )
  return response.items
}

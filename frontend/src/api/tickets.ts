import { apiRequest } from './client'

export const STATUSES = [
  'Open',
  'In Progress',
  'Awaiting Customer',
  'Resolved',
  'Closed',
] as const
export type Status = (typeof STATUSES)[number]

export const PRIORITIES = ['Low', 'Medium', 'High', 'Urgent'] as const
export type Priority = (typeof PRIORITIES)[number]

export const CATEGORIES = ['Billing', 'Technical', 'Account', 'General'] as const
export type Category = (typeof CATEGORIES)[number]

export const STATUS_TRANSITIONS: Record<Status, readonly Status[]> = {
  Open: ['In Progress'],
  'In Progress': ['Awaiting Customer', 'Resolved'],
  'Awaiting Customer': ['In Progress', 'Resolved'],
  Resolved: ['Closed', 'In Progress'],
  Closed: [],
}

export interface UserRef {
  id: number
  name: string
}

export interface CustomerRef extends UserRef {
  email: string
}

export type AgentOption = UserRef

export interface TicketSummary {
  id: number
  title: string
  customer: CustomerRef
  assignee: UserRef | null
  priority: Priority
  status: Status
  category: Category
  created_at: string
  updated_at: string
}

export interface TicketDetail extends TicketSummary {
  description: string
  created_by: UserRef
}

export interface TicketListResponse {
  items: TicketSummary[]
  total: number
  page: number
  page_size: number
}

export interface TicketListQuery {
  q?: string
  status?: Status
  priority?: Priority
  category?: Category
  assignee?: string
  page?: number
}

export interface CreateTicketInput {
  title: string
  description: string
  customer_name?: string
  customer_email: string
  priority: Priority
  category: Category
  assignee_id?: number | null
}

export interface TicketUpdateInput {
  title?: string
  description?: string
  priority?: Priority
  category?: Category
  assignee_id?: number | null
  status?: Status
}

export interface CreateTicketResponse {
  ticket: TicketDetail
  temporary_password: string | null
}

interface AgentListResponse {
  items: AgentOption[]
}

export async function fetchTickets(
  query: TicketListQuery,
  signal?: AbortSignal,
): Promise<TicketListResponse> {
  const search = new URLSearchParams()
  if (query.q) search.set('q', query.q)
  if (query.status) search.set('status', query.status)
  if (query.priority) search.set('priority', query.priority)
  if (query.category) search.set('category', query.category)
  if (query.assignee) search.set('assignee', query.assignee)
  if (query.page !== undefined) search.set('page', String(query.page))

  const queryString = search.toString()
  const suffix = queryString ? `?${queryString}` : ''
  return apiRequest<TicketListResponse>(`/api/tickets${suffix}`, { signal })
}

export async function fetchTicket(id: number, signal?: AbortSignal): Promise<TicketDetail> {
  return apiRequest<TicketDetail>(`/api/tickets/${id}`, { signal })
}

export async function createTicket(input: CreateTicketInput): Promise<CreateTicketResponse> {
  return apiRequest<CreateTicketResponse>('/api/tickets', {
    method: 'POST',
    body: JSON.stringify(input),
  })
}

export async function updateTicket(
  id: number,
  input: TicketUpdateInput,
): Promise<TicketDetail> {
  return apiRequest<TicketDetail>(`/api/tickets/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(input),
  })
}

export async function fetchAgents(signal?: AbortSignal): Promise<AgentOption[]> {
  const response = await apiRequest<AgentListResponse>('/api/agents', { signal })
  return response.items
}

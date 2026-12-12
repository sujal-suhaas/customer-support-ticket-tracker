import { useCallback, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import {
  CATEGORIES,
  PRIORITIES,
  STATUSES,
  type Category,
  type Priority,
  type Status,
} from '../../api/tickets'

export interface TicketListParams {
  q: string
  status: Status | ''
  priority: Priority | ''
  category: Category | ''
  assignee: string
  page: number
}

export type TicketFilterKey = 'status' | 'priority' | 'category' | 'assignee'

function includes<T extends string>(values: readonly T[], value: string): value is T {
  return values.includes(value as T)
}

function parseParams(searchParams: URLSearchParams, isAgent: boolean): TicketListParams {
  const statusValue = searchParams.get('status') ?? ''
  const priorityValue = isAgent ? searchParams.get('priority') ?? '' : ''
  const categoryValue = isAgent ? searchParams.get('category') ?? '' : ''
  const assigneeValue = isAgent ? searchParams.get('assignee') ?? '' : ''
  const pageValue = Number(searchParams.get('page') ?? '1')

  return {
    q: isAgent ? (searchParams.get('q') ?? '').trim().slice(0, 200) : '',
    status: includes(STATUSES, statusValue) ? statusValue : '',
    priority: includes(PRIORITIES, priorityValue) ? priorityValue : '',
    category: includes(CATEGORIES, categoryValue) ? categoryValue : '',
    assignee:
      assigneeValue === 'unassigned' || /^[1-9]\d*$/.test(assigneeValue)
        ? assigneeValue
        : '',
    page: Number.isInteger(pageValue) && pageValue >= 1 ? pageValue : 1,
  }
}

function serializeParams(params: TicketListParams, isAgent: boolean): URLSearchParams {
  const next = new URLSearchParams()
  if (params.q) next.set('q', params.q)
  if (params.status) next.set('status', params.status)
  if (isAgent) {
    if (params.priority) next.set('priority', params.priority)
    if (params.category) next.set('category', params.category)
    if (params.assignee) next.set('assignee', params.assignee)
  }
  if (params.page > 1) next.set('page', String(params.page))
  return next
}

export function useTicketListParams(isAgent: boolean) {
  const [searchParams, setSearchParams] = useSearchParams()
  const params = useMemo(() => parseParams(searchParams, isAgent), [searchParams, isAgent])
  const [searchInput, setSearchInput] = useState(params.q)

  useEffect(() => {
    setSearchInput(params.q)
  }, [params.q])

  const setFilter = useCallback(
    (key: TicketFilterKey, value: string) => {
      const next: TicketListParams = { ...params, page: 1 }
      if (key === 'status') {
        next.status = includes(STATUSES, value) ? value : ''
      } else if (key === 'priority') {
        next.priority = includes(PRIORITIES, value) ? value : ''
      } else if (key === 'category') {
        next.category = includes(CATEGORIES, value) ? value : ''
      } else {
        next.assignee =
          value === 'unassigned' || /^[1-9]\d*$/.test(value) ? value : ''
      }
      setSearchParams(serializeParams(next, isAgent))
    },
    [isAgent, params, setSearchParams],
  )

  const setPage = useCallback(
    (page: number, options?: { replace?: boolean }) => {
      const normalized = Number.isInteger(page) && page >= 1 ? page : 1
      setSearchParams(serializeParams({ ...params, page: normalized }, isAgent), {
        replace: options?.replace ?? false,
      })
    },
    [isAgent, params, setSearchParams],
  )

  useEffect(() => {
    if (!isAgent) {
      return
    }
    const nextQuery = searchInput.trim().slice(0, 200)
    if (nextQuery === params.q) {
      return
    }
    const timer = window.setTimeout(() => {
      setSearchParams(serializeParams({ ...params, q: nextQuery, page: 1 }, true))
    }, 300)
    return () => window.clearTimeout(timer)
  }, [isAgent, params, searchInput, setSearchParams])

  return {
    params,
    searchInput,
    setSearchInput,
    setFilter,
    setPage,
  }
}
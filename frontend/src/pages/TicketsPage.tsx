import { useEffect, useMemo } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  fetchAgents,
  fetchTickets,
  type TicketListQuery,
} from '../api/tickets'
import { useAuth } from '../auth/AuthProvider'
import { Pagination } from '../features/tickets/Pagination'
import { TicketFilters } from '../features/tickets/TicketFilters'
import { TicketTable } from '../features/tickets/TicketTable'
import { useTicketListParams } from '../features/tickets/useTicketListParams'

export function TicketsPage() {
  const { user } = useAuth()
  const isAgent = user?.role === 'agent'
  const { params, searchInput, setSearchInput, setFilter, setPage } =
    useTicketListParams(isAgent)

  const query = useMemo<TicketListQuery>(
    () => ({
      q: params.q || undefined,
      status: params.status || undefined,
      priority: params.priority || undefined,
      category: params.category || undefined,
      assignee: params.assignee || undefined,
      page: params.page,
    }),
    [params],
  )

  const ticketsQuery = useQuery({
    queryKey: ['tickets', user?.id, query],
    queryFn: ({ signal }) => fetchTickets(query, signal),
    enabled: user !== null,
  })

  const agentsQuery = useQuery({
    queryKey: ['agents', user?.id],
    queryFn: ({ signal }) => fetchAgents(signal),
    enabled: isAgent,
  })

  const totalPages = ticketsQuery.data
    ? Math.max(1, Math.ceil(ticketsQuery.data.total / ticketsQuery.data.page_size))
    : 1

  useEffect(() => {
    if (!ticketsQuery.data) {
      return
    }
    if (ticketsQuery.data.total === 0 && params.page !== 1) {
      setPage(1, { replace: true })
      return
    }
    if (params.page > totalPages) {
      setPage(totalPages, { replace: true })
    }
  }, [params.page, setPage, ticketsQuery.data, totalPages])

  if (!user) {
    return null
  }

  return (
    <div>
      {isAgent && (
        <div className="mb-4">
          <Link
            className="inline-flex min-h-11 items-center rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-800"
            to="/tickets/new"
          >
            New ticket
          </Link>
        </div>
      )}

      <TicketFilters
        isAgent={isAgent}
        params={params}
        searchValue={searchInput}
        agents={agentsQuery.data ?? []}
        onSearchChange={setSearchInput}
        onFilterChange={setFilter}
      />

      {ticketsQuery.isPending ? (
        <p className="text-sm text-slate-600" role="status">
          Loading tickets…
        </p>
      ) : ticketsQuery.isError ? (
        <p className="text-sm text-red-700" role="alert">
          Could not load tickets.
        </p>
      ) : ticketsQuery.data && ticketsQuery.data.items.length > 0 ? (
        <>
          <TicketTable tickets={ticketsQuery.data.items} showCustomer={isAgent} />
          <Pagination
            page={params.page}
            total={ticketsQuery.data.total}
            pageSize={ticketsQuery.data.page_size}
            onPageChange={(page) => setPage(page)}
          />
        </>
      ) : (
        <p className="text-sm text-slate-600" role="status">
          No tickets.
        </p>
      )}
    </div>
  )
}

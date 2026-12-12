import { useQuery } from '@tanstack/react-query'
import { useParams } from 'react-router-dom'
import { ApiError } from '../api/client'
import { fetchTicket, type TicketDetail } from '../api/tickets'
import { useAuth } from '../auth/AuthProvider'
import { DetailItem } from '../components/DetailItem'
import { PriorityBadge } from '../components/PriorityBadge'
import { StatusBadge } from '../components/StatusBadge'
import { HistoryPanel } from '../features/history/HistoryPanel'
import { NotesPanel } from '../features/notes/NotesPanel'
import { TicketEditForm } from '../features/tickets/TicketEditForm'
import { formatLocalDateTime } from '../lib/dates'

function parseTicketId(value: string | undefined): number | null {
  if (!value || !/^[1-9]\d*$/.test(value)) {
    return null
  }
  const id = Number(value)
  return Number.isSafeInteger(id) ? id : null
}

function StatusLine({ message, isError = false }: { message: string; isError?: boolean }) {
  return (
    <p
      className={`text-sm ${isError ? 'text-red-700' : 'text-slate-600'}`}
      role={isError ? 'alert' : 'status'}
    >
      {message}
    </p>
  )
}

function CustomerTicketView({ ticket }: { ticket: TicketDetail }) {
  return (
    <article className="rounded-lg border border-slate-200 bg-white p-4 sm:p-6">
      <h1 className="break-words text-2xl font-semibold tracking-tight">{ticket.title}</h1>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <StatusBadge status={ticket.status} />
        <PriorityBadge priority={ticket.priority} />
      </div>

      <p className="mt-4 whitespace-pre-wrap break-words text-sm leading-6 text-slate-700">
        {ticket.description}
      </p>

      <dl className="mt-6 grid grid-cols-1 gap-x-6 gap-y-4 border-t border-slate-200 pt-4 sm:grid-cols-2">
        <DetailItem label="Category">{ticket.category}</DetailItem>
        <DetailItem label="Assignee">{ticket.assignee?.name ?? 'Unassigned'}</DetailItem>
        <DetailItem label="Created">
          <time dateTime={ticket.created_at}>{formatLocalDateTime(ticket.created_at)}</time>
        </DetailItem>
        <DetailItem label="Updated">
          <time dateTime={ticket.updated_at}>{formatLocalDateTime(ticket.updated_at)}</time>
        </DetailItem>
      </dl>
    </article>
  )
}

export function TicketDetailPage() {
  const { user } = useAuth()
  const { id } = useParams()
  const ticketId = parseTicketId(id)

  const ticketQuery = useQuery({
    queryKey: ['ticket', ticketId, user?.id],
    queryFn: ({ signal }) => fetchTicket(ticketId as number, signal),
    enabled: user !== null && ticketId !== null,
    retry: false,
  })

  if (!user) {
    return null
  }

  if (ticketId === null) {
    return <StatusLine message="Ticket not found." isError />
  }

  if (ticketQuery.isPending) {
    return <StatusLine message={'Loading ticket\u2026'} />
  }

  if (ticketQuery.isError) {
    const notFound =
      ticketQuery.error instanceof ApiError && ticketQuery.error.status === 404
    return (
      <StatusLine
        message={notFound ? 'Ticket not found.' : 'Could not load ticket.'}
        isError
      />
    )
  }

  const ticket = ticketQuery.data

  return (
    <div className="max-w-3xl">
      {user.role === 'agent' ? (
        <>
          <h1 className="sr-only">{ticket.title}</h1>
          <TicketEditForm key={ticket.id} ticket={ticket} userId={user.id} />
          <NotesPanel ticketId={ticket.id} userId={user.id} />
          <HistoryPanel ticketId={ticket.id} userId={user.id} />
        </>
      ) : (
        <CustomerTicketView ticket={ticket} />
      )}
    </div>
  )
}

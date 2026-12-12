import { Link } from 'react-router-dom'
import type { TicketSummary } from '../../api/tickets'
import { PriorityBadge } from '../../components/PriorityBadge'
import { StatusBadge } from '../../components/StatusBadge'

const dateFormatter = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

const headerClass =
  'whitespace-nowrap px-4 py-3 text-xs font-semibold uppercase tracking-wide text-slate-600'
const cellClass = 'px-4 py-3 align-top'

function formatDate(value: string): string {
  return dateFormatter.format(new Date(value))
}

interface TicketTableProps {
  tickets: TicketSummary[]
  showCustomer: boolean
}

export function TicketTable({ tickets, showCustomer }: TicketTableProps) {
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
        <thead className="bg-slate-50">
          <tr>
            <th className={headerClass} scope="col">
              Title
            </th>
            {showCustomer && (
              <th className={`${headerClass} hidden md:table-cell`} scope="col">
                Customer
              </th>
            )}
            <th className={`${headerClass} hidden md:table-cell`} scope="col">
              Assignee
            </th>
            <th className={headerClass} scope="col">
              Priority
            </th>
            <th className={headerClass} scope="col">
              Status
            </th>
            <th className={`${headerClass} hidden lg:table-cell`} scope="col">
              Category
            </th>
            <th className={headerClass} scope="col">
              Updated
            </th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {tickets.map((ticket) => (
            <tr key={ticket.id}>
              <td className={cellClass}>
                <Link
                  className="font-medium text-blue-700 underline-offset-2 hover:underline"
                  to={`/tickets/${ticket.id}`}
                >
                  {ticket.title}
                </Link>
              </td>
              {showCustomer && (
                <td className={`${cellClass} hidden whitespace-nowrap text-slate-600 md:table-cell`}>
                  {ticket.customer.name}
                </td>
              )}
              <td className={`${cellClass} hidden whitespace-nowrap text-slate-600 md:table-cell`}>
                {ticket.assignee?.name ?? 'Unassigned'}
              </td>
              <td className={`${cellClass} whitespace-nowrap`}>
                <PriorityBadge priority={ticket.priority} />
              </td>
              <td className={`${cellClass} whitespace-nowrap`}>
                <StatusBadge status={ticket.status} />
              </td>
              <td className={`${cellClass} hidden whitespace-nowrap text-slate-600 lg:table-cell`}>
                {ticket.category}
              </td>
              <td className={`${cellClass} whitespace-nowrap text-slate-600`}>
                {formatDate(ticket.updated_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
import {
  CATEGORIES,
  PRIORITIES,
  STATUSES,
  type AgentOption,
} from '../../api/tickets'
import type { TicketFilterKey, TicketListParams } from './useTicketListParams'

interface TicketFiltersProps {
  isAgent: boolean
  params: TicketListParams
  searchValue: string
  agents: AgentOption[]
  onSearchChange: (value: string) => void
  onFilterChange: (key: TicketFilterKey, value: string) => void
}

const labelClass = 'text-sm font-medium text-slate-700'
const controlClass =
  'min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 text-sm text-slate-900 shadow-sm'

export function TicketFilters({
  isAgent,
  params,
  searchValue,
  agents,
  onSearchChange,
  onFilterChange,
}: TicketFiltersProps) {
  return (
    <div
      className={
        isAgent
          ? 'mb-6 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-5'
          : 'mb-6 grid max-w-xs grid-cols-1 gap-4'
      }
    >
      {isAgent && (
        <div className="flex flex-col gap-1.5">
          <label className={labelClass} htmlFor="ticket-search">
            Search
          </label>
          <input
            className={controlClass}
            id="ticket-search"
            type="search"
            value={searchValue}
            maxLength={200}
            autoComplete="off"
            onChange={(event) => onSearchChange(event.target.value)}
          />
        </div>
      )}

      <div className="flex flex-col gap-1.5">
        <label className={labelClass} htmlFor="ticket-status">
          Status
        </label>
        <select
          className={controlClass}
          id="ticket-status"
          value={params.status}
          onChange={(event) => onFilterChange('status', event.target.value)}
        >
          <option value="">All</option>
          {STATUSES.map((status) => (
            <option key={status} value={status}>
              {status}
            </option>
          ))}
        </select>
      </div>

      {isAgent && (
        <>
          <div className="flex flex-col gap-1.5">
            <label className={labelClass} htmlFor="ticket-priority">
              Priority
            </label>
            <select
              className={controlClass}
              id="ticket-priority"
              value={params.priority}
              onChange={(event) => onFilterChange('priority', event.target.value)}
            >
              <option value="">All</option>
              {PRIORITIES.map((priority) => (
                <option key={priority} value={priority}>
                  {priority}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className={labelClass} htmlFor="ticket-category">
              Category
            </label>
            <select
              className={controlClass}
              id="ticket-category"
              value={params.category}
              onChange={(event) => onFilterChange('category', event.target.value)}
            >
              <option value="">All</option>
              {CATEGORIES.map((category) => (
                <option key={category} value={category}>
                  {category}
                </option>
              ))}
            </select>
          </div>

          <div className="flex flex-col gap-1.5">
            <label className={labelClass} htmlFor="ticket-assignee">
              Assignee
            </label>
            <select
              className={controlClass}
              id="ticket-assignee"
              value={params.assignee}
              onChange={(event) => onFilterChange('assignee', event.target.value)}
            >
              <option value="">All</option>
              <option value="unassigned">Unassigned</option>
              {agents.map((agent) => (
                <option key={agent.id} value={String(agent.id)}>
                  {agent.name}
                </option>
              ))}
            </select>
          </div>
        </>
      )}
    </div>
  )
}
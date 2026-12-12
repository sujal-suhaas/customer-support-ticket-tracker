import type { Status } from '../api/tickets'

const tones: Record<Status, string> = {
  Open: 'bg-slate-100 text-slate-800 ring-slate-300',
  'In Progress': 'bg-blue-100 text-blue-900 ring-blue-300',
  'Awaiting Customer': 'bg-amber-100 text-amber-900 ring-amber-300',
  Resolved: 'bg-green-100 text-green-900 ring-green-300',
  Closed: 'bg-zinc-100 text-zinc-800 ring-zinc-300',
}

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span
      className={`inline-flex whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${tones[status]}`}
    >
      {status}
    </span>
  )
}
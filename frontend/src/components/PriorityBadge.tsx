import type { Priority } from '../api/tickets'

const tones: Record<Priority, string> = {
  Low: 'bg-slate-100 text-slate-800 ring-slate-300',
  Medium: 'bg-blue-100 text-blue-900 ring-blue-300',
  High: 'bg-amber-100 text-amber-900 ring-amber-300',
  Urgent: 'bg-red-100 text-red-900 ring-red-300',
}

export function PriorityBadge({ priority }: { priority: Priority }) {
  return (
    <span
      className={`inline-flex whitespace-nowrap rounded-full px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${tones[priority]}`}
    >
      {priority}
    </span>
  )
}
import { Link, Outlet } from 'react-router-dom'

export function AppShell() {
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex min-h-16 w-full max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <span className="text-lg font-semibold tracking-tight">
            Ticket Tracker
          </span>
          <nav aria-label="Primary">
            <Link
              className="inline-flex min-h-11 items-center text-sm font-medium text-slate-700 underline-offset-4 hover:text-slate-950 hover:underline"
              to="/tickets"
            >
              Tickets
            </Link>
          </nav>
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">
        <Outlet />
      </main>
    </div>
  )
}

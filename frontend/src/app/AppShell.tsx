import { useState } from 'react'
import { Link, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthProvider'

export function AppShell() {
  const { user, status, logout } = useAuth()
  const navigate = useNavigate()
  const [signingOut, setSigningOut] = useState(false)

  async function handleSignOut() {
    if (signingOut) {
      return
    }
    setSigningOut(true)
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex min-h-16 w-full max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3 sm:px-6">
          <span className="text-lg font-semibold tracking-tight">
            Ticket Tracker
          </span>
          {status === 'authenticated' && user && (
            <>
              <nav
                aria-label="Primary"
                className="flex flex-wrap items-center gap-x-5 gap-y-2"
              >
                <Link
                  className="inline-flex min-h-11 items-center text-sm font-medium text-slate-700 underline-offset-4 hover:text-slate-950 hover:underline"
                  to="/tickets"
                >
                  Tickets
                </Link>
                {user.role === 'agent' && (
                  <Link
                    className="inline-flex min-h-11 items-center text-sm font-medium text-slate-700 underline-offset-4 hover:text-slate-950 hover:underline"
                    to="/analytics"
                  >
                    Analytics
                  </Link>
                )}
              </nav>
              <div className="flex flex-wrap items-center gap-x-4 gap-y-2 sm:ml-auto">
                <span className="break-all text-sm text-slate-600">{user.name}</span>
                <button
                  className="inline-flex min-h-11 items-center rounded-md border border-slate-300 bg-white px-3 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
                  type="button"
                  onClick={handleSignOut}
                  disabled={signingOut}
                >
                  Sign out
                </button>
              </div>
            </>
          )}
        </div>
      </header>
      <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:px-6">
        <Outlet />
      </main>
    </div>
  )
}

import { createBrowserRouter } from 'react-router-dom'
import { AppShell } from './AppShell'
import { DefaultRedirect, PublicOnlyRoute, RequireAuth, RequireRole } from '../auth/guards'
import { AnalyticsPage } from '../pages/AnalyticsPage'
import { LoginPage } from '../pages/LoginPage'
import { NewTicketPage } from '../pages/NewTicketPage'
import { TicketDetailPage } from '../pages/TicketDetailPage'
import { TicketsPage } from '../pages/TicketsPage'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      {
        index: true,
        element: <DefaultRedirect />,
      },
      {
        path: 'login',
        element: (
          <PublicOnlyRoute>
            <LoginPage />
          </PublicOnlyRoute>
        ),
      },
      {
        path: 'tickets',
        element: (
          <RequireAuth>
            <TicketsPage />
          </RequireAuth>
        ),
      },
      {
        path: 'tickets/new',
        element: (
          <RequireRole role="agent">
            <NewTicketPage />
          </RequireRole>
        ),
      },
      {
        path: 'tickets/:id',
        element: (
          <RequireAuth>
            <TicketDetailPage />
          </RequireAuth>
        ),
      },
      {
        path: 'analytics',
        element: (
          <RequireRole role="agent">
            <AnalyticsPage />
          </RequireRole>
        ),
      },
      {
        path: '*',
        element: <DefaultRedirect />,
      },
    ],
  },
])

import { createBrowserRouter } from 'react-router-dom'
import { AppShell } from './AppShell'
import { DefaultRedirect, PublicOnlyRoute, RequireAuth } from '../auth/guards'
import { LoginPage } from '../pages/LoginPage'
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
        path: 'tickets/:id',
        element: (
          <RequireAuth>
            <TicketDetailPage />
          </RequireAuth>
        ),
      },
      {
        path: '*',
        element: <DefaultRedirect />,
      },
    ],
  },
])

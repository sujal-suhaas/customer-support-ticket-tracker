import { Navigate, createBrowserRouter } from 'react-router-dom'
import { AppShell } from './AppShell'
import { LoginPage } from '../pages/LoginPage'
import { TicketsPage } from '../pages/TicketsPage'

export const router = createBrowserRouter([
  {
    path: '/',
    element: <AppShell />,
    children: [
      {
        index: true,
        element: <Navigate replace to="/tickets" />,
      },
      {
        path: 'login',
        element: <LoginPage />,
      },
      {
        path: 'tickets',
        element: <TicketsPage />,
      },
    ],
  },
])

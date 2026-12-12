import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from './AuthProvider'

function LoadingLine() {
  return (
    <p className="text-sm text-slate-600" role="status">
      Loading…
    </p>
  )
}

function AuthErrorLine() {
  return (
    <p className="text-sm text-red-700" role="alert">
      Something went wrong.
    </p>
  )
}

export function RequireAuth({ children }: { children: ReactNode }) {
  const { status } = useAuth()

  if (status === 'loading') {
    return <LoadingLine />
  }
  if (status === 'error') {
    return <AuthErrorLine />
  }
  if (status === 'unauthenticated') {
    return <Navigate replace to="/login" />
  }
  return <>{children}</>
}

export function PublicOnlyRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth()

  if (status === 'loading') {
    return <LoadingLine />
  }
  if (status === 'error') {
    return <AuthErrorLine />
  }
  if (status === 'authenticated') {
    return <Navigate replace to="/tickets" />
  }
  return <>{children}</>
}

export function DefaultRedirect() {
  const { status } = useAuth()

  if (status === 'loading') {
    return <LoadingLine />
  }
  if (status === 'error') {
    return <AuthErrorLine />
  }
  return <Navigate replace to={status === 'authenticated' ? '/tickets' : '/login'} />
}

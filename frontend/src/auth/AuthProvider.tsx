import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { ApiError, SESSION_EXPIRED_EVENT } from '../api/client'
import {
  fetchCurrentUser,
  login as loginRequest,
  logout as logoutRequest,
  type User,
} from '../api/auth'

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated' | 'error'

interface AuthContextValue {
  user: User | null
  status: AuthStatus
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [status, setStatus] = useState<AuthStatus>('loading')

  useEffect(() => {
    const handleExpiredSession = () => {
      setUser(null)
      setStatus('unauthenticated')
    }

    window.addEventListener(SESSION_EXPIRED_EVENT, handleExpiredSession)
    return () => {
      window.removeEventListener(SESSION_EXPIRED_EVENT, handleExpiredSession)
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    fetchCurrentUser()
      .then((currentUser) => {
        if (!cancelled) {
          setUser(currentUser)
          setStatus('authenticated')
        }
      })
      .catch((error: unknown) => {
        if (cancelled) {
          return
        }
        setUser(null)
        setStatus(error instanceof ApiError && error.status === 401 ? 'unauthenticated' : 'error')
      })

    return () => {
      cancelled = true
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const currentUser = await loginRequest(email, password)
    setUser(currentUser)
    setStatus('authenticated')
  }, [])

  const logout = useCallback(async () => {
    try {
      await logoutRequest()
    } catch {
      // The cookie is HttpOnly, so local sign-out still proceeds if the request fails.
    }
    setUser(null)
    setStatus('unauthenticated')
  }, [])

  const value = useMemo(
    () => ({ user, status, login, logout }),
    [user, status, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (context === null) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}

import { apiRequest } from './client'

export type UserRole = 'agent' | 'customer'

export interface User {
  id: number
  name: string
  email: string
  role: UserRole
}

interface AuthResponse {
  user: User
}

export async function fetchCurrentUser(): Promise<User> {
  const response = await apiRequest<AuthResponse>('/api/auth/me')
  return response.user
}

export async function login(email: string, password: string): Promise<User> {
  const response = await apiRequest<AuthResponse>('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ email, password }),
  })
  return response.user
}

export async function logout(): Promise<void> {
  await apiRequest<void>('/api/auth/logout', { method: 'POST' })
}

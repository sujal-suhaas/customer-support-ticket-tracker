import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import { useAuth } from '../auth/AuthProvider'

type LoginField = 'email' | 'password'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState<Partial<Record<LoginField, string>>>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFieldErrors({})
    setFormError(null)
    setSubmitting(true)

    try {
      await login(email, password)
      navigate('/tickets', { replace: true })
    } catch (error: unknown) {
      if (error instanceof ApiError && error.code === 'invalid_credentials') {
        setFormError('Invalid email or password.')
      } else if (error instanceof ApiError && error.code === 'validation_error' && error.fields) {
        const nextErrors: Partial<Record<LoginField, string>> = {}
        if (error.fields.email) {
          nextErrors.email = error.fields.email
        }
        if (error.fields.password) {
          nextErrors.password = error.fields.password
        }
        if (Object.keys(nextErrors).length > 0) {
          setFieldErrors(nextErrors)
        } else {
          setFormError('Something went wrong.')
        }
      } else {
        setFormError('Something went wrong.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="mx-auto w-full max-w-sm py-6">
      <form
        className="space-y-5 rounded-lg border border-slate-200 bg-white p-6"
        onSubmit={handleSubmit}
      >
        <div>
          <label className="block text-sm font-medium text-slate-700" htmlFor="email">
            Email
          </label>
          <input
            className="mt-1 block min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 focus:border-blue-600"
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            required
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            aria-invalid={fieldErrors.email ? true : undefined}
            aria-describedby={fieldErrors.email ? 'email-error' : undefined}
          />
          {fieldErrors.email && (
            <p className="mt-1 text-sm text-red-700" id="email-error" role="alert">
              {fieldErrors.email}
            </p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium text-slate-700" htmlFor="password">
            Password
          </label>
          <input
            className="mt-1 block min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 focus:border-blue-600"
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            aria-invalid={fieldErrors.password ? true : undefined}
            aria-describedby={fieldErrors.password ? 'password-error' : undefined}
          />
          {fieldErrors.password && (
            <p className="mt-1 text-sm text-red-700" id="password-error" role="alert">
              {fieldErrors.password}
            </p>
          )}
        </div>

        {formError && (
          <p className="text-sm text-red-700" aria-live="polite">
            {formError}
          </p>
        )}

        <button
          className="inline-flex min-h-11 w-full items-center justify-center rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
          type="submit"
          disabled={submitting}
        >
          Sign in
        </button>
      </form>
    </section>
  )
}

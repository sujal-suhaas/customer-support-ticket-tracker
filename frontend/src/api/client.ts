type ErrorFields = Record<string, string>

export const SESSION_EXPIRED_EVENT = 'session-expired'

interface ErrorPayload {
  code?: string
  message?: string
  fields?: ErrorFields
}

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly fields?: ErrorFields

  constructor(status: number, code: string, message: string, fields?: ErrorFields) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
  }
}

function readErrorPayload(body: unknown): ErrorPayload {
  if (typeof body !== 'object' || body === null || !('error' in body)) {
    return {}
  }

  const envelope = (body as { error?: unknown }).error
  if (typeof envelope !== 'object' || envelope === null) {
    return {}
  }

  const record = envelope as Record<string, unknown>
  const payload: ErrorPayload = {}

  if (typeof record.code === 'string') {
    payload.code = record.code
  }
  if (typeof record.message === 'string') {
    payload.message = record.message
  }
  if (typeof record.fields === 'object' && record.fields !== null) {
    const fields: ErrorFields = {}
    for (const [key, value] of Object.entries(record.fields)) {
      if (typeof value === 'string') {
        fields[key] = value
      }
    }
    payload.fields = fields
  }

  return payload
}

async function parseBody(response: Response): Promise<unknown> {
  const text = await response.text()
  if (!text) {
    return null
  }

  try {
    return JSON.parse(text) as unknown
  } catch {
    return null
  }
}

export async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  headers.set('Accept', 'application/json')
  if (init.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  let response: Response
  try {
    response = await fetch(path, {
      ...init,
      headers,
      credentials: 'same-origin',
    })
  } catch {
    throw new ApiError(0, 'network_error', 'Something went wrong.')
  }

  if (response.status === 204) {
    return undefined as T
  }

  const body = await parseBody(response)
  if (!response.ok) {
    const payload = readErrorPayload(body)
    if (
      response.status === 401 &&
      payload.code === 'unauthenticated' &&
      typeof window !== 'undefined'
    ) {
      window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
    }
    throw new ApiError(
      response.status,
      payload.code ?? 'internal_error',
      payload.message ?? 'Something went wrong.',
      payload.fields,
    )
  }

  return body as T
}

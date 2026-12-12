import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../../api/client'
import {
  CATEGORIES,
  PRIORITIES,
  STATUS_TRANSITIONS,
  fetchAgents,
  updateTicket,
  type Category,
  type Priority,
  type Status,
  type TicketDetail,
  type TicketUpdateInput,
} from '../../api/tickets'
import { DetailItem } from '../../components/DetailItem'
import { formatLocalDateTime } from '../../lib/dates'

const FIELD_NAMES = [
  'title',
  'description',
  'priority',
  'category',
  'assignee_id',
  'status',
] as const

type FieldName = (typeof FIELD_NAMES)[number]
type FieldErrors = Partial<Record<FieldName, string>>

interface FormValues {
  title: string
  description: string
  priority: Priority
  category: Category
  assigneeId: string
  status: Status
}

const errorKeyByField: Record<keyof FormValues, FieldName> = {
  title: 'title',
  description: 'description',
  priority: 'priority',
  category: 'category',
  assigneeId: 'assignee_id',
  status: 'status',
}

function valuesFromTicket(ticket: TicketDetail): FormValues {
  return {
    title: ticket.title,
    description: ticket.description,
    priority: ticket.priority,
    category: ticket.category,
    assigneeId: ticket.assignee ? String(ticket.assignee.id) : '',
    status: ticket.status,
  }
}

function validate(values: FormValues): FieldErrors {
  const errors: FieldErrors = {}
  const title = values.title.trim()
  const description = values.description.trim()

  if (!title) {
    errors.title = 'Title is required.'
  } else if (title.length > 200) {
    errors.title = 'Title must be 200 characters or fewer.'
  }

  if (!description) {
    errors.description = 'Description is required.'
  } else if (description.length > 10000) {
    errors.description = 'Description must be 10,000 characters or fewer.'
  }

  return errors
}

const labelClass = 'block text-sm font-medium text-slate-700'
const controlClass =
  'mt-1 block min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 focus:border-blue-600'

function FieldError({ id, children }: { id: string; children: string }) {
  return (
    <p className="mt-1 text-sm text-red-700" id={id} role="alert">
      {children}
    </p>
  )
}

interface TicketEditFormProps {
  ticket: TicketDetail
  userId: number
}

export function TicketEditForm({ ticket, userId }: TicketEditFormProps) {
  const queryClient = useQueryClient()
  const [values, setValues] = useState<FormValues>(() => valuesFromTicket(ticket))
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [saved, setSaved] = useState(false)
  const [dirtyFields, setDirtyFields] = useState<Set<keyof FormValues>>(
    () => new Set(),
  )

  const agentsQuery = useQuery({
    queryKey: ['agents', userId],
    queryFn: ({ signal }) => fetchAgents(signal),
  })

  const mutation = useMutation({
    mutationFn: (input: TicketUpdateInput) => updateTicket(ticket.id, input),
    onSuccess: (updated) => {
      queryClient.setQueryData(['ticket', updated.id, userId], updated)
      void queryClient.invalidateQueries({ queryKey: ['tickets'] })
      void queryClient.invalidateQueries({ queryKey: ['history', updated.id] })
      setValues(valuesFromTicket(updated))
      setDirtyFields(new Set())
      setFieldErrors({})
      setFormError(null)
      setSaved(true)
    },
    onError: (error) => {
      setSaved(false)
      setFormError('Could not save changes.')

      if (error instanceof ApiError && error.code === 'validation_error' && error.fields) {
        const serverErrors: FieldErrors = {}
        for (const field of FIELD_NAMES) {
          const message = error.fields[field]
          if (message) {
            serverErrors[field] = message
          }
        }
        setFieldErrors(serverErrors)
      } else {
        setFieldErrors({})
      }
    },
  })

  function setField<K extends keyof FormValues>(key: K, value: FormValues[K]) {
    setValues((current) => ({ ...current, [key]: value }))
    setDirtyFields((current) => {
      const next = new Set(current)
      next.add(key)
      return next
    })
    setSaved(false)
    setFormError(null)

    const errorKey = errorKeyByField[key]
    setFieldErrors((current) => {
      if (!current[errorKey]) {
        return current
      }
      const next = { ...current }
      delete next[errorKey]
      return next
    })
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (mutation.isPending) {
      return
    }

    setSaved(false)
    setFormError(null)

    const nextErrors = validate(values)
    setFieldErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) {
      return
    }

    const changes: TicketUpdateInput = {}
    const title = values.title.trim()
    const description = values.description.trim()
    const assigneeId = values.assigneeId ? Number(values.assigneeId) : null
    const currentAssigneeId = ticket.assignee?.id ?? null

    if (dirtyFields.has('title') && title !== ticket.title) {
      changes.title = title
    }
    if (dirtyFields.has('description') && description !== ticket.description) {
      changes.description = description
    }
    if (dirtyFields.has('priority') && values.priority !== ticket.priority) {
      changes.priority = values.priority
    }
    if (dirtyFields.has('category') && values.category !== ticket.category) {
      changes.category = values.category
    }
    if (dirtyFields.has('assigneeId') && assigneeId !== currentAssigneeId) {
      changes.assignee_id = assigneeId
    }
    if (dirtyFields.has('status') && values.status !== ticket.status) {
      changes.status = values.status
    }

    if (Object.keys(changes).length === 0) {
      setSaved(true)
      return
    }

    mutation.mutate(changes)
  }

  const statusOptions = [ticket.status, ...STATUS_TRANSITIONS[ticket.status]]
  const agents = agentsQuery.data ?? (ticket.assignee ? [ticket.assignee] : [])

  return (
    <article className="rounded-lg border border-slate-200 bg-white p-4 sm:p-6">
      <form className="space-y-5" noValidate onSubmit={handleSubmit}>
        <div>
          <label className={labelClass} htmlFor="title">
            Title
          </label>
          <input
            className={controlClass}
            id="title"
            name="title"
            type="text"
            maxLength={200}
            value={values.title}
            onChange={(event) => setField('title', event.target.value)}
            aria-invalid={fieldErrors.title ? true : undefined}
            aria-describedby={fieldErrors.title ? 'title-error' : undefined}
          />
          {fieldErrors.title && <FieldError id="title-error">{fieldErrors.title}</FieldError>}
        </div>

        <div>
          <label className={labelClass} htmlFor="description">
            Description
          </label>
          <textarea
            className={controlClass}
            id="description"
            name="description"
            rows={6}
            maxLength={10000}
            value={values.description}
            onChange={(event) => setField('description', event.target.value)}
            aria-invalid={fieldErrors.description ? true : undefined}
            aria-describedby={fieldErrors.description ? 'description-error' : undefined}
          />
          {fieldErrors.description && (
            <FieldError id="description-error">{fieldErrors.description}</FieldError>
          )}
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div>
            <label className={labelClass} htmlFor="priority">
              Priority
            </label>
            <select
              className={controlClass}
              id="priority"
              name="priority"
              value={values.priority}
              onChange={(event) => setField('priority', event.target.value as Priority)}
              aria-invalid={fieldErrors.priority ? true : undefined}
              aria-describedby={fieldErrors.priority ? 'priority-error' : undefined}
            >
              {PRIORITIES.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
            {fieldErrors.priority && (
              <FieldError id="priority-error">{fieldErrors.priority}</FieldError>
            )}
          </div>

          <div>
            <label className={labelClass} htmlFor="category">
              Category
            </label>
            <select
              className={controlClass}
              id="category"
              name="category"
              value={values.category}
              onChange={(event) => setField('category', event.target.value as Category)}
              aria-invalid={fieldErrors.category ? true : undefined}
              aria-describedby={fieldErrors.category ? 'category-error' : undefined}
            >
              {CATEGORIES.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
            {fieldErrors.category && (
              <FieldError id="category-error">{fieldErrors.category}</FieldError>
            )}
          </div>

          <div>
            <label className={labelClass} htmlFor="assignee">
              Assignee
            </label>
            <select
              className={controlClass}
              id="assignee"
              name="assignee"
              value={values.assigneeId}
              onChange={(event) => setField('assigneeId', event.target.value)}
              aria-invalid={fieldErrors.assignee_id ? true : undefined}
              aria-describedby={fieldErrors.assignee_id ? 'assignee-error' : undefined}
            >
              <option value="">Unassigned</option>
              {agents.map((agent) => (
                <option key={agent.id} value={String(agent.id)}>
                  {agent.name}
                </option>
              ))}
            </select>
            {fieldErrors.assignee_id && (
              <FieldError id="assignee-error">{fieldErrors.assignee_id}</FieldError>
            )}
          </div>

          <div>
            <label className={labelClass} htmlFor="status">
              Status
            </label>
            <select
              className={controlClass}
              id="status"
              name="status"
              value={values.status}
              onChange={(event) => setField('status', event.target.value as Status)}
              aria-invalid={fieldErrors.status ? true : undefined}
              aria-describedby={fieldErrors.status ? 'status-error' : undefined}
            >
              {statusOptions.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </select>
            {fieldErrors.status && (
              <FieldError id="status-error">{fieldErrors.status}</FieldError>
            )}
          </div>
        </div>

        <div className="min-h-5">
          {saved && (
            <p aria-live="polite" className="text-sm text-green-800" role="status">
              Saved.
            </p>
          )}
          {formError && (
            <p aria-live="polite" className="text-sm text-red-700" role="alert">
              {formError}
            </p>
          )}
        </div>

        <button
          className="inline-flex min-h-11 items-center justify-center rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
          type="submit"
          disabled={mutation.isPending}
        >
          Save changes
        </button>
      </form>

      <dl className="mt-6 grid grid-cols-1 gap-x-6 gap-y-4 border-t border-slate-200 pt-4 sm:grid-cols-2">
        <DetailItem label="Customer">
          <span className="block">{ticket.customer.name}</span>
          <span className="block break-all text-slate-600">{ticket.customer.email}</span>
        </DetailItem>
        <DetailItem label="Created">
          <time dateTime={ticket.created_at}>{formatLocalDateTime(ticket.created_at)}</time>
        </DetailItem>
        <DetailItem label="Updated">
          <time dateTime={ticket.updated_at}>{formatLocalDateTime(ticket.updated_at)}</time>
        </DetailItem>
      </dl>
    </article>
  )
}

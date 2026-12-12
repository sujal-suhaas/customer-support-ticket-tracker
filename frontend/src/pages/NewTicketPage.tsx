import { useState, type FormEvent } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError } from '../api/client'
import {
  CATEGORIES,
  PRIORITIES,
  createTicket,
  fetchAgents,
  type Category,
  type CreateTicketInput,
  type Priority,
} from '../api/tickets'
import { useAuth } from '../auth/AuthProvider'
import { NewCustomerAccountPanel } from '../features/tickets/NewCustomerAccountPanel'

const FIELD_NAMES = [
  'title',
  'description',
  'customer_name',
  'customer_email',
  'priority',
  'category',
  'assignee_id',
] as const

type FieldName = (typeof FIELD_NAMES)[number]
type FieldErrors = Partial<Record<FieldName, string>>

interface NewCustomerAccount {
  email: string
  password: string
  ticketId: number
}

const labelClass = 'block text-sm font-medium text-slate-700'
const controlClass =
  'mt-1 block min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 focus:border-blue-600'

function validate(
  title: string,
  description: string,
  customerName: string,
  customerEmail: string,
): FieldErrors {
  const errors: FieldErrors = {}
  const trimmedTitle = title.trim()
  const trimmedDescription = description.trim()
  const trimmedName = customerName.trim()
  const trimmedEmail = customerEmail.trim()

  if (!trimmedTitle) {
    errors.title = 'Title is required.'
  } else if (trimmedTitle.length > 200) {
    errors.title = 'Title must be 200 characters or fewer.'
  }

  if (!trimmedDescription) {
    errors.description = 'Description is required.'
  } else if (trimmedDescription.length > 10000) {
    errors.description = 'Description must be 10,000 characters or fewer.'
  }

  if (trimmedName.length > 200) {
    errors.customer_name = 'Customer name must be 200 characters or fewer.'
  }

  if (!trimmedEmail) {
    errors.customer_email = 'Customer email is required.'
  } else if (trimmedEmail.length > 254) {
    errors.customer_email = 'Customer email must be 254 characters or fewer.'
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
    errors.customer_email = 'Enter a valid email.'
  }

  return errors
}

function FieldError({ id, children }: { id: string; children: string }) {
  return (
    <p className="mt-1 text-sm text-red-700" id={id} role="alert">
      {children}
    </p>
  )
}

export function NewTicketPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [customerName, setCustomerName] = useState('')
  const [customerEmail, setCustomerEmail] = useState('')
  const [priority, setPriority] = useState<Priority>('Medium')
  const [category, setCategory] = useState<Category>('Billing')
  const [assignee, setAssignee] = useState('')
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({})
  const [formError, setFormError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [newAccount, setNewAccount] = useState<NewCustomerAccount | null>(null)

  const agentsQuery = useQuery({
    queryKey: ['agents', user?.id],
    queryFn: ({ signal }) => fetchAgents(signal),
    enabled: user?.role === 'agent',
  })

  function resetForm() {
    setTitle('')
    setDescription('')
    setCustomerName('')
    setCustomerEmail('')
    setPriority('Medium')
    setCategory('Billing')
    setAssignee('')
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (submitting) {
      return
    }

    setFieldErrors({})
    setFormError(null)

    const nextErrors = validate(title, description, customerName, customerEmail)
    if (Object.keys(nextErrors).length > 0) {
      setFieldErrors(nextErrors)
      return
    }

    setSubmitting(true)
    const input: CreateTicketInput = {
      title: title.trim(),
      description: description.trim(),
      customer_email: customerEmail.trim(),
      priority,
      category,
      assignee_id: assignee ? Number(assignee) : null,
    }
    const name = customerName.trim()
    if (name) {
      input.customer_name = name
    }

    try {
      const result = await createTicket(input)
      if (result.temporary_password) {
        setNewAccount({
          email: result.ticket.customer.email,
          password: result.temporary_password,
          ticketId: result.ticket.id,
        })
        resetForm()
      } else {
        navigate(`/tickets/${result.ticket.id}`, { replace: true })
      }
    } catch (error: unknown) {
      setFormError('Could not create ticket.')
      if (error instanceof ApiError && error.code === 'validation_error' && error.fields) {
        const serverErrors: FieldErrors = {}
        for (const field of FIELD_NAMES) {
          const message = error.fields[field]
          if (message) {
            serverErrors[field] = message
          }
        }
        setFieldErrors(serverErrors)
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-3xl">
      <h1 className="text-2xl font-semibold tracking-tight">New ticket</h1>

      {newAccount && (
        <NewCustomerAccountPanel
          email={newAccount.email}
          password={newAccount.password}
          ticketId={newAccount.ticketId}
        />
      )}

      <form
        className="mt-4 space-y-5 rounded-lg border border-slate-200 bg-white p-4 sm:p-6"
        noValidate
        onSubmit={handleSubmit}
      >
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
            value={title}
            onChange={(event) => setTitle(event.target.value)}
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
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            aria-invalid={fieldErrors.description ? true : undefined}
            aria-describedby={fieldErrors.description ? 'description-error' : undefined}
          />
          {fieldErrors.description && (
            <FieldError id="description-error">{fieldErrors.description}</FieldError>
          )}
        </div>

        <div>
          <label className={labelClass} htmlFor="customer_name">
            Customer name
          </label>
          <input
            className={controlClass}
            id="customer_name"
            name="customer_name"
            type="text"
            maxLength={200}
            autoComplete="name"
            value={customerName}
            onChange={(event) => setCustomerName(event.target.value)}
            aria-invalid={fieldErrors.customer_name ? true : undefined}
            aria-describedby={fieldErrors.customer_name ? 'customer-name-error' : undefined}
          />
          {fieldErrors.customer_name && (
            <FieldError id="customer-name-error">{fieldErrors.customer_name}</FieldError>
          )}
        </div>

        <div>
          <label className={labelClass} htmlFor="customer_email">
            Customer email
          </label>
          <input
            className={controlClass}
            id="customer_email"
            name="customer_email"
            type="email"
            maxLength={254}
            autoComplete="email"
            value={customerEmail}
            onChange={(event) => setCustomerEmail(event.target.value)}
            aria-invalid={fieldErrors.customer_email ? true : undefined}
            aria-describedby={fieldErrors.customer_email ? 'customer-email-error' : undefined}
          />
          {fieldErrors.customer_email && (
            <FieldError id="customer-email-error">{fieldErrors.customer_email}</FieldError>
          )}
        </div>

        <div>
          <label className={labelClass} htmlFor="priority">
            Priority
          </label>
          <select
            className={controlClass}
            id="priority"
            name="priority"
            value={priority}
            onChange={(event) => setPriority(event.target.value as Priority)}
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
            value={category}
            onChange={(event) => setCategory(event.target.value as Category)}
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
            value={assignee}
            onChange={(event) => setAssignee(event.target.value)}
            aria-invalid={fieldErrors.assignee_id ? true : undefined}
            aria-describedby={fieldErrors.assignee_id ? 'assignee-error' : undefined}
          >
            <option value="">Unassigned</option>
            {agentsQuery.data?.map((agent) => (
              <option key={agent.id} value={String(agent.id)}>
                {agent.name}
              </option>
            ))}
          </select>
          {fieldErrors.assignee_id && (
            <FieldError id="assignee-error">{fieldErrors.assignee_id}</FieldError>
          )}
        </div>

        {formError && (
          <p className="text-sm text-red-700" aria-live="polite">
            {formError}
          </p>
        )}

        <div className="flex flex-col gap-3 sm:flex-row">
          <button
            className="inline-flex min-h-11 items-center justify-center rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
            type="submit"
            disabled={submitting}
          >
            Create ticket
          </button>
          <Link
            className="inline-flex min-h-11 items-center justify-center rounded-md border border-slate-300 bg-white px-4 text-sm font-medium text-slate-700 hover:bg-slate-50"
            to="/tickets"
          >
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}

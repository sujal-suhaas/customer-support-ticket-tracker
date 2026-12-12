import { useState } from 'react'
import { Link } from 'react-router-dom'

async function copyText(text: string): Promise<boolean> {
  if (navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text)
      return true
    } catch {
      // Fall through to the legacy path.
    }
  }

  const textarea = document.createElement('textarea')
  textarea.value = text
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)
  textarea.select()

  try {
    return document.execCommand('copy')
  } catch {
    return false
  } finally {
    document.body.removeChild(textarea)
  }
}

interface NewCustomerAccountPanelProps {
  email: string
  password: string
  ticketId: number
}

export function NewCustomerAccountPanel({
  email,
  password,
  ticketId,
}: NewCustomerAccountPanelProps) {
  const [copied, setCopied] = useState(false)

  async function handleCopy() {
    if (await copyText(password)) {
      setCopied(true)
    }
  }

  return (
    <section
      aria-live="polite"
      className="mt-4 rounded-lg border border-slate-200 bg-white p-4 sm:p-6"
    >
      <h2 className="text-lg font-semibold tracking-tight">New customer account</h2>
      <p className="mt-2 break-all text-sm text-slate-700">{email}</p>

      <div className="mt-4">
        <p className="text-sm font-medium text-slate-700">Temporary password</p>
        <code className="mt-1 block break-all rounded-md bg-slate-100 px-3 py-2 text-sm text-slate-900">
          {password}
        </code>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2">
        <button
          className="inline-flex min-h-11 items-center rounded-md border border-slate-300 bg-white px-3 text-sm font-medium text-slate-700 hover:bg-slate-50"
          type="button"
          onClick={handleCopy}
        >
          {copied ? 'Copied.' : 'Copy'}
        </button>
        <span className="text-sm text-slate-600">Shown once.</span>
      </div>

      <Link
        className="mt-4 inline-flex min-h-11 items-center text-sm font-medium text-slate-900 underline underline-offset-4 hover:text-slate-700"
        to={`/tickets/${ticketId}`}
      >
        View ticket
      </Link>
    </section>
  )
}

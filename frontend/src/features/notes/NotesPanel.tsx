import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { ApiError } from '../../api/client'
import { createNote, fetchNotes, type Note } from '../../api/notes'
import { formatLocalDateTime } from '../../lib/dates'

interface NotesPanelProps {
  ticketId: number
  userId: number
}

function noteQueryKey(ticketId: number, userId: number) {
  return ['notes', ticketId, userId] as const
}

export function NotesPanel({ ticketId, userId }: NotesPanelProps) {
  const queryClient = useQueryClient()
  const [body, setBody] = useState('')
  const [fieldError, setFieldError] = useState<string | null>(null)
  const [addError, setAddError] = useState<string | null>(null)

  const notesQuery = useQuery({
    queryKey: noteQueryKey(ticketId, userId),
    queryFn: ({ signal }) => fetchNotes(ticketId, signal),
    retry: false,
  })

  const mutation = useMutation({
    mutationFn: (noteBody: string) => createNote(ticketId, noteBody),
    onSuccess: (note) => {
      queryClient.setQueryData<Note[]>(noteQueryKey(ticketId, userId), (current) =>
        current ? [...current, note] : [note],
      )
      void queryClient.invalidateQueries({ queryKey: noteQueryKey(ticketId, userId) })
      setBody('')
      setFieldError(null)
      setAddError(null)
    },
    onError: (error) => {
      setAddError('Could not add note.')
      if (error instanceof ApiError && error.fields?.body) {
        setFieldError(error.fields.body)
      } else {
        setFieldError(null)
      }
    },
  })

  function handleBodyChange(value: string) {
    setBody(value)
    setFieldError(null)
    setAddError(null)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (mutation.isPending) {
      return
    }

    const trimmedBody = body.trim()
    setAddError(null)
    if (!trimmedBody) {
      setFieldError('Note is required.')
      return
    }

    setFieldError(null)
    mutation.mutate(trimmedBody)
  }

  const notes = notesQuery.data ?? []

  return (
    <section
      aria-labelledby="notes-heading"
      className="mt-6 rounded-lg border border-slate-200 bg-white p-4 sm:p-6"
    >
      <h2 className="text-lg font-semibold tracking-tight" id="notes-heading">
        Notes
      </h2>

      {notesQuery.isPending ? (
        <p className="mt-3 text-sm text-slate-600" role="status">
          {'Loading notes\u2026'}
        </p>
      ) : notesQuery.isError ? (
        <p className="mt-3 text-sm text-red-700" role="alert">
          Could not load notes.
        </p>
      ) : notes.length === 0 ? (
        <p className="mt-3 text-sm text-slate-600">No notes.</p>
      ) : (
        <ol className="mt-3 space-y-3">
          {notes.map((note) => (
            <li className="border-t border-slate-100 pt-3 first:border-0 first:pt-0" key={note.id}>
              <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                <span className="text-sm font-medium text-slate-900">{note.author.name}</span>
                <time className="text-xs text-slate-600" dateTime={note.created_at}>
                  {formatLocalDateTime(note.created_at)}
                </time>
              </div>
              <p className="mt-1 whitespace-pre-wrap break-words text-sm leading-6 text-slate-700">
                {note.body}
              </p>
            </li>
          ))}
        </ol>
      )}

      <form className="mt-4 space-y-3" noValidate onSubmit={handleSubmit}>
        <div>
          <label className="block text-sm font-medium text-slate-700" htmlFor="note-body">
            Note
          </label>
          <textarea
            aria-describedby={fieldError ? 'note-body-error' : undefined}
            aria-invalid={fieldError ? true : undefined}
            className="mt-1 block min-h-11 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-base text-slate-900 focus:border-blue-600"
            id="note-body"
            maxLength={10000}
            name="body"
            rows={3}
            value={body}
            onChange={(event) => handleBodyChange(event.target.value)}
          />
          {fieldError && (
            <p className="mt-1 text-sm text-red-700" id="note-body-error" role="alert">
              {fieldError}
            </p>
          )}
        </div>

        <div className="min-h-5">
          {addError && (
            <p aria-live="polite" className="text-sm text-red-700" role="alert">
              {addError}
            </p>
          )}
        </div>

        <button
          className="inline-flex min-h-11 items-center justify-center rounded-md bg-slate-900 px-4 text-sm font-medium text-white hover:bg-slate-800 disabled:opacity-60"
          type="submit"
          disabled={mutation.isPending}
        >
          Add note
        </button>
      </form>
    </section>
  )
}

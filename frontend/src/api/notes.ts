import { apiRequest } from './client'

export interface NoteAuthor {
  id: number
  name: string
}

export interface Note {
  id: number
  body: string
  author: NoteAuthor
  created_at: string
}

interface NoteListResponse {
  items: Note[]
}

export async function fetchNotes(ticketId: number, signal?: AbortSignal): Promise<Note[]> {
  const response = await apiRequest<NoteListResponse>(`/api/tickets/${ticketId}/notes`, {
    signal,
  })
  return response.items
}

export async function createNote(ticketId: number, body: string): Promise<Note> {
  return apiRequest<Note>(`/api/tickets/${ticketId}/notes`, {
    method: 'POST',
    body: JSON.stringify({ body }),
  })
}

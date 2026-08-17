import { useEffect, useRef, useState } from 'react'
import { api, CaseNote } from '../api/client'

interface CaseNotesProps {
  caseId: string
}

function timeAgo(iso: string): string {
  const diff = Date.now() - new Date(iso).getTime()
  const m = Math.floor(diff / 60000)
  if (m < 1) return 'just now'
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  return `${Math.floor(h / 24)}d ago`
}

export default function CaseNotes({ caseId }: CaseNotesProps) {
  const [notes, setNotes]       = useState<CaseNote[]>([])
  const [body, setBody]         = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [deleting, setDeleting] = useState<string | null>(null)
  const [error, setError]       = useState<string | null>(null)
  const bottomRef               = useRef<HTMLDivElement>(null)

  async function load() {
    try {
      const data = await api.listNotes(caseId)
      setNotes(data)
    } catch (e) {
      setError(String(e))
    }
  }

  useEffect(() => { load() }, [caseId])

  // Scroll to bottom when notes grow
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [notes.length])

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!body.trim()) return
    setSubmitting(true)
    setError(null)
    try {
      await api.addNote(caseId, body.trim())
      setBody('')
      await load()
    } catch (err) {
      setError(String(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDelete(noteId: string) {
    setDeleting(noteId)
    try {
      await api.deleteNote(caseId, noteId)
      setNotes((prev) => prev.filter((n) => n.id !== noteId))
    } catch (err) {
      setError(String(err))
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div className="space-y-3">
      {/* Notes list */}
      <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
        {notes.length === 0 && (
          <div className="text-sm text-slate-600 py-4 text-center">
            No notes yet — add one below.
          </div>
        )}
        {notes.map((note) => (
          <div
            key={note.id}
            className="group flex items-start gap-3 rounded-xl px-3.5 py-2.5 fade-in"
            style={{ background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.1)' }}
          >
            {/* Avatar */}
            <div
              className="flex-shrink-0 h-7 w-7 rounded-full flex items-center justify-center text-xs font-bold"
              style={{ background: 'rgba(99,102,241,0.2)', color: '#a5b4fc' }}
            >
              {note.author.charAt(0).toUpperCase()}
            </div>
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-2 mb-0.5">
                <span className="text-xs font-semibold text-slate-400">{note.author}</span>
                <span className="text-[10px] text-slate-700">{timeAgo(note.created_at)}</span>
              </div>
              <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-wrap">{note.body}</p>
            </div>
            {/* Delete */}
            <button
              onClick={() => handleDelete(note.id)}
              disabled={deleting === note.id}
              className="flex-shrink-0 opacity-0 group-hover:opacity-100 text-slate-700 hover:text-rose-400 transition-all p-1 rounded"
              title="Delete note"
            >
              {deleting === note.id ? (
                <svg className="animate-spin h-3.5 w-3.5" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
              ) : (
                <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              )}
            </button>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>

      {/* Error */}
      {error && (
        <div className="text-xs text-rose-400 px-1">{error}</div>
      )}

      {/* New note form */}
      <form onSubmit={handleSubmit} className="flex gap-2 items-end">
        <textarea
          id="case-note-input"
          className="input resize-none flex-1 text-sm"
          rows={2}
          value={body}
          onChange={(e) => setBody(e.target.value)}
          placeholder="Add a note… (Shift+Enter for new line)"
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              handleSubmit(e as any)
            }
          }}
        />
        <button
          id="case-note-submit"
          type="submit"
          disabled={submitting || !body.trim()}
          className="btn-primary px-4 py-2.5 flex-shrink-0 self-end"
        >
          {submitting ? (
            <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
          ) : (
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          )}
        </button>
      </form>
      <p className="text-[10px] text-slate-700">Press Enter to post · Shift+Enter for new line</p>
    </div>
  )
}

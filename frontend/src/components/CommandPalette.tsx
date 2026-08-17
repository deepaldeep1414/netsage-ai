import { useEffect, useRef, useState, useCallback } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, Case } from '../api/client'

interface CommandPaletteProps {
  open: boolean
  onClose: () => void
}

const SEVERITY_DOT: Record<string, string> = {
  critical: '#f43f5e',
  high:     '#f97316',
  medium:   '#f59e0b',
  low:      '#94a3b8',
}

const STATUS_ICON: Record<string, string> = {
  new:       '🆕',
  diagnosed: '🔍',
  reviewed:  '✅',
  verified:  '✓',
  not_verified: '✕',
}

export default function CommandPalette({ open, onClose }: CommandPaletteProps) {
  const [query, setQuery]     = useState('')
  const [results, setResults] = useState<Case[]>([])
  const [active, setActive]   = useState(0)
  const [loading, setLoading] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  const navigate = useNavigate()

  // Focus input when opened
  useEffect(() => {
    if (open) {
      setQuery('')
      setResults([])
      setActive(0)
      setTimeout(() => inputRef.current?.focus(), 50)
    }
  }, [open])

  // Debounced search
  const search = useCallback(async (q: string) => {
    if (!q.trim()) { setResults([]); return }
    setLoading(true)
    try {
      const data = await api.listCases({ q })
      setResults(data.slice(0, 8))
      setActive(0)
    } catch {
      setResults([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const t = setTimeout(() => search(query), 200)
    return () => clearTimeout(t)
  }, [query, search])

  // Keyboard navigation
  useEffect(() => {
    if (!open) return
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') { onClose(); return }
      if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => Math.min(a + 1, results.length - 1)) }
      if (e.key === 'ArrowUp')   { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)) }
      if (e.key === 'Enter' && results[active]) {
        navigate(`/cases/${results[active].id}`)
        onClose()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, results, active, navigate, onClose])

  if (!open) return null

  function go(c: Case) {
    navigate(`/cases/${c.id}`)
    onClose()
  }

  return (
    <div
      className="fixed inset-0 z-[100] flex items-start justify-center pt-[15vh]"
      style={{ background: 'rgba(8,12,24,0.7)', backdropFilter: 'blur(6px)' }}
      onClick={(e) => e.target === e.currentTarget && onClose()}
      id="command-palette-backdrop"
    >
      <div
        className="w-full max-w-xl mx-4 rounded-2xl shadow-2xl overflow-hidden fade-in"
        style={{
          background: 'rgba(12,18,38,0.98)',
          border: '1px solid rgba(99,102,241,0.25)',
          boxShadow: '0 0 60px rgba(99,102,241,0.2), 0 24px 64px rgba(0,0,0,0.6)',
        }}
      >
        {/* Search bar */}
        <div className="flex items-center gap-3 px-4 py-3.5 border-b border-white/6">
          <svg className="h-4 w-4 text-brand-400 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-4.35-4.35M17 11A6 6 0 1 1 5 11a6 6 0 0 1 12 0z" />
          </svg>
          <input
            ref={inputRef}
            id="command-palette-input"
            className="flex-1 bg-transparent outline-none text-white placeholder:text-slate-600 text-sm"
            placeholder="Search cases — title, symptom, type…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            autoComplete="off"
          />
          {loading && (
            <svg className="animate-spin h-4 w-4 text-brand-400 flex-shrink-0" viewBox="0 0 24 24" fill="none">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
            </svg>
          )}
          <kbd className="flex-shrink-0 text-[10px] text-slate-600 bg-white/5 border border-white/8 rounded px-1.5 py-0.5">esc</kbd>
        </div>

        {/* Results */}
        {results.length > 0 && (
          <ul className="py-1.5 max-h-80 overflow-y-auto">
            {results.map((c, i) => (
              <li key={c.id}>
                <button
                  className={`w-full text-left px-4 py-2.5 flex items-center gap-3 transition-colors ${
                    i === active ? 'bg-brand-500/15' : 'hover:bg-white/4'
                  }`}
                  onClick={() => go(c)}
                  onMouseEnter={() => setActive(i)}
                  id={`palette-result-${c.id}`}
                >
                  <span className="text-sm flex-shrink-0">
                    {STATUS_ICON[c.status] ?? '📋'}
                  </span>
                  <div className="flex-1 min-w-0">
                    <div className="text-sm text-white font-medium truncate">{c.title}</div>
                    <div className="text-xs text-slate-600 truncate">{c.symptom}</div>
                  </div>
                  <div className="flex items-center gap-2 flex-shrink-0">
                    <span
                      className="w-2 h-2 rounded-full"
                      style={{ background: SEVERITY_DOT[c.severity] ?? '#94a3b8' }}
                    />
                    <span className="text-xs font-mono text-slate-600">{c.issue_type}</span>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}

        {/* Empty state */}
        {query && !loading && results.length === 0 && (
          <div className="py-8 text-center text-sm text-slate-600">
            No cases found for <span className="text-slate-400">"{query}"</span>
          </div>
        )}

        {/* Initial hint */}
        {!query && (
          <div className="py-6 px-4">
            <div className="label-xs mb-3">Quick actions</div>
            <div className="grid grid-cols-2 gap-2">
              {[
                { label: 'New Case', icon: '+', to: '/cases/new' },
                { label: 'All Cases', icon: '≡', to: '/cases' },
                { label: 'Dashboard', icon: '◎', to: '/' },
                { label: 'AI Log', icon: '⚖', to: '/responsible-ai-log' },
              ].map((action) => (
                <button
                  key={action.to}
                  className="flex items-center gap-2 px-3 py-2 rounded-xl text-sm text-slate-400 hover:text-white transition-colors"
                  style={{ background: 'rgba(99,102,241,0.06)', border: '1px solid rgba(99,102,241,0.1)' }}
                  onClick={() => { navigate(action.to); onClose() }}
                >
                  <span className="text-brand-400">{action.icon}</span>
                  {action.label}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Footer hint */}
        <div className="px-4 py-2 border-t border-white/5 flex items-center gap-3 text-[10px] text-slate-700">
          <span><kbd className="bg-white/5 border border-white/8 rounded px-1">↑↓</kbd> navigate</span>
          <span><kbd className="bg-white/5 border border-white/8 rounded px-1">↵</kbd> open</span>
          <span><kbd className="bg-white/5 border border-white/8 rounded px-1">esc</kbd> close</span>
        </div>
      </div>
    </div>
  )
}

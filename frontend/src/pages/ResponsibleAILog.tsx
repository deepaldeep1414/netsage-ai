import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import Badge from '../components/Badge'
import { Case, AIDiagnosis, Review } from '../api/client'

interface LogEntry {
  case: Case | null
  original_ai_diagnosis: AIDiagnosis | null
  review: Review
}

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

function DecisionIcon({ decision }: { decision: string }) {
  const map: Record<string, { icon: string; color: string }> = {
    accept: { icon: '✓', color: '#10b981' },
    edit:   { icon: '✎', color: '#f59e0b' },
    reject: { icon: '✕', color: '#f43f5e' },
  }
  const m = map[decision] ?? { icon: '?', color: '#94a3b8' }
  return (
    <span
      className="flex-shrink-0 h-7 w-7 rounded-full flex items-center justify-center text-sm font-bold"
      style={{ background: `${m.color}20`, color: m.color, border: `1px solid ${m.color}40` }}
    >
      {m.icon}
    </span>
  )
}

export default function ResponsibleAILog() {
  const [entries, setEntries] = useState<LogEntry[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    fetch(`${BASE_URL}/responsible-ai-log`)
      .then((r) => r.json())
      .then((d) => setEntries(d.entries))
      .catch((e) => setError(String(e)))
  }, [])

  if (error) return (
    <div className="glass rounded-2xl p-6 text-rose-400 text-sm fade-in">⚠ {error}</div>
  )

  if (!entries) return (
    <div className="space-y-4 fade-in">
      <div className="glass rounded-2xl h-10 w-72 shimmer" />
      <div className="glass rounded-2xl h-6 w-full shimmer" />
      {[...Array(3)].map((_, i) => (
        <div key={i} className="glass rounded-2xl h-40 shimmer" />
      ))}
    </div>
  )

  return (
    <div className="space-y-6 fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Responsible AI Log</h1>
        <p className="text-sm text-slate-500 mt-1.5 max-w-2xl leading-relaxed">
          Every case where a human reviewer edited or rejected an AI diagnosis — shown alongside the original,
          unmodified AI output. At least 5 of these are curated into{' '}
          <code
            className="text-xs font-mono px-1.5 py-0.5 rounded-md"
            style={{ background: 'rgba(99,102,241,0.15)', color: '#a5b4fc' }}
          >
            docs/responsible_ai_log.md
          </code>{' '}
          as a standalone graded deliverable.
        </p>
      </div>

      {/* Stats bar */}
      {entries.length > 0 && (
        <div className="glass rounded-2xl p-4 flex gap-6 text-sm flex-wrap">
          {(['edit', 'reject'] as const).map((d) => {
            const count = entries.filter((e) => e.review.decision === d).length
            return (
              <div key={d} className="flex items-center gap-2">
                <DecisionIcon decision={d} />
                <span className="text-slate-400 capitalize">{d}s:</span>
                <span className="font-bold text-white">{count}</span>
              </div>
            )
          })}
          <div className="flex items-center gap-2 ml-auto text-xs text-slate-600">
            {entries.length} correction{entries.length !== 1 ? 's' : ''} total
          </div>
        </div>
      )}

      {/* Empty state */}
      {entries.length === 0 && (
        <div className="glass rounded-2xl p-12 text-center fade-in">
          <div className="text-4xl mb-4">📋</div>
          <div className="text-slate-400 font-medium mb-1">No corrections yet</div>
          <p className="text-sm text-slate-600 max-w-sm mx-auto">
            Review an AI diagnosis with <strong className="text-slate-400">Edit</strong> or{' '}
            <strong className="text-slate-400">Reject</strong> on a case's detail page to populate this log.
          </p>
        </div>
      )}

      {/* Log entries */}
      <div className="space-y-4">
        {entries.map((entry, idx) => (
          <div
            key={entry.review.id}
            className="glass rounded-2xl p-5 fade-in"
            style={{ animationDelay: `${idx * 60}ms` }}
          >
            {/* Entry header */}
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <DecisionIcon decision={entry.review.decision} />
                <div>
                  <Link
                    to={`/cases/${entry.review.case_id}`}
                    className="font-semibold text-brand-300 hover:text-brand-200 transition-colors"
                  >
                    {entry.case?.title ?? entry.review.case_id}
                  </Link>
                  <div className="text-xs text-slate-600 mt-0.5">
                    {new Date(entry.review.created_at).toLocaleString()}
                    {entry.case && (
                      <> · <span className="font-mono text-brand-400/60">#{entry.case.issue_type}</span></>
                    )}
                  </div>
                </div>
              </div>
              <Badge label={entry.review.decision} />
            </div>

            {/* Side-by-side comparison */}
            <div className="grid md:grid-cols-2 gap-3">
              {/* Original AI */}
              <div
                className="rounded-xl p-4 space-y-2"
                style={{ background: 'rgba(99,102,241,0.07)', border: '1px solid rgba(99,102,241,0.15)' }}
              >
                <div className="label-xs text-brand-400">Original AI Output</div>
                <p className="text-sm text-slate-300 leading-relaxed">
                  {entry.original_ai_diagnosis?.root_cause ?? <span className="text-slate-600">—</span>}
                </p>
                {entry.original_ai_diagnosis && (
                  <div className="flex items-center gap-2 text-xs text-slate-600 pt-1">
                    <span>confidence: <strong className="text-slate-400">{Math.round(entry.original_ai_diagnosis.confidence * 100)}%</strong></span>
                    <span>·</span>
                    <span>{entry.original_ai_diagnosis.osi_layer}</span>
                    <span>·</span>
                    <span className="font-mono text-brand-400/50">{entry.original_ai_diagnosis.model}</span>
                  </div>
                )}
              </div>

              {/* Reviewer correction */}
              <div
                className="rounded-xl p-4 space-y-2"
                style={{ background: 'rgba(245,158,11,0.07)', border: '1px solid rgba(245,158,11,0.2)' }}
              >
                <div className="label-xs text-amber-400">Reviewer Correction</div>
                <p className="text-sm text-slate-300 leading-relaxed">
                  {entry.review.corrected_result || (
                    <span className="text-slate-600 italic">No replacement result provided</span>
                  )}
                </p>
                {entry.review.correction_reason && (
                  <div className="text-xs text-amber-400/70 italic border-t border-amber-500/15 pt-2">
                    Reason: {entry.review.correction_reason}
                  </div>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

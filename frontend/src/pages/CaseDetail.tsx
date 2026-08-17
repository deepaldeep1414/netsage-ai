import { useEffect, useState, useCallback, useRef } from 'react'
import { useParams } from 'react-router-dom'
import { api, CaseHistory, AIDiagnosis } from '../api/client'
import Badge from '../components/Badge'
import CopyButton from '../components/CopyButton'
import CaseNotes from '../components/CaseNotes'

// ── Spinner ───────────────────────────────────────────────────────────────────
function Spinner({ size = 4 }: { size?: number }) {
  return (
    <svg className={`animate-spin h-${size} w-${size}`} viewBox="0 0 24 24" fill="none">
      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
    </svg>
  )
}

// ── Section heading ───────────────────────────────────────────────────────────
function SectionTitle({ children, action }: { children: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex items-center gap-3 mb-3">
      <span className="text-sm font-semibold text-white">{children}</span>
      <div className="flex-1 h-px bg-gradient-to-r from-brand-500/20 to-transparent" />
      {action}
    </div>
  )
}

function confidenceVariant(level: string) { return `${level}_confidence` }

// ── AI Diagnosis card ─────────────────────────────────────────────────────────
function AIDiagnosisCard({ diagnosis }: { diagnosis: AIDiagnosis }) {
  const confPct = Math.round(diagnosis.confidence * 100)

  return (
    <div className="glass rounded-2xl p-5 space-y-5 fade-in">
      {/* Header */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1">
          <div className="label-xs text-brand-400 mb-1.5">
            AI Suggestion · {diagnosis.model}
          </div>
          <p className="text-white font-medium leading-relaxed">{diagnosis.root_cause}</p>
        </div>
        <div className="flex flex-col items-end gap-1.5 flex-shrink-0">
          <Badge
            label={`${diagnosis.confidence_level} · ${confPct}%`}
            variant={confidenceVariant(diagnosis.confidence_level)}
          />
          <Badge label={diagnosis.osi_layer} variant="default" />
        </div>
      </div>

      {/* Confidence bar */}
      <div>
        <div className="flex items-center justify-between mb-1">
          <span className="label-xs">Confidence</span>
          <span className="text-xs text-brand-300 font-semibold">{confPct}%</span>
        </div>
        <div className="h-1.5 rounded-full bg-white/5">
          <div
            className="h-full rounded-full transition-all duration-700"
            style={{
              width: `${confPct}%`,
              background:
                confPct >= 70 ? 'linear-gradient(90deg,#10b981,#34d399)' :
                confPct >= 40 ? 'linear-gradient(90deg,#f59e0b,#fbbf24)' :
                                'linear-gradient(90deg,#f43f5e,#fb7185)',
            }}
          />
        </div>
      </div>

      {/* Evidence */}
      <div>
        <div className="label-xs mb-2">Evidence</div>
        <ul className="space-y-1.5">
          {diagnosis.evidence.map((e, i) => {
            const isFlagged = diagnosis.grounding_flags.some(
              (f) => f.observation === e.observation
            )
            return (
              <li
                key={i}
                className={`text-sm rounded-xl px-3.5 py-2.5 flex items-start justify-between gap-3 ${
                  isFlagged
                    ? 'bg-amber-500/10 border border-amber-500/25'
                    : 'bg-white/4 border border-white/6'
                }`}
              >
                <span className="text-slate-300">{e.observation}</span>
                <div className="flex flex-col items-end gap-1 flex-shrink-0">
                  <span className="text-xs text-slate-600 font-mono">{e.source}</span>
                  {isFlagged && (
                    <span className="badge bg-amber-500/15 text-amber-300 border border-amber-500/30">
                      ⚠ unverified
                    </span>
                  )}
                </div>
              </li>
            )
          })}
          {diagnosis.evidence.length === 0 && (
            <li className="text-sm text-slate-600">No evidence items returned.</li>
          )}
        </ul>
      </div>

      {/* Alternative causes */}
      {diagnosis.alternative_causes.length > 0 && (
        <div>
          <div className="label-xs mb-2">Alternative Causes</div>
          <ul className="space-y-1">
            {diagnosis.alternative_causes.map((a, i) => (
              <li key={i} className="text-sm text-slate-400 flex items-start gap-2">
                <span className="text-brand-500 mt-0.5">›</span>
                {a}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Next command + Fix steps */}
      <div className="grid md:grid-cols-2 gap-4">
        <div>
          <div className="flex items-center justify-between mb-2">
            <div className="label-xs">Next Diagnostic Command</div>
            <CopyButton text={diagnosis.next_command} />
          </div>
          <div className="code-block px-3.5 py-2.5 text-accent-cyan">
            {diagnosis.next_command}
          </div>
          <div className="text-xs text-slate-500 mt-1.5">{diagnosis.why_next_command}</div>
        </div>
        <div>
          <div className="label-xs mb-2">Fix Steps</div>
          <ol className="space-y-1.5">
            {diagnosis.fix_steps.map((s, i) => (
              <li key={i} className="text-sm text-slate-300 flex items-start gap-2">
                <span className="flex-shrink-0 h-5 w-5 rounded-full bg-brand-500/20 text-brand-300 text-xs font-bold flex items-center justify-center mt-0.5">
                  {i + 1}
                </span>
                {s}
              </li>
            ))}
          </ol>
        </div>
      </div>

      {/* Verification steps */}
      <div>
        <div className="label-xs mb-2">Verification Steps</div>
        <ol className="space-y-1.5">
          {diagnosis.verification_steps.map((s, i) => (
            <li key={i} className="text-sm text-slate-400 flex items-start gap-2">
              <span className="text-emerald-500 flex-shrink-0 mt-0.5">✓</span>
              {s}
            </li>
          ))}
        </ol>
      </div>

      {/* Safety note */}
      {diagnosis.safety_note && (
        <div className="text-xs text-slate-600 border-t border-white/6 pt-3 flex items-start gap-2">
          <span className="text-amber-500 flex-shrink-0">⚠</span>
          {diagnosis.safety_note}
        </div>
      )}
    </div>
  )
}

// ── PDF print styles injected dynamically ─────────────────────────────────────
const PRINT_STYLES = `
@media print {
  body { background: white !important; color: black !important; font-family: 'Inter', sans-serif; }
  header, footer, nav, #run-diagnosis-btn, form, .no-print { display: none !important; }
  .glass, .glass-sm { background: white !important; border: 1px solid #e2e8f0 !important; box-shadow: none !important; }
  .code-block, pre { background: #f8fafc !important; color: #0f172a !important; border: 1px solid #e2e8f0 !important; }
  a { color: #2b52b8 !important; }
  * { backdrop-filter: none !important; }
}
`

// ── Main component ─────────────────────────────────────────────────────────────
export default function CaseDetail() {
  const { id } = useParams<{ id: string }>()
  const [history, setHistory]             = useState<CaseHistory | null>(null)
  const [error, setError]                 = useState<string | null>(null)
  const [diagnosing, setDiagnosing]       = useState(false)
  const [aiUnavailable, setAiUnavailable] = useState<string | null>(null)

  const [decision, setDecision]                   = useState<'accept' | 'edit' | 'reject'>('accept')
  const [correctedResult, setCorrectedResult]     = useState('')
  const [correctionReason, setCorrectionReason]   = useState('')
  const [reviewSubmitting, setReviewSubmitting]   = useState(false)

  const [verifyStatus, setVerifyStatus]       = useState<'verified' | 'not_verified' | 'pending'>('pending')
  const [verifyEvidence, setVerifyEvidence]   = useState('')
  const [verifySubmitting, setVerifySubmitting] = useState(false)

  // Inject print styles once
  const printStyleRef = useRef<HTMLStyleElement | null>(null)
  useEffect(() => {
    const el = document.createElement('style')
    el.textContent = PRINT_STYLES
    document.head.appendChild(el)
    printStyleRef.current = el
    return () => { el.remove() }
  }, [])

  const load = useCallback(() => {
    if (!id) return
    api.getCaseHistory(id).then(setHistory).catch((e) => setError(String(e)))
  }, [id])

  useEffect(() => { load() }, [load])

  if (error) return (
    <div className="glass rounded-2xl p-6 text-rose-400 text-sm fade-in">⚠ {error}</div>
  )
  if (!history) return (
    <div className="space-y-4 fade-in">
      <div className="glass rounded-2xl h-10 w-64 shimmer" />
      <div className="glass rounded-2xl h-48 shimmer" />
      <div className="glass rounded-2xl h-64 shimmer" />
    </div>
  )

  const { case: c, rule_results, ai_diagnoses, reviews, verifications } = history
  const latestDiagnosis = ai_diagnoses[ai_diagnoses.length - 1]

  async function runDiagnose() {
    if (!id) return
    setDiagnosing(true)
    setAiUnavailable(null)
    try {
      const result = await api.diagnoseCase(id)
      if (!result.ai_diagnosis)
        setAiUnavailable(result.ai_unavailable_reason ?? 'AI unavailable')
      load()
    } catch (e) {
      setError(String(e))
    } finally {
      setDiagnosing(false)
    }
  }

  async function submitReview(e: React.FormEvent) {
    e.preventDefault()
    if (!id) return
    setReviewSubmitting(true)
    try {
      await api.reviewCase(id, {
        diagnosis_id: latestDiagnosis?.id,
        decision,
        corrected_result: correctedResult,
        correction_reason: correctionReason,
      })
      setCorrectedResult('')
      setCorrectionReason('')
      load()
    } catch (err) { setError(String(err)) }
    finally { setReviewSubmitting(false) }
  }

  async function submitVerification(e: React.FormEvent) {
    e.preventDefault()
    if (!id) return
    setVerifySubmitting(true)
    try {
      await api.verifyCase(id, { status: verifyStatus, verification_evidence: verifyEvidence })
      setVerifyEvidence('')
      load()
    } catch (err) { setError(String(err)) }
    finally { setVerifySubmitting(false) }
  }

  function exportPDF() { window.print() }

  return (
    <div className="space-y-6 fade-in">

      {/* ── Case header ──────────────────────────────────────────── */}
      <div className="flex items-start justify-between gap-4 flex-wrap">
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-bold text-white tracking-tight">{c.title}</h1>
          <div className="flex items-center gap-2 mt-2 flex-wrap">
            <Badge label={c.severity} />
            <Badge label={c.issue_type} variant="default" />
            <Badge label={c.status} />
            {c.concept_tag && (
              <span className="text-xs font-mono text-brand-400/70">#{c.concept_tag}</span>
            )}
            <span className="text-xs text-slate-600">
              {new Date(c.created_at).toLocaleString()}
            </span>
          </div>
        </div>

        {/* Export PDF button */}
        <button
          id="export-pdf-btn"
          onClick={exportPDF}
          className="btn-secondary no-print flex-shrink-0"
          title="Export this case as PDF"
        >
          <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            <path strokeLinecap="round" strokeLinejoin="round"
              d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414A1 1 0 0119 9.414V19a2 2 0 01-2 2z"
            />
          </svg>
          Export PDF
        </button>
      </div>

      {c.notes?.includes('PLACEHOLDER') && (
        <div className="glass rounded-xl px-4 py-2.5 text-xs text-amber-300 border border-amber-500/25 inline-flex items-center gap-2 fade-in no-print">
          <span>⚠</span>
          This case uses placeholder show-command output. Replace with real captures before submission.
        </div>
      )}

      {/* ── Case details + Run button ─────────────────────────────── */}
      <div className="grid md:grid-cols-3 gap-4">
        {/* Details */}
        <div className="glass rounded-2xl p-5 md:col-span-2 space-y-4 text-sm">
          <div>
            <div className="label-xs mb-1.5">Symptom</div>
            <p className="text-slate-300 leading-relaxed">{c.symptom}</p>
          </div>
          {c.topology_notes && (
            <div>
              <div className="label-xs mb-1.5">Topology Notes</div>
              <p className="text-slate-400 leading-relaxed">{c.topology_notes}</p>
            </div>
          )}
          <div>
            <div className="flex items-center justify-between mb-1.5">
              <div className="label-xs">Show-command Output</div>
              {c.show_outputs && <CopyButton text={c.show_outputs} />}
            </div>
            <pre className="show-output">{c.show_outputs || '—'}</pre>
          </div>
        </div>

        {/* Action panel */}
        <div className="glass rounded-2xl p-5 space-y-3 no-print">
          <button
            id="run-diagnosis-btn"
            onClick={runDiagnose}
            disabled={diagnosing}
            className="btn-primary w-full"
          >
            {diagnosing ? (
              <><Spinner /> Running…</>
            ) : (
              '▶  Run Rule Engine + AI Diagnosis'
            )}
          </button>

          {aiUnavailable && (
            <div className="glass-sm rounded-xl px-3 py-2.5 text-xs text-amber-300 border border-amber-500/25 fade-in">
              <div className="font-semibold mb-0.5">AI unavailable</div>
              <div className="text-amber-400/70">
                {aiUnavailable} — showing deterministic rule-engine results below.
              </div>
            </div>
          )}

          {latestDiagnosis && (
            <div className="text-xs text-slate-600 text-center">
              Last run: {new Date(latestDiagnosis.created_at).toLocaleString()}
            </div>
          )}

          {/* Quick stats */}
          <div className="border-t border-white/6 pt-3 grid grid-cols-2 gap-2 text-center">
            <div>
              <div className="text-lg font-bold text-white">{rule_results.length}</div>
              <div className="label-xs">Rules run</div>
            </div>
            <div>
              <div className="text-lg font-bold text-white">
                {rule_results.filter((r) => r.status === 'fail').length}
              </div>
              <div className="label-xs text-rose-400">Failed</div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Rule engine results ───────────────────────────────────── */}
      {rule_results.length > 0 && (
        <div>
          <SectionTitle>Deterministic Rule Engine Results</SectionTitle>
          <div className="grid sm:grid-cols-2 md:grid-cols-3 gap-3">
            {rule_results.map((r) => (
              <div key={r.id} className="rule-card fade-in">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-sm font-medium text-slate-200 capitalize">
                    {r.rule_id.replace(/_/g, ' ')}
                  </span>
                  <Badge label={r.status} />
                </div>
                <div className="text-xs text-slate-500 leading-relaxed">{r.explanation}</div>
                {r.evidence && (
                  <div className="text-xs text-brand-400/60 mt-2 font-mono leading-relaxed">
                    {r.evidence}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── AI Diagnosis ──────────────────────────────────────────── */}
      {latestDiagnosis && latestDiagnosis.available && (
        <div>
          <SectionTitle>AI Diagnosis</SectionTitle>
          <AIDiagnosisCard diagnosis={latestDiagnosis} />
        </div>
      )}

      {/* ── Human review ──────────────────────────────────────────── */}
      {latestDiagnosis && latestDiagnosis.available && (
        <div className="glass rounded-2xl p-5 no-print">
          <SectionTitle>Human Review</SectionTitle>
          <form onSubmit={submitReview} className="space-y-4">
            <div className="flex gap-2">
              {(['accept', 'edit', 'reject'] as const).map((d) => {
                const colors = {
                  accept: { active: 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300', icon: '✓' },
                  edit:   { active: 'bg-amber-500/20  border-amber-500/50  text-amber-300',    icon: '✎' },
                  reject: { active: 'bg-rose-500/20   border-rose-500/50   text-rose-300',     icon: '✕' },
                }
                const isActive = decision === d
                return (
                  <button
                    type="button"
                    key={d}
                    id={`review-decision-${d}`}
                    onClick={() => setDecision(d)}
                    className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold border transition-all duration-150 ${
                      isActive
                        ? colors[d].active
                        : 'border-white/8 text-slate-500 hover:text-slate-300 hover:border-white/15'
                    }`}
                  >
                    <span>{colors[d].icon}</span>
                    {d[0].toUpperCase() + d.slice(1)}
                  </button>
                )
              })}
            </div>

            {decision !== 'accept' && (
              <div className="space-y-3 fade-in">
                <div>
                  <label className="label-xs block mb-1.5">
                    Corrected Result{' '}
                    <span className="text-slate-600 normal-case font-normal">(optional for reject)</span>
                  </label>
                  <textarea
                    id="review-corrected-result"
                    className="input resize-none"
                    rows={2}
                    value={correctedResult}
                    onChange={(e) => setCorrectedResult(e.target.value)}
                  />
                </div>
                <div>
                  <label className="label-xs block mb-1.5">
                    Correction Reason <span className="text-rose-500">*</span>
                  </label>
                  <textarea
                    id="review-correction-reason"
                    required
                    className="input resize-none"
                    rows={2}
                    value={correctionReason}
                    onChange={(e) => setCorrectionReason(e.target.value)}
                    placeholder="Why is this AI diagnosis wrong or incomplete?"
                  />
                </div>
              </div>
            )}

            <button
              id="review-submit-btn"
              type="submit"
              disabled={reviewSubmitting}
              className="btn-secondary"
            >
              {reviewSubmitting ? <><Spinner /> Submitting…</> : `Submit ${decision}`}
            </button>
          </form>

          {reviews.length > 0 && (
            <div className="mt-5 border-t border-white/6 pt-4 space-y-3">
              <div className="label-xs">Review History</div>
              {reviews.map((r) => (
                <div key={r.id} className="flex items-start gap-3 text-sm">
                  <Badge label={r.decision} />
                  <div>
                    {r.correction_reason && (
                      <div className="text-slate-400">{r.correction_reason}</div>
                    )}
                    <div className="text-xs text-slate-600 mt-0.5">
                      {new Date(r.created_at).toLocaleString()}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ── Verification ──────────────────────────────────────────── */}
      <div className="glass rounded-2xl p-5">
        <SectionTitle>Verification</SectionTitle>
        <form onSubmit={submitVerification} className="space-y-4 no-print">
          <div className="flex gap-2">
            {(['verified', 'not_verified', 'pending'] as const).map((s) => {
              const colors = {
                verified:     { active: 'bg-emerald-500/20 border-emerald-500/50 text-emerald-300', icon: '✓' },
                not_verified: { active: 'bg-rose-500/20   border-rose-500/50   text-rose-300',     icon: '✕' },
                pending:      { active: 'bg-slate-600/40  border-slate-500/50  text-slate-300',     icon: '◷' },
              }
              const isActive = verifyStatus === s
              return (
                <button
                  type="button"
                  key={s}
                  id={`verify-status-${s}`}
                  onClick={() => setVerifyStatus(s)}
                  className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm font-semibold border transition-all duration-150 ${
                    isActive
                      ? colors[s].active
                      : 'border-white/8 text-slate-500 hover:text-slate-300 hover:border-white/15'
                  }`}
                >
                  <span>{colors[s].icon}</span>
                  {s.replace('_', ' ')}
                </button>
              )
            })}
          </div>

          <div>
            <label className="label-xs block mb-1.5">Verification Evidence</label>
            <textarea
              id="verify-evidence"
              className="input input-mono resize-none"
              rows={4}
              value={verifyEvidence}
              onChange={(e) => setVerifyEvidence(e.target.value)}
              placeholder="Paste post-fix show-command output confirming the issue is resolved."
            />
          </div>

          <button
            id="verify-submit-btn"
            type="submit"
            disabled={verifySubmitting}
            className="btn-primary"
          >
            {verifySubmitting ? <><Spinner /> Submitting…</> : 'Submit Verification'}
          </button>
        </form>

        {verifications.length > 0 && (
          <div className="mt-5 border-t border-white/6 pt-4 space-y-3">
            <div className="label-xs">Verification History</div>
            {verifications.map((v) => (
              <div key={v.id} className="flex items-start gap-3 text-sm">
                <Badge label={v.status} />
                <div>
                  {v.verification_evidence && (
                    <pre className="text-xs text-slate-500 font-mono mt-0.5 whitespace-pre-wrap">
                      {v.verification_evidence}
                    </pre>
                  )}
                  <div className="text-xs text-slate-600 mt-0.5">
                    {new Date(v.verified_at).toLocaleString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* ── Case Notes ────────────────────────────────────────────── */}
      {id && (
        <div className="glass rounded-2xl p-5 no-print">
          <SectionTitle>Case Notes</SectionTitle>
          <CaseNotes caseId={id} />
        </div>
      )}
    </div>
  )
}

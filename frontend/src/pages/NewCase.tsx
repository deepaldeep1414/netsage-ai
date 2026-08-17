import { FormEvent, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'

const ISSUE_TYPES = ['vlan', 'gateway', 'dhcp', 'dns', 'routing', 'acl', 'nat', 'wireless']
const SEVERITIES  = ['low', 'medium', 'high', 'critical']

const SEVERITY_META: Record<string, { color: string; label: string }> = {
  low:      { color: '#94a3b8', label: 'Low' },
  medium:   { color: '#f59e0b', label: 'Medium' },
  high:     { color: '#f97316', label: 'High' },
  critical: { color: '#f43f5e', label: 'Critical' },
}

const ISSUE_META: Record<string, { icon: string }> = {
  vlan:     { icon: '🔀' },
  gateway:  { icon: '🔗' },
  dhcp:     { icon: '📡' },
  dns:      { icon: '🌐' },
  routing:  { icon: '🛣️' },
  acl:      { icon: '🔒' },
  nat:      { icon: '🔄' },
  wireless: { icon: '📶' },
}

function Field({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between">
        <label className="text-sm font-medium text-slate-300">{label}</label>
        {hint && <span className="text-xs text-slate-600">{hint}</span>}
      </div>
      {children}
    </div>
  )
}

export default function NewCase() {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    title:          '',
    symptom:        '',
    topology_notes: '',
    show_outputs:   '',
    issue_type:     'vlan',
    severity:       'medium',
    concept_tag:    '',
  })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function update<K extends keyof typeof form>(key: K, value: (typeof form)[K]) {
    setForm((f) => ({ ...f, [key]: value }))
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      const created = await api.createCase(form)
      navigate(`/cases/${created.id}`)
    } catch (err) {
      setError(String(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="max-w-2xl mx-auto space-y-6 fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">New Case</h1>
        <p className="text-sm text-slate-500 mt-0.5">Describe the network issue — the rule engine and AI will analyse it.</p>
      </div>

      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Title */}
        <div className="glass rounded-2xl p-5 space-y-5">
          <Field label="Title" hint="required">
            <input
              id="new-case-title"
              required
              className="input"
              value={form.title}
              onChange={(e) => update('title', e.target.value)}
              placeholder="e.g. VLAN10 access port never joined VLAN"
            />
          </Field>

          {/* Issue type & Severity */}
          <div className="grid grid-cols-2 gap-4">
            <Field label="Issue Type">
              <div className="grid grid-cols-4 gap-1.5">
                {ISSUE_TYPES.map((t) => (
                  <button
                    key={t}
                    type="button"
                    id={`new-case-type-${t}`}
                    onClick={() => update('issue_type', t)}
                    className={`flex flex-col items-center gap-1 rounded-xl py-2 px-1 text-xs font-medium border transition-all duration-150 ${
                      form.issue_type === t
                        ? 'bg-brand-500/20 border-brand-500/60 text-brand-300'
                        : 'border-brand-500/10 text-slate-500 hover:border-brand-500/30 hover:text-slate-300'
                    }`}
                  >
                    <span>{ISSUE_META[t].icon}</span>
                    <span>{t}</span>
                  </button>
                ))}
              </div>
            </Field>

            <Field label="Severity">
              <div className="grid grid-cols-2 gap-1.5">
                {SEVERITIES.map((s) => {
                  const meta = SEVERITY_META[s]
                  const active = form.severity === s
                  return (
                    <button
                      key={s}
                      type="button"
                      id={`new-case-severity-${s}`}
                      onClick={() => update('severity', s)}
                      className={`flex items-center justify-center gap-1.5 rounded-xl py-2 px-3 text-xs font-semibold border transition-all duration-150 ${
                        active
                          ? 'border-current'
                          : 'border-brand-500/10 text-slate-500 hover:text-slate-300'
                      }`}
                      style={active ? { color: meta.color, background: `${meta.color}18`, borderColor: `${meta.color}50` } : {}}
                    >
                      <span
                        className="w-2 h-2 rounded-full flex-shrink-0"
                        style={{ background: active ? meta.color : '#475569' }}
                      />
                      {meta.label}
                    </button>
                  )
                })}
              </div>
            </Field>
          </div>
        </div>

        {/* Symptom & Topology */}
        <div className="glass rounded-2xl p-5 space-y-5">
          <Field label="Symptom" hint="required — what the user observes">
            <textarea
              id="new-case-symptom"
              required
              rows={3}
              className="input resize-none"
              value={form.symptom}
              onChange={(e) => update('symptom', e.target.value)}
              placeholder="What is the user observing? Be specific — this is what the rule engine and AI reason over."
            />
          </Field>

          <Field label="Topology Notes" hint="optional">
            <textarea
              id="new-case-topology"
              rows={3}
              className="input resize-none"
              value={form.topology_notes}
              onChange={(e) => update('topology_notes', e.target.value)}
              placeholder="Relevant devices, interfaces, VLANs, subnets…"
            />
          </Field>
        </div>

        {/* Show output */}
        <div className="glass rounded-2xl p-5 space-y-5">
          <Field label="Show-command Output" hint="paste CLI output">
            <textarea
              id="new-case-show-output"
              rows={7}
              className="input input-mono resize-none"
              value={form.show_outputs}
              onChange={(e) => update('show_outputs', e.target.value)}
              placeholder={`SW-01# show interfaces trunk\nGi0/1   trunking   native VLAN 99\n\nSW-02# show interfaces trunk\nGi0/1   trunking   native VLAN 1`}
            />
          </Field>

          <Field label="Concept Tag" hint="optional">
            <input
              id="new-case-concept-tag"
              className="input"
              value={form.concept_tag}
              onChange={(e) => update('concept_tag', e.target.value)}
              placeholder="e.g. trunk-config"
            />
          </Field>
        </div>

        {/* Error */}
        {error && (
          <div className="glass rounded-xl px-4 py-3 text-sm text-rose-400 border border-rose-500/30 fade-in">
            ⚠ {error}
          </div>
        )}

        {/* Submit */}
        <button
          id="new-case-submit"
          type="submit"
          disabled={submitting}
          className="btn-primary w-full py-3 text-base"
        >
          {submitting ? (
            <>
              <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
              </svg>
              Creating case…
            </>
          ) : (
            'Create Case →'
          )}
        </button>
      </form>
    </div>
  )
}

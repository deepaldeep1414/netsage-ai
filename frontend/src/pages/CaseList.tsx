import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, Case } from '../api/client'
import Badge from '../components/Badge'

const ISSUE_TYPES = ['', 'vlan', 'gateway', 'dhcp', 'dns', 'routing', 'acl', 'nat', 'wireless']
const SEVERITIES  = ['', 'low', 'medium', 'high', 'critical']

const SEVERITY_ORDER: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3 }

export default function CaseList() {
  const [cases, setCases] = useState<Case[]>([])
  const [issueType, setIssueType] = useState('')
  const [severity, setSeverity]   = useState('')
  const [q, setQ]                 = useState('')
  const [loading, setLoading]     = useState(true)

  useEffect(() => {
    setLoading(true)
    api
      .listCases({ issue_type: issueType || undefined, severity: severity || undefined, q: q || undefined })
      .then((cs) => {
        // Sort by severity then created_at desc (server already sorts by created_at)
        const sorted = [...cs].sort((a, b) => {
          const sv = (SEVERITY_ORDER[a.severity] ?? 9) - (SEVERITY_ORDER[b.severity] ?? 9)
          return sv !== 0 ? sv : 0
        })
        setCases(sorted)
      })
      .finally(() => setLoading(false))
  }, [issueType, severity, q])

  return (
    <div className="space-y-6 fade-in">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">All Cases</h1>
          <p className="text-sm text-slate-500 mt-0.5">{cases.length} case{cases.length !== 1 ? 's' : ''} found</p>
        </div>
        <Link to="/cases/new" className="btn-primary" id="cases-new-case-btn">
          <span>+</span> New Case
        </Link>
      </div>

      {/* Filters */}
      <div className="glass rounded-2xl p-4 flex gap-3 flex-wrap items-center">
        <div className="relative flex-1 min-w-[200px]">
          <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-500 text-sm">🔍</span>
          <input
            id="cases-search"
            className="input pl-9"
            placeholder="Search title or symptom…"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
        </div>
        <select
          id="cases-filter-type"
          className="input"
          style={{ width: 'auto', minWidth: '140px' }}
          value={issueType}
          onChange={(e) => setIssueType(e.target.value)}
        >
          {ISSUE_TYPES.map((t) => (
            <option key={t} value={t}>{t || 'All issue types'}</option>
          ))}
        </select>
        <select
          id="cases-filter-severity"
          className="input"
          style={{ width: 'auto', minWidth: '130px' }}
          value={severity}
          onChange={(e) => setSeverity(e.target.value)}
        >
          {SEVERITIES.map((s) => (
            <option key={s} value={s}>{s || 'All severities'}</option>
          ))}
        </select>
      </div>

      {/* Table */}
      {loading ? (
        <div className="glass rounded-2xl overflow-hidden">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="px-4 py-3.5 border-b border-brand-500/5 flex gap-4">
              <div className="shimmer h-4 flex-1 rounded" />
              <div className="shimmer h-4 w-20 rounded" />
              <div className="shimmer h-4 w-16 rounded" />
              <div className="shimmer h-4 w-20 rounded" />
            </div>
          ))}
        </div>
      ) : (
        <div className="glass rounded-2xl overflow-hidden">
          {cases.length === 0 ? (
            <div className="px-4 py-16 text-center text-slate-500 text-sm">
              <div className="text-3xl mb-3">🔎</div>
              No cases match these filters.
            </div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Issue Type</th>
                  <th>Severity</th>
                  <th>Status</th>
                  <th>Created</th>
                </tr>
              </thead>
              <tbody>
                {cases.map((c) => (
                  <tr key={c.id} className="fade-in">
                    <td>
                      <Link
                        to={`/cases/${c.id}`}
                        className="font-medium text-brand-300 hover:text-brand-200 transition-colors"
                      >
                        {c.title}
                      </Link>
                    </td>
                    <td>
                      <span className="text-xs font-mono text-slate-400 uppercase tracking-wide">{c.issue_type}</span>
                    </td>
                    <td><Badge label={c.severity} /></td>
                    <td><Badge label={c.status} /></td>
                    <td className="text-xs text-slate-500">
                      {new Date(c.created_at).toLocaleDateString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  )
}

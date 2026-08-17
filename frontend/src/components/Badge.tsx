const COLOR_MAP: Record<string, string> = {
  // severity
  low:      'bg-slate-700/60 text-slate-300 border border-slate-600/50',
  medium:   'bg-amber-500/15 text-amber-300 border border-amber-500/30',
  high:     'bg-orange-500/15 text-orange-300 border border-orange-500/30',
  critical: 'bg-rose-500/15 text-rose-300 border border-rose-500/30',
  // confidence
  high_confidence:   'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30',
  medium_confidence: 'bg-amber-500/15 text-amber-300 border border-amber-500/30',
  low_confidence:    'bg-rose-500/15 text-rose-300 border border-rose-500/30',
  // rule results
  pass:    'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30',
  fail:    'bg-rose-500/15 text-rose-300 border border-rose-500/30',
  flagged: 'bg-amber-500/15 text-amber-300 border border-amber-500/30',
  // review decisions
  accept: 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30',
  edit:   'bg-amber-500/15 text-amber-300 border border-amber-500/30',
  reject: 'bg-rose-500/15 text-rose-300 border border-rose-500/30',
  // verification
  verified:     'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30',
  not_verified: 'bg-rose-500/15 text-rose-300 border border-rose-500/30',
  pending:      'bg-slate-600/30 text-slate-400 border border-slate-600/40',
  // status
  open:      'bg-brand-500/15 text-brand-300 border border-brand-500/30',
  diagnosed: 'bg-purple-500/15 text-purple-300 border border-purple-500/30',
  reviewed:  'bg-cyan-500/15 text-cyan-300 border border-cyan-500/30',
  closed:    'bg-slate-700/60 text-slate-400 border border-slate-600/50',
  // default
  default: 'bg-brand-500/15 text-brand-300 border border-brand-500/30',
}

export default function Badge({ label, variant }: { label: string; variant?: string }) {
  const key = variant ?? label.toLowerCase().replace(/\s+/g, '_')
  const cls = COLOR_MAP[key] ?? COLOR_MAP.default
  return (
    <span className={`badge ${cls}`}>
      {label}
    </span>
  )
}

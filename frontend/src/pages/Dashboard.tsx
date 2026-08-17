import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend,
} from 'recharts'
import { api, DashboardData } from '../api/client'

const CHART_COLORS = ['#6366f1', '#a855f7', '#22d3ee', '#10b981', '#f59e0b', '#f43f5e', '#8b5cf6', '#06b6d4']

const GRID_LINE = 'rgba(99,102,241,0.08)'
const AXIS_COLOR = 'rgba(148,163,184,0.5)'

function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload?.length) return null
  return (
    <div className="glass rounded-xl px-3 py-2 text-xs">
      <div className="font-semibold text-white mb-1">{label}</div>
      {payload.map((p: any, i: number) => (
        <div key={i} style={{ color: p.color }}>{p.name ?? 'Count'}: <span className="font-bold">{p.value}</span></div>
      ))}
    </div>
  )
}

function Kpi({ label, value, sub, icon, accent = '#6366f1' }: {
  label: string; value: string | number; sub?: string; icon: string; accent?: string
}) {
  return (
    <div className="stat-card fade-in group cursor-default">
      <div className="flex items-start justify-between">
        <div
          className="h-10 w-10 rounded-xl flex items-center justify-center text-lg mb-3 transition-transform duration-300 group-hover:scale-110"
          style={{ background: `${accent}20`, boxShadow: `0 0 16px ${accent}25` }}
        >
          {icon}
        </div>
        <div
          className="w-2 h-2 rounded-full mt-1"
          style={{ background: accent, boxShadow: `0 0 8px ${accent}` }}
        />
      </div>
      <div className="text-2xl font-bold text-white tracking-tight">{value}</div>
      <div className="label-xs mt-0.5">{label}</div>
      {sub && <div className="text-xs text-slate-500 mt-1.5 leading-relaxed">{sub}</div>}
    </div>
  )
}

function SectionHeader({ title }: { title: string }) {
  return (
    <div className="flex items-center gap-3 mb-4">
      <div className="h-px flex-1 bg-gradient-to-r from-brand-500/30 to-transparent" />
      <span className="label-xs text-brand-400">{title}</span>
      <div className="h-px flex-1 bg-gradient-to-l from-brand-500/30 to-transparent" />
    </div>
  )
}

export default function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.getDashboard().then(setData).catch((e) => setError(String(e)))
  }, [])

  if (error) return (
    <div className="glass rounded-2xl p-6 text-rose-400 text-sm fade-in">
      ⚠ Failed to load dashboard: {error}
    </div>
  )

  if (!data) return (
    <div className="space-y-6 fade-in">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="glass rounded-2xl p-5 h-28 shimmer" />
        ))}
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        <div className="glass rounded-2xl h-72 shimmer" />
        <div className="glass rounded-2xl h-72 shimmer" />
      </div>
    </div>
  )

  const issueData = Object.entries(data.issue_type_counts).map(([name, value]) => ({ name, value }))
  const severityData = Object.entries(data.severity_counts).map(([name, value]) => ({ name, value }))
  const decisions = data.review_decision_counts

  return (
    <div className="space-y-8 fade-in">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">Live metrics computed from stored records</p>
        </div>
        <Link
          to="/cases/new"
          className="btn-primary"
          id="dashboard-new-case-btn"
        >
          <span>+</span> New Case
        </Link>
      </div>

      {/* KPIs */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Kpi
          icon="📋"
          label="Total Cases"
          value={data.total_cases}
          accent="#6366f1"
        />
        <Kpi
          icon="🤝"
          label="AI Agreement Rate"
          value={`${Math.round(data.ai_agreement_rate * 100)}%`}
          sub={`accept: ${decisions.accept ?? 0} · edit: ${decisions.edit ?? 0} · reject: ${decisions.reject ?? 0}`}
          accent="#10b981"
        />
        <Kpi
          icon="✅"
          label="Verified Cases"
          value={data.verified_counts.verified ?? 0}
          sub={`not verified: ${data.verified_counts.not_verified ?? 0} · pending: ${data.verified_counts.pending ?? 0}`}
          accent="#22d3ee"
        />
        <Kpi
          icon="⚠"
          label="Grounding Flags"
          value={data.grounding_flag_count}
          sub={`AI unavailable on ${data.ai_unavailable_count} case(s)`}
          accent="#f59e0b"
        />
      </div>

      {/* Charts */}
      <div>
        <SectionHeader title="Issue Breakdown" />
        <div className="grid md:grid-cols-2 gap-4">
          {/* Bar chart */}
          <div className="glass rounded-2xl p-5">
            <div className="text-sm font-semibold text-white mb-4">Cases by Issue Type</div>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={issueData} barCategoryGap="30%">
                <CartesianGrid strokeDasharray="3 3" stroke={GRID_LINE} vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fill: AXIS_COLOR, fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fill: AXIS_COLOR, fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(99,102,241,0.06)' }} />
                <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                  {issueData.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Pie chart */}
          <div className="glass rounded-2xl p-5">
            <div className="text-sm font-semibold text-white mb-4">Cases by Severity</div>
            <ResponsiveContainer width="100%" height={240}>
              <PieChart>
                <Pie
                  data={severityData}
                  dataKey="value"
                  nameKey="name"
                  outerRadius={85}
                  innerRadius={45}
                  paddingAngle={3}
                  label={({ name, percent }) => `${name} ${Math.round(percent * 100)}%`}
                  labelLine={false}
                >
                  {severityData.map((_, i) => (
                    <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} stroke="transparent" />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
                <Legend
                  wrapperStyle={{ fontSize: '11px', color: AXIS_COLOR }}
                  iconType="circle"
                  iconSize={8}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <p className="text-xs text-slate-600 text-center pb-2">
        All metrics are computed live from stored case, review, and verification records — nothing is hardcoded.
      </p>
    </div>
  )
}

// Thin typed fetch wrapper. Base URL: in dev, Vite proxies /api -> the
// FastAPI backend (see vite.config.ts); in prod, set VITE_API_BASE_URL.
const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api'

export interface Case {
  id: string
  title: string
  symptom: string
  topology_notes: string
  show_outputs: string
  issue_type: string
  severity: string
  concept_tag: string
  expected_fault: string
  osi_layer_expected: string
  status: string
  notes: string
  created_at: string
}

export interface RuleResult {
  id: string
  rule_id: string
  status: 'pass' | 'fail' | 'flagged'
  evidence: string
  explanation: string
}

export interface Evidence {
  observation: string
  source: 'symptom' | 'topology' | 'show_output' | 'rule_checker'
  supports: string
}

export interface GroundingFlag {
  observation: string
  reason: string
}

export interface AIDiagnosis {
  id: string
  model: string
  available: boolean
  root_cause: string
  confidence: number
  confidence_level: 'low' | 'medium' | 'high'
  osi_layer: string
  evidence: Evidence[]
  alternative_causes: string[]
  next_command: string
  why_next_command: string
  fix_steps: string[]
  verification_steps: string[]
  safety_note: string
  grounding_flags: GroundingFlag[]
  created_at: string
}

export interface DiagnoseResponse {
  rule_results: RuleResult[]
  ai_diagnosis: AIDiagnosis | null
  ai_unavailable_reason: string | null
}

export interface Review {
  id: string
  case_id: string
  diagnosis_id: string | null
  decision: 'accept' | 'edit' | 'reject'
  corrected_result: string
  correction_reason: string
  reviewer_id: string
  created_at: string
}

export interface Verification {
  id: string
  case_id: string
  status: 'verified' | 'not_verified' | 'pending'
  verification_evidence: string
  verified_at: string
}

export interface CaseHistory {
  case: Case
  rule_results: RuleResult[]
  ai_diagnoses: AIDiagnosis[]
  reviews: Review[]
  verifications: Verification[]
}

export interface DashboardData {
  total_cases: number
  issue_type_counts: Record<string, number>
  severity_counts: Record<string, number>
  review_decision_counts: Record<string, number>
  ai_agreement_rate: number
  verified_counts: Record<string, number>
  grounding_flag_count: number
  ai_unavailable_count: number
}

// ── New: Case notes ──────────────────────────────────────────────────────────
export interface CaseNote {
  id: string
  case_id: string
  body: string
  author: string
  created_at: string
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail ? JSON.stringify(body.detail) : detail
    } catch {
      /* ignore parse errors */
    }
    throw new Error(`${res.status} ${detail}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  listCases: (params?: { issue_type?: string; severity?: string; status?: string; q?: string }) => {
    const qs = params
      ? '?' + new URLSearchParams(Object.entries(params).filter(([, v]) => v) as [string, string][]).toString()
      : ''
    return request<Case[]>(`/cases${qs}`)
  },
  getCase: (id: string) => request<Case>(`/cases/${id}`),
  getCaseHistory: (id: string) => request<CaseHistory>(`/cases/${id}/history`),
  createCase: (payload: Partial<Case>) =>
    request<Case>('/cases', { method: 'POST', body: JSON.stringify(payload) }),
  diagnoseCase: (id: string) =>
    request<DiagnoseResponse>(`/cases/${id}/diagnose`, { method: 'POST' }),
  reviewCase: (
    id: string,
    payload: { diagnosis_id?: string; decision: 'accept' | 'edit' | 'reject'; corrected_result?: string; correction_reason?: string }
  ) => request<Review>(`/cases/${id}/review`, { method: 'POST', body: JSON.stringify(payload) }),
  verifyCase: (id: string, payload: { status: 'verified' | 'not_verified' | 'pending'; verification_evidence?: string }) =>
    request<Verification>(`/cases/${id}/verify`, { method: 'POST', body: JSON.stringify(payload) }),
  getDashboard: () => request<DashboardData>('/dashboard'),

  // Notes
  listNotes:  (caseId: string) => request<CaseNote[]>(`/cases/${caseId}/notes`),
  addNote:    (caseId: string, body: string, author?: string) =>
    request<CaseNote>(`/cases/${caseId}/notes`, {
      method: 'POST',
      body: JSON.stringify({ body, author: author ?? 'demo-user' }),
    }),
  deleteNote: (caseId: string, noteId: string) =>
    request<void>(`/cases/${caseId}/notes/${noteId}`, { method: 'DELETE' }),
}

# NetSage AI — Build-Ready MVP

AI-assisted Cisco Packet Tracer troubleshooting assistant for students and
junior network engineers. Built from PRD v4.1 (Section 30 Master Build
Prompt) as a single autonomous build.

A user submits a symptom, topology notes, and show-command output. A
deterministic Python rule engine runs first. A single AI provider (Gemini,
free tier) then produces a structured diagnosis. A human reviewer must
Accept, Edit, or Reject every AI diagnosis before it counts as final. If
Gemini is unavailable, the app still works — it falls back to the
rule-engine result and labels AI as unavailable.

> ⚠️ **Read this before submitting the project.** Claude cannot operate
> Cisco Packet Tracer and cannot generate real show-command output. Every
> row in `backend/data/cases.csv` contains realistic **placeholder**
> show-command evidence, marked with a leading `[PLACEHOLDER -- replace
> with real Packet Tracer output before submission]` note. The grading
> rubric checks that AI responses quote or reference **actual**
> show-command evidence — your team must capture real output from Packet
> Tracer labs and replace every placeholder row before final submission.
> See "Placeholders to resolve before submission" below for the exact list.

---

## Architecture

```
React Frontend → FastAPI Backend → Python Rule Engine (incl. grounding check)
                                  → Gemini Call → Pydantic Validator
                                  → Human Review → Verification + Database
                                  → Dashboard
```

- **One AI provider** (Gemini, free tier) behind a small `AIProvider`
  interface (`backend/app/ai_provider.py`) with a single `diagnose()`
  method — adding a second provider later (Section 4 stretch goal) is a
  same-day task, not a rewrite.
- **One fallback path**: if Gemini fails, times out, or returns output
  that fails Pydantic validation (including confidence outside 0.0–1.0 or
  an invalid `osi_layer`), the app shows the rule-engine-only result and
  labels it "AI unavailable."
- **Grounding check** (`backend/app/grounding.py`) runs automatically
  after every successful AI call. It flags evidence observations that
  don't overlap with the submitted symptom/topology/show output — it
  never blocks the diagnosis from displaying, it only adds a warning
  badge for the human reviewer.

## Tech stack

React + TypeScript + Tailwind CSS · Python + FastAPI + Pydantic · SQLite ·
Gemini API (free tier) · Recharts.

## Repository layout

```
backend/
  app/
    main.py            FastAPI app, CORS, startup seeding
    models.py           SQLAlchemy ORM (cases, rule_results, ai_diagnoses, reviews, verifications)
    schemas.py           Pydantic schemas incl. the AI JSON contract
    database.py          SQLite engine/session
    rule_engine.py        6 deterministic rules
    grounding.py          Automated grounding check
    ai_provider.py        AIProvider interface + MockAIProvider + GeminiProvider
    seed.py                Loads data/cases.csv on first run
    routers/
      cases.py              /cases endpoints incl. diagnose/review/verify
      dashboard.py           /dashboard + /responsible-ai-log
  tests/                    pytest suite (rule engine, grounding, AI provider, API)
  data/cases.csv            30-case seed dataset (placeholder evidence, see warning above)
  prompts/diagnose_prompt.md  System + few-shot prompt used for Gemini calls
  requirements.txt
  .env.example
frontend/
  src/
    pages/                  Dashboard, NewCase, CaseList, CaseDetail, ResponsibleAILog
    components/               Layout, Badge
    api/client.ts               Typed fetch client
docs/
  responsible_ai_log.md     5+ corrected AI cases, generated from real review data
README.md                   (this file)
```

## Setup

### Backend

```bash
cd backend
py -3.12 -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt

cp .env.example .env
# Edit .env and set GEMINI_API_KEY to a free-tier key from
# https://aistudio.google.com/app/apikey
# Leave AI_PROVIDER=gemini to use the real API, or set AI_PROVIDER=mock
# to run entirely offline with MockAIProvider (no key needed).

uvicorn app.main:app --reload --port 9000
```

On first run, the app creates `backend/netsage.db` (SQLite) and seeds it
with the 30 cases in `data/cases.csv`. Visit `http://localhost:9000/health`
to confirm it's up, or `http://localhost:9000/docs` for interactive API
docs (FastAPI's built-in Swagger UI).

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:3000`. In dev, Vite proxies `/api/*` requests to
`http://localhost:9000` (see `vite.config.ts`) — no extra configuration
needed as long as the backend is running on port 9000.

### Running tests

```bash
cd backend
pytest -q
```

165 tests cover: all 6 rule-engine checks against known-good/known-bad
fixtures, edge cases (empty inputs, multi-rule simultaneous failures,
regression for interface-name CIDR false positives), the grounding check,
the Gemini call path with a fully mocked SDK (no network/quota used), the
rule-only fallback on invalid/missing AI output, Accept/Edit/Reject state
transitions (including the required correction-reason validation), the full
case lifecycle (create→diagnose→review→verify), the responsible-AI-log
endpoint, notes CRUD, and the case/dashboard API endpoints end-to-end.

---

## Demo script

1. Open the Dashboard — shows live case/issue-type/severity stats.
2. Open a case from **All Cases** (or create a new one).
3. Click **Run Rule Engine + AI Diagnosis** — see the 6 deterministic
   rule results, then the AI diagnosis with confidence, evidence (with
   any grounding-flag warnings), next command, and fix steps.
4. Submit **Accept** or **Edit** (Edit/Reject require a correction reason).
5. Optionally: stop the backend, unset `GEMINI_API_KEY`, or set
   `AI_PROVIDER=gemini` without a key, then re-run diagnosis on a new case
   to show the rule-only fallback path live — the UI clearly labels "AI
   unavailable."
6. Submit **Verification** evidence (post-fix show output) and mark the
   case Verified.
7. Open **Responsible AI Log** to see corrected cases side by side with
   the original AI output.

---

## Placeholders to resolve before submission

Every row in `backend/data/cases.csv` was generated as realistic
placeholder data so the app is fully testable end-to-end without access to
Cisco Packet Tracer. **All 30 rows** need their `show_outputs` field
replaced with real captured output, and their `notes` column's
`[PLACEHOLDER]` marker removed once verified. Run this to list them:

```bash
cd backend
python3 -c "
import csv
with open('data/cases.csv') as f:
    for row in csv.DictReader(f):
        if 'PLACEHOLDER' in row['show_outputs']:
            print(row['title'])
"
```

Also replace the demo verification evidence generated during development
(entries containing `[PLACEHOLDER]` in the Verification history on any
case) with real post-fix show-command output.

`docs/responsible_ai_log.md` was generated from real Accept/Edit/Reject
review records made against `MockAIProvider` output during development.
Before submission, re-run the same review workflow against the real
Gemini API (`AI_PROVIDER=gemini`) so the log reflects genuine model
mistakes rather than the mock provider's deterministic rule-based stub
responses.

## Acceptance criteria status (PRD Section 26)

| Criterion | Status |
|---|---|
| User can create and save a case | ✅ `POST /cases`, `NewCase` page |
| Rule checker runs, correct pass/fail on test configs | ✅ 6 rules, unit-tested against known-good/known-bad fixtures |
| Grounding check flags unverified evidence | ✅ `grounding.py`, unit-tested with present/absent/partial cases |
| Gemini produces valid structured diagnosis when available | ✅ `GeminiProvider` + `AIDiagnosisContract` (range/enum validated) |
| Invalid/failed Gemini call falls back to rule-only result | ✅ any `AIProviderError` or `ValidationError` → fallback, tested |
| Human can Accept/Edit/Reject; original AI output preserved | ✅ `reviews` table never mutates `ai_diagnoses` rows |
| Verification can be recorded, marks case status | ✅ `POST /cases/{id}/verify` |
| Dashboard metrics come from stored data | ✅ `GET /dashboard` aggregates live from SQLite, no hardcoded values |
| ≥30 cases exist, seeded, placeholder evidence marked TODO | ✅ 30 cases across all 8 domains (see distribution below); **still placeholder — see warning above** |
| ≥5 corrected AI cases documented | ✅ 6 documented in `docs/responsible_ai_log.md`, generated from real review records |
| No API key ever exposed to the browser | ✅ `GEMINI_API_KEY` read only in `backend/app/ai_provider.py` from `.env`; never included in any frontend bundle or API response |

Case distribution (matches PRD Section 11 exactly):

| Domain | Cases |
|---|---|
| VLAN | 4 |
| Gateway | 3 |
| DHCP | 4 |
| DNS | 3 |
| Routing | 5 |
| ACL | 4 |
| NAT | 3 |
| Wireless | 4 |
| **Total** | **30** |

## Known assumptions / simplifications (per Section 30's "choose the
simplest option consistent with the MVP column" instruction)

- Reviewer identity is a free-text `reviewer_id` field defaulting to
  `"demo-reviewer"` — there is no auth/login system in the MVP (not in
  scope per Section 6 Non-Goals).
- `diagnose` is safely re-runnable on the same case: it clears and
  re-inserts that case's rule results and appends a new `ai_diagnoses`
  row each time, so re-running never loses review/verification history
  tied to earlier diagnoses.
- The grounding check's keyword-overlap approach is intentionally simple
  (substring/keyword matching, not semantic similarity) per Section 6's
  explicit non-goal: it's a cheap first-pass signal, not a correctness
  proof.
- Docker/Postgres are not included, per Section 19 ("skip it if it eats
  into Week 1–2 case-building time") — SQLite is the default and only
  supported datastore in this build.

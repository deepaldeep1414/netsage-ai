import json
from collections import Counter

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..routers.cases import _diagnosis_to_out

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard", response_model=schemas.DashboardOut)
def get_dashboard(db: Session = Depends(get_db)):
    cases = db.query(models.Case).all()
    reviews = db.query(models.Review).all()
    verifications = db.query(models.Verification).all()
    diagnoses = db.query(models.AIDiagnosis).all()

    issue_type_counts = dict(Counter(c.issue_type for c in cases))
    severity_counts = dict(Counter(c.severity for c in cases))

    decision_counts = dict(Counter(r.decision for r in reviews))
    total_decisions = sum(decision_counts.values())
    ai_agreement_rate = (
        decision_counts.get("accept", 0) / total_decisions if total_decisions else 0.0
    )

    # latest verification per case
    latest_by_case = {}
    for v in sorted(verifications, key=lambda x: x.verified_at):
        latest_by_case[v.case_id] = v.status
    verified_counts = dict(Counter(latest_by_case.values()))

    grounding_flag_count = 0
    ai_unavailable_count = 0
    for d in diagnoses:
        if not d.available:
            ai_unavailable_count += 1
            continue
        flags = json.loads(d.grounding_flags_json or "[]")
        if flags:
            grounding_flag_count += 1

    return schemas.DashboardOut(
        total_cases=len(cases),
        issue_type_counts=issue_type_counts,
        severity_counts=severity_counts,
        review_decision_counts=decision_counts,
        ai_agreement_rate=round(ai_agreement_rate, 4),
        verified_counts=verified_counts,
        grounding_flag_count=grounding_flag_count,
        ai_unavailable_count=ai_unavailable_count,
    )


@router.get("/responsible-ai-log")
def get_responsible_ai_log(db: Session = Depends(get_db)):
    """PRD Section 16/22/28: at least 5 cases where a human corrected the
    AI, shown side by side with the original AI output. This surfaces
    every edit/reject review (not just 5) -- the docs/responsible_ai_log.md
    file is where the team deliberately curates the required 5+."""
    reviews = (
        db.query(models.Review)
        .filter(models.Review.decision.in_(["edit", "reject"]))
        .order_by(models.Review.created_at.desc())
        .all()
    )
    entries = []
    for r in reviews:
        case = db.get(models.Case, r.case_id)
        diagnosis = db.get(models.AIDiagnosis, r.diagnosis_id) if r.diagnosis_id else None
        entries.append({
            "case": schemas.CaseOut.model_validate(case) if case else None,
            "original_ai_diagnosis": _diagnosis_to_out(diagnosis) if diagnosis else None,
            "review": schemas.ReviewOut.model_validate(r),
        })
    return {"count": len(entries), "entries": entries}

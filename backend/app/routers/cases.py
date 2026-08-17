import json
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import ValidationError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..ai_provider import AIProviderError, get_provider
from ..database import get_db
from ..grounding import check_evidence_grounding
from ..rule_engine import run_rule_engine
from ..schemas import AIDiagnosisContract

router = APIRouter(prefix="/cases", tags=["cases"])


# ---------------------------------------------------------------------------
# FR-01 Case creation / listing
# ---------------------------------------------------------------------------
@router.post("", response_model=schemas.CaseOut, status_code=201)
def create_case(payload: schemas.CaseCreate, db: Session = Depends(get_db)):
    case = models.Case(**payload.model_dump())
    db.add(case)
    db.commit()
    db.refresh(case)
    return case


@router.get("", response_model=List[schemas.CaseOut])
def list_cases(
    issue_type: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    status_: Optional[str] = Query(None, alias="status"),
    q: Optional[str] = Query(None, description="search title/symptom"),
    db: Session = Depends(get_db),
):
    query = db.query(models.Case)
    if issue_type:
        query = query.filter(models.Case.issue_type == issue_type)
    if severity:
        query = query.filter(models.Case.severity == severity)
    if status_:
        query = query.filter(models.Case.status == status_)
    if q:
        like = f"%{q}%"
        query = query.filter(
            (models.Case.title.ilike(like)) | (models.Case.symptom.ilike(like))
        )
    return query.order_by(models.Case.created_at.desc()).all()


@router.get("/{case_id}", response_model=schemas.CaseOut)
def get_case(case_id: str, db: Session = Depends(get_db)):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    return case


@router.get("/{case_id}/history")
def get_case_history(case_id: str, db: Session = Depends(get_db)):
    """Full timeline for the Case Details page: rule results, AI
    diagnoses, reviews, verifications, all in one call."""
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    return {
        "case": schemas.CaseOut.model_validate(case),
        "rule_results": [schemas.RuleResultOut.model_validate(r) for r in case.rule_results],
        "ai_diagnoses": [_diagnosis_to_out(d) for d in case.ai_diagnoses],
        "reviews": [schemas.ReviewOut.model_validate(r) for r in case.reviews],
        "verifications": [schemas.VerificationOut.model_validate(v) for v in case.verifications],
    }


# ---------------------------------------------------------------------------
# FR-03/04/05/06/07/12 Diagnose: rule engine -> Gemini -> Pydantic -> grounding
# ---------------------------------------------------------------------------
def _diagnosis_to_out(d: models.AIDiagnosis) -> schemas.AIDiagnosisOut:
    return schemas.AIDiagnosisOut(
        id=d.id,
        model=d.model,
        available=bool(d.available),
        root_cause=d.root_cause,
        confidence=d.confidence,
        confidence_level=d.confidence_level,
        osi_layer=d.osi_layer,
        evidence=json.loads(d.evidence_json),
        alternative_causes=json.loads(d.alternative_causes_json),
        next_command=d.next_command,
        why_next_command=d.why_next_command,
        fix_steps=json.loads(d.fix_steps_json),
        verification_steps=json.loads(d.verification_steps_json),
        safety_note=d.safety_note,
        grounding_flags=json.loads(d.grounding_flags_json),
        created_at=d.created_at,
    )


@router.post("/{case_id}/diagnose", response_model=schemas.DiagnoseResponse)
def diagnose_case(case_id: str, db: Session = Depends(get_db)):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")

    # Step 1: deterministic rule engine -- always runs, independent of AI.
    rule_results = run_rule_engine(case)

    # Clear previous rule results for this case (diagnose is idempotent/re-runnable).
    db.query(models.RuleResult).filter(models.RuleResult.case_id == case_id).delete()
    for r in rule_results:
        db.add(models.RuleResult(case_id=case_id, **r))
    db.commit()

    # Step 2: attempt the AI call. Any failure (missing key, network,
    # bad JSON) or Pydantic validation failure -> rule-only fallback.
    ai_unavailable_reason = None
    validated: Optional[AIDiagnosisContract] = None
    raw_response = ""
    model_name = "rule-engine-only"

    try:
        provider = get_provider()
        model_name = getattr(provider, "model_name", provider.__class__.__name__)
        case_context = {
            "title": case.title,
            "issue_type": case.issue_type,
            "severity": case.severity,
            "symptom": case.symptom,
            "topology_notes": case.topology_notes,
            "show_outputs": case.show_outputs,
            "rule_results": rule_results,
        }
        raw = provider.diagnose(case_context)
        raw_response = raw.pop("_raw_response", json.dumps(raw))
        validated = AIDiagnosisContract(**raw)
    except AIProviderError as e:
        ai_unavailable_reason = f"AI unavailable: {e}"
    except ValidationError as e:
        ai_unavailable_reason = f"AI unavailable: response failed validation ({e.error_count()} error(s))"
    except Exception as e:  # noqa: BLE001 - never let an AI hiccup break the case
        ai_unavailable_reason = f"AI unavailable: unexpected error ({e})"

    if validated is None:
        # FR-07 fallback: store a stub AIDiagnosis row marked unavailable so
        # the UI/dashboard can count it, but it is never treated as a real diagnosis.
        stub = models.AIDiagnosis(
            case_id=case_id,
            model=model_name,
            available=0,
            root_cause="",
            confidence=0.0,
            confidence_level="low",
            osi_layer="Unknown",
            evidence_json="[]",
            alternative_causes_json="[]",
            next_command="",
            why_next_command="",
            fix_steps_json="[]",
            verification_steps_json="[]",
            safety_note="",
            grounding_flags_json="[]",
            raw_response=raw_response,
        )
        db.add(stub)
        case.status = "diagnosed"
        db.commit()
        return schemas.DiagnoseResponse(
            rule_results=[schemas.RuleResultOut.model_validate(
                db.query(models.RuleResult).filter(models.RuleResult.case_id == case_id).all()[i]
            ) for i in range(len(rule_results))],
            ai_diagnosis=None,
            ai_unavailable_reason=ai_unavailable_reason or "AI unavailable",
        )

    # Step 3: grounding check (FR-12) -- runs only after a successful,
    # validated AI response. Never blocks display; only adds flags.
    grounding_flags = check_evidence_grounding(
        [e.model_dump() for e in validated.evidence], case
    )

    diagnosis = models.AIDiagnosis(
        case_id=case_id,
        model=model_name,
        available=1,
        root_cause=validated.root_cause,
        confidence=validated.confidence,
        confidence_level=validated.confidence_level.value,
        osi_layer=validated.osi_layer.value,
        evidence_json=json.dumps([e.model_dump() for e in validated.evidence]),
        alternative_causes_json=json.dumps(validated.alternative_causes),
        next_command=validated.next_command,
        why_next_command=validated.why_next_command,
        fix_steps_json=json.dumps(validated.fix_steps),
        verification_steps_json=json.dumps(validated.verification_steps),
        safety_note=validated.safety_note,
        grounding_flags_json=json.dumps(grounding_flags),
        raw_response=raw_response,
    )
    db.add(diagnosis)
    case.status = "diagnosed"
    db.commit()
    db.refresh(diagnosis)

    stored_rule_results = db.query(models.RuleResult).filter(models.RuleResult.case_id == case_id).all()

    return schemas.DiagnoseResponse(
        rule_results=[schemas.RuleResultOut.model_validate(r) for r in stored_rule_results],
        ai_diagnosis=_diagnosis_to_out(diagnosis),
        ai_unavailable_reason=None,
    )


# ---------------------------------------------------------------------------
# FR-08/09 Human review
# ---------------------------------------------------------------------------
@router.post("/{case_id}/review", response_model=schemas.ReviewOut, status_code=201)
def review_case(case_id: str, payload: schemas.ReviewCreate, db: Session = Depends(get_db)):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")

    if payload.diagnosis_id:
        diagnosis = db.get(models.AIDiagnosis, payload.diagnosis_id)
        if not diagnosis or diagnosis.case_id != case_id:
            raise HTTPException(400, "diagnosis_id does not belong to this case")

    review = models.Review(
        case_id=case_id,
        diagnosis_id=payload.diagnosis_id,
        decision=payload.decision.value,
        corrected_result=payload.corrected_result,
        correction_reason=payload.correction_reason,
        reviewer_id=payload.reviewer_id,
    )
    db.add(review)
    case.status = "reviewed"
    db.commit()
    db.refresh(review)
    return review


@router.get("/{case_id}/reviews", response_model=List[schemas.ReviewOut])
def list_reviews(case_id: str, db: Session = Depends(get_db)):
    return db.query(models.Review).filter(models.Review.case_id == case_id).all()


# ---------------------------------------------------------------------------
# FR-10 Verification
# ---------------------------------------------------------------------------
@router.post("/{case_id}/verify", response_model=schemas.VerificationOut, status_code=201)
def verify_case(case_id: str, payload: schemas.VerificationCreate, db: Session = Depends(get_db)):
    case = db.get(models.Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")

    verification = models.Verification(
        case_id=case_id,
        status=payload.status.value,
        verification_evidence=payload.verification_evidence,
    )
    db.add(verification)
    case.status = payload.status.value
    db.commit()
    db.refresh(verification)
    return verification

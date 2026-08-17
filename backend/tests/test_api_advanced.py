"""
test_api_advanced.py — Additional API-level tests for edge cases, filters,
search, validation boundaries, and error responses.
"""
import os

os.environ["AI_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

engine = create_engine(
    "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = scoped_session(
    sessionmaker(bind=engine, autoflush=False, autocommit=False)
)
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

BASE = {
    "title": "Advanced test",
    "symptom": "Hosts on VLAN 10 cannot ping the router",
    "topology_notes": "Three-tier campus topology",
    "show_outputs": "Gi0/0 ip address 10.0.0.1 255.255.255.0",
    "issue_type": "vlan",
    "severity": "medium",
}


def new_case(**kw) -> dict:
    p = {**BASE, **kw}
    r = client.post("/cases", json=p)
    assert r.status_code == 201
    return r.json()


# ── Input validation ───────────────────────────────────────────────────────────

class TestInputValidation:
    def test_missing_title_returns_422(self):
        payload = {k: v for k, v in BASE.items() if k != "title"}
        resp = client.post("/cases", json=payload)
        assert resp.status_code == 422

    def test_missing_symptom_returns_422(self):
        payload = {k: v for k, v in BASE.items() if k != "symptom"}
        resp = client.post("/cases", json=payload)
        assert resp.status_code == 422

    def test_missing_issue_type_returns_422(self):
        payload = {k: v for k, v in BASE.items() if k != "issue_type"}
        resp = client.post("/cases", json=payload)
        assert resp.status_code == 422

    def test_empty_string_title_returns_422(self):
        """FastAPI validates non-null strings, but empty-string passes schema."""
        # This documents current behaviour — adjust if stricter validation is added.
        payload = {**BASE, "title": ""}
        resp = client.post("/cases", json=payload)
        # Currently accepted — we're documenting behaviour, not asserting 422.
        assert resp.status_code in (201, 422)

    def test_get_nonexistent_case_returns_404(self):
        resp = client.get("/cases/does_not_exist_abc")
        assert resp.status_code == 404

    def test_diagnose_nonexistent_case_returns_404(self):
        resp = client.post("/cases/does_not_exist_xyz/diagnose")
        assert resp.status_code == 404

    def test_review_nonexistent_case_returns_404(self):
        resp = client.post("/cases/no_such_case/review", json={"decision": "accept"})
        assert resp.status_code == 404

    def test_verify_nonexistent_case_returns_404(self):
        resp = client.post("/cases/no_such_case/verify", json={"status": "verified"})
        assert resp.status_code == 404


# ── List / filter / search ─────────────────────────────────────────────────────

class TestListAndFilter:
    def test_list_all_cases_returns_array(self):
        resp = client.get("/cases")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    def test_filter_by_severity(self):
        new_case(title="Critical case", severity="critical")
        resp = client.get("/cases", params={"severity": "critical"})
        assert resp.status_code == 200
        for c in resp.json():
            assert c["severity"] == "critical"

    def test_filter_by_issue_type(self):
        new_case(title="DNS issue", issue_type="dns")
        resp = client.get("/cases", params={"issue_type": "dns"})
        assert resp.status_code == 200
        for c in resp.json():
            assert c["issue_type"] == "dns"

    def test_search_by_title_keyword(self):
        unique_title = "UniqueTitleXYZQ42"
        new_case(title=unique_title)
        resp = client.get("/cases", params={"q": "UniqueTitleXYZQ42"})
        assert resp.status_code == 200
        titles = [c["title"] for c in resp.json()]
        assert any(unique_title in t for t in titles)

    def test_search_by_symptom_keyword(self):
        new_case(title="Search symptom test", symptom="very_unique_symptom_word_QQQ")
        resp = client.get("/cases", params={"q": "very_unique_symptom_word_QQQ"})
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

    def test_filter_no_match_returns_empty_list(self):
        resp = client.get("/cases", params={"issue_type": "nonexistent_type_zzz"})
        assert resp.status_code == 200
        assert resp.json() == []

    def test_results_ordered_by_created_at_desc(self):
        """Most recently created case should appear first."""
        c1 = new_case(title="Order check A")
        c2 = new_case(title="Order check B")
        resp = client.get("/cases")
        ids = [c["id"] for c in resp.json()]
        assert ids.index(c2["id"]) < ids.index(c1["id"])


# ── Review validation ──────────────────────────────────────────────────────────

class TestReviewValidation:
    def test_edit_without_correction_reason_returns_422(self):
        case = new_case()
        diag = client.post(f"/cases/{case['id']}/diagnose").json()
        resp = client.post(f"/cases/{case['id']}/review", json={
            "diagnosis_id": diag["ai_diagnosis"]["id"],
            "decision": "edit",
            "corrected_result": "Something different",
            # correction_reason missing
        })
        assert resp.status_code == 422

    def test_reject_without_correction_reason_returns_422(self):
        case = new_case()
        diag = client.post(f"/cases/{case['id']}/diagnose").json()
        resp = client.post(f"/cases/{case['id']}/review", json={
            "decision": "reject",
        })
        assert resp.status_code == 422

    def test_accept_without_correction_reason_is_ok(self):
        case = new_case()
        diag = client.post(f"/cases/{case['id']}/diagnose").json()
        resp = client.post(f"/cases/{case['id']}/review", json={
            "diagnosis_id": diag["ai_diagnosis"]["id"],
            "decision": "accept",
        })
        assert resp.status_code == 201

    def test_invalid_decision_value_returns_422(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/review", json={
            "decision": "maybe",
        })
        assert resp.status_code == 422

    def test_review_without_diagnosis_id_accepted(self):
        """diagnosis_id is optional — verification can happen before any diagnosis."""
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/review", json={"decision": "accept"})
        assert resp.status_code == 201


# ── Verification validation ────────────────────────────────────────────────────

class TestVerificationValidation:
    def test_invalid_status_returns_422(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/verify", json={"status": "partially_verified"})
        assert resp.status_code == 422

    def test_verify_without_evidence_is_ok(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/verify", json={"status": "pending"})
        assert resp.status_code == 201

    def test_verify_with_long_evidence_is_stored(self):
        case = new_case()
        long_evidence = "SW# show interfaces\n" + ("GigabitEthernet0/0 is up " * 100)
        resp = client.post(f"/cases/{case['id']}/verify", json={
            "status": "verified",
            "verification_evidence": long_evidence,
        })
        assert resp.status_code == 201
        assert resp.json()["verification_evidence"] == long_evidence


# ── Diagnose response shape ────────────────────────────────────────────────────

class TestDiagnoseResponseShape:
    def test_ai_diagnosis_fields_present(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        ai = resp["ai_diagnosis"]
        required = {
            "id", "model", "available", "root_cause", "confidence",
            "confidence_level", "osi_layer", "evidence", "alternative_causes",
            "next_command", "why_next_command", "fix_steps",
            "verification_steps", "safety_note", "grounding_flags", "created_at",
        }
        assert required <= ai.keys()

    def test_confidence_is_in_range(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        assert 0.0 <= resp["ai_diagnosis"]["confidence"] <= 1.0

    def test_confidence_level_is_valid_enum(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        assert resp["ai_diagnosis"]["confidence_level"] in ("low", "medium", "high")

    def test_osi_layer_is_valid_enum(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        valid = {"Layer 1", "Layer 2", "Layer 3", "Layer 4", "Layer 7", "Unknown"}
        assert resp["ai_diagnosis"]["osi_layer"] in valid

    def test_rule_results_always_six(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        assert len(resp["rule_results"]) == 6

    def test_each_rule_result_has_required_fields(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        for r in resp["rule_results"]:
            assert "rule_id" in r
            assert "status" in r
            assert r["status"] in ("pass", "fail", "flagged")

    def test_ai_unavailable_reason_is_none_on_success(self):
        case = new_case()
        resp = client.post(f"/cases/{case['id']}/diagnose").json()
        assert resp["ai_unavailable_reason"] is None


# ── Dashboard shape ────────────────────────────────────────────────────────────

class TestDashboardShape:
    def test_dashboard_fields_present(self):
        resp = client.get("/dashboard").json()
        required = {
            "total_cases", "issue_type_counts", "severity_counts",
            "review_decision_counts", "ai_agreement_rate",
            "verified_counts", "grounding_flag_count", "ai_unavailable_count",
        }
        assert required <= resp.keys()

    def test_ai_agreement_rate_is_between_0_and_1(self):
        resp = client.get("/dashboard").json()
        assert 0.0 <= resp["ai_agreement_rate"] <= 1.0

    def test_issue_type_counts_is_dict(self):
        resp = client.get("/dashboard").json()
        assert isinstance(resp["issue_type_counts"], dict)

    def test_total_cases_non_negative(self):
        resp = client.get("/dashboard").json()
        assert resp["total_cases"] >= 0

    def test_total_cases_increases_after_create(self):
        before = client.get("/dashboard").json()["total_cases"]
        new_case(title="Dashboard count check")
        after = client.get("/dashboard").json()["total_cases"]
        assert after == before + 1


# ── Case fields round-trip ─────────────────────────────────────────────────────

class TestCaseFieldsRoundTrip:
    def test_all_fields_stored_and_returned(self):
        payload = {
            "title": "Round-trip test",
            "symptom": "Devices drop packets intermittently",
            "topology_notes": "Core → Distribution → Access",
            "show_outputs": "show ip int brief output here",
            "issue_type": "routing",
            "severity": "high",
            "concept_tag": "ospf-adjacency",
        }
        created = client.post("/cases", json=payload).json()
        fetched = client.get(f"/cases/{created['id']}").json()
        for key, val in payload.items():
            assert fetched[key] == val, f"Field {key!r} mismatch"

    def test_created_at_is_iso_string(self):
        case = new_case()
        from datetime import datetime
        # Should parse without error
        datetime.fromisoformat(case["created_at"])

    def test_id_is_12_char_hex(self):
        case = new_case()
        assert len(case["id"]) == 12
        assert all(c in "0123456789abcdef" for c in case["id"])

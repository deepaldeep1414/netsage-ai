import os

os.environ["AI_PROVIDER"] = "mock"
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# In-memory SQLite shared across the test session via StaticPool.
engine = create_engine(
    "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = scoped_session(sessionmaker(bind=engine, autoflush=False, autocommit=False))
Base.metadata.create_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


def make_case_payload(**overrides):
    payload = {
        "title": "Test VLAN case",
        "symptom": "PC cannot reach anything on VLAN 10",
        "topology_notes": "Access port should be VLAN 10",
        "show_outputs": "interface administratively down",
        "issue_type": "vlan",
        "severity": "medium",
    }
    payload.update(overrides)
    return payload


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_create_and_get_case():
    resp = client.post("/cases", json=make_case_payload())
    assert resp.status_code == 201
    case = resp.json()
    assert case["issue_type"] == "vlan"

    resp2 = client.get(f"/cases/{case['id']}")
    assert resp2.status_code == 200
    assert resp2.json()["id"] == case["id"]


def test_list_cases_filters_by_issue_type():
    client.post("/cases", json=make_case_payload(title="ACL case", issue_type="acl"))
    resp = client.get("/cases", params={"issue_type": "acl"})
    assert resp.status_code == 200
    assert all(c["issue_type"] == "acl" for c in resp.json())


def test_diagnose_with_mock_provider_returns_ai_result():
    resp = client.post("/cases", json=make_case_payload())
    case_id = resp.json()["id"]

    diag_resp = client.post(f"/cases/{case_id}/diagnose")
    assert diag_resp.status_code == 200
    body = diag_resp.json()
    assert len(body["rule_results"]) == 6
    assert body["ai_diagnosis"] is not None
    assert 0.0 <= body["ai_diagnosis"]["confidence"] <= 1.0
    assert body["ai_unavailable_reason"] is None


def test_diagnose_falls_back_when_ai_provider_errors(monkeypatch):
    """Forcing an unset key on a 'gemini' provider selection simulates the
    real-world fallback path (FR-07) without hitting the network."""
    resp = client.post("/cases", json=make_case_payload())
    case_id = resp.json()["id"]

    monkeypatch.setenv("AI_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    try:
        diag_resp = client.post(f"/cases/{case_id}/diagnose")
        assert diag_resp.status_code == 200
        body = diag_resp.json()
        assert body["ai_diagnosis"] is None
        assert "unavailable" in body["ai_unavailable_reason"].lower()
        # Rule results still present -- the app stays useful.
        assert len(body["rule_results"]) == 6
    finally:
        monkeypatch.setenv("AI_PROVIDER", "mock")


def test_review_accept_edit_reject_transitions():
    resp = client.post("/cases", json=make_case_payload())
    case_id = resp.json()["id"]
    diag = client.post(f"/cases/{case_id}/diagnose").json()
    diagnosis_id = diag["ai_diagnosis"]["id"]

    accept_resp = client.post(f"/cases/{case_id}/review", json={
        "diagnosis_id": diagnosis_id, "decision": "accept",
    })
    assert accept_resp.status_code == 201
    assert accept_resp.json()["decision"] == "accept"

    edit_resp = client.post(f"/cases/{case_id}/review", json={
        "diagnosis_id": diagnosis_id, "decision": "edit",
        "corrected_result": "Actually a DHCP issue", "correction_reason": "Root cause was misidentified",
    })
    assert edit_resp.status_code == 201

    # Reject without a reason should fail validation (422).
    bad_reject = client.post(f"/cases/{case_id}/review", json={
        "diagnosis_id": diagnosis_id, "decision": "reject",
    })
    assert bad_reject.status_code == 422

    good_reject = client.post(f"/cases/{case_id}/review", json={
        "diagnosis_id": diagnosis_id, "decision": "reject", "correction_reason": "Completely wrong",
    })
    assert good_reject.status_code == 201


def test_verify_case():
    resp = client.post("/cases", json=make_case_payload())
    case_id = resp.json()["id"]
    verify_resp = client.post(f"/cases/{case_id}/verify", json={
        "status": "verified", "verification_evidence": "ping succeeded after fix",
    })
    assert verify_resp.status_code == 201
    assert verify_resp.json()["status"] == "verified"


def test_dashboard_reflects_stored_data():
    resp = client.post("/cases", json=make_case_payload(title="Dashboard case", issue_type="dns"))
    case_id = resp.json()["id"]
    client.post(f"/cases/{case_id}/diagnose")

    dash = client.get("/dashboard")
    assert dash.status_code == 200
    body = dash.json()
    assert body["total_cases"] >= 1
    assert "dns" in body["issue_type_counts"]


# ── Notes ──────────────────────────────────────────────────────────────────────

def test_notes_crud_lifecycle():
    """Create a case, add two notes, list them, delete one, confirm it's gone."""
    resp = client.post("/cases", json=make_case_payload(title="Notes test case"))
    case_id = resp.json()["id"]

    # Add two notes
    n1 = client.post(f"/cases/{case_id}/notes", json={"body": "First observation"})
    assert n1.status_code == 201
    assert n1.json()["body"] == "First observation"
    note1_id = n1.json()["id"]

    n2 = client.post(f"/cases/{case_id}/notes", json={"body": "Second note"})
    assert n2.status_code == 201

    # List — should have both
    lst = client.get(f"/cases/{case_id}/notes")
    assert lst.status_code == 200
    assert len(lst.json()) >= 2

    # Delete first note
    del_resp = client.delete(f"/cases/{case_id}/notes/{note1_id}")
    assert del_resp.status_code == 204

    # List again — first note gone
    lst2 = client.get(f"/cases/{case_id}/notes")
    ids = [n["id"] for n in lst2.json()]
    assert note1_id not in ids


def test_notes_returns_404_for_unknown_case():
    resp = client.get("/cases/doesnotexist999/notes")
    assert resp.status_code == 404


def test_note_body_is_trimmed():
    """Leading/trailing whitespace should be stripped server-side."""
    resp = client.post("/cases", json=make_case_payload(title="Trim test"))
    case_id = resp.json()["id"]
    n = client.post(f"/cases/{case_id}/notes", json={"body": "  spaced out  "})
    assert n.json()["body"] == "spaced out"

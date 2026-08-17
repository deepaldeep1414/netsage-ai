"""
test_pipeline.py — End-to-end integration tests for the full case lifecycle.

These tests run the complete flow:
  create case → diagnose (rule engine + mock AI) → human review → verify

They verify that state transitions are coherent, stored data is consistent
across endpoints, and every piece of the pipeline produces the expected shape.
"""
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


# ── helpers ────────────────────────────────────────────────────────────────────

def create_case(**overrides) -> dict:
    payload = {
        "title": "Pipeline test case",
        "symptom": "Host cannot ping the default gateway",
        "topology_notes": "Router R1 Gi0/0 connected to SW1",
        "show_outputs": "interface GigabitEthernet0/0\n  ip address 10.0.0.1 255.255.255.0",
        "issue_type": "gateway",
        "severity": "high",
    }
    payload.update(overrides)
    resp = client.post("/cases", json=payload)
    assert resp.status_code == 201
    return resp.json()


# ── Full lifecycle ─────────────────────────────────────────────────────────────

class TestFullLifecycle:
    def test_create_status_is_new(self):
        case = create_case(title="Status check")
        assert case["status"] == "new"

    def test_diagnose_sets_status_to_diagnosed(self):
        case = create_case(title="Status after diagnose")
        client.post(f"/cases/{case['id']}/diagnose")
        updated = client.get(f"/cases/{case['id']}").json()
        assert updated["status"] == "diagnosed"

    def test_review_sets_status_to_reviewed(self):
        case = create_case(title="Status after review")
        diag = client.post(f"/cases/{case['id']}/diagnose").json()
        client.post(f"/cases/{case['id']}/review", json={
            "diagnosis_id": diag["ai_diagnosis"]["id"],
            "decision": "accept",
        })
        updated = client.get(f"/cases/{case['id']}").json()
        assert updated["status"] == "reviewed"

    def test_verify_sets_status_to_verified(self):
        case = create_case(title="Status after verify")
        client.post(f"/cases/{case['id']}/diagnose")
        client.post(f"/cases/{case['id']}/verify", json={"status": "verified"})
        updated = client.get(f"/cases/{case['id']}").json()
        assert updated["status"] == "verified"

    def test_verify_not_verified_sets_status(self):
        case = create_case(title="Not verified case")
        client.post(f"/cases/{case['id']}/diagnose")
        client.post(f"/cases/{case['id']}/verify", json={"status": "not_verified"})
        updated = client.get(f"/cases/{case['id']}").json()
        assert updated["status"] == "not_verified"

    def test_full_accept_pipeline(self):
        """Complete happy path: create → diagnose → accept → verify."""
        case = create_case(title="Full accept pipeline")
        case_id = case["id"]

        # Diagnose
        diag_resp = client.post(f"/cases/{case_id}/diagnose")
        assert diag_resp.status_code == 200
        diag_body = diag_resp.json()
        assert diag_body["ai_diagnosis"] is not None
        assert len(diag_body["rule_results"]) == 6
        diagnosis_id = diag_body["ai_diagnosis"]["id"]

        # Review (accept)
        review_resp = client.post(f"/cases/{case_id}/review", json={
            "diagnosis_id": diagnosis_id,
            "decision": "accept",
        })
        assert review_resp.status_code == 201
        assert review_resp.json()["decision"] == "accept"

        # Verify
        verify_resp = client.post(f"/cases/{case_id}/verify", json={
            "status": "verified",
            "verification_evidence": "ping 10.0.0.254 succeeded",
        })
        assert verify_resp.status_code == 201
        assert verify_resp.json()["status"] == "verified"

        # History endpoint reflects all stages
        history = client.get(f"/cases/{case_id}/history").json()
        assert history["case"]["status"] == "verified"
        assert len(history["rule_results"]) == 6
        assert len(history["ai_diagnoses"]) >= 1
        assert len(history["reviews"]) == 1
        assert len(history["verifications"]) == 1

    def test_full_reject_pipeline(self):
        """Reject path: review requires a correction_reason."""
        case = create_case(title="Full reject pipeline")
        case_id = case["id"]
        diag = client.post(f"/cases/{case_id}/diagnose").json()

        reject_resp = client.post(f"/cases/{case_id}/review", json={
            "diagnosis_id": diag["ai_diagnosis"]["id"],
            "decision": "reject",
            "correction_reason": "AI misidentified root cause completely",
        })
        assert reject_resp.status_code == 201

        # Should appear in the responsible-ai-log
        log = client.get("/responsible-ai-log").json()
        case_ids_in_log = [e["review"]["case_id"] for e in log["entries"]]
        assert case_id in case_ids_in_log

    def test_diagnose_is_idempotent(self):
        """Re-running diagnose should replace rule results and add a new AI diagnosis."""
        case = create_case(title="Idempotent diagnose")
        case_id = case["id"]

        client.post(f"/cases/{case_id}/diagnose")
        client.post(f"/cases/{case_id}/diagnose")

        history = client.get(f"/cases/{case_id}/history").json()
        # Rule results replaced — still exactly 6
        assert len(history["rule_results"]) == 6
        # Two AI diagnosis records stored
        assert len(history["ai_diagnoses"]) == 2

    def test_multiple_verifications_all_stored(self):
        """Each POST /verify adds a new record; all are visible in history."""
        case = create_case(title="Multi-verify case")
        case_id = case["id"]
        client.post(f"/cases/{case_id}/diagnose")

        client.post(f"/cases/{case_id}/verify", json={"status": "not_verified"})
        client.post(f"/cases/{case_id}/verify", json={"status": "verified", "verification_evidence": "ping ok"})

        history = client.get(f"/cases/{case_id}/history").json()
        assert len(history["verifications"]) == 2
        statuses = [v["status"] for v in history["verifications"]]
        assert "not_verified" in statuses
        assert "verified" in statuses


# ── Responsible AI Log ─────────────────────────────────────────────────────────

class TestResponsibleAILog:
    def test_log_only_includes_edit_and_reject(self):
        """Accept decisions must NOT appear in the responsible-ai-log."""
        case = create_case(title="Accept should not appear in log")
        case_id = case["id"]
        diag = client.post(f"/cases/{case_id}/diagnose").json()
        client.post(f"/cases/{case_id}/review", json={
            "diagnosis_id": diag["ai_diagnosis"]["id"],
            "decision": "accept",
        })
        log = client.get("/responsible-ai-log").json()
        for entry in log["entries"]:
            assert entry["review"]["decision"] != "accept"

    def test_log_includes_original_ai_output(self):
        """Each log entry must carry the original unmodified AI diagnosis."""
        case = create_case(title="Log has original AI")
        case_id = case["id"]
        diag = client.post(f"/cases/{case_id}/diagnose").json()
        client.post(f"/cases/{case_id}/review", json={
            "diagnosis_id": diag["ai_diagnosis"]["id"],
            "decision": "edit",
            "corrected_result": "Different root cause",
            "correction_reason": "AI was wrong",
        })
        log = client.get("/responsible-ai-log").json()
        matching = [e for e in log["entries"] if e["review"]["case_id"] == case_id]
        assert len(matching) == 1
        assert matching[0]["original_ai_diagnosis"]["root_cause"] != ""

    def test_log_count_field_matches_entries(self):
        log = client.get("/responsible-ai-log").json()
        assert log["count"] == len(log["entries"])


# ── History endpoint ───────────────────────────────────────────────────────────

class TestCaseHistory:
    def test_history_on_fresh_case_has_empty_lists(self):
        case = create_case(title="Fresh case history")
        history = client.get(f"/cases/{case['id']}/history").json()
        assert history["rule_results"] == []
        assert history["ai_diagnoses"] == []
        assert history["reviews"] == []
        assert history["verifications"] == []

    def test_history_404_on_unknown_id(self):
        resp = client.get("/cases/nonexistent_xyz/history")
        assert resp.status_code == 404

    def test_history_case_fields_present(self):
        case = create_case(title="History fields check")
        history = client.get(f"/cases/{case['id']}/history").json()
        for field in ("id", "title", "symptom", "issue_type", "severity", "status", "created_at"):
            assert field in history["case"]

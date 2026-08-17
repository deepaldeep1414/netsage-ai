"""ORM models. Mirrors the schema in PRD Section 20 exactly:
cases, rule_results, ai_diagnoses, reviews, verifications.
"""
import datetime as dt
import uuid
from datetime import timezone

from sqlalchemy import Column, String, Float, Integer, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


def gen_id() -> str:
    return uuid.uuid4().hex[:12]


def now() -> dt.datetime:
    return dt.datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC for SQLite compat


class Case(Base):
    __tablename__ = "cases"

    id = Column(String, primary_key=True, default=gen_id)
    title = Column(String, nullable=False)
    symptom = Column(Text, nullable=False)
    topology_notes = Column(Text, default="")
    show_outputs = Column(Text, default="")  # newline/blank-line separated raw show output
    issue_type = Column(String, nullable=False)  # vlan|gateway|dhcp|dns|routing|acl|nat|wireless
    severity = Column(String, nullable=False)  # low|medium|high|critical
    concept_tag = Column(String, default="")
    expected_fault = Column(String, default="")  # ground truth, only present for seeded cases
    osi_layer_expected = Column(String, default="")
    status = Column(String, default="new")  # new|diagnosed|reviewed|verified|not_verified
    notes = Column(Text, default="")  # e.g. PLACEHOLDER markers for seed data
    created_at = Column(DateTime, default=now)

    rule_results = relationship("RuleResult", back_populates="case", cascade="all, delete-orphan")
    ai_diagnoses = relationship("AIDiagnosis", back_populates="case", cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="case", cascade="all, delete-orphan")
    verifications = relationship("Verification", back_populates="case", cascade="all, delete-orphan")


class RuleResult(Base):
    __tablename__ = "rule_results"

    id = Column(String, primary_key=True, default=gen_id)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False)
    rule_id = Column(String, nullable=False)
    status = Column(String, nullable=False)  # pass|fail|flagged
    evidence = Column(Text, default="")
    explanation = Column(Text, default="")
    created_at = Column(DateTime, default=now)

    case = relationship("Case", back_populates="rule_results")


class AIDiagnosis(Base):
    __tablename__ = "ai_diagnoses"

    id = Column(String, primary_key=True, default=gen_id)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False)
    model = Column(String, default="")  # "gemini-1.5-flash", "mock", or "rule-engine-only"
    available = Column(Integer, default=1)  # 0 if AI was unavailable and this is a fallback stub
    root_cause = Column(Text, default="")
    confidence = Column(Float, default=0.0)
    confidence_level = Column(String, default="low")
    osi_layer = Column(String, default="Unknown")
    evidence_json = Column(Text, default="[]")
    alternative_causes_json = Column(Text, default="[]")
    next_command = Column(Text, default="")
    why_next_command = Column(Text, default="")
    fix_steps_json = Column(Text, default="[]")
    verification_steps_json = Column(Text, default="[]")
    safety_note = Column(Text, default="")
    grounding_flags_json = Column(Text, default="[]")
    raw_response = Column(Text, default="")
    created_at = Column(DateTime, default=now)

    case = relationship("Case", back_populates="ai_diagnoses")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(String, primary_key=True, default=gen_id)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False)
    diagnosis_id = Column(String, ForeignKey("ai_diagnoses.id"), nullable=True)
    decision = Column(String, nullable=False)  # accept|edit|reject
    corrected_result = Column(Text, default="")
    correction_reason = Column(Text, default="")
    reviewer_id = Column(String, default="demo-reviewer")
    created_at = Column(DateTime, default=now)

    case = relationship("Case", back_populates="reviews")


class Verification(Base):
    __tablename__ = "verifications"

    id = Column(String, primary_key=True, default=gen_id)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False)
    status = Column(String, nullable=False)  # verified|not_verified|pending
    verification_evidence = Column(Text, default="")
    verified_at = Column(DateTime, default=now)

    case = relationship("Case", back_populates="verifications")

"""Loads backend/data/cases.csv into the database on first run (PRD
Phase 2: 'load the 30-case seed CSV (with placeholder markers) into
the database on startup'). Idempotent: skips if cases already exist.
"""
import csv
import os
from pathlib import Path

from sqlalchemy.orm import Session

from . import models

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "cases.csv"


def seed_if_empty(db: Session) -> int:
    """Disabled automatic seeding so user can add cases manually."""
    return 0

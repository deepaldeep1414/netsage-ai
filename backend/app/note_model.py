"""Case notes model — lightweight timestamped annotations on a case."""
import datetime as dt
import uuid
from datetime import timezone

from sqlalchemy import Column, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from .database import Base


def gen_id() -> str:
    return uuid.uuid4().hex[:12]


def now() -> dt.datetime:
    return dt.datetime.now(timezone.utc).replace(tzinfo=None)


class CaseNote(Base):
    __tablename__ = "case_notes"

    id      = Column(String, primary_key=True, default=gen_id)
    case_id = Column(String, ForeignKey("cases.id"), nullable=False)
    body    = Column(Text, nullable=False)
    author  = Column(String, default="demo-user")
    created_at = Column(DateTime, default=now)

"""Notes router — CRUD for case-level annotations."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Case
from ..note_model import CaseNote

router = APIRouter(prefix="/cases", tags=["notes"])


class NoteCreate(BaseModel):
    body: str
    author: str = "demo-user"


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    case_id: str
    body: str
    author: str
    created_at: str



@router.post("/{case_id}/notes", response_model=NoteOut, status_code=201)
def add_note(case_id: str, payload: NoteCreate, db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    note = CaseNote(case_id=case_id, body=payload.body.strip(), author=payload.author)
    db.add(note)
    db.commit()
    db.refresh(note)
    return NoteOut(
        id=note.id,
        case_id=note.case_id,
        body=note.body,
        author=note.author,
        created_at=note.created_at.isoformat(),
    )


@router.get("/{case_id}/notes", response_model=List[NoteOut])
def list_notes(case_id: str, db: Session = Depends(get_db)):
    case = db.get(Case, case_id)
    if not case:
        raise HTTPException(404, "Case not found")
    rows = db.query(CaseNote).filter(CaseNote.case_id == case_id).order_by(CaseNote.created_at).all()
    return [
        NoteOut(
            id=r.id,
            case_id=r.case_id,
            body=r.body,
            author=r.author,
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]


@router.delete("/{case_id}/notes/{note_id}", status_code=204)
def delete_note(case_id: str, note_id: str, db: Session = Depends(get_db)):
    note = db.get(CaseNote, note_id)
    if not note or note.case_id != case_id:
        raise HTTPException(404, "Note not found")
    db.delete(note)
    db.commit()

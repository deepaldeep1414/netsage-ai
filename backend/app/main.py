import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()  # picks up GEMINI_API_KEY / AI_PROVIDER from backend/.env

from . import models  # noqa: E402
from .note_model import CaseNote  # noqa: E402 - ensures table is registered
from .database import Base, SessionLocal, engine  # noqa: E402
from .routers import cases, dashboard, notes  # noqa: E402
from .seed import seed_if_empty  # noqa: E402


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: create all tables and seed the DB if empty."""
    Base.metadata.create_all(bind=engine)  # creates case_notes table if missing
    db = SessionLocal()
    try:
        seeded = seed_if_empty(db)
        if seeded:
            print(f"[startup] Seeded {seeded} cases from data/cases.csv")
    finally:
        db.close()
    yield  # application runs here
    # (shutdown logic would go here if needed)


app = FastAPI(
    title="NetSage AI",
    description="AI-assisted Cisco Packet Tracer troubleshooting assistant (MVP).",
    version="4.2.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get(
        "CORS_ORIGINS", "http://localhost:3000,http://localhost:9000"
    ).split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok", "service": "netsage-ai-backend", "version": "4.2.0"}


app.include_router(cases.router)
app.include_router(dashboard.router)
app.include_router(notes.router)

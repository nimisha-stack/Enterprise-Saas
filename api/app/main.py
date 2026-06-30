"""app/main.py — FastAPI application entrypoint."""
from __future__ import annotations
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import jobs, screening, applications, interviews, insights, admin, tasks

settings = get_settings()
app = FastAPI(title="AI Recruitment Agent", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(jobs.router)
app.include_router(screening.router)
app.include_router(applications.router)
app.include_router(interviews.router)
app.include_router(insights.router)
app.include_router(admin.router)
app.include_router(tasks.router)


@app.get("/health")
def health():
    return {"status": "ok", "service": "ai-recruitment-agent"}

"""
api/index.py — Vercel Python entrypoint for the unified project.

Mounts the existing FastAPI app under /api, so every backend route is reachable
at /api/... on the same origin as the Next.js frontend (no separate URL, no CORS).
Vercel routes all /api/* requests here via the rewrite in vercel.json.
"""
from fastapi import FastAPI
from app.main import app as backend  # the inner app with all routers

app = FastAPI(title="AI Recruitment Agent (unified)")
app.mount("/api", backend)

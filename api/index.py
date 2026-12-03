"""Vercel serverless entrypoint: serves the whole FastAPI app (API + frontend)."""

from backend.main import app  # noqa: F401

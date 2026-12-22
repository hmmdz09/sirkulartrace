"""Vercel Python ASGI entrypoint re-exporting SirkularTrace FastAPI app."""

from app.main import app

__all__ = ["app"]

"""Vercel / ASGI entrypoint exporting the FastAPI application."""

from __future__ import annotations

from app.main import app

__all__ = ["app"]

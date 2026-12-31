"""PaisaKavach FastAPI application entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import cases, checks, demo, health, holds
from app.config import get_settings
from app.database.seed import seed_demo_data
from app.database.session import SessionLocal, init_db

settings = get_settings()
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("paisakavach")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with SessionLocal() as db:
        result = seed_demo_data(db, force_reset=False)
        logger.info("Database ready: %s", result)
    yield


app = FastAPI(
    title="PaisaKavach API",
    version="0.1.0",
    description=(
        "Prototype API for explainable scam-warning checks, exact-paise money tracing, "
        "proportionate hold recommendations, and SHA-256 hash-chained audit verification. "
        "DEMO ENVIRONMENT ONLY — no real bank connection and no real funds are frozen."
    ),
    lifespan=lifespan,
)

# Narrow CORS restricted to configured local frontend origins.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Idempotency-Key"],
)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "detail": str(exc.detail),
            "status_code": exc.status_code,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError) -> JSONResponse:
    messages = []
    for err in exc.errors():
        loc = ".".join(str(x) for x in err.get("loc", []) if x != "body")
        messages.append(f"{loc}: {err.get('msg', 'invalid value')}" if loc else err.get("msg", "invalid value"))
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "detail": "; ".join(messages),
            "status_code": 422,
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error in API request: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "detail": "An unexpected server error occurred. Please check backend logs.",
            "status_code": 500,
        },
    )


app.include_router(health.router)
app.include_router(checks.router)
app.include_router(cases.router)
app.include_router(holds.router)
app.include_router(demo.router)

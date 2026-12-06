"""Optional access key for the routes that cost quota or expose saved ideas.

Off until the host sets OCTAVERA_API_KEY, so deploying this code changes
nothing by itself. Once the variable is set, the routes below need the same
value in the X-Octavera-Key header. Read-only public routes (health, criteria,
managers, build status, downloads) stay open.
"""
from __future__ import annotations

import hmac
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

PROTECTED = {
    ("POST", "/api/v1/discover"),
    ("POST", "/api/v1/score/live"),
    ("POST", "/api/v1/evaluate"),
    ("POST", "/api/v1/builds"),
    ("GET", "/api/v1/ideas"),
    ("GET", "/api/v1/stats"),
}


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def _require_key(request: Request, call_next):
        expected = os.environ.get("OCTAVERA_API_KEY", "")
        if expected and (request.method, request.url.path.rstrip("/") or "/") in PROTECTED:
            given = request.headers.get("x-octavera-key", "")
            if not hmac.compare_digest(given.encode("utf-8"), expected.encode("utf-8")):
                return JSONResponse({"detail": "access key required"}, status_code=401)
        return await call_next(request)

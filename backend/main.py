"""Serve the built React app and API from a single loopback address."""
import os
import secrets
from base64 import b64encode
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from backend.api.router import router
from backend.accounts import router as accounts

app = FastAPI(title="CloudPulse Multicloud")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "test", "testserver"])
app.include_router(accounts, prefix="/api")
app.include_router(router, prefix="/api")


@app.middleware("http")
async def protect(request: Request, call_next):
    password = os.environ.get("FINOPS_PASSWORD")
    if password:
        expected = "Basic " + b64encode(("finops:" + password).encode()).decode()
        if not secrets.compare_digest(request.headers.get("authorization", "").encode(), expected.encode()):
            return Response(status_code=401, headers={"WWW-Authenticate": 'Basic realm="FinOps"'})
    if request.method == "POST":
        origin = request.headers.get("origin")
        if origin and origin != str(request.base_url).rstrip("/") and origin not in (
            "http://localhost:5175", "http://127.0.0.1:5175"
        ):
            return Response(status_code=403)
        if int(request.headers.get("content-length", "0")) > 11 * 1024 * 1024:
            return Response(status_code=413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if (dist / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=dist / "assets"))

    @app.get("/favicon.svg", include_in_schema=False)
    def favicon():
        return FileResponse(dist / "favicon.svg")

    @app.get("/", include_in_schema=False)
    @app.get("/optimize", include_in_schema=False)
    @app.get("/usage", include_in_schema=False)
    @app.get("/analysis", include_in_schema=False)
    @app.get("/upload", include_in_schema=False)
    @app.get("/reports", include_in_schema=False)
    @app.get("/recommendations", include_in_schema=False)
    @app.get("/profile", include_in_schema=False)
    @app.get("/access", include_in_schema=False)
    @app.get("/settings", include_in_schema=False)
    def dashboard():
        return FileResponse(dist / "index.html")

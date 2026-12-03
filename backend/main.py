"""FastAPI application entrypoint for FloodWatch Karnataka."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from backend.config import get_settings
from backend.database import Base, SessionLocal, engine
from backend.routers import alerts, auth_routes, cron, districts, health, pages, predict, risk, seo, users
from backend.seed import seed_districts

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_districts(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    limiter = Limiter(key_func=get_remote_address)

    app = FastAPI(
        title="FloodWatch Karnataka API",
        version="1.0.0",
        description="AI-Based Real-Time Flood Detection & Early Warning System for Karnataka",
        lifespan=lifespan,
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["*"],
    )

    # API v1 routes
    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(districts.router, prefix=api_prefix)
    app.include_router(risk.router, prefix=api_prefix)
    app.include_router(auth_routes.router, prefix=api_prefix)
    app.include_router(users.router, prefix=api_prefix)
    app.include_router(alerts.router, prefix=api_prefix)
    app.include_router(predict.router, prefix=api_prefix)
    app.include_router(cron.router, prefix=api_prefix)
    app.include_router(seo.router)

    # Static frontend assets + server-rendered pages
    if FRONTEND_DIR.exists():
        for name in ("css", "js", "i18n", "fonts", "static"):
            app.mount(f"/{name}", StaticFiles(directory=FRONTEND_DIR / name), name=name)
        app.include_router(pages.router)

    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404 and not request.url.path.startswith("/api/"):
            return pages.not_found_page(request)
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail}, headers=getattr(exc, "headers", None))

    @app.exception_handler(Exception)
    async def server_error_handler(request: Request, exc: Exception):
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=500, content={"detail": "Internal server error"})
        return pages.error_page(request)

    return app


app = create_app()

"""FastAPI application entrypoint for FloodWatch Karnataka."""

from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from backend.config import get_settings
from backend.database import Base, SessionLocal, engine
from backend.routers import alerts, auth_routes, districts, health, predict, risk, seo, users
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
    app.include_router(seo.router)

    # Static frontend assets
    if FRONTEND_DIR.exists():
        app.mount("/css", StaticFiles(directory=FRONTEND_DIR / "css"), name="css")
        app.mount("/js", StaticFiles(directory=FRONTEND_DIR / "js"), name="js")
        app.mount("/i18n", StaticFiles(directory=FRONTEND_DIR / "i18n"), name="i18n")

        @app.get("/", include_in_schema=False)
        def serve_index():
            return FileResponse(FRONTEND_DIR / "index.html")

        @app.get("/login", include_in_schema=False)
        def serve_login():
            return FileResponse(FRONTEND_DIR / "login.html")

        @app.get("/dashboard", include_in_schema=False)
        def serve_dashboard():
            return FileResponse(FRONTEND_DIR / "dashboard.html")

        @app.get("/settings", include_in_schema=False)
        def serve_settings():
            return FileResponse(FRONTEND_DIR / "settings.html")

        @app.get("/district/{slug}", include_in_schema=False)
        def serve_district(slug: str):
            return FileResponse(FRONTEND_DIR / "district.html")

        @app.get("/about", include_in_schema=False)
        def serve_about():
            return FileResponse(FRONTEND_DIR / "about.html")

        @app.get("/privacy", include_in_schema=False)
        def serve_privacy():
            return FileResponse(FRONTEND_DIR / "privacy.html")

    @app.exception_handler(404)
    async def not_found_handler(request: Request, exc):
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=404, content={"detail": "Not found"})
        page = FRONTEND_DIR / "404.html"
        if page.exists():
            return FileResponse(page, status_code=404)
        return JSONResponse(status_code=404, content={"detail": "Page not found"})

    @app.exception_handler(500)
    async def server_error_handler(request: Request, exc):
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=500, content={"detail": "Internal server error"})
        page = FRONTEND_DIR / "500.html"
        if page.exists():
            return FileResponse(page, status_code=500)
        return JSONResponse(status_code=500, content={"detail": "Internal server error"})

    return app


app = create_app()

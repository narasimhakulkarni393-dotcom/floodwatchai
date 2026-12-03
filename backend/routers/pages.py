"""Server-rendered HTML pages (Jinja2) with per-page SEO, built from one SITE_URL."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from backend import karnataka_info as KI
from backend.config import get_settings
from backend.database import get_db
from backend.models import District

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
env = Environment(loader=FileSystemLoader(FRONTEND / "templates"), autoescape=select_autoescape(["html"]))
router = APIRouter(include_in_schema=False)


@lru_cache(maxsize=2)
def load_dict(lang: str) -> dict:
    return json.loads((FRONTEND / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))


def lookup(d: Any, key: str) -> Any:
    for part in key.split("."):
        d = d[int(part)] if isinstance(d, list) else d.get(part) if isinstance(d, dict) else None
        if d is None:
            return None
    return d


def pick_lang(request: Request) -> str:
    q = request.query_params.get("lang")
    if q in ("en", "kn"):
        return q
    return "kn" if request.cookies.get("fw_lang") == "kn" else "en"


def render(
    request: Request,
    template: str,
    page: str,
    *,
    status: int = 200,
    noindex: bool = False,
    path: str | None = None,
    title: str | None = None,
    desc: str | None = None,
    **ctx: Any,
) -> HTMLResponse:
    settings = get_settings()
    lang = pick_lang(request)
    strings = load_dict(lang)

    def t(key: str, **fmt: Any) -> Any:
        val = lookup(strings, key)
        if val is None:
            val = lookup(load_dict("en"), key)
        if val is None:
            return key
        return val.format(**fmt) if fmt and isinstance(val, str) else val

    base = settings.site_url.rstrip("/")
    path = path if path is not None else request.url.path
    canonical = f"{base}{path}" + ("?lang=kn" if lang == "kn" else "")
    html = env.get_template(template).render(
        request=request,
        t=t,
        lang=lang,
        page=page,
        site_url=base,
        canonical=canonical,
        url_en=f"{base}{path}",
        url_kn=f"{base}{path}?lang=kn",
        title=title or t(f"meta.{page}_title"),
        desc=desc or (t(f"meta.{page}_desc") if lookup(strings, f"meta.{page}_desc") else t("meta.generic_desc")),
        noindex=noindex,
        verification=settings.google_site_verification,
        KI=KI,
        **ctx,
    )
    return HTMLResponse(html, status_code=status)


def districts(db: Session) -> list[District]:
    return db.query(District).order_by(District.name_en.asc()).all()


@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    ds = districts(db)
    by_zone = {z: [d for d in ds if d.zone == z] for z in KI.ZONES}
    names = {d.slug: d for d in ds}
    return render(request, "home.html", "home", path="/", by_zone=by_zone, names=names)


@router.get("/login", response_class=HTMLResponse)
def login(request: Request):
    return render(request, "login.html", "login", noindex=True)


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return render(request, "dashboard.html", "dashboard", noindex=True)


@router.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):
    return render(request, "settings.html", "settings", noindex=True)


@router.get("/alerts", response_class=HTMLResponse)
def alerts_page(request: Request):
    return render(request, "alerts.html", "alerts", noindex=True)


@router.get("/methodology", response_class=HTMLResponse)
def methodology(request: Request):
    return render(request, "methodology.html", "methodology")


@router.get("/about", response_class=HTMLResponse)
def about(request: Request):
    return render(request, "info.html", "about", section="about")


@router.get("/privacy", response_class=HTMLResponse)
def privacy(request: Request):
    return render(request, "info.html", "privacy", section="privacy")


@router.get("/terms", response_class=HTMLResponse)
def terms(request: Request):
    return render(request, "info.html", "terms", section="terms")


@router.get("/contact", response_class=HTMLResponse)
def contact(request: Request):
    return render(request, "info.html", "contact", section="contact")


@router.get("/offline", response_class=HTMLResponse)
def offline(request: Request):
    return render(request, "status.html", "offline", noindex=True, code="", kind="offline")


@router.get("/404", response_class=HTMLResponse)
def page_404(request: Request):
    return not_found_page(request)


@router.get("/500", response_class=HTMLResponse)
def page_500(request: Request):
    return render(request, "status.html", "error", status=500, noindex=True, code="500", kind="error")


@router.get("/district/{slug}", response_class=HTMLResponse)
def district_page(slug: str, request: Request, db: Session = Depends(get_db)):
    d = db.query(District).filter(District.slug == slug).first()
    if not d:
        return not_found_page(request)
    lang = pick_lang(request)
    strings = load_dict(lang)
    name = d.name_kn if lang == "kn" else d.name_en
    zone = lookup(strings, f"zones.{d.zone}")
    names = {x.slug: x for x in districts(db)}
    return render(
        request,
        "district.html",
        "district",
        title=lookup(strings, "meta.district_title").format(name=name),
        desc=lookup(strings, "meta.district_desc").format(name=name, zone=zone),
        d=d,
        dname=name,
        rivers=KI.rivers_for(slug),
        reservoirs=KI.reservoirs_for(slug),
        history=KI.history_for(slug),
        names=names,
    )


@router.get("/index.html")
def index_redirect():
    return RedirectResponse("/", status_code=301)


def not_found_page(request: Request) -> HTMLResponse:
    return render(request, "status.html", "notfound", status=404, noindex=True, code="404", kind="notfound")


def error_page(request: Request) -> HTMLResponse:
    return render(request, "status.html", "error", status=500, noindex=True, code="500", kind="error")

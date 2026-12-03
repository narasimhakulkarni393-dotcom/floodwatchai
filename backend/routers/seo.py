"""SEO endpoints: /sitemap.xml and /robots.txt."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from backend.config import get_settings
from backend.database import get_db
from backend.models import District

router = APIRouter(tags=["seo"])


@router.get("/sitemap.xml", include_in_schema=False)
def sitemap_xml(db: Session = Depends(get_db)):
    settings = get_settings()
    base = settings.site_url.rstrip("/")
    lastmod = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    static_paths = ["/", "/methodology", "/about", "/privacy", "/terms", "/contact"]
    districts = db.query(District).order_by(District.slug.asc()).all()
    paths = static_paths + [f"/district/{d.slug}" for d in districts]

    urls = []
    for path in paths:
        en, kn = f"{base}{path}", f"{base}{path}?lang=kn"
        alts = (
            f'<xhtml:link rel="alternate" hreflang="en-IN" href="{en}"/>'
            f'<xhtml:link rel="alternate" hreflang="kn-IN" href="{kn}"/>'
            f'<xhtml:link rel="alternate" hreflang="x-default" href="{en}"/>'
        )
        freq = "hourly" if path.startswith("/district/") or path == "/" else "monthly"
        for loc in (en, kn):
            urls.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod><changefreq>{freq}</changefreq>{alts}</url>")

    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    return Response(content=xml, media_type="application/xml")


@router.get("/robots.txt", include_in_schema=False)
def robots_txt():
    settings = get_settings()
    base = settings.site_url.rstrip("/")
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        "Disallow: /app\n"
        "Disallow: /api\n"
        "Disallow: /dashboard\n"
        "Disallow: /login\n"
        "Disallow: /settings\n"
        "Disallow: /alerts\n"
        "Disallow: /offline\n"
        "Disallow: /404\n"
        "Disallow: /500\n"
        f"Sitemap: {base}/sitemap.xml\n"
    )
    return Response(content=content, media_type="text/plain")

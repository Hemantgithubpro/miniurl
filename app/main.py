from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal, engine
from app.models import Base, Url
from app.utils import ensure_url_has_scheme, generate_code, generate_qr_png

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
QR_DIR = STATIC_DIR / "qr_codes"

app = FastAPI(title="MiniURL")

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def get_db() -> Any:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)
    QR_DIR.mkdir(parents=True, exist_ok=True)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _create_unique_short_code(db: Session, length: int = 5) -> str:
    for _ in range(50):
        code = generate_code(length=length)
        exists = db.scalar(select(Url).where(Url.short_code == code))
        if not exists:
            return code
    raise RuntimeError("Failed to generate unique short code")


@app.get("/", response_class=HTMLResponse)
def homepage(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "result": None, "error": None},
    )


@app.post("/shorten", response_class=HTMLResponse)
def shorten_url(
    request: Request,
    original_url: str = Form(...),
    expires_in_days: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    original_url = ensure_url_has_scheme(original_url)
    if not original_url:
        return templates.TemplateResponse(
            "index.html",
            {"request": request, "result": None, "error": "Please provide a URL."},
            status_code=400,
        )

    expires_at: datetime | None = None
    if expires_in_days is not None and str(expires_in_days).strip() != "":
        try:
            days = int(expires_in_days)
            if days <= 0:
                raise ValueError
            expires_at = _utcnow() + timedelta(days=days)
        except ValueError:
            return templates.TemplateResponse(
                "index.html",
                {
                    "request": request,
                    "result": None,
                    "error": "Expiry must be a positive whole number of days.",
                },
                status_code=400,
            )

    short_code = _create_unique_short_code(db)
    row = Url(original_url=original_url, short_code=short_code, clicks=0, expires_at=expires_at)
    db.add(row)
    db.commit()

    short_url = str(request.base_url) + short_code
    qr_path = QR_DIR / f"{short_code}.png"
    generate_qr_png(short_url, qr_path)

    result = {
        "short_code": short_code,
        "short_url": short_url,
        "qr_url": f"/static/qr_codes/{short_code}.png",
    }
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "result": result, "error": None},
    )


@app.get("/stats/{short_code}", response_class=HTMLResponse)
def stats(short_code: str, request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    url = db.scalar(select(Url).where(Url.short_code == short_code))
    if not url:
        raise HTTPException(status_code=404, detail="Short code not found")

    short_url = str(request.base_url).rstrip("/") + "/" + short_code
    qr_url = f"/static/qr_codes/{short_code}.png" if (QR_DIR / f"{short_code}.png").exists() else None

    return templates.TemplateResponse(
        "stats.html",
        {"request": request, "url": url, "short_url": short_url, "qr_url": qr_url},
    )


@app.get("/{short_code}")
def redirect_short_code(short_code: str, db: Session = Depends(get_db)) -> RedirectResponse:
    url = db.scalar(select(Url).where(Url.short_code == short_code))
    if not url:
        raise HTTPException(status_code=404, detail="Short code not found")

    if url.expires_at is not None:
        # Treat stored naive times as UTC for simplicity
        expires_at = url.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if _utcnow() >= expires_at:
            raise HTTPException(status_code=410, detail="This short link has expired")

    url.clicks += 1
    db.add(url)
    db.commit()

    return RedirectResponse(url=url.original_url, status_code=307)

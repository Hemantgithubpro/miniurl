from __future__ import annotations

import random
import string
from pathlib import Path

import qrcode


_ALPHABET = string.ascii_letters + string.digits


def generate_code(length: int = 5) -> str:
    return "".join(random.choices(_ALPHABET, k=length))


def ensure_url_has_scheme(url: str) -> str:
    url = url.strip()
    if not url:
        return url
    if url.startswith("http://") or url.startswith("https://"):
        return url
    return "https://" + url


def generate_qr_png(data: str, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = qrcode.make(data)
    img.save(out_path)

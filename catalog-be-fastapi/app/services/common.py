import re
from datetime import date
from typing import Any

from fastapi import HTTPException


def slugify(value: str) -> str:
    v = value.lower().strip()
    v = re.sub(r"[^a-z0-9\s-]", "", v)
    v = re.sub(r"[\s_-]+", "-", v).strip("-")
    return v or "item"


def ensure_unique_slug(db, model, base: str, exclude_id: int | None = None) -> str:
    slug = base
    i = 2
    while True:
        q = db.query(model).filter(model.slug == slug)
        if exclude_id is not None:
            q = q.filter(model.id != exclude_id)
        if not q.first():
            return slug
        slug = f"{base}-{i}"
        i += 1


def compute_promo_status(tanggal_mulai: date | None, tanggal_selesai: date | None, fallback: str | None = None) -> str:
    today = date.today()
    if tanggal_mulai and tanggal_mulai > today:
        return "segera"
    if tanggal_selesai and tanggal_selesai < today:
        return "berakhir"
    if tanggal_mulai and tanggal_selesai and tanggal_mulai <= today <= tanggal_selesai:
        return "aktif"
    return fallback or "aktif"


def parse_json_maybe(value: Any, default):
    if value is None or value == "":
        return default
    if isinstance(value, (dict, list)):
        return value
    if isinstance(value, str):
        import json
        try:
            return json.loads(value)
        except Exception:
            return default
    return default

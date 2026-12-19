from datetime import datetime, date
from typing import Any
from urllib.parse import urlparse

from fastapi import Request

from app.core.config import get_settings

LOCAL_HOST_PREFIXES = (
    "http://localhost",
    "http://127.0.0.1",
    "https://localhost",
    "https://127.0.0.1",
)


def _normalize_storage_key(raw: str) -> str:
    key = (raw or "").strip().replace("\\", "/").lstrip("/")
    while key.startswith("storage/"):
        key = key[len("storage/") :]
    return key


def _normalize_image_list(values, request: Request):
    out = []
    for item in values or []:
        if item is None:
            continue
        if isinstance(item, str):
            url = abs_storage_url(request, item)
            if url:
                out.append(url)
            continue
        if isinstance(item, dict):
            normalized = dict(item)
            for k in ("url_gambar", "url", "path", "gambar", "src", "image", "banner", "logo", "foto"):
                if isinstance(normalized.get(k), str):
                    normalized[k] = abs_storage_url(request, normalized.get(k))
            out.append(normalized)
            continue
        out.append(item)
    return out


def _is_absolute_http_url(value: str) -> bool:
    return value.startswith("http://") or value.startswith("https://")


def _looks_like_storage_key(value: str) -> bool:
    # Legacy DB values are relative object keys/paths (e.g. products/a.jpg, brand/logo.png).
    # Keep frontend-local assets (e.g. /fallback-category.jpg) untouched.
    if not value or value.startswith("/") or " " in value:
        return False
    if "/" in value:
        return True
    lowered = value.lower()
    return lowered.endswith((".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif", ".bmp"))


def _extract_legacy_object_storage_key(url: str, *, bucket: str | None = None) -> str | None:
    """Extract object key from legacy R2/S3-style absolute URLs only.

    Supports:
    - https://pub-<id>.r2.dev/<key>
    - https://<account>.r2.cloudflarestorage.com/<bucket>/<key> (or /<key>)
    - https://<bucket>.s3*.amazonaws.com/<key>
    """
    try:
        parsed = urlparse(url)
    except Exception:
        return None
    host = (parsed.hostname or "").lower()
    path = (parsed.path or "").lstrip("/")
    if not host or not path:
        return None

    if host.endswith(".r2.dev"):
        return path

    if host.endswith(".r2.cloudflarestorage.com"):
        if bucket:
            prefix = f"{bucket.strip('/')}/"
            if path.startswith(prefix):
                return path[len(prefix):]
        return path

    # Generic S3 URL fallback (bucket host or path-style endpoint)
    if host == "s3.amazonaws.com" or host.startswith("s3."):
        if bucket:
            prefix = f"{bucket.strip('/')}/"
            if path.startswith(prefix):
                return path[len(prefix):]
        return path
    if ".s3." in host or host.endswith(".s3.amazonaws.com"):
        # virtual-hosted-style bucket URL: key is full path
        return path

    return None


def abs_storage_url(request: Request, path: str | None) -> str | None:
    if not path:
        return None
    val = str(path).strip()
    if not val:
        return None

    # normalize localhost-like stored absolute URLs to relative path/key
    lowered = val.lower()
    if any(lowered.startswith(prefix) for prefix in LOCAL_HOST_PREFIXES):
        try:
            parsed = urlparse(val)
            val = parsed.path or val
        except Exception:
            pass
        # continue through storage-key resolution below (may be /storage/<key>)

    raw_clean = val.replace("\\", "/")
    normalized = _normalize_storage_key(val)

    # Frontend-local assets must not be rewritten to R2/storage host.
    # But /storage/<key> (from normalized localhost absolute URLs) is a storage path.
    if raw_clean.startswith("/fallback"):
        return raw_clean
    if raw_clean.startswith("/") and not raw_clean.startswith("/storage/"):
        # Unknown absolute app-local path; preserve as-is.
        return raw_clean

    key = normalized if _looks_like_storage_key(normalized) else None

    try:
        settings = get_settings()
    except Exception:
        settings = None

    if _is_absolute_http_url(val):
        # Convert legacy object-storage absolute URLs (old r2.dev / S3 endpoint style)
        # to the configured public base (e.g. Cloudflare Worker) when possible.
        if settings and settings.is_object_storage and settings.object_storage_public_base_url:
            public_base = settings.object_storage_public_base_url.rstrip("/")
            if val.startswith(public_base + "/") or val == public_base:
                return val
            legacy_key = _extract_legacy_object_storage_key(val, bucket=settings.s3_bucket)
            if legacy_key:
                legacy_key = _normalize_storage_key(legacy_key)
                if legacy_key:
                    return f"{public_base}/{legacy_key}"
        return val

    if not key:
        # preserve original relative local asset path
        return val

    if settings and settings.is_object_storage:
        if settings.object_storage_public_base_url:
            return f"{settings.object_storage_public_base_url}/{key}"
        # Fail-safe: object storage aktif tanpa public base tidak boleh jatuh ke /storage API.
        return None

    # Local/dev fallback for local storage.
    base = str(request.base_url).rstrip("/")
    return f"{base}/storage/{key}"


def dt_val(v: Any):
    if isinstance(v, datetime):
        return v.isoformat(sep=" ", timespec="seconds")
    if isinstance(v, date):
        return v.isoformat()
    return v


def user_out(user, request: Request | None = None) -> dict:
    return {
        "id": user.id,
        "nama": user.nama,
        "email": user.email,
        "peran": user.peran,
        "is_active": bool(user.is_active),
        "dibuat_pada": dt_val(getattr(user, "dibuat_pada", None)),
        "diperbarui_pada": dt_val(getattr(user, "diperbarui_pada", None)),
    }


def kategori_out(k, request: Request, jumlah_produk: int | None = None) -> dict:
    gambar = k.gambar
    gambar_url = abs_storage_url(request, gambar) if gambar else "/fallback-category.jpg"
    if jumlah_produk is None:
        jumlah_produk = len(getattr(k, "produks", []) or [])
    return {
        "id": k.id,
        "nama": k.nama,
        "slug": k.slug,
        "gambar": gambar,
        "dibuat_pada": dt_val(getattr(k, "dibuat_pada", None)),
        "diperbarui_pada": dt_val(getattr(k, "diperbarui_pada", None)),
        "gambar_url": gambar_url,
        "jumlah_produk": jumlah_produk,
    }


def brand_out(b, request: Request) -> dict:
    logo = b.logo
    logo_url = abs_storage_url(request, logo) if logo else "/fallback-brand.png"
    return {
        "id": b.id,
        "nama": b.nama,
        "logo": logo_url,
        "created_at": dt_val(getattr(b, "created_at", None)),
        "updated_at": dt_val(getattr(b, "updated_at", None)),
    }


def gambar_produk_out(g, request: Request) -> dict:
    return {
        "id": g.id,
        "produk_id": g.produk_id,
        "url_gambar": abs_storage_url(request, g.url_gambar),
    }


def spesifikasi_out(s) -> dict:
    return {
        "id": s.id,
        "produk_id": s.produk_id,
        "atribut": s.atribut,
        "detail": s.detail,
    }


def promo_out(p, request: Request, include_produk: bool = False) -> dict:
    from app.services.common import compute_promo_status
    banner = p.banner
    banner_url = abs_storage_url(request, banner) if banner else "/fallback-promo.png"
    status = compute_promo_status(getattr(p, "tanggal_mulai", None), getattr(p, "tanggal_selesai", None), p.status)
    data = {
        "id": p.id,
        "nama": p.nama,
        "deskripsi": p.deskripsi,
        "tanggal_mulai": p.tanggal_mulai.isoformat() if getattr(p, "tanggal_mulai", None) else None,
        "tanggal_selesai": p.tanggal_selesai.isoformat() if getattr(p, "tanggal_selesai", None) else None,
        "banner": banner,
        "status": status,
        "dibuat_pada": dt_val(getattr(p, "dibuat_pada", None)),
        "diperbarui_pada": dt_val(getattr(p, "diperbarui_pada", None)),
        "banner_url": banner_url,
    }
    if include_produk:
        data["produk"] = [promo_produk_item(prod, request) for prod in (getattr(p, "produks", []) or [])]
    return data


def promo_produk_item(prod, request: Request) -> dict:
    return {
        "id": prod.id,
        "slug": prod.slug,
        "nama": prod.nama,
        "harga": prod.harga,
        "stok": prod.stok,
        "rating": prod.rating,
        "gambar": prod.gambar,
        "kategori": {"id": prod.kategori.id, "nama": prod.kategori.nama} if getattr(prod, "kategori", None) else None,
        "spesifikasi": [spesifikasi_out(s) for s in (getattr(prod, "spesifikasi_items", []) or [])],
    }


def produk_out(p, request: Request) -> dict:
    gambar_relation = [gambar_produk_out(g, request) for g in (getattr(p, "gambar_items", []) or [])]
    # Keep `gambar` shape consistent (always array) to avoid FE runtime/type mismatches.
    # Prefer normalized relation rows; fallback to scalar gambar_utama as a single-item array.
    if gambar_relation:
        gambar_value = gambar_relation
    elif p.gambar:
        gambar_value = [{"id": None, "produk_id": p.id, "url_gambar": abs_storage_url(request, p.gambar)}]
    else:
        gambar_value = []
    return {
        "id": p.id,
        "kategori_id": p.kategori_id,
        "brand_id": p.brand_id,
        "nama": p.nama,
        "slug": p.slug,
        "deskripsi": p.deskripsi,
        "deskripsi_detail": p.deskripsi_detail,
        "harga": p.harga,
        "stok": p.stok,
        "rating": p.rating,
        "adalah_promo": bool(p.adalah_promo),
        # Consistent array shape for FE; relation objects preferred.
        "gambar": gambar_value,
        "gambar_utama": abs_storage_url(request, p.gambar) if p.gambar else None,
        "colors": p.colors or [],
        "color_labels": p.color_labels or [],
        "images": _normalize_image_list(p.images or [], request),
        "specs": p.specs or [],
        "reviews": p.reviews,
        "dibuat_pada": dt_val(getattr(p, "dibuat_pada", None)),
        "diperbarui_pada": dt_val(getattr(p, "diperbarui_pada", None)),
        "kategori": kategori_out(p.kategori, request) if getattr(p, "kategori", None) else None,
        "brand": brand_out(p.brand, request) if getattr(p, "brand", None) else None,
        "spesifikasi": [spesifikasi_out(s) for s in (getattr(p, "spesifikasi_items", []) or [])],
        "promo": [promo_out(pr, request, include_produk=False) for pr in (getattr(p, "promos", []) or [])],
    }


def cabang_out(c, request: Request, include_aktivitas: bool = False) -> dict:
    foto = c.foto
    foto_url = abs_storage_url(request, foto) if foto else None
    data = {
        "id": c.id,
        "kode": c.kode,
        "nama": c.nama,
        "kota": c.kota,
        "alamat": c.alamat,
        "telepon": c.telepon,
        "email": c.email,
        "jam_buka": c.jam_buka,
        "jam_tutup": c.jam_tutup,
        "maps_link": c.maps_link,
        "foto": foto,
        "dibuat_pada": dt_val(getattr(c, "dibuat_pada", None)),
        "diperbarui_pada": dt_val(getattr(c, "diperbarui_pada", None)),
        "foto_url": foto_url,
    }
    if include_aktivitas:
        data["aktivitas"] = [aktivitas_out(a) for a in (getattr(c, "aktivitas_items", []) or [])]
    else:
        data["aktivitas_count"] = len(getattr(c, "aktivitas_items", []) or [])
    return data


def aktivitas_out(a) -> dict:
    return {
        "id": a.id,
        "judul": a.judul,
        "deskripsi": a.deskripsi,
        "cabang_id": a.cabang_id,
        "dibuat_pada": dt_val(getattr(a, "dibuat_pada", None)),
        "cabang": {"id": a.cabang.id, "nama": a.cabang.nama} if getattr(a, "cabang", None) else None,
    }

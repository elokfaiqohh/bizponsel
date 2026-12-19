from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, joinedload, selectinload

def _clean_optional_str(value: str | None) -> str | None:
    if value is None:
        return None
    v = str(value).strip()
    if not v or v.lower() in {"undefined", "null", "none"}:
        return None
    return v


def _parse_optional_int(value: str | None, field_name: str) -> int | None:
    v = _clean_optional_str(value)
    if v is None:
        return None
    try:
        n = int(v)
    except Exception:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail={"status": False, "message": f"Parameter {field_name} harus berupa angka."})
    if n < 0:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail={"status": False, "message": f"Parameter {field_name} tidak boleh negatif."})
    return n


def _parse_optional_bool(value: str | bool | None) -> bool | None:
    if isinstance(value, bool):
        return value
    v = _clean_optional_str(value if isinstance(value, str) else (None if value is None else str(value)))
    if v is None:
        return None
    low = v.lower()
    if low in {"1", "true", "yes"}:
        return True
    if low in {"0", "false", "no"}:
        return False
    from fastapi import HTTPException
    raise HTTPException(status_code=422, detail={"status": False, "message": "Parameter adalah_promo harus boolean."})

from app.db.session import get_db
from app.models.brand import Brand
from app.models.cabang import Cabang
from app.models.kategori import Kategori
from app.models.produk import Produk
from app.models.promo import Promo
from app.models.settings import Setting
from app.services.api import fail, ok
from app.services.serialization import brand_out, cabang_out, kategori_out, produk_out, promo_out

router = APIRouter(prefix="/api", tags=["public"])


@router.get("/produk")
def list_produk(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(15, ge=1, le=100),
    search: str | None = None,
    kategori: str | None = None,
    brand: str | None = None,
    min_price: str | int | None = Query(None),
    max_price: str | int | None = Query(None),
    sort: str | None = Query(None, description="terbaru|termurah|termahal|nama_asc|nama_desc|latest|price_asc|price_desc|rating"),
    adalah_promo: str | bool | None = None,
    status: str | None = None,
):
    q = db.query(Produk).options(
        joinedload(Produk.kategori),
        joinedload(Produk.brand),
        selectinload(Produk.spesifikasi_items),
        selectinload(Produk.gambar_items),
        selectinload(Produk.promos),
    )

    search = _clean_optional_str(search)
    kategori = _clean_optional_str(kategori)
    brand = _clean_optional_str(brand)
    status = _clean_optional_str(status)
    min_price_n = _parse_optional_int(min_price if isinstance(min_price, str) else (None if min_price is None else str(min_price)), "min_price")
    max_price_n = _parse_optional_int(max_price if isinstance(max_price, str) else (None if max_price is None else str(max_price)), "max_price")
    adalah_promo_b = _parse_optional_bool(adalah_promo)

    if search:
        like = f"%{search}%"
        q = q.filter(Produk.nama.ilike(like))
    if kategori:
        kategori_values = [v.strip().lower() for v in kategori.split(",") if v.strip()]
        if kategori_values:
            q = q.join(Produk.kategori).filter(func.lower(Kategori.slug).in_(kategori_values))
    if brand:
        brand_values = [v.strip().lower() for v in brand.split(",") if v.strip()]
        if brand_values:
            q = q.join(Produk.brand).filter(func.lower(Brand.nama).in_(brand_values))
    if min_price_n is not None:
        q = q.filter(Produk.harga >= min_price_n)
    if max_price_n is not None:
        q = q.filter(Produk.harga <= max_price_n)
    if adalah_promo_b is not None:
        q = q.filter(Produk.adalah_promo == adalah_promo_b)
    if status:
        # compatibility: some frontends use status=promo/tersedia
        s = status.lower()
        if s == "promo":
            q = q.filter(Produk.adalah_promo.is_(True))
        elif s == "tersedia":
            q = q.filter(Produk.stok > 0)

    sort_v = (_clean_optional_str(sort) or "terbaru").lower()
    if sort_v in ("termurah", "harga_asc", "price_asc"):
        q = q.order_by(Produk.harga.asc(), Produk.id.desc())
    elif sort_v in ("termahal", "harga_desc", "price_desc"):
        q = q.order_by(Produk.harga.desc(), Produk.id.desc())
    elif sort_v in ("nama_asc",):
        q = q.order_by(Produk.nama.asc())
    elif sort_v in ("nama_desc",):
        q = q.order_by(Produk.nama.desc())
    elif sort_v in ("rating", "rating_desc"):
        q = q.order_by(Produk.rating.desc(), Produk.id.desc())
    else:
        q = q.order_by(Produk.id.desc())

    total = q.count()
    items = q.offset((page - 1) * per_page).limit(per_page).all()
    last_page = max(1, (total + per_page - 1) // per_page)
    paginator = {
        "current_page": page,
        "data": [produk_out(p, request) for p in items],
        "first_page_url": f"{str(request.url).split('?')[0]}?page=1",
        "from": ((page - 1) * per_page + 1) if total else None,
        "last_page": last_page,
        "last_page_url": f"{str(request.url).split('?')[0]}?page={last_page}",
        "links": [],
        "next_page_url": f"{str(request.url).split('?')[0]}?page={page+1}" if page < last_page else None,
        "path": str(request.url).split("?")[0],
        "per_page": per_page,
        "prev_page_url": f"{str(request.url).split('?')[0]}?page={page-1}" if page > 1 else None,
        "to": min(page * per_page, total) if total else None,
        "total": total,
    }
    return ok(data=paginator)


@router.get("/produk/{slug}")
def detail_produk(slug: str, request: Request, db: Session = Depends(get_db)):
    p = (
        db.query(Produk)
        .options(
            joinedload(Produk.kategori),
            joinedload(Produk.brand),
            selectinload(Produk.spesifikasi_items),
            selectinload(Produk.gambar_items),
            selectinload(Produk.promos),
        )
        .filter(Produk.slug == slug)
        .first()
    )
    if not p:
        return fail("Produk tidak ditemukan.", 404)
    return ok(data=produk_out(p, request))


@router.get("/kategori")
def list_kategori(request: Request, db: Session = Depends(get_db)):
    items = db.query(Kategori).order_by(Kategori.id.asc()).all()
    # jumlah_produk calculated safely
    counts = {k.id: len(k.produks) for k in items}
    return ok(data=[kategori_out(k, request, jumlah_produk=counts.get(k.id, 0)) for k in items])


@router.get("/kategori/{identifier}")
def detail_kategori(identifier: str, request: Request, db: Session = Depends(get_db)):
    k = None
    if identifier.isdigit():
        k = db.query(Kategori).filter(Kategori.id == int(identifier)).first()
    if not k:
        k = db.query(Kategori).filter(Kategori.slug == identifier).first()
    if not k:
        return fail("Kategori tidak ditemukan.", 404)
    return ok(data=kategori_out(k, request, jumlah_produk=len(k.produks)))


@router.get("/brand")
def list_brand_alias(request: Request, db: Session = Depends(get_db)):
    items = db.query(Brand).order_by(Brand.nama.asc()).all()
    return ok(data=[brand_out(b, request) for b in items])


@router.get("/brands")
def list_brands(request: Request, db: Session = Depends(get_db)):
    items = db.query(Brand).order_by(Brand.nama.asc()).all()
    # Laravel public /api/brands returned raw array
    return [brand_out(b, request) for b in items]


@router.get("/brand/{brand_id}")
def detail_brand_alias(brand_id: int, request: Request, db: Session = Depends(get_db)):
    return detail_brand(brand_id, request, db)


@router.get("/brands/{brand_id}")
def detail_brand(brand_id: int, request: Request, db: Session = Depends(get_db)):
    b = db.query(Brand).filter(Brand.id == brand_id).first()
    if not b:
        return fail("Brand tidak ditemukan.", 404)
    return ok(data=brand_out(b, request))


@router.get("/promos")
def list_promos(request: Request, db: Session = Depends(get_db)):
    items = db.query(Promo).order_by(Promo.id.desc()).all()
    # Laravel /api/promos returns lightweight list
    return ok(data=[{"id": p.id, "nama": p.nama, "deskripsi": p.deskripsi, "banner": p.banner, "banner_url": promo_out(p, request)["banner_url"], "status": p.status} for p in items])


@router.get("/promo")
def list_promo_paginated(
    request: Request,
    db: Session = Depends(get_db),
    page: int = Query(1, ge=1),
    per_page: int = Query(10, ge=1, le=100),
    status: str | None = None,
):
    q = db.query(Promo).options(selectinload(Promo.produks).joinedload(Produk.kategori), selectinload(Promo.produks).selectinload(Produk.spesifikasi_items))
    if status:
        q = q.filter(Promo.status == status)
    q = q.order_by(Promo.id.desc())
    total = q.count()
    items = q.offset((page - 1) * per_page).limit(per_page).all()
    last_page = max(1, (total + per_page - 1) // per_page)
    paginator = {
        "current_page": page,
        "data": [promo_out(p, request, include_produk=True) for p in items],
        "first_page_url": f"{str(request.url).split('?')[0]}?page=1",
        "from": ((page - 1) * per_page + 1) if total else None,
        "last_page": last_page,
        "last_page_url": f"{str(request.url).split('?')[0]}?page={last_page}",
        "links": [],
        "next_page_url": f"{str(request.url).split('?')[0]}?page={page+1}" if page < last_page else None,
        "path": str(request.url).split('?')[0],
        "per_page": per_page,
        "prev_page_url": f"{str(request.url).split('?')[0]}?page={page-1}" if page > 1 else None,
        "to": min(page * per_page, total) if total else None,
        "total": total,
    }
    meta = {
        "aktif_count": db.query(Promo).filter(Promo.status == "aktif").count(),
        "segera_count": db.query(Promo).filter(Promo.status == "segera").count(),
        "berakhir_count": db.query(Promo).filter(Promo.status == "berakhir").count(),
    }
    return ok(data=paginator, meta=meta)


@router.get("/promo/{promo_id}")
def detail_promo_alias(promo_id: int, request: Request, db: Session = Depends(get_db)):
    return detail_promo(promo_id, request, db)


@router.get("/promos/{promo_id}")
def detail_promo(promo_id: int, request: Request, db: Session = Depends(get_db)):
    p = (
        db.query(Promo)
        .options(selectinload(Promo.produks).joinedload(Produk.kategori), selectinload(Promo.produks).selectinload(Produk.spesifikasi_items))
        .filter(Promo.id == promo_id)
        .first()
    )
    if not p:
        return fail("Promo tidak ditemukan.", 404)
    return ok(data=promo_out(p, request, include_produk=True))


@router.get("/cabang")
def list_cabang(request: Request, db: Session = Depends(get_db)):
    items = db.query(Cabang).options(selectinload(Cabang.aktivitas_items)).order_by(Cabang.id.asc()).all()
    return ok(data=[cabang_out(c, request, include_aktivitas=False) for c in items])


@router.get("/cabang/{cabang_id}")
def detail_cabang(cabang_id: int, request: Request, db: Session = Depends(get_db)):
    c = db.query(Cabang).options(selectinload(Cabang.aktivitas_items)).filter(Cabang.id == cabang_id).first()
    if not c:
        return fail("Cabang tidak ditemukan.", 404)
    return ok(data=cabang_out(c, request, include_aktivitas=True))


@router.get("/settings")
def get_settings_public(request: Request, db: Session = Depends(get_db)):
    s = db.query(Setting).order_by(Setting.id.asc()).first()
    if not s:
        # empty default shape (safe, no secrets)
        return {
            "profile": None,
            "kontak": None,
            "jam_operasional": None,
            "social_media": None,
        }
    data = {
        "id": s.id,
        "profile": s.profile,
        "kontak": s.kontak,
        "jam_operasional": s.jam_operasional,
        "social_media": s.social_media,
        "created_at": s.created_at.isoformat(sep=" ", timespec="seconds") if getattr(s, "created_at", None) else None,
        "updated_at": s.updated_at.isoformat(sep=" ", timespec="seconds") if getattr(s, "updated_at", None) else None,
    }
    # Laravel settings endpoint returned object directly (no status/data wrapper)
    return data

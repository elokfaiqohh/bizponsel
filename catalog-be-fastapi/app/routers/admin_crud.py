from fastapi import APIRouter, Depends, File, Request, UploadFile
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.security import hash_password
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.aktivitas import Aktivitas
from app.models.brand import Brand
from app.models.cabang import Cabang
from app.models.gambar_produk import GambarProduk
from app.models.kategori import Kategori
from app.models.produk import Produk
from app.models.promo import Promo
from app.models.promo_produk import PromoProduk
from app.models.settings import Setting
from app.models.spesifikasi_produk import SpesifikasiProduk
from app.models.user import User
from app.schemas.resources import (
    AktivitasIn, AktivitasUpdate, BrandIn, CabangIn, CabangUpdate, KategoriIn,
    ProdukIn, ProdukUpdate, PromoIn, PromoUpdate, SettingsIn, UserAdminCreate, UserAdminUpdate,
)
from app.services.api import fail, ok
from app.services.authz import ensure_admin, ensure_superadmin
from app.services.common import compute_promo_status, ensure_unique_slug, parse_json_maybe, slugify
from app.services.serialization import aktivitas_out, brand_out, cabang_out, kategori_out, produk_out, promo_out, user_out
from app.services.storage import get_storage_service

router = APIRouter(prefix="/api", tags=["admin"])


def _get_produk_by_slug(db: Session, slug: str):
    return (
        db.query(Produk)
        .options(joinedload(Produk.kategori), joinedload(Produk.brand), selectinload(Produk.spesifikasi_items), selectinload(Produk.gambar_items), selectinload(Produk.promos))
        .filter(Produk.slug == slug)
        .first()
    )


# ---- KATEGORI (admin) ----
@router.post("/kategori", status_code=201)
def create_kategori(payload: KategoriIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    slug = ensure_unique_slug(db, Kategori, payload.slug or slugify(payload.nama))
    obj = Kategori(nama=payload.nama, slug=slug, gambar=payload.gambar)
    db.add(obj); db.commit(); db.refresh(obj)
    return ok(data=kategori_out(obj, request, jumlah_produk=0), message="Kategori berhasil dibuat.", status_code=201)


@router.put("/kategori/{kategori_id}")
def update_kategori(kategori_id: int, payload: KategoriIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Kategori).filter(Kategori.id == kategori_id).first()
    if not obj: return fail("Kategori tidak ditemukan.", 404)
    obj.nama = payload.nama
    obj.slug = ensure_unique_slug(db, Kategori, payload.slug or slugify(payload.nama), exclude_id=obj.id)
    obj.gambar = payload.gambar
    db.add(obj); db.commit(); db.refresh(obj)
    return ok(data=kategori_out(obj, request, jumlah_produk=len(obj.produks)), message="Kategori berhasil diperbarui.")


@router.delete("/kategori/{kategori_id}")
def delete_kategori(kategori_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Kategori).filter(Kategori.id == kategori_id).first()
    if not obj: return fail("Kategori tidak ditemukan.", 404)
    if obj.produks:
        return fail("Kategori masih memiliki produk.", 409)
    db.delete(obj); db.commit()
    return ok(message="Kategori berhasil dihapus.")


# ---- BRAND (admin) ----
@router.post("/brand", status_code=201)
@router.post("/brands", status_code=201)
def create_brand(payload: BrandIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    exists = db.query(Brand).filter(Brand.nama == payload.nama).first()
    if exists: return fail("Nama brand sudah digunakan.", 422)
    obj = Brand(nama=payload.nama, logo=payload.logo)
    db.add(obj); db.commit(); db.refresh(obj)
    return ok(data=brand_out(obj, request), message="Brand berhasil dibuat.", status_code=201)


@router.put("/brand/{brand_id}")
@router.put("/brands/{brand_id}")
def update_brand(brand_id: int, payload: BrandIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Brand).filter(Brand.id == brand_id).first()
    if not obj: return fail("Brand tidak ditemukan.", 404)
    exists = db.query(Brand).filter(Brand.nama == payload.nama, Brand.id != brand_id).first()
    if exists: return fail("Nama brand sudah digunakan.", 422)
    obj.nama = payload.nama; obj.logo = payload.logo
    db.add(obj); db.commit(); db.refresh(obj)
    return ok(data=brand_out(obj, request), message="Brand berhasil diperbarui.")


@router.delete("/brand/{brand_id}")
@router.delete("/brands/{brand_id}")
def delete_brand(brand_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Brand).filter(Brand.id == brand_id).first()
    if not obj: return fail("Brand tidak ditemukan.", 404)
    db.delete(obj); db.commit()
    return ok(message="Brand berhasil dihapus.")


# ---- PRODUK (admin) ----
def _apply_produk_payload(obj: Produk, payload: ProdukIn | ProdukUpdate, db: Session, for_update=False):
    data = payload.model_dump(exclude_unset=True)
    if "kategori_id" in data and data["kategori_id"] is not None:
        if not db.query(Kategori).filter(Kategori.id == data["kategori_id"]).first():
            raise ValueError("Kategori tidak ditemukan.")
        obj.kategori_id = data["kategori_id"]
    if "brand_id" in data:
        if data["brand_id"] is not None and not db.query(Brand).filter(Brand.id == data["brand_id"]).first():
            raise ValueError("Brand tidak ditemukan.")
        obj.brand_id = data["brand_id"]
    for field in ["nama","deskripsi","deskripsi_detail","harga","stok","rating","adalah_promo","colors","color_labels","specs","reviews"]:
        if field in data and data[field] is not None:
            setattr(obj, field, data[field])
    if "nama" in data and data["nama"]:
        base = data.get("slug") or slugify(data["nama"])
        obj.slug = ensure_unique_slug(db, Produk, base, exclude_id=obj.id if for_update else None)
    elif "slug" in data and data["slug"]:
        obj.slug = ensure_unique_slug(db, Produk, slugify(data["slug"]), exclude_id=obj.id if for_update else None)

    # images handling: accept gambar (list or str) and images
    incoming_images = None
    if "images" in data and isinstance(data["images"], list):
        incoming_images = data["images"]
    if "gambar" in data:
        g = data["gambar"]
        if isinstance(g, list): incoming_images = g
        elif isinstance(g, str): incoming_images = [g] if g else []
    if incoming_images is not None:
        obj.images = incoming_images
        obj.gambar = incoming_images[0] if incoming_images else None
    return data


def _sync_produk_relations(obj: Produk, data: dict, db: Session):
    if "spesifikasi" in data and data["spesifikasi"] is not None:
        db.query(SpesifikasiProduk).filter(SpesifikasiProduk.produk_id == obj.id).delete()
        for s in data["spesifikasi"]:
            db.add(SpesifikasiProduk(produk_id=obj.id, atribut=s["atribut"], detail=s["detail"]))
    if "images" in data or "gambar" in data:
        db.query(GambarProduk).filter(GambarProduk.produk_id == obj.id).delete()
        imgs = obj.images or []
        for url in imgs:
            if url:
                db.add(GambarProduk(produk_id=obj.id, url_gambar=url))
    if "promo_ids" in data and data["promo_ids"] is not None:
        db.query(PromoProduk).filter(PromoProduk.produk_id == obj.id).delete()
        seen = set()
        for pid in data["promo_ids"]:
            if pid in seen: continue
            seen.add(pid)
            if db.query(Promo).filter(Promo.id == pid).first():
                db.add(PromoProduk(produk_id=obj.id, promo_id=pid))
        if data["promo_ids"]:
            obj.adalah_promo = True


@router.post("/produk", status_code=201)
def create_produk(payload: ProdukIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    if not db.query(Kategori).filter(Kategori.id == payload.kategori_id).first():
        return fail("Kategori tidak ditemukan.", 422)
    if payload.brand_id and not db.query(Brand).filter(Brand.id == payload.brand_id).first():
        return fail("Brand tidak ditemukan.", 422)
    base_slug = slugify(payload.slug or payload.nama)
    slug = ensure_unique_slug(db, Produk, base_slug)
    obj = Produk(
        kategori_id=payload.kategori_id, brand_id=payload.brand_id, nama=payload.nama, slug=slug,
        deskripsi=payload.deskripsi, deskripsi_detail=payload.deskripsi_detail, harga=payload.harga,
        stok=payload.stok, rating=payload.rating or 0, adalah_promo=bool(payload.adalah_promo),
        colors=payload.colors or [], color_labels=payload.color_labels or [], specs=payload.specs or [], reviews=payload.reviews or 0,
    )
    db.add(obj); db.commit(); db.refresh(obj)
    data = _apply_produk_payload(obj, payload, db, for_update=True)
    _sync_produk_relations(obj, data, db)
    db.add(obj); db.commit()
    obj = _get_produk_by_slug(db, obj.slug)
    return ok(data=produk_out(obj, request), message="Produk berhasil dibuat.", status_code=201)


@router.put("/produk/{slug}")
def update_produk(slug: str, payload: ProdukUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = _get_produk_by_slug(db, slug)
    if not obj: return fail("Produk tidak ditemukan.", 404)
    try:
        data = _apply_produk_payload(obj, payload, db, for_update=True)
    except ValueError as e:
        return fail(str(e), 422)
    _sync_produk_relations(obj, data, db)
    db.add(obj); db.commit()
    obj = _get_produk_by_slug(db, obj.slug)
    return ok(data=produk_out(obj, request), message="Produk berhasil diperbarui.")


@router.delete("/produk/{slug}")
def delete_produk(slug: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Produk).filter(Produk.slug == slug).first()
    if not obj: return fail("Produk tidak ditemukan.", 404)
    db.delete(obj); db.commit()
    return ok(message="Produk berhasil dihapus.")

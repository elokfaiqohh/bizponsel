import json
from datetime import date
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from sqlalchemy.orm import Session, selectinload, joinedload

from app.core.security import hash_password
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.aktivitas import Aktivitas
from app.models.cabang import Cabang
from app.models.produk import Produk
from app.models.promo import Promo
from app.models.promo_produk import PromoProduk
from app.models.settings import Setting
from app.models.user import User
from app.schemas.resources import AktivitasIn, AktivitasUpdate, CabangIn, CabangUpdate, PromoIn, PromoUpdate, SettingsIn, UserAdminCreate, UserAdminUpdate
from app.services.api import fail, ok
from app.services.authz import ensure_admin, ensure_superadmin
from app.services.common import compute_promo_status, parse_json_maybe
from app.services.serialization import aktivitas_out, cabang_out, promo_out, user_out
from app.services.storage import get_storage_service

router = APIRouter(prefix="/api", tags=["admin-more"])


def _parse_date(v):
    if v is None or v == "": return None
    if isinstance(v, date): return v
    try: return date.fromisoformat(str(v))
    except Exception: return None


def _promo_sync_produk(db: Session, promo: Promo, produk_ids: list[int] | None):
    if produk_ids is None:
        return
    db.query(PromoProduk).filter(PromoProduk.promo_id == promo.id).delete()
    seen=set()
    for pid in produk_ids:
        if pid in seen: continue
        seen.add(pid)
        if db.query(Produk).filter(Produk.id == pid).first():
            db.add(PromoProduk(promo_id=promo.id, produk_id=pid))
    # update adalah_promo flags for affected products
    all_related = db.query(PromoProduk).filter(PromoProduk.promo_id == promo.id).all()
    for rel in all_related:
        p = db.query(Produk).filter(Produk.id == rel.produk_id).first()
        if p: p.adalah_promo = True; db.add(p)


# ---- PROMO ----
@router.post("/promo", status_code=201)
async def create_promo(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_admin(current_user)
    ct = request.headers.get("content-type","")
    produk_ids = None
    banner = None
    status = None
    if "application/json" in ct:
        body = await request.json()
        payload = PromoIn(**body)
        nama, deskripsi, tanggal_mulai, tanggal_selesai, status = payload.nama, payload.deskripsi, str(payload.tanggal_mulai), str(payload.tanggal_selesai), payload.status
        produk_ids = payload.produk_ids
    else:
        form = await request.form()
        nama = form.get("nama")
        deskripsi = form.get("deskripsi")
        tanggal_mulai = form.get("tanggal_mulai")
        tanggal_selesai = form.get("tanggal_selesai")
        status = form.get("status")
        banner = form.get("banner")
        produk_ids = []
        for k in ["produk_terkait[]", "produk_ids[]", "produk_terkait", "produk_ids"]:
            vals = form.getlist(k)
            if vals:
                for v in vals:
                    try: produk_ids.append(int(v))
                    except Exception: pass
        if not produk_ids:
            produk_ids = None
    if not nama or not tanggal_mulai or not tanggal_selesai:
        return fail("nama, tanggal_mulai, tanggal_selesai wajib diisi.", 422)
    tm = _parse_date(tanggal_mulai); ts = _parse_date(tanggal_selesai)
    if not tm or not ts:
        return fail("Format tanggal tidak valid.", 422)
    if ts < tm:
        return fail("tanggal_selesai harus >= tanggal_mulai.", 422)
    banner_path = None
    if banner and banner.filename:
        banner_path = get_storage_service().save(banner, folder="promo")["path"]
    computed = compute_promo_status(tm, ts, status)
    obj = Promo(nama=nama, deskripsi=deskripsi, tanggal_mulai=tm, tanggal_selesai=ts, banner=banner_path, status=computed)
    db.add(obj); db.commit(); db.refresh(obj)
    _promo_sync_produk(db, obj, produk_ids)
    db.commit(); db.refresh(obj)
    obj = db.query(Promo).options(selectinload(Promo.produks).joinedload(Produk.kategori), selectinload(Promo.produks).selectinload(Produk.spesifikasi_items)).filter(Promo.id==obj.id).first()
    return ok(data=promo_out(obj, request, include_produk=True), message="Promo berhasil dibuat.", status_code=201)


@router.put("/promo/{promo_id}")
@router.post("/promo/{promo_id}")  # support _method=PUT form-data
async def update_promo(
    promo_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_admin(current_user)
    obj = db.query(Promo).filter(Promo.id == promo_id).first()
    if not obj: return fail("Promo tidak ditemukan.", 404)
    ct = request.headers.get("content-type","")
    produk_ids = None
    banner = None
    status = None
    if "application/json" in ct:
        body = await request.json()
        payload = PromoUpdate(**body)
        if payload.nama is not None: obj.nama = payload.nama
        if payload.deskripsi is not None: obj.deskripsi = payload.deskripsi
        if payload.tanggal_mulai is not None: obj.tanggal_mulai = payload.tanggal_mulai
        if payload.tanggal_selesai is not None: obj.tanggal_selesai = payload.tanggal_selesai
        if payload.status is not None: status = payload.status
        produk_ids = payload.produk_ids
    else:
        form = await request.form()
        nama = form.get("nama"); deskripsi = form.get("deskripsi"); status = form.get("status")
        tanggal_mulai = form.get("tanggal_mulai"); tanggal_selesai = form.get("tanggal_selesai")
        banner = form.get("banner")
        if nama is not None: obj.nama = nama
        if deskripsi is not None: obj.deskripsi = deskripsi
        tm = _parse_date(tanggal_mulai); ts = _parse_date(tanggal_selesai)
        if tm: obj.tanggal_mulai = tm
        if ts: obj.tanggal_selesai = ts
        produk_ids = []
        for k in ["produk_terkait[]", "produk_ids[]", "produk_terkait", "produk_ids"]:
            vals = form.getlist(k)
            for v in vals:
                try: produk_ids.append(int(v))
                except Exception: pass
        if not any(form.getlist(k) for k in ["produk_terkait[]","produk_ids[]","produk_terkait","produk_ids"]):
            produk_ids = None
    if obj.tanggal_selesai and obj.tanggal_mulai and obj.tanggal_selesai < obj.tanggal_mulai:
        return fail("tanggal_selesai harus >= tanggal_mulai.", 422)
    if banner and banner.filename:
        obj.banner = get_storage_service().save(banner, folder="promo")["path"]
    obj.status = compute_promo_status(obj.tanggal_mulai, obj.tanggal_selesai, status or obj.status)
    _promo_sync_produk(db, obj, produk_ids)
    db.add(obj); db.commit(); db.refresh(obj)
    obj = db.query(Promo).options(selectinload(Promo.produks).joinedload(Produk.kategori), selectinload(Promo.produks).selectinload(Produk.spesifikasi_items)).filter(Promo.id==promo_id).first()
    return ok(data=promo_out(obj, request, include_produk=True), message="Promo berhasil diperbarui.")


@router.delete("/promo/{promo_id}")
def delete_promo(promo_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Promo).filter(Promo.id == promo_id).first()
    if not obj: return fail("Promo tidak ditemukan.", 404)
    db.delete(obj); db.commit()
    return ok(message="Promo berhasil dihapus.")


# ---- CABANG ----
async def _cabang_payload(request: Request):
    ct = request.headers.get("content-type","")
    if "application/json" in ct:
        body = await request.json()
        return body, None
    form = await request.form()
    data = {k: (v if not hasattr(v,'filename') else None) for k,v in form.multi_items() if not hasattr(v,'filename')}
    # normalize FE field names
    if 'branchId' in data and 'kode' not in data: data['kode'] = data['branchId']
    if 'name' in data and 'nama' not in data: data['nama'] = data['name']
    if 'city' in data and 'kota' not in data: data['kota'] = data['city']
    if 'address' in data and 'alamat' not in data: data['alamat'] = data['address']
    if 'phone' in data and 'telepon' not in data: data['telepon'] = data['phone']
    if 'mapsLink' in data and 'maps_link' not in data: data['maps_link'] = data['mapsLink']
    if 'jamBuka' in data and 'jam_buka' not in data: data['jam_buka'] = data['jamBuka']
    if 'jamTutup' in data and 'jam_tutup' not in data: data['jam_tutup'] = data['jamTutup']
    foto = form.get('foto')
    return data, foto


@router.post("/cabang", status_code=201)
async def create_cabang(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    data, foto = await _cabang_payload(request)
    payload = CabangIn(**{k:v for k,v in data.items() if k in CabangIn.model_fields})
    if db.query(Cabang).filter(Cabang.kode == payload.kode).first():
        return fail("Kode cabang sudah digunakan.", 422)
    foto_path = payload.foto
    if foto and getattr(foto, 'filename', None):
        foto_path = get_storage_service().save(foto, folder='cabang')['path']
    obj = Cabang(**payload.model_dump(exclude={'foto'}), foto=foto_path)
    db.add(obj); db.commit(); db.refresh(obj)
    return ok(data=cabang_out(obj, request), message="Cabang berhasil dibuat.", status_code=201)


@router.put("/cabang/{cabang_id}")
@router.post("/cabang/{cabang_id}") # _method=PUT support
async def update_cabang(cabang_id: int, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Cabang).filter(Cabang.id == cabang_id).first()
    if not obj: return fail("Cabang tidak ditemukan.", 404)
    data, foto = await _cabang_payload(request)
    if 'kode' in data and data['kode'] and data['kode'] != obj.kode:
        if db.query(Cabang).filter(Cabang.kode == data['kode'], Cabang.id != cabang_id).first():
            return fail("Kode cabang sudah digunakan.", 422)
    for f in ['kode','nama','kota','alamat','telepon','email','jam_buka','jam_tutup','maps_link']:
        if f in data and data[f] is not None:
            setattr(obj, f, data[f])
    if foto and getattr(foto,'filename',None):
        obj.foto = get_storage_service().save(foto, folder='cabang')['path']
    db.add(obj); db.commit(); db.refresh(obj)
    return ok(data=cabang_out(obj, request), message="Cabang berhasil diperbarui.")


@router.delete("/cabang/{cabang_id}")
def delete_cabang(cabang_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Cabang).filter(Cabang.id == cabang_id).first()
    if not obj: return fail("Cabang tidak ditemukan.", 404)
    db.delete(obj); db.commit()
    return ok(message="Cabang berhasil dihapus.")


# ---- AKTIVITAS ----
@router.post("/aktivitas", status_code=201)
def create_aktivitas(payload: AktivitasIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    if not db.query(Cabang).filter(Cabang.id == payload.cabang_id).first():
        return fail("Cabang tidak ditemukan.", 422)
    obj = Aktivitas(**payload.model_dump())
    db.add(obj); db.commit(); db.refresh(obj)
    obj = db.query(Aktivitas).options(joinedload(Aktivitas.cabang)).filter(Aktivitas.id==obj.id).first()
    return ok(data=aktivitas_out(obj), message="Aktivitas berhasil dibuat.", status_code=201)


@router.put("/aktivitas/{aktivitas_id}")
def update_aktivitas(aktivitas_id: int, payload: AktivitasUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Aktivitas).filter(Aktivitas.id == aktivitas_id).first()
    if not obj: return fail("Aktivitas tidak ditemukan.", 404)
    data = payload.model_dump(exclude_unset=True)
    if 'cabang_id' in data and data['cabang_id'] is not None:
        if not db.query(Cabang).filter(Cabang.id == data['cabang_id']).first():
            return fail("Cabang tidak ditemukan.", 422)
    for k,v in data.items(): setattr(obj, k, v)
    db.add(obj); db.commit(); db.refresh(obj)
    obj = db.query(Aktivitas).options(joinedload(Aktivitas.cabang)).filter(Aktivitas.id==obj.id).first()
    return ok(data=aktivitas_out(obj), message="Aktivitas berhasil diperbarui.")


@router.delete("/aktivitas/{aktivitas_id}")
def delete_aktivitas(aktivitas_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    obj = db.query(Aktivitas).filter(Aktivitas.id == aktivitas_id).first()
    if not obj: return fail("Aktivitas tidak ditemukan.", 404)
    db.delete(obj); db.commit()
    return ok(message="Aktivitas berhasil dihapus.")

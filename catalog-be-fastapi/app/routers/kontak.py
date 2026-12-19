from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.kontak import Kontak
from app.models.user import User
from app.schemas.resources import KontakIn
from app.services.api import fail, ok
from app.services.authz import ensure_admin

router = APIRouter(prefix="/api", tags=["kontak"])


def _kontak_out(k):
    return {
        "id": k.id,
        "nama": k.nama,
        "email": k.email,
        "telepon": k.telepon,
        "pesan": k.pesan,
        "dibuat_pada": k.dibuat_pada.isoformat(sep=" ", timespec="seconds") if getattr(k, "dibuat_pada", None) else None,
    }


@router.post("/kontak", status_code=201)
def create_kontak(payload: KontakIn, db: Session = Depends(get_db)):
    k = Kontak(nama=payload.nama, email=payload.email, telepon=payload.telepon, pesan=payload.pesan)
    db.add(k)
    db.commit()
    db.refresh(k)
    # Email notification integration intentionally not auto-sent without configured provider.
    return ok(data=_kontak_out(k), message="Pesan berhasil dikirim.", status_code=201)


@router.get("/kontak")
def list_kontak(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    items = db.query(Kontak).order_by(Kontak.id.desc()).all()
    return ok(data=[_kontak_out(k) for k in items])


@router.get("/admin/kontak")
def list_kontak_admin(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    items = db.query(Kontak).order_by(Kontak.id.desc()).all()
    return ok(data=[_kontak_out(k) for k in items])

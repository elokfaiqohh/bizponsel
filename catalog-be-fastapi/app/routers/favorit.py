from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session, joinedload

from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.favorit import Favorit
from app.models.produk import Produk
from app.models.user import User
from app.schemas.resources import FavoritIn
from app.services.api import fail, ok
from app.services.serialization import produk_out

router = APIRouter(prefix="/api", tags=["favorit"])


def _favorit_out(f: Favorit, request: Request) -> dict:
    return {
        "id": f.id,
        "user_id": f.user_id,
        "produk_id": f.produk_id,
        "produk": produk_out(f.produk, request) if f.produk else None,
    }


@router.get("/favorit")
def list_favorit(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    items = (
        db.query(Favorit)
        .options(joinedload(Favorit.produk).joinedload(Produk.kategori), joinedload(Favorit.produk).joinedload(Produk.brand))
        .filter(Favorit.user_id == current_user.id)
        .order_by(Favorit.id.desc())
        .all()
    )
    return ok(data=[_favorit_out(f, request) for f in items])


@router.post("/favorit", status_code=201)
def add_favorit(payload: FavoritIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produk = db.query(Produk).filter(Produk.id == payload.produk_id).first()
    if not produk:
        return fail("Produk tidak ditemukan.", 404)
    existing = db.query(Favorit).filter(Favorit.user_id == current_user.id, Favorit.produk_id == payload.produk_id).first()
    if existing:
        return ok(data=_favorit_out(existing, request), message="Produk sudah ada di favorit.")
    fav = Favorit(user_id=current_user.id, produk_id=payload.produk_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    fav = db.query(Favorit).options(joinedload(Favorit.produk)).filter(Favorit.id == fav.id).first()
    return ok(data=_favorit_out(fav, request), message="Berhasil ditambahkan ke favorit.", status_code=201)


@router.delete("/favorit/{produk_id}")
def remove_favorit(produk_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    fav = db.query(Favorit).filter(Favorit.user_id == current_user.id, Favorit.produk_id == produk_id).first()
    if not fav:
        return fail("Favorit tidak ditemukan.", 404)
    db.delete(fav)
    db.commit()
    return ok(message="Favorit berhasil dihapus.")

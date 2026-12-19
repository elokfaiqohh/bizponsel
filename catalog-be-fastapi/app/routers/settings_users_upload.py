import json
from fastapi import APIRouter, Depends, File, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.settings import Setting
from app.models.user import User
from app.schemas.resources import SettingsIn, UserAdminCreate, UserAdminUpdate
from app.services.api import fail, ok
from app.services.authz import ensure_admin, ensure_superadmin
from app.services.serialization import user_out
from app.services.storage import get_storage_service

router = APIRouter(prefix="/api", tags=["settings-users-upload"])


def _get_or_create_settings(db: Session) -> Setting:
    s = db.query(Setting).order_by(Setting.id.asc()).first()
    if not s:
        s = Setting(profile=None, kontak=None, jam_operasional=None, social_media=None)
        db.add(s); db.commit(); db.refresh(s)
    return s


def _settings_out(s: Setting):
    return {
        "id": s.id,
        "profile": s.profile,
        "kontak": s.kontak,
        "jam_operasional": s.jam_operasional,
        "social_media": s.social_media,
        "created_at": s.created_at.isoformat(sep=" ", timespec="seconds") if getattr(s, "created_at", None) else None,
        "updated_at": s.updated_at.isoformat(sep=" ", timespec="seconds") if getattr(s, "updated_at", None) else None,
    }


@router.put("/settings")
@router.post("/settings")  # supports _method=PUT + multipart avatar
async def update_settings(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    s = _get_or_create_settings(db)
    ct = request.headers.get("content-type","")
    data = {}
    avatar = None
    if "application/json" in ct:
        data = await request.json()
    else:
        form = await request.form()
        for key in ["profile","kontak","jam_operasional","social_media"]:
            if key in form:
                val = form.get(key)
                if isinstance(val, str):
                    try: data[key] = json.loads(val)
                    except Exception: data[key] = val
                else:
                    data[key] = val
        avatar = form.get("avatar")

    if "profile" in data and isinstance(data["profile"], dict):
        profile = dict(s.profile or {})
        profile.update(data["profile"])
        if avatar and getattr(avatar, "filename", None):
            stored = get_storage_service().save(avatar, folder="avatars")
            profile["avatar"] = stored["url"]
            profile["avatar_path"] = stored["path"]
        s.profile = profile
    if "kontak" in data: s.kontak = data["kontak"]
    if "jam_operasional" in data: s.jam_operasional = data["jam_operasional"]
    if "social_media" in data: s.social_media = data["social_media"]

    db.add(s); db.commit(); db.refresh(s)
    return ok(data=_settings_out(s), message="Settings berhasil diperbarui.")


# ---- UPLOAD ----
@router.post("/upload", status_code=201)
async def upload_images(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_admin(current_user)
    form = await request.form()
    images = []
    for key in ("images", "images[]", "image", "image[]", "gambar", "gambar[]"):
        for item in form.getlist(key):
            if hasattr(item, "filename") and getattr(item, "filename", None):
                images.append(item)
    # de-duplicate same object refs
    seen = set()
    uniq = []
    for img in images:
        ident = id(img)
        if ident in seen:
            continue
        seen.add(ident)
        uniq.append(img)
    images = uniq
    if not images:
        return fail("Tidak ada file yang diupload.", 422)
    allowed = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    max_size = 5 * 1024 * 1024
    storage = get_storage_service()
    out = []
    for img in images:
        name = img.filename or "upload"
        ext = "." + name.rsplit(".",1)[-1].lower() if "." in name else ""
        if ext not in allowed:
            return fail(f"Format file tidak didukung: {ext}", 422)
        content = await img.read()
        if len(content) > max_size:
            return fail("Ukuran file maksimal 5MB.", 422)
        # reset file for storage.save
        from io import BytesIO
        img.file = BytesIO(content)
        stored = storage.save(img, folder="products")
        out.append({"path": stored["path"], "url": stored["url"]})
    return ok(data=out, message="Upload berhasil.", status_code=201)


# ---- USERS (superadmin) ----
@router.get("/admin/users")
def admin_users(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user), page: int = 1, per_page: int = 10, search: str | None = None, sort: str = "dibuat_pada", order: str = "desc"):
    ensure_superadmin(current_user)
    q = db.query(User)
    if search:
        like = f"%{search}%"
        q = q.filter((User.nama.ilike(like)) | (User.email.ilike(like)))
    sort_col = getattr(User, sort, User.id)
    q = q.order_by(sort_col.desc() if order == "desc" else sort_col.asc())
    total = q.count(); last_page = max(1, (total + per_page - 1)//per_page)
    items = q.offset((page-1)*per_page).limit(per_page).all()
    return ok(data={
        "current_page": page, "data": [user_out(u, request) for u in items],
        "first_page_url": "?page=1", "from": ((page-1)*per_page+1) if total else None,
        "last_page": last_page, "last_page_url": f"?page={last_page}", "links": [],
        "next_page_url": f"?page={page+1}" if page < last_page else None, "path": str(request.url).split("?")[0],
        "per_page": per_page, "prev_page_url": f"?page={page-1}" if page>1 else None,
        "to": min(page*per_page,total) if total else None, "total": total,
    })


@router.get("/admin/users/{user_id}")
def admin_user_detail(user_id: int, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_superadmin(current_user)
    u = db.query(User).filter(User.id == user_id).first()
    if not u: return fail("User tidak ditemukan.", 404)
    return ok(data=user_out(u, request))


@router.post("/admin/users", status_code=201)
def admin_user_create(payload: UserAdminCreate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_superadmin(current_user)
    if db.query(User).filter(User.email == payload.email).first():
        return fail("Email sudah digunakan.", 422)
    u = User(nama=payload.nama, email=payload.email, password=hash_password(payload.password), peran=payload.peran, is_active=payload.is_active)
    db.add(u); db.commit(); db.refresh(u)
    return ok(data=user_out(u, request), message="User berhasil dibuat.", status_code=201)


@router.put("/admin/users/{user_id}")
def admin_user_update(user_id: int, payload: UserAdminUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_superadmin(current_user)
    u = db.query(User).filter(User.id == user_id).first()
    if not u: return fail("User tidak ditemukan.", 404)
    if u.peran == "superadmin" and current_user.id != u.id:
        # prevent admin-like misuse; only self or superadmin policy - keep strict
        pass
    if payload.email and payload.email != u.email:
        if db.query(User).filter(User.email == payload.email, User.id != user_id).first():
            return fail("Email sudah digunakan.", 422)
        u.email = payload.email
    if payload.nama is not None: u.nama = payload.nama
    if payload.peran is not None:
        if u.peran == "superadmin" and current_user.id != u.id:
            return fail("Tidak boleh mengubah role superadmin lain.", 403)
        u.peran = payload.peran
    if payload.is_active is not None:
        if u.id == current_user.id and payload.is_active is False:
            return fail("Tidak boleh menonaktifkan akun sendiri.", 422)
        u.is_active = payload.is_active
    if payload.password:
        u.password = hash_password(payload.password)
    db.add(u); db.commit(); db.refresh(u)
    return ok(data=user_out(u, request), message="User berhasil diperbarui.")


@router.delete("/admin/users/{user_id}")
def admin_user_delete(user_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_superadmin(current_user)
    u = db.query(User).filter(User.id == user_id).first()
    if not u: return fail("User tidak ditemukan.", 404)
    if u.id == current_user.id:
        return fail("Tidak boleh menghapus akun sendiri.", 422)
    if u.peran == "superadmin":
        return fail("Tidak boleh menghapus superadmin.", 403)
    db.delete(u); db.commit()
    return ok(message="User berhasil dihapus.")


@router.post("/admin/users/{user_id}/toggle-status")
def admin_user_toggle(user_id: int, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ensure_superadmin(current_user)
    u = db.query(User).filter(User.id == user_id).first()
    if not u: return fail("User tidak ditemukan.", 404)
    if u.id == current_user.id:
        return fail("Tidak boleh menonaktifkan akun sendiri.", 422)
    u.is_active = not bool(u.is_active)
    db.add(u); db.commit(); db.refresh(u)
    return ok(data=user_out(u, request), message="Status user berhasil diubah.")


# ---- Self profile update used by frontend (/users/{id}) ----
@router.put("/users/{user_id}")
def update_self_profile(user_id: int, payload: UserAdminUpdate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.id != user_id and current_user.peran != "superadmin":
        return fail("Forbidden.", 403)
    u = db.query(User).filter(User.id == user_id).first()
    if not u: return fail("User tidak ditemukan.", 404)
    # normal user cannot change role/is_active
    if current_user.peran != "superadmin":
        if payload.peran is not None or payload.is_active is not None:
            return fail("Tidak boleh mengubah role/status sendiri.", 403)
    if payload.email and payload.email != u.email:
        if db.query(User).filter(User.email == payload.email, User.id != user_id).first():
            return fail("Email sudah digunakan.", 422)
        u.email = payload.email
    if payload.nama is not None: u.nama = payload.nama
    if payload.password:
        u.password = hash_password(payload.password)
    db.add(u); db.commit(); db.refresh(u)
    return ok(data=user_out(u, request), message="Profil berhasil diperbarui.")

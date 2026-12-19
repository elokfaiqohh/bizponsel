from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password, verify_password
from app.db.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.auth import ChangePasswordRequest, LoginRequest, RegisterRequest
from app.services.api import fail, ok
from app.services.serialization import user_out

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, request: Request, db: Session = Depends(get_db)):
    if payload.password != payload.password_confirmation:
        return fail("Validation error", 422, errors={"password": ["Konfirmasi password tidak cocok."]})

    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        return fail("Validation error", 422, errors={"email": ["Email sudah digunakan."]})

    # SECURITY: role is always enforced server-side for public registration.
    user = User(
        nama=payload.nama,
        email=payload.email,
        password=hash_password(payload.password),
        peran="user",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=user.id, role=user.peran)
    return ok(
        data={"user": user_out(user, request), "token": token},
        message="Register berhasil.",
        status_code=201,
    )


@router.post("/login")
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email).first()
    if not user or not verify_password(payload.password, user.password):
        return fail("Email atau password salah.", 401)

    if user.is_active is False:
        return fail("Akun dinonaktifkan.", 403)

    token = create_access_token(subject=user.id, role=user.peran)
    return ok(data={"user": user_out(user, request), "token": token}, message="Login berhasil.")


@router.get("/me")
def me(request: Request, current_user: User = Depends(get_current_user)):
    return ok(data=user_out(current_user, request))


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user)):
    # Stateless JWT: client should discard token. No server-side revocation in Phase 2A.
    return ok(message="Logout berhasil.")


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.old_password, current_user.password):
        return fail("Password lama tidak sesuai.", 422, errors={"old_password": ["Password lama tidak sesuai."]})

    current_user.password = hash_password(payload.new_password)
    db.add(current_user)
    db.commit()
    return ok(message="Password berhasil diubah.")

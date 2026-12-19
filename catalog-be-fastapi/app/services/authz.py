from fastapi import HTTPException
from app.models.user import User


def ensure_admin(user: User):
    if user.peran not in ("admin", "superadmin"):
        raise HTTPException(status_code=403, detail={"status": False, "message": "Forbidden."})


def ensure_superadmin(user: User):
    if user.peran != "superadmin":
        raise HTTPException(status_code=403, detail={"status": False, "message": "Forbidden."})

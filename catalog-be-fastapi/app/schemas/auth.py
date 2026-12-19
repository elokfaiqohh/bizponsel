from typing import Any

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    nama: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8)
    password_confirmation: str = Field(min_length=8)
    # NOTE: peran is intentionally NOT accepted from public register payload.
    # Backend assigns role safely (always "user" for public registration).


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8)


class UserOut(BaseModel):
    id: int
    nama: str
    email: EmailStr
    peran: str
    is_active: bool = True
    dibuat_pada: Any = None
    diperbarui_pada: Any = None

    model_config = {"from_attributes": True}


class AuthData(BaseModel):
    user: UserOut
    token: str


class AuthResponse(BaseModel):
    status: bool = True
    message: str
    data: AuthData

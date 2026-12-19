from datetime import date
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class KategoriIn(BaseModel):
    nama: str = Field(min_length=1, max_length=255)
    slug: str | None = None
    gambar: str | None = None


class BrandIn(BaseModel):
    nama: str = Field(min_length=1, max_length=255)
    logo: str | None = None


class SpesifikasiIn(BaseModel):
    atribut: str = Field(min_length=1, max_length=255)
    detail: str = Field(min_length=1, max_length=255)


class ProdukIn(BaseModel):
    kategori_id: int
    brand_id: int | None = None
    nama: str = Field(min_length=1, max_length=255)
    slug: str | None = None
    deskripsi: str | None = None
    deskripsi_detail: str | None = None
    harga: int = Field(ge=0)
    stok: int = Field(ge=0, default=0)
    rating: float | None = Field(default=0, ge=0)
    adalah_promo: bool | None = False
    gambar: list[str] | str | None = None
    images: list[str] | None = None
    colors: list[str] | None = None
    color_labels: list[str] | None = None
    specs: list[Any] | None = None
    reviews: int | None = 0
    spesifikasi: list[SpesifikasiIn] | None = None
    promo_ids: list[int] | None = None


class ProdukUpdate(BaseModel):
    kategori_id: int | None = None
    brand_id: int | None = None
    nama: str | None = Field(default=None, min_length=1, max_length=255)
    slug: str | None = None
    deskripsi: str | None = None
    deskripsi_detail: str | None = None
    harga: int | None = Field(default=None, ge=0)
    stok: int | None = Field(default=None, ge=0)
    rating: float | None = Field(default=None, ge=0)
    adalah_promo: bool | None = None
    gambar: list[str] | str | None = None
    images: list[str] | None = None
    colors: list[str] | None = None
    color_labels: list[str] | None = None
    specs: list[Any] | None = None
    reviews: int | None = None
    spesifikasi: list[SpesifikasiIn] | None = None
    promo_ids: list[int] | None = None


class PromoIn(BaseModel):
    nama: str = Field(min_length=1, max_length=255)
    deskripsi: str | None = None
    tanggal_mulai: date
    tanggal_selesai: date
    banner: str | None = None
    status: str | None = "aktif"
    produk_ids: list[int] | None = None


class PromoUpdate(BaseModel):
    nama: str | None = None
    deskripsi: str | None = None
    tanggal_mulai: date | None = None
    tanggal_selesai: date | None = None
    banner: str | None = None
    status: str | None = None
    produk_ids: list[int] | None = None


class CabangIn(BaseModel):
    kode: str = Field(min_length=1, max_length=50)
    nama: str = Field(min_length=1, max_length=255)
    kota: str = Field(min_length=1, max_length=100)
    alamat: str = Field(min_length=1)
    telepon: str | None = None
    email: EmailStr | None = None
    jam_buka: str | None = None
    jam_tutup: str | None = None
    maps_link: str | None = None
    foto: str | None = None


class CabangUpdate(BaseModel):
    kode: str | None = None
    nama: str | None = None
    kota: str | None = None
    alamat: str | None = None
    telepon: str | None = None
    email: EmailStr | None = None
    jam_buka: str | None = None
    jam_tutup: str | None = None
    maps_link: str | None = None
    foto: str | None = None


class AktivitasIn(BaseModel):
    judul: str = Field(min_length=1, max_length=255)
    deskripsi: str | None = None
    cabang_id: int


class AktivitasUpdate(BaseModel):
    judul: str | None = None
    deskripsi: str | None = None
    cabang_id: int | None = None


class KontakIn(BaseModel):
    nama: str = Field(min_length=1, max_length=255)
    email: EmailStr
    telepon: str | None = Field(default=None, max_length=20)
    pesan: str = Field(min_length=1, max_length=5000)


class FavoritIn(BaseModel):
    produk_id: int


class SettingsIn(BaseModel):
    profile: dict | None = None
    kontak: dict | None = None
    jam_operasional: dict | None = None
    social_media: list[Any] | None = None


class UserAdminCreate(BaseModel):
    nama: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8)
    peran: str = Field(pattern="^(user|admin|superadmin)$")
    is_active: bool = True


class UserAdminUpdate(BaseModel):
    nama: str | None = None
    email: EmailStr | None = None
    password: str | None = Field(default=None, min_length=8)
    peran: str | None = Field(default=None, pattern="^(user|admin|superadmin)$")
    is_active: bool | None = None

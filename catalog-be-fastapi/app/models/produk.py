from sqlalchemy import DateTime, BigInteger, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

# Use generic JSON for cross-db compatibility (tests use sqlite). Postgres will store as JSON.
JSONType = JSON().with_variant(JSONB, "postgresql")


class Produk(Base):
    __tablename__ = "produk"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    kategori_id: Mapped[int] = mapped_column(ForeignKey("kategori.id", ondelete="CASCADE"), nullable=False)
    brand_id: Mapped[int | None] = mapped_column(ForeignKey("brands.id", ondelete="SET NULL"), nullable=True)
    nama: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    deskripsi: Mapped[str | None] = mapped_column(Text, nullable=True)
    deskripsi_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    harga: Mapped[int] = mapped_column(BigInteger, nullable=False)
    stok: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=0)
    adalah_promo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default="false")
    gambar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    colors: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    color_labels: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    images: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    specs: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    reviews: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    dibuat_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    diperbarui_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

    kategori = relationship("Kategori", back_populates="produks")
    brand = relationship("Brand", back_populates="produks")
    gambar_items = relationship("GambarProduk", back_populates="produk", cascade="all, delete-orphan")
    spesifikasi_items = relationship("SpesifikasiProduk", back_populates="produk", cascade="all, delete-orphan")
    promo_items = relationship("PromoProduk", back_populates="produk", cascade="all, delete-orphan")
    promos = relationship("Promo", secondary="promo_produk", back_populates="produks", viewonly=True)
    favorits = relationship("Favorit", back_populates="produk", cascade="all, delete-orphan")
    penjualan_items = relationship("PenjualanProduk", back_populates="produk", cascade="all, delete-orphan")

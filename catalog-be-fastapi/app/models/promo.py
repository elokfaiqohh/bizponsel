from sqlalchemy import Integer, DateTime, BigInteger, Date, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Promo(Base):
    __tablename__ = "promo"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    nama: Mapped[str] = mapped_column(String(255), nullable=False)
    deskripsi: Mapped[str | None] = mapped_column(Text, nullable=True)
    tanggal_mulai = mapped_column(Date, nullable=False)
    tanggal_selesai = mapped_column(Date, nullable=False)
    banner: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="segera")
    dibuat_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    diperbarui_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

    promo_produks = relationship("PromoProduk", back_populates="promo", cascade="all, delete-orphan")
    produks = relationship("Produk", secondary="promo_produk", back_populates="promos", viewonly=True)

from sqlalchemy import Integer, DateTime, BigInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Cabang(Base):
    __tablename__ = "cabang"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    kode: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    nama: Mapped[str] = mapped_column(String(255), nullable=False)
    kota: Mapped[str] = mapped_column(String(100), nullable=False)
    alamat: Mapped[str] = mapped_column(Text, nullable=False)
    telepon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    jam_buka: Mapped[str | None] = mapped_column(String(255), nullable=True)
    jam_tutup: Mapped[str | None] = mapped_column(String(255), nullable=True)
    maps_link: Mapped[str | None] = mapped_column(Text, nullable=True)
    foto: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dibuat_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    diperbarui_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

    aktivitas_items = relationship("Aktivitas", back_populates="cabang", cascade="all, delete-orphan")

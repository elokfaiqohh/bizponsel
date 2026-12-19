from sqlalchemy import Integer, DateTime, BigInteger, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Kategori(Base):
    __tablename__ = "kategori"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    nama: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    gambar: Mapped[str | None] = mapped_column(String(255), nullable=True)
    dibuat_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    diperbarui_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

    produks = relationship("Produk", back_populates="kategori")

from sqlalchemy import Integer, BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class SpesifikasiProduk(Base):
    __tablename__ = "spesifikasi_produk"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    produk_id: Mapped[int] = mapped_column(ForeignKey("produk.id", ondelete="CASCADE"), nullable=False)
    atribut: Mapped[str] = mapped_column(String(255), nullable=False)
    detail: Mapped[str] = mapped_column(String(255), nullable=False)

    produk = relationship("Produk", back_populates="spesifikasi_items")

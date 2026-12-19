from sqlalchemy import BigInteger, Date, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PenjualanProduk(Base):
    __tablename__ = "penjualan_produk"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    produk_id: Mapped[int] = mapped_column(ForeignKey("produk.id", ondelete="CASCADE"), nullable=False)
    total_terjual: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    tanggal = mapped_column(Date, nullable=False)

    produk = relationship("Produk", back_populates="penjualan_items")

from sqlalchemy import Integer, BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class GambarProduk(Base):
    __tablename__ = "gambar_produk"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    produk_id: Mapped[int] = mapped_column(ForeignKey("produk.id", ondelete="CASCADE"), nullable=False)
    url_gambar: Mapped[str] = mapped_column(String(255), nullable=False)

    produk = relationship("Produk", back_populates="gambar_items")

from sqlalchemy import BigInteger, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class PromoProduk(Base):
    __tablename__ = "promo_produk"
    __table_args__ = (UniqueConstraint("promo_id", "produk_id", name="uq_promo_produk_promo_produk"),)

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    produk_id: Mapped[int] = mapped_column(ForeignKey("produk.id", ondelete="CASCADE"), nullable=False, index=True)
    promo_id: Mapped[int] = mapped_column(ForeignKey("promo.id", ondelete="CASCADE"), nullable=False, index=True)

    produk = relationship("Produk", back_populates="promo_items")
    promo = relationship("Promo", back_populates="promo_produks")

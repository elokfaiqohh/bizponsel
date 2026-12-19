from sqlalchemy import Integer, BigInteger, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Favorit(Base):
    __tablename__ = "favorit"
    __table_args__ = (UniqueConstraint("user_id", "produk_id", name="favorit_user_produk_unique"),)

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    produk_id: Mapped[int] = mapped_column(ForeignKey("produk.id", ondelete="CASCADE"), nullable=False)

    user = relationship("User", back_populates="favorits")
    produk = relationship("Produk", back_populates="favorits")

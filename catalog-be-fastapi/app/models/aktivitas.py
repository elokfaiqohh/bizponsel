from sqlalchemy import Integer, DateTime, BigInteger, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class Aktivitas(Base):
    __tablename__ = "aktivitas"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    judul: Mapped[str] = mapped_column(String(255), nullable=False)
    deskripsi: Mapped[str | None] = mapped_column(Text, nullable=True)
    cabang_id: Mapped[int] = mapped_column(ForeignKey("cabang.id", ondelete="CASCADE"), nullable=False)
    dibuat_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

    cabang = relationship("Cabang", back_populates="aktivitas_items")

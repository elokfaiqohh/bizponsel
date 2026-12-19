from sqlalchemy import Integer, DateTime, BigInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Kontak(Base):
    __tablename__ = "kontak"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    nama: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    telepon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    pesan: Mapped[str] = mapped_column(Text, nullable=False)
    dibuat_pada: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

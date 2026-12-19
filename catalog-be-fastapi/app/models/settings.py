from sqlalchemy import Integer, BigInteger, DateTime, JSON
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSONType = JSON().with_variant(JSONB, "postgresql")


class Setting(Base):
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True)
    profile: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    kontak: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    jam_operasional: Mapped[dict | None] = mapped_column(JSONType, nullable=True)
    social_media: Mapped[list | None] = mapped_column(JSONType, nullable=True)
    created_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[object | None] = mapped_column(DateTime(timezone=True), nullable=True)

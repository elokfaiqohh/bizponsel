"""initial schema for catalog bizponsel fastapi (new postgres db)

Revision ID: 20261219_0001
Revises: 
Create Date: 2026-12-19
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "20261219_0001"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        sa.Column("peran", sa.String(length=20), nullable=False, server_default="user"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=False)

    op.create_table(
        "kategori",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=True),
        sa.Column("gambar", sa.String(length=255), nullable=True),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("slug", name="uq_kategori_slug"),
    )

    op.create_table(
        "brands",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("logo", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("nama", name="uq_brands_nama"),
    )

    op.create_table(
        "promo",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("deskripsi", sa.Text(), nullable=True),
        sa.Column("tanggal_mulai", sa.Date(), nullable=False),
        sa.Column("tanggal_selesai", sa.Date(), nullable=False),
        sa.Column("banner", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="segera"),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "cabang",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("kode", sa.String(length=50), nullable=False),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("kota", sa.String(length=100), nullable=False),
        sa.Column("alamat", sa.Text(), nullable=False),
        sa.Column("telepon", sa.String(length=20), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("jam_buka", sa.String(length=255), nullable=True),
        sa.Column("jam_tutup", sa.String(length=255), nullable=True),
        sa.Column("maps_link", sa.Text(), nullable=True),
        sa.Column("foto", sa.String(length=255), nullable=True),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("kode", name="uq_cabang_kode"),
    )

    op.create_table(
        "settings",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("profile", sa.JSON(), nullable=True),
        sa.Column("kontak", sa.JSON(), nullable=True),
        sa.Column("jam_operasional", sa.JSON(), nullable=True),
        sa.Column("social_media", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "kontak",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("telepon", sa.String(length=20), nullable=True),
        sa.Column("pesan", sa.Text(), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "produk",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("kategori_id", sa.BigInteger(), sa.ForeignKey("kategori.id", ondelete="CASCADE"), nullable=False),
        sa.Column("brand_id", sa.BigInteger(), sa.ForeignKey("brands.id", ondelete="SET NULL"), nullable=True),
        sa.Column("nama", sa.String(length=255), nullable=False),
        sa.Column("slug", sa.String(length=255), nullable=False),
        sa.Column("deskripsi", sa.Text(), nullable=True),
        sa.Column("deskripsi_detail", sa.Text(), nullable=True),
        sa.Column("harga", sa.BigInteger(), nullable=False),
        sa.Column("stok", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("rating", sa.Float(), nullable=False, server_default="0"),
        sa.Column("adalah_promo", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("gambar", sa.String(length=255), nullable=True),
        sa.Column("colors", sa.JSON(), nullable=True),
        sa.Column("color_labels", sa.JSON(), nullable=True),
        sa.Column("images", sa.JSON(), nullable=True),
        sa.Column("specs", sa.JSON(), nullable=True),
        sa.Column("reviews", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
        sa.Column("diperbarui_pada", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("slug", name="uq_produk_slug"),
    )
    op.create_index("ix_produk_slug", "produk", ["slug"], unique=False)

    op.create_table(
        "aktivitas",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("judul", sa.String(length=255), nullable=False),
        sa.Column("deskripsi", sa.Text(), nullable=True),
        sa.Column("cabang_id", sa.BigInteger(), sa.ForeignKey("cabang.id", ondelete="CASCADE"), nullable=False),
        sa.Column("dibuat_pada", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "gambar_produk",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("produk_id", sa.BigInteger(), sa.ForeignKey("produk.id", ondelete="CASCADE"), nullable=False),
        sa.Column("url_gambar", sa.String(length=255), nullable=False),
    )

    op.create_table(
        "spesifikasi_produk",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("produk_id", sa.BigInteger(), sa.ForeignKey("produk.id", ondelete="CASCADE"), nullable=False),
        sa.Column("atribut", sa.String(length=255), nullable=False),
        sa.Column("detail", sa.String(length=255), nullable=False),
    )

    op.create_table(
        "promo_produk",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("produk_id", sa.BigInteger(), sa.ForeignKey("produk.id", ondelete="CASCADE"), nullable=False),
        sa.Column("promo_id", sa.BigInteger(), sa.ForeignKey("promo.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("promo_id", "produk_id", name="uq_promo_produk_promo_produk"),
    )
    op.create_index("ix_promo_produk_produk_id", "promo_produk", ["produk_id"], unique=False)
    op.create_index("ix_promo_produk_promo_id", "promo_produk", ["promo_id"], unique=False)

    op.create_table(
        "favorit",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("produk_id", sa.BigInteger(), sa.ForeignKey("produk.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("user_id", "produk_id", name="favorit_user_produk_unique"),
    )

    op.create_table(
        "penjualan_produk",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("produk_id", sa.BigInteger(), sa.ForeignKey("produk.id", ondelete="CASCADE"), nullable=False),
        sa.Column("total_terjual", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tanggal", sa.Date(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("penjualan_produk")
    op.drop_table("favorit")
    op.drop_index("ix_promo_produk_promo_id", table_name="promo_produk")
    op.drop_index("ix_promo_produk_produk_id", table_name="promo_produk")
    op.drop_table("promo_produk")
    op.drop_table("spesifikasi_produk")
    op.drop_table("gambar_produk")
    op.drop_table("aktivitas")
    op.drop_index("ix_produk_slug", table_name="produk")
    op.drop_table("produk")
    op.drop_table("kontak")
    op.drop_table("settings")
    op.drop_table("cabang")
    op.drop_table("promo")
    op.drop_table("brands")
    op.drop_table("kategori")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")

from sqlalchemy import inspect

from app.db.base import Base
from app import models  # noqa: F401


def test_models_registered_in_metadata():
    tables = set(Base.metadata.tables.keys())
    expected = {
        "users", "kategori", "brands", "produk", "gambar_produk", "spesifikasi_produk",
        "promo", "promo_produk", "cabang", "aktivitas", "kontak", "favorit",
        "penjualan_produk", "settings",
    }
    assert expected.issubset(tables)


def test_produk_has_required_columns():
    cols = {c.name for c in Base.metadata.tables["produk"].columns}
    for name in ["id", "kategori_id", "brand_id", "nama", "slug", "harga", "stok", "adalah_promo"]:
        assert name in cols


def test_user_has_role_and_active():
    cols = {c.name for c in Base.metadata.tables["users"].columns}
    assert {"peran", "is_active", "email", "password"}.issubset(cols)

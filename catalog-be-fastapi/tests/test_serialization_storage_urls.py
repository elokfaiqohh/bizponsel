from app.core.config import Settings, get_settings
from app.services.serialization import abs_storage_url, brand_out, cabang_out, kategori_out, produk_out, promo_out


class Req:
    base_url = "https://api.example.com/"


class DummySettings(Settings):
    model_config = Settings.model_config


def _settings(**overrides):
    base = dict(
        APP_ENV="local",
        APP_DEBUG=False,
        APP_URL="http://localhost:8000",
        DATABASE_URL="sqlite+pysqlite:///:memory:",
        SECRET_KEY="test-secret-key-12345678901234567890",
        CORS_ALLOWED_ORIGINS="http://localhost:5173",
        STORAGE_PROVIDER="local",
        STORAGE_LOCAL_DIR="storage/uploads",
        S3_ENDPOINT_URL=None,
        S3_ACCESS_KEY_ID=None,
        S3_SECRET_ACCESS_KEY=None,
        S3_BUCKET=None,
        S3_REGION="auto",
        S3_PUBLIC_BASE_URL=None,
    )
    base.update(overrides)
    return Settings(**base)


class K:
    id = 1
    nama = "Kabel"
    slug = "kabel"
    gambar = "kategori/kabel.png"
    dibuat_pada = None
    diperbarui_pada = None
    produks = []


class B:
    id = 2
    nama = "Asus"
    logo = "brand/asus.png"
    created_at = None
    updated_at = None


class G:
    def __init__(self, id, produk_id, url_gambar):
        self.id = id
        self.produk_id = produk_id
        self.url_gambar = url_gambar


class P:
    id = 5
    kategori_id = 1
    brand_id = 2
    nama = "Produk"
    slug = "produk"
    deskripsi = "desc"
    deskripsi_detail = "detail"
    harga = 1000
    stok = 3
    rating = 4.8
    adalah_promo = False
    gambar = "products/kabel.png"
    colors = []
    color_labels = []
    images = ["products/kabel.png", "https://cdn.example.com/already.png", "promo/banner3.jpeg"]
    specs = []
    reviews = 0
    dibuat_pada = None
    diperbarui_pada = None
    kategori = K()
    brand = B()
    spesifikasi_items = []
    gambar_items = [G(10, 5, "products/kabel.png")]
    promos = []


class Promo:
    id = 1
    nama = "Promo"
    deskripsi = "d"
    tanggal_mulai = None
    tanggal_selesai = None
    banner = "promo/banner3.jpeg"
    status = "aktif"
    dibuat_pada = None
    diperbarui_pada = None
    produks = []


class Cabang:
    id = 1
    kode = "C1"
    nama = "Cabang"
    kota = "K"
    alamat = "A"
    telepon = "T"
    email = "e@example.com"
    jam_buka = "08:00"
    jam_tutup = "17:00"
    maps_link = None
    foto = "cabang/cabang.jpg"
    dibuat_pada = None
    diperbarui_pada = None
    aktivitas_items = []


def test_abs_storage_url_r2_relative_paths(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@ep-neon/db?sslmode=require")
    monkeypatch.setenv("SECRET_KEY", "a-very-long-random-secret-key-123456")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://fe.example.com")
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://account.r2.cloudflarestorage.com")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "dummy-access")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "dummy-secret")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-assets")
    monkeypatch.setenv("S3_REGION", "auto")
    monkeypatch.setenv("S3_PUBLIC_BASE_URL", "https://cdn.example.com")
    get_settings.cache_clear()
    try:
        assert abs_storage_url(Req(), "products/kabel.png") == "https://cdn.example.com/products/kabel.png"
        assert abs_storage_url(Req(), "brand/asus.png") == "https://cdn.example.com/brand/asus.png"
        assert abs_storage_url(Req(), "promo/banner3.jpeg") == "https://cdn.example.com/promo/banner3.jpeg"
        assert abs_storage_url(Req(), "kategori/kabel.png") == "https://cdn.example.com/kategori/kabel.png"
        assert abs_storage_url(Req(), "cabang/cabang.jpg") == "https://cdn.example.com/cabang/cabang.jpg"
    finally:
        get_settings.cache_clear()


def test_abs_storage_url_preserves_absolute_public_and_normalizes_localhost(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-12345678901234567890")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
    monkeypatch.setenv("STORAGE_PROVIDER", "local")
    get_settings.cache_clear()
    try:
        assert abs_storage_url(Req(), "https://cdn.example.com/products/kabel.png") == "https://cdn.example.com/products/kabel.png"
        assert abs_storage_url(Req(), "http://localhost:8000/storage/brand/asus.png") == "https://api.example.com/storage/brand/asus.png"
    finally:
        get_settings.cache_clear()


def test_abs_storage_url_local_env_uses_storage_path_and_keeps_fallback(monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    monkeypatch.setenv("DATABASE_URL", "sqlite+pysqlite:///:memory:")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key-12345678901234567890")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
    monkeypatch.setenv("STORAGE_PROVIDER", "local")
    get_settings.cache_clear()
    try:
        assert abs_storage_url(Req(), "products/kabel.png") == "https://api.example.com/storage/products/kabel.png"
        assert abs_storage_url(Req(), "/fallback-category.jpg") == "/fallback-category.jpg"
        assert abs_storage_url(Req(), "") is None
        assert abs_storage_url(Req(), None) is None
    finally:
        get_settings.cache_clear()


def test_serializers_use_r2_public_base_without_changing_shape(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@ep-neon/db?sslmode=require")
    monkeypatch.setenv("SECRET_KEY", "a-very-long-random-secret-key-123456")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://fe.example.com")
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://account.r2.cloudflarestorage.com")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "dummy-access")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "dummy-secret")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-assets")
    monkeypatch.setenv("S3_REGION", "auto")
    monkeypatch.setenv("S3_PUBLIC_BASE_URL", "https://cdn.example.com")
    get_settings.cache_clear()
    try:
        p = produk_out(P(), Req())
        assert p["gambar_utama"] == "https://cdn.example.com/products/kabel.png"
        assert p["gambar"][0]["url_gambar"] == "https://cdn.example.com/products/kabel.png"
        assert p["images"] == [
            "https://cdn.example.com/products/kabel.png",
            "https://cdn.example.com/already.png",
            "https://cdn.example.com/promo/banner3.jpeg",
        ]
        assert brand_out(B(), Req())["logo"] == "https://cdn.example.com/brand/asus.png"
        assert promo_out(Promo(), Req())["banner_url"] == "https://cdn.example.com/promo/banner3.jpeg"
        assert kategori_out(K(), Req())["gambar_url"] == "https://cdn.example.com/kategori/kabel.png"
        assert cabang_out(Cabang(), Req())["foto_url"] == "https://cdn.example.com/cabang/cabang.jpg"
    finally:
        get_settings.cache_clear()


def test_abs_storage_url_rewrites_legacy_r2_dev_to_worker_when_configured(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@ep-neon/db?sslmode=require")
    monkeypatch.setenv("SECRET_KEY", "a-very-long-random-secret-key-123456")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://fe.example.com")
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://account-id.r2.cloudflarestorage.com")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "dummy-access")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "dummy-secret")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-staging")
    monkeypatch.setenv("S3_REGION", "auto")
    monkeypatch.setenv("S3_PUBLIC_BASE_URL", "https://bizponsel-images.elokfaiqoh885.workers.dev")
    get_settings.cache_clear()
    try:
        assert abs_storage_url(Req(), "https://pub-f905ee610b9f4d16b0ace0262bd1d468.r2.dev/brand/asus.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/brand/asus.png"
        assert abs_storage_url(Req(), "https://pub-f905ee610b9f4d16b0ace0262bd1d468.r2.dev/products/kabel.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/products/kabel.png"
        assert abs_storage_url(Req(), "https://pub-f905ee610b9f4d16b0ace0262bd1d468.r2.dev/promo/banner1.jpeg") == "https://bizponsel-images.elokfaiqoh885.workers.dev/promo/banner1.jpeg"
        assert abs_storage_url(Req(), "https://bizponsel-images.elokfaiqoh885.workers.dev/brand/asus.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/brand/asus.png"
        assert abs_storage_url(Req(), "https://cdn.example.com/not-r2.png") == "https://cdn.example.com/not-r2.png"
    finally:
        get_settings.cache_clear()


def test_abs_storage_url_worker_handles_storage_prefix_and_legacy_shapes(monkeypatch):
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@ep-neon/db?sslmode=require")
    monkeypatch.setenv("SECRET_KEY", "a-very-long-random-secret-key-123456")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://fe.example.com")
    monkeypatch.setenv("STORAGE_PROVIDER", "r2")
    monkeypatch.setenv("S3_ENDPOINT_URL", "https://account-id.r2.cloudflarestorage.com")
    monkeypatch.setenv("S3_ACCESS_KEY_ID", "dummy-access")
    monkeypatch.setenv("S3_SECRET_ACCESS_KEY", "dummy-secret")
    monkeypatch.setenv("S3_BUCKET", "bizponsel-staging")
    monkeypatch.setenv("S3_REGION", "auto")
    monkeypatch.setenv("S3_PUBLIC_BASE_URL", "https://bizponsel-images.elokfaiqoh885.workers.dev")
    get_settings.cache_clear()
    try:
        assert abs_storage_url(Req(), "brand/asus.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/brand/asus.png"
        assert abs_storage_url(Req(), "/storage/brand/asus.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/brand/asus.png"
        assert abs_storage_url(Req(), "storage/products/kabel.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/products/kabel.png"
        assert abs_storage_url(Req(), "http://localhost:8000/storage/promo/banner1.jpeg") == "https://bizponsel-images.elokfaiqoh885.workers.dev/promo/banner1.jpeg"
        assert abs_storage_url(Req(), "https://account-id.r2.cloudflarestorage.com/bizponsel-staging/brand/asus.png") == "https://bizponsel-images.elokfaiqoh885.workers.dev/brand/asus.png"
        assert abs_storage_url(Req(), "/fallback-category.jpg") == "/fallback-category.jpg"
    finally:
        get_settings.cache_clear()

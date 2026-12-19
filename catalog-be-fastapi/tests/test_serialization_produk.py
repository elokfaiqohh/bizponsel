from app.services.serialization import produk_out


class Req:
    base_url = "https://api.example.com/"


class K:
    id = 1
    nama = "Router"
    slug = "router"
    gambar = None
    dibuat_pada = None
    diperbarui_pada = None
    produks = []


class B:
    id = 2
    nama = "Xiaomi"
    logo = None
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
    nama = "Xiaomi AX3000 Mesh"
    slug = "xiaomi-ax3000-mesh"
    deskripsi = "desc"
    deskripsi_detail = "detail"
    harga = 1000
    stok = 3
    rating = 4.8
    adalah_promo = False
    gambar = "products/a.jpg"
    gambar_utama = "products/a.jpg"
    colors = []
    color_labels = []
    images = []
    specs = []
    reviews = 0
    dibuat_pada = None
    diperbarui_pada = None
    kategori = K()
    brand = B()
    spesifikasi_items = []
    gambar_items = [G(10, 5, "products/a.jpg")]
    promos = []


def test_produk_out_gambar_is_always_array_relation_case():
    out = produk_out(P(), Req())
    assert isinstance(out["gambar"], list)
    assert out["gambar"][0]["url_gambar"].endswith("/storage/products/a.jpg")
    assert out["gambar_utama"].endswith("/storage/products/a.jpg")


def test_produk_out_gambar_scalar_fallback_becomes_array():
    class P2(P):
        gambar_items = []
        gambar = "products/only.jpg"
        images = ["products/only.jpg"]
    out = produk_out(P2(), Req())
    assert isinstance(out["gambar"], list)
    assert len(out["gambar"]) == 1
    assert out["gambar"][0]["url_gambar"].endswith("/storage/products/only.jpg")
    assert out["gambar"][0]["produk_id"] == 5


def test_produk_out_gambar_empty_when_no_images():
    class P3(P):
        gambar_items = []
        gambar = None
        images = []
    out = produk_out(P3(), Req())
    assert out["gambar"] == []
    assert out["gambar_utama"] is None

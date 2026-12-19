from app.models.brand import Brand
from app.models.kategori import Kategori
from app.models.produk import Produk


def _seed(db_session):
    kat = Kategori(nama="Smartphone", slug="smartphone", gambar=None)
    brand = Brand(nama="Samsung", logo=None)
    db_session.add_all([kat, brand])
    db_session.commit()
    db_session.refresh(kat)
    db_session.refresh(brand)
    p = Produk(
        kategori_id=kat.id,
        brand_id=brand.id,
        nama="Galaxy A55",
        slug="galaxy-a55",
        deskripsi="desc",
        harga=5000000,
        stok=5,
        rating=4.5,
        adalah_promo=False,
        gambar=None,
        images=[],
        colors=[],
        color_labels=[],
        specs=[],
        reviews=0,
    )
    db_session.add(p)
    db_session.commit()


def test_produk_ignores_undefined_string_query_params(client, db_session):
    _seed(db_session)
    res = client.get(
        "/api/produk",
        params={
            "page": 1,
            "per_page": 12,
            "search": "undefined",
            "sort": "latest",
            "kategori": "undefined",
            "brand": "undefined",
            "max_price": "undefined",
            "adalah_promo": "undefined",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"]["total"] == 1
    assert body["data"]["data"][0]["slug"] == "galaxy-a55"


def test_produk_accepts_real_filters_and_rejects_invalid_boolean(client, db_session):
    _seed(db_session)
    ok = client.get("/api/produk", params={"kategori": "smartphone", "brand": "Samsung", "sort": "price_asc", "adalah_promo": "false", "max_price": "6000000"})
    assert ok.status_code == 200
    assert ok.json()["data"]["total"] == 1

    bad = client.get("/api/produk", params={"adalah_promo": "maybe"})
    assert bad.status_code == 422

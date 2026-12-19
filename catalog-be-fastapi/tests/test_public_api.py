from datetime import date
from app.models.brand import Brand
from app.models.cabang import Cabang
from app.models.kategori import Kategori
from app.models.produk import Produk
from app.models.promo import Promo
from app.models.promo_produk import PromoProduk
from app.models.settings import Setting
from app.models.spesifikasi_produk import SpesifikasiProduk
from app.models.gambar_produk import GambarProduk


def seed(db):
    kat = Kategori(nama="Smartphone", slug="smartphone", gambar="kategori/hp.png")
    brand = Brand(nama="Samsung", logo="brand/samsung.png")
    db.add_all([kat, brand])
    db.commit(); db.refresh(kat); db.refresh(brand)

    p1 = Produk(kategori_id=kat.id, brand_id=brand.id, nama="Galaxy S24", slug="galaxy-s24", deskripsi="hp", harga=10000000, stok=5, rating=4.8, adalah_promo=True, gambar="products/s24.jpg")
    p2 = Produk(kategori_id=kat.id, brand_id=brand.id, nama="Galaxy A15", slug="galaxy-a15", deskripsi="hp murah", harga=3000000, stok=10, rating=4.2, adalah_promo=False, gambar="products/a15.jpg")
    db.add_all([p1,p2]); db.commit(); db.refresh(p1); db.refresh(p2)

    db.add(SpesifikasiProduk(produk_id=p1.id, atribut="RAM", detail="8GB"))
    db.add(GambarProduk(produk_id=p1.id, url_gambar="products/s24-1.jpg"))
    promo = Promo(nama="Promo Lebaran", deskripsi="diskon", tanggal_mulai=date(2026,1,1), tanggal_selesai=date(2026,12,31), banner="promo/1.jpg", status="aktif")
    db.add(promo); db.commit(); db.refresh(promo)
    db.add(PromoProduk(produk_id=p1.id, promo_id=promo.id))
    db.add(Cabang(kode="JKT", nama="Cabang Jakarta", kota="Jakarta", alamat="Jl A", telepon="0812", jam_buka="08:00", jam_tutup="17:00"))
    db.add(Setting(profile={"nama":"Toko"}, kontak={"email":"a@b.com"}, jam_operasional={"senin":"08:00-17:00"}, social_media=[{"ig":"x"}]))
    db.commit()
    return {"kat":kat,"brand":brand,"p1":p1,"p2":p2,"promo":promo}


def test_produk_list(client, db_session):
    seed(db_session)
    res = client.get("/api/produk")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert "data" in body["data"]
    assert body["data"]["total"] == 2
    item = body["data"]["data"][0]
    assert "nama" in item and "harga" in item and "slug" in item
    assert "kategori" in item and "brand" in item


def test_produk_filter_search_pagination(client, db_session):
    seed(db_session)
    res = client.get("/api/produk?search=Galaxy S24&per_page=1&page=1")
    assert res.status_code == 200
    body = res.json()
    assert body["data"]["total"] == 1
    assert body["data"]["data"][0]["slug"] == "galaxy-s24"
    # filter by brand
    res2 = client.get("/api/produk?brand=Samsung&min_price=5000000&max_price=15000000")
    assert res2.json()["data"]["total"] == 1
    # sort
    res3 = client.get("/api/produk?sort=termurah")
    assert res3.json()["data"]["data"][0]["slug"] == "galaxy-a15"


def test_produk_detail_by_slug(client, db_session):
    s = seed(db_session)
    res = client.get(f"/api/produk/{s['p1'].slug}")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"]["slug"] == "galaxy-s24"
    assert body["data"]["kategori"]["nama"] == "Smartphone"
    assert isinstance(body["data"]["spesifikasi"], list)


def test_produk_not_found(client):
    res = client.get("/api/produk/tidak-ada")
    assert res.status_code == 404
    assert res.json()["status"] is False


def test_kategori_and_brand(client, db_session):
    seed(db_session)
    k = client.get("/api/kategori")
    assert k.status_code == 200
    assert k.json()["status"] is True
    assert k.json()["data"][0]["nama"] == "Smartphone"
    b = client.get("/api/brands")
    assert b.status_code == 200
    assert isinstance(b.json(), list)
    assert b.json()[0]["nama"] == "Samsung"
    b2 = client.get("/api/brand")
    assert b2.status_code == 200
    assert b2.json()["status"] is True


def test_promo_and_detail(client, db_session):
    s = seed(db_session)
    res = client.get("/api/promos")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] is True
    assert body["data"][0]["nama"] == "Promo Lebaran"
    detail = client.get(f"/api/promo/{s['promo'].id}")
    assert detail.status_code == 200
    d = detail.json()["data"]
    assert d["nama"] == "Promo Lebaran"
    assert isinstance(d["produk"], list)
    assert d["produk"][0]["slug"] == "galaxy-s24"


def test_cabang_and_settings(client, db_session):
    seed(db_session)
    c = client.get("/api/cabang")
    assert c.status_code == 200
    assert c.json()["data"][0]["nama"] == "Cabang Jakarta"
    s = client.get("/api/settings")
    assert s.status_code == 200
    body = s.json()
    # Laravel returned settings object directly
    assert body["profile"]["nama"] == "Toko"
    assert "kontak" in body

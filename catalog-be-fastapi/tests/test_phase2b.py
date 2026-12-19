from datetime import date
from io import BytesIO

from app.core.security import hash_password
from app.models.brand import Brand
from app.models.cabang import Cabang
from app.models.kategori import Kategori
from app.models.produk import Produk
from app.models.user import User


def mk_user(db, email, peran="user", password="password123"):
    u = User(nama=email.split("@")[0], email=email, password=hash_password(password), peran=peran, is_active=True)
    db.add(u); db.commit(); db.refresh(u)
    return u


def login(client, email, password="password123"):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["data"]["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def seed_base(db):
    kat = Kategori(nama="HP", slug="hp")
    brand = Brand(nama="Samsung", logo="brand/s.png")
    db.add_all([kat, brand]); db.commit(); db.refresh(kat); db.refresh(brand)
    prod = Produk(kategori_id=kat.id, brand_id=brand.id, nama="S24", slug="s24", harga=1000, stok=5, rating=4.5)
    db.add(prod); db.commit(); db.refresh(prod)
    cab = Cabang(kode="C1", nama="Cabang 1", kota="Jakarta", alamat="Jl 1")
    db.add(cab); db.commit(); db.refresh(cab)
    return kat, brand, prod, cab


def test_rbac_user_cannot_access_admin_crud(client, db_session):
    mk_user(db_session, "u@ex.com", "user")
    token = login(client, "u@ex.com")
    res = client.post("/api/kategori", json={"nama": "X"}, headers=auth(token))
    assert res.status_code == 403
    res = client.post("/api/brand", json={"nama": "X"}, headers=auth(token))
    assert res.status_code == 403


def test_admin_can_crud_kategori_brand(client, db_session):
    mk_user(db_session, "admin@ex.com", "admin")
    token = login(client, "admin@ex.com")
    # kategori
    r = client.post("/api/kategori", json={"nama": "Laptop", "slug":"laptop"}, headers=auth(token))
    assert r.status_code == 201
    kid = r.json()["data"]["id"]
    r = client.put(f"/api/kategori/{kid}", json={"nama":"Laptop Pro"}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["data"]["nama"] == "Laptop Pro"
    # brand
    r = client.post("/api/brand", json={"nama":"Asus"}, headers=auth(token))
    assert r.status_code == 201
    bid = r.json()["data"]["id"]
    r = client.put(f"/api/brand/{bid}", json={"nama":"Asus ROG"}, headers=auth(token))
    assert r.status_code == 200
    r = client.delete(f"/api/brand/{bid}", headers=auth(token))
    assert r.status_code == 200


def test_produk_crud_and_validation(client, db_session):
    kat, brand, prod, cab = seed_base(db_session)
    mk_user(db_session, "admin@ex.com", "admin")
    token = login(client, "admin@ex.com")
    # create
    r = client.post("/api/produk", json={
        "kategori_id": kat.id, "brand_id": brand.id, "nama":"Produk Baru",
        "harga":5000, "stok":3, "deskripsi":"d", "spesifikasi":[{"atribut":"RAM","detail":"8GB"}],
        "gambar":["products/a.jpg"]
    }, headers=auth(token))
    assert r.status_code == 201
    body = r.json()["data"]
    assert body["slug"] == "produk-baru"
    assert body["kategori"]["id"] == kat.id
    assert len(body["spesifikasi"]) == 1
    # update
    r = client.put(f"/api/produk/{body['slug']}", json={"nama":"Produk Edit","harga":7000}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["data"]["harga"] == 7000
    # delete
    r = client.delete(f"/api/produk/{r.json()['data']['slug']}", headers=auth(token))
    assert r.status_code == 200
    # invalid fk
    r = client.post("/api/produk", json={"kategori_id":9999,"nama":"X","harga":1,"stok":1}, headers=auth(token))
    assert r.status_code == 422


def test_promo_crud_dynamic_status(client, db_session):
    kat, brand, prod, cab = seed_base(db_session)
    mk_user(db_session, "admin@ex.com", "admin")
    token = login(client, "admin@ex.com")
    # active promo
    r = client.post("/api/promo", json={
        "nama":"Promo Aktif","deskripsi":"d","tanggal_mulai":"2020-01-01","tanggal_selesai":"2099-12-31",
        "produk_ids":[prod.id]
    }, headers=auth(token))
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["status"] == "aktif"
    assert len(data["produk"]) == 1
    pid = data["id"]
    # expired
    r = client.put(f"/api/promo/{pid}", json={"tanggal_mulai":"2020-01-01","tanggal_selesai":"2020-01-02"}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "berakhir"
    r = client.delete(f"/api/promo/{pid}", headers=auth(token))
    assert r.status_code == 200


def test_cabang_aktivitas_crud(client, db_session):
    kat, brand, prod, cab = seed_base(db_session)
    mk_user(db_session, "admin@ex.com", "admin")
    token = login(client, "admin@ex.com")
    r = client.post("/api/cabang", json={"kode":"C2","nama":"Cabang 2","kota":"Bandung","alamat":"Jl 2"}, headers=auth(token))
    assert r.status_code == 201
    cid = r.json()["data"]["id"]
    r = client.post("/api/aktivitas", json={"judul":"A1","deskripsi":"d","cabang_id":cid}, headers=auth(token))
    assert r.status_code == 201
    aid = r.json()["data"]["id"]
    r = client.put(f"/api/aktivitas/{aid}", json={"judul":"A2"}, headers=auth(token))
    assert r.status_code == 200
    r = client.delete(f"/api/aktivitas/{aid}", headers=auth(token))
    assert r.status_code == 200
    r = client.delete(f"/api/cabang/{cid}", headers=auth(token))
    assert r.status_code == 200


def test_favorites_user_scoped_and_no_duplicate(client, db_session):
    kat, brand, prod, cab = seed_base(db_session)
    mk_user(db_session, "u1@ex.com", "user")
    mk_user(db_session, "u2@ex.com", "user")
    t1 = login(client, "u1@ex.com")
    t2 = login(client, "u2@ex.com")
    r = client.post("/api/favorit", json={"produk_id": prod.id}, headers=auth(t1))
    assert r.status_code == 201
    # duplicate
    r = client.post("/api/favorit", json={"produk_id": prod.id}, headers=auth(t1))
    assert r.status_code == 200
    # list scoped
    r = client.get("/api/favorit", headers=auth(t1))
    assert len(r.json()["data"]) == 1
    r = client.get("/api/favorit", headers=auth(t2))
    assert len(r.json()["data"]) == 0
    # cannot delete other user's favorite by guessing id; endpoint is by produk_id scoped to self
    r = client.delete(f"/api/favorit/{prod.id}", headers=auth(t2))
    assert r.status_code == 404
    r = client.delete(f"/api/favorit/{prod.id}", headers=auth(t1))
    assert r.status_code == 200


def test_favorites_requires_auth(client, db_session):
    r = client.get("/api/favorit")
    assert r.status_code == 401


def test_kontak_public_and_admin_list(client, db_session):
    mk_user(db_session, "admin@ex.com", "admin")
    mk_user(db_session, "u@ex.com", "user")
    # public submit
    r = client.post("/api/kontak", json={"nama":"A","email":"a@b.com","telepon":"0812","pesan":"Halo"})
    assert r.status_code == 201
    # user cannot list
    ut = login(client, "u@ex.com")
    r = client.get("/api/kontak", headers=auth(ut))
    assert r.status_code == 403
    # admin can list
    at = login(client, "admin@ex.com")
    r = client.get("/api/kontak", headers=auth(at))
    assert r.status_code == 200
    assert len(r.json()["data"]) == 1


def test_settings_update_admin_only(client, db_session):
    mk_user(db_session, "admin@ex.com", "admin")
    mk_user(db_session, "u@ex.com", "user")
    ut = login(client, "u@ex.com")
    r = client.put("/api/settings", json={"profile":{"nama":"Toko"}}, headers=auth(ut))
    assert r.status_code == 403
    at = login(client, "admin@ex.com")
    r = client.put("/api/settings", json={"profile":{"nama":"Toko"}, "kontak":{"email":"x@y.com"}, "social_media":[{"ig":"a"}]}, headers=auth(at))
    assert r.status_code == 200
    assert r.json()["data"]["profile"]["nama"] == "Toko"


def test_upload_requires_admin_and_validates(client, db_session):
    mk_user(db_session, "admin@ex.com", "admin")
    mk_user(db_session, "u@ex.com", "user")
    ut = login(client, "u@ex.com")
    # user forbidden
    r = client.post("/api/upload", files={"images": ("a.png", BytesIO(b"fakepng"), "image/png")}, headers=auth(ut))
    assert r.status_code == 403
    # admin ok
    at = login(client, "admin@ex.com")
    r = client.post("/api/upload", files={"images": ("a.png", BytesIO(b"fakepng"), "image/png")}, headers=auth(at))
    assert r.status_code == 201
    assert r.json()["data"][0]["path"].endswith(".png")
    # bad extension
    r = client.post("/api/upload", files={"images": ("a.exe", BytesIO(b"bad"), "application/octet-stream")}, headers=auth(at))
    assert r.status_code == 422


def test_superadmin_user_management_and_self_protection(client, db_session):
    mk_user(db_session, "sa@ex.com", "superadmin")
    mk_user(db_session, "admin@ex.com", "admin")
    mk_user(db_session, "u@ex.com", "user")
    sat = login(client, "sa@ex.com")
    at = login(client, "admin@ex.com")
    ut = login(client, "u@ex.com")
    # admin cannot list users
    r = client.get("/api/admin/users", headers=auth(at))
    assert r.status_code == 403
    # superadmin can list
    r = client.get("/api/admin/users", headers=auth(sat))
    assert r.status_code == 200
    # superadmin create user
    r = client.post("/api/admin/users", json={"nama":"New","email":"new@ex.com","password":"password123","peran":"admin"}, headers=auth(sat))
    assert r.status_code == 201
    uid = r.json()["data"]["id"]
    # toggle
    r = client.post(f"/api/admin/users/{uid}/toggle-status", headers=auth(sat))
    assert r.status_code == 200
    # normal user cannot update other profile
    r = client.put(f"/api/users/{uid}", json={"nama":"Hack"}, headers=auth(ut))
    assert r.status_code == 403
    # normal user cannot escalate own role
    # get own id via /me
    me = client.get("/api/auth/me", headers=auth(ut)).json()["data"]
    r = client.put(f"/api/users/{me['id']}", json={"peran":"admin"}, headers=auth(ut))
    assert r.status_code == 403

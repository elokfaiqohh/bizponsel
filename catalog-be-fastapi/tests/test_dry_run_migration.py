import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "dry_run_laravel_migration.py"
spec = importlib.util.spec_from_file_location("dry_run_laravel_migration", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def _mk_sqlite():
    eng = create_engine("sqlite+pysqlite:///:memory:", future=True)
    with eng.begin() as conn:
        conn.execute(text("CREATE TABLE kategori (id INTEGER PRIMARY KEY, nama TEXT NOT NULL, slug TEXT, gambar TEXT, dibuat_pada TEXT, diperbarui_pada TEXT)"))
        conn.execute(text("CREATE TABLE brands (id INTEGER PRIMARY KEY, nama TEXT NOT NULL UNIQUE, logo TEXT, created_at TEXT, updated_at TEXT)"))
        conn.execute(text("CREATE TABLE produk (id INTEGER PRIMARY KEY, kategori_id INTEGER NOT NULL, brand_id INTEGER, nama TEXT NOT NULL, slug TEXT NOT NULL UNIQUE, deskripsi TEXT, deskripsi_detail TEXT, harga INTEGER NOT NULL, stok INTEGER NOT NULL DEFAULT 0, rating REAL NOT NULL DEFAULT 0, adalah_promo INTEGER NOT NULL DEFAULT 0, gambar TEXT, colors TEXT, color_labels TEXT, images TEXT, specs TEXT, reviews INTEGER NOT NULL DEFAULT 0, dibuat_pada TEXT, diperbarui_pada TEXT)"))
        conn.execute(text("CREATE TABLE gambar_produk (id INTEGER PRIMARY KEY, produk_id INTEGER NOT NULL, url_gambar TEXT NOT NULL)"))
        conn.execute(text("CREATE TABLE spesifikasi_produk (id INTEGER PRIMARY KEY, produk_id INTEGER NOT NULL, atribut TEXT NOT NULL, detail TEXT NOT NULL)"))
        conn.execute(text("CREATE TABLE promo (id INTEGER PRIMARY KEY, nama TEXT NOT NULL, deskripsi TEXT, tanggal_mulai TEXT NOT NULL, tanggal_selesai TEXT NOT NULL, banner TEXT, status TEXT NOT NULL, dibuat_pada TEXT, diperbarui_pada TEXT)"))
        conn.execute(text("CREATE TABLE promo_produk (id INTEGER PRIMARY KEY, produk_id INTEGER NOT NULL, promo_id INTEGER NOT NULL)"))
    return eng


def _seed_valid_source(src):
    with src.begin() as conn:
        conn.execute(text("INSERT INTO kategori(id,nama,slug,gambar,dibuat_pada,diperbarui_pada) VALUES (1,'Laptop','laptop','kategori/laptop.png',NULL,NULL)"))
        conn.execute(text("INSERT INTO brands(id,nama,logo,created_at,updated_at) VALUES (1,'Apple','brand/apple.png',NULL,NULL)"))
        conn.execute(text("INSERT INTO produk(id,kategori_id,brand_id,nama,slug,deskripsi,deskripsi_detail,harga,stok,rating,adalah_promo,gambar,colors,color_labels,images,specs,reviews,dibuat_pada,diperbarui_pada) VALUES (1,1,1,'P1','p1','d',NULL,1000,1,4.5,0,'products/a.png','[]','[]','[\"products/a.png\"]','[]',0,NULL,NULL)"))
        conn.execute(text("INSERT INTO gambar_produk(id,produk_id,url_gambar) VALUES (1,1,'storage/products/a.png')"))
        conn.execute(text("INSERT INTO spesifikasi_produk(id,produk_id,atribut,detail) VALUES (1,1,'RAM','8GB')"))
        conn.execute(text("INSERT INTO promo(id,nama,deskripsi,tanggal_mulai,tanggal_selesai,banner,status,dibuat_pada,diperbarui_pada) VALUES (1,'Promo',NULL,'2026-01-01','2026-12-31','promo/b1.jpg','aktif',NULL,NULL)"))
        conn.execute(text("INSERT INTO promo_produk(id,produk_id,promo_id) VALUES (1,1,1)"))


def test_mapping_has_seven_catalog_tables():
    assert mod.CATALOG_TABLES == ["kategori", "brands", "produk", "gambar_produk", "spesifikasi_produk", "promo", "promo_produk"]
    assert set(mod.TABLE_MAPPINGS.keys()) == set(mod.CATALOG_TABLES)


def test_normalize_json_accepts_string_and_native():
    assert mod.normalize_json('[1,2]') == ([1, 2], None)
    assert mod.normalize_json({"a": 1}) == ({"a": 1}, None)
    assert mod.normalize_json("not-json")[1].startswith("invalid_json")


def test_image_ref_classification():
    assert mod.is_valid_image_ref("https://cdn.example.com/a.png")[1] == "absolute_url"
    assert mod.is_valid_image_ref("storage/products/a.png")[1] == "storage_path"
    assert mod.is_valid_image_ref("products/a.png")[1] == "relative_path"
    assert mod.is_valid_image_ref("data:image/png;base64,abc")[1] == "data_uri"
    assert mod.is_valid_image_ref("")[1] == "empty"


def test_detects_fk_and_duplicates_and_json_issues():
    src = _mk_sqlite()
    tgt = _mk_sqlite()
    with src.begin() as conn:
        conn.execute(text("INSERT INTO kategori(id,nama,slug,gambar,dibuat_pada,diperbarui_pada) VALUES (1,'Laptop','laptop','kategori/laptop.png',NULL,NULL)"))
        conn.execute(text("INSERT INTO brands(id,nama,logo,created_at,updated_at) VALUES (1,'Apple','brand/apple.png',NULL,NULL)"))
        conn.execute(text("INSERT INTO produk(id,kategori_id,brand_id,nama,slug,deskripsi,deskripsi_detail,harga,stok,rating,adalah_promo,gambar,colors,color_labels,images,specs,reviews,dibuat_pada,diperbarui_pada) VALUES (1,1,1,'P1','p1','d',NULL,1000,1,4.5,0,'products/a.png','[]','[]','[\"products/a.png\"]','[]',0,NULL,NULL)"))
        conn.execute(text("INSERT INTO produk(id,kategori_id,brand_id,nama,slug,deskripsi,deskripsi_detail,harga,stok,rating,adalah_promo,gambar,colors,color_labels,images,specs,reviews,dibuat_pada,diperbarui_pada) VALUES (2,99,1,'P2','p2','d',NULL,1000,1,4.5,0,NULL,'not-json','[]','[\"https://x.test/a.png\"]','[]',0,NULL,NULL)"))
        conn.execute(text("INSERT INTO gambar_produk(id,produk_id,url_gambar) VALUES (1,1,'storage/products/a.png')"))
        conn.execute(text("INSERT INTO spesifikasi_produk(id,produk_id,atribut,detail) VALUES (1,1,'RAM','8GB')"))
        conn.execute(text("INSERT INTO promo(id,nama,deskripsi,tanggal_mulai,tanggal_selesai,banner,status,dibuat_pada,diperbarui_pada) VALUES (1,'Promo',NULL,'2026-01-01','2026-12-31','promo/b1.jpg','aktif',NULL,NULL)"))
        conn.execute(text("INSERT INTO promo_produk(id,produk_id,promo_id) VALUES (1,1,1)"))
        conn.execute(text("INSERT INTO promo_produk(id,produk_id,promo_id) VALUES (2,1,1)"))

    # bypass identity validation for sqlite unit tests by calling internal with expected values matching fake identity
    # use monkeypatch-like direct call by wrapping run_dry_run through engines only (no real DB network)
    with pytest.raises(mod.SafeAbort):
        # sqlite target will fail postgres identity validation path
        mod.run_dry_run(src, tgt, expected_target_dbname="x", expected_target_host="x", confirm_target_branch="bizponsel-staging")


def test_detects_fk_and_duplicates_with_mocked_target_identity(monkeypatch):
    src = _mk_sqlite()
    tgt = _mk_sqlite()
    with src.begin() as conn:
        conn.execute(text("INSERT INTO kategori(id,nama,slug,gambar,dibuat_pada,diperbarui_pada) VALUES (1,'Laptop','laptop','kategori/laptop.png',NULL,NULL)"))
        conn.execute(text("INSERT INTO brands(id,nama,logo,created_at,updated_at) VALUES (1,'Apple','brand/apple.png',NULL,NULL)"))
        conn.execute(text("INSERT INTO produk(id,kategori_id,brand_id,nama,slug,deskripsi,deskripsi_detail,harga,stok,rating,adalah_promo,gambar,colors,color_labels,images,specs,reviews,dibuat_pada,diperbarui_pada) VALUES (1,1,1,'P1','p1','d',NULL,1000,1,4.5,0,'products/a.png','[]','[]','[\"products/a.png\"]','[]',0,NULL,NULL)"))
        conn.execute(text("INSERT INTO produk(id,kategori_id,brand_id,nama,slug,deskripsi,deskripsi_detail,harga,stok,rating,adalah_promo,gambar,colors,color_labels,images,specs,reviews,dibuat_pada,diperbarui_pada) VALUES (2,99,1,'P2','p2','d',NULL,1000,1,4.5,0,NULL,'not-json','[]','[\"https://x.test/a.png\"]','[]',0,NULL,NULL)"))
        conn.execute(text("INSERT INTO gambar_produk(id,produk_id,url_gambar) VALUES (1,1,'storage/products/a.png')"))
        conn.execute(text("INSERT INTO spesifikasi_produk(id,produk_id,atribut,detail) VALUES (1,1,'RAM','8GB')"))
        conn.execute(text("INSERT INTO promo(id,nama,deskripsi,tanggal_mulai,tanggal_selesai,banner,status,dibuat_pada,diperbarui_pada) VALUES (1,'Promo',NULL,'2026-01-01','2026-12-31','promo/b1.jpg','aktif',NULL,NULL)"))
        conn.execute(text("INSERT INTO promo_produk(id,produk_id,promo_id) VALUES (1,1,1)"))
        conn.execute(text("INSERT INTO promo_produk(id,produk_id,promo_id) VALUES (2,1,1)"))

    monkeypatch.setattr(mod, "validate_target_identity", lambda *a, **k: {"dbname": "db", "host": "h", "port": "5432"})
    monkeypatch.setattr(mod, "_enforce_read_only_before_tx", lambda *a, **k: None)
    monkeypatch.setattr(mod, "_enforce_read_only_in_tx", lambda *a, **k: None)

    report = mod.run_dry_run(src, tgt, expected_target_dbname="db", expected_target_host="h", confirm_target_branch="bizponsel-staging")
    types = {(i["table"], i["type"]) for i in report["issues"]}
    assert ("produk", "fk_missing") in types
    assert any(t == ("produk", "invalid_json:JSONDecodeError") or (t[0] == "produk" and str(t[1]).startswith("invalid_json")) for t in types)
    assert ("promo_produk", "duplicate_unique") in types
    assert report["counts"]["produk"]["source"] == 2
    assert report["summary"]["total_issues"] >= 3
    # no raw values/ids in issues
    for issue in report["issues"]:
        assert "value" not in issue
        assert "id" not in issue
    assert report["safety"]["transactions_rolled_back"] is True
    assert report["safety"]["read_only_enforced"] is True


def test_dry_run_rolls_back_and_no_mutation(monkeypatch):
    src = _mk_sqlite()
    tgt = _mk_sqlite()
    with tgt.begin() as conn:
        conn.execute(text("INSERT INTO kategori(id,nama,slug,gambar,dibuat_pada,diperbarui_pada) VALUES (1,'X','x',NULL,NULL,NULL)"))
    before = None
    with tgt.connect() as conn:
        before = conn.execute(text("SELECT COUNT(*) FROM kategori")).scalar_one()

    monkeypatch.setattr(mod, "_is_postgres", lambda e: False)
    monkeypatch.setattr(mod, "_is_mysql", lambda e: True)
    monkeypatch.setattr(mod, "validate_target_identity", lambda *a, **k: {"dbname": "db", "host": "h", "port": "5432"})
    monkeypatch.setattr(mod, "_enforce_read_only_before_tx", lambda *a, **k: None)
    monkeypatch.setattr(mod, "_enforce_read_only_in_tx", lambda *a, **k: None)
    mod.run_dry_run(src, tgt, expected_target_dbname="db", expected_target_host="h", confirm_target_branch="bizponsel-staging")
    with tgt.connect() as conn:
        after = conn.execute(text("SELECT COUNT(*) FROM kategori")).scalar_one()
    assert before == after == 1


def test_main_rejects_non_mysql_source(monkeypatch, capsys):
    fake_source = type("E", (), {"dialect": type("D", (), {"name": "postgresql"})(), "dispose": lambda self: None, "url": None})()
    fake_target = type("E", (), {"dialect": type("D", (), {"name": "postgresql"})(), "dispose": lambda self: None, "url": None})()
    monkeypatch.setattr(mod, "connect_read_only", lambda url: fake_source if "src" in url else fake_target)
    rc = mod.main(["--source-url", "postgresql://user:secret@src/db", "--target-url", "postgresql://user:secret@tgt/db", "--confirm-target-branch", "bizponsel-staging", "--expected-target-dbname", "db", "--expected-target-host", "host"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "ABORT" in err
    assert "secret" not in err
    assert "user:secret" not in err


def test_main_rejects_non_postgres_target(monkeypatch, capsys):
    fake_source = type("E", (), {"dialect": type("D", (), {"name": "mysql"})(), "dispose": lambda self: None, "url": None})()
    fake_target = type("E", (), {"dialect": type("D", (), {"name": "mysql"})(), "dispose": lambda self: None, "url": None})()
    monkeypatch.setattr(mod, "connect_read_only", lambda url: fake_source if "src" in url else fake_target)
    rc = mod.main(["--source-url", "mysql://user:secret@src/db", "--target-url", "mysql://user:secret@tgt/db", "--confirm-target-branch", "bizponsel-staging", "--expected-target-dbname", "db", "--expected-target-host", "host"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "dialect" in err.lower()
    assert "secret" not in err


def test_main_rejects_missing_expected_identity(capsys):
    rc = mod.main(["--source-url", "mysql://user:pw@src/db", "--target-url", "postgresql://user:pw@tgt/db", "--confirm-target-branch", "bizponsel-staging"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "expected-target-dbname" in err
    assert "pw" not in err


def test_main_rejects_same_source_target(capsys):
    rc = mod.main(["--source-url", "mysql://user:pw@same/db", "--target-url", "mysql://user:pw@same/db", "--confirm-target-branch", "bizponsel-staging", "--expected-target-dbname", "db", "--expected-target-host", "host"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "different" in err.lower()
    assert "pw" not in err


def test_run_dry_run_handles_autobegin_before_begin(monkeypatch):
    """Simulate SQLAlchemy autobegin on execute() to prevent regression of begin() conflict."""
    class FakeResult:
        def mappings(self):
            return self
        def all(self):
            return []
        def one(self):
            return {"dbname": "db", "dbuser": "u", "server_addr": "10.0.0.1", "server_port": 5432}
        def scalar_one(self):
            return 0

    class FakeTx:
        def __init__(self, conn):
            self.conn = conn
        def rollback(self):
            self.conn._in_tx = False
        def commit(self):
            self.conn._in_tx = False

    class FakeConn:
        def __init__(self, dialect_name):
            self._in_tx = False
            self.dialect_name = dialect_name
            self.begins = 0
            self.commits = 0
        def execute(self, stmt, *a, **k):
            self._in_tx = True  # autobegin
            sql = str(stmt)
            if "information_schema.tables" in sql or "sqlite_master" in sql:
                return FakeResult()
            if "current_database()" in sql:
                return FakeResult()
            return FakeResult()
        def in_transaction(self):
            return self._in_tx
        def commit(self):
            self.commits += 1
            self._in_tx = False
        def rollback(self):
            self._in_tx = False
        def begin(self):
            if self._in_tx:
                raise Exception("InvalidRequestError: This connection has already initialized a SQLAlchemy Transaction() object via begin() or autobegin; can't call begin() here unless rollback() or commit() is called first.")
            self._in_tx = True
            self.begins += 1
            return FakeTx(self)
        def __enter__(self): return self
        def __exit__(self, *a): return False

    class FakeEngine:
        def __init__(self, dialect_name):
            self.dialect = type("D", (), {"name": dialect_name})()
            self.url = type("U", (), {"host": "expected.host", "database": "db"})()
            self._conn = FakeConn(dialect_name)
        def connect(self):
            return self._conn
        def dispose(self):
            return None

    src = FakeEngine("mysql")
    tgt = FakeEngine("postgresql")

    report = mod.run_dry_run(src, tgt, expected_target_dbname="db", expected_target_host="expected.host", confirm_target_branch="bizponsel-staging")
    assert report["safety"]["transactions_rolled_back"] is True
    assert report["safety"]["read_only_enforced"] is True
    assert src._conn.begins == 1
    assert tgt._conn.begins == 1
    # MySQL pre-tx must have committed autobegin once before explicit begin
    assert src._conn.commits >= 1


def test_sanitize_error_redacts_credentials():
    msg = mod.sanitize_error(Exception("psycopg://user:secret@host/db failed password=abc"))
    assert "secret" not in msg
    assert "user:secret" not in msg
    assert "password=abc" not in msg
    assert "<redacted>" in msg or "redacted" in msg.lower()
import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "dry_run_laravel_migration.py"
spec = importlib.util.spec_from_file_location("dry_run_laravel_migration", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def test_validate_target_identity_rejects_dbname_mismatch(monkeypatch):
    class FakeConn:
        def execute(self, *a, **k):
            class R:
                def mappings(self): return self
                def one(self): return {"dbname": "otherdb", "dbuser": "u", "server_addr": "10.0.0.1", "server_port": 5432}
            return R()
    eng = type("E", (), {"dialect": type("D", (), {"name": "postgresql"})(), "url": type("U", (), {"host": "db.example.neon.tech", "database": "otherdb"})()})()
    with pytest.raises(mod.SafeAbort):
        mod.validate_target_identity(FakeConn(), eng, expected_dbname="bizponsel", expected_host="db.example.neon.tech")


def test_validate_target_identity_rejects_host_mismatch(monkeypatch):
    class FakeConn:
        def execute(self, *a, **k):
            class R:
                def mappings(self): return self
                def one(self): return {"dbname": "bizponsel", "dbuser": "u", "server_addr": "10.0.0.2", "server_port": 5432}
            return R()
    eng = type("E", (), {"dialect": type("D", (), {"name": "postgresql"})(), "url": type("U", (), {"host": "wrong.host", "database": "bizponsel"})()})()
    with pytest.raises(mod.SafeAbort):
        mod.validate_target_identity(FakeConn(), eng, expected_dbname="bizponsel", expected_host="expected.neon.tech")


def test_validate_target_identity_accepts_expected_host():
    class FakeConn:
        def execute(self, *a, **k):
            class R:
                def mappings(self): return self
                def one(self): return {"dbname": "bizponsel", "dbuser": "u", "server_addr": "203.0.113.10", "server_port": 5432}
            return R()
    eng = type("E", (), {"dialect": type("D", (), {"name": "postgresql"})(), "url": type("U", (), {"host": "ep-example.neon.tech", "database": "bizponsel"})()})()
    ident = mod.validate_target_identity(FakeConn(), eng, expected_dbname="bizponsel", expected_host="ep-example.neon.tech")
    assert ident["dbname"] == "bizponsel"
    assert ident["host"] == "ep-example.neon.tech"


def test_read_only_enforcement_failure_aborts(monkeypatch):
    class FakeConn:
        def __init__(self):
            self._in_tx = False
            self.rolled_back = False
        def execute(self, *a, **k):
            self._in_tx = True  # simulate autobegin
            raise Exception("permission denied password=secret")
        def in_transaction(self):
            return self._in_tx
        def rollback(self):
            self.rolled_back = True
            self._in_tx = False
        def commit(self):
            self._in_tx = False
    eng = type("E", (), {"dialect": type("D", (), {"name": "mysql"})()})()
    conn = FakeConn()
    with pytest.raises(mod.SafeAbort) as e:
        mod._enforce_read_only_before_tx(conn, eng)
    assert "secret" not in str(e.value)
    assert conn.rolled_back is True
    assert conn.in_transaction() is False


def test_mysql_pre_tx_clears_autobegin_before_begin():
    class FakeConn:
        def __init__(self):
            self._in_tx = False
            self.statements = []
            self.commits = 0
            self.begins = 0
        def execute(self, stmt, *a, **k):
            self.statements.append(str(stmt))
            self._in_tx = True  # SQLAlchemy autobegin
            return None
        def in_transaction(self):
            return self._in_tx
        def commit(self):
            self.commits += 1
            self._in_tx = False
        def rollback(self):
            self._in_tx = False
        def begin(self):
            if self._in_tx:
                raise Exception("InvalidRequestError: This connection has already initialized a SQLAlchemy Transaction() object via begin() or autobegin")
            self._in_tx = True
            self.begins += 1
            return self
        def __enter__(self): return self
        def __exit__(self, *a): return False
    eng = type("E", (), {"dialect": type("D", (), {"name": "mysql"})()})()
    conn = FakeConn()
    mod._enforce_read_only_before_tx(conn, eng)
    assert conn.in_transaction() is False
    assert conn.commits == 1
    assert any("SET SESSION TRANSACTION READ ONLY" in s for s in conn.statements)
    # simulate the next step in run_dry_run
    conn.begin()
    assert conn.begins == 1
    assert conn.in_transaction() is True


def test_sanitize_error_hides_password_and_url():
    msg = mod.sanitize_error(Exception("could not connect postgresql://user:secret@host/db password=hunter2"))
    assert "secret" not in msg
    assert "hunter2" not in msg
    assert "user:secret" not in msg


def test_run_dry_run_requires_expected_identity_for_postgres():
    src = create_engine("sqlite+pysqlite:///:memory:", future=True)
    tgt = create_engine("sqlite+pysqlite:///:memory:", future=True)
    # sqlite target should be rejected by postgres identity check
    with pytest.raises(mod.SafeAbort):
        mod.run_dry_run(src, tgt, expected_target_dbname="db", expected_target_host="host", confirm_target_branch="bizponsel-staging")

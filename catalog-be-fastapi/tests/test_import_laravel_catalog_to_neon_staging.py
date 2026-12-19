import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "import_laravel_catalog_to_neon_staging.py"
spec = importlib.util.spec_from_file_location("import_laravel_catalog_to_neon_staging", SCRIPT)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


class FakeResult:
    def __init__(self, rows=None, scalar=0):
        self._rows = rows or []
        self._scalar = scalar
    def mappings(self):
        return self
    def all(self):
        return self._rows
    def fetchall(self):
        return [(r["table_name"],) for r in self._rows]
    def one(self):
        return self._rows[0]
    def scalar_one(self):
        return self._scalar


class FakeTx:
    def __init__(self, conn):
        self.conn = conn
        self.committed = False
        self.rolled_back = False
    def commit(self):
        self.committed = True
        self.conn.commits += 1
        self.conn._in_tx = False
    def rollback(self):
        self.rolled_back = True
        self.conn.rollbacks += 1
        self.conn._in_tx = False


class FakeConn:
    def __init__(self, dialect_name, *, rows_by_table=None, counts=None, identity=None, table_names=None, fail_on_insert_table=None):
        self.dialect_name = dialect_name
        self.rows_by_table = rows_by_table or {}
        self.counts = counts or {}
        self.identity = identity or {"dbname": "neondb", "dbuser": "u", "server_addr": "203.0.113.10", "server_port": 5432}
        self.table_names = table_names or mod.TABLE_ORDER.copy()
        self.fail_on_insert_table = fail_on_insert_table
        self._in_tx = False
        self.statements = []
        self.inserts = []
        self.commits = 0
        self.rollbacks = 0
        self.begins = 0
    def execute(self, stmt, params=None):
        sql = str(stmt)
        self.statements.append(sql)
        self._in_tx = True
        if "SET SESSION TRANSACTION READ ONLY" in sql:
            return FakeResult()
        if "current_database()" in sql:
            return FakeResult(rows=[self.identity])
        if "information_schema.tables" in sql:
            return FakeResult(rows=[{"table_name": t} for t in self.table_names])
        if sql.startswith("SELECT COUNT(*) AS c FROM "):
            table = sql.split("FROM ")[1].split()[0]
            return FakeResult(scalar=self.counts.get(table, 0))
        if sql.startswith("SELECT ") and " FROM " in sql and "ORDER BY id" in sql:
            table = sql.split(" FROM ")[1].split()[0]
            return FakeResult(rows=self.rows_by_table.get(table, []))
        if sql.startswith("INSERT INTO "):
            table = sql.split("INSERT INTO ")[1].split()[0]
            if self.fail_on_insert_table == table:
                raise RuntimeError("insert failed password=secret")
            payload = params or []
            self.inserts.append((table, len(payload)))
            return FakeResult()
        if "setval" in sql:
            return FakeResult()
        return FakeResult()
    def in_transaction(self):
        return self._in_tx
    def commit(self):
        self.commits += 1
        self._in_tx = False
    def rollback(self):
        self.rollbacks += 1
        self._in_tx = False
    def begin(self):
        if self._in_tx:
            raise Exception("autobegin conflict")
        self._in_tx = True
        self.begins += 1
        return FakeTx(self)
    def __enter__(self):
        return self
    def __exit__(self, *a):
        return False


class FakeEngine:
    def __init__(self, dialect_name, conn):
        self.dialect = type("D", (), {"name": dialect_name})()
        self.url = type("U", (), {"host": "ep-example.neon.tech", "database": "neondb"})()
        self._conn = conn
        self.disposed = False
    def connect(self):
        return self._conn
    def dispose(self):
        self.disposed = True


def _sample_rows():
    return {
        "kategori": [{"id": 1, "nama": "HP", "slug": "hp", "gambar": None, "dibuat_pada": None, "diperbarui_pada": None}],
        "brands": [{"id": 1, "nama": "Apple", "logo": None, "created_at": None, "updated_at": None}],
        "promo": [{"id": 1, "nama": "Promo", "deskripsi": None, "tanggal_mulai": "2026-01-01", "tanggal_selesai": "2026-01-02", "banner": None, "status": "aktif", "dibuat_pada": None, "diperbarui_pada": None}],
        "produk": [{"id": 1, "kategori_id": 1, "brand_id": 1, "nama": "iPhone", "slug": "iphone", "deskripsi": None, "deskripsi_detail": None, "harga": 1000, "stok": 1, "rating": 4.5, "adalah_promo": 0, "gambar": None, "colors": "[]", "color_labels": "[]", "images": "[]", "specs": "[]", "reviews": 0, "dibuat_pada": None, "diperbarui_pada": None}],
        "gambar_produk": [{"id": 1, "produk_id": 1, "url_gambar": "products/a.png"}],
        "spesifikasi_produk": [{"id": 1, "produk_id": 1, "atribut": "RAM", "detail": "8GB"}],
        "promo_produk": [{"id": 1, "produk_id": 1, "promo_id": 1}],
    }


def test_preflight_ready_when_target_empty_and_valid():
    src = FakeEngine("mysql", FakeConn("mysql", rows_by_table=_sample_rows()))
    tgt = FakeEngine("postgresql", FakeConn("postgresql", counts={t: 0 for t in mod.TABLE_ORDER}))
    report = mod.preflight(src, tgt, expected_target_dbname="neondb", expected_target_host="ep-example.neon.tech", confirm_target_branch="bizponsel-staging")
    assert report["status"] == "ready"
    assert report["ready_for_import"] is True
    assert report["safety"]["source_read_only"] is True
    assert report["safety"]["target_identity_verified"] is True
    assert report["safety"]["target_empty"] is True
    assert report["issues"] == []


def test_preflight_blocks_when_target_not_empty():
    counts = {t: 0 for t in mod.TABLE_ORDER}
    counts["produk"] = 2
    src = FakeEngine("mysql", FakeConn("mysql", rows_by_table=_sample_rows()))
    tgt = FakeEngine("postgresql", FakeConn("postgresql", counts=counts))
    report = mod.preflight(src, tgt, expected_target_dbname="neondb", expected_target_host="ep-example.neon.tech", confirm_target_branch="bizponsel-staging")
    assert report["status"] == "blocked"
    assert any(i["type"] == "target_not_empty" for i in report["issues"])


def test_execute_import_rolls_back_on_insert_failure(monkeypatch):
    src = FakeEngine("mysql", FakeConn("mysql", rows_by_table=_sample_rows()))
    tconn = FakeConn("postgresql", counts={t: 0 for t in mod.TABLE_ORDER}, fail_on_insert_table="promo_produk")
    tgt = FakeEngine("postgresql", tconn)
    # preflight uses fresh connections; make preflight pass by using execute_import which calls preflight then real import.
    # For this test, patch preflight to ready result to isolate execute path.
    monkeypatch.setattr(mod, "preflight", lambda *a, **k: {"ready_for_import": True, "status": "ready"})
    monkeypatch.setattr(mod, "ensure_target_empty", lambda conn: {t: 0 for t in mod.TABLE_ORDER})
    monkeypatch.setattr(mod, "validate_target_identity", lambda *a, **k: {"dbname": "neondb", "host": "ep-example.neon.tech", "port": "5432"})
    with pytest.raises(RuntimeError):
        mod.execute_import(src, tgt, expected_target_dbname="neondb", expected_target_host="ep-example.neon.tech", confirm_target_branch="bizponsel-staging")
    assert tconn.rollbacks >= 1
    assert tconn.commits == 0  # target transaction must not commit


def test_main_rejects_execute_without_confirmation(capsys):
    rc = mod.main(["--source-url", "mysql://u:p@h/db", "--target-url", "postgresql://u:p@h/db2", "--confirm-target-branch", "bizponsel-staging", "--expected-target-dbname", "neondb", "--expected-target-host", "ep-example.neon.tech", "--execute"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "confirm-execute" in err
    assert "p@" not in err


def test_sanitize_error_redacts_credentials():
    msg = mod.sanitize_error(Exception("postgresql://user:secret@host/db password=hunter2"))
    assert "secret" not in msg
    assert "hunter2" not in msg


def test_normalize_value_json_valid_array_string():
    # Returns JSON-serialized string so SQLAlchemy text() binds are safe for PostgreSQL JSON columns.
    assert mod.normalize_value("produk", "images", '["a.png","b.png"]') == '["a.png","b.png"]'


def test_normalize_value_json_null_and_empty_string_become_none():
    assert mod.normalize_value("produk", "colors", None) is None
    assert mod.normalize_value("produk", "colors", "") is None
    assert mod.normalize_value("produk", "colors", "   ") is None


def test_normalize_value_json_invalid_raises_safe_context():
    with pytest.raises(ValueError) as e:
        mod.normalize_value("produk", "specs", "not-json")
    assert "invalid_json" in str(e.value)


def test_normalize_value_json_wrong_shape_raises():
    with pytest.raises(ValueError) as e:
        mod.normalize_value("produk", "images", '{"a":1}')
    assert "invalid_json_shape" in str(e.value)


def test_normalize_rows_reports_table_column_rowid_without_raw_value():
    rows = [{
        "id": 99, "kategori_id": 1, "brand_id": 1, "nama": "X", "slug": "x", "deskripsi": None,
        "deskripsi_detail": None, "harga": 1, "stok": 1, "rating": 1.0, "adalah_promo": False,
        "gambar": None, "colors": "[]", "color_labels": "[]", "images": "not-json-secret", "specs": "[]",
        "reviews": 0, "dibuat_pada": None, "diperbarui_pada": None,
    }]
    with pytest.raises(mod.SafeAbort) as e:
        mod.normalize_rows("produk", rows)
    msg = str(e.value)
    assert "table=produk" in msg
    assert "column=images" in msg
    assert "row_id=99" in msg
    assert "not-json-secret" not in msg


def test_preflight_blocks_on_invalid_json_with_safe_issue(monkeypatch):
    rows = _sample_rows()
    rows["produk"][0]["specs"] = "{broken"
    src = FakeEngine("mysql", FakeConn("mysql", rows_by_table=rows))
    tgt = FakeEngine("postgresql", FakeConn("postgresql", counts={t: 0 for t in mod.TABLE_ORDER}))
    with pytest.raises(mod.SafeAbort) as e:
        mod.preflight(src, tgt, expected_target_dbname="neondb", expected_target_host="ep-example.neon.tech", confirm_target_branch="bizponsel-staging")
    msg = str(e.value)
    assert "table=produk" in msg
    assert "column=specs" in msg
    assert "broken" not in msg


def test_execute_import_uses_normalized_json_values(monkeypatch):
    rows = _sample_rows()
    rows["produk"][0]["images"] = '["/storage/p.png"]'
    rows["produk"][0]["specs"] = '[]'
    src_conn = FakeConn("mysql", rows_by_table=rows)

    class CountingTargetConn(FakeConn):
        def execute(self, stmt, params=None):
            sql = str(stmt)
            if sql.startswith("INSERT INTO "):
                table = sql.split("INSERT INTO ")[1].split()[0]
                payload = params or []
                self.inserts.append((table, len(payload)))
                self.counts[table] = self.counts.get(table, 0) + len(payload)
                self._in_tx = True
                self.statements.append(sql)
                return FakeResult()
            return super().execute(stmt, params)

    tconn = CountingTargetConn("postgresql", counts={t: 0 for t in mod.TABLE_ORDER})
    src = FakeEngine("mysql", src_conn)
    tgt = FakeEngine("postgresql", tconn)
    res = mod.execute_import(src, tgt, expected_target_dbname="neondb", expected_target_host="ep-example.neon.tech", confirm_target_branch="bizponsel-staging")
    assert res["status"] == "imported"
    assert res["safety"]["committed"] is True
    produk_insert = [p for p in tconn.inserts if p[0] == "produk"][0]
    assert produk_insert[1] == 1

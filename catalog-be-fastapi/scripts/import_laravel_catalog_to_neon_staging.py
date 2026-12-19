"""SAFE, MANUAL import: Laravel MySQL catalog data -> Neon PostgreSQL (staging only).

Default mode is DRY-RUN (no writes). Real import requires explicit --execute AND
all safety confirmations. Intended for ONE approved staging import only.

Scope (fixed): kategori, brands, promo, produk, gambar_produk, spesifikasi_produk, promo_produk.
No other tables are read for insert and no other target tables are touched.

Safety guarantees:
- Source must be MySQL/MariaDB and is opened read-only (SESSION TRANSACTION READ ONLY).
- Target must be PostgreSQL and identity-verified (expected dbname + host + branch confirmation).
- Refuses if source/target URLs missing, same, or target identity mismatches.
- Refuses if target tables are not empty (no truncate/delete performed).
- Validates duplicate IDs/unique keys/FK references before insert.
- Preserves IDs and relations.
- Executes INSERTs only inside a single PostgreSQL transaction; any error => ROLLBACK.
- Resets PK sequences to MAX(id) after successful inserts (inside same transaction).
- Never prints DB URLs/credentials/raw row values.

Usage (dry-run / readiness check):
  python scripts/import_laravel_catalog_to_neon_staging.py \
    --source-url "$SOURCE_DATABASE_URL" \
    --target-url "$TARGET_DATABASE_URL" \
    --confirm-target-branch bizponsel-staging \
    --expected-target-dbname neondb \
    --expected-target-host <neon-host>

Real import (ONLY after explicit approval):
  ... same args ... --execute --confirm-execute IMPORT_CATALOG_TO_BIZPONSEL_STAGING
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import date, datetime
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

SENSITIVE_PATTERNS = [
    re.compile(r"(postgres(?:ql)?(?:\+psycopg)?://)([^@\s]+)@", re.IGNORECASE),
    re.compile(r"(mysql(?:\+pymysql)?://)([^@\s]+)@", re.IGNORECASE),
    re.compile(r"(mariadb(?:\+pymysql)?://)([^@\s]+)@", re.IGNORECASE),
    re.compile(r"password[=:][^\s&]+", re.IGNORECASE),
]

# Fixed dependency order for FK-safe inserts.
TABLE_ORDER = [
    "kategori",
    "brands",
    "promo",
    "produk",
    "gambar_produk",
    "spesifikasi_produk",
    "promo_produk",
]

TABLE_COLUMNS: dict[str, list[str]] = {
    "kategori": ["id", "nama", "slug", "gambar", "dibuat_pada", "diperbarui_pada"],
    "brands": ["id", "nama", "logo", "created_at", "updated_at"],
    "produk": [
        "id", "kategori_id", "brand_id", "nama", "slug", "deskripsi", "deskripsi_detail",
        "harga", "stok", "rating", "adalah_promo", "gambar", "colors", "color_labels",
        "images", "specs", "reviews", "dibuat_pada", "diperbarui_pada",
    ],
    "gambar_produk": ["id", "produk_id", "url_gambar"],
    "spesifikasi_produk": ["id", "produk_id", "atribut", "detail"],
    "promo": ["id", "nama", "deskripsi", "tanggal_mulai", "tanggal_selesai", "banner", "status", "dibuat_pada", "diperbarui_pada"],
    "promo_produk": ["id", "produk_id", "promo_id"],
}

UNIQUE_KEYS: dict[str, list[list[str]]] = {
    "kategori": [["id"], ["slug"]],
    "brands": [["id"], ["nama"]],
    "produk": [["id"], ["slug"]],
    "gambar_produk": [["id"]],
    "spesifikasi_produk": [["id"]],
    "promo": [["id"]],
    "promo_produk": [["id"], ["promo_id", "produk_id"]],
}

FK_RULES: dict[str, list[tuple[str, str, str]]] = {
    "produk": [("kategori_id", "kategori", "id"), ("brand_id", "brands", "id")],
    "gambar_produk": [("produk_id", "produk", "id")],
    "spesifikasi_produk": [("produk_id", "produk", "id")],
    "promo_produk": [("produk_id", "produk", "id"), ("promo_id", "promo", "id")],
}

JSON_COLUMNS = {
    "produk": {"colors", "color_labels", "images", "specs"},
}

# Expected JSON shape per column (for safe diagnostics/validation; no raw values logged).
JSON_COLUMN_SHAPES: dict[str, dict[str, str]] = {
    "produk": {
        "colors": "array",
        "color_labels": "array",
        "images": "array",
        "specs": "array",
    },
}

BOOL_COLUMNS = {"produk": {"adalah_promo"}}


class SafeAbort(RuntimeError):
    pass


def sanitize_error(err: Exception) -> str:
    msg = f"{type(err).__name__}"
    text_msg = str(err)
    for pat in SENSITIVE_PATTERNS:
        text_msg = pat.sub("<redacted>", text_msg)
    first = text_msg.splitlines()[0] if text_msg else ""
    if len(first) > 180:
        first = first[:180] + "..."
    if "@" in first and "://" in first:
        first = "<redacted-connection-error>"
    return f"{msg}: {first}" if first else msg


def _safe_host(value: str | None) -> str:
    v = (value or "").strip().lower()
    if not v:
        return ""
    v = v.split("/")[0].split("?")[0]
    if "@" in v:
        v = v.split("@")[-1]
    if ":" in v:
        v = v.split(":")[0]
    return v


def _is_postgres(engine: Engine) -> bool:
    return (engine.dialect.name or "").lower().startswith("postgres")


def _is_mysql(engine: Engine) -> bool:
    name = (engine.dialect.name or "").lower()
    return name in {"mysql", "mariadb"}


def connect_engine(url: str) -> Engine:
    return create_engine(url, pool_pre_ping=True, future=True)


def enforce_source_read_only(conn, engine: Engine) -> None:
    if not _is_mysql(engine):
        raise SafeAbort(f"Source harus MySQL/MariaDB. Dialect terdeteksi: {engine.dialect.name}")
    if conn.in_transaction():
        try:
            conn.rollback()
        except Exception:
            pass
    try:
        conn.execute(text("SET SESSION TRANSACTION READ ONLY"))
        if conn.in_transaction():
            conn.commit()  # close autobegin from SET SESSION
    except Exception as e:  # noqa: BLE001
        try:
            if conn.in_transaction():
                conn.rollback()
        except Exception:
            pass
        raise SafeAbort("Gagal mengaktifkan mode read-only source MySQL/MariaDB; abort. " + sanitize_error(e)) from None


def _get_target_identity(conn, engine: Engine) -> dict[str, str]:
    if not _is_postgres(engine):
        raise SafeAbort("Target harus PostgreSQL.")
    row = conn.execute(text(
        "SELECT current_database() AS dbname, current_user AS dbuser, "
        "CAST(inet_server_addr() AS text) AS server_addr, inet_server_port() AS server_port"
    )).mappings().one()
    cfg_host = _safe_host(str(getattr(engine.url, "host", "") or ""))
    cfg_db = str(getattr(engine.url, "database", "") or "")
    server_addr = _safe_host(str(row.get("server_addr") or ""))
    return {
        "dbname": str(row.get("dbname") or cfg_db or ""),
        "server_addr": server_addr,
        "config_host": cfg_host,
        "host": server_addr or cfg_host,
        "port": str(row.get("server_port") or ""),
    }


def validate_target_identity(conn, engine: Engine, *, expected_dbname: str, expected_host: str) -> dict[str, str]:
    ident = _get_target_identity(conn, engine)
    expected_host_norm = _safe_host(expected_host)
    actual_hosts = {h for h in [ident.get("server_addr", ""), ident.get("config_host", ""), ident.get("host", "")] if h}
    if not expected_dbname or not expected_host_norm:
        raise SafeAbort("Expected target dbname/host wajib diisi.")
    if ident["dbname"] != expected_dbname:
        raise SafeAbort("Identitas target tidak cocok (dbname). Abort.")
    if expected_host_norm not in actual_hosts:
        raise SafeAbort("Identitas target tidak cocok/tidak dapat diverifikasi (host). Abort.")
    return {"dbname": ident["dbname"], "host": expected_host_norm, "port": ident.get("port", "")}


def count_rows(conn, table: str) -> int:
    if table not in TABLE_ORDER:
        raise ValueError("table not allowed")
    return int(conn.execute(text(f"SELECT COUNT(*) AS c FROM {table}")).scalar_one())


def fetch_source_rows(conn, table: str) -> list[dict[str, Any]]:
    if table not in TABLE_ORDER:
        raise ValueError("table not allowed")
    cols = ", ".join(TABLE_COLUMNS[table])
    rows = conn.execute(text(f"SELECT {cols} FROM {table} ORDER BY id")).mappings().all()
    return [dict(r) for r in rows]


def normalize_value(table: str, col: str, value: Any) -> Any:
    if value is None:
        return None
    if col in JSON_COLUMNS.get(table, set()):
        parsed: Any = None
        if isinstance(value, (dict, list)):
            parsed = value
        elif isinstance(value, (bytes, bytearray)):
            try:
                decoded = value.decode("utf-8")
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"invalid_json_bytes:{type(e).__name__}") from None
            s = decoded.strip()
            if s == "":
                return None
            try:
                parsed = json.loads(s)
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"invalid_json:{type(e).__name__}") from None
        elif isinstance(value, str):
            s = value.strip()
            if s == "":
                # Empty string is invalid for PostgreSQL JSON/JSONB; treat as missing value.
                return None
            try:
                parsed = json.loads(s)
            except Exception as e:  # noqa: BLE001
                raise ValueError(f"invalid_json:{type(e).__name__}") from None
        else:
            raise ValueError(f"invalid_json_type:{type(value).__name__}")

        # Treat JSON literal null as SQL NULL for optional catalog metadata columns.
        if parsed is None:
            return None

        expected = JSON_COLUMN_SHAPES.get(table, {}).get(col)
        if expected == "array" and not isinstance(parsed, list):
            raise ValueError(f"invalid_json_shape:expected_array_got_{type(parsed).__name__}")
        if expected == "object" and not isinstance(parsed, dict):
            raise ValueError(f"invalid_json_shape:expected_object_got_{type(parsed).__name__}")

        # IMPORTANT: return JSON string for raw text() INSERT binds.
        # Passing Python dict/list to SQLAlchemy text() + psycopg can fail/adapt incorrectly.
        return json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))

    if col in BOOL_COLUMNS.get(table, set()):
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)) and value in (0, 1):
            return bool(int(value))
        if isinstance(value, str) and value.lower() in {"0", "1", "true", "false"}:
            return value.lower() in {"1", "true"}
        raise ValueError("invalid_bool")
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return value
    return value


def normalize_rows(table: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for idx, row in enumerate(rows, start=1):
        normalized = {}
        for col in TABLE_COLUMNS[table]:
            try:
                normalized[col] = normalize_value(table, col, row.get(col))
            except Exception as e:  # noqa: BLE001
                row_id = row.get("id")
                id_label = row_id if isinstance(row_id, int) else "?"
                # Do not include raw values; include table/column/id + safe reason only.
                raise SafeAbort(f"JSON/value normalization failed at table={table} column={col} row_id={id_label}: {sanitize_error(e)}") from None
        out.append(normalized)
    return out


def validate_rows(table: str, rows: list[dict[str, Any]], source_ids: dict[str, set[Any]]) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    # required/id checks
    for row in rows:
        if row.get("id") is None:
            issues.append({"table": table, "type": "missing_id"})
    # duplicates / unique keys
    for cols in UNIQUE_KEYS.get(table, []):
        seen: set[tuple] = set()
        for row in rows:
            key = tuple(row.get(c) for c in cols)
            if any(v is None for v in key):
                # nullable unique (e.g. kategori.slug) allows nulls; skip null-key uniqueness
                if cols == ["slug"] and key[0] is None:
                    continue
                if None in key:
                    continue
            if key in seen:
                issues.append({"table": table, "type": "duplicate_unique", "columns": cols})
            else:
                seen.add(key)
    # FK checks
    for row in rows:
        for col, ref_table, ref_col in FK_RULES.get(table, []):
            val = row.get(col)
            if val is None:
                continue
            if val not in source_ids.get(ref_table, set()):
                issues.append({"table": table, "type": "fk_missing", "column": col, "ref": f"{ref_table}.{ref_col}"})
    # required fields by schema (minimal)
    required = {
        "kategori": ["nama"],
        "brands": ["nama"],
        "produk": ["kategori_id", "nama", "slug", "harga", "stok", "rating", "adalah_promo", "reviews"],
        "gambar_produk": ["produk_id", "url_gambar"],
        "spesifikasi_produk": ["produk_id", "atribut", "detail"],
        "promo": ["nama", "tanggal_mulai", "tanggal_selesai", "status"],
        "promo_produk": ["produk_id", "promo_id"],
    }
    for row in rows:
        for col in required.get(table, []):
            v = row.get(col)
            if v is None or (isinstance(v, str) and v.strip() == ""):
                issues.append({"table": table, "type": "missing_required", "column": col})
    return issues


def build_insert_sql(table: str) -> str:
    cols = TABLE_COLUMNS[table]
    col_sql = ", ".join(cols)
    param_sql = ", ".join(f":{c}" for c in cols)
    return f"INSERT INTO {table} ({col_sql}) VALUES ({param_sql})"


def ensure_target_empty(conn) -> dict[str, int]:
    counts = {}
    for table in TABLE_ORDER:
        counts[table] = count_rows(conn, table)
    non_empty = {t: c for t, c in counts.items() if c > 0}
    if non_empty:
        raise SafeAbort("Target table tidak kosong; import dibatalkan (no truncate/delete otomatis). " + ", ".join(f"{k}={v}" for k, v in non_empty.items()))
    return counts


def sync_sequence(conn, table: str) -> None:
    # Safe parameterized setval; table/column names are whitelisted constants.
    sql = text(
        "SELECT setval(pg_get_serial_sequence(:t, 'id'), COALESCE((SELECT MAX(id) FROM " + table + "), 1), "
        "COALESCE((SELECT MAX(id) IS NOT NULL FROM " + table + "), false))"
    )
    conn.execute(sql, {"t": table})


def preflight(source_engine: Engine, target_engine: Engine, *, expected_target_dbname: str, expected_target_host: str, confirm_target_branch: str) -> dict[str, Any]:
    report: dict[str, Any] = {
        "mode": "dry-run",
        "scope_tables": list(TABLE_ORDER),
        "source_dialect": source_engine.dialect.name,
        "target_dialect": target_engine.dialect.name,
        "safety": {"mutations_performed": False, "source_read_only": False, "target_identity_verified": False, "target_empty": False},
        "counts": {},
        "issues": [],
    }
    with source_engine.connect() as sconn, target_engine.connect() as tconn:
        try:
            enforce_source_read_only(sconn, source_engine)
            report["safety"]["source_read_only"] = True
            # start read tx on source to keep consistent snapshot
            s_tx = sconn.begin()
            t_tx = tconn.begin()  # read-only checks only
            try:
                # target identity inside tx
                target_identity = validate_target_identity(tconn, target_engine, expected_dbname=expected_target_dbname, expected_host=expected_target_host)
                report["target_identity"] = target_identity
                report["safety"]["target_identity_verified"] = True

                # ensure target tables exist
                rows = tconn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'"))
                present = {r[0] for r in rows.fetchall()}
                missing = [t for t in TABLE_ORDER if t not in present]
                if missing:
                    raise SafeAbort("Tabel target belum lengkap: " + ",".join(missing))

                # source rows
                all_rows: dict[str, list[dict[str, Any]]] = {}
                for table in TABLE_ORDER:
                    raw = fetch_source_rows(sconn, table)
                    try:
                        normalized = normalize_rows(table, raw)
                    except Exception as e:  # noqa: BLE001
                        raise SafeAbort(f"Normalisasi gagal pada tabel {table}: {sanitize_error(e)}") from None
                    all_rows[table] = normalized

                source_ids = {t: {r.get("id") for r in rs if r.get("id") is not None} for t, rs in all_rows.items()}
                for table in TABLE_ORDER:
                    src_count = len(all_rows[table])
                    tgt_count = count_rows(tconn, table)
                    report["counts"][table] = {"source": src_count, "target": tgt_count}
                    for issue in validate_rows(table, all_rows[table], source_ids):
                        report["issues"].append(issue)

                target_counts = {t: report["counts"][t]["target"] for t in TABLE_ORDER}
                non_empty = {t: c for t, c in target_counts.items() if c > 0}
                report["safety"]["target_empty"] = len(non_empty) == 0
                if non_empty:
                    report["issues"].append({"table": "_target", "type": "target_not_empty", "columns": list(non_empty.keys())})
            finally:
                try:
                    s_tx.rollback()
                except Exception:
                    pass
                try:
                    t_tx.rollback()
                except Exception:
                    pass
        finally:
            pass
    report["status"] = "ready" if not report["issues"] else "blocked"
    report["ready_for_import"] = report["status"] == "ready"
    report["target_must_be_empty"] = True
    report["execute_command_template"] = (
        "python scripts/import_laravel_catalog_to_neon_staging.py "
        "--source-url <MYSQL_READ_ONLY_URL> --target-url <NEON_STAGING_URL> "
        "--confirm-target-branch bizponsel-staging --expected-target-dbname <DBNAME> --expected-target-host <HOST> "
        "--execute --confirm-execute IMPORT_CATALOG_TO_BIZPONSEL_STAGING"
    )
    return report


def execute_import(source_engine: Engine, target_engine: Engine, *, expected_target_dbname: str, expected_target_host: str, confirm_target_branch: str) -> dict[str, Any]:
    report = preflight(source_engine, target_engine, expected_target_dbname=expected_target_dbname, expected_target_host=expected_target_host, confirm_target_branch=confirm_target_branch)
    if not report.get("ready_for_import"):
        raise SafeAbort("Preflight tidak lolos; import dibatalkan.")
    summary: dict[str, Any] = {"mode": "execute", "inserted": {}, "safety": {"mutations_performed": False, "committed": False, "rolled_back": False}}
    with source_engine.connect() as sconn, target_engine.connect() as tconn:
        enforce_source_read_only(sconn, source_engine)
        s_tx = sconn.begin()
        t_tx = tconn.begin()
        try:
            validate_target_identity(tconn, target_engine, expected_dbname=expected_target_dbname, expected_host=expected_target_host)
            ensure_target_empty(tconn)

            all_rows: dict[str, list[dict[str, Any]]] = {}
            for table in TABLE_ORDER:
                all_rows[table] = normalize_rows(table, fetch_source_rows(sconn, table))
            source_ids = {t: {r.get("id") for r in rs if r.get("id") is not None} for t, rs in all_rows.items()}
            for table in TABLE_ORDER:
                issues = validate_rows(table, all_rows[table], source_ids)
                if issues:
                    raise SafeAbort(f"Validasi gagal sebelum insert pada tabel {table}.")

            for table in TABLE_ORDER:
                rows = all_rows[table]
                if rows:
                    try:
                        tconn.execute(text(build_insert_sql(table)), rows)
                    except Exception as e:  # noqa: BLE001
                        # Do not leak raw values; give safe table-level diagnostic.
                        raise SafeAbort(f"Insert gagal pada tabel {table}: {sanitize_error(e)}") from None
                summary["inserted"][table] = len(rows)

            # sync sequences after explicit-ID inserts
            for table in TABLE_ORDER:
                sync_sequence(tconn, table)

            # post-check counts inside tx
            for table in TABLE_ORDER:
                tgt = count_rows(tconn, table)
                if tgt != len(all_rows[table]):
                    raise SafeAbort(f"Post-check count mismatch pada tabel {table}.")

            summary["safety"]["mutations_performed"] = True
            t_tx.commit()
            summary["safety"]["committed"] = True
            try:
                s_tx.rollback()
            except Exception:
                pass
        except Exception:
            try:
                t_tx.rollback()
                summary["safety"]["rolled_back"] = True
            except Exception:
                pass
            try:
                s_tx.rollback()
            except Exception:
                pass
            raise
    summary["status"] = "imported"
    return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Safe manual catalog import (default dry-run, no writes).")
    ap.add_argument("--source-url", default=os.environ.get("SOURCE_DATABASE_URL"))
    ap.add_argument("--target-url", default=os.environ.get("TARGET_DATABASE_URL"))
    ap.add_argument("--confirm-target-branch", default="")
    ap.add_argument("--expected-target-dbname", default=os.environ.get("EXPECTED_TARGET_DBNAME", ""))
    ap.add_argument("--expected-target-host", default=os.environ.get("EXPECTED_TARGET_HOST", ""))
    ap.add_argument("--execute", action="store_true", help="Actually perform INSERTs (requires --confirm-execute).")
    ap.add_argument("--confirm-execute", default="", help="Must be IMPORT_CATALOG_TO_BIZPONSEL_STAGING for --execute.")
    args = ap.parse_args(argv)

    source_engine = None
    target_engine = None
    try:
        if not args.source_url or not args.target_url:
            raise SafeAbort("Missing source/target URL env/args.")
        if args.confirm_target_branch != "bizponsel-staging":
            raise SafeAbort("Refusing: --confirm-target-branch must be exactly 'bizponsel-staging'.")
        if not args.expected_target_dbname or not args.expected_target_host:
            raise SafeAbort("Refusing: expected target dbname/host required.")
        if args.source_url == args.target_url:
            raise SafeAbort("Refusing: source and target URLs must be different.")
        if args.execute and args.confirm_execute != "IMPORT_CATALOG_TO_BIZPONSEL_STAGING":
            raise SafeAbort("Refusing: --execute requires --confirm-execute IMPORT_CATALOG_TO_BIZPONSEL_STAGING.")

        source_engine = connect_engine(args.source_url)
        target_engine = connect_engine(args.target_url)
        if not _is_mysql(source_engine):
            raise SafeAbort(f"Source dialect harus MySQL/MariaDB, terdeteksi: {source_engine.dialect.name}")
        if not _is_postgres(target_engine):
            raise SafeAbort(f"Target dialect harus PostgreSQL, terdeteksi: {target_engine.dialect.name}")

        if args.execute:
            result = execute_import(
                source_engine,
                target_engine,
                expected_target_dbname=args.expected_target_dbname,
                expected_target_host=args.expected_target_host,
                confirm_target_branch=args.confirm_target_branch,
            )
        else:
            result = preflight(
                source_engine,
                target_engine,
                expected_target_dbname=args.expected_target_dbname,
                expected_target_host=args.expected_target_host,
                confirm_target_branch=args.confirm_target_branch,
            )
        print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
        return 0 if result.get("status") in {"ready", "imported"} else 2
    except SafeAbort as e:
        print(f"ABORT: {sanitize_error(e)}", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001
        print(f"ABORT: {sanitize_error(e)}", file=sys.stderr)
        return 1
    finally:
        for eng in (source_engine, target_engine):
            try:
                if eng is not None:
                    eng.dispose()
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())

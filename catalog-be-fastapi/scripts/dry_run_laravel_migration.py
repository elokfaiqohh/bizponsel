"""Read-only dry-run migration audit: Laravel MySQL/MariaDB -> FastAPI Neon PostgreSQL.

SAFETY:
- READ-ONLY only. No INSERT/UPDATE/DELETE/TRUNCATE/DROP/ALTER/CREATE.
- Requires explicit SOURCE_DATABASE_URL and TARGET_DATABASE_URL (CLI args or env vars).
- Does NOT read .env files. Does NOT print credentials/URLs.
- Target requires --confirm-target-branch bizponsel-staging AND explicit identity checks
  (--expected-target-dbname/--expected-target-host). Branch name is NOT verifiable from DB metadata.
- Refuses to run without both connections and valid identity checks.

Usage:
  python scripts/dry_run_laravel_migration.py \
    --source-url "$SOURCE_DATABASE_URL" \
    --target-url "$TARGET_DATABASE_URL" \
    --confirm-target-branch bizponsel-staging \
    --expected-target-dbname <dbname> \
    --expected-target-host <host> \
    --report-dir reports

Reports are written to --report-dir (default: catalog-be-fastapi/reports).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

SENSITIVE_PATTERNS = [
    re.compile(r"(postgres(?:ql)?(?:\+psycopg)?://)([^@\s]+)@", re.IGNORECASE),
    re.compile(r"(mysql(?:\+pymysql)?://)([^@\s]+)@", re.IGNORECASE),
    re.compile(r"(mariadb(?:\+pymysql)?://)([^@\s]+)@", re.IGNORECASE),
    re.compile(r"password[=:][^\s&]+", re.IGNORECASE),
]


class SafeAbort(RuntimeError):
    pass


CATALOG_TABLES = [
    "kategori",
    "brands",
    "produk",
    "gambar_produk",
    "spesifikasi_produk",
    "promo",
    "promo_produk",
]

EXPECTED_TARGET_TABLES = {
    "users", "kategori", "brands", "promo", "cabang", "settings", "kontak",
    "produk", "aktivitas", "gambar_produk", "spesifikasi_produk", "promo_produk",
    "favorit", "penjualan_produk", "alembic_version",
}

# Explicit source->target mapping (same names; documented for auditability).
TABLE_MAPPINGS: dict[str, dict[str, Any]] = {
    "kategori": {
        "target": "kategori",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "nama": {"target": "nama", "type": "str(255)", "required": True},
            "slug": {"target": "slug", "type": "str(255)", "required": False, "unique": True},
            "gambar": {"target": "gambar", "type": "str(255)", "required": False, "image": True},
            "dibuat_pada": {"target": "dibuat_pada", "type": "datetime", "required": False},
            "diperbarui_pada": {"target": "diperbarui_pada", "type": "datetime", "required": False},
        },
        "uniques": [["slug"]],
    },
    "brands": {
        "target": "brands",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "nama": {"target": "nama", "type": "str(255)", "required": True, "unique": True},
            "logo": {"target": "logo", "type": "str(255)", "required": False, "image": True},
            "created_at": {"target": "created_at", "type": "datetime", "required": False},
            "updated_at": {"target": "updated_at", "type": "datetime", "required": False},
        },
        "uniques": [["nama"]],
    },
    "produk": {
        "target": "produk",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "kategori_id": {"target": "kategori_id", "type": "bigint", "required": True, "fk": ("kategori", "id")},
            "brand_id": {"target": "brand_id", "type": "bigint", "required": False, "fk": ("brands", "id")},
            "nama": {"target": "nama", "type": "str(255)", "required": True},
            "slug": {"target": "slug", "type": "str(255)", "required": True, "unique": True},
            "deskripsi": {"target": "deskripsi", "type": "text", "required": False},
            "deskripsi_detail": {"target": "deskripsi_detail", "type": "text", "required": False},
            "harga": {"target": "harga", "type": "bigint", "required": True},
            "stok": {"target": "stok", "type": "int", "required": True, "default": 0},
            "rating": {"target": "rating", "type": "float", "required": True, "default": 0},
            "adalah_promo": {"target": "adalah_promo", "type": "bool", "required": True, "default": False},
            "gambar": {"target": "gambar", "type": "str(255)", "required": False, "image": True},
            "colors": {"target": "colors", "type": "json", "required": False},
            "color_labels": {"target": "color_labels", "type": "json", "required": False},
            "images": {"target": "images", "type": "json", "required": False, "image_list": True},
            "specs": {"target": "specs", "type": "json", "required": False},
            "reviews": {"target": "reviews", "type": "int", "required": True, "default": 0},
            "dibuat_pada": {"target": "dibuat_pada", "type": "datetime", "required": False},
            "diperbarui_pada": {"target": "diperbarui_pada", "type": "datetime", "required": False},
        },
        "uniques": [["slug"]],
    },
    "gambar_produk": {
        "target": "gambar_produk",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "produk_id": {"target": "produk_id", "type": "bigint", "required": True, "fk": ("produk", "id")},
            "url_gambar": {"target": "url_gambar", "type": "str(255)", "required": True, "image": True},
        },
        "uniques": [],
    },
    "spesifikasi_produk": {
        "target": "spesifikasi_produk",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "produk_id": {"target": "produk_id", "type": "bigint", "required": True, "fk": ("produk", "id")},
            "atribut": {"target": "atribut", "type": "str(255)", "required": True},
            "detail": {"target": "detail", "type": "str(255)", "required": True},
        },
        "uniques": [],
    },
    "promo": {
        "target": "promo",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "nama": {"target": "nama", "type": "str(255)", "required": True},
            "deskripsi": {"target": "deskripsi", "type": "text", "required": False},
            "tanggal_mulai": {"target": "tanggal_mulai", "type": "date", "required": True},
            "tanggal_selesai": {"target": "tanggal_selesai", "type": "date", "required": True},
            "banner": {"target": "banner", "type": "str(255)", "required": False, "image": True},
            "status": {"target": "status", "type": "str(20)", "required": True, "default": "segera"},
            "dibuat_pada": {"target": "dibuat_pada", "type": "datetime", "required": False},
            "diperbarui_pada": {"target": "diperbarui_pada", "type": "datetime", "required": False},
        },
        "uniques": [],
    },
    "promo_produk": {
        "target": "promo_produk",
        "columns": {
            "id": {"target": "id", "type": "bigint", "required": True},
            "produk_id": {"target": "produk_id", "type": "bigint", "required": True, "fk": ("produk", "id")},
            "promo_id": {"target": "promo_id", "type": "bigint", "required": True, "fk": ("promo", "id")},
        },
        "uniques": [["promo_id", "produk_id"]],
    },
}


def _redact_url(url: str) -> str:
    if not url:
        return "<empty>"
    m = re.match(r"^([a-zA-Z0-9+.-]+)://", url)
    scheme = m.group(1) if m else "unknown"
    return f"{scheme}://<redacted>"


def sanitize_error(err: Exception) -> str:
    msg = f"{type(err).__name__}"
    text_msg = str(err)
    for pat in SENSITIVE_PATTERNS:
        text_msg = pat.sub("<redacted>", text_msg)
    # keep only first line, capped
    first = text_msg.splitlines()[0] if text_msg else ""
    if len(first) > 180:
        first = first[:180] + "..."
    # if it still looks like a URL with credentials, hide details
    if "@" in first and "://" in first:
        first = "<redacted-connection-error>"
    return f"{msg}: {first}" if first else msg


def _safe_host(value: str | None) -> str:
    if not value:
        return "<unknown>"
    # host only, no user/pass
    v = value.strip().lower()
    v = re.sub(r"[^a-z0-9._:-]", "", v)
    return v[:120]


def _safe_dbname(value: str | None) -> str:
    if not value:
        return "<unknown>"
    v = value.strip()
    v = re.sub(r"[^a-zA-Z0-9_\-.]", "", v)
    return v[:120]


def _is_postgres(engine: Engine) -> bool:
    return engine.dialect.name in {"postgresql", "postgres"}


def _is_mysql(engine: Engine) -> bool:
    return engine.dialect.name in {"mysql", "mariadb"}


def _set_read_only(conn, engine: Engine) -> None:
    """Enforce read-only transaction. Fail closed on error."""
    if _is_postgres(engine):
        conn.execute(text("SET LOCAL TRANSACTION READ ONLY"))
        return
    if _is_mysql(engine):
        # Try strict forms; do NOT swallow failures.
        errors = []
        for stmt in ("SET SESSION TRANSACTION READ ONLY", "SET TRANSACTION READ ONLY"):
            try:
                conn.execute(text(stmt))
                return
            except Exception as e:  # noqa: BLE001
                errors.append(sanitize_error(e))
        raise SafeAbort("Gagal mengaktifkan mode read-only MySQL/MariaDB; abort untuk keamanan. " + " | ".join(errors[:2]))
    raise SafeAbort(f"Dialect tidak didukung untuk enforcement read-only: {engine.dialect.name}")


def connect_read_only(url: str) -> Engine:
    # No schema/data mutation; pre_ping is a harmless read.
    return create_engine(url, pool_pre_ping=True, future=True)


def _enforce_read_only_before_tx(conn, engine: Engine) -> None:
    """Enforce MySQL/MariaDB read-only before audit transaction.

    SQLAlchemy 2.0 connections autobegin on execute(); we must not leave an implicit
    transaction open before calling begin(). We use SESSION scope and then commit the
    autobegun transaction (SET SESSION is not data mutation; committing closes autobegin).
    """
    if _is_postgres(engine):
        return
    if _is_mysql(engine):
        if conn.in_transaction():
            # Should not happen in our flow, but avoid begin() conflict.
            try:
                conn.rollback()
            except Exception:
                pass
        errors = []
        try:
            conn.execute(text("SET SESSION TRANSACTION READ ONLY"))
            # Close SQLAlchemy autobegin transaction created by execute(); session setting persists.
            if conn.in_transaction():
                conn.commit()
            return
        except Exception as e:  # noqa: BLE001
            try:
                if conn.in_transaction():
                    conn.rollback()
            except Exception:
                pass
            errors.append(sanitize_error(e))
        raise SafeAbort("Gagal mengaktifkan mode read-only MySQL/MariaDB sebelum transaksi; abort. " + " | ".join(errors[:2]))
    raise SafeAbort(f"Dialect tidak didukung untuk enforcement read-only: {engine.dialect.name}")


def _enforce_read_only_in_tx(conn, engine: Engine) -> None:
    if _is_postgres(engine):
        try:
            conn.execute(text("SET LOCAL TRANSACTION READ ONLY"))
        except Exception as e:  # noqa: BLE001
            raise SafeAbort("Gagal mengaktifkan mode read-only PostgreSQL; abort. " + sanitize_error(e)) from None
        return
    if _is_mysql(engine):
        # MySQL/MariaDB read-only should be set before transaction (session/next tx semantics vary by version).
        # Do not swallow pre-tx failure; in-tx reassert is best-effort across versions.
        # We already enforced pre-tx; avoid false abort from version-specific in-tx restriction.
        return
    raise SafeAbort(f"Dialect tidak didukung untuk enforcement read-only: {engine.dialect.name}")


def _get_target_identity(conn, engine: Engine) -> dict[str, str]:
    if not _is_postgres(engine):
        raise SafeAbort("Validasi identitas target hanya didukung untuk PostgreSQL.")
    row = conn.execute(text(
        "SELECT current_database() AS dbname, current_user AS dbuser, "
        "CAST(inet_server_addr() AS text) AS server_addr, inet_server_port() AS server_port"
    )).mappings().one()
    try:
        cfg_host = getattr(engine.url, "host", None)
        cfg_db = getattr(engine.url, "database", None)
    except Exception:
        cfg_host = None
        cfg_db = None
    server_addr = _safe_host(str(row.get("server_addr") or ""))
    config_host = _safe_host(str(cfg_host or ""))
    return {
        "dbname": str(row.get("dbname") or cfg_db or ""),
        "server_addr": server_addr,
        "config_host": config_host,
        "host": server_addr or config_host,
        "port": str(row.get("server_port") or ""),
        "db_user_present": "yes" if row.get("dbuser") else "no",
    }


def validate_target_identity(conn, engine: Engine, *, expected_dbname: str, expected_host: str) -> dict[str, str]:
    identity = _get_target_identity(conn, engine)
    actual_db = identity.get("dbname", "")
    expected_host_norm = _safe_host(expected_host)
    actual_hosts = {h for h in [identity.get("server_addr", ""), identity.get("config_host", ""), identity.get("host", "")] if h and h != "<unknown>"}
    if not expected_dbname or not expected_host_norm:
        raise SafeAbort("Expected target dbname/host wajib diisi.")
    if actual_db != expected_dbname:
        raise SafeAbort("Identitas target tidak cocok (dbname). Abort untuk mencegah salah database.")
    # Host can be hostname in config or IP from inet_server_addr(); accept exact match to either.
    if expected_host_norm not in actual_hosts:
        raise SafeAbort(
            "Identitas target tidak cocok/tidak dapat diverifikasi (host). "
            "Berikan --expected-target-host yang sama dengan host koneksi target atau IP server yang terdeteksi. Abort."
        )
    # Return only safe identity fields.
    return {
        "dbname": actual_db,
        "host": expected_host_norm if expected_host_norm in actual_hosts else identity.get("host", "<unknown>"),
        "port": identity.get("port", ""),
        "server_addr_seen": "yes" if identity.get("server_addr") else "no",
        "config_host_seen": "yes" if identity.get("config_host") else "no",
    }


def fetch_all(conn, sql: str, params: dict | None = None) -> list[dict]:
    rows = conn.execute(text(sql), params or {}).mappings().all()
    return [dict(r) for r in rows]


def count_rows(conn, table: str) -> int:
    if table not in TABLE_MAPPINGS and table not in EXPECTED_TARGET_TABLES:
        raise ValueError("table not allowed")
    res = conn.execute(text(f"SELECT COUNT(*) AS c FROM {table}"))
    return int(res.scalar_one())


def normalize_json(value: Any) -> tuple[Any, str | None]:
    if value is None:
        return None, None
    if isinstance(value, (list, dict)):
        return value, None
    if isinstance(value, str):
        s = value.strip()
        if s == "":
            return None, None
        try:
            return json.loads(s), None
        except Exception as e:
            return value, f"invalid_json:{type(e).__name__}"
    return value, f"unsupported_json_type:{type(value).__name__}"


def is_valid_image_ref(value: Any) -> tuple[bool, str]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return True, "empty"
    if not isinstance(value, str):
        return False, f"non_string:{type(value).__name__}"
    v = value.strip()
    if v.startswith("data:image/"):
        return True, "data_uri"
    if v.startswith("http://") or v.startswith("https://"):
        return True, "absolute_url"
    if v.startswith("/storage/") or v.startswith("storage/"):
        return True, "storage_path"
    if re.match(r"^[A-Za-z0-9_\-./]+$", v):
        return True, "relative_path"
    return False, "unknown_format"


def collect_image_refs(row: dict, col: str, meta: dict) -> list[dict]:
    refs = []
    val = row.get(col)
    if meta.get("image"):
        ok, kind = is_valid_image_ref(val)
        if val is not None and str(val).strip() != "":
            refs.append({"column": col, "value_kind": kind, "ok": ok})
    if meta.get("image_list"):
        normalized, err = normalize_json(val)
        if err:
            refs.append({"column": col, "value_kind": "invalid_json", "ok": False})
        elif isinstance(normalized, list):
            for item in normalized:
                ok, kind = is_valid_image_ref(item)
                if item is not None and str(item).strip() != "":
                    refs.append({"column": col, "value_kind": kind, "ok": ok})
        elif normalized is None:
            pass
        else:
            refs.append({"column": col, "value_kind": f"non_list:{type(normalized).__name__}", "ok": False})
    return refs


def validate_row(table: str, row: dict, source_ids: dict[str, set[Any]]) -> list[dict]:
    issues = []
    mapping = TABLE_MAPPINGS[table]
    for col, meta in mapping["columns"].items():
        val = row.get(col)
        if meta.get("required") and (val is None or (isinstance(val, str) and val.strip() == "")):
            issues.append({"table": table, "column": col, "type": "missing_required"})
        if val is not None and "fk" in meta:
            ref_table, ref_col = meta["fk"]
            if val not in source_ids.get(ref_table, set()):
                issues.append({"table": table, "column": col, "type": "fk_missing", "ref": f"{ref_table}.{ref_col}"})
        if val is not None and meta["type"] == "json":
            _, err = normalize_json(val)
            if err:
                issues.append({"table": table, "column": col, "type": err})
        if val is not None and meta["type"] in {"bigint", "int"}:
            if not isinstance(val, int) or isinstance(val, bool):
                try:
                    int(str(val))
                except Exception:
                    issues.append({"table": table, "column": col, "type": "invalid_int"})
        if val is not None and meta["type"] == "bool":
            if not isinstance(val, (bool, int)):
                if str(val).lower() not in {"0", "1", "true", "false"}:
                    issues.append({"table": table, "column": col, "type": "invalid_bool"})
        if val is not None and meta["type"] in {"datetime", "date"}:
            if not isinstance(val, (datetime, date, str)):
                issues.append({"table": table, "column": col, "type": "invalid_datetime"})
        if isinstance(val, str) and meta["type"].startswith("str("):
            max_len = int(meta["type"][4:-1])
            if len(val) > max_len:
                issues.append({"table": table, "column": col, "type": "too_long", "max": max_len, "len": len(val)})
    return issues


def detect_duplicates(table: str, rows: list[dict]) -> list[dict]:
    issues = []
    mapping = TABLE_MAPPINGS[table]
    seen_ids: set[Any] = set()
    for r in rows:
        rid = r.get("id")
        if rid in seen_ids:
            issues.append({"table": table, "type": "duplicate_id"})
        seen_ids.add(rid)
    for cols in mapping.get("uniques", []):
        seen: set[tuple] = set()
        for r in rows:
            key = tuple(r.get(c) for c in cols)
            if any(v is None for v in key):
                continue
            if key in seen:
                issues.append({"table": table, "type": "duplicate_unique", "columns": cols, "count": 1})
            seen.add(key)
    return issues


def audit_images(table: str, rows: list[dict]) -> dict:
    summary = {"total_refs": 0, "ok": 0, "bad": 0, "kinds": {}, "bad_by_column": {}}
    mapping = TABLE_MAPPINGS[table]
    for row in rows:
        for col, meta in mapping["columns"].items():
            refs = collect_image_refs(row, col, meta)
            for ref in refs:
                summary["total_refs"] += 1
                kind = ref["value_kind"]
                summary["kinds"][kind] = summary["kinds"].get(kind, 0) + 1
                if ref["ok"]:
                    summary["ok"] += 1
                else:
                    summary["bad"] += 1
                    key = f"{col}:{kind}"
                    summary["bad_by_column"][key] = summary["bad_by_column"].get(key, 0) + 1
    return summary


def load_source_rows(conn, table: str) -> list[dict]:
    if table not in TABLE_MAPPINGS:
        raise ValueError("table not allowed")
    return fetch_all(conn, f"SELECT * FROM {table} ORDER BY id")


def build_source_id_index(all_rows: dict[str, list[dict]]) -> dict[str, set[Any]]:
    return {t: {r.get("id") for r in rows if r.get("id") is not None} for t, rows in all_rows.items()}


def run_dry_run(source_engine: Engine, target_engine: Engine, *, expected_target_dbname: str, expected_target_host: str, confirm_target_branch: str) -> dict:
    report: dict[str, Any] = {
        "status": "ok",
        "mode": "dry-run-read-only",
        "source_dialect": source_engine.dialect.name,
        "target_dialect": target_engine.dialect.name,
        "tables": {},
        "issues": [],
        "image_audit": {},
        "counts": {},
        "safety": {
            "mutations_performed": False,
            "transactions_rolled_back": False,
            "read_only_enforced": False,
            "target_identity_verified": False,
            "target_branch_name_verified": False,
            "target_branch_confirmation": confirm_target_branch,
        },
    }

    with source_engine.connect() as sconn, target_engine.connect() as tconn:
        s_tx = None
        t_tx = None
        try:
            _enforce_read_only_before_tx(sconn, source_engine)
            _enforce_read_only_before_tx(tconn, target_engine)
            s_tx = sconn.begin()
            t_tx = tconn.begin()
            _enforce_read_only_in_tx(sconn, source_engine)
            _enforce_read_only_in_tx(tconn, target_engine)
            report["safety"]["read_only_enforced"] = True

            target_identity = validate_target_identity(tconn, target_engine, expected_dbname=expected_target_dbname, expected_host=expected_target_host)
            report["target_identity"] = {
                "dbname": target_identity.get("dbname"),
                "host": target_identity.get("host"),
                "port": target_identity.get("port"),
                "branch_verification": "not_verifiable_from_db_metadata",
            }
            report["safety"]["target_identity_verified"] = True

            if _is_postgres(target_engine):
                target_rows = fetch_all(tconn, "SELECT table_name FROM information_schema.tables WHERE table_schema='public'")
                target_tables = {r["table_name"] for r in target_rows}
            else:
                rows = fetch_all(tconn, "SELECT name as table_name FROM sqlite_master WHERE type='table'")
                target_tables = {r["table_name"] for r in rows}
            report["target_tables_present"] = sorted(target_tables)
            report["target_has_expected_tables"] = all(t in target_tables for t in CATALOG_TABLES)

            all_rows: dict[str, list[dict]] = {}
            for table in CATALOG_TABLES:
                all_rows[table] = load_source_rows(sconn, table)

            source_ids = build_source_id_index(all_rows)

            for table in CATALOG_TABLES:
                rows = all_rows[table]
                src_count = len(rows)
                tgt_count = None
                tgt_error = None
                if table in target_tables:
                    try:
                        tgt_count = count_rows(tconn, table)
                    except Exception as e:
                        tgt_error = type(e).__name__
                else:
                    tgt_error = "target_table_missing"

                table_issues = []
                table_issues.extend(detect_duplicates(table, rows))
                for row in rows:
                    table_issues.extend(validate_row(table, row, source_ids))

                img = audit_images(table, rows)
                report["image_audit"][table] = img
                report["counts"][table] = {
                    "source": src_count,
                    "target": tgt_count,
                    "target_error": tgt_error,
                    "issue_count": len(table_issues),
                }
                report["tables"][table] = {
                    "source_count": src_count,
                    "target_count": tgt_count,
                    "target_error": tgt_error,
                    "issue_types": sorted({i["type"] for i in table_issues}),
                    "issue_count": len(table_issues),
                }
                # store only sanitized issues (no raw catalog values/IDs)
                for issue in table_issues:
                    sanitized = {k: v for k, v in issue.items() if k in {"table", "column", "type", "ref", "columns", "max", "len"}}
                    report["issues"].append(sanitized)

            report["summary"] = {
                "tables_checked": len(CATALOG_TABLES),
                "total_source_rows": sum(report["counts"][t]["source"] for t in CATALOG_TABLES),
                "total_target_rows": sum((report["counts"][t]["target"] or 0) for t in CATALOG_TABLES),
                "total_issues": len(report["issues"]),
                "tables_missing_on_target": [t for t in CATALOG_TABLES if report["counts"][t]["target_error"] == "target_table_missing"],
            }
        finally:
            # Always rollback; this script must never commit.
            try:
                if t_tx is not None:
                    t_tx.rollback()
            finally:
                if s_tx is not None:
                    s_tx.rollback()
            report["safety"]["transactions_rolled_back"] = True

    return report


def render_mapping_markdown() -> str:
    lines = ["# Migration Mapping (Laravel -> FastAPI)", "", "Scope: katalog saja (`kategori, brands, produk, gambar_produk, spesifikasi_produk, promo, promo_produk`).", ""]
    for table in CATALOG_TABLES:
        m = TABLE_MAPPINGS[table]
        lines.append(f"## {table} -> {m['target']}")
        lines.append("")
        lines.append("| Source column | Target column | Type | Required | Rule / Transform |")
        lines.append("|---|---|---|---:|---|")
        for src, meta in m["columns"].items():
            rule = []
            if meta.get("unique"):
                rule.append("unique")
            if "fk" in meta:
                rule.append(f"FK -> {meta['fk'][0]}.{meta['fk'][1]}")
            if meta.get("image"):
                rule.append("image ref normalize")
            if meta.get("image_list"):
                rule.append("JSON image list normalize")
            if meta["type"] == "json":
                rule.append("JSON parse/validate")
            if not rule:
                rule.append("direct copy")
            lines.append(f"| {src} | {meta['target']} | {meta['type']} | {'yes' if meta.get('required') else 'no'} | {', '.join(rule)} |")
        lines.append("")
        if m.get("uniques"):
            lines.append(f"- Unique constraints to check: {m['uniques']}")
            lines.append("")
    lines.append("## Notes")
    lines.append("- Keep original IDs when compatible; reset Postgres sequences after real import (future phase, with approval).")
    lines.append("- `promo_produk` must be deduped on `(promo_id, produk_id)` before import.")
    lines.append("- JSON fields (`colors,color_labels,images,specs`) accept JSON string or native JSON; invalid JSON is reported.")
    lines.append("- Image refs may be relative Laravel storage paths or absolute URLs; local paths require R2/object-storage upload plan before real import.")
    lines.append("- No users/favorit/aktivitas/cabang/kontak/settings/penjualan_produk migration in this phase.")
    return "\n".join(lines) + "\n"


def render_summary_markdown(report: dict, *, source_label: str, target_label: str, target_branch_confirmed: str) -> str:
    s = report.get("summary", {})
    safety = report.get("safety", {})
    target_identity = report.get("target_identity", {})
    lines = [
        "# Migration Dry-Run Summary",
        "",
        f"- Mode: **{report.get('mode')}** (no DB mutation)",
        f"- Source dialect: `{report.get('source_dialect')}` ({source_label})",
        f"- Target dialect: `{report.get('target_dialect')}` ({target_label})",
        f"- Target branch confirmation arg: `{target_branch_confirmed}` (NOT proof of Neon branch; branch not verifiable from DB metadata)",
        f"- Target identity check: dbname={target_identity.get('dbname','<unknown>')}, host={target_identity.get('host','<unknown>')}, port={target_identity.get('port','<unknown>')}",
        f"- Read-only enforced: {safety.get('read_only_enforced')}",
        f"- Transactions rolled back: {safety.get('transactions_rolled_back')}",
        f"- Tables checked: {s.get('tables_checked', 0)}",
        f"- Total source rows: {s.get('total_source_rows', 0)}",
        f"- Total target rows (existing): {s.get('total_target_rows', 0)}",
        f"- Total issues: {s.get('total_issues', 0)}",
        "",
        "## Counts",
        "",
        "| Table | Source | Target | Issues | Target note |",
        "|---|---:|---:|---:|---|",
    ]
    for t in CATALOG_TABLES:
        c = report["counts"][t]
        lines.append(f"| {t} | {c['source']} | {c['target'] if c['target'] is not None else '-'} | {c['issue_count']} | {c.get('target_error') or ''} |")
    lines += ["", "## Image Audit", "", "| Table | Refs | OK | Bad | Kinds |", "|---|---:|---:|---:|---|"]
    for t in CATALOG_TABLES:
        img = report["image_audit"][t]
        kinds = ", ".join(f"{k}:{v}" for k, v in sorted(img.get("kinds", {}).items())) or "-"
        lines.append(f"| {t} | {img['total_refs']} | {img['ok']} | {img['bad']} | {kinds} |")
    lines += [
        "", "## Safety",
        "- Script performed SELECT/COUNT only inside rolled-back transactions.",
        "- No INSERT/UPDATE/DELETE/TRUNCATE/DROP/ALTER/CREATE executed.",
        "- No credentials/connection strings written to this report.",
        "- Report contains metadata only (no raw catalog values). Review before sharing.",
        "", "## Limitation",
        "- Neon branch name cannot be verified from DB metadata alone; operator must supply correct staging URL and identity checks.",
        "", "## Next step (requires explicit approval)",
        "- Fix reported issues first, then run approved import phase to Neon `bizponsel-staging` only.",
    ]
    return "\n".join(lines) + "\n"


def _write_reports(report: dict, report_dir: Path, target_branch_confirmed: str) -> None:
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "migration_mapping.md").write_text(render_mapping_markdown(), encoding="utf-8")
    (report_dir / "migration_validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    (report_dir / "migration_dry_run_summary.md").write_text(
        render_summary_markdown(report, source_label="redacted", target_label="redacted", target_branch_confirmed=target_branch_confirmed),
        encoding="utf-8",
    )


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Read-only dry-run migration audit (no DB mutations).")
    ap.add_argument("--source-url", default=os.environ.get("SOURCE_DATABASE_URL"), help="Source DB URL (or env SOURCE_DATABASE_URL). Never printed.")
    ap.add_argument("--target-url", default=os.environ.get("TARGET_DATABASE_URL"), help="Target Neon DB URL (or env TARGET_DATABASE_URL). Never printed.")
    ap.add_argument("--confirm-target-branch", default="", help="Must be 'bizponsel-staging' to proceed (name not verifiable from DB metadata)." )
    ap.add_argument("--expected-target-dbname", default=os.environ.get("EXPECTED_TARGET_DBNAME", ""), help="Expected target database name (required)." )
    ap.add_argument("--expected-target-host", default=os.environ.get("EXPECTED_TARGET_HOST", ""), help="Expected target host (required)." )
    ap.add_argument("--report-dir", default="reports", help="Output report directory.")
    args = ap.parse_args(argv)

    source_engine = None
    target_engine = None
    try:
        if not args.source_url or not args.target_url:
            raise SafeAbort("Missing source/target URL. Provide --source-url/--target-url or SOURCE_DATABASE_URL/TARGET_DATABASE_URL env vars.")
        if args.confirm_target_branch != "bizponsel-staging":
            raise SafeAbort("Refusing to run: --confirm-target-branch must be exactly 'bizponsel-staging'.")
        if not args.expected_target_dbname or not args.expected_target_host:
            raise SafeAbort("Refusing to run: --expected-target-dbname and --expected-target-host are required.")
        if args.source_url == args.target_url:
            raise SafeAbort("Refusing to run: source and target URLs must be different.")
        source_engine = connect_read_only(args.source_url)
        target_engine = connect_read_only(args.target_url)

        if not _is_mysql(source_engine):
            raise SafeAbort(f"Source dialect tidak didukung: {source_engine.dialect.name}. Hanya mysql/mariadb yang diizinkan.")
        if not _is_postgres(target_engine):
            raise SafeAbort(f"Target dialect tidak didukung: {target_engine.dialect.name}. Hanya postgresql yang diizinkan.")

        report = run_dry_run(
            source_engine,
            target_engine,
            expected_target_dbname=args.expected_target_dbname,
            expected_target_host=args.expected_target_host,
            confirm_target_branch=args.confirm_target_branch,
        )
        report["source"] = _redact_url(args.source_url)
        report["target"] = _redact_url(args.target_url)

        _write_reports(report, Path(args.report_dir), args.confirm_target_branch)

        s = report["summary"]
        print("DRY-RUN COMPLETE (read-only, rolled back).")
        print(f"tables={s['tables_checked']} source_rows={s['total_source_rows']} target_rows={s['total_target_rows']} issues={s['total_issues']}")
        print(f"reports={Path(args.report_dir).resolve()}")
        return 0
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


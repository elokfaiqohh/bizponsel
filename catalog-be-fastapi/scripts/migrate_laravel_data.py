"""Dry-run/validation scaffold for migrating Laravel DB data into new PostgreSQL.

IMPORTANT:
- Does NOT read Laravel .env automatically.
- Does NOT run at app startup.
- Requires explicit --source-url and --target-url.
- Default mode is --dry-run (no writes).

Usage example (manual, AFTER review):
  python scripts/migrate_laravel_data.py --source-url "mysql+pymysql://..." --target-url "postgresql+psycopg://..." --dry-run

This script is a Phase 2C scaffold: validates counts/mapping plan. Extend carefully before real import.
"""
from __future__ import annotations

import argparse
from sqlalchemy import create_engine, text

TABLE_ORDER = [
    "users","kategori","brands","promo","cabang","settings","kontak",
    "produk","aktivitas","gambar_produk","spesifikasi_produk","promo_produk","favorit","penjualan_produk",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source-url", required=True, help="Explicit Laravel source DB URL (do not pass secrets in logs)")
    ap.add_argument("--target-url", required=True, help="Explicit FastAPI/Postgres target DB URL")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--execute", action="store_true", help="Not implemented in Phase 2C; keeps script safe")
    args = ap.parse_args()

    if args.execute:
        raise SystemExit("Execute mode intentionally disabled in Phase 2C. Use dry-run and extend after approval.")

    src = create_engine(args.source_url)
    tgt = create_engine(args.target_url)
    print("DRY RUN: no data will be written")
    with src.connect() as sconn, tgt.connect() as tconn:
        for table in TABLE_ORDER:
            try:
                src_count = sconn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            except Exception as e:
                src_count = f"ERROR: {e.__class__.__name__}"
            try:
                tgt_count = tconn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()
            except Exception as e:
                tgt_count = f"ERROR: {e.__class__.__name__}"
            print(f"{table}: source={src_count} target={tgt_count}")
    print("Done. Validate mapping manually before any real import.")


if __name__ == "__main__":
    main()

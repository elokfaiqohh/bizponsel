# Phase 2C - DB Readiness, Alembic, Object Storage

## Alembic (new PostgreSQL DB only)
- Config: `alembic.ini`, `alembic/env.py` (reads `DATABASE_URL`; can be overridden by alembic config).
- Initial migration: `alembic/versions/20261219_0001_initial_schema.py`

Commands (run against a NEW empty database only):
```bash
cd catalog-be-fastapi
# set DATABASE_URL to NEW empty PostgreSQL
alembic upgrade head
alembic current
alembic history
alembic downgrade -1   # only on disposable/new DB
```

## Object Storage
`STORAGE_PROVIDER=local|mock|s3|r2|supabase`
- local: dev only (not Render-persistent)
- mock: tests
- s3/r2/supabase: S3-compatible via boto3 (requires credentials env vars)

Required for S3-compatible:
- S3_ENDPOINT_URL (R2/Supabase/custom; optional for AWS)
- S3_ACCESS_KEY_ID
- S3_SECRET_ACCESS_KEY
- S3_BUCKET
- S3_REGION
- S3_PUBLIC_BASE_URL (recommended)

## Data migration (Laravel -> new Postgres)
- Script: `scripts/migrate_laravel_data.py` (dry-run scaffold, execute mode disabled)
- Requires explicit --source-url and --target-url
- Never reads Laravel .env automatically
- Do not run against existing/production DBs

Suggested order:
users, kategori, brands, promo, cabang, settings, kontak, produk, aktivitas, gambar_produk, spesifikasi_produk, promo_produk, favorit, penjualan_produk

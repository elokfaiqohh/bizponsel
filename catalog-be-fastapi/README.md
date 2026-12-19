# Catalog BizPonsel - FastAPI Backend (Phase 1)

Backend baru untuk migrasi bertahap dari Laravel (`catalog-be/`) ke FastAPI.  
Phase 1 ini fokus pada **fondasi backend baru** (struktur, config, DB models, security, health/info, tests) tanpa mengubah backend Laravel existing.

## Scope Phase 1
- FastAPI app + OpenAPI (`/docs`)
- Config via environment (`pydantic-settings`)
- PostgreSQL connection (`SQLAlchemy 2.0` + `psycopg`)
- SQLAlchemy models yang memetakan skema Laravel existing
- Fondasi auth JWT + password hashing + role dependencies (belum endpoint auth CRUD penuh)
- Alembic setup (belum menjalankan migration ke DB existing)
- CORS, centralized error handling, logging dasar
- Automated tests (isolated SQLite in-memory)

## Struktur
```text
catalog-be-fastapi/
??? app/
?   ??? main.py
?   ??? core/          # config, security, exceptions
?   ??? db/            # session, base
?   ??? models/        # SQLAlchemy models (Laravel schema parity)
?   ??? schemas/       # Pydantic schemas
?   ??? routers/       # API routers
?   ??? services/      # business logic (phase 2+)
?   ??? dependencies/  # auth/role dependencies
??? alembic/
??? tests/
??? requirements.txt
??? .env.example
??? README.md
```

## Requirements
- Python 3.12+
- PostgreSQL (untuk runtime/dev nyata)

## Setup Lokal
```bash
cd catalog-be-fastapi
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Isi `.env` minimal:
- `DATABASE_URL=postgresql+psycopg://user:password@host:5432/dbname`
- `SECRET_KEY=<random-long-secret>`
- `CORS_ALLOWED_ORIGINS=http://localhost:5173`

## Menjalankan (Lokal)
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Endpoint awal:
- `GET /api/health`
- `GET /api/info`
- `GET /docs`

## Testing
```bash
pytest -q
```
Tests memakai SQLite in-memory terpisah (tidak menyentuh DB Laravel/existing).

## Alembic (disiapkan, jangan dijalankan ke DB existing)
Alembic sudah dikonfigurasi membaca `DATABASE_URL` dari env.  
Untuk project baru/DB kosong saja (bukan DB production Laravel existing):
```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

## Catatan Paritas Laravel (dipelajari, tidak diubah)
- Kontrak API Laravel dipertahankan sebagai target (path/field Indonesia/response shape).
- Models mencerminkan tabel: `users, kategori, brands, produk, gambar_produk, spesifikasi_produk, promo, promo_produk, cabang, aktivitas, kontak, favorit, penjualan_produk, settings`.
- Tabel `pengaturan` teridentifikasi sebagai legacy (tidak dipakai route aktif).
- Risiko yang ditemukan: celah role-check di beberapa route Laravel, format response tidak konsisten, mismatch slug/id pada sebagian endpoint, dan storage gambar lokal.

## Render Readiness (persiapan)
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Env vars: `DATABASE_URL`, `SECRET_KEY`, `CORS_ALLOWED_ORIGINS`, `APP_ENV`, `APP_DEBUG`
- Jangan simpan upload penting di filesystem ephemeral Render (gunakan object storage di phase berikutnya).

## Rencana Phase 2 (setelah approval)
1. Endpoint auth (`/api/auth/*`) parity dengan Laravel + role-safe register
2. Endpoint public/read (produk/kategori/brand/promo/cabang/settings)
3. Endpoint admin CRUD + favorit/kontak/upload dengan RBAC ketat
4. Strategi migrasi data PostgreSQL + validasi parity response
5. Integrasi frontend minimal (env base URL)

# Migration Mapping (Laravel -> FastAPI)

Scope: katalog saja (`kategori, brands, produk, gambar_produk, spesifikasi_produk, promo, promo_produk`).

## kategori -> kategori

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| nama | nama | str(255) | yes | direct copy |
| slug | slug | str(255) | no | unique |
| gambar | gambar | str(255) | no | image ref normalize |
| dibuat_pada | dibuat_pada | datetime | no | direct copy |
| diperbarui_pada | diperbarui_pada | datetime | no | direct copy |

- Unique constraints to check: [['slug']]

## brands -> brands

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| nama | nama | str(255) | yes | unique |
| logo | logo | str(255) | no | image ref normalize |
| created_at | created_at | datetime | no | direct copy |
| updated_at | updated_at | datetime | no | direct copy |

- Unique constraints to check: [['nama']]

## produk -> produk

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| kategori_id | kategori_id | bigint | yes | FK -> kategori.id |
| brand_id | brand_id | bigint | no | FK -> brands.id |
| nama | nama | str(255) | yes | direct copy |
| slug | slug | str(255) | yes | unique |
| deskripsi | deskripsi | text | no | direct copy |
| deskripsi_detail | deskripsi_detail | text | no | direct copy |
| harga | harga | bigint | yes | direct copy |
| stok | stok | int | yes | direct copy |
| rating | rating | float | yes | direct copy |
| adalah_promo | adalah_promo | bool | yes | direct copy |
| gambar | gambar | str(255) | no | image ref normalize |
| colors | colors | json | no | JSON parse/validate |
| color_labels | color_labels | json | no | JSON parse/validate |
| images | images | json | no | JSON image list normalize, JSON parse/validate |
| specs | specs | json | no | JSON parse/validate |
| reviews | reviews | int | yes | direct copy |
| dibuat_pada | dibuat_pada | datetime | no | direct copy |
| diperbarui_pada | diperbarui_pada | datetime | no | direct copy |

- Unique constraints to check: [['slug']]

## gambar_produk -> gambar_produk

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| produk_id | produk_id | bigint | yes | FK -> produk.id |
| url_gambar | url_gambar | str(255) | yes | image ref normalize |

## spesifikasi_produk -> spesifikasi_produk

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| produk_id | produk_id | bigint | yes | FK -> produk.id |
| atribut | atribut | str(255) | yes | direct copy |
| detail | detail | str(255) | yes | direct copy |

## promo -> promo

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| nama | nama | str(255) | yes | direct copy |
| deskripsi | deskripsi | text | no | direct copy |
| tanggal_mulai | tanggal_mulai | date | yes | direct copy |
| tanggal_selesai | tanggal_selesai | date | yes | direct copy |
| banner | banner | str(255) | no | image ref normalize |
| status | status | str(20) | yes | direct copy |
| dibuat_pada | dibuat_pada | datetime | no | direct copy |
| diperbarui_pada | diperbarui_pada | datetime | no | direct copy |

## promo_produk -> promo_produk

| Source column | Target column | Type | Required | Rule / Transform |
|---|---|---|---:|---|
| id | id | bigint | yes | direct copy |
| produk_id | produk_id | bigint | yes | FK -> produk.id |
| promo_id | promo_id | bigint | yes | FK -> promo.id |

- Unique constraints to check: [['promo_id', 'produk_id']]

## Notes
- Keep original IDs when compatible; reset Postgres sequences after real import (future phase, with approval).
- `promo_produk` must be deduped on `(promo_id, produk_id)` before import.
- JSON fields (`colors,color_labels,images,specs`) accept JSON string or native JSON; invalid JSON is reported.
- Image refs may be relative Laravel storage paths or absolute URLs; local paths require R2/object-storage upload plan before real import.
- No users/favorit/aktivitas/cabang/kontak/settings/penjualan_produk migration in this phase.

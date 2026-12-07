# DEPLOY GRATIS: Vercel + Neon + GitHub Actions

Panduan membuat aplikasi bisa diakses online tanpa biaya, dengan database Postgres sungguhan.

## Arsitektur

```
GitHub Actions (cron harian)
   └─ scraper Python -> Neon Postgres
Vercel Hobby
   ├─ web/  (SPA statis, HTML/CSS/JS)
   └─ api/  (Python serverless, query ke Neon)
Neon Free  = database Postgres (source of truth)
localStorage = favorit & catatan (tidak dikirim ke server)
```

## 1. Database Neon (sudah dibuat)

Project sudah dibuat dan di-link ke repo ini melalui `neon init`:

- Project: **SSCASN** — `broad-bird-45838924`
- Organisasi: `org-withered-leaf-07890711`
- Region: **AWS Asia Pacific (Singapore)**
- Branch: `main`
- Console: https://console.neon.tech/app/projects/broad-bird-45838924/

`neon init` sudah menulis kredensial ke **`.env.local`** (tersembunyi, tidak di-commit):
- `DATABASE_URL` — pooled, dipakai aplikasi/API
- `DATABASE_URL_UNPOOLED` — direct, dipakai untuk DDL/import batch

Jangan pernah menaruh connection string di frontend atau commit ke Git.

Free plan Neon: 1 GB storage per project, 100 CU-jam/bln, scale-to-zero, tidak di-pause karena tidak aktif.

## 2. Simpan kredensial sebagai secret

**GitHub:** repo → `Settings` → `Secrets and variables` → `Actions` → `New repository secret`
- Name: `DATABASE_URL`
- Value: connection string dari langkah 1

**Vercel:** project → `Settings` → `Environment Variables`
- Name: `DATABASE_URL`
- Value: connection string yang sama
- Centang Production, Preview, Development

Catatan: repo ini belum menjadi Git repository dan belum ada project Vercel untuk SSCASN, jadi dua langkah secret di atas masih perlu dilakukan manual setelah repo di-push ke GitHub dan project Vercel dibuat. Untuk menjalankan lokal, `.env.local` sudah cukup.

## 3. Jalankan sinkronisasi pertama

Sinkronisasi pertama **sudah dijalankan lokal**: 28.683 formasi ter-import, 11 tabel dibuat. Import ulang menghasilkan 0 inserted / 0 updated / 28.683 unchanged.

Opsi A — lewat GitHub Actions:
- `Actions` → workflow **Sinkronisasi Formasi SSCASN** → `Run workflow`.

Opsi B — lokal:
```powershell
$env:DATABASE_URL = "postgresql://user:pass@host/db?sslmode=require"
python -m pip install -r scraper/requirements.txt
python -m scraper.spiders.national_spider --no-raw
python scripts/import_to_db.py
```

Import script otomatis menjalankan `database/schema.sql` (idempoten), jadi tidak perlu membuat tabel manual.

## 4. Deploy ke Vercel

1. Import repository GitHub ke Vercel.
2. Framework preset: **Other**. `vercel.json` sudah mengatur `outputDirectory: web`.
3. Tambahkan `DATABASE_URL` seperti langkah 2.
4. Deploy. Workflow GitHub Actions akan deploy ulang otomatis setiap kali manifest/log berubah.

## 5. Uji

```text
https://<project>.vercel.app/api?action=meta
https://<project>.vercel.app/api?action=stats
https://<project>.vercel.app/api?action=search&q=Sistem%20Informasi&pendidikan=S1&limit=10
https://<project>.vercel.app/api?action=detail&id=00261547-6a04-4ea1-adc5-eb20c1e42ddc
```

Halaman utama: `https://<project>.vercel.app/`

## Fitur yang tersedia online

| Fitur | Implementasi |
|---|---|
| Pencarian kata kunci (F-01) | `search_document` + `to_tsvector` Postgres + `ILIKE` |
| Filter multi-kriteria (F-02) | Query SQL, AND antar kategori |
| Detail formasi (F-03) | Panel detail + tautan fallback ke SSCASN |
| Export (F-04) | CSV dari browser (lihat catatan XLSX) |
| Statistik (F-05) | Query `GROUP BY` + bar chart CSS |
| Favorit & catatan (F-06) | `localStorage` — privat, tanpa login |
| Sinkronisasi otomatis (F-08) | GitHub Actions cron 18:00 WIB |
| Log sinkronisasi | Tabel `sync_logs` + file `storage/logs/` |

## Catatan & keterbatasan

- **Export XLSX**: versi web memakai CSV (UTF-8 BOM, bisa dibuka Excel). Untuk `.xlsx` tambahkan SheetJS di `web/index.html` dan ubah `exportCSV()`.
- **Favorit tidak sinkron antar perangkat** — sesuai MVP single-user dan NFR-09.
- **Filter provinsi**: 34,1% formasi tidak menyebut wilayah; tampil sebagai "Wilayah tidak disebutkan".
- **URL detail unik tidak ada di SSCASN**, jadi tombol sumber membuka `/daftar-formasi/`.
- **Data berubah setelah redeploy** (beberapa menit), bukan real-time.
- **Keamanan**: `DATABASE_URL` hanya di environment variable server. Frontend tidak pernah menerima kredensial DB.
- **Free tier Neon**: jika egress 5 GB/bln habis, compute suspend sampai bulan berikutnya. Untuk pemakaian personal ini jauh di bawahkuota.

## Troubleshooting

| Gejala | Penyebab / solusi |
|---|---|
| `relation "formations" does not exist` | Jalankan `python scripts/import_to_db.py` dulu |
| `connection timed out` | Gunakan connection string **pooled** (`-pooler`) |
| Halaman kosong / error 500 | Cek Environment Variables `DATABASE_URL` di Vercel, lalu lihat Function Logs |
| Data tidak berubah | Cek workflow GitHub Actions; pastikan secret `DATABASE_URL` ter-set |
| Function bundle terlalu besar | `excludeFiles` di `vercel.json` sudah mengecualikan `storage/` dan `scraper/` |

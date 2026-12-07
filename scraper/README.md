# SSCASN Data Collector

Collector untuk **Seleksi CASN Nasional 2026** saja. Mengambil data dari endpoint publik SSCASN, memvalidasi, menormalisasi, dan menyimpan hasilnya secara lokal.

> Data aplikasi merupakan salinan dari portal resmi dan perlu diverifikasi kembali di https://sscasn.bkn.go.id/daftar-formasi/.

## Prasyarat

- Python 3.10+
- `pip install -r scraper/requirements.txt`

## Menjalankan

Dari root proyek (`D:\SSCASN`):

```powershell
# Uji cepat tanpa menulis file (tetap mengunduh data lengkap)
python -m scraper.spiders.national_spider --limit 20 --dry-run

# Sinkronisasi penuh
python -m scraper.spiders.national_spider
```

Opsi lain:

| Opsi | Fungsi |
|---|---|
| `--event-name "..."` | Ganti nama event yang dicari |
| `--no-raw` | Jangan simpan JSON mentah |
| `--verbose` | Log debug |

## Alur

```
/portal/api/event
        │  resolve "Seleksi CASN Nasional 2026"
        ▼
/portal/api/spf/{event_id}   (seluruh instansi, satu request)
        ▼
storage/raw/spf_{event_id}_{stamp}.json.gz      <- data asli (gzip)
        ▼
validasi -> normalisasi -> deduplikasi by external_id
        ▼
storage/processed/formations_{event_id}_{stamp}.json.gz
storage/processed/manifest_nasional.json         <- hash per record
storage/logs/sync_{stamp}.json + scraper.log
```

## Normalisasi yang dilakukan

- `id` sumber dipakai sebagai `external_id` (UUID, unik).
- `group_pendidikan` dan `nama_pendidikan` dipecah mengikuti parser resmi portal (pemisah `|` dan `/` hanya di luar tanda kurung). Wildcard: `SEMUA JURUSAN`.
- `lokasi_formasi` dipecah menjadi segmen; `unit_name` diambil dari segmen ke-3 onwards.
- `jenis_instansi` diturunkan dari nama instansi (heuristik).
- `provinsi` dan `kabupaten_kota` dipetakan memakai kamus Kemendagri (`scraper/config/wilayah_kemendagri.csv`, 38 provinsi + 514 kab/kota). Record yang lokasinya tidak menyebut wilayah **dibiarkan NULL** dengan `region_status = TIDAK_DISEBUTKAN` — tidak ditebak dari nama instansi.
- Kamus dibangkitkan dari `storage/reference/wilayah_kemendagri_sumber.sql` (mirror `cahyadsn/wilayah`, MIT, Kepmendagri 2025) lewat `python scripts/build_wilayah_kamus.py`.
- Resolver memakai pencocokan nama dengan awalan `Kabupaten`/`Kota`; formats seperti `Cianjur 1`, `Kepulauan Sangihe`, dan `Penajam Paser Utara` tetap terbaca. Nama yang sama untuk provinsi dan kota (mis. `Jambi`) atau kab/kota yang sama (mis. `Tasikmalaya`) tidak ditebak tanpa awalan eksplisit.
- `source_url` memakai fallback `https://sscasn.bkn.go.id/daftar-formasi/` karena portal **tidak menyediakan URL detail unik** per formasi.
- `record_hash` dihitung dari field bisnis sumber untuk deteksi insert/update pada sinkronisasi berikutnya.
- `is_disabilitas` dan `is_butuh_str` dinormalisasi ke boolean/null.

## Cakupan wilayah (event nasional, 28.683 record)

| `region_status` | Jumlah | Persentase |
|---|---:|---:|
| `KABUPATEN_KOTA` | 13.425 | 46,8% |
| `PROVINSI` | 5.484 | 19,1% |
| `TIDAK_DISEBUTKAN` | 9.774 | 34,1% |

Seluruh 38 provinsi dan 507 kode kab/kota muncul dalam data. Filter/grafik provinsi harus menampilkan kategori **"Lokasi tidak disebutkan"** agar tidak menyesatkan.

## Catatan teknis

- Gateway menolak User-Agent bawaan HTTP client. Default sudah memakai User-Agent browser; bisa ditimpa lewat `SSCASN_USER_AGENT`.
- Endpoint tidak memerlukan login/token, tanpa CAPTCHA. CORS hanya mengizinkan origin portal, tetapi request server-side tidak mengirim `Origin`.
- Response nasional ~5,3 MB gzip. `requests` mengirim `Accept-Encoding: gzip` secara default.
- Jika lebih dari 5% record gagal validasi, siklus dibatalkan dan manifest lama tidak ditimpa.
- `--limit` tidak pernah menimpa manifest/data terproses agar aman untuk pengujian.
- Frekuensi: cukup 2 request per siklus. Jangan dijalankan terus-menerus.

## Database cloud & deploy online

Deploy gratis memakai **Vercel + Neon Postgres**: scraper dijalankan GitHub Actions lalu hasilnya di-import ke Neon oleh `scripts/import_to_db.py`. Frontend statis ada di `web/`, API serverless di `api/`.

```powershell
$env:DATABASE_URL = "postgresql://user:pass@host/db?sslmode=require"
python scripts/import_to_db.py
```

Panduan lengkap: `docs/DEPLOY.md`. Detail investigasi: `docs/DISCOVERY.md`.

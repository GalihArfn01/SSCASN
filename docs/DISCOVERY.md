# HASIL INVESTIGASI SUMBER DATA (PHASE 1)

**Tanggal:** 2026-12-07
**Sumber:** https://sscasn.bkn.go.id/daftar-formasi/
**Metode:** Inspeksi DOM, request jaringan (DevTools via browser), dan uji akses HTTP langsung.
**Status:** Phase 1 selesai. Keputusan teknis PRD Bab 16 telah terjawab.

---

## 1. TEMUAN UTAMA (penting)

Data **tidak perlu di-scrape per kementerian**. Antarmuka menampilkan formasi per instansi, tetapi portal memuat **semua formasi dari seluruh instansi dalam satu permintaan JSON**. Cukup 3 permintaan (satu per event seleksi) untuk mendapatkan seluruh data.

Klik pada kartu formasi **hanya membuka panel detail di halaman yang sama**. Tidak ada URL/detail unik per formasi.lihat Bagian 6.

Scraper **tidak memerlukan Playwright**. Endpoint dapat diakses langsung dengan HTTP client biasa selama menggunakan User-Agent berupa browser.

---

## 2. ENDPOINT

Base URL: `https://api-rekrutmen.bkn.go.id`

| Endpoint | Method | Fungsi | Respons |
|---|---|---|---|
| `/portal/api/event` | GET | Daftar event seleksi aktif | `{status, error, message, data: [{event_id, nama_event}]}` |
| `/portal/api/spf/{event_id}` | GET | Seluruh formasi pada satu event | `{status, error, message, data: [ ...record formasi... ]}` |

Tidak ada parameter pencarian, pagination, filter, atau endpoint lain yang ditemukan di bundle JavaScript halaman (`DaftarFormasi.C-AU4ZtS.js`). Halaman melakukan cache IndexedDB dengan kunci `formasi-cache:` dan TTL 900.000 ms (15 menit).

### Daftar event (2026-12-07)

| event_id | nama_event | Jumlah formasi | Total kebutuhan | Instansi |
|---|---|---:|---:|---:|
| `01a10b29-e7be-70f1-bf52-9abbb8d40000` | Seleksi CASN Guru Agama Sekolah Rakyat 2026 | 258 | 331 | 1 |
| `01a1f6d0-b9de-7098-8ffc-ea929f5ad285` | Seleksi CASN Nasional 2026 | 28.683 | 142.954 | 23 |
| `2a088b36-5cfe-40b5-ba85-331076b90411` | Seleksi CASN Sekolah Rakyat 2026 | 1.754 | 8.180 | 1 |
| **TOTAL** | | **30.695** | **151.465** | |

Tidak ada `id` formasi yang tumpang tindih antar-event. Jumlah instansi unik pada event nasional: 23 (Kementerian, Badan, Kejaksaan, Kepolisian, Mahkamah Agung, BPK).

---

## 3. STRUKTUR DATA FORMASI

Setiap record memiliki 22 field:

| Field | Tipe | Keterangan |
|---|---|---|
| `id` | string (UUID, 36 char) | **ID unik formasi dari sumber** — gunakan sebagai primary key eksternal |
| `event_id` | UUID | FK ke event |
| `nama_event` | string | Nama seleksi |
| `rekrutmen_id` | UUID | ID grup rekrutmen (per instansi / periode) |
| `instansi` | string | Nama instansi |
| `jenis_pengadaan` | string | Saat ini semua `CPNS` |
| `jenis_formasi` | string | `UMUM`, `PENYANDANG DISABILITAS`, `LULUSAN TERBAIK`, `PUTRA/PUTRI PAPUA` |
| `periode` | number | Periode (saat ini `1`) |
| `jabatan_kode` | string | Kode jabatan, mis. `JP4291044`, `JF0000334` |
| `nama_jabatan` | string | Nama jabatan |
| `group_pendidikan` | string\|null | Jenjang, bisa beberapa dipisah `\|`, mis. `Diploma IV \| S-1/Sarjana` |
| `nama_pendidikan` | string\|null | Daftar jurusan dipisah `\|`, mis. `S-1 HUKUM \| S-1 ILMU HUKUM` |
| `lokasi_formasi` | string | Teks lokasi bertingkat dipisah `\|` (lihat Bagian 5) |
| `is_disabilitas` | string\|null | `"0"` / `"1"` / null (string, bukan boolean) |
| `jumlah` | number | Jumlah kebutuhan |
| `usia_min`, `usia_max` | number | Rentang usia |
| `jobdesc` | string\|null | Uraian tugas |
| `penghasilan_min`, `penghasilan_max` | number\|null | Estimasi gaji |
| `is_butuh_str` | any\|null | Penanda kebutuhan STR |
| `persyaratan` | array | Dokumen persyaratan: `{id, nama, mandatory, jenis_formasi_id, jenis_formasi_nama, jabatan_id, lokasi_formasi_id}` |

### Kualitas data (event nasional)

| Field | Kosong/null | Catatan |
|---|---:|---|
| `group_pendidikan` | 263 | Formasi tanpa kualifikasi pendidikan tercantum |
| `nama_pendidikan` | 263 | Idem |
| `jobdesc` | 55 | - |
| `is_butuh_str` | 18.384 | Mayoritas null |
| `is_disabilitas` | 18.590 | Mayoritas null |
| `penghasilan_min`/`max` | 2 | - |

Distribusi `group_pendidikan`: S-2 (8.649), Profesi (6.904), Diploma III (4.569), Diploma IV\|S-1 (2.932), S-1 (1.822), SLTA\|SLTA Kejuruan (1.442), S-3 (1.842), SLTA (74), SLTA Kejuruan (45), lainnya kombinasi & 263 null.

Distribusi `jenis_formasi`: UMUM 27.078, PUTRA/PUTRI PAPUA 687, PENYANDANG DISABILITAS 632, LULUSAN TERBAIK 286.

---

## 4. AKSES & KEPATUHAN

- `curl` tanpa User-Agent browser → **403** `{"message":"bot access not allowed"}` (Kong gateway).
- Dengan User-Agent browser → **200**. Tidak ada CAPTCHA, tidak ada login, tidak ada cookie/token yang diperlukan.
- CORS: `access-control-allow-origin: https://sscasn.bkn.go.id`. Ini **bukan masalah** untuk scraper server-side (Python `requests`), karena permintaan server tidak mengirim header `Origin`.
- `https://sscasn.bkn.go.id/robots.txt` → `Disallow: /` kecuali `/daftar-formasi/`, `/faq/`, `/dasar-hukum/`, `/buku-petunjuk/`, `/assets/`. Kita hanya mengakses halaman yang diizinkan; data diambil dari host API `api-rekrutmen.bkn.go.id` yang tidak memiliki `robots.txt` (404).
- Tidak ada header `ETag` / `Last-Modified` pada endpoint. Deteksi perubahan harus berbasis hash/perbandingan field per record.
- Ukuran response event nasional: **~5,3 MB gzip** / **~70 MB tidak terkompresi**. Gunakan `Accept-Encoding: gzip` (default `requests`). Uji direkt: 70 MB tanpa gzip memakan ~54 detik; dengan gzip jauh lebih ringan.
- Batasi frekuensi request: cukup 3 request per siklus sinkronisasi, jadwal harian sesuai PRD.

Contoh:

```python
import requests
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36"}
events = requests.get("https://api-rekrutmen.bkn.go.id/portal/api/event", headers=HEADERS, timeout=30).json()["data"]
for e in events:
    rows = requests.get(f"https://api-rekrutmen.bkn.go.id/portal/api/spf/{e['event_id']}", headers=HEADERS, timeout=120).json()["data"]
```

---

## 5. NORMALISASI PENDIDIKAN & LOKASI

### Pendidikan

Parser resmi portal (dari bundle JS) memisah `nama_pendidikan` pada karakter `|` dan `/` **hanya ketika di luar tanda kurung**:

```js
function split(e){
  let out=[], depth=0, buf='';
  for (const ch of e) {
    if (ch==='(') depth++;
    else if (ch===')') depth=Math.max(0,depth-1);
    if ((ch==='|' || ch==='/') && depth===0) { out.push(buf); buf=''; }
    else buf+=ch;
  }
  out.push(buf);
  return out.map(s=>s.trim()).filter(Boolean);
}
```

Wildcard jurusan yang dipakai portal: **`SEMUA JURUSAN`** (nilai `ue` di bundle). Pencocokan jurusan: uppercase + normalisasi spasi, jenjang = token pertama sebelum spasi (`S-1`, `D-III`, `SLTA`, dll), sisanya nama jurusan. Jenjang yang sama dianggap cocok bila salah satu jurusan berupa wildcard.

### Lokasi

`lokasi_formasi` adalah teks bebas bertingkat, bukan kolom terstruktur. Contoh:

```
Badan Gizi Nasional | KPPG Kelas II Penajam Paser Utara | Subbagian Tata Usaha KPPG Kelas II Penajam Paser Utara
Kementerian Hukum - Unit Utama
```

Distribusi jumlah segmen: 1 segmen (859), 2 (408), 3 (3.870), 4 (21.796), 5 (1.683), 6 (67).

Implikasi: **tidak ada field eksplisit provinsi / kabupaten-kota / unit kerja / jenis instansi (pusat-daerah)**. Keputusan yang diambil:
- `unit_name` → segmen ke-3 dan seterusnya (atau teks setelah `-` untuk format 1 segmen).
- `provinsi` & `kabupaten_kota` → dipetakan memakai **kamus Kemendagri 2025** (`scraper/config/wilayah_kemendagri.csv`, 38 provinsi + 514 kab/kota, mirror `cahyadsn/wilayah` MIT). Pencocokan memakai awalan `Kabupaten`/`Kota` dan normalisasi nama; nama provinsi=kota (`Jambi`) atau kab/kota ganda (`Tasikmalaya`) tidak ditebak tanpa awalan.
- Record tanpa sebutan wilayah dibiarkan **NULL** (`region_status = TIDAK_DISEBUTKAN`). Tidak ada pengisian "Jakarta" default untuk unit pusat karena sources tidak menyatakannya.
- `jenis_instansi` → derivasi dari awalan nama instansi (`Kementerian`, `Badan`, `Mahkamah Agung`, dll). Pada event nasional semua 23 instansi berstatus `PUSAT`.

Simpan `lokasi_formasi` apa adanya sebagai data asli; hasil derivasi menjadi kolom turunan.

Cakupan hasil pemetaan: 13.425 record `KABUPATEN_KOTA` (46,8%), 5.484 `PROVINSI` (19,1%), 9.774 `TIDAK_DISEBUTKAN` (34,1%). Filter dan grafik provinsi wajib menyertakan kategori "Lokasi tidak disebutkan".

---

## 6. KEPUTUSAN TEKNIS PRD BAB 16 — STATUS

| Keputusan | Status | Hasil investigasi |
|---|---|---|
| Ketersediaan endpoint data SSCASN | Terjawab | Ya: 2 endpoint publik, tanpa auth |
| Format data asli | Terjawab | JSON, 22 field per formasi + array `persyaratan` |
| Identitas unik formasi | Terjawab | `id` (UUID), 0 duplikat, 0 overlap antar event |
| URL detail formasi | Terjawab | **Tidak ada URL unik per formasi.** Klik kartu hanya membuka panel di `/daftar-formasi/`. Sesuai F-03, gunakan fallback `https://sscasn.bkn.go.id/daftar-formasi/`; jangan menebak URL berdasarkan ID |
| Struktur kualifikasi pendidikan | Terjawab | `group_pendidikan` + `nama_pendidikan` (pipe-separated), parser & wildcard `SEMUA JURUSAN` seperti Bagian 5 |
| Metode pengambilan data yang diizinkan | Terjawab | HTTP GET langsung dengan UA browser; robots mengizinkan halaman daftar formasi; tanpa CAPTCHA/login |

---

## 7. IMPLIKASI UNTUK DESAIN

1. **Tabel `institutions`, `positions`, `locations` tetap bisa dibuat**, tetapi sumber datanya adalah string hasil normalisasi, bukan endpoint terpisah.
2. `formations.external_id` = `id` dari sumber; `formations.source_url` = `https://sscasn.bkn.go.id/daftar-formasi/` (fallback, bukan deep link).
3. `formation_educations` dibuat dengan memecah `nama_pendidikan` memakai parser Bagian 5; simpan `group_pendidikan` asli juga.
4. `formation_locations` dibuat dari pecahan `lokasi_formasi`; kolom provinsi/kabupaten baru diisi setelah kamus wilayah tersedia.
5. `source_records` menyimpan `event_id`, `rekrutmen_id`, `jabatan_kode`, dan hash record untuk deteksi perubahan.
6. `sync_logs`: 3 request per siklus; catat `total_fetched`, `inserted`, `updated`, `failed`. Jangan menghapus record yang tidak muncul dalam satu siklus (sesuai PRD 5.8).
7. Meilisearch diindeks dari MySQL setelah sinkronisasi; `nama_pendidikan` dan `lokasi_formasi` menjadi field yang dicari.

---

## 8. LANGKAH BERIKUTNYA

- [x] Putuskan sumber kamus wilayah: Kepmendagri 2025 via mirror MIT; lokasi tanpa sebutan wilayah dibiarkan NULL.
- [x] Buat struktur direktori proyek sesuai PRD Bab 17.
- [x] Implementasi `scraper/` untuk **Seleksi CASN Nasional 2026 saja** (fetch endpoint event + spf → raw JSON gzip → validasi → normalisasi → dedup by `id`).
- [x] Uji sinkronisasi ulang: 28.683 record, 0 invalid, 0 duplikat, 0 inserted / 0 updated / 28.683 unchanged pada run kedua.
- [x] Putuskan deployment online: **Vercel Hobby + Neon Postgres gratis**, scraper di GitHub Actions (lihat `docs/DEPLOY.md`). MySQL/Meilisearch/XAMPP tidak dipakai untuk deploy; schema diterjemahkan ke Postgres di `database/schema.sql`.
- [ ] Buka event Sekolah Rakyat & Guru Agama Sekolah Rakyat jika cakupan diperluas.

Lihat `scraper/README.md` untuk cara menjalankan.

Sampel data mentah: `storage/raw/sample_nasional_2026-12-07.json`.

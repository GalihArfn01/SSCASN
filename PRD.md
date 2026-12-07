# PRODUCT REQUIREMENTS DOCUMENT (PRD)
# SSCASN SEARCH ENGINE
## Sistem Pencarian dan Analisis Formasi CPNS

**Versi:** 1.0  
**Status:** Draft Spesifikasi  
**Target Penggunaan:** Personal  
**Platform:** Web Application (Localhost)  
**Cakupan:** CPNS  
**Bahasa:** Indonesia  

---

# 1. RINGKASAN PROYEK

SSCASN Search Engine merupakan aplikasi web lokal yang dirancang untuk membantu pengguna menemukan, menyaring, membandingkan, dan menganalisis formasi Calon Pegawai Negeri Sipil (CPNS) dari portal resmi SSCASN.

Aplikasi mengumpulkan data formasi dari sumber yang tersedia dan dapat diakses secara sah, menyimpannya dalam database lokal, kemudian menyediakan mesin pencarian dengan berbagai kombinasi filter.

Berbeda dengan mekanisme pencarian standar, aplikasi memungkinkan pengguna menggabungkan banyak kriteria pencarian sekaligus, seperti pendidikan, jurusan, instansi, lokasi penempatan, jabatan, jumlah kebutuhan, dan kualifikasi pendidikan.

Setiap hasil pencarian harus memiliki tautan yang mengarahkan pengguna ke halaman formasi terkait di SSCASN apabila URL detail yang valid tersedia.

### Prinsip utama produk

1. Pencarian cepat dan fleksibel.
2. Data terstruktur dan dapat dianalisis.
3. Tidak bergantung pada akses langsung ke SSCASN setiap kali melakukan pencarian.
4. Seluruh data dan proses pencarian disimpan serta dijalankan secara lokal.
5. Tidak menggantikan portal resmi SSCASN sebagai sumber informasi dan pendaftaran.

# 2. LATAR BELAKANG DAN PERMASALAHAN

Pencarian formasi CPNS dapat menjadi sulit ketika pengguna memiliki banyak kriteria khusus.

Contohnya, seseorang dengan pendidikan S1 Sistem Informasi mungkin ingin mencari seluruh formasi yang menerima jurusan tersebut di berbagai instansi, tetapi hanya pada wilayah tertentu dan dengan jumlah kebutuhan minimal tertentu.

Permasalahan yang ingin diselesaikan:

| Permasalahan | Solusi |
|---|---|
| Filter pencarian terbatas | Filter kombinasi multi-kriteria |
| Informasi tersebar | Data formasi terpusat |
| Pencarian jurusan sulit | Pencarian berdasarkan nama jurusan dan kualifikasi |
| Sulit membandingkan formasi | Tampilan data terstruktur |
| Perlu membuka banyak halaman | Pencarian dari satu dashboard |
| Sulit menyimpan pilihan | Fitur favorit |
| Sulit menganalisis keseluruhan formasi | Dashboard statistik |
| Data sulit diolah | Export Excel |

# 3. TUJUAN PRODUK

## 3.1 Tujuan utama

- Mempermudah pencarian formasi CPNS berdasarkan kriteria spesifik.
- Mengurangi waktu pencarian manual.
- Menyediakan informasi formasi dalam format terstruktur.
- Memungkinkan analisis distribusi formasi berdasarkan instansi, pendidikan, jabatan, dan lokasi.
- Memberikan akses cepat ke detail formasi pada portal SSCASN.

## 3.2 Indikator keberhasilan

| Indikator | Target MVP |
|---|---|
| Pencarian berdasarkan kata kunci | Berfungsi |
| Kombinasi filter | Berfungsi |
| Penyimpanan data lokal | Berfungsi |
| Export Excel | Berhasil |
| Penyimpanan favorit | Berfungsi |
| Dashboard statistik | Berfungsi |
| Tautan SSCASN | Valid jika URL detail tersedia |
| Sinkronisasi manual | Berfungsi |
| Sinkronisasi otomatis | Berfungsi |
| Waktu pencarian lokal | Target di bawah 2 detik untuk dataset 100.000 formasi pada perangkat yang memadai |

Target performa merupakan sasaran pengujian, bukan jaminan sebelum benchmark dilakukan.

# 4. TARGET PENGGUNA

Versi pertama dirancang untuk satu pengguna pribadi.

Tidak diperlukan sistem registrasi, login, manajemen akun, maupun role-based access control.

### Karakteristik pengguna

- Memiliki kebutuhan mencari formasi berdasarkan latar belakang pendidikan.
- Ingin menemukan formasi yang menerima beberapa jurusan sekaligus.
- Membutuhkan informasi penempatan dan jumlah kebutuhan.
- Ingin membandingkan beberapa formasi sebelum menentukan pilihan.
- Membutuhkan data yang bisa diolah lebih lanjut menggunakan Excel.

# 5. RUANG LINGKUP FITUR

## 5.1 Fitur MVP

| ID | Fitur | Deskripsi |
|---|---|---|
| F-01 | Search | Pencarian berdasarkan kata kunci |
| F-02 | Advanced Filter | Filter kombinasi berbagai kriteria |
| F-03 | Direct Link | Membuka detail formasi di SSCASN |
| F-04 | Export Excel | Mengunduh hasil pencarian |
| F-05 | Dashboard Statistics | Statistik keseluruhan formasi |
| F-06 | Favorite | Menyimpan formasi pilihan |
| F-07 | Manual Sync | Mengambil data melalui tombol sinkronisasi |
| F-08 | Automatic Sync | Mengambil data berdasarkan jadwal |
| F-09 | Data Management | Menyimpan dan mengelola data hasil scraping |

## 5.2 F-01 — Search

Pengguna dapat mencari formasi melalui satu kolom pencarian.

Kriteria pencarian meliputi:

- Nama jabatan.
- Nama instansi.
- Nama unit kerja.
- Nama pendidikan.
- Nama jurusan.
- Lokasi penempatan.

Pencarian harus mendukung kata kunci sebagian, bukan hanya pencocokan teks secara persis.

## 5.3 F-02 — Advanced Filter

Filter merupakan fitur inti aplikasi.

| Kategori | Kriteria filter |
|---|---|
| Pendidikan | SMA, SMK, D1, D2, D3, D4, S1, S2, S3 |
| Jurusan | Nama jurusan atau program studi |
| Instansi | Nama instansi |
| Jenis instansi | Pusat atau daerah |
| Provinsi | Provinsi penempatan |
| Kabupaten/Kota | Wilayah penempatan |
| Jabatan | Nama jabatan |
| Unit kerja | Unit penempatan |
| Jenis kebutuhan | Jenis formasi sesuai data sumber |
| Jumlah kebutuhan | Minimal dan maksimal |
| Kualifikasi | Persyaratan pendidikan dan jurusan |

### Ketentuan filter

1. Filter dapat digunakan secara bersamaan.
2. Antar-kategori menggunakan logika AND.
3. Beberapa pilihan dalam satu kategori menggunakan logika OR.
4. Pengguna dapat menghapus filter tertentu tanpa menghapus seluruh filter.
5. Hasil pencarian diperbarui setelah pengguna menerapkan filter.
6. Jumlah hasil pencarian ditampilkan secara langsung.

### Contoh konfigurasi filter

- Pendidikan: S1.
- Jurusan: Sistem Informasi, Informatika, Ilmu Komputer.
- Lokasi: Jawa Tengah.
- Jumlah kebutuhan: Minimal 2 orang.

Logika pencarian: seluruh syarat kategori harus terpenuhi, sedangkan salah satu jurusan yang dipilih cukup cocok.

## 5.4 F-03 — Direct Link SSCASN

Setiap formasi harus memiliki informasi identitas sumber.

Data yang disimpan:

- ID formasi dari sumber, jika tersedia.
- URL detail formasi.
- URL halaman pencarian atau halaman induk.
- Nama instansi.
- Nama jabatan.

Ketentuan:

- Jika tersedia URL detail unik, tombol membuka URL tersebut.
- Jika tidak tersedia, tombol membuka halaman SSCASN yang relevan.
- Jangan membuat URL detail berdasarkan tebakan ID.
- Link harus diuji validitasnya sebelum digunakan.

## 5.5 F-04 — Export Excel

Pengguna dapat mengunduh hasil pencarian berdasarkan filter aktif.

Kolom ekspor:

1. ID Formasi.
2. Nama Instansi.
3. Jenis Instansi.
4. Nama Jabatan.
5. Unit Kerja.
6. Lokasi Penempatan.
7. Pendidikan.
8. Jurusan.
9. Jenis Formasi.
10. Jumlah Kebutuhan.
11. Kualifikasi Pendidikan.
12. URL SSCASN.
13. Waktu Pengambilan Data.

Ketentuan:

- Export seluruh hasil pencarian, bukan hanya data pada halaman aktif.
- Mendukung file `.xlsx`.
- Nama file menyertakan tanggal ekspor.
- Data mengikuti filter yang sedang diterapkan.

## 5.6 F-05 — Dashboard Statistics

Dashboard menampilkan ringkasan seluruh data formasi yang sudah berhasil dikumpulkan.

Statistik yang disediakan:

| Statistik | Visualisasi |
|---|---|
| Total formasi | Summary card |
| Total kebutuhan ASN | Summary card |
| Jumlah instansi | Summary card |
| Formasi berdasarkan provinsi | Bar chart |
| Formasi berdasarkan pendidikan | Pie chart |
| Formasi berdasarkan instansi | Bar chart |
| Formasi berdasarkan jabatan | Bar chart |
| Jumlah kebutuhan per pendidikan | Bar chart |

Statistik harus dapat diperbarui setelah sinkronisasi data.

Filter dashboard juga harus dapat memengaruhi grafik dan angka statistik sehingga pengguna dapat menganalisis subset data tertentu.

## 5.7 F-06 — Favorite

Pengguna dapat menyimpan formasi yang dianggap menarik.

Fitur:

- Menambahkan formasi ke favorit.
- Menghapus formasi dari favorit.
- Melihat seluruh daftar favorit.
- Membuka detail SSCASN dari daftar favorit.
- Menambahkan catatan pribadi pada formasi.

Favorit harus tetap tersimpan meskipun data formasi diperbarui melalui proses sinkronisasi.

## 5.8 F-07 dan F-08 — Sinkronisasi Hybrid

Sistem menyediakan dua mekanisme.

### Manual synchronization

Pengguna dapat menjalankan proses pengambilan data melalui tombol sinkronisasi pada aplikasi.

### Automatic synchronization

- Menjalankan scraper berdasarkan jadwal.
- Mencatat waktu sinkronisasi terakhir.
- Mencatat jumlah data baru.
- Mencatat jumlah data yang berubah.
- Menyimpan log kegagalan.

Jadwal sinkronisasi dapat dikonfigurasi, dengan nilai awal yang disarankan satu kali sehari selama periode pengumuman formasi.

Sistem tidak boleh menganggap data yang tidak ditemukan dalam satu proses scraping sebagai data yang sudah dihapus. Penghapusan atau penonaktifan hanya dilakukan setelah proses verifikasi yang memadai.

# 6. USER FLOW

## 6.1 Alur pencarian formasi

1. Pengguna membuka aplikasi.
2. Sistem menampilkan dashboard pencarian.
3. Pengguna memasukkan kata kunci.
4. Pengguna memilih filter.
5. Pengguna menerapkan filter.
6. Sistem mencari data di database lokal.
7. Sistem menampilkan hasil.
8. Pengguna dapat membuka detail SSCASN, menyimpan favorit, atau melakukan export Excel.

## 6.2 Alur sinkronisasi data

1. Sinkronisasi dimulai melalui tombol manual atau scheduler.
2. Scraper mengambil data.
3. Sistem memeriksa keberhasilan pengambilan.
4. Data divalidasi dan dinormalisasi.
5. Sistem mengidentifikasi data baru dan perubahan.
6. Database diperbarui.
7. Indeks Meilisearch diperbarui.
8. Statistik diperbarui.
9. Hasil proses dicatat dalam log sinkronisasi.

# 7. ARSITEKTUR SISTEM

Sistem menggunakan arsitektur modular dengan pemisahan aplikasi utama, proses scraping, database, dan search engine.

### 7.1 Teknologi

| Komponen | Teknologi | Tanggung jawab |
|---|---|---|
| Backend | Laravel | Logika aplikasi |
| Scraper | Python + Scrapy | Pengambilan data |
| Browser automation | Playwright | Interaksi halaman dinamis |
| Database | MySQL | Data utama |
| Search engine | Meilisearch | Pencarian cepat |
| Frontend | Blade + Tailwind CSS | Antarmuka |
| Export | Laravel Excel | File XLSX |
| Scheduler | Laravel Scheduler | Sinkronisasi otomatis |
| Local server | XAMPP | Lingkungan pengembangan |

### 7.2 Pembagian tanggung jawab

- Scrapy tidak mengatur tampilan aplikasi.
- Playwright hanya digunakan jika mekanisme pengambilan data membutuhkan browser.
- Laravel bertanggung jawab terhadap logika bisnis.
- MySQL menjadi sumber data utama (source of truth).
- Meilisearch merupakan indeks pencarian yang dapat dibangun ulang dari MySQL.
- Frontend tidak mengakses SSCASN secara langsung untuk setiap pencarian.

# 8. DESAIN DATABASE AWAL

Database menggunakan MySQL dengan struktur relasional.

### 8.1 Tabel utama

| Tabel | Fungsi |
|---|---|
| institutions | Data instansi |
| positions | Data jabatan |
| formations | Data utama formasi |
| formation_educations | Pendidikan dan jurusan yang diterima |
| locations | Lokasi penempatan |
| formation_locations | Relasi formasi dan lokasi |
| favorites | Formasi favorit |
| sync_logs | Riwayat sinkronisasi |
| source_records | Metadata sumber dan identitas eksternal |

### 8.2 Relasi database

- Institutions memiliki banyak formations.
- Positions memiliki banyak formations.
- Formations memiliki banyak formation_educations.
- Formations memiliki banyak formation_locations.
- Locations memiliki banyak formation_locations.
- Formations dapat memiliki favorite.
- Formations memiliki metadata source_records.

### 8.3 Atribut penting

**formations**

- id
- external_id
- institution_id
- position_id
- formation_name
- formation_type
- unit_name
- total_quota
- qualification_description
- source_url
- source_status
- last_synced_at
- created_at
- updated_at

**formation_educations**

- id
- formation_id
- education_level
- major_name
- major_normalized

**favorites**

- id
- formation_id
- notes
- created_at

**sync_logs**

- id
- sync_type
- started_at
- completed_at
- status
- total_fetched
- total_inserted
- total_updated
- total_failed
- error_message

Desain ini merupakan rancangan awal. Struktur final harus mengikuti hasil inspeksi data SSCASN, terutama jika satu formasi mempunyai beberapa kualifikasi pendidikan atau beberapa lokasi penempatan.

# 9. SPESIFIKASI DATA COLLECTOR

Bagian ini merupakan komponen paling kritis dalam proyek.

## 9.1 Discovery

Sebelum scraper dibuat, sistem harus melalui proses inspeksi sumber data:

1. Memeriksa struktur halaman SSCASN.
2. Mengidentifikasi request jaringan melalui Developer Tools.
3. Mengidentifikasi endpoint data yang tersedia secara publik dan diizinkan.
4. Mengidentifikasi parameter pencarian dan pagination.
5. Memeriksa struktur data detail formasi.
6. Memeriksa mekanisme URL detail.

Tidak boleh diasumsikan bahwa SSCASN memiliki API publik atau endpoint tertentu sebelum dibuktikan.

## 9.2 Pipeline pengambilan data

Source Discovery → Data Extraction → Raw JSON/HTML → Data Validation → Data Normalization → Duplicate Detection → MySQL Storage → Meilisearch Indexing → Statistics Refresh.

## 9.3 Normalisasi data

Contoh permasalahan yang harus ditangani:

- Perbedaan penulisan nama jurusan.
- Penulisan nama instansi yang tidak konsisten.
- Perbedaan format nama kabupaten/kota.
- Data kosong.
- Duplikasi formasi.
- Perubahan kuota.
- Perubahan kualifikasi pendidikan.

Data asli dari sumber harus tetap dipertahankan untuk keperluan verifikasi. Normalisasi tidak boleh menghilangkan informasi kualifikasi resmi.

## 9.4 Identifikasi formasi

Prioritas identifikasi:

1. ID formasi resmi dari sumber.
2. ID alternatif dari sumber jika ID utama tidak tersedia.
3. Kombinasi atribut formasi sebagai identifikasi sementara.

Kombinasi atribut sementara tidak boleh dianggap sebagai ID permanen karena dua formasi berbeda bisa memiliki atribut yang sama.

# 10. SPESIFIKASI ANTARMUKA PENGGUNA (UI/UX)

Aplikasi menggunakan desain dashboard desktop-first dengan navigasi sederhana.

### 10.1 Struktur halaman

| Halaman | Konten |
|---|---|
| Dashboard | Ringkasan dan statistik formasi |
| Search Formasi | Pencarian dan filter |
| Detail Formasi | Informasi lengkap formasi |
| Favorites | Daftar formasi tersimpan |
| Statistics | Grafik dan analisis |
| Data Synchronization | Kontrol dan log sinkronisasi |
| Settings | Konfigurasi aplikasi |

### 10.2 Layout utama

Navigasi aplikasi:

- Dashboard
- Search Formasi
- Favorites
- Statistics
- Data Synchronization
- Settings

Dashboard menampilkan ringkasan total formasi, total kebutuhan, jumlah instansi, dan informasi sinkronisasi terakhir.

# 11. NON-FUNCTIONAL REQUIREMENTS

| ID | Persyaratan | Keterangan |
|---|---|---|
| NFR-01 | Local execution | Seluruh aplikasi berjalan di komputer lokal |
| NFR-02 | Performance | Pencarian lokal ditargetkan di bawah 2 detik |
| NFR-03 | Data integrity | Data tidak boleh terduplikasi |
| NFR-04 | Reliability | Kegagalan scraper tidak boleh merusak data lama |
| NFR-05 | Maintainability | Modul scraper dan aplikasi harus terpisah |
| NFR-06 | Scalability | Mampu menangani pertumbuhan jumlah formasi |
| NFR-07 | Portability | Database dapat di-backup dan dipulihkan |
| NFR-08 | Usability | Filter mudah digunakan dan dipahami |
| NFR-09 | Privacy | Catatan favorit tersimpan secara lokal |
| NFR-10 | Compliance | Pengambilan data mengikuti aturan dan pembatasan sumber |

### 11.1 Ketentuan keamanan dan kepatuhan

- Tidak menyimpan kredensial akun SSCASN.
- Tidak melakukan bypass CAPTCHA.
- Tidak mencoba mengakses endpoint yang memerlukan otorisasi tanpa izin.
- Tidak mengirimkan data pribadi pengguna ke server eksternal.
- Membatasi frekuensi request sesuai kebijakan sumber.
- Tidak mengubah data resmi SSCASN.
- Menyertakan keterangan bahwa data aplikasi merupakan salinan dan perlu diverifikasi melalui portal resmi.

# 12. BATASAN PROYEK

Hal-hal yang tidak termasuk dalam MVP:

| Fitur | Status |
|---|---|
| Pendaftaran CPNS otomatis | Tidak termasuk |
| Login akun SSCASN | Tidak termasuk |
| Pengisian formulir pendaftaran | Tidak termasuk |
| Upload dokumen persyaratan | Tidak termasuk |
| Sistem rekomendasi AI | Tidak termasuk |
| Prediksi peluang kelulusan | Tidak termasuk |
| Notifikasi Telegram/WhatsApp | Tidak termasuk |
| Multi-user | Tidak termasuk |
| Aplikasi Android/iOS | Tidak termasuk |
| Integrasi PPPK | Belum termasuk |

# 13. RISIKO DAN MITIGASI

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Struktur SSCASN berubah | Scraper gagal | Modul scraper terpisah dan logging |
| API tidak tersedia | Pengambilan data lebih sulit | Evaluasi metode alternatif yang diizinkan |
| CAPTCHA atau rate limit | Sinkronisasi terhambat | Mengikuti mekanisme akses resmi |
| Data tidak lengkap | Hasil pencarian tidak akurat | Validasi dan indikator kelengkapan |
| URL detail berubah | Link tidak berfungsi | Penyimpanan URL dan validasi berkala |
| Data duplikat | Statistik salah | Unique identifier dan deduplikasi |
| Data sumber diperbarui | Informasi lokal kedaluwarsa | Hybrid synchronization |
| Meilisearch tidak sinkron | Hasil pencarian berbeda dari database | Re-indexing dari MySQL |

# 14. TAHAPAN PENGEMBANGAN

## Phase 1 — Research & Discovery

- Inspeksi portal SSCASN.
- Identifikasi sumber data.
- Pemeriksaan struktur data.
- Pengujian URL detail formasi.

## Phase 2 — Data Collector

- Setup Python.
- Implementasi Scrapy.
- Integrasi Playwright jika dibutuhkan.
- Ekstraksi data.
- Validasi dan normalisasi.

## Phase 3 — Database Development

- Setup MySQL.
- Pembuatan tabel.
- Relasi database.
- Implementasi penyimpanan dan deduplikasi.

## Phase 4 — Search Engine

- Instalasi Meilisearch.
- Indexing data.
- Full-text search.
- Advanced filtering.
- Sorting dan pagination.

## Phase 5 — Backend & Frontend

- Setup Laravel.
- REST API.
- Dashboard.
- Halaman pencarian.
- Halaman detail.
- Favorites.

## Phase 6 — Analytics & Export

- Dashboard statistik.
- Grafik distribusi.
- Export Excel.

## Phase 7 — Synchronization

- Manual synchronization.
- Automatic synchronization.
- Scheduler.
- Sync logs.
- Error handling.

## Phase 8 — Testing & Release

- Pengujian integrasi.
- Pengujian akurasi data.
- Pengujian filter.
- Pengujian URL.
- Pengujian performa.
- Dokumentasi instalasi lokal.

# 15. ACCEPTANCE CRITERIA

MVP dinyatakan selesai apabila kriteria berikut terpenuhi:

| ID | Kriteria penerimaan |
|---|---|
| AC-01 | Aplikasi dapat dijalankan melalui localhost |
| AC-02 | Scraper dapat mengambil data dari sumber yang diizinkan |
| AC-03 | Data berhasil disimpan ke MySQL |
| AC-04 | Tidak terjadi duplikasi ketika sinkronisasi diulang |
| AC-05 | Pencarian kata kunci menghasilkan data yang sesuai |
| AC-06 | Beberapa filter dapat digunakan bersamaan |
| AC-07 | Hasil pencarian dapat diurutkan |
| AC-08 | URL formasi mengarah ke sumber yang sesuai |
| AC-09 | Hasil pencarian dapat diekspor ke Excel |
| AC-10 | Dashboard menampilkan statistik berdasarkan data lokal |
| AC-11 | Formasi dapat disimpan dan dihapus dari favorit |
| AC-12 | Sinkronisasi manual dapat dijalankan |
| AC-13 | Sinkronisasi otomatis berjalan sesuai jadwal |
| AC-14 | Log sinkronisasi mencatat keberhasilan dan kegagalan |
| AC-15 | Data lama tetap aman ketika proses sinkronisasi gagal |

# 16. KEPUTUSAN TEKNIS YANG PERLU DIKUNCI SEBELUM CODING

Beberapa detail belum bisa dipastikan hanya dari rancangan produk. Ini menjadi pekerjaan awal Phase 1.

| Keputusan | Status |
|---|---|
| Ketersediaan endpoint data SSCASN | Perlu investigasi |
| Format data asli | Perlu investigasi |
| Identitas unik formasi | Perlu investigasi |
| URL detail formasi | Perlu investigasi |
| Struktur kualifikasi pendidikan | Perlu investigasi |
| Metode pengambilan data yang diizinkan | Perlu investigasi |

Jangan membangun scraper berdasarkan asumsi struktur website lama. Struktur portal SSCASN harus diperiksa berdasarkan versi yang digunakan pada periode seleksi terkait.

# 17. REKOMENDASI STRUKTUR DIREKTORI PROYEK

Gunakan satu repository utama dengan dua aplikasi yang dipisahkan berdasarkan tanggung jawab.

```text
sscasn-search-engine/
│
├── app/                       # Laravel
│   ├── app/
│   ├── bootstrap/
│   ├── config/
│   ├── database/
│   ├── resources/
│   ├── routes/
│   └── tests/
│
├── scraper/                   # Python
│   ├── spiders/
│   ├── extractors/
│   ├── processors/
│   ├── pipelines/
│   ├── validators/
│   ├── storage/
│   ├── config/
│   └── requirements.txt
│
├── docs/
│   ├── PRD.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── SCRAPER.md
│   └── API.md
│
├── storage/
│   ├── raw/
│   ├── exports/
│   └── logs/
│
├── scripts/
│
└── README.md
```

Struktur tersebut merupakan rancangan logis. Direktori aktual Laravel tetap mengikuti struktur standar framework.

# 18. KESIMPULAN DAN ARAH PENGEMBANGAN

SSCASN Search Engine akan menjadi aplikasi pencarian dan analisis formasi CPNS yang berjalan secara lokal, dengan database mandiri dan mesin pencarian yang fleksibel.

Tiga komponen paling penting adalah:

1. **Data Collector:** memastikan data formasi dapat diperoleh secara konsisten.
2. **Search Engine:** memungkinkan pencarian dan filter kompleks.
3. **Data Accuracy:** memastikan hasil pencarian, statistik, dan tautan sesuai dengan data sumber.

Urutan pengerjaan harus dimulai dari investigasi SSCASN, bukan langsung membuat antarmuka atau scraper.

## NEXT STEP

Tahap pengembangan berikutnya adalah **Phase 1: Research & Discovery**.

Prioritas pertama:

1. Mengakses portal SSCASN.
2. Menginspeksi request jaringan menggunakan Chrome DevTools.
3. Mengidentifikasi sumber data formasi.
4. Memeriksa struktur JSON atau HTML.
5. Mengidentifikasi ID unik formasi.
6. Menguji kemungkinan deep linking ke halaman detail formasi.
7. Membuat dokumentasi hasil investigasi.

Database final dan scraper produksi baru dibuat setelah struktur data dan mekanisme akses berhasil diidentifikasi.
# Gambaran Sistem, Konsep, Arsitektur, dan Cara Kerja Web SirkularTrace (TKT 3-4)

Dokumen ini menjelaskan konsep produk, arsitektur teknis, skema basis data, alur data end-to-end, serta cara kerja antarmuka untuk masing-masing peran pada purwarupa **SirkularTrace** (Tingkat Kesiapan Teknologi 3-4).

---

## 1. Gambaran Umum & Konsep Dasar

**SirkularTrace** adalah platform web Industrial Symbiosis dan Digital Product Passport (DPP) yang menghubungkan tiga aktor utama rantai ekonomi sirkular industri dalam satu buku besar digital:

1. **Pabrik Penghasil Limbah (`waste_generator`)**: Mencatat timbulan limbah industri (baik melalui form manual maupun simulasi timbangan IoT), memisahkan limbah Bahan Berbahaya dan Beracun (B3) secara otomatis, lalu menyalurkan limbah non-B3 bernilai tambah ke pengolah terdekat.
2. **Mitra Pengolah / Daur Ulang (`recycler_processor`)**: Menetapkan spesifikasi kebutuhan bahan baku sekunder (jenis material, batas kontaminan, batas kadar air, kapasitas bulanan, dan harga beli), menerima bahan baku yang sudah lolos evaluasi AI dan Haversine, lalu menerbitkan **Digital Product Passport (DPP)** berhash SHA-256 dan QR Code untuk produk jadi.
3. **Auditor Lingkungan & ESG (`environmental_auditor`)**: Mengaudit kepatuhan Hukum Kekekalan Massa, memverifikasi isolasi limbah B3 sesuai PP No. 22 Tahun 2021, memantau perhitungan deterministik pengurangan emisi CO2e (untuk pelaporan Persetujuan Teknis / Pertek dan ESG), mengunduh laporan PDF/CSV, serta mengeksekusi 4 benchmark laboratorium TKT 3-4.

### Prinsip Desain & Integritas Sistem

* **Nol Angka Rekayasa**: Seluruh KPI dasbor, probabilitas model ML (`RandomForestClassifier`), jarak geografis Haversine, biaya logistik, emisi CO2e, pembuatan QR PNG/SVG, ekspor PDF (`ReportLab`), dan metrik uji laboratorium dihitung langsung oleh kode pada runtime.
* **Transparansi Simulasi Lab**: Data ekosistem awal (koridor industri Surabaya, Gresik, dan Sidoarjo) ditandai secara terbuka sebagai **Data Simulasi Laboratorium (TKT 3-4)** di bilah atas antarmuka, tabel, kartu DPP, halaman verifikasi QR publik, dan dokumen PDF.
* **Desain Bersih Multi-POV**: Setiap peran memiliki daftar menu sidebar, kartu aksi cepat, KPI dasbor, grafik, dan tabel yang disesuaikan dengan keputusan kerja peran tersebut.

---

## 2. Arsitektur Teknis Monorepo

```text
hackathon/
├── DESIGN.md                                         # Sistem warna WCAG AA, tipografi Inter, aturan layout
├── README.md                                         # Panduan instalasi & eksekusi lokal
├── start.ps1 / start.sh                              # Skrip peluncur backend + frontend satu perintah
├── docs/
│   ├── KONSEP_ARSITEKTUR_DAN_CARA_KERJA_SIRKULARTRACE.md
│   └── DRAFT_PROPOSAL_SIRKULARTRACE_2026.md
├── backend/                                          # Python 3.12 + FastAPI + SQLite WAL
│   ├── app/
│   │   ├── main.py                                   # FastAPI entrypoint, CORS, lifespan ML & seeder
│   │   ├── database.py                               # SQLite WAL + busy_timeout + foreign_keys=ON
│   │   ├── models.py                                 # 8 tabel SQLAlchemy & CheckConstraints
│   │   ├── schemas.py                                # Validasi input/output Pydantic v2
│   │   ├── ml/
│   │   │   ├── dataset_generator.py                  # Generator 900 sampel historis sintetis
│   │   │   ├── classifier.py                         # Pipeline RandomForestClassifier 80/20 hold-out
│   │   │   └── symbiosis_matcher.py                  # Optimasi jarak Haversine & ekonomi sirkular
│   │   ├── services/
│   │   │   ├── carbon_calculator.py                  # Hukum Kekekalan Massa & 8 Faktor Emisi
│   │   │   ├── qr_service.py                         # Generator QR PNG & SVG real (qrcode[pil])
│   │   │   ├── pdf_exporter.py                       # Generator PDF Pertek/ESG & Lab TKT 3-4 (ReportLab)
│   │   │   ├── lab_runner.py                         # Eksekutor 4 benchmark TKT 3-4
│   │   │   └── seed_service.py                       # Seeder simulasi Jawa Timur (startup pertama)
│   │   └── routers/
│   │       ├── dashboard.py                          # /api/organizations, /api/dashboard/summary
│   │       ├── batches.py                            # /api/batches, Guardrail B3, /api/batches/{id}/qr
│   │       ├── iot.py                                # /api/iot/ingest, /api/iot/logs, konversi batch
│   │       ├── matching.py                           # /api/demands, /api/matching/recommend & lock
│   │       ├── compliance.py                         # /api/compliance/summary, export PDF & CSV
│   │       ├── dpp.py                                # /api/dpp, QR DPP, /api/verify/{hash}
│   │       └── lab.py                                # /api/lab/run-* & export PDF/Markdown
│   ├── data/synthetic_waste_training_data.csv        # 900 baris dataset pelatihan
│   ├── artifacts/                                    # Model .joblib & laporan hold-out JSON
│   └── tests/                                        # 7 pengujian otomatis pytest (E2E, Guardrail, Lab)
└── frontend/                                         # Next.js 15 App Router + TypeScript + Tailwind + Recharts
    └── src/
        ├── app/
        │   ├── page.tsx                              # Dasbor adaptif 3 POV + filter entitas
        │   ├── batches/page.tsx                      # Form input batch, Guardrail B3 & simulator IoT
        │   ├── matching/page.tsx                     # AI Suitability Matcher & kontrak simbiosis
        │   ├── compliance/page.tsx                   # Laporan Neraca Massa, Faktor Emisi, PDF/CSV
        │   ├── dpp/page.tsx                          # Penerbitan DPP multi-batch & QR publik
        │   ├── verify/[hash]/page.tsx                # Halaman publik verifikasi QR (mobile-ready)
        │   └── lab-testing/page.tsx                  # Konsol Laporan Uji Lab TKT 3-4
        ├── components/
        │   ├── AppShell.tsx                          # Sidebar adaptif per peran & top header
        │   ├── RoleContext.tsx                       # State peran aktif & filter organisasi
        │   ├── RoleDashboards.tsx                    # 3 komponen dasbor khusus POV
        │   └── StateViews.tsx                        # LoadingState, ErrorState, EmptyState, badge simulasi
        └── lib/
            ├── api.ts                                # Klien REST API bertipe TypeScript
            └── format.ts                             # Pemformat Rupiah, kg, persentase, & label material
```

### Diagram Arsitektur Sistem

```mermaid
flowchart LR
    UI["Frontend Next.js 15 (3 POV + Verifikasi QR)"] --> API["Backend FastAPI REST API"]
    ESP["Simulator IoT ESP32 + Load Cell"] -->|"POST /api/iot/ingest"| API
    API --> B3["Guardrail K3/B3 (PP 22/2021)"]
    API --> ML["RandomForestClassifier + Haversine Optimizer"]
    API --> CARB["Kalkulator Kekekalan Massa & Emisi CO2e"]
    API --> DPP["Hash SHA-256 + QR PNG/SVG"]
    API --> PDF["ReportLab PDF & CSV Exporter"]
    API --> LAB["Runner Lab TKT 3-4 (4 Benchmark)"]
    B3 --> DB[("SQLite WAL: sirkulartrace.db")]
    ML --> DB
    CARB --> DB
    DPP --> DB
    LAB --> DB
```

---

## 3. Skema Basis Data Relasional (8 Tabel)

Seluruh tabel menggunakan SQLAlchemy dengan `PRAGMA foreign_keys=ON`, mode jurnal `WAL`, serta `CheckConstraint` di tingkat basis data (`backend/app/models.py`):

```mermaid
erDiagram
    organizations ||--o{ waste_batches : "menghasilkan"
    organizations ||--o{ processor_demands : "meminta"
    organizations ||--o{ digital_product_passports : "menerbitkan"
    waste_batches ||--o{ symbiosis_matches : "dievaluasi"
    processor_demands ||--o{ symbiosis_matches : "dicocokkan"
    waste_batches ||--o{ dpp_batch_links : "dialokasikan"
    digital_product_passports ||--o{ dpp_batch_links : "terbentuk_dari"
    waste_batches ||--o{ iot_telemetry_logs : "dikonversi_dari"
```

| Nama Tabel | Fungsi Utama | Validasi & Integritas Kritis |
|---|---|---|
| `organizations` | Master pabrik penghasil, mitra pengolah, & auditor | `org_type` enum 3 peran, koordinat WGS84 (`latitude`, `longitude`), nomor `pertek_license_no` |
| `waste_batches` | Pencatatan setiap lot limbah masuk | `weight_kg > 0`, kontaminasi & kadar air `0-100%`, `batch_code` & `qr_token` unik, flag `is_b3_flagged` |
| `processor_demands` | Spesifikasi bahan baku & kapasitas pengolah | `monthly_capacity_kg > 0`, batas kontaminan & kadar air maks, harga beli & biaya olah `>= 0` |
| `symbiosis_matches` | Hasil evaluasi AI & Haversine per pasangan batch-demand | `ml_confidence` (`0-1`), `symbiosis_score` (`0-100`), `explanation_json`, status `is_locked` |
| `digital_product_passports` | Paspor produk jadi hasil daur ulang | `total_product_weight_kg > 0`, `recycled_content_pct` (`0-100%`), `verification_hash` SHA-256 unik 64 hex |
| `dpp_batch_links` | Penghubung many-to-many DPP dan batch sumber | `allocated_weight_kg > 0`, `UniqueConstraint(dpp_id, batch_id)`, validasi hukum kekekalan massa |
| `iot_telemetry_logs` | Rekam paket webhook timbangan digital | `measured_weight_kg > 0`, `calibration_error_pct`, `ingest_latency_ms >= 0`, `raw_payload_json` |
| `lab_test_runs` | Audit eksekusi pengujian TKT 3-4 | `run_code` unik, status `PASS` atau `FAIL`, `summary_metrics_json` lengkap |

---

## 4. Alur Kerja End-to-End SirkularTrace

```mermaid
sequenceDiagram
    participant Gen as Pabrik Penghasil
    participant IoT as Timbangan IoT
    participant API as Backend FastAPI + AI
    participant Proc as Mitra Pengolah
    participant Pub as Pembeli / Auditor

    IoT->>API: POST /api/iot/ingest (berat & kadar air)
    API-->>Gen: Log tersimpan + latensi ingest (ms)
    Gen->>API: POST /api/batches atau convert-batch
    API->>API: Cek Guardrail B3 (flag / kata kunci kimia)
    alt Terdeteksi B3
        API-->>Gen: Status BLOKIR B3 (dilarang ke marketplace & DPP)
    else Non-B3 Valid
        API-->>Gen: Terbit BCH-2026-XXXX + QR PNG/SVG
        Gen->>API: POST /api/matching/recommend/{batch_id}
        API->>API: RandomForestClassifier + Haversine + Ekonomi Bersih
        API-->>Gen: Peringkat pengolah + Explainable AI drivers
        Gen->>API: POST /api/matching/lock
        API-->>Proc: Status batch berubah jadi Dicocokkan
        Proc->>API: POST /api/dpp (alokasi kg per batch sumber)
        API->>API: Validasi Kekekalan Massa + Hitung CO2e + Hash SHA-256
        API-->>Proc: Terbit DPP-2026-XXXX + QR Publik
        Pub->>API: Scan QR -> GET /api/verify/{hash}
        API-->>Pub: Chain of Custody + Bukti Rumus Emisi CO2e
    end
```

---

## 5. Cara Kerja Detail per Masing-Masing Peran (3 POV)

Pengguna dapat berpindah peran secara instan melalui pemilih `#pemilih-peran-demo` di pojok kanan atas tanpa proses login berulang. Setiap perpindahan peran mengubah menu navigasi di `AppShell.tsx`, tombol aksi cepat, filter entitas `#pilih-entitas-pov`, serta endpoint `GET /api/dashboard/summary?role=...&org_id=...`.

### A. POV 1: Pabrik Penghasil Limbah (`waste_generator`)

* **Fokus Kerja**: Mencatat timbulan limbah dari lantai produksi, memastikan pemisahan limbah B3, dan menyalurkan limbah non-B3 ke pengolah dengan margin bersih tertinggi.
* **Menu Sidebar**: `Dasbor Pabrik` (`/`), `Timbangan & Batch` (`/batches`), `Cari Mitra AI` (`/matching`), `Neraca Pertek` (`/compliance`).
* **Cara Kerja Tiap Fitur**:
  1. **Dasbor Pabrik (`/`)**:
     * Pengawas pabrik dapat melihat agregat 4 pabrik simulasi atau memilih satu pabrik spesifik (misalnya *PT Tirta Kemasan Nusantara*) lewat `#pilih-entitas-pov`.
     * Menampilkan 4 KPI utama: `Timbulan Non-B3 Pabrik` (kg), `Tersalur ke Pengolah` (% pengalihan dari TPA), `Pendapatan Limbah Bersih` (Rp), dan `Isolasi Limbah B3` (jumlah batch & kg).
     * Panel tengah menampilkan kurva `Timbulan vs Penyaluran Limbah Pabrik` dan diagram donat `Status Batch Pabrik` (`Tercatat`, `Dicocokkan`, `Dalam Pengiriman`, `Terolah`, `Diblokir B3`).
     * Panel bawah menampilkan feed `Timbangan IoT Terakhir`, antrean batch `Tercatat` yang siap dikirim ke `Match AI`, serta peringatan batch B3.
  2. **Input Batch Manual, Simulator IoT & Guardrail B3 (`/batches`)**:
     * **Form Pencatatan Manual**: Operator memilih pabrik, jenis material (8 kategori: `HDPE`, `PP`, `LDPE`, `PET`, `PVC`, `Multilayer_Plastic`, `Biomassa_Sekam_Bagasse`, `Palet_Kayu_Industri`), bentuk fisik, berat (kg), kontaminasi (%), dan kadar air (%). Sistem menolak input berat `<= 0` atau persentase di luar `0-100%`.
     * **Guardrail Regulasi K3/B3**: Jika kotak centang B3 aktif atau kolom catatan K3 mengandung kata kunci bahaya kimia (`b3`, `oli bekas`, `pelarut`, `solvent`, `asam kuat`, `korosif`, `beracun`, `limbah medis`, `sludge b3`, `pestisida`, `logam berat`), backend otomatis menandai `is_b3_flagged = true`, memblokir batch dari pencocokan marketplace maupun penerbitan DPP, dan menetapkan potensi CO2e sirkular menjadi `0`.
     * **Simulator Timbangan IoT (ESP32 + Load Cell)**: Operator menekan `Kirim Paket Timbangan IoT` untuk mengirim JSON ke `POST /api/iot/ingest` dengan simulasi jitter sensor realistis. Backend mencatat `ingest_latency_ms` dan `calibration_error_pct`, lalu operator dapat mengklik `Jadikan Batch` untuk mengonversinya langsung menjadi batch resmi.
     * **Label QR Batch**: Setiap batch memiliki tombol `QR` yang menampilkan modal citra QR PNG/SVG asli dari `/api/batches/{id}/qr` untuk ditempel pada karung/palet fisik.
  3. **Cari Mitra Pengolah AI (`/matching`)**:
     * Batch B3 disembunyikan otomatis dari dropdown pemilih batch.
     * Setelah menekan `Hitung Rekomendasi AI`, operator melihat daftar mitra pengolah yang diurutkan dari skor tertinggi, lengkap dengan estimasi pendapatan bersih (nilai kotor dikurangi ongkos logistik Haversine dan penalti pra-olah) serta alasan dari model AI.
     * Menekan `Kunci Kontrak` mengunci kontrak simbiosis dan mengubah status batch dari `Tercatat` menjadi `Dicocokkan`.

### B. POV 2: Mitra Pengolah / Daur Ulang (`recycler_processor`)

* **Fokus Kerja**: Menyerap bahan baku sekunder sesuai toleransi mesin produksi, memverifikasi kelayakan kualitas, dan menerbitkan **Digital Product Passport (DPP)** sebagai bukti ketertelusuran produk daur ulang.
* **Menu Sidebar**: `Dasbor Pengolah` (`/`), `Pasokan & AI` (`/matching`), `Terbitkan DPP` (`/dpp`), `Stok Batch Masuk` (`/batches`).
* **Cara Kerja Tiap Fitur**:
  1. **Dasbor Pengolah (`/`)**:
     * Pengolah dapat menyaring tampilan per fasilitas (misalnya *PT Polimer Sirkular Gresik*, *PT Komposit Biomassa Jawa Timur*, atau *PT Energi Sirkular Kebomas*).
     * Menampilkan 4 KPI pengolah: `Stok Bahan Baku Siap Olah` (kg bersih tersedia), `Kapasitas Olah / Bulan` (kg/bulan dari lini aktif), `Nilai Ekonomi Sirkular` (Rp), dan `Paspor DPP Terbit` beserta rata-rata `%` konten daur ulang.
     * Grafik batang membandingkan `Kapasitas Lini Pengolah vs Pasokan Masuk` per jenis material, dilengkapi donat `Serapan Bahan Baku di DPP`, kartu spesifikasi toleransi `ProcessorDemand` (maks kontaminan %, maks kadar air %, harga beli `Rp/kg`), serta daftar paspor DPP dan antrean pasokan masuk.
  2. **Seleksi Kelayakan & Penolakan Risiko Kontaminasi (`/matching`)**:
     * Model `RandomForestClassifier` mengklasifikasikan setiap pasangan batch dan permintaan pengolah ke salah satu dari 3 kelas:
       * `Layak_Langsung_Olah`: Tanpa penalti pre-sorting.
       * `Perlu_PreSorting_Cuci`: Layak setelah pencucian/pemilahan awal (dengan estimasi biaya penalti pra-olah dihitung otomatis).
       * `Tidak_Sesuai_Risiko_Kontaminasi`: Tombol `Kunci Kontrak` dinonaktifkan di UI dan ditolak oleh backend (`HTTP 400`) untuk melindungi lini ekstrusi dari kerusakan (misalnya kontaminasi PVC berklorin pada jalur HDPE/PP/PET).
  3. **Penerbitan Digital Product Passport (`/dpp`) & Verifikasi Publik (`/verify/[hash]`)**:
     * Pengolah memilih satu atau beberapa batch berstatus `Dicocokkan`, `Dalam_Pengiriman`, atau `Terolah` yang masih memiliki sisa massa bersih (`available_weight_kg > 0`).
     * Pengolah mengisi nama produk jadi, SKU, berat total produk jadi (kg), serta berapa kg yang dialokasikan dari masing-masing batch sumber.
     * Backend memeriksa Hukum Kekekalan Massa (`alokasi + residu_kontaminan <= berat_input_batch` dan `total_alokasi <= berat_produk_jadi`). Jika lolos, sistem menerbitkan `DPP-2026-XXXX`, menghitung `%` konten daur ulang, mengakumulasi pengurangan CO2e berdasarkan massa teralokasi, menghitung hash kriptografi **SHA-256**, dan mengubah status batch sumber menjadi `Terolah`.
     * Pengolah dapat membuka atau mengunduh **QR Publik** (`/api/dpp/{id}/qr`) yang mengarah langsung ke `/verify/[verification_hash]`.
     * Pada halaman `/verify/[hash]` (didesain responsif tanpa sidebar untuk pemindaian ponsel pembeli B2B/ekspor), sistem menampilkan status `TERVERIFIKASI SHA-256`, diagram 3 tahap *Chain of Custody* (Pabrik Sumber -> Pengolah -> Produk Akhir), rincian perhitungan CO2e per batch, dan analogi bibit pohon / km perjalanan mobil.

### C. POV 3: Auditor Lingkungan & ESG (`environmental_auditor`)

* **Fokus Kerja**: Memastikan tidak ada manipulasi neraca massa (*mass-balance*), memastikan nol kebocoran limbah B3 ke produk daur ulang, memvalidasi pelaporan emisi GRK (Pertek & ESG), serta memverifikasi kesiapan teknologi melalui pengujian laboratorium TKT 3-4.
* **Menu Sidebar**: `Dasbor Audit` (`/`), `Audit Neraca & B3` (`/compliance`), `Verifikasi DPP` (`/dpp`), `Laporan Uji Lab` (`/lab-testing`).
* **Cara Kerja Tiap Fitur**:
  1. **Dasbor Audit (`/`)**:
     * Menampilkan 4 KPI audit: `Audit Kekekalan Massa` (`VALID 100%`), `Emisi GRK Terhindar` (kg CO2e pada DPP & potensi seluruh batch), `Kepatuhan B3 (PP 22/2021)` (`0 kg lolos ke produk DPP`), dan `Uji Verifikasi TKT 3-4` (`X / 4 PASS`).
     * Menampilkan diagram donat `Neraca Massa Global` (`Teralokasi DPP`, `Stok Bersih`, `Residu Kontam`, `Blokir B3`), peringkat reduksi emisi per kategori, ringkasan status 4 pengujian lab TKT 3-4, log pemblokiran limbah B3 beserta alasannya, serta tabel audit *Chain-of-Custody* seluruh DPP lengkap dengan digest SHA-256.
  2. **Laporan Neraca Massa, Faktor Emisi & Ekspor Pertek/ESG (`/compliance`)**:
     * Menyajikan bukti persamaan `Berat_Input_Batch >= Berat_Dialokasikan_DPP + Berat_Residu_Kontaminan` per batch.
     * Menyediakan tab **Faktor Emisi IPCC · EPA · KLHK** secara transparan agar auditor dapat meninjau selisih `EF_Baseline_TPA_Virgin - EF_Proses_Sirkular` untuk ke-8 jenis material.
     * Tombol **Unduh PDF** menghasilkan dokumen laporan lanskap A4 melalui `ReportLab` (lengkap dengan tabel ringkasan, tabel neraca per batch dengan sorotan amber khusus batch B3, metodologi referensi, dan checksum parsial SHA-256). Tombol **Unduh CSV** mengekspor data audit siap olah ke spreadsheet.
  3. **Laboratorium Uji & Verifikasi TKT 3-4 (`/lab-testing`)**:
     * Auditor dapat menjalankan masing-masing suite atau tombol `Jalankan Semua Uji` (`POST /api/lab/run-all`) untuk mengeksekusi 4 pengujian terukur pada runtime:
       * **Uji 1 (`POST /api/lab/run-ml-eval`)**: Evaluasi model `RandomForestClassifier` pada 20% data hold-out (180 sampel tak terlihat), menampilkan Accuracy, Precision, Recall, Macro F1, ROC-AUC, Confusion Matrix 3x3, dan Feature Importance.
       * **Uji 2 (`POST /api/lab/run-math-validation`)**: Menguji 20 skenario kalkulator emisi & kekekalan massa terhadap rumus `Decimal` independen (termasuk batas minimum 0,5 kg, skala 50 ton, B3 bernilai 0, dan penolakan overflow massa).
       * **Uji 3 (`POST /api/lab/run-iot-benchmark`)**: Mengirim 25 payload beban 1,0 kg sampai 50,0 kg melalui HTTP ke `/api/iot/ingest` dan menampilkan kurva linieritas referensi vs terukur, MAE (kg), rata-rata % eror kalibrasi, serta latensi ingest (ms).
       * **Uji 4 (`POST /api/lab/run-load-test`)**: Menjalankan 100 request konkuren asinkron dalam 4 gelombang x 25 request ke endpoint matching AI & DPP, menampilkan success rate (%), throughput (req/s), serta distribusi latensi `p50`, `p95`, dan `p99`.
     * Tombol **PDF** dan **Markdown** mengompilasi hasil keempat pengujian aktual ke dalam paket lampiran proposal TKT 3-4.

---

## 6. Ringkasan Rumus & Parameter Inti

### A. Rumus Jarak, Logistik, & Skor Symbiosis (`symbiosis_matcher.py`)

* **Jarak Haversine** ($R = 6371{,}0088\text{ km}$):
  $$d = 2 R \cdot \operatorname{atan2}\left(\sqrt{a},\,\sqrt{1-a}\right), \quad a = \sin^2\!\left(\frac{\Delta\phi}{2}\right) + \cos\phi_1 \cos\phi_2 \sin^2\!\left(\frac{\Delta\lambda}{2}\right)$$
* **Ongkos Logistik**: $\text{Rp }145.000 + d \times \max(0{,}5,\,\text{berat\_ton}) \times \text{Rp }4.200$
* **Nilai Ekonomi Bersih**: $(\text{massa\_bersih\_kg} \times \text{harga\_beli\_per\_kg}) - \text{ongkos\_logistik} - \text{penalti\_presorting}$
* **Skor Symbiosis Komposit (0-100)**:
  * Kelayakan AI & kecocokan material: maks `40` poin
  * Margin toleransi kontaminan & kadar air: maks `25` poin
  * Kelayakan ekonomi bersih: maks `20` poin
  * Kedekatan jarak logistik ($15 \cdot e^{-d/65}$): maks `15` poin

### B. Tabel Faktor Emisi Karbon (`carbon_calculator.py`)

Rumus baku per batch atau alokasi DPP non-B3:

$$\text{CO}_2\text{e\_Dicegah (kg)} = \text{Massa\_Bersih\_NonB3 (kg)} \times \left(\text{EF}_{\text{Baseline}} - \text{EF}_{\text{Sirkular}}\right)$$

| Material | EF Baseline (kg CO2e/kg) | EF Sirkular (kg CO2e/kg) | EF Dicegah Bersih (kg CO2e/kg) | Referensi Metodologi |
|---|---:|---:|---:|---|
| `HDPE` | 2,15 | 0,57 | **1,58** | US EPA WARM v16 & IPCC 2019 Vol. 5 |
| `PP` | 2,05 | 0,53 | **1,52** | US EPA WARM v16 & IPCC 2019 Vol. 5 |
| `LDPE` | 2,10 | 0,62 | **1,48** | US EPA WARM v16 & Pedoman IGRK KLHK |
| `PET` | 2,55 | 0,72 | **1,83** | US EPA WARM v16 & IPCC 2019 Vol. 5 |
| `PVC` | 2,20 | 0,88 | **1,32** | IPCC 2019 Vol. 5 & VinylPlus LCA |
| `Multilayer_Plastic` | 1,85 | 0,95 | **0,90** | KLHK Co-Processing RDF & IPCC 2006 Vol. 5 |
| `Biomassa_Sekam_Bagasse` | 1,18 | 0,24 | **0,94** | IPCC 2019 Vol. 5 (GWP100=28) & IGRK KLHK |
| `Palet_Kayu_Industri` | 1,35 | 0,23 | **1,12** | US EPA WARM v16 & IPCC 2019 Vol. 5 |

# DRAF PROPOSAL INOVASI TEKNOLOGI

## SIRKULARTRACE: PLATFORM INDUSTRIAL SYMBIOSIS DAN DIGITAL PRODUCT PASSPORT (DPP) BERBASIS KECERDASAN BUATAN SERTA SIMULASI IOT UNTUK KETERTELUSURAN LIMBAH INDUSTRI DAN KEPATUHAN ESG/PERTEK

**Kompetisi:** Sustainable Industry Hack 2026  
**Kategori / Track:** Track 3: Digital Circular Economy  
**Tingkat Kesiapan Teknologi:** Purwarupa Terverifikasi Laboratorium (TKT 3-4)  
**Wilayah Studi Simulasi:** Koridor Industri Surabaya, Gresik, dan Sidoarjo, Jawa Timur  

---

## BAB 1. RINGKASAN EKSEKUTIF

Sektor manufaktur, makanan dan minuman, kemasan, logistik, serta agroindustri di Indonesia menghadapi dua tekanan struktural secara bersamaan: kewajiban kepatuhan pelaporan Persetujuan Teknis (Pertek), neraca limbah, dan reduksi emisi Gas Rumah Kaca (GRK) sesuai PP No. 22 Tahun 2021, serta tingginya pembuangan limbah non-B3 bernilai ekonomi akibat pencatatan yang masih berbasis kertas atau spreadsheet terpisah. Di sisi hilir, industri pengolah dan manufaktur produk daur ulang (papan polimer, komposit kayu-biomassa, maupun bahan bakar alternatif RDF) kesulitan mendapatkan pasokan bahan baku sekunder yang terukur tingkat kontaminasi serta kadar airnya, sekaligus membutuhkan bukti ketertelusuran asal-usul (*chain-of-custody*) untuk menembus rantai pasok B2B dan pasar ekspor.

**SirkularTrace** hadir sebagai purwarupa platform web TKT 3-4 yang menjembatani pabrik penghasil limbah, mitra pengolah daur ulang, dan auditor lingkungan/ESG dalam satu ekosistem berbasis data terstruktur. Platform ini menggabungkan empat kapabilitas inti:

1. **Pencatatan Terkalibrasi & Guardrail K3/B3**: Mengakuisisi data timbangan melalui form tervalidasi maupun webhook IoT (simulasi perangkat ESP32 + Load Cell) dengan penyaringan otomatis terhadap limbah Bahan Berbahaya dan Beracun (B3) agar tidak masuk ke jalur rantai pasok non-B3.
2. **AI Suitability Classifier & Symbiosis Optimizer**: Menggunakan model `RandomForestClassifier` (`scikit-learn`) yang dilatih pada 900 sampel historis realistis berbasis parameter fisika-kimia material, dipadukan dengan perhitungan jarak geografis Haversine, biaya logistik ton-km, penalti pra-olah, serta penjelasan transparan (*Explainable AI*).
3. **Kalkulator Deterministik Neraca Massa & Emisi Karbon (CO2e)**: Menegakkan Hukum Kekekalan Massa (`Berat_Input_Batch >= Berat_Dialokasikan_DPP + Berat_Residu_Kontaminan`) dan menghitung emisi karbon yang dicegah menggunakan faktor emisi terdokumentasi dari US EPA WARM v16, IPCC 2006/2019 Vol. 5, dan Pedoman IGRK KLHK RI, lengkap dengan ekspor PDF (`ReportLab`) dan CSV.
4. **Digital Product Passport (DPP) Berhash SHA-256 & QR Publik**: Menghubungkan satu atau beberapa batch limbah sumber ke produk akhir manufaktur secara matematis, dilengkapi tautan QR publik yang memverifikasi keaslian hash dan alur asal-usul secara langsung di ponsel.

Berdasarkan verifikasi laboratorium TKT 3-4 yang dijalankan langsung pada runtime sistem:
* **Model AI/ML (20% Hold-Out Test, 180 sampel tak terlihat)**: Mencapai **Accuracy 89,44%**, **Macro F1-Score 0,8954**, dan **ROC-AUC (OvR) 0,9817**.
* **Validasi Matematis (20 skenario lintas 8 material & konservasi massa)**: **20/20 skenario lulus** dengan **Max Absolute Error `0,000000 kg`** dan **Mean Relative Error `0,0000%`**.
* **Benchmark Simulasi IoT (25 payload beban 1,0 - 50,0 kg)**: **MAE `0,2632 kg`**, rata-rata eror kalibrasi **`1,029%`**, dan rata-rata latensi ingest **`8,154 ms`**.
* **Uji Konkurensi Sistem (100 request asinkron)**: Tingkat keberhasilan **`100,0%`** dengan throughput **`7,02 req/detik`**.
* **Automated QA Suite (`pytest`)**: **7/7 skenario E2E, boundary guardrail, dan lab TKT lulus penuh**.

---

## BAB 2. LATAR BELAKANG & ANALISIS PERMASALAHAN INDUSTRI

### 2.1 Permasalahan di Hulu: Pabrik Penghasil Limbah

Pada kawasan industri padat seperti Koridor Surabaya (Rungkut SIER, Tanjung Perak), Sidoarjo (Berbek, Krian, Tarik), dan Gresik (Kawasan Industri Gresik, Kebomas), limbah padat non-B3 seperti scrap kemasan HDPE/PP, PET afkir, film LDPE, multilayer laminasi, palet kayu industri, serta sekam padi dan ampas tebu (*bagasse*) dihasilkan setiap hari dalam volume tonase besar. Namun operasional pencatatan di banyak fasilitas masih menghadapi empat kendala:

1. **Data Terputus dan Manual**: Berat limbah dicatat di buku log pos timbang atau spreadsheet lokal yang terpisah dari bagian K3/Lingkungan dan tim logistik, sehingga menyulitkan penyusunan neraca limbah berkala untuk laporan Pertek dan audit ESG korporasi.
2. **Kontaminasi Lintas-Material dan Risiko K3/B3**: Pencampuran plastik poliolefin (HDPE/PP) dengan PVC berklorin, kadar air berlebih, atau residu wadah bahan kimia pembersih industri menyebabkan nilai jual anjlok dan berisiko melanggar regulasi pemisahan limbah B3 (PP No. 22 Tahun 2021).
3. **Kurangnya Visibilitas Pengolah Terdekat**: Pabrik tidak mengetahui pengolah mana yang lini produksinya cocok dengan tingkat kemurnian batch yang ada serta apakah biaya angkutnya masih menguntungkan secara ekonomi.
4. **Ketiadaan Bukti Kuantifikasi Emisi Karbon**: Upaya pengalihan limbah dari TPA sering tidak terkonversi menjadi metrik kg CO2e yang dapat dipertanggungjawabkan secara metodologis.

### 2.2 Permasalahan di Hilir: Mitra Pengolah Daur Ulang & Pasar Ekspor

Perusahaan pengolah bahan baku sekunder membutuhkan kontinuitas suplai yang memenuhi batas toleransi mesin ekstrusi, pencucian, atau pencetakan komposit. Masalah utamanya meliputi:

1. **Ketidakpastian Kemurnian Bahan Baku**: Kadar kontaminan dan kadar air yang melebihi ambang mesin menimbulkan biaya pre-sorting/pengeringan tak terduga atau kerusakan *screw* ekstruder (misalnya degradasi asam klorida dari kontaminasi PVC).
2. **Tuntutan Ketertelusuran Pasar B2B & Ekspor**: Pembeli produk furnitur polimer, panel konstruksi komposit WPC, dan kemasan sekunder semakin mensyaratkan bukti asal-usul bahan daur ulang (*chain-of-custody*) yang tidak dapat dipalsukan (*double counting* klaim konten daur ulang) seiring penerapan standar pengadaan hijau dan kerangka Digital Product Passport (DPP).

### 2.3 Kesenjangan Solusi Eksisting

Platform pengelolaan limbah atau marketplace rongsok konvensional umumnya hanya bertindak sebagai papan iklan harga per kilogram tanpa: (a) klasifikasi kelayakan teknis berbasis pembelajaran mesin, (b) optimasi biaya logistik spasial berbasis jarak dan tonase, (c) mekanisme kekekalan massa untuk mencegah klaim berulang pada paspor produk, serta (d) verifikasi laboratorium terukur pada tingkat TKT 3-4. SirkularTrace menutup seluruh kesenjangan tersebut dalam satu arsitektur terpadu.

---

## BAB 3. SOLUSI INOVATIF: SIRKULARTRACE

SirkularTrace dirancang sebagai buku besar sirkularitas multi-peran (*multi-POV workbench*) yang menyesuaikan alur antarmuka dan kueri data berdasarkan peran pengguna:

| Peran (POV) | Fokus Operasional Utama | Fitur & Keluaran Kunci |
|---|---|---|
| **1. Pabrik Penghasil Limbah** | Pencatatan timbulan, kendali K3/B3, dan penyaluran ke mitra terdekat | Input batch manual, simulator webhook IoT ESP32, blokir otomatis B3, cetak QR batch, kunci kontrak simbiosis |
| **2. Mitra Pengolah / Daur Ulang** | Seleksi bahan baku layak olah, pemantauan kapasitas bulanan, dan sertifikasi produk | Evaluasi AI 3 kelas + Haversine, penolakan risiko kontaminasi tinggi, penerbitan DPP multi-batch + QR publik SHA-256 |
| **3. Auditor Lingkungan & ESG** | Audit kekekalan massa, verifikasi kepatuhan B3, dan validasi metodologi ilmiah | Audit persamaan massa, tabel faktor emisi IPCC/EPA/KLHK, ekspor laporan PDF Pertek & CSV, konsol 4 uji lab TKT 3-4 |

Selain ketiga peran internal di atas, SirkularTrace menyediakan **Portal Verifikasi Publik (`/verify/[hash]`)** yang dapat diakses siapa pun melalui pemindaian QR Code produk jadi tanpa memerlukan login, sehingga pembeli B2B, auditor eksternal, atau konsumen akhir dapat memverifikasi asal-usul limbah dan jejak karbon produk tersebut.

### Diagram Alur Sistem End-to-End

```mermaid
flowchart TD
    A["Intake Limbah: Form Manual / Webhook IoT ESP32"] --> B{"Guardrail K3 & B3 (PP 22/2021)"}
    B -->|"Terindikasi B3"| C["Blokir Marketplace & DPP: Arahkan ke Pengelola B3 Berizin"]
    B -->|"Non-B3 Valid"| D["Terbit Kode Batch & QR Token"]
    D --> E["Mesin AI RandomForest + Jarak Haversine + Ekonomi Bersih"]
    E --> F{"Kelas Kelayakan"}
    F -->|"Tidak Sesuai / Risiko Kontaminasi"| G["Kunci Kontrak Ditolak Otomatis"]
    F -->|"Layak Langsung / Perlu Pre-Sorting"| H["Kunci Kontrak Simbiosis (Status: Dicocokkan)"]
    H --> I["Alokasi Massa ke DPP + Cek Hukum Kekekalan Massa"]
    I --> J["Terbit DPP + Hash SHA-256 + QR Publik (/verify/hash)"]
    D --> K["Kalkulator Neraca & CO2e -> Ekspor PDF Pertek & CSV"]
    I --> K
```

---

## BAB 4. METODOLOGI TEKNIS, KECERDASAN BUATAN, DAN KETERTELUSURAN

### 4.1 Arsitektur Perangkat Lunak & Skema Basis Data Ketat

Purwarupa dibangun dalam satu repositori monorepo lokal untuk memastikan portabilitas dan reproduktifitas uji:

* **Backend (`/backend`)**: Python 3.12, FastAPI, SQLAlchemy ORM dengan SQLite (`sirkulartrace.db` mode jurnal `WAL`, `busy_timeout=30000`, `foreign_keys=ON`), Pydantic v2, `scikit-learn`, `pandas`, `numpy`, `qrcode[pil]`, `reportlab`, `pytest`, dan `httpx`.
* **Frontend (`/frontend`)**: Next.js 15 (App Router, TypeScript), Tailwind CSS, `Inter Variable` font lokal (`@fontsource-variable/inter`), Lucide Icons, dan Recharts untuk visualisasi area chart, donut chart, kurva kalibrasi IoT, dan matriks evaluasi.

Basis data relasional terdiri atas 8 tabel tervalidasi ketat (`backend/app/models.py`):
1. `organizations`: Menyimpan entitas penghasil, pengolah, dan auditor beserta koordinat geografis (`latitude`, `longitude`) dan nomor izin `pertek_license_no`.
2. `waste_batches`: Menyimpan batch limbah (`weight_kg > 0`, `contamination_pct` dan `moisture_pct` `0-100%`), bentuk fisik, sumber intake, status siklus hidup (`Tercatat` -> `Dicocokkan` -> `Dalam_Pengiriman` -> `Terolah`), flag `is_b3_flagged`, dan `qr_token`.
3. `processor_demands`: Menyimpan spesifikasi lini pengolah (jenis material diterima, batas maks kontaminan dan kadar air, kapasitas bulanan kg, harga beli per kg, biaya olah per kg).
4. `symbiosis_matches`: Menyimpan skor prediksi AI, confidence, jarak Haversine, biaya logistik, nilai bersih, CO2e dicegah, JSON penjelasan fitur, dan status kontrak `is_locked`.
5. `digital_product_passports`: Menyimpan paspor produk jadi beserta `recycled_content_pct`, `total_co2e_avoided_kg`, dan digest `verification_hash` SHA-256 sepanjang 64 karakter heksadesimal.
6. `dpp_batch_links`: Tabel relasi many-to-many yang mencatat `allocated_weight_kg` dari tiap batch sumber ke DPP dengan `UniqueConstraint(dpp_id, batch_id)` sehingga alokasi berulang terhitung presisi.
7. `iot_telemetry_logs`: Menyimpan log mentah webhook IoT, `reference_weight_kg`, `measured_weight_kg`, `calibration_error_pct`, dan `ingest_latency_ms`.
8. `lab_test_runs`: Menyimpan rekaman permanen setiap eksekusi pengujian TKT 3-4 (`run_code`, `status`, dan `summary_metrics_json`).

### 4.2 Webhook Simulasi Timbangan IoT & Guardrail K3/B3

Endpoint `POST /api/iot/ingest` menerima paket telemetri JSON dari perangkat penimbangan (disimulasikan sebagai unit ESP32 + Load Cell). Server menghitung selisih kalibrasi relatif terhadap beban acuan (jika tersedia) serta mencatat `ingest_latency_ms` dalam milidetik sebelum menyimpannya ke `iot_telemetry_logs`. Operator dapat mengonversi log tersebut menjadi batch limbah berstatus `IoT_Weighing_Webhook`.

Untuk kepatuhan keselamatan kerja dan regulasi lingkungan, modul `detect_b3_guardrail` memeriksa baik tanda eksplisit `is_b3_flagged` maupun kata kunci bahaya pada catatan inspeksi (`b3`, `oli bekas`, `pelarut`, `solvent`, `asam kuat`, `korosif`, `beracun`, `limbah medis`, `sludge b3`, `pestisida`, `logam berat`). Batch yang terdeteksi B3 otomatis diblokir dari pencocokan marketplace (`HTTP 400`), ditolak jika dialokasikan ke DPP (`HTTP 400`), dan diberi nilai kredit pengurangan emisi sirkular non-B3 sebesar `0 kg CO2e`.

### 4.3 Mesin Deeptech: AI Suitability Classifier (`RandomForestClassifier`)

Berbeda dari aturan statis sederhana, SirkularTrace melatih model klasifikasi multi-kelas menggunakan `scikit-learn` (`RandomForestClassifier(n_estimators=180, max_depth=12, min_samples_leaf=2, class_weight="balanced", random_state=42)`):

1. **Generator Dataset Domain (900 Sampel Historis)**: Dibuat dalam `backend/app/ml/dataset_generator.py` dan disimpan ke `backend/data/synthetic_waste_training_data.csv`. Aturan pelabelan merepresentasikan fisika-kimia pemrosesan polimer dan biomassa (kecocokan keluarga material, toleransi kontaminan dan kadar air, bentuk fisik `Campuran_Kotor`, serta risiko klorin dari PVC pada lini HDPE/PP/PET) dengan penambahan *sampling variance* realistis (`+-1,35%` untuk kontaminasi dan `+-1,80%` untuk kadar air) agar batas antarkelas mencerminkan ketidakpastian uji lapangan dan tidak menghasilkan pemisahan trivial `100%`.
2. **Protokol Strict Split 80/20**: Dataset dipisahkan secara terstratifikasi (`train_test_split(..., test_size=0.20, stratify=y, random_state=42)`) menjadi **720 sampel latih** dan **180 sampel uji hold-out** sebelum melakukan fitting `SimpleImputer`, `StandardScaler`, dan `OneHotEncoder` guna mencegah *data leakage* sepenuhnya.
3. **Explainable AI (Feature Drivers)**: Setiap prediksi menghasilkan label kelas kelayakan, probabilitas per kelas (`ml_confidence`), serta daftar faktor pendorong (`Positif`, `Moderat`, atau `Negatif`) berdasarkan margin toleransi kontaminan, margin kadar air, kecocokan polimer, bentuk fisik, dan risiko klorin PVC.

### 4.4 Mesin Optimasi Spasial-Ekonomi Industrial Symbiosis

Setiap pasangan batch dan permintaan pengolah dievaluasi dengan persamaan terbuka (`backend/app/ml/symbiosis_matcher.py`):

* **Jarak Geografis Haversine**: Menghitung jarak lingkaran besar antara koordinat pabrik penghasil dan fasilitas pengolah menggunakan radius bumi rata-rata $R = 6371{,}0088\text{ km}$.
* **Estimasi Biaya Logistik**:
  $$\text{Biaya\_Logistik (Rp)} = 145.000 + d_{\text{km}} \times \max\!\left(0{,}5,\;\frac{\text{berat\_kg}}{1000}\right) \times 4.200$$
* **Nilai Ekonomi Bersih**:
  $$\text{Nilai\_Bersih (Rp)} = (\text{massa\_bersih\_kg} \times \text{harga\_unit\_per\_kg}) - \text{Biaya\_Logistik} - \text{Penalti\_PreSorting}$$
  di mana penalti pre-sorting bernilai `Rp 0` untuk kelas `Layak_Langsung_Olah` dan meningkat secara proporsional terhadap biaya olah pengolah serta kelebihan kadar kontaminan dan kadar air untuk kelas `Perlu_PreSorting_Cuci`.
* **Skor Symbiosis Komposit (0-100)**: Penjumlahan terukur dari empat komponen: Kelayakan AI & kecocokan material (maks 40), margin kemurnian & kadar air (maks 25), kelayakan ekonomi bersih (maks 20), dan kedekatan logistik $15 \cdot \exp(-d_{\text{km}} / 65)$ (maks 15).

### 4.5 Kalkulator Deterministik Neraca Massa & Emisi Karbon (CO2e)

Modul terpusat `backend/app/services/carbon_calculator.py` menegakkan **Hukum Kekekalan Massa** pada setiap pembacaan maupun penulisan transaksi:

$$\text{Massa\_Input\_Batch} = \text{Massa\_Bersih\_Dapat\_Didaur\_Ulang} + \text{Massa\_Residu\_Kontaminan}$$
$$\text{Massa\_Input\_Batch} \ge \text{Total\_Massa\_Dialokasikan\_DPP} + \text{Massa\_Residu\_Kontaminan}$$

Pengurangan emisi karbon dihitung sebagai selisih antara emisi baseline (pembuangan ke TPA/*open dumping* ditambah substitusi produksi bahan baku murni) dan emisi proses daur ulang/sirkular:

$$\text{CO}_2\text{e\_Avoided (kg)} = \text{Massa\_Bersih\_NonB3 (kg)} \times \left(\text{EF}_{\text{Baseline}} - \text{EF}_{\text{Sirkular}}\right)$$

| Kategori Material | EF Baseline (kg CO2e/kg) | EF Sirkular (kg CO2e/kg) | EF Dicegah Bersih (kg CO2e/kg) | Jalur Sirkular | Referensi Metodologi |
|---|---:|---:|---:|---|---|
| **HDPE** | 2,15 | 0,57 | **1,58** | Ekstrusi pelet/papan polimer | US EPA WARM v16 & IPCC 2019 Vol. 5 |
| **PP** | 2,05 | 0,53 | **1,52** | Pencacahan flake & injeksi | US EPA WARM v16 & IPCC 2019 Vol. 5 |
| **LDPE** | 2,10 | 0,62 | **1,48** | Pencucian & re-pelletizing film | US EPA WARM v16 & Pedoman IGRK KLHK |
| **PET** | 2,55 | 0,72 | **1,83** | Hot-wash flake rPET industri | US EPA WARM v16 & IPCC 2019 Vol. 5 |
| **PVC** | 2,20 | 0,88 | **1,32** | Daur ulang profil kaku terpisah | IPCC 2019 Vol. 5 & VinylPlus LCA |
| **Multilayer Plastic** | 1,85 | 0,95 | **0,90** | Papan tekan panas / RDF | KLHK Co-Processing RDF & IPCC 2006 Vol. 5 |
| **Biomassa (Sekam/Bagasse)** | 1,18 | 0,24 | **0,94** | Serat komposit bio-polimer | IPCC 2019 Vol. 5 (CH4 GWP100=28) & KLHK |
| **Palet Kayu Industri** | 1,35 | 0,23 | **1,12** | Rekondisi & serat komposit WPC | US EPA WARM v16 & IPCC 2019 Vol. 5 |

Ekuivalensi dampak yang ditampilkan pada halaman verifikasi publik dihitung transparan dengan faktor konversi US EPA Greenhouse Gas Equivalencies Calculator: `21,77 kg CO2e` per bibit pohon yang tumbuh selama 10 tahun dan `0,192 kg CO2e/km` untuk mobil penumpang berbahan bakar bensin rata-rata.

### 4.6 Digital Product Passport (DPP) & Sidik Jari SHA-256

Saat pengolah menerbitkan DPP dari satu atau beberapa batch yang sudah berstatus `Dicocokkan`, `Dalam_Pengiriman`, atau `Terolah`, sistem menyusun string kanonis berisi kode DPP, SKU, ID pengolah, berat total produk, persentase konten daur ulang, total CO2e, daftar alokasi `batch_code:berat`, serta stempel waktu UTC, lalu menghasilkan **SHA-256 Digest** sepanjang 64 karakter heksadesimal. Digest ini dikodekan menjadi QR Code PNG/SVG menuju `/verify/[hash]`.

---

## BAB 5. IMPLEMENTASI SIMULASI EKOSISTEM JAWA TIMUR (TKT 3-4)

Untuk merepresentasikan klaster industri nyata secara realistis pada tahap purwarupa laboratorium, seeder otomatis mengisi basis data awal dengan 8 organisasi di koridor Surabaya, Gresik, dan Sidoarjo (seluruhnya diberi label eksplisit `Simulasi Lab`):

1. **4 Pabrik Penghasil Limbah**: *PT Tirta Kemasan Nusantara* (Surabaya, Rungkut Industri), *PT Boga Sari Rasa Jatim* (Sidoarjo, Berbek Industri), *PT Pelabuhan Logistik Tanjung Perak* (Surabaya, Tanjung Perak), dan *PT Agro Tebu & Padi Brantas* (Sidoarjo, Krian).
2. **3 Mitra Pengolah Daur Ulang**: *PT Polimer Sirkular Gresik* (Gresik, jalur HDPE/PP/PET), *PT Komposit Biomassa Jawa Timur* (Sidoarjo Tarik, jalur Biomassa/Palet Kayu/PP), dan *PT Energi Sirkular Kebomas* (Gresik, jalur Multilayer/LDPE).
3. **1 Auditor Lingkungan & ESG**: *Unit Verifikasi Lingkungan & ESG Jatim* (Surabaya, Gayungan).

### Kondisi Awal Neraca Terukur dari Data Seed Simulasi

Dari 12 batch awal, 8 spesifikasi permintaan aktif (total kapasitas olah terpasang `353.000 kg/bulan`), 6 kontrak simbiosis terkunci, dan 2 Digital Product Passport awal yang sudah diterbitkan (`DPP-2026-0001` *Panel Polimer Daur Ulang 120x240cm* dengan `96,77%` konten daur ulang dan `2.334,0 kg CO2e` dicegah; serta `DPP-2026-0002` *Papan Decking Komposit Kayu-Biomassa WPC 300cm* dengan `94,83%` konten daur ulang dan `2.928,0 kg CO2e` dicegah), sistem menghasilkan neraca awal aktual sebagai berikut:

| Metrik Ekosistem Simulasi Awal | Nilai Aktual Terukur Runtime |
|---|---:|
| Total Batch Tercatat (Non-B3 + B3) | 12 batch (11 Non-B3 + 1 Blokir B3) |
| Total Input Limbah Non-B3 | 14.100,00 kg |
| Total Limbah Teralihkan (Kontrak Aktif) | 9.028,29 kg |
| Total Massa Terserap ke Produk DPP | 4.250,00 kg |
| Total Residu Kontaminan Terhitung | 856,12 kg |
| Sisa Stok Bersih Siap Alokasi DPP | 8.993,88 kg |
| Limbah B3 Terisolasi Guardrail K3/B3 | 320,00 kg (1 batch, `0 kg` lolos ke DPP) |
| Status Audit Hukum Kekekalan Massa | `VALID` (`4.250,00 + 856,12 <= 14.100,00`) |
| Nilai Ekonomi Sirkular Bersih | Rp 33.310.136 |
| Emisi CO2e Dicegah (Kontrak Simbiosis Aktif) | 11.274,28 kg CO2e |
| Emisi CO2e Terverifikasi di Paspor DPP | 5.262,00 kg CO2e (setara `241,71` bibit pohon 10 thn atau `27.406,2 km` mobil) |

---

## BAB 6. HASIL PENGUJIAN & VERIFIKASI LABORATORIUM TKT 3-4

Seluruh angka pengujian pada bab ini diperoleh dari eksekusi aktual modul `/api/lab/*` dan suite `pytest` terhadap kode purwarupa terkini tanpa modifikasi manual.

### 6.1 Uji 1: Evaluasi Performa Model AI/ML (20% Hold-Out Test)

Model `RandomForestClassifier` dilatih pada `720` sampel dan dievaluasi pada `180` sampel hold-out (`random_state=42`, stratifikasi berimbang) yang tidak pernah dilihat selama pelatihan maupun fitting scaler/encoder:

| Metrik Evaluasi Hold-Out (n = 180) | Nilai Aktual |
|---|---:|
| **Accuracy** | **89,44%** (`0,8944`) |
| **Macro Precision** | **0,8979** |
| **Macro Recall** | **0,8972** |
| **Macro F1-Score** | **0,8954** |
| **ROC-AUC (One-vs-Rest Macro)** | **0,9817** |

**Confusion Matrix 3x3 (Baris = Aktual, Kolom = Prediksi):**

| Aktual \ Prediksi | Layak Langsung Olah | Perlu Pre-Sorting & Cuci | Tidak Sesuai (Risiko Kontaminasi) | Precision | Recall | F1-Score | Support |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Layak Langsung Olah** | **53** | 2 | 0 | 0,8548 | 0,9636 | 0,9060 | 55 |
| **Perlu Pre-Sorting & Cuci** | 8 | **54** | 1 | 0,8571 | 0,8571 | 0,8571 | 63 |
| **Tidak Sesuai (Risiko Kontaminasi)** | 1 | 7 | **54** | 0,9818 | 0,8710 | 0,9231 | 62 |

**Analisis Ilmiah Hasil Evaluasi:**
* Model mencatat **Precision `0,9818` pada kelas `Tidak_Sesuai_Risiko_Kontaminasi`** dan **Recall `0,9636` pada kelas `Layak_Langsung_Olah`**, dengan hanya `1` sampel risiko kontaminasi tinggi dari `62` kasus yang salah masuk sebagai layak langsung.
* **Kontributor Fitur Teratas**: Margin Toleransi Kadar Air (`23,79%`), Margin Toleransi Kontaminan (`22,33%`), Kadar Kontaminan Batch (`18,07%`), Kadar Air Batch (`13,77%`), Bentuk Fisik Limbah (`4,05%`), dan Indikator Risiko Klorin/PVC (`3,81%`).
* **Perbandingan Baseline**: Dummy Majority Classifier mencatat akurasi `35,00%`, sedangkan Logistic Regression pada fitur yang sama mencapai `91,67%` (`Macro F1 0,9182`). Logistic Regression unggul tipis (`+2,22%`) pada data ini karena rekayasa fitur margin (`demand_max - batch_value`) sudah melinearisasi sebagian besar batas keputusan, sementara RandomForest memberikan probabilitas pemeringkatan non-linear yang kuat (`ROC-AUC 0,9817`) ketika menangani interaksi antara jenis polimer, bentuk fisik, dan risiko PVC.

### 6.2 Uji 2: Validasi Matematis Kalkulator Neraca Massa & Emisi CO2e

Sebanyak **20 skenario uji deterministik** (`S01` hingga `S20`) dijalankan untuk membandingkan keluaran fungsi produksi terhadap implementasi persamaan `Decimal` presisi tinggi independen, meliputi seluruh 8 material, batas berat minimum (`0,5 kg`), skala besar (`50.000 kg`), kontaminasi `0%`, `45%`, hingga `100%`, skenario B3 (`0 kg` emisi sirkular), serta skenario pelanggaran alokasi massa (`S20: 950 kg alokasi + 100 kg residu > 1000 kg input`):

* **Skenario Lulus Konservasi Massa**: **20 / 20 (`PASS`)**
* **Max Absolute Error**: **`0,000000 kg`** (ambang batas `< 1e-6`)
* **Mean Relative Error**: **`0,0000%`**
* **Waktu Eksekusi**: **`1,67 ms`**

### 6.3 Uji 3: Bench-Scale Simulasi Timbangan IoT & Latensi

Sebanyak **25 paket payload** dengan rentang beban referensi merata antara `1,00 kg` hingga `50,00 kg` dan simulasi *load-cell jitter* `+-0,50%` hingga `+-1,50%` dikirim melalui HTTP client ke endpoint `POST /api/iot/ingest`:

* **Total Payload Teruji**: **25 / 25 (`PASS`)**
* **Mean Absolute Error (MAE)**: **`0,2632 kg`**
* **Rata-rata Eror Kalibrasi**: **`1,029%`** (maksimum terukur `1,47%`)
* **Rata-rata Latensi Ingest Backend**: **`8,154 ms`**
* **Rata-rata HTTP Roundtrip**: **`15,058 ms`** (**p95 Roundtrip: `22,921 ms`**)

### 6.4 Uji 4: Uji Performa & Beban Konkurensi Sistem (100 Request)

Pengujian asinkron mengirimkan **100 request konkuren** dalam **4 gelombang x 25 request serentak** dengan bauran `25% POST /api/matching/recommend/{batch_id}`, `25% GET /api/matching/batch/{batch_id}`, `25% GET /api/verify/{hash}`, dan `25% GET /api/dpp` di atas SQLite mode WAL:

* **Total Request & Success Rate**: **100 / 100 sukses (`100,0%` tanpa `SQLITE_BUSY` atau HTTP 5xx)**
* **Durasi Total Pengujian**: **`14,25 detik`**
* **Throughput Terukur**: **`7,02 req/detik`**
* **Distribusi Latensi**: Rata-rata `1.810,57 ms` | **p50: `1.484,04 ms`** | **p95: `3.883,21 ms`** | **p99: `3.930,89 ms`** (mencakup komputasi inferensi `RandomForestClassifier` + penulisan transaksional SQLite secara paralel).

### 6.5 Verifikasi Automated Test Suite & Build Produksi

* **Backend `pytest`**: **7 / 7 test suite lulus (`PASS`)** mencakup `test_e2e_workflow.py` (alur penuh termasuk filter 3 POV dasbor), `test_guardrails_and_boundary.py` (validasi batas input, pemblokiran B3, dan pencegahan overflow massa pada alokasi DPP bertahap), serta `test_lab_tkt_metrics.py`.
* **Frontend TypeScript & Next.js**: `tsc --noEmit` dan `next build` selesai dengan **0 galat** untuk seluruh 7 halaman aplikasi (`/`, `/batches`, `/matching`, `/compliance`, `/dpp`, `/verify/[hash]`, `/lab-testing`).

---

## BAB 7. ANALISIS DAMPAK ESG, KELAYAKAN EKONOMI, DAN MODEL BISNIS

### 7.1 Dampak Lingkungan, Keselamatan Kerja (K3), dan Ekonomi

1. **Dampak Dekarbonisasi Terukur**: Mengalihkan aliran limbah plastik rigid, film, kayu palet, dan biomassa dari penimbunan terbuka mencegah pembentukan gas metana anaerobik ($GWP_{100} = 28$) sekaligus mensubstitusi bahan baku resin murni. Pada simulasi klaster awal saja (`14,1 ton` input non-B3), potensi pengurangan emisi tercatat mencapai **`16.589,34 kg CO2e`**.
2. **Dampak K3 & Kepatuhan Regulasi**: Guardrail B3 mencegah risiko paparan bahan berbahaya kimia/pelarut masuk ke fasilitas daur ulang mekanis yang tidak memiliki izin pengolah B3, sekaligus membantu pabrik menjaga kepatuhan PP No. 22 Tahun 2021 dan dokumen Pertek.
3. **Dampak Ekonomi Sirkular**: Dengan memadukan jarak terdekat (koridor Surabaya-Gresik-Sidoarjo) dan memilah kelas kelayakan sebelum pengiriman, pabrik mengonversi biaya pembuangan menjadi pendapatan material bersih (`Rp 33,31 juta` pada 6 kontrak simulasi awal) sementara pengolah menekan biaya pengadaan dan limbah proses.

### 7.2 Skema Model Bisnis B2B

Untuk keberlanjutan komersial pasca-inkubasi, SirkularTrace dirancang dengan tiga aliran pendapatan bertahap:
1. **Langganan SaaS Fasilitas (B2B Tiered)**: Paket bulanan untuk pabrik penghasil limbah (pencatatan timbangan IoT, laporan neraca Pertek otomatis, guardrail B3).
2. **Biaya Transaksi & Sertifikasi DPP**: Biaya per lot Digital Product Passport yang diterbitkan pengolah untuk kebutuhan audit rantai pasok B2B dan pembeli ekspor.
3. **Layanan Integrasi Enterprise & Auditor**: Akses API ERP/SAP/timbangan jembatan timbang (*weighbridge*) skala besar dan modul verifikasi multi-pabrik untuk lembaga sertifikasi atau asosiasi kawasan industri.

---

## BAB 8. PETA JALAN PENGEMBANGAN (TKT 3-4 MENUJU TKT 7-9) & MITIGASI RISIKO

### 8.1 Peta Jalan Implementasi

| Fase | Target TKT | Fokus Pengembangan & Validasi |
|---|---|---|
| **Fase 1 (Selesai)** | **TKT 3-4** | Purwarupa monorepo web lengkap, skema relasional 8 tabel, model `RandomForestClassifier` 80/20 hold-out, kalkulator CO2e deterministik, DPP SHA-256, dan 4 benchmark lab terukur. |
| **Fase 2 (Bulan 1-4)** | **TKT 5-6** | Uji coba lapangan (*pilot project*) di 2-3 pabrik kawasan industri SIER Surabaya / Gresik dengan perangkat keras jembatan timbang ESP32/RS-232 fisik, pengumpulan data uji laboratorium kualitas polimer nyata untuk kalibrasi ulang dan *benchmark* model ML (membandingkan Logistic Regression, RandomForest, dan Gradient Boosting pada data lapangan riil). |
| **Fase 3 (Bulan 5-12)** | **TKT 7-9** | Migrasi basis data produksi ke PostgreSQL terkelola, integrasi API pelaporan Pertek/ESG standar industri, integrasi armada logistik pihak ketiga untuk pelacakan pengiriman waktu nyata, dan komersialisasi koridor industri Jawa Timur serta nasional. |

### 8.2 Analisis Risiko & Strategi Mitigasi

| Risiko Utama | Dampak | Mitigasi Teknis & Operasional di SirkularTrace |
|---|---|---|
| **Perbedaan kondisi limbah riil vs data latih sintetis** | Pergeseran akurasi prediksi kelayakan AI saat di lapangan | Pipeline `ColumnTransformer` + `joblib` dirancang modular untuk dilatih ulang secara bertahap menggunakan hasil inspeksi aktual pengolah pada Fase 2, tetap menjaga penolakan keras pada kelas berisiko tinggi. |
| **Klaim ganda (*double counting*) konten daur ulang** | Hilangnya kepercayaan pembeli B2B terhadap DPP | Validasi Hukum Kekekalan Massa berbasis `dpp_batch_links` di backend menolak alokasi melebihi stok bersih tersedia secara transaksional. |
| **Limbah B3 tercampur dalam lot non-B3** | Risiko K3 di pabrik pengolah & sanksi hukum | Lapisan ganda *guardrail* (flag eksplisit + deteksi kata kunci kimia) memutus akses batch B3 dari jalur marketplace dan penerbitan DPP. |
| **Keterbatasan konkurensi tulis pada SQLite** | Galat tulis saat trafik puncak | Purwarupa menerapkan `PRAGMA journal_mode=WAL`, `busy_timeout=30000`, serta write-lock serialisasi singkat pada matching AI sehingga lulus 100 request konkuren tanpa gagal; fase produksi TKT 7+ beralih ke PostgreSQL. |

---

## BAB 9. PENUTUP & DAFTAR ARTEFAK PURWARUPA

Purwarupa **SirkularTrace** membuktikan bahwa integrasi teknologi kecerdasan buatan (*explainable classification*), optimasi logistik spasial Haversine, akuntansi karbon deterministik berbasis hukum kekekalan massa, dan Digital Product Passport berbasis SHA-256 dapat beroperasi dalam satu sistem terpadu yang terukur secara ilmiah pada tingkat TKT 3-4. Seluruh kode sumber, dataset latih, artefak model, skrip peluncur satu perintah, serta pengujian otomatis tersedia di repositori proyek untuk diverifikasi langsung oleh dewan juri.

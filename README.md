# SirkularTrace: Platform Industrial Symbiosis & Digital Product Passport (DPP)

Purwarupa **TKT 3-4 (Tingkat Kesiapan Teknologi 3-4)** untuk kompetisi **Sustainable Industry Hack 2026 (Track 3: Digital Circular Economy)**.

SirkularTrace menghubungkan pabrik penghasil limbah industri non-B3 dengan mitra pengolah daur ulang melalui klasifikasi kelayakan material berbasis Machine Learning (`RandomForestClassifier`), optimasi jarak logistik Haversine, pencatatan neraca kekekalan massa untuk kepatuhan Persetujuan Teknis (Pertek) dan ESG, serta penerbitan **Digital Product Passport (DPP)** berhash kriptografi SHA-256 yang dapat diverifikasi publik melalui pemindaian QR Code.

## 1. Prinsip Integritas Teknis

1. **Nol Angka Rekayasa**: Seluruh metrik evaluasi ML (Accuracy, Precision, Recall, F1, ROC-AUC, Confusion Matrix 3x3), perhitungan jarak Haversine, nilai ekonomi bersih, pengurangan emisi CO2e, ekspor PDF ReportLab, dan pengujian konkurensi asinkron dihitung secara aktual pada runtime.
2. **Transparansi Data Simulasi**: Data awal ekosistem industri koridor Surabaya, Gresik, dan Sidoarjo ditandai secara eksplisit di antarmuka maupun laporan PDF sebagai `Data Simulasi Laboratorium (TKT 3-4)`.
3. **Kepatuhan K3/B3 & Kekekalan Massa**:
   - Batch limbah yang terindikasi mengandung Bahan Berbahaya dan Beracun (B3) otomatis diblokir dari jalur marketplace non-B3 sesuai PP No. 22 Tahun 2021.
   - Alokasi massa ke Digital Product Passport memvalidasi persamaan `Berat_Input_Batch >= Berat_Dialokasikan_DPP + Berat_Residu_Kontaminan`.

## 2. Arsitektur Monorepo

```text
hackathon/
├── DESIGN.md                         # Sistem desain, rasio kontras WCAG AA, dan alasan keputusan UI
├── README.md                         # Dokumentasi arsitektur, instalasi, dan pengujian lab
├── docs/
│   ├── KONSEP_ARSITEKTUR_DAN_CARA_KERJA_SIRKULARTRACE.md   # Konsep sistem & cara kerja detail 3 POV
│   ├── KONSEP_ARSITEKTUR_DAN_CARA_KERJA_SIRKULARTRACE.pdf  # Versi PDF dokumentasi konsep & 3 POV
│   ├── DRAFT_PROPOSAL_SIRKULARTRACE_2026.md                # Draf lengkap proposal Sustainable Industry Hack 2026
│   ├── DRAFT_PROPOSAL_SIRKULARTRACE_2026.pdf               # Versi PDF siap cetak draf proposal lomba
│   └── build_pdfs.py                                       # Generator PDF deterministik (ReportLab) dari Markdown
├── start.ps1                         # Skrip peluncur satu perintah untuk Windows PowerShell
├── start.sh                          # Skrip peluncur satu perintah untuk Linux / macOS
├── backend/                          # Python 3.11+, FastAPI, SQLAlchemy + SQLite WAL, scikit-learn, ReportLab
│   ├── app/
│   │   ├── main.py                   # Entrypoint API, inisialisasi artefak ML & seeder Jawa Timur
│   │   ├── database.py               # Konfigurasi SQLite WAL & foreign key enforcement
│   │   ├── models.py                 # 8 tabel relasional ketat (Organizations, Batches, Demands, Matches, DPPs, Links, IoT, LabRuns)
│   │   ├── schemas.py                # Validasi batas input Pydantic v2
│   │   ├── ml/                       # Generator 900 sampel historis, RandomForest 80/20 hold-out, Haversine Symbiosis
│   │   ├── services/                 # Kalkulator karbon (EPA WARM v16 / IPCC / KLHK), QR PNG/SVG, PDF ReportLab, Runner Lab TKT 3-4
│   │   └── routers/                  # Endpoint REST modular (/dashboard, /batches, /iot, /matching, /compliance, /dpp, /lab)
│   ├── data/                         # Dataset CSV pelatihan (synthetic_waste_training_data.csv)
│   ├── artifacts/                    # Artefak model .joblib & laporan evaluasi hold-out JSON
│   └── tests/                        # Suite pengujian otomatis pytest (E2E, Guardrails, Metrik TKT 3-4)
└── frontend/                         # Next.js 15 (App Router, TypeScript), Tailwind CSS, Recharts, Lucide
    └── src/
        ├── app/                      # Halaman (/ , /batches, /matching, /compliance, /dpp, /verify/[hash], /lab-testing)
        ├── components/               # AppShell responsif, Role Switcher instan, komponen state (Empty/Loading/Error)
        └── lib/                      # Klien API bertipe ketat & pemformat angka/mata uang Indonesia
```

## 3. Cara Menjalankan Sistem di Lokal

### Opsi A: Satu Perintah Otomatis

**Windows (PowerShell):**

```powershell
.\start.ps1
```

**Linux / macOS:**

```bash
chmod +x start.sh
./start.sh
```

Setelah aktif:
- **Antarmuka Web (Next.js)**: http://localhost:3000
- **Dokumentasi OpenAPI Backend (FastAPI)**: http://127.0.0.1:8000/docs

### Opsi B: Menjalankan Backend & Frontend Secara Terpisah

**Terminal 1 (Backend FastAPI):**

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend Next.js):**

```powershell
cd frontend
npm install
npm run dev
```

## 4. Menjalankan Seluruh Pengujian Otomatis & Verifikasi Lab TKT 3-4

### A. Automated Test Suite CLI (`pytest`)

```powershell
cd backend
.\.venv\Scripts\pytest -v
```

Suite pengujian memverifikasi:
- `tests/test_e2e_workflow.py`: Alur lengkap dari pembuatan organisasi, ingest timbangan IoT, konversi batch, unduh QR PNG/SVG, pencocokan AI + Haversine, kunci kontrak simbiosis, penerbitan DPP, verifikasi publik SHA-256, hingga ekspor PDF ReportLab dan CSV audit.
- `tests/test_guardrails_and_boundary.py`: Penolakan berat `<= 0` dan persentase di luar `0-100%`, pemblokiran otomatis limbah B3 dari marketplace dan DPP, serta penolakan alokasi massa yang melanggar hukum kekekalan massa.
- `tests/test_lab_tkt_metrics.py`: Verifikasi otomatis bahwa akurasi model `RandomForestClassifier` pada data uji hold-out 20% mencapai `>= 85%`, eror matematis kalkulator emisi CO2e `== 0.0000%`, kalibrasi 25 payload IoT berjalan akurat, dan uji beban 100 request konkuren asinkron mencapai `100%` tingkat keberhasilan.
- `tests/test_realtime_sync.py`: Verifikasi streaming Server-Sent Events (`/api/events/stream`) dan propagasi event `batch_created` dari POV 1 ke POV 2 dan POV 3.

### B. Pemeriksaan Tipe & Build Produksi Frontend

```powershell
cd frontend
npm run typecheck
npm run build
```

### C. Eksekusi Empat Uji Laboratorium via Antarmuka atau API

Buka halaman `http://localhost:3000/lab-testing` dan klik **Jalankan Semua Uji Lab**, kemudian unduh paket bukti lampiran proposal melalui tombol **Ekspor Hasil Uji (PDF)** atau **Ekspor Hasil Uji (Markdown)**.

## 5. Sinkronisasi Real-Time Antar-POV & Deployment Online

### A. Cara Kerja Sinkronisasi Langsung (Cross-POV Live Sync)

Ketika **POV 1 (Penghasil Limbah)** mencatat batch baru atau mengonversi data timbangan IoT, mutasi database langsung dipublikasikan oleh `RealtimeEventBroker` (`backend/app/services/event_bus.py`) melalui jalur **Server-Sent Events (`GET /api/events/stream`)** serta fallback polling (`GET /api/events/recent`). Seluruh browser atau sesi lain yang membuka **POV 2 (Mitra Pengolah)** dan **POV 3 (Auditor ESG/Pertek)** menerima notifikasi dan memperbarui data secara otomatis tanpa muat ulang manual. Peran tiap tab juga disimpan terpisah (`sessionStorage`), sehingga Anda dapat membuka dua tab berdampingan (`POV 1` dan `POV 2`/`POV 3`) untuk pengujian langsung.

### B. Opsi Deploy Online (Render Blueprint / Vercel + Docker)

1. **Backend FastAPI (`sirkulartrace-api`)**:
   - Gunakan `backend/Dockerfile` atau `render.yaml` di Render/Railway/Fly.io (layanan web persisten diperlukan agar koneksi SSE dan penyimpanan DB tetap aktif).
   - Atur environment variable sesuai `backend/.env.example`: `CORS_ORIGINS` ke URL frontend publik, `FRONTEND_BASE_URL` ke URL frontend publik agar QR DPP mengarah ke halaman verifikasi online, serta `DATABASE_URL` (opsional PostgreSQL) atau `SIRKULARTRACE_DB_PATH`.
2. **Frontend Next.js (`sirkulartrace-web`)**:
   - Deploy folder `frontend/` ke Vercel atau Render (`npm run build` / `npm run start`).
   - Atur `NEXT_PUBLIC_API_URL` sesuai `frontend/.env.example` ke URL backend FastAPI publik.

---
title: DDC Data Warehouse Portal
emoji: 🧩
colorFrom: slate
colorTo: blue
sdk: gradio
app_file: backend/app.py
pinned: false
---

# 🧩 DDC Data Warehouse (`DDC//TERM`) — Scraper Service, Intelligence Terminal & Open API

Platform **REST API**, **Open API**, **Data Warehouse PostgreSQL**, dan **Web Intelligence Dashboard** bergaya *Bloomberg Terminal* (`DDC//TERM`) untuk pengumpulan data otomatis (*scraping*), analisis sentimen, serta pencarian peluang proyek B2B/B2G (**Project Hunter — Geekgarden Fit**).

---

## ✨ Fitur & Modul Utama

1. **Data Warehouse & Bank Data (`/`, `/dashboard/supabase`)**
   - Monitoring status **PostgreSQL Lokal Kantor** across skema terstruktur (`core`, `scraper`, `news`, `keyword`, `trend`, `social`, `analytics`, dan `jobs.project_opportunities`).
   - Eksplorasi live records per domain, ekspor CSV, snapshot otomatis, serta cache HTTP & SQL multi-lapis.
2. **Global Analytics (`/analytics`)**
   - Visualisasi polarisasi wilayah Indonesia, tokoh trending, sentimen AI (`ggai-v1.0` & baseline `ddc-auto-v1`), top viral engagement, top hashtag sosmed, top keyword, ingest timeline, dan kesehatan API.
3. **API Scraper Service — Keyword, Berita, & Social Media**
   - **Keyword & Trending:** *Related Queries* dan *Rising Queries* Indonesia.
   - **Berita:** Ekstraksi multi-engine (**Newsdata.io**, **Diffbot**, **Bright Data**, dan **Kombine**).
   - **Social Media (6 Platform):** Endpoint terpisah untuk **Facebook**, **Instagram**, **TikTok**, **Twitter/X**, **Threads**, dan **LinkedIn** (mode `profile`, `post`, `project`).
4. **Project Hunter & Sales Radar (`/dashboard/project`)**
   - Penarikan paket & peluang proyek IT Indonesia dari **SPSE INAPROC** (61 portal Tender & Non-Tender), **SiRUP INAPROC**, **E-Proc BUMN** (PLN, Pos Indonesia), **Projects.co.id**, serta ekspansi **Sales Radar** (Wave 1–3 & Priority Leads LinkedIn/Threads), lengkap dengan skoring kecocokan layanan Geekgarden (`Fix Bisa Masuk`, `Fifty-Fifty`, `Tidak Bisa`).
5. **Open API (`/api/open/v1/*`) & Cron / n8n Automation**
   - Endpoint baca terstandarisasi JSON/CSV untuk integrasi eksternal, cron internal 8 jam (`00:00`, `08:00`, `16:00 WIB`), notifikasi Telegram & Chattime, serta template orkestrasi job **n8n**.

---

## 📁 Struktur Folder Proyek

```text
.
├── app.py                              # Entrypoint wrapper FastAPI + Gradio dummy (untuk Hugging Face / local run)
├── index.html                          # Salinan HTML root fallback
├── requirements.txt                    # Daftar dependensi Python (FastAPI, Uvicorn, psycopg2, pandas, primp, APScheduler, dll.)
├── Dockerfile                          # Konfigurasi image container Python 3.12 (port 7860)
├── docker-compose.yml                  # Konfigurasi container produksi (ddc-app)
├── .dockerignore                       # Pengecualian file saat build Docker image
├── .gitignore                          # Pengecualian file lokal/environment di Git
├── sonar-project.properties            # Konfigurasi analisis kualitas kode Sonar
├── README.md                           # Dokumentasi utama proyek
│
├── backend/                            # Layanan inti FastAPI, database PostgreSQL, scraper, & scheduler
│   ├── __init__.py
│   ├── app.py                          # Aplikasi FastAPI utama (seluruh endpoint API, UI routes, cache middleware)
│   ├── api_service.py                  # Layanan API scraper modular terpisah
│   ├── db.py                           # Pool koneksi PostgreSQL, pipeline ELT, query analytics, & backfill sentimen
│   ├── open_api.py                     # Router Open API publik (/api/open/v1/*) & ekstraktor kontak/tahap LPSE
│   ├── performance.py                  # HTTP TTL-LRU cache, estimasi tabel cepat, & auto-indexing PostgreSQL
│   ├── project_matcher.py              # Engine Project Hunter (SPSE/SiRUP INAPROC, E-Proc BUMN, Projects.co.id, Geekgarden Fit)
│   ├── sales_radar_sources.py          # Kolektor ekspansi Sales Radar Wave 1–3 & Priority Social (LinkedIn/Threads)
│   ├── scheduler.py                    # Penjadwal cron 8 jam (APScheduler) & batch worker Data Warehouse
│   ├── notifier.py                     # Pengirim notifikasi status cron ke Chattime Webhook & Telegram Bot
│   ├── csv_snapshot.py                 # Generator snapshot CSV berkala dari tabel warehouse
│   └── lpse_portals.json               # Daftar slug portal resmi SPSE INAPROC yang aktif dipantau
│
├── frontend/                           # Antarmuka Web Terminal UI (DDC//TERM)
│   ├── index.html                      # Halaman utama Data Warehouse, Bank Data, Scraper Manual, & 4-Pane Launchpad
│   ├── project.html                    # Halaman khusus 4. Pencarian Project (Job Hunter & Geekgarden Fit)
│   ├── analytics.html                  # Halaman khusus Global Analytics
│   ├── app.js                          # Controller UI terminal, command bar, chart Chart.js, & filter real-time
│   └── styles.css                      # Tema visual calm Bloomberg Terminal (dark & light mode)
│
├── docs/                               # Dokumentasi teknis & konfigurasi workflow n8n
│   ├── n8n_prepare_scraping_jobs_balanced.js   # Script Code Node n8n untuk penyeimbangan kuota job scraping
│   └── SALES_RADAR_SOP_DAN_SUMBER.md           # SOP & daftar sumber ekspansi Sales Radar
│
├── Scrappers/                          # Skrip scraper standalone per engine/platform
│   ├── Apify/                          # Skrip scraper berbasis Apify (berita.py, sosmed.py)
│   ├── Brightdata/                     # Skrip scraper berbasis Bright Data (linkedin.py, main.py)
│   ├── Diffbot/                        # Skrip scraper berbasis Diffbot (berita.py)
│   ├── NewsData/                       # Skrip scraper berbasis Newsdata.io (Berita.py)
│   └── kombine/                        # Skrip gabungan ekstraksi (fetch.py)
│
├── scripts/                            # Skrip otomasi deployment
│   └── deploy.sh                       # Skrip deploy SSH + Docker Compose ke server produksi
│
├── .github/workflows/                  # Pipeline CI/CD GitHub Actions
│   └── ci-cd.yml                       # Otomasi build image GHCR & deployment
│
└── output_csv/                         # Direktori lokal penyimpanan arsip & snapshot CSV
    ├── berita/
    ├── facebook/
    ├── instagram/
    ├── tiktok/
    ├── twitter/
    ├── threads/
    ├── linkedin/
    ├── keyword/
    ├── trending/
    ├── project_archive/
    ├── supabase_export/                # Snapshot CSV terbaru per kategori (db_*_latest.csv)
    └── spse_contacts_cache.json        # Cache kontak portal SPSE INAPROC
```

---

## 🌐 Cara Akses Dashboard & Dokumentasi

| Pengguna | Antarmuka | Path | Fungsi Utama |
| :--- | :--- | :--- | :--- |
| **Tim Data / Ops / PM** | **Terminal Data Warehouse** | `/` atau `/dashboard/supabase` | Monitoring tabel warehouse, kueri live SQL, Bank Data CSV, *live scraping*, & *4-Pane Launchpad*. |
| **Tim Sales / BD** | **Job Hunter Desk** | `/dashboard/project` | Pencarian tender/proyek IT, filter *confidence score*, badge tahap paket, & tautan kontak instansi. |
| **Analis / Manajemen** | **Global Analytics** | `/analytics` | Grafik sentimen, polarisasi wilayah, tokoh, top hashtag, viral engagement, & kesehatan sistem. |
| **Developer / Integrasi** | **Swagger UI (OpenAPI)** | `/docs` | Dokumentasi interaktif & pengujian langsung seluruh endpoint REST API. |

---

## 🏦 0. Data Warehouse, Bank Data, & System API

### A. Warehouse Live & Scheduler
| Method & Endpoint | Fungsi |
| :--- | :--- |
| `GET /api/v1/warehouse/stats` | Ringkasan jumlah baris pada seluruh skema PostgreSQL. |
| `GET /api/v1/warehouse/records` | Query record langsung dari DB (`category`, `search_query`, `limit`). |
| `GET /api/v1/warehouse/analytics` | Payload agregasi seluruh grafik analitik dashboard. |
| `POST /api/v1/warehouse/sync-csv` | Sinkronisasi ulang arsip CSV lokal ke PostgreSQL. |
| `GET /api/v1/scheduler/status` | Status cron 8 jam, jadwal berikutnya (WIB), dan statistik warehouse. |
| `POST /api/v1/scheduler/run-now` | Memicu batch scraper secara manual (`sync=false` / `true`). |
| `GET /api/v1/system/performance` | Estimasi ukuran tabel & statistik hit-rate HTTP cache. |
| `POST /api/v1/system/clear-cache` | Membersihkan cache HTTP dan cache memori analytics/stats. |

### B. Bank Data (Arsip CSV)
* **Katalog CSV:** `GET /api/v1/bank-data/catalog?category=semua&tool=semua`
* **Ambil Records CSV:** `GET /api/v1/bank-data/records?category=berita&tool=semua&search_query=&limit=200`
* **Refresh Snapshot CSV:** `POST /api/v1/bank-data/refresh-snapshots`
* **Unduh File CSV:** `GET /api/v1/download?path={filepath}`

---

## 🔗 Open API Publik (`/api/open/v1`)

Endpoint baca terstandarisasi untuk konsumsi aplikasi eksternal (mendukung `format=json` maupun `format=csv`):

| Endpoint | Fungsi |
| :--- | :--- |
| `GET /api/open/v1/health` | Health check status service dan koneksi database. |
| `GET /api/open/v1/warehouse/summary` | Ringkasan total data per domain beserta statistik leads project. |
| `GET /api/open/v1/warehouse/records` | Query domain (`berita`, `keyword_trending`, `instagram`, `facebook`, `tiktok`, `twitter`, `threads`, `linkedin`) dengan `search`, `limit`, `offset`, `format`. |
| `GET /api/open/v1/warehouse/analytics` | Agregasi analitik global Data Warehouse. |
| `GET /api/open/v1/warehouse/projects` | Daftar peluang project IT beserta filter `confidence`, `source`, `service`, `search`, dan `format`. |

---

## 🔍 1. Scraper Keyword & Trending

| Endpoint | Fungsi | Parameter Utama |
| :--- | :--- | :--- |
| `POST /api/v1/keyword/search` | Ekstraksi *Related Queries* | `{"keyword": "karhutla", "geo": "ID", "max_results": 15}` |
| `POST /api/v1/keyword/trending` | Ekstraksi *Rising Queries* | `{"kategori": "teknologi", "geo": "ID", "max_results": 15}` |

---

## 📰 2. Scraper Berita

| Endpoint | Engine | Karakteristik Utama |
| :--- | :--- | :--- |
| `POST /api/v1/berita/newsdata` | **Newsdata.io** | Pengambilan cepat bebas blokir bot dengan fallback RSS. |
| `POST /api/v1/berita/diffbot` | **Diffbot AI** | Ekstraksi teks artikel penuh beserta skor sentimen. |
| `POST /api/v1/berita/brightdata` | **Bright Data** | Ekstraksi halaman berita dengan browser TLS fingerprint (`primp`). |
| `POST /api/v1/berita/kombine` | **Newsdata + Diffbot** | **Rekomendasi Utama:** Mengambil daftar berita via Newsdata lalu melengkapi isi & sentimen tanpa *double-ingest*. |

```json
{
  "keyword_or_url": "ekonomi digital indonesia",
  "max_results": 25
}
```

---

## 📱 3. Scraper Social Media (6 Platform)

| Platform | Endpoint | Contoh Payload |
| :--- | :--- | :--- |
| **Facebook** | `POST /api/v1/sosmed/facebook` | `{"keyword_or_url": "teknologi digital indonesia", "engine": "apify", "mode_apify": "bersih", "max_results": 25}` |
| **Instagram** | `POST /api/v1/sosmed/instagram` | `{"keyword_or_hashtag": "teknologiindonesia", "engine": "apify", "mode_apify": "bersih", "max_results": 25}` |
| **TikTok** | `POST /api/v1/sosmed/tiktok` | `{"keyword_or_hashtag": "teknologi", "engine": "apify", "max_results": 25}` |
| **Twitter / X** | `POST /api/v1/sosmed/twitter` | `{"keyword": "startup digital indonesia", "engine": "apify", "max_results": 25}` |
| **Threads** | `POST /api/v1/sosmed/threads` | `{"keyword": "cari vendor aplikasi", "engine": "diffbot", "max_results": 25}` |
| **LinkedIn** | `POST /api/v1/sosmed/linkedin` | `{"keyword": "Backend Developer", "region_indonesia": true, "search_mode": "profile", "max_results": 25}` |

*Catatan LinkedIn:* `search_mode` mendukung `"profile"` (pencarian profil profesional), `"post"` (sinyal kebutuhan vendor di feed LinkedIn), dan `"project"` (gabungan dengan Project Hunter).

---

## 🎯 4. Scraper & Arsip Project Hunter (Geekgarden Fit)

* **Live Search & Scoring:** `POST /api/v1/project/search`
  ```json
  {
    "keyword": "sistem informasi",
    "project_sources": "all",
    "region_indonesia": true,
    "max_results": 35
  }
  ```
  Nilai `project_sources`: `all` | `lpse` | `sirup` | `bumn` | `projects_coid`
* **Ambil Gabungan Arsip DB + CSV:** `GET /api/v1/project/records?limit=500&refresh=false`

---

## 🔒 Catatan Keamanan & Konfigurasi

Seluruh kredensial database, API key, token, webhook, dan konfigurasi sensitif lainnya **tidak disertakan dalam dokumentasi maupun repositori**. Atur konfigurasi tersebut secara terpisah melalui environment server/deployment sebelum menjalankan layanan.

---

## 🚀 Cara Menjalankan

### 1. Menjalankan di Lokal (Python / Uvicorn)
```bash
# 1. Buat & aktifkan virtual environment, lalu instal dependensi
pip install -r requirements.txt

# 2. Jalankan FastAPI server
uvicorn backend.app:app --host 0.0.0.0 --port 7860
```

### 2. Menjalankan dengan Docker Compose
```bash
docker compose up -d --build
```

* **Dashboard Utama (`DDC//TERM`):** `http://localhost:7860/`
* **Job Hunter Desk:** `http://localhost:7860/dashboard/project`
* **Global Analytics:** `http://localhost:7860/analytics`
* **Swagger API Docs:** `http://localhost:7860/docs`

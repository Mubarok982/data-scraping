import csv
import io
import re
from typing import Literal, Optional
from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

open_api_router = APIRouter(
    prefix="/api/open/v1",
    tags=["Open API - Data Warehouse"],
)

import json
import threading
from pathlib import Path
import requests

_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
_WA_HP_RE = re.compile(r"(?:\+62|62|0)8[1-9][0-9\-\s]{6,12}")
_TELP_RE = re.compile(r"\(0[2-9][0-9]{1,2}\)\s?[0-9\-\s]{5,9}|0[2-9][0-9]{1,2}-[0-9]{5,8}")
_TG_RE = re.compile(r"(?:https?://)?t\.me/[a-zA-Z0-9_]{4,}", re.I)
_SPSE_SLUG_RE = re.compile(r"https?://spse\.inaproc\.id/([a-zA-Z0-9_-]+)/", re.I)
_CFEMAIL_RE = re.compile(r'data-cfemail="([0-9a-fA-F]+)"|/cdn-cgi/l/email-protection#([0-9a-fA-F]+)')

_SPSE_CACHE_FILE = Path(__file__).resolve().parent.parent / "output_csv" / "spse_contacts_cache.json"
import time as _time
_SPSE_CACHE_LOCK = threading.Lock()
_SPSE_FETCHING = set()
_SPSE_RATE_LIMITED_UNTIL = 0.0


def _load_spse_cache() -> dict:
    try:
        if _SPSE_CACHE_FILE.exists():
            return json.loads(_SPSE_CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


_SPSE_CONTACT_CACHE: dict = _load_spse_cache()


def _save_spse_cache():
    try:
        _SPSE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        _SPSE_CACHE_FILE.write_text(
            json.dumps(_SPSE_CONTACT_CACHE, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except Exception:
        pass


def _decode_cfemail(hex_str: str) -> str:
    try:
        r = int(hex_str[:2], 16)
        return "".join(chr(int(hex_str[i:i + 2], 16) ^ r) for i in range(2, len(hex_str), 2))
    except Exception:
        return ""


def fetch_spse_lpse_contact(slug: str) -> dict:
    """Ambil email (termasuk decode Cloudflare) & telepon resmi dari halaman /<slug>/kontak."""
    slug = slug.strip().lower()
    kontak_url = f"https://spse.inaproc.id/{slug}/kontak"
    info = {"email": "", "phone": "", "kontak_url": kontak_url}
    try:
        resp = requests.get(
            kontak_url,
            timeout=6,
            headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"},
        )
        if resp.status_code == 429:
            global _SPSE_RATE_LIMITED_UNTIL
            _SPSE_RATE_LIMITED_UNTIL = _time.time() + 600
        elif resp.status_code == 200:
            html = resp.text
            # 1. Decode Cloudflare email-protection
            emails = []
            for m1, m2 in _CFEMAIL_RE.findall(html):
                dec = _decode_cfemail(m1 or m2)
                if "@" in dec and not dec.lower().endswith(("example.com", "sentry.io")):
                    emails.append(dec)
            # 2. Fallback plain email di HTML (abaikan link CDN/unpkg)
            if not emails:
                clean_html = re.sub(r"<(script|style|link)[^>]*>.*?</\1>|<link[^>]*>", " ", html, flags=re.S | re.I)
                for em in _EMAIL_RE.findall(clean_html):
                    if not any(x in em.lower() for x in ("unpkg", "bootstrap", "jquery", "example.com")):
                        emails.append(em)
            if emails:
                info["email"] = emails[0]

            # 3. Ekstrak no HP/WA atau Telepon kantor
            text_only = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I))
            m_wa = _WA_HP_RE.search(text_only)
            m_telp = _TELP_RE.search(text_only)
            if m_wa:
                info["phone"] = re.sub(r"\s+", " ", m_wa.group(0)).strip()
            elif m_telp:
                info["phone"] = re.sub(r"\s+", " ", m_telp.group(0)).strip()
    except Exception:
        pass

    with _SPSE_CACHE_LOCK:
        if info.get("email") or info.get("phone"):
            _SPSE_CONTACT_CACHE[slug] = info
            _save_spse_cache()
        _SPSE_FETCHING.discard(slug)
    return info


def _get_spse_contact_cached(slug: str) -> dict:
    slug = slug.strip().lower()
    with _SPSE_CACHE_LOCK:
        cached = _SPSE_CONTACT_CACHE.get(slug)
        if cached is not None:
            return cached
        if slug not in _SPSE_FETCHING and _time.time() >= _SPSE_RATE_LIMITED_UNTIL:
            _SPSE_FETCHING.add(slug)
            threading.Thread(target=fetch_spse_lpse_contact, args=(slug,), daemon=True).start()
    return {"email": "", "phone": "", "kontak_url": f"https://spse.inaproc.id/{slug}/kontak"}



_TAHAP_IN_CONTENT_RE = re.compile(r"\bTahap\s*:\s*([^|\n]+)", re.I)
_CLOSED_STAGE_KEYWORDS = (
    "kontrak", "sppbj", "pemenang", "sanggah", "evaluasi", "pembuktian",
    "negosiasi", "klarifikasi", "surat pesanan", "selesai", "tutup",
    "closed", "batal", "gagal", "berakhir"
)
_OPEN_STAGE_KEYWORDS = (
    "pengumuman", "pendaftaran", "download", "unduh", "penjelasan",
    "aanwijzing", "pemasukan", "upload", "penyampaian", "pembukaan",
    "buka", "open", "aktif", "active", "lelang", "seleksi"
)



def classify_signal_type(row: dict) -> str:
    """Klasifikasikan jenis sinyal peluang Sales Radar (Wave 1 - Wave 3)."""
    if not isinstance(row, dict):
        return "DIRECT TENDER"
    explicit = str(row.get("signal_type") or "").strip().upper()
    if row.get("is_priority") or explicit == "PRIORITY SOCIAL":
        return "PRIORITY SOCIAL"
    if explicit in {
        "DIRECT TENDER", "PRE-SALES / RUP", "AGGREGATOR",
        "MARKETPLACE", "HIRING SIGNAL", "MARKET INTEL"
    }:
        return explicit

    blob = " ".join([
        str(row.get("source_platform") or ""),
        str(row.get("platform") or ""),
        str(row.get("title") or ""),
        str(row.get("url") or ""),
    ]).lower()

    if any(k in blob for k in ("threads (priority", "linkedin (priority", "threads.net", "threads.com", "linkedin.com/posts", "linkedin.com/feed/update")):
        return "PRIORITY SOCIAL"
    if "sirup" in blob or "rencana umum pengadaan" in blob:
        return "PRE-SALES / RUP"
    if any(k in blob for k in ("tenderspse", "indotender", "agregator", "aggregator")):
        return "AGGREGATOR"
    if "data inaproc" in blob or "data.inaproc.id" in blob:
        return "MARKET INTEL"
    if any(k in blob for k in ("tech in asia", "techinasia", "glints", "jobstreet", "hiring signal")):
        return "HIRING SIGNAL"
    if any(k in blob for k in ("projects.co.id", "sribu", "fastwork", "freelancer", "upwork")):
        return "MARKETPLACE"
    return "DIRECT TENDER"




def compute_is_priority(row: dict) -> bool:
    """Tentukan apakah peluang masuk jalur cepat (Priority) untuk BD/Sales."""
    if not isinstance(row, dict):
        return False
    if row.get("is_priority") is True:
        return True
    sig = classify_signal_type(row)
    if sig == "PRIORITY SOCIAL":
        return True
    try:
        score = int(float(row.get("confidence_score") or row.get("fit_score") or 0))
    except Exception:
        score = 0
    stage_info = classify_project_stage(row)
    stage_st = str(row.get("stage_status") or stage_info.get("stage_status") or "").lower()
    if score >= 80 and stage_st == "open":
        return True
    contact_type = str(row.get("contact_type") or "").lower()
    if score >= 70 and contact_type in {"email", "whatsapp", "phone"}:
        return True
    return False


def classify_project_stage(row: dict) -> dict:
    """Deteksi status & label tahap paket pengadaan (open / planned / closed / info)."""
    if not isinstance(row, dict):
        return {"package_stage": "-", "stage_status": "info"}

    raw_stage = str(row.get("package_stage") or row.get("tahap") or "").strip()
    content = str(row.get("content") or row.get("description") or "")
    if not raw_stage and content:
        m = _TAHAP_IN_CONTENT_RE.search(content)
        if m:
            raw_stage = m.group(1).strip()

    source_l = " ".join([
        str(row.get("source_platform") or ""),
        str(row.get("platform") or ""),
        str(row.get("url") or ""),
    ]).lower()

    if "sirup" in source_l or "rencana umum pengadaan" in raw_stage.lower():
        return {
            "package_stage": (raw_stage or "Rencana Umum Pengadaan (SiRUP)")[:80],
            "stage_status": "planned",
        }

    if raw_stage:
        st_l = raw_stage.lower()
        if any(k in st_l for k in _CLOSED_STAGE_KEYWORDS):
            status = "closed"
        elif any(k in st_l for k in _OPEN_STAGE_KEYWORDS):
            status = "open"
        else:
            status = "info"
        return {"package_stage": raw_stage[:80], "stage_status": status}

    if "projects.co.id" in source_l:
        return {"package_stage": "Open Bidding", "stage_status": "open"}
    if any(k in source_l for k in ("e-proc", "eproc", "pln", "pos indonesia")):
        return {"package_stage": "Pengumuman E-Proc", "stage_status": "open"}

    return {"package_stage": "Cek Portal", "stage_status": "info"}



_DOC_FILE_EXT_RE = re.compile(r"\.(?:pdf|docx?|xlsx?|zip|rar)(?:[?#].*)?$", re.I)
_DOC_PATH_HINT_RE = re.compile(r"/(?:storage|lampiran|dokumen|download|file|attachment)/", re.I)

_PORTAL_HOME_MAP = (
    ("posindonesia", "https://eproc.posindonesia.co.id/pengumuman-lelang"),
    ("pln", "https://eproc.pln.co.id/"),
    ("pelindo", "https://eproc.pelindo.co.id/"),
    ("pertamina", "https://eproc.pertamina.com/"),
    ("inka", "https://eproc.inka.co.id/"),
    ("ptpn", "https://ips.ptpn.co.id/"),
    ("kbn", "https://eproc.kbn.co.id/"),
    ("bi.go.id", "https://www.bi.go.id/id/layanan/lelang-jasa-barang/Default.aspx"),
    ("bank indonesia", "https://www.bi.go.id/id/layanan/lelang-jasa-barang/Default.aspx"),
    ("sirup", "https://sirup.inaproc.id/"),
    ("projects.co.id", "https://projects.co.id/public/browse_projects/listing"),
    ("sribu", "https://www.sribu.com/id/browse-jobs"),
    ("fastwork", "https://fastwork.id/"),
)


def resolve_project_portal_links(row: dict) -> dict:
    """Pisahkan link portal/pendaftaran project dari link lampiran dokumen (.pdf/.doc/.zip)."""
    if not isinstance(row, dict):
        return {"portal_url": "", "doc_url": "", "is_doc_only": False}

    raw_url = str(row.get("url") or "").strip()
    explicit_portal = str(row.get("portal_url") or row.get("register_url") or "").strip()
    explicit_doc = str(row.get("doc_url") or "").strip()
    src_blob = " ".join([
        str(row.get("source_platform") or ""),
        str(row.get("platform") or ""),
        str(row.get("company") or ""),
        raw_url,
    ]).lower()

    is_doc = bool(
        raw_url
        and (_DOC_FILE_EXT_RE.search(raw_url) or _DOC_PATH_HINT_RE.search(raw_url))
    )
    doc_url = explicit_doc or (raw_url if is_doc else "")

    portal_url = explicit_portal
    if not portal_url:
        if raw_url.startswith(("http://", "https://")) and not is_doc:
            portal_url = raw_url
        else:
            m_slug = _SPSE_SLUG_RE.search(raw_url)
            if m_slug:
                portal_url = f"https://spse.inaproc.id/{m_slug.group(1)}/lelang"
            else:
                for key, mapped_url in _PORTAL_HOME_MAP:
                    if key in src_blob:
                        portal_url = mapped_url
                        break
            if not portal_url and raw_url.startswith(("http://", "https://")):
                from urllib.parse import urlparse
                parsed = urlparse(raw_url)
                if parsed.scheme and parsed.netloc:
                    portal_url = f"{parsed.scheme}://{parsed.netloc}/"

    return {
        "portal_url": portal_url,
        "doc_url": doc_url,
        "is_doc_only": is_doc,
    }


def extract_project_contact(row: dict) -> dict:
    """Ekstrak kontak (Email / WA / Telp / Telegram) atau fallback instansi & portal resmi."""
    if not isinstance(row, dict):
        return {"contact": "-", "contact_type": "none", "contact_url": ""}

    explicit_contact = str(row.get("contact") or row.get("kontak") or "").strip()
    explicit_email = str(row.get("email") or "").strip()
    explicit_phone = str(row.get("phone") or row.get("whatsapp") or row.get("wa") or "").strip()
    url = str(row.get("url") or "").strip()
    company = str(row.get("company") or "").strip()
    source = str(row.get("source_platform") or row.get("platform") or "").strip()
    blob = " ".join([
        explicit_contact,
        explicit_email,
        explicit_phone,
        str(row.get("title") or ""),
        str(row.get("description") or row.get("summary") or ""),
        company,
    ])

    # 1. Cek Email
    m_email = _EMAIL_RE.search(blob)
    if m_email:
        email = m_email.group(0)
        return {"contact": email, "contact_type": "email", "contact_url": f"mailto:{email}"}

    # 2. Cek WhatsApp / No HP Indonesia
    m_wa = _WA_HP_RE.search(blob)
    if m_wa:
        raw_num = m_wa.group(0).strip()
        digits = re.sub(r"\D", "", raw_num)
        if digits.startswith("0"):
            digits = "62" + digits[1:]
        return {"contact": raw_num, "contact_type": "whatsapp", "contact_url": f"https://wa.me/{digits}"}

    # 3. Cek Telegram
    m_tg = _TG_RE.search(blob)
    if m_tg:
        tg = m_tg.group(0)
        tg_url = tg if tg.startswith("http") else f"https://{tg}"
        return {"contact": tg, "contact_type": "telegram", "contact_url": tg_url}

    # 4. Cek Telepon Kantor
    m_telp = _TELP_RE.search(blob)
    if m_telp:
        telp = m_telp.group(0).strip()
        return {"contact": telp, "contact_type": "phone", "contact_url": f"tel:{re.sub(r'[^0-9+]', '', telp)}"}

    # 5. Fallback kontak portal resmi berdasarkan sumber pengadaan
    src_l = f"{source} {url}".lower()
    if "projects.co.id" in src_l:
        label = f"Client {company} (Bid/Chat)" if company and company.lower() != "projects.co.id" else "Owner via Projects.co.id"
    elif "sirup" in src_l:
        label = f"PPK / Satker ({company})" if company else "Portal SiRUP INAPROC"
    elif "spse" in src_l or "lpse" in src_l or "inaproc" in src_l:
        m_slug = _SPSE_SLUG_RE.search(url)
        if m_slug:
            slug = m_slug.group(1)
            spse_c = _get_spse_contact_cached(slug)
            if spse_c.get("email"):
                lbl = f"{spse_c['email']} ({spse_c['phone']})" if spse_c.get("phone") else spse_c["email"]
                return {"contact": lbl[:90], "contact_type": "email", "contact_url": f"mailto:{spse_c['email']}"}
            if spse_c.get("phone"):
                ph = spse_c["phone"]
                digits = re.sub(r"\D", "", ph)
                if digits.startswith("08"):
                    return {"contact": ph, "contact_type": "whatsapp", "contact_url": f"https://wa.me/62{digits[1:]}"}
                return {"contact": ph, "contact_type": "phone", "contact_url": f"tel:{re.sub(r'[^0-9+]', '', ph)}"}
            return {
                "contact": f"Kontak LPSE {slug.upper()}",
                "contact_type": "portal",
                "contact_url": spse_c["kontak_url"],
            }
        label = f"Pokja / LPSE ({company})" if company else "Portal LPSE / SPSE"
    elif "pos indonesia" in src_l or "eproc" in src_l or "pln" in src_l:
        label = f"Pengadaan {company}" if company else f"Portal {source}"
    elif explicit_contact and explicit_contact != "-":
        label = explicit_contact
    else:
        label = company or source or "Portal Sumber"

    links_meta = resolve_project_portal_links(row)
    target_portal = links_meta["portal_url"] or (url if url.startswith(("http://", "https://")) else "")
    return {
        "contact": label[:90],
        "contact_type": "portal",
        "contact_url": target_portal,
        "portal_url": target_portal,
        "doc_url": links_meta["doc_url"],
    }


def _rows_to_csv_response(rows: list[dict], filename: str) -> StreamingResponse:
    buf = io.StringIO()
    if rows:
        fieldnames = []
        seen = set()
        for r in rows:
            for k in r.keys():
                if k not in seen:
                    seen.add(k)
                    fieldnames.append(k)
        writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            writer.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fieldnames})
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@open_api_router.get(
    "/health",
    summary="Health Check Open API",
    description="Mengecek status operasional Open API Data Warehouse dan ketersediaan koneksi database.",
)
def open_api_health():
    from backend.db import get_warehouse_summary_stats
    stats = get_warehouse_summary_stats()
    return {
        "status": "ok",
        "service": "Geekgarden Data Warehouse Open API",
        "version": "1.0.0",
        "database_connected": bool(stats),
    }


@open_api_router.get(
    "/warehouse/summary",
    summary="Ringkasan Statistik Data Warehouse",
    description="Mengembalikan total data tersimpan per domain (raw payload, berita, keyword & trend, social media, dan project).",
)
def open_api_warehouse_summary():
    from backend.db import get_warehouse_summary_stats
    from backend.app import load_all_project_records

    stats = get_warehouse_summary_stats() or {}
    proj = load_all_project_records(limit=5000, force=False)
    return {
        "status": "success",
        "warehouse": stats,
        "projects": {
            "total_leads": proj.get("total", 0),
            "confidence_summary": proj.get("confidence_summary", {}),
        },
    }


@open_api_router.get(
    "/warehouse/records",
    summary="Query Data Warehouse per Domain (JSON / CSV)",
    description="Mengambil data bersih dari Data Warehouse berdasarkan domain, kata kunci pencarian, paginasi (limit & offset), serta opsi ekspor JSON atau CSV.",
)
def open_api_warehouse_records(
    domain: Literal[
        "berita",
        "keyword_trending",
        "instagram",
        "facebook",
        "tiktok",
        "twitter",
        "threads",
        "linkedin",
    ] = Query("berita", description="Domain data warehouse"),
    search: str = Query("", description="Kata kunci pencarian opsional"),
    limit: int = Query(100, ge=1, le=2000, description="Jumlah maksimum baris yang dikembalikan"),
    offset: int = Query(0, ge=0, le=10000, description="Offset baris untuk paginasi"),
    format: Literal["json", "csv"] = Query("json", description="Format output: json atau csv"),
):
    from backend.db import query_warehouse_records

    fetch_cap = min(limit + offset, 10000)
    all_rows = query_warehouse_records(category=domain, search_query=search, limit=fetch_cap) or []
    sliced = all_rows[offset : offset + limit]

    if format == "csv":
        return _rows_to_csv_response(sliced, f"warehouse_{domain}.csv")

    return {
        "status": "success",
        "domain": domain,
        "search": search,
        "limit": limit,
        "offset": offset,
        "returned": len(sliced),
        "data": sliced,
    }


@open_api_router.get(
    "/warehouse/analytics",
    summary="Analitik Global Data Warehouse",
    description="Mengembalikan data agregasi analitik (sentimen, polarisasi wilayah, tokoh trending, top hashtag, top keyword, dan timeline ingest).",
)
def open_api_warehouse_analytics():
    from backend import db as _db

    fn = (
        getattr(_db, "get_dashboard_analytics", None)
        or getattr(_db, "get_warehouse_analytics", None)
        or getattr(_db, "get_global_analytics", None)
    )
    data = fn() if callable(fn) else {}
    return {"status": "success", "analytics": data}


@open_api_router.get(
    "/warehouse/projects",
    summary="Open API Peluang Project & Kontak",
    description="Mengambil daftar peluang project/tender IT beserta skor kecocokan layanan, budget, dan informasi kontak (Email/WA/Portal Resmi).",
)
def open_api_warehouse_projects(
    confidence: Optional[Literal["Fix Bisa Masuk", "Fifty-Fifty", "Tidak Bisa"]] = Query(
        None, description="Filter status confidence"
    ),
    source: str = Query("", description="Filter nama sumber (mis. SPSE, SiRUP, Pos Indonesia, Projects.co.id)"),
    service: str = Query("", description="Filter layanan (mis. Web & Mobile, AI, Data)"),
    search: str = Query("", description="Cari kata kunci pada judul/deskripsi/instansi"),
    limit: int = Query(100, ge=1, le=2000),
    offset: int = Query(0, ge=0, le=5000),
    format: Literal["json", "csv"] = Query("json", description="Format output: json atau csv"),
):
    from backend.app import load_all_project_records

    res = load_all_project_records(limit=5000, force=False)
    rows = res.get("data", [])

    q_l = search.strip().lower()
    src_l = source.strip().lower()
    srv_l = service.strip().lower()

    filtered = []
    for r in rows:
        if confidence and r.get("confidence_status") != confidence:
            continue
        if src_l and src_l not in str(r.get("source_platform", "")).lower():
            continue
        if srv_l and srv_l not in str(r.get("project_service_type", "") + " " + str(r.get("matched_services", ""))).lower():
            continue
        if q_l and q_l not in " ".join(str(v) for v in r.values()).lower():
            continue
        filtered.append(r)

    sliced = filtered[offset : offset + limit]
    if format == "csv":
        return _rows_to_csv_response(sliced, "warehouse_projects.csv")

    return {
        "status": "success",
        "total_matched": len(filtered),
        "limit": limit,
        "offset": offset,
        "returned": len(sliced),
        "data": sliced,
    }

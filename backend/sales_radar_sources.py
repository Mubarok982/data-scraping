"""
Kolektor Ekspansi Sales Radar Geekgarden (Wave 1, Wave 2, & Wave 3):
- Wave 1 (B2G & BUMN): Data INAPROC, TenderSPSE, IndoTender, Bank Indonesia,
  Pelindo e-Proc, Pertamina, PT INKA, PTPN, PT KBN.
- Wave 2 (Multilateral): World Bank Business Opportunities (JSON API),
  ADB Business Opportunities, UNGM (United Nations Global Marketplace).
- Wave 3 (B2B & Marketplace): LinkedIn (Vendor Search), Sribu, Fastwork,
  Tech in Asia Jobs, Glints, JobStreet (Hiring Signal -> IT Staff Augmentation).
"""

from __future__ import annotations

import html as _html
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import quote_plus, urljoin

import requests

_UA = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

_IT_ALLOW_RE = re.compile(
    r"\b(software|aplikasi|sistem\s+informasi|web|website|mobile|android|ios|"
    r"erp|crm|cloud|devops|data|ai|artificial\s+intelligence|machine\s+learning|"
    r"integrasi|api|digitalisasi|platform|portal|dashboard|it\s+consulting|"
    r"developer|engineer|programmer|cyber|security|siber|ui/ux|database)\b",
    re.I,
)

_NON_IT_BLOCK_RE = re.compile(
    r"\b(konstruksi|gedung|jalan|jembatan|aspal|beton|alat\s+kesehatan|obat|"
    r"catering|makan\s+minum|kendaraan|mobil|motor|seragam|atk|kebersihan|"
    r"security\s+guard|satpam|renovasi|irigasi|bendungan)\b",
    re.I,
)


def _clean_text(raw: str) -> str:
    txt = _html.unescape(re.sub(r"<[^>]+>", " ", str(raw or "")))
    return re.sub(r"\s+", " ", txt).strip()


def _is_relevant_it(title: str, desc: str = "") -> bool:
    blob = f"{title} {desc}".strip()
    if not blob or len(title.strip()) < 6:
        return False
    if _NON_IT_BLOCK_RE.search(title) and not _IT_ALLOW_RE.search(title):
        return False
    return bool(_IT_ALLOW_RE.search(blob))


def _score_row(title: str, desc: str, is_official: bool = True, signal_type: str = "DIRECT TENDER") -> dict:
    try:
        from backend.project_matcher import _score_b2b_fit
        fit = _score_b2b_fit(title, desc, is_official_tender=is_official)
    except Exception:
        fit = {
            "confidence_status": "fix bisa masuk" if is_official else "fifty-fifty",
            "confidence_score": 84 if is_official else 68,
            "project_service_type": "Custom Software & Enterprise (ERP/CRM)",
            "matched_services": "Web & Mobile Development, Custom Software",
            "fit_reason": "Peluang pengembangan software/IT terdeteksi pada sumber ekspansi Sales Radar.",
        }

    if signal_type == "HIRING SIGNAL":
        fit["project_service_type"] = "IT Staff Augmentation"
        fit["fit_reason"] = (
            "Sinyal ekspansi tim engineering/IT — tawarkan layanan IT Staff Augmentation "
            "atau Dedicated Development Team ke perusahaan terkait."
        )
        if int(fit.get("confidence_score") or 0) < 70:
            fit["confidence_score"] = 72
            fit["confidence_status"] = "fifty-fifty"
    elif signal_type == "AGGREGATOR":
        fit["fit_reason"] = (
            f"[Agregator — Verifikasi Portal Asli] {fit.get('fit_reason', '')}"
        ).strip()
    return fit


def _make_item(
    *,
    source_platform: str,
    signal_type: str,
    source_wave: str,
    title: str,
    company: str,
    url: str,
    budget: str = "Lihat Dokumen",
    package_stage: str = "Pengumuman",
    stage_status: str = "open",
    skills: str = "software development",
    desc: str = "",
    published_at: str = "",
    is_official: bool = True,
) -> dict:
    title_c = _clean_text(title)[:220]
    company_c = _clean_text(company)[:140] or source_platform
    desc_c = _clean_text(desc or f"{title_c} — {company_c} ({source_platform})")[:450]
    fit = _score_row(title_c, desc_c, is_official=is_official, signal_type=signal_type)
    return {
        "platform": "b2b_indonesia",
        "source_platform": source_platform,
        "signal_type": signal_type,
        "source_wave": source_wave,
        "package_stage": package_stage,
        "stage_status": stage_status,
        "title": title_c,
        "company": company_c,
        "budget": _clean_text(budget)[:80] or "Lihat Dokumen",
        "skills": skills,
        "region_indonesia": True,
        **fit,
        "content": desc_c,
        "published_at": published_at or time.strftime("%Y-%m-%d %H:%M:%S"),
        "url": url.strip(),
    }


def _http_get(url: str, timeout: int = 8, params: dict | None = None) -> requests.Response | None:
    try:
        r = requests.get(
            url,
            params=params,
            timeout=timeout,
            headers={"User-Agent": _UA, "Accept-Language": "id-ID,id;q=0.9,en;q=0.8"},
        )
        return r if r.status_code == 200 else None
    except Exception:
        return None


def _extract_links_from_html(html_text: str, base_url: str, source_platform: str, signal_type: str, source_wave: str, company_default: str, max_items: int = 8) -> list[dict]:
    items = []
    seen = set()
    for m in re.finditer(r'<a\b[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html_text, re.S | re.I):
        href = m.group(1).strip()
        label = _clean_text(m.group(2))
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        full_url = urljoin(base_url, href)
        if full_url in seen or len(label) < 12:
            continue
        if not _is_relevant_it(label):
            continue
        seen.add(full_url)
        items.append(
            _make_item(
                source_platform=source_platform,
                signal_type=signal_type,
                source_wave=source_wave,
                title=label,
                company=company_default,
                url=full_url,
                desc=f"{label} — Sumber: {source_platform}",
                is_official=(signal_type == "DIRECT TENDER"),
            )
        )
        if len(items) >= max_items:
            break
    return items


# ==============================================================================
# WAVE 1: PENGADAAN PEMERINTAH (AGREGATOR/DATA) & BUMN / LEMBAGA NEGARA
# ==============================================================================
def scrape_wave1_b2g_bumn(keyword: str = "aplikasi") -> list[dict]:
    results: list[dict] = []
    q = quote_plus(keyword or "aplikasi")
    targets = [
        # B2G Data & Agregator
        ("Data INAPROC", "MARKET INTEL", "https://data.inaproc.id", "LKPP / Data INAPROC"),
        ("TenderSPSE (Agregator)", "AGGREGATOR", f"https://tenderspse.id/?s={q}", "Portal SPSE (Verifikasi Asli)"),
        ("IndoTender (Agregator)", "AGGREGATOR", f"https://indotender.co.id/?s={q}", "Portal Buyer (Verifikasi Asli)"),
        # BUMN & Lembaga Negara
        ("Bank Indonesia (Pengadaan)", "DIRECT TENDER", "https://www.bi.go.id/id/layanan/lelang-jasa-barang/Default.aspx", "Bank Indonesia"),
        ("Pelindo e-Procurement", "DIRECT TENDER", "https://eproc.pelindo.co.id", "PT Pelabuhan Indonesia (Persero)"),
        ("Pertamina e-Procurement", "DIRECT TENDER", "https://eproc.pertamina.com", "PT Pertamina (Persero)"),
        ("PT INKA e-Procurement", "DIRECT TENDER", "https://eproc.inka.co.id", "PT Industri Kereta Api (Persero)"),
        ("PTPN Integrated Procurement", "DIRECT TENDER", "https://ips.ptpn.co.id", "PT Perkebunan Nusantara"),
        ("PT KBN e-Procurement", "DIRECT TENDER", "https://eproc.kbn.co.id", "PT Kawasan Berikat Nusantara"),
    ]

    def _pull(t):
        src_name, sig_type, url, comp = t
        resp = _http_get(url, timeout=7)
        if not resp:
            return []
        return _extract_links_from_html(
            resp.text, url, src_name, sig_type, "Wave 1 (B2G/BUMN)", comp, max_items=6
        )

    with ThreadPoolExecutor(max_workers=5) as ex:
        for fut in as_completed([ex.submit(_pull, t) for t in targets]):
            try:
                results.extend(fut.result())
            except Exception:
                pass
    return results


# ==============================================================================
# WAVE 2: PROYEK LEMBAGA INTERNASIONAL (WORLD BANK, ADB, UNGM - INDONESIA)
# ==============================================================================
def scrape_world_bank_indonesia(keyword: str = "software") -> list[dict]:
    items: list[dict] = []
    api_url = "https://search.worldbank.org/api/v2/procnotices"
    params = {
        "format": "json",
        "rows": "35",
        "countryshortname_exact": "Indonesia",
        "qterm": f"{keyword} software system digital IT application",
    }
    resp = _http_get(api_url, timeout=10, params=params)
    if not resp:
        return items
    try:
        payload = resp.json() or {}
        notices = payload.get("procnotices") or []
        if isinstance(notices, dict):
            notices = list(notices.values())
        for n in notices:
            if not isinstance(n, dict):
                continue
            nid = str(n.get("id") or "").strip()
            title = _clean_text(n.get("project_name") or n.get("bid_description") or "")
            bid_desc = _clean_text(n.get("bid_description") or "")
            full_title = bid_desc if len(bid_desc) >= 12 else title
            if not _is_relevant_it(full_title, f"{title} {bid_desc}"):
                continue
            notice_type = _clean_text(n.get("notice_type") or "Procurement Notice")
            deadline = _clean_text(n.get("submission_date") or "")
            pub = _clean_text(n.get("noticedate") or "")[:10] or time.strftime("%Y-%m-%d")
            notice_url = (
                f"https://projects.worldbank.org/en/projects-operations/procurement-detail/{nid}"
                if nid
                else "https://projects.worldbank.org/en/projects-operations/procurement?countrycode_exact=ID"
            )
            stage_lbl = f"{notice_type}" + (f" (Deadline: {deadline[:10]})" if deadline else "")
            items.append(
                _make_item(
                    source_platform="World Bank Business Opportunities",
                    signal_type="DIRECT TENDER",
                    source_wave="Wave 2 (Multilateral)",
                    title=full_title,
                    company=f"World Bank Indonesia — {title[:80]}",
                    url=notice_url,
                    budget="USD / World Bank Loan",
                    package_stage=stage_lbl[:80],
                    stage_status="open",
                    skills=keyword,
                    desc=f"[{notice_type}] {full_title} | Project: {title} | Deadline: {deadline or 'Lihat Portal'}",
                    published_at=f"{pub} 08:00:00",
                    is_official=True,
                )
            )
            if len(items) >= 15:
                break
    except Exception:
        pass
    return items


def scrape_adb_indonesia(keyword: str = "software") -> list[dict]:
    items: list[dict] = []
    # Cek halaman tender ADB Indonesia & RSS resmi ADB
    for feed_url in (
        "https://www.adb.org/projects/tenders/country/indonesia",
        "https://www.adb.org/rss/tenders.xml",
    ):
        resp = _http_get(feed_url, timeout=9)
        if not resp:
            continue
        text = resp.text
        if "<item>" in text:
            for m in re.finditer(r"<item>(.*?)</item>", text, re.S | re.I):
                block = m.group(1)
                t_m = re.search(r"<title>(.*?)</title>", block, re.S | re.I)
                l_m = re.search(r"<link>(.*?)</link>", block, re.S | re.I)
                d_m = re.search(r"<description>(.*?)</description>", block, re.S | re.I)
                title = _clean_text(t_m.group(1) if t_m else "")
                link = _clean_text(l_m.group(1) if l_m else "")
                desc = _clean_text(d_m.group(1) if d_m else "")
                if "indonesia" not in f"{title} {desc}".lower():
                    continue
                if not _is_relevant_it(title, desc):
                    continue
                items.append(
                    _make_item(
                        source_platform="ADB Business Opportunities",
                        signal_type="DIRECT TENDER",
                        source_wave="Wave 2 (Multilateral)",
                        title=title,
                        company="Asian Development Bank (Indonesia)",
                        url=link or "https://www.adb.org/projects/tenders/country/indonesia",
                        budget="ADB Funded",
                        package_stage="ADB Procurement Notice",
                        stage_status="open",
                        skills=keyword,
                        desc=desc or title,
                        is_official=True,
                    )
                )
                if len(items) >= 10:
                    break
        else:
            items.extend(
                _extract_links_from_html(
                    text,
                    "https://www.adb.org",
                    "ADB Business Opportunities",
                    "DIRECT TENDER",
                    "Wave 2 (Multilateral)",
                    "Asian Development Bank (Indonesia)",
                    max_items=8,
                )
            )
        if items:
            break
    return items


def scrape_ungm_indonesia(keyword: str = "software") -> list[dict]:
    items: list[dict] = []
    resp = _http_get("https://www.ungm.org/Public/Notice", timeout=9)
    if not resp:
        return items
    for m in re.finditer(r'href=["\'](/Public/Notice/\d+)["\'][^>]*>(.*?)</a>', resp.text, re.S | re.I):
        href, raw_lbl = m.group(1), m.group(2)
        title = _clean_text(raw_lbl)
        if len(title) < 10 or not _is_relevant_it(title):
            continue
        full_url = f"https://www.ungm.org{href}"
        items.append(
            _make_item(
                source_platform="UNGM (United Nations)",
                signal_type="DIRECT TENDER",
                source_wave="Wave 2 (Multilateral)",
                title=title,
                company="United Nations Agency (UNGM)",
                url=full_url,
                budget="UN / International Grant",
                package_stage="UNGM Notice",
                stage_status="open",
                skills=keyword,
                desc=f"Peluang pengadaan PBB (UNGM): {title}",
                is_official=True,
            )
        )
        if len(items) >= 10:
            break
    return items


# ==============================================================================
# WAVE 3: SINYAL PERUSAHAAN SWASTA, MARKETPLACE & HIRING SIGNAL (STAFF AUG)
# ==============================================================================
def scrape_sribu_fastwork(keyword: str = "aplikasi") -> list[dict]:
    items: list[dict] = []
    q = quote_plus(keyword or "aplikasi")
    sources = [
        ("Sribu", f"https://www.sribu.com/id/browse-jobs?search={q}", "Klien Sribu"),
        ("Fastwork", f"https://fastwork.id/search?q={q}", "Klien Fastwork"),
    ]
    for src_name, url, comp in sources:
        resp = _http_get(url, timeout=8)
        if not resp:
            continue
        items.extend(
            _extract_links_from_html(
                resp.text,
                url,
                src_name,
                "MARKETPLACE",
                "Wave 3 (B2B/Marketplace)",
                comp,
                max_items=6,
            )
        )
    return items


def scrape_hiring_signals_indonesia(keyword: str = "software engineer") -> list[dict]:
    """Tarik lowongan IT/Cloud/Data/Engineering sebagai sinyal IT Staff Augmentation."""
    items: list[dict] = []
    # 1. Tech in Asia Jobs public API
    tia_resp = _http_get(
        "https://www.techinasia.com/api/2.0/job-postings",
        timeout=8,
        params={"country_name[]": "Indonesia", "query": keyword or "software", "per_page": 15},
    )
    if tia_resp:
        try:
            data = (tia_resp.json() or {}).get("data") or []
            for job in data:
                if not isinstance(job, dict):
                    continue
                jtitle = _clean_text(job.get("title") or "")
                comp_obj = job.get("company") if isinstance(job.get("company"), dict) else {}
                cname = _clean_text(comp_obj.get("name") or job.get("company_name") or "Tech Company ID")
                slug = str(job.get("slug") or job.get("id") or "").strip()
                jurl = f"https://www.techinasia.com/jobs/{slug}" if slug else "https://www.techinasia.com/jobs"
                if not jtitle or not _is_relevant_it(jtitle):
                    continue
                items.append(
                    _make_item(
                        source_platform="Tech in Asia Jobs (Hiring Signal)",
                        signal_type="HIRING SIGNAL",
                        source_wave="Wave 3 (B2B/Marketplace)",
                        title=f"[Hiring Signal] {cname} mencari {jtitle}",
                        company=cname,
                        url=jurl,
                        budget="IT Staff Augmentation Pitch",
                        package_stage="Hiring / Ekspansi Tim",
                        stage_status="open",
                        skills=keyword,
                        desc=f"{cname} membuka posisi {jtitle} di Indonesia — potensi penawaran IT Staff Augmentation / Dedicated Team.",
                        is_official=False,
                    )
                )
                if len(items) >= 8:
                    break
        except Exception:
            pass

    # 2. Glints & JobStreet public search listings
    for src_name, url in (
        ("Glints (Hiring Signal)", f"https://glints.com/id/opportunities/jobs/explore?keyword={quote_plus(keyword or 'software')}&country=ID"),
        ("JobStreet (Hiring Signal)", f"https://id.jobstreet.com/id/{quote_plus((keyword or 'software').replace(' ', '-'))}-jobs"),
    ):
        resp = _http_get(url, timeout=7)
        if not resp:
            continue
        extracted = _extract_links_from_html(
            resp.text, url, src_name, "HIRING SIGNAL", "Wave 3 (B2B/Marketplace)", "Perusahaan Swasta ID", max_items=5
        )
        for it in extracted:
            if not it["title"].startswith("[Hiring Signal]"):
                it["title"] = f"[Hiring Signal] {it['title']}"
        items.extend(extracted)

    return items




# ==============================================================================
# PRIORITY PROJECT COLLECTOR: LINKEDIN & THREADS (LIVE + WAREHOUSE/CSV)
# ==============================================================================
_PRIORITY_VENDOR_INTENT_RE = re.compile(
    r"\b(cari\s+vendor|butuh\s+vendor|rekomendasi\s+vendor|software\s+house|"
    r"jasa\s+pembuatan|bikin\s+(?:aplikasi|web|website|sistem|erp|crm)|"
    r"buat\s+(?:aplikasi|web|website|sistem)|develop\s+(?:aplikasi|web|website|system|app)|"
    r"it\s+outsourcing|dedicated\s+(?:team|developer)|staff\s+augmentation|"
    r"open\s+project|project\s+freelance|butuh\s+(?:developer|programmer|tim\s+it)|"
    r"looking\s+for\s+(?:vendor|agency|software\s+house|developer|dev\s+team)|"
    r"need\s+(?:a\s+)?(?:developer|software\s+house|vendor|agency)|rfp|tender\s+swasta)\b",
    re.I,
)

_JOB_SEEKER_NOISE_RE = re.compile(
    r"\b(open\s+to\s+work|#opentowork|looking\s+for\s+a\s+job|sedang\s+mencari\s+kerja|"
    r"fresh\s+graduate|curriculum\s+vitae|lamaran\s+kerja|loker\s+magang|internship)\b",
    re.I,
)


def _is_priority_social_lead(text: str) -> bool:
    t = _clean_text(text)
    if len(t) < 18:
        return False
    if _JOB_SEEKER_NOISE_RE.search(t):
        return False
    has_vendor_intent = bool(_PRIORITY_VENDOR_INTENT_RE.search(t))
    has_it_topic = bool(_IT_ALLOW_RE.search(t))
    return has_vendor_intent and has_it_topic


def _build_priority_social_item(
    platform_name: str,
    author: str,
    text: str,
    url: str,
    keyword: str,
    published_at: str = "",
) -> dict:
    clean_body = _clean_text(text)
    title_snippet = clean_body[:140] + ("..." if len(clean_body) > 140 else "")
    is_threads = "threads" in platform_name.lower()
    src_label = "Threads (Priority Lead)" if is_threads else "LinkedIn (Priority Lead)"
    item = _make_item(
        source_platform=src_label,
        signal_type="PRIORITY SOCIAL",
        source_wave="Priority (LinkedIn & Threads)",
        title=f"[Priority {('Threads' if is_threads else 'LinkedIn')}] {title_snippet}",
        company=author or ("Threads Author" if is_threads else "LinkedIn Author"),
        url=url,
        budget="Direct Client / Negosiasi",
        package_stage="Direct Outreach / DM",
        stage_status="open",
        skills=keyword,
        desc=clean_body[:450],
        published_at=published_at,
        is_official=True,
    )
    item["is_priority"] = True
    item["priority_tier"] = "PRIORITY"
    if int(item.get("confidence_score") or 0) < 88:
        item["confidence_score"] = 88
    item["confidence_status"] = "fix bisa masuk"
    item["fit_reason"] = (
        f"⭐ Priority Lead dari {('Threads' if is_threads else 'LinkedIn')}: "
        "terdeteksi kebutuhan vendor/pengembangan IT langsung dari decision maker."
    )
    return item


def harvest_warehouse_linkedin_threads(limit_per_source: int = 120) -> list[dict]:
    """Ambil postingan pencarian proyek/vendor dari arsip LinkedIn & Threads di DB/CSV."""
    items: list[dict] = []
    seen_urls: set[str] = set()
    raw_candidates: list[tuple[str, dict]] = []

    # 1. Tarik dari database (scraper.raw_data) jika tersedia
    try:
        from backend.db import fetch_warehouse_records
        for cat in ("linkedin", "threads"):
            res = fetch_warehouse_records(category=cat, search_query="", limit=limit_per_source)
            rows = res.get("data") if isinstance(res, dict) else (res if isinstance(res, list) else [])
            for r in rows or []:
                if isinstance(r, dict):
                    raw_candidates.append((cat, r))
    except Exception:
        pass

    # 2. Tarik dari file CSV lokal output_csv/*linkedin*.csv & *threads*.csv
    try:
        import csv
        from pathlib import Path as _P
        out_dir = _P(__file__).resolve().parent.parent / "output_csv"
        if out_dir.exists():
            for csv_file in sorted(out_dir.glob("*.csv"), reverse=True):
                fname_l = csv_file.name.lower()
                cat = "linkedin" if "linkedin" in fname_l else ("threads" if "threads" in fname_l else "")
                if not cat:
                    continue
                with csv_file.open("r", encoding="utf-8", errors="ignore") as f:
                    reader = csv.DictReader(f)
                    for idx, row in enumerate(reader):
                        if idx >= limit_per_source:
                            break
                        raw_candidates.append((cat, dict(row)))
    except Exception:
        pass

    for cat, r in raw_candidates:
        payload = r.get("payload") if isinstance(r.get("payload"), dict) else r
        text = " ".join([
            str(payload.get("title") or ""),
            str(payload.get("text") or payload.get("caption") or payload.get("content") or payload.get("description") or ""),
        ]).strip()
        url = str(payload.get("url") or payload.get("post_url") or payload.get("link") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        u_low = url.lower()
        if any(skip in u_low for skip in ("/in/", "/company/", "/jobs/view/")):
            # Untuk LinkedIn, prioritaskan post organik (/posts/, /feed/update/) daripada profil
            if "linkedin.com" in u_low and not any(ok in u_low for ok in ("/posts/", "/feed/update/", "/pulse/")):
                continue
        if u_low in seen_urls:
            continue
        if not _is_priority_social_lead(text):
            continue
        seen_urls.add(u_low)
        author = _clean_text(
            payload.get("author") or payload.get("username") or payload.get("ownerUsername")
            or payload.get("channel") or ("Threads User" if cat == "threads" else "LinkedIn User")
        )
        pub = str(payload.get("published_at") or payload.get("created_at") or payload.get("timestamp") or "")[:19]
        items.append(_build_priority_social_item(cat, author, text, url, "priority social", pub))
        if len(items) >= 40:
            break

    return items


def scrape_priority_linkedin_threads(keyword: str = "software") -> list[dict]:
    """Gabungkan Priority Project dari arsip LinkedIn/Threads + pencarian web publik terbaru."""
    results = harvest_warehouse_linkedin_threads(limit_per_source=120)
    seen = {str(x.get("url") or "").strip().lower() for x in results if x.get("url")}

    kw_clean = _clean_text(keyword or "aplikasi")
    queries = [
        ("linkedin", f'site:linkedin.com/posts ("cari vendor" OR "software house" OR "jasa pembuatan") {kw_clean}'),
        ("linkedin", f'site:linkedin.com/feed/update ("cari vendor" OR "butuh vendor" OR "bikin aplikasi") {kw_clean}'),
        ("threads", f'site:threads.net ("cari vendor" OR "software house" OR "bikin aplikasi" OR "bikin website") {kw_clean}'),
        ("threads", f'site:threads.com ("cari vendor" OR "jasa pembuatan" OR "bikin aplikasi") {kw_clean}'),
    ]

    def _search_ddg(pf: str, q_str: str) -> list[dict]:
        found: list[dict] = []
        resp = _http_get("https://html.duckduckgo.com/html/", timeout=8, params={"q": q_str})
        if not resp:
            return found
        for m in re.finditer(
            r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="([^"]+)"[^>]*>(.*?)</a>.*?'
            r'(?:<a[^>]+class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</a>|<div[^>]+class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</div>)',
            resp.text,
            re.S | re.I,
        ):
            raw_href = _html.unescape(m.group(1))
            if "uddg=" in raw_href:
                from urllib.parse import parse_qs, urlparse, unquote
                qs = parse_qs(urlparse(raw_href).query)
                raw_href = unquote(qs.get("uddg", [raw_href])[0])
            if not raw_href.startswith(("http://", "https://")):
                continue
            if pf == "linkedin" and "linkedin.com" not in raw_href.lower():
                continue
            if pf == "threads" and not any(d in raw_href.lower() for d in ("threads.net", "threads.com")):
                continue
            title_txt = _clean_text(m.group(2))
            snip_txt = _clean_text(m.group(3) or m.group(4) or "")
            combined = f"{title_txt} — {snip_txt}".strip(" —")
            if not _is_priority_social_lead(combined):
                continue
            found.append(_build_priority_social_item(pf, f"{pf.title()} Post", combined, raw_href, kw_clean))
            if len(found) >= 5:
                break
        return found

    with ThreadPoolExecutor(max_workers=4) as ex:
        for fut in as_completed([ex.submit(_search_ddg, pf, q) for pf, q in queries]):
            try:
                for it in fut.result() or []:
                    u_k = str(it.get("url") or "").strip().lower()
                    if u_k and u_k not in seen:
                        seen.add(u_k)
                        results.append(it)
            except Exception:
                pass

    return results


def collect_all_wave_sources(keyword: str = "software") -> list[dict]:
    """Jalankan seluruh kolektor Wave 1, Wave 2, dan Wave 3 secara paralel."""
    tasks = [
        lambda: scrape_priority_linkedin_threads(keyword),
        lambda: scrape_wave1_b2g_bumn(keyword),
        lambda: scrape_world_bank_indonesia(keyword),
        lambda: scrape_adb_indonesia(keyword),
        lambda: scrape_ungm_indonesia(keyword),
        lambda: scrape_sribu_fastwork(keyword),
        lambda: scrape_hiring_signals_indonesia(keyword),
    ]
    merged: list[dict] = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fn) for fn in tasks]
        for fut in as_completed(futs, timeout=16):
            try:
                merged.extend(fut.result() or [])
            except Exception:
                pass
    merged.sort(key=lambda x: (0 if x.get("is_priority") else 1, -int(x.get("confidence_score") or 0)))
    return merged

import primp
import json
from pathlib import Path
import re
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from lxml import html as lxml_html

# Profil baseline layanan Geekgarden (diperkaya otomatis dari website geekgarden.id)
GEEKGARDEN_SERVICES = {
    "Web & Mobile Development": [
        "web", "website", "webapp", "mobile", "android", "ios", "flutter", "react",
        "react native", "nextjs", "next.js", "vue", "laravel", "codeigniter", "nodejs",
        "node.js", "golang", "python", "django", "fastapi", "fullstack", "frontend",
        "backend", "rest api", "api", "aplikasi", "e-commerce", "marketplace", "portal", "cms"
    ],
    "Custom Software & Enterprise (ERP/CRM)": [
        "custom software", "software house", "erp", "crm", "hrms", "saas",
        "sistem informasi", "dashboard", "inventory", "pos", "microservices",
        "integrasi sistem", "system integration", "enterprise", "digitalisasi", "warehouse"
    ],
    "UI/UX Design & Product": [
        "ui/ux", "ui ux", "figma", "wireframe", "prototype", "product design",
        "desain aplikasi", "desain web", "user experience", "user interface", "redesign"
    ],
    "QA & Software Testing": [
        "qa", "quality assurance", "software testing", "automation test",
        "selenium", "cypress", "playwright", "penetration test", "pentest", "bug fixing"
    ],
    "IT Staff Augmentation / Dedicated Team": [
        "staff augmentation", "outsourcing", "dedicated team", "it vendor",
        "software vendor", "subcontract", "mitra it", "konsultan it", "it consultant",
        "managed service", "developer freelance"
    ],
    "Data, AI & Cloud/DevOps": [
        "machine learning", "ai", "artificial intelligence", "data science",
        "data warehouse", "etl", "elt", "scraping", "scraper", "chatbot", "llm", "nlp",
        "computer vision", "devops", "cloud", "aws", "gcp", "azure", "docker", "kubernetes"
    ],
}

PROJECT_INTENT_SIGNALS = [
    "project", "proyek", "vendor", "software house", "agency", "agensi",
    "freelance", "kontrak", "contract", "rfp", "tender", "butuh developer",
    "dicari developer", "pembuatan aplikasi", "pembuatan website", "jasa pembuatan",
    "budget", "milestone", "outsource", "remote", "hiring developer", "build app"
]

OUT_OF_SCOPE_SIGNALS = [
    "konstruksi", "bangunan", "sipil", "arsitek", "interior", "catering",
    "supir", "driver", "kurir", "satpam", "cleaning service", "sales lapangan",
    "telemarketing", "notaris", "hukum pidana", "medis dokter", "perawat",
    "jahit", "konveksi", "percetakan spanduk", "video wedding", "fotografer nikah"
]

AMBIGUOUS_SIGNALS = [
    "hardware", "pcb", "embedded", "plc", "mikrokontroler", "iot sensor",
    "wordpress murah", "entry data", "data entry", "admin sosmed", "content creator",
    "seo only", "iklan meta ads", "full-time on-site only", "magang unpaid"
]

_GEEKGARDEN_WEB_CACHE = {"ts": 0.0, "tokens": set()}
_HTTP_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}


def sync_geekgarden_web_keywords(force: bool = False) -> set[str]:
    """Ambil kata kunci layanan langsung dari website geekgarden.id (cache 6 jam)."""
    now = time.time()
    if not force and _GEEKGARDEN_WEB_CACHE["tokens"] and (now - _GEEKGARDEN_WEB_CACHE["ts"] < 21600):
        return _GEEKGARDEN_WEB_CACHE["tokens"]

    tokens = set()
    urls = [
        "https://geekgarden.id/",
        "https://geekgarden.id/services/",
        "https://geekgarden.id/layanan/",
        "https://geekgarden.id/portofolio/",
    ]
    for url in urls:
        try:
            r = requests.get(url, headers=_HTTP_HEADERS, timeout=5)
            if r.status_code == 200 and r.text:
                tree = lxml_html.fromstring(r.text)
                headings = tree.xpath("//h1//text() | //h2//text() | //h3//text() | //title//text()")
                raw = " ".join(headings).lower()
                for w in re.findall(r"[a-z0-9\+\-\/]{4,}", raw):
                    tokens.add(w)
        except Exception:
            continue

    _GEEKGARDEN_WEB_CACHE["ts"] = now
    _GEEKGARDEN_WEB_CACHE["tokens"] = tokens
    return tokens


def evaluate_geekgarden_confidence(title: str, description: str = "", extra_tags: str = "") -> dict:
    """Evaluasi kecocokan project terhadap layanan Geekgarden -> Fix Bisa Masuk / Fifty-Fifty / Tidak Bisa."""
    text = f"{title} {description} {extra_tags}".lower()
    web_tokens = sync_geekgarden_web_keywords()

    matched_services = []
    matched_keywords = []
    for service_name, kw_list in GEEKGARDEN_SERVICES.items():
        hits = [kw for kw in kw_list if re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", text)]
        if hits:
            matched_services.append(service_name)
            matched_keywords.extend(hits[:4])

    intent_hits = [k for k in PROJECT_INTENT_SIGNALS if k in text]
    oos_hits = [k for k in OUT_OF_SCOPE_SIGNALS if k in text]
    amb_hits = [k for k in AMBIGUOUS_SIGNALS if k in text]
    web_overlap = [w for w in web_tokens if len(w) > 4 and w in text][:5]

    score = 0
    if matched_services:
        score += 45
        score += min(25, len(set(matched_keywords)) * 6)
    if intent_hits:
        score += min(20, len(intent_hits) * 7)
    if web_overlap:
        score += min(10, len(web_overlap) * 2)

    if amb_hits:
        score -= min(22, len(amb_hits) * 11)
    if oos_hits:
        score -= min(70, len(oos_hits) * 35)

    score = max(0, min(100, int(score)))

    if score >= 80 and not oos_hits:
        status = "Fix Bisa Masuk"
        reason = f"Cocok kuat dengan layanan {', '.join(matched_services[:2])}."
    elif score >= 40 and not oos_hits:
        status = "Fifty-Fifty"
        if amb_hits:
            reason = f"Ada irisan IT ({', '.join(matched_services[:2]) or 'umum'}), namun ada aspek abu-abu: {', '.join(amb_hits[:2])}."
        else:
            reason = "Ada potensi masuk, perlu klarifikasi scope vendor/budget."
    else:
        status = "Tidak Bisa"
        if oos_hits:
            reason = f"Di luar cakupan software house (terdeteksi: {', '.join(oos_hits[:2])})."
        else:
            reason = "Tidak ditemukan kecocokan layanan IT/software development Geekgarden."

    return {
        "confidence_status": status,
        "confidence_score": score,
        "project_service_type": matched_services[0] if matched_services else "Lainnya / Non-IT",
        "matched_services": ", ".join(matched_services) if matched_services else "-",
        "fit_reason": reason,
    }


import html as _html
import hashlib as _hashlib
import xml.etree.ElementTree as _ET

try:
    import primp as _primp
except Exception:
    _primp = None


def _make_browser_client(timeout: int = 15):
    """Buat HTTP client per-thread dengan TLS fingerprint Chrome."""
    if _primp is not None:
        for prof in ("chrome", "chrome_128", "chrome_127", None):
            try:
                return _primp.Client(impersonate=prof, timeout=timeout) if prof else _primp.Client(timeout=timeout)
            except Exception:
                continue
    sess = requests.Session()
    sess.headers.update(_HTTP_HEADERS)
    return sess


_B2B_BLOCKED_DOMAINS = (
    "freelancer.com", "upwork.com", "fiverr.com", "fastwork.id", "guru.com",
    "peopleperhour.com", "wikipedia.org", "wikimedia.org", "mapcarta.com",
    "maps.apple.com", "maps.google.com", "jobstreet.", "glints.com", "kalibrr.com",
    "karir.com", "loker.id", "indeed.com", "glassdoor.com", "dealls.com",
    "kitalulus.com", "berhitung.id", "bagitekno.net", "easeus.com", "minitool.com",
    "sourceforge.net", "xda-developers.com", "liputan6.com", "katadata.co.id",
)

# Wajib cocok pada JUDUL proyek/tender (bukan teks halaman di sekitarnya)
_IT_TITLE_RE = re.compile(
    r"\b(sistem informasi|aplikasi|modul aplikasi|software|perangkat lunak|website|web app|web pos|"
    r"portal web|portal layanan|mobile app|android|ios|flutter|erp|crm|hris|simrs|siakad|"
    r"sistem kasir|manajemen stok|inventory|e-government|e-office|dashboard|data warehouse|"
    r"data analytics|business intelligence|big data|machine learning|artificial intelligence|"
    r"\bai\b|chatbot|nlp|ocr|automation|otomasi|cloud|devops|cyber\s?security|keamanan informasi|"
    r"keamanan siber|audit ti|audit it|integrasi sistem|rest api|database|basis data|ui/ux|"
    r"pengembangan sistem|pembuatan sistem|pemeliharaan sistem|pemeliharaan aplikasi|"
    r"perbaikan.*aplikasi|peningkatan.*aplikasi|smart city|spbe|digitalisasi|geospasial|iot|"
    r"developer|programmer|laravel|python|golang|react|nextjs|wordpress)\b",
    re.IGNORECASE,
)

_NON_IT_NOISE_RE = re.compile(
    r"\b(konstruksi|pembangunan gedung|rehabilitasi gedung|renovasi gedung|"
    r"jalan dan jembatan|pengawasan teknis jalan|saluran drainase|irigasi|aspal|beton|"
    r"makan minum|catering|alat tulis kantor|\batk\b|obat-obatan|alat kesehatan|alkes|"
    r"cleaning service|jasa kebersihan|jasa keamanan|satpam|kendaraan dinas|sewa mobil|"
    r"jasa pembuatan|mulai\s*rp|skripsi|tugas kuliah|tugas akhir|joki tugas|"
    r"lowongan kerja|loker|we are hiring|open to work|#opentowork|kirim cv|"
    r"akun google play|godev|video tutorial|follower|subscribe|jual akun|beli akun|"
    r"foto produk|fotografi|administrasi|admin toko|florist|perempuan|laki-laki|"
    r"instruktur|tutor|kursus|mengajar|internal tester|google playstore|qa tester|"
    r"digital marketing|business development|social media|content writer|copywriter|"
    r"technical writer|tehnikal writer|desain logo|video editor|edit video|"
    r"jurusan|program studi|prodi|kampus terbaik|universitas terbaik|alumni|fakultas|beasiswa|wisuda|peluang kerja|masa depan karier|kisah sukses|jadi ceo|anak tukang|cara aktivasi windows|angka romawi)\b",
    re.IGNORECASE,
)

_CANCELLED_RE = re.compile(
    r"\b(batal|dibatalkan|tender gagal|paket gagal|sudah selesai)\b",
    re.IGNORECASE,
)

_FOREIGN_CURRENCY_RE = re.compile(
    r"\b(USD|INR|EUR|GBP|AUD|CAD|SGD|MYR|PHP|PKR|NGN)\b|\$\s?\d+|\b(EST|PST|GMT|IST)\b"
)

_B2B_STRONG_RE = re.compile(
    r"(spse\.inaproc\.id|eproc\.|\.go\.id|projects\.co\.id|"
    r"\b(lpse|lkpp|inaproc|sirup|tender|lelang|pengadaan|non-tender|rfp|rfq|"
    r"prakualifikasi|bumn|bumd|kementerian|dinas|pemprov|pemkab|pemkot|rsud|"
    r"pt\.?|cv\.?|tbk|perusahaan|instansi|korporat|vendor|software house)\b)",
    re.IGNORECASE,
)

_QUERY_STOPWORDS = {
    "tender", "pengadaan", "lelang", "lpse", "inaproc", "indonesia", "bumn", "pt",
    "rfp", "rfq", "vendor", "software", "house", "butuh", "cari", "perusahaan",
    "instansi", "jasa", "pembuatan", "pengembangan", "proyek", "project", "it",
    "custom", "dan", "di", "untuk", "yang", "all",
}


def _clean_b2b_text(val: str) -> str:
    s = _html.unescape(str(val or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    s = s.replace("\xa0", " ").replace("&nbsp;", " ").replace("Â", "")
    return re.sub(r"\s+", " ", s).strip()


def _extract_short_terms(keyword: str) -> list[str]:
    """Ubah keyword panjang dari n8n menjadi 1-2 kata inti untuk pencarian portal."""
    kw_low = _clean_b2b_text(keyword).lower()
    terms = []
    for phrase in ("sistem informasi", "aplikasi", "erp", "crm", "website", "mobile", "flutter", "data", "ai", "software", "dashboard"):
        if phrase in kw_low and phrase not in terms:
            terms.append(phrase)
    for tok in re.findall(r"[a-z0-9]+", kw_low):
        if len(tok) >= 3 and tok not in _QUERY_STOPWORDS and tok not in terms:
            terms.append(tok)
    if not terms:
        terms = ["sistem informasi", "aplikasi"]
    return terms[:3]


def _is_valid_indo_b2b(title: str, desc: str, url: str) -> bool:
    t = _clean_b2b_text(title)
    d = _clean_b2b_text(desc)
    u = (url or "").strip()
    if not t or len(t) < 8 or not u or not u.lower().startswith(("http://", "https://")):
        return False
    ul = u.lower()
    if any(bad in ul for bad in _B2B_BLOCKED_DOMAINS):
        return False
    if "linkedin.com/in/" in ul or "linkedin.com/pub/" in ul or "linkedin.com/jobs/" in ul:
        return False
    if _CANCELLED_RE.search(t) or _CANCELLED_RE.search(d):
        return False
    if _NON_IT_NOISE_RE.search(t) or _NON_IT_NOISE_RE.search(d):
        return False
    if _FOREIGN_CURRENCY_RE.search(f"{t} {d}") and ".id" not in ul:
        return False
    # Wajib JUDUL sendiri cocok dengan pengembangan IT/software
    if not _IT_TITLE_RE.search(t):
        return False
    if not _B2B_STRONG_RE.search(f"{t} {d} {ul}"):
        return False
    return True


def _score_b2b_fit(title: str, desc: str, is_official_tender: bool = False) -> dict:
    """Evaluasi kecocokan GeekGarden dan beri prioritas untuk tender resmi B2B/pemerintah."""
    fit = evaluate_geekgarden_confidence(title, desc, "web mobile custom software enterprise")
    score = int(fit.get("confidence_score") or 0)
    if is_official_tender:
        # Tender IT resmi SPSE/BUMN selalu punya urgensi B2B tinggi
        score = min(96, max(score + 18, 80))
    else:
        # Proyek marketplace lokal dibatasi di bawah tender resmi
        score = min(84, score)
    fit["confidence_score"] = score
    if score >= 80:
        fit["confidence_status"] = "Fix Bisa Masuk"
    elif score >= 55:
        fit["confidence_status"] = "Fifty-Fifty"
    else:
        fit["confidence_status"] = "Tidak Bisa"
    return fit


def _scrape_rss_query(query_str: str, default_source: str, keyword: str, max_results: int = 10) -> list[dict]:
    """Parser XML RSS Google News Indonesia (pakai ET.fromstring agar <link> terbaca)."""
    q = urllib.parse.quote(f"{query_str} when:180d")
    rss_url = f"https://news.google.com/rss/search?q={q}&hl=id&gl=ID&ceid=ID:id"
    rows = []
    try:
        r = requests.get(rss_url, headers=_HTTP_HEADERS, timeout=12)
        if r.status_code != 200:
            return rows
        root = _ET.fromstring(r.content)
        for item in root.findall(".//item"):
            title = _clean_b2b_text(item.findtext("title") or "")
            link = (item.findtext("link") or "").strip()
            desc = _clean_b2b_text(item.findtext("description") or "")
            pub_date = (item.findtext("pubDate") or "").strip()
            src_el = item.find("source")
            src_name = _clean_b2b_text(src_el.text) if src_el is not None and src_el.text else default_source

            # Hilangkan suffix nama media di ujung judul Google News agar bersih
            clean_title = re.sub(r"\s+-\s+[^-]+$", "", title).strip() or title
            raw_check_desc = f"{desc} | {src_name}"
            if not _is_valid_indo_b2b(clean_title, raw_check_desc, link):
                continue
            context_desc = f"{desc} | Instansi/Sumber: {src_name} | Pengadaan & Proyek IT B2B Indonesia"

            fit = _score_b2b_fit(clean_title, context_desc, is_official_tender=True)
            if fit.get("confidence_score", 0) < 65:
                continue

            rows.append({
                "platform": "b2b_indonesia",
                "source_platform": f"Pengadaan/B2B IT ({src_name})",
                "title": clean_title,
                "company": src_name,
                "budget": "Proyek/Pengadaan B2B IDR",
                "skills": keyword,
                "region_indonesia": True,
                **fit,
                "content": context_desc[:420],
                "published_at": pub_date or time.strftime("%Y-%m-%d %H:%M:%S"),
                "url": link,
            })
            if len(rows) >= max_results:
                break
    except Exception:
        pass
    return rows


def _fetch_one_spse_portal(inst: str, mode: str, search_terms: list[str], keyword: str, max_per_portal: int) -> list[dict]:
    """Tarik paket Tender (lelang) atau Non-Tender (pl) langsung dari spse.inaproc.id."""
    client = _make_browser_client(timeout=15)
    base = f"https://spse.inaproc.id/{inst}"
    page_path = "lelang" if mode == "lelang" else "nontender"
    dt_suffix = "dt/lelang" if mode == "lelang" else "dt/pl"
    detail_seg = "lelang" if mode == "lelang" else "nontender"
    detail_end = "pengumumanlelang" if mode == "lelang" else "pengumumanpl"
    rows = []
    seen_ids = set()

    try:
        r = client.get(f"{base}/{page_path}")
        if getattr(r, "status_code", 0) != 200:
            return rows
        tok_m = re.search(r"authenticityToken\s*[:=]\s*['\"]([a-f0-9]+)['\"]", r.text)
        if not tok_m:
            return rows
        token = tok_m.group(1)

        dt_m = re.search(rf"['\"]([^'\"]*/{dt_suffix}[^'\"]*)['\"]", r.text)
        endpoint = dt_m.group(1) if dt_m else f"/{inst}/{dt_suffix}"
        if not endpoint.startswith("http"):
            endpoint = f"https://spse.inaproc.id{endpoint}"

        queries = list(dict.fromkeys([*search_terms[:2], "aplikasi", "sistem informasi", ""]))
        for q_term in queries:
            if len(rows) >= max_per_portal:
                break
            payload = {
                "draw": "1",
                "start": "0",
                "length": "100",
                "search[value]": q_term,
                "search[regex]": "false",
                "order[0][column]": "0",
                "order[0][dir]": "desc",
                "authenticityToken": token,
            }
            for ci in range(5):
                payload[f"columns[{ci}][data]"] = str(ci)
                payload[f"columns[{ci}][name]"] = ""
                payload[f"columns[{ci}][searchable]"] = "true"
                payload[f"columns[{ci}][orderable]"] = "true"
                payload[f"columns[{ci}][search][value]"] = ""
                payload[f"columns[{ci}][search][regex]"] = "false"

            res = client.post(
                endpoint,
                data=payload,
                headers={"X-Requested-With": "XMLHttpRequest", "Referer": f"{base}/{page_path}"},
            )
            if getattr(res, "status_code", 0) != 200:
                continue
            data_rows = (res.json() or {}).get("data") or []
            for cols in data_rows:
                if not isinstance(cols, list) or len(cols) < 4:
                    continue
                kode = _clean_b2b_text(cols[0])
                nama_paket = _clean_b2b_text(cols[1])
                instansi = _clean_b2b_text(cols[2])
                tahap = _clean_b2b_text(cols[3])
                hps = _clean_b2b_text(cols[4]) if len(cols) > 4 else "Lihat HPS di SPSE"

                if not kode or kode in seen_ids:
                    continue
                # Buang paket yang batal/gagal/selesai baik di judul maupun di tahap
                if _CANCELLED_RE.search(nama_paket) or _CANCELLED_RE.search(tahap):
                    continue
                # Buang rekrutmen tenaga ahli perorangan (bukan vendor/software house)
                if re.search(r"\b(tenaga ahli|konsultan perorangan|jasa perorangan)\b", nama_paket, re.I):
                    continue

                full_url = f"{base}/{detail_seg}/{kode}/{detail_end}"
                desc = f"Instansi: {instansi} | Tahap: {tahap} | HPS: {hps} | Paket {'Tender' if mode == 'lelang' else 'Non-Tender'} SPSE INAPROC ({inst.upper()})"
                if not _is_valid_indo_b2b(nama_paket, desc, full_url):
                    continue

                fit = _score_b2b_fit(nama_paket, desc, is_official_tender=True)
                seen_ids.add(kode)
                rows.append({
                    "platform": "b2b_indonesia",
                    "source_platform": f"SPSE INAPROC ({inst.upper()} - {'Tender' if mode == 'lelang' else 'Non-Tender'})",
                    "package_stage": tahap or "Pengumuman SPSE",
                    "title": nama_paket,
                    "company": instansi or f"LPSE {inst.upper()}",
                    "budget": hps or "APBN/APBD",
                    "skills": keyword,
                    "region_indonesia": True,
                    **fit,
                    "content": desc[:450],
                    "published_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "url": full_url,
                })
                if len(rows) >= max_per_portal:
                    break
    except Exception:
        pass
    return rows


_PRIORITY_SPSE_SLUGS = [
    "lkpp", "kemenkeu", "komdigi", "kemkes", "pu", "kemenhub", "kemenag",
    "kemendagri", "kemenperin", "kemendag", "pertanian", "esdm", "atrbpn",
    "brin", "bps", "bpkp", "bssn", "bmkg", "bappenas", "polri", "kejaksaan",
    "mahkamahagung", "dpr", "bkn", "kpu", "kemensos", "kkp", "kemnaker",
    "jakarta", "jatengprov", "jogjaprov", "jabarprov", "jatimprov", "bantenprov",
    "baliprov", "sumutprov", "sulselprov", "kaltimprov", "riau", "lampungprov",
    "semarangkota", "jogjakota", "surakarta", "magelangkota", "magelangkab",
    "surabaya", "bandung", "makassar", "bekasikota", "tangerangkota", "depok",
    "malangkota", "denpasarkota", "ui", "undip",
    "basarnas", "big", "bnn", "bnpp", "kemenkopukm", "kemenpora", "kemhan",
]


def _load_active_spse_slugs() -> list[str]:
    """Muat daftar portal SPSE INAPROC aktif dari backend/lpse_portals.json (prioritas di depan)."""
    cfg = Path(__file__).with_name("lpse_portals.json")
    loaded = []
    if cfg.exists():
        try:
            loaded = json.loads(cfg.read_text(encoding="utf-8")).get("spse_slugs") or []
        except Exception:
            loaded = []
    if not loaded:
        return list(_PRIORITY_SPSE_SLUGS)
    loaded_set = set(loaded)
    ordered = [s for s in _PRIORITY_SPSE_SLUGS if s in loaded_set]
    ordered.extend(sorted(loaded_set - set(ordered)))
    return ordered


def scrape_spse_inaproc(keyword: str, max_results: int = 50) -> list[dict]:
    """Ambil paket Tender & Non-Tender IT aktif dari 61 portal resmi SPSE INAPROC."""
    kw_clean = re.sub(r"\s+", " ", (keyword or "").strip())
    if kw_clean and len(kw_clean.split()) <= 3:
        search_terms = [kw_clean]
    else:
        search_terms = _extract_short_terms(kw_clean) or ["aplikasi", "sistem informasi"]

    slugs = _load_active_spse_slugs()
    # Untuk permintaan besar (>30), sapu semua 61 portal (Tender + Non-Tender); permintaan kecil cukup 25 portal prioritas
    target_slugs = slugs if max_results > 30 else slugs[:25]
    max_per_portal = max(4, min(15, max_results // 4))

    jobs = [(slug, mode) for slug in target_slugs for mode in ("lelang", "pl")]
    rows = []
    seen = set()

    with ThreadPoolExecutor(max_workers=16) as ex:
        futs = [
            ex.submit(_fetch_one_spse_portal, slug, mode, search_terms, kw_clean or "aplikasi", max_per_portal)
            for slug, mode in jobs
        ]
        for fut in as_completed(futs):
            try:
                batch = fut.result() or []
            except Exception:
                continue
            for item in batch:
                key = (item.get("url") or item.get("title") or "").strip().lower()
                if key and key not in seen:
                    seen.add(key)
                    rows.append(item)
            if len(rows) >= max_results * 2:
                for pending in futs:
                    pending.cancel()
                break

    rows.sort(key=lambda r: (r.get("confidence_score") or 0), reverse=True)
    return rows[:max_results]


def scrape_eproc_pln(keyword: str, max_results: int = 8) -> list[dict]:
    """Ambil pengadaan IT resmi dari portal E-Proc PLN (BUMN Indonesia)."""
    rows = []
    try:
        client = _make_browser_client(timeout=15)
        r = client.get("https://eproc.pln.co.id/")
        if getattr(r, "status_code", 0) != 200 or not r.text:
            return rows
        tree = lxml_html.fromstring(r.text)
        seen = set()
        for tr in tree.xpath("//table//tr"):
            cells = [_clean_b2b_text(" ".join(td.xpath(".//text()"))) for td in tr.xpath("./td")]
            cells = [c for c in cells if c]
            if len(cells) < 2:
                continue
            title = max(cells, key=len)
            if len(title) < 15:
                continue
            hrefs = tr.xpath(".//a/@href")
            href = hrefs[0].strip() if hrefs else ""
            if href and not href.startswith("http") and not href.startswith("javascript"):
                url = urllib.parse.urljoin("https://eproc.pln.co.id/", href)
            else:
                slug = _hashlib.md5(title.encode("utf-8")).hexdigest()[:10]
                url = f"https://eproc.pln.co.id/#tender-{slug}"

            desc = f"PT PLN (Persero) E-Procurement — {' | '.join(cells[:5])}"
            if not _is_valid_indo_b2b(title, desc, url):
                continue
            key = title.lower()
            if key in seen:
                continue
            seen.add(key)

            fit = _score_b2b_fit(title, desc, is_official_tender=True)
            rows.append({
                "platform": "b2b_indonesia",
                "source_platform": "E-Proc PT PLN (Persero)",
                "title": title,
                "company": "PT PLN (Persero)",
                "budget": "Tender BUMN IDR",
                "skills": keyword,
                "region_indonesia": True,
                **fit,
                "content": desc[:450],
                "published_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "url": url,
            })
            if len(rows) >= max_results:
                break
    except Exception:
        pass
    return rows


def scrape_projects_coid(keyword: str, max_results: int = 8) -> list[dict]:
    """Ambil proyek pengembangan software/web/mobile lokal Indonesia dari Projects.co.id."""
    rows = []
    seen = set()
    client = _make_browser_client(timeout=15)
    terms = _extract_short_terms(keyword)

    for term in terms[:2]:
        if len(rows) >= max_results:
            break
        try:
            q = urllib.parse.quote(term)
            url = f"https://projects.co.id/public/browse_projects/listing?search={q}"
            r = client.get(url)
            if getattr(r, "status_code", 0) != 200 or not r.text:
                continue
            tree = lxml_html.fromstring(r.text)
            links = tree.xpath("//a[contains(@href, '/public/browse_projects/view/')]")
            for a in links:
                href = (a.get("href") or "").strip()
                title = _clean_b2b_text(" ".join(a.xpath(".//text()")))
                if not title or len(title) < 8 or not href:
                    continue
                full_url = href if href.startswith("http") else f"https://projects.co.id{href}"
                if full_url in seen:
                    continue

                # Ambil hanya container terdekat (div[1]) agar tidak bocor dari kartu lain
                card_txt = _clean_b2b_text(" ".join(a.xpath("./ancestor::div[1]//text()")))[:350]
                if not _is_valid_indo_b2b(title, card_txt, full_url):
                    continue

                bmatch = re.search(r"Rp[\s\d\.,\-]+", card_txt, re.I)
                budget_str = bmatch.group(0).strip() if bmatch else "IDR (Projects.co.id)"

                fit = _score_b2b_fit(title, card_txt, is_official_tender=False)
                if fit.get("confidence_score", 0) < 55:
                    continue

                seen.add(full_url)
                rows.append({
                    "platform": "b2b_indonesia",
                    "source_platform": "Projects.co.id",
                    "title": title,
                    "company": "Klien Projects.co.id (Indonesia)",
                    "budget": budget_str,
                    "skills": keyword,
                    "region_indonesia": True,
                    **fit,
                    "content": f"{card_txt} | Proyek Pengembangan Sistem/Aplikasi Indonesia",
                    "published_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "url": full_url,
                })
                if len(rows) >= max_results:
                    break
        except Exception:
            continue
    return rows


def scrape_b2b_tender_rss(keyword: str, max_results: int = 10) -> list[dict]:
    """Pengumuman pengadaan/tender/pengembangan IT BUMN, Pemda & korporat Indonesia (ramah IP cloud)."""
    terms = _extract_short_terms(keyword)
    term = terms[0] if terms else "sistem informasi"
    queries = [
        f"pengadaan {term} pemerintah OR kementerian OR dinas OR pemprov",
        f"pengembangan {term} aplikasi BUMN OR perusahaan Indonesia",
        "tender sistem informasi OR aplikasi LPSE OR INAPROC OR SPBE",
        "digitalisasi ERP OR aplikasi BUMN OR PT OR instansi Indonesia",
    ]
    rows = []
    seen = set()
    for q in queries:
        if len(rows) >= max_results:
            break
        for r in _scrape_rss_query(q, "Pengadaan IT Indonesia", keyword, max_results=max_results):
            key = (r.get("title") or r.get("url") or "").lower()
            if key and key not in seen:
                seen.add(key)
                rows.append(r)
            if len(rows) >= max_results:
                break
    return rows[:max_results]



_NON_SW_PROCUREMENT_RE = re.compile(
    r"\b(konsultan\s+individu|tenaga\s+ahli|tenaga\s+sub\s+profesional|tenaga\s+pendukung|"
    r"tenaga\s+teknis|perorangan|workshop|pelatihan|bimtek|bimbingan\s+teknis|seminar|webinar|"
    r"awareness|sosialisasi|event\s+organizer|navigasi\s+bawah\s+air|catering|cleaning\s+service|"
    r"alat\s+tulis|konstruksi|pembangunan\s+gedung|renovasi|perangkat\s+keras|seat\s+management|adsense|wtb|"
    r"pengadaan\s+(?:laptop|komputer|pc|server|storage|switch|router|printer|cctv|ups))\b",
    re.I,
)

_IT_BUMN_SIGNAL_RE = re.compile(
    r"\b(aplikasi|sistem\s+informasi|software|perangkat\s+lunak|website|portal|"
    r"erp|crm|cloud|server|data\s+center|keamanan\s+informasi|siber|cyber|"
    r"digitalisasi|perangkat\s+it|teknologi\s+informasi|jaringan|dashboard|"
    r"integrasi|spbe|ai|analytics|mobile|web|it\b|ti\b)",
    re.I,
)


def scrape_eproc_pos(keyword: str, max_results: int = 12) -> list[dict]:
    """Ambil pengumuman pengadaan/lelang aktif bidang IT dari E-Proc PT Pos Indonesia."""
    url = "https://eproc.posindonesia.co.id/pengumuman-lelang"
    rows = []
    seen = set()
    kw_terms = [t for t in re.findall(r"[a-z0-9]{3,}", (keyword or "").lower()) if t not in {"dan", "untuk", "yang", "dari"}]
    try:
        client = primp.Client(impersonate="random", timeout=12, follow_redirects=True)
        try:
            resp = client.get(url)
        finally:
            _c_close = getattr(client, "close", None)
            if callable(_c_close):
                try:
                    _c_close()
                except Exception:
                    pass
            del client
        if resp.status_code != 200 or not resp.text:
            return rows
        trs = re.findall(r"<tr[^>]*>(.*?)</tr>", resp.text, re.S | re.I)
        for tr in trs[1:]:
            tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S | re.I)
            if len(tds) < 4:
                continue
            link_m = re.search(r'href=["\x27]([^"\x27]+)["\x27]', tds[1], re.I)
            detail_url = link_m.group(1).strip() if link_m else url
            if detail_url.startswith("/"):
                detail_url = f"https://eproc.posindonesia.co.id{detail_url}"

            a_m = re.search(r"<a[^>]*>(.*?)</a>", tds[1], re.S | re.I)
            title = _clean_b2b_text(a_m.group(1) if a_m else tds[1])
            jadwal = _clean_b2b_text(re.sub(r"<a[^>]*>.*?</a>", "", tds[1], flags=re.S | re.I))
            metode = _clean_b2b_text(tds[2])
            anggaran_raw = _clean_b2b_text(tds[3])
            budget = f"Rp {anggaran_raw}" if anggaran_raw and re.search(r"\d", anggaran_raw) else "Lihat Pengumuman E-Proc Pos"

            if not title or len(title) < 8:
                continue
            if _NON_SW_PROCUREMENT_RE.search(title):
                continue
            # Wajib relevan IT/digital atau cocok keyword spesifik
            low_title = title.lower()
            if not _IT_BUMN_SIGNAL_RE.search(title) and not any(t in low_title for t in kw_terms):
                continue

            desc = f"Instansi: PT Pos Indonesia (Persero) | Metode: {metode} | {jadwal} | Anggaran: {budget} | Pengumuman Lelang E-Proc BUMN"
            fit = _score_b2b_fit(title, desc, is_official_tender=True)
            if fit.get("confidence_score", 0) < 60:
                continue

            key = (detail_url or title).lower()
            if key in seen:
                continue
            seen.add(key)

            rows.append({
                "platform": "b2b_indonesia",
                "source_platform": "E-Proc Pos Indonesia (BUMN)",
                "title": title,
                "company": "PT Pos Indonesia (Persero)",
                "budget": budget,
                "skills": keyword,
                "region_indonesia": True,
                **fit,
                "content": desc[:420],
                "published_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "url": detail_url,
            })
            if len(rows) >= max_results:
                break
    except Exception:
        pass
    return rows



_SAAS_LICENSE_NOISE_RE = re.compile(
    r"\b(langganan\s+(?:aplikasi|software|zoom|canva|capcut|adobe|internet|bandwidth|cloud|domain|hosting)|"
    r"sewa\s+(?:zoom|aplikasi\s+video|kendaraan|gedung|mesin|laptop|komputer)|"
    r"perpanjangan\s+(?:lisensi|domain|ssl|hosting|antivirus)|"
    r"pembelian\s+lisensi|lisensi\s+(?:microsoft|office|windows|adobe|antivirus|kaspersky|vmware|autodesk)|"
    r"zoom\s+meeting|video\s+zoom|capcut|canva|chatgpt|google\s+workspace|microsoft\s*365|office\s*365|"
    r"antivirus|kaspersky|fortinet|mikrotik|cisco|printer|toner|catridge|atk|alat\s+jaringan|layanan\s+(?:second\w*\s+)?internet|perpanjangan\s+(?:whatsapp|pengaman\s+it|managed\s+security))\b",
    re.I,
)

_SIRUP_COLUMNS = [
    "", "paket", "pagu", "jenisPengadaan", "isPDN", "isUMK",
    "metode", "pemilihan", "kldi", "satuanKerja", "lokasi", "id",
]


def _format_rupiah_short(pagu) -> str:
    try:
        val = float(pagu)
    except Exception:
        return "Lihat Pagu di SIRUP"
    if val >= 1_000_000_000:
        return f"Rp {val / 1_000_000_000:,.2f} M".replace(",", "_").replace(".", ",").replace("_", ".")
    if val >= 1_000_000:
        return f"Rp {val / 1_000_000:,.1f} Jt".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"Rp {int(val):,}".replace(",", ".")


def scrape_sirup_inaproc(keyword: str, max_results: int = 40, min_pagu: int = 50_000_000) -> list[dict]:
    """Tarik paket RUP (Rencana Umum Pengadaan) IT nasional dari SIRUP INAPROC (TA 2027 & 2026), urut pagu terbesar."""
    kw_clean = re.sub(r"\s+", " ", (keyword or "").strip())
    if kw_clean and len(kw_clean.split()) <= 3:
        search_term = kw_clean
    else:
        terms = _extract_short_terms(kw_clean)
        search_term = terms[0] if terms else "aplikasi"

    rows = []
    seen = set()
    client = primp.Client(impersonate="random", timeout=15, follow_redirects=True)
    try:
        headers = {
            "X-Requested-With": "XMLHttpRequest",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Referer": "https://sirup.inaproc.id/sirup/caripaketctr/index",
        }

        try:
            client.get("https://sirup.inaproc.id/sirup/caripaketctr/index")
        except Exception:
            return rows

        for tahun in ("2027", "2026"):
            if len(rows) >= max_results:
                break
            for start_offset in (0, 100):
                if len(rows) >= max_results:
                    break
                params = {
                    "tahunAnggaran": tahun,
                    "jenisPengadaan": "",
                    "metodePengadaan": "",
                    "minPagu": str(min_pagu) if min_pagu else "",
                    "maxPagu": "",
                    "bulan": "",
                    "lokasi": "",
                    "kldi": "",
                    "pdn": "",
                    "ukm": "",
                    "draw": "1",
                    "start": str(start_offset),
                    "length": "100",
                    "search[value]": search_term,
                    "search[regex]": "false",
                    "order[0][column]": "2",
                    "order[0][dir]": "desc",
                }
                for idx_c, col_name in enumerate(_SIRUP_COLUMNS):
                    params[f"columns[{idx_c}][data]"] = col_name
                    params[f"columns[{idx_c}][name]"] = ""
                    params[f"columns[{idx_c}][searchable]"] = "false" if idx_c == 0 else "true"
                    params[f"columns[{idx_c}][orderable]"] = "false" if idx_c == 0 else "true"
                    params[f"columns[{idx_c}][search][value]"] = ""
                    params[f"columns[{idx_c}][search][regex]"] = "false"

                try:
                    res = client.get("https://sirup.inaproc.id/sirup/caripaketctr/search", params=params, headers=headers)
                    if res.status_code != 200 or not res.text:
                        break
                    items = (res.json() or {}).get("data") or []
                except Exception:
                    break

                if not items:
                    break

                for it in items:
                    if not isinstance(it, dict):
                        continue
                    paket_id = it.get("id")
                    title = _clean_b2b_text(it.get("paket") or "")
                    if not title or len(title) < 8:
                        continue
                    if _NON_SW_PROCUREMENT_RE.search(title) or _SAAS_LICENSE_NOISE_RE.search(title):
                        continue

                    pagu_val = it.get("pagu") or 0
                    try:
                        if min_pagu and float(pagu_val) < min_pagu:
                            continue
                    except Exception:
                        pass

                    kldi = _clean_b2b_text(it.get("kldi") or "Instansi Pemerintah RI")
                    satker = _clean_b2b_text(it.get("satuanKerja") or "")
                    lokasi = _clean_b2b_text(it.get("lokasi") or "Indonesia")
                    metode = _clean_b2b_text(it.get("metode") or "")
                    jenis = _clean_b2b_text(it.get("jenisPengadaan") or "")
                    pemilihan = _clean_b2b_text(it.get("pemilihan") or f"TA {tahun}")
                    budget = _format_rupiah_short(pagu_val)
                    detail_url = (
                        f"https://sirup.inaproc.id/sirup/rup/detailPaketPenyedia2020?idPaket={paket_id}"
                        if paket_id else "https://sirup.inaproc.id/sirup/caripaketctr/index"
                    )

                    desc = (
                        f"Instansi: {kldi}"
                        + (f" ({satker})" if satker else "")
                        + f" | Pagu: {budget} | Metode: {metode} | Jenis: {jenis} | Jadwal Pemilihan: {pemilihan} | Lokasi: {lokasi} | RUP SIRUP INAPROC TA {tahun}"
                    )
                    fit = _score_b2b_fit(title, desc, is_official_tender=True)
                    if fit.get("confidence_score", 0) < 60:
                        continue

                    key = str(paket_id) if paket_id else title.lower()
                    if key in seen:
                        continue
                    seen.add(key)

                    rows.append({
                        "platform": "b2b_indonesia",
                        "source_platform": f"SIRUP INAPROC (RUP TA {tahun})",
                        "title": title,
                        "company": kldi,
                        "budget": budget,
                        "skills": keyword,
                        "region_indonesia": True,
                        **fit,
                        "content": desc[:450],
                        "published_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "url": detail_url,
                    })
                    if len(rows) >= max_results:
                        break

        rows.sort(key=lambda r: (r.get("confidence_score") or 0), reverse=True)
        return rows[:max_results]
    finally:
        _c_close = getattr(client, 'close', None)
        if callable(_c_close):
            try:
                _c_close()
            except Exception:
                pass
        del client


def run_project_hunter(
    keyword: str,
    sources: str = "all",
    region_indonesia: bool = True,
    max_results: int = 15,
    harvest_fn=None,
) -> list[dict]:
    """Orkestrator pengadaan resmi Indonesia (SPSE INAPROC 61 portal + SIRUP Nasional + E-Proc BUMN + Projects.co.id)."""
    sync_geekgarden_web_keywords()
    src = (sources or "all").strip().lower()

    tasks = []
    if src in ("all", "lpse", "spse", "tender"):
        tasks.append(lambda: scrape_spse_inaproc(keyword, max_results))
    if src in ("all", "sirup", "rup"):
        tasks.append(lambda: scrape_sirup_inaproc(keyword, max_results))
    if src in ("all", "bumn", "pln", "pos", "corporate", "rfp"):
        tasks.append(lambda: scrape_eproc_pln(keyword, max(8, max_results // 2)))
        tasks.append(lambda: scrape_eproc_pos(keyword, max(8, max_results // 2)))
    if src in ("all", "projects_coid"):
        tasks.append(lambda: scrape_projects_coid(keyword, max(6, max_results // 3)))

    collected = []
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(fn) for fn in tasks]
        for fut in as_completed(futs):
            try:
                collected.extend(fut.result() or [])
            except Exception:
                pass

    # Fallback RSS berita hanya dipakai jika portal resmi 0 (misal kena geo-block IP cloud HF)
    if not collected and src in ("all", "bumn", "corporate", "rfp"):
        try:
            collected.extend(scrape_b2b_tender_rss(keyword, max_results) or [])
        except Exception:
            pass

    dedup = []
    seen = set()
    for r in collected:
        title = r.get("title") or ""
        if _NON_SW_PROCUREMENT_RE.search(title) or _SAAS_LICENSE_NOISE_RE.search(title):
            continue
        if r.get("confidence_score", 0) < 60 or r.get("confidence_status") == "Tidak Bisa":
            continue
        key = (r.get("url") or title).strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        dedup.append(r)

    try:
        from backend.sales_radar_sources import collect_all_wave_sources
        _wave_rows = collect_all_wave_sources(keyword=keyword)
        _seen_u = {str(x.get("url") or "").strip().lower() for x in dedup if x.get("url")}
        _seen_t = {str(x.get("title") or "").strip().lower() for x in dedup if x.get("title")}
        for _wr in _wave_rows:
            _wu = str(_wr.get("url") or "").strip().lower()
            _wt = str(_wr.get("title") or "").strip().lower()
            if (_wu and _wu in _seen_u) or (_wt and _wt in _seen_t):
                continue
            if _wu:
                _seen_u.add(_wu)
            if _wt:
                _seen_t.add(_wt)
            dedup.append(_wr)
    except Exception:
        pass

    try:
        from backend.open_api import extract_project_contact, classify_project_stage, classify_signal_type
        for _item in dedup:
            _item.update(extract_project_contact(_item))
            _item.update(classify_project_stage(_item))
            _item["signal_type"] = classify_signal_type(_item)
    except Exception:
        pass
    dedup.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
    return dedup[:max_results]

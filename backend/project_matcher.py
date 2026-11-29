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


def scrape_spse_inaproc(keyword: str, max_results: int = 18) -> list[dict]:
    """Ambil paket tender & non-tender IT aktif langsung dari portal resmi SPSE INAPROC."""
    portals = (
        "lkpp", "jakarta", "jogjaprov", "jatengprov", "jabarprov",
        "jatimprov", "kemenkeu", "kemenkes", "bantenprov", "baliprov",
    )
    terms = _extract_short_terms(keyword)
    per_portal = max(4, (max_results // 2) + 1)
    collected = []

    jobs = [(inst, mode) for inst in portals for mode in ("lelang", "nontender")]
    with ThreadPoolExecutor(max_workers=6) as ex:
        futs = [ex.submit(_fetch_one_spse_portal, inst, mode, terms, keyword, per_portal) for inst, mode in jobs]
        for fut in as_completed(futs):
            try:
                collected.extend(fut.result() or [])
            except Exception:
                pass
    return collected[:max_results]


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


def run_project_hunter(
    keyword: str,
    sources: str = "all",
    region_indonesia: bool = True,
    max_results: int = 15,
    harvest_fn=None,
) -> list[dict]:
    """Orkestrator sumber project khusus klien B2B Indonesia + scoring confidence Geekgarden."""
    sync_geekgarden_web_keywords()
    per_source = max(6, max_results if sources != "all" else (max_results // 2) + 4)

    tasks = []
    if sources in ("all", "lpse", "spse", "tender"):
        tasks.append(lambda: scrape_spse_inaproc(keyword, max_results))
    if sources in ("all", "bumn", "pln", "corporate", "rfp"):
        tasks.append(lambda: scrape_eproc_pln(keyword, max(5, per_source // 2)))
        tasks.append(lambda: scrape_b2b_tender_rss(keyword, max_results))
    if sources in ("all", "projects_coid"):
        tasks.append(lambda: scrape_projects_coid(keyword, max(5, max_results // 3)))

    collected = []
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fn) for fn in tasks]
        for fut in as_completed(futs):
            try:
                collected.extend(fut.result() or [])
            except Exception:
                pass

    dedup = []
    seen = set()
    for r in collected:
        if r.get("confidence_score", 0) < 55 or r.get("confidence_status") == "Tidak Bisa":
            continue
        key = (r.get("url") or r.get("title") or "").strip().lower()
        if not key or key in seen:
            continue
        seen.add(key)
        dedup.append(r)

    dedup.sort(key=lambda x: x.get("confidence_score", 0), reverse=True)
    return dedup[:max_results]

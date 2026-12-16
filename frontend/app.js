/* ============================================================================
   DDC — Data Intelligence Portal (Live Server Data Controller)
   ============================================================================ */

const DDC_STATE = {
    page: document.body?.dataset?.page || 'dashboard',
    view: 'overview',
    rawRows: [],
    filteredRows: [],
    allProjects: [],
    filteredProjects: [],
    currentTierRows: [],
    projectTier: 'priority',
    projectSubtab: 'table',
    charts: {},
    inspectorRow: null,
    progressTimer: null,
    progressStart: 0
};

const VIEW_META = {
    overview: {
        title: 'Overview & Executive Insights',
        desc: 'Ringkasan otomatis kondisi data warehouse, sentimen publik, dan tren isu terkini.',
        showGlobalFilter: true,
        showTable: false
    },
    explorer: {
        title: 'Data Explorer',
        desc: 'Eksplorasi seluruh rekaman terstruktur lintas domain dengan filter multi-dimensi.',
        showGlobalFilter: true,
        showTable: true
    },
    insights: {
        title: 'Sentimen & Wilayah',
        desc: 'Analisis polarisasi geografis, tokoh dominan, dan distribusi sentimen publik.',
        showGlobalFilter: true,
        showTable: false
    },
    berita: {
        title: 'Portal Berita',
        desc: 'Pantau artikel berita tersimpan atau jalankan live scrape multi-engine.',
        showGlobalFilter: false,
        showTable: true
    },
    sosmed: {
        title: 'Social Media Monitor',
        desc: 'Analisis percakapan Instagram, TikTok, Facebook, X, Threads, dan LinkedIn.',
        showGlobalFilter: false,
        showTable: true
    },
    keyword: {
        title: 'Keyword & Trend Research',
        desc: 'Riset volume pencarian terkait dan lonjakan topik populer nasional.',
        showGlobalFilter: false,
        showTable: true
    },
    bank: {
        title: 'Bank Data (CSV)',
        desc: 'Arsip mentah hasil ekstraksi CSV terkelompok berdasarkan kategori dan engine.',
        showGlobalFilter: false,
        showTable: true
    },
    system: {
        title: 'Sistem & Cron Automation',
        desc: 'Status scheduler 8-jam, inventaris 9 skema PostgreSQL, dan kesiapan API.',
        showGlobalFilter: false,
        showTable: false
    }
};

const INDONESIA_REGIONS = {
    'Aceh': ['Banda Aceh', 'Aceh Besar', 'Lhokseumawe', 'Langsa', 'Meulaboh'],
    'Sumatera Utara': ['Medan', 'Deli Serdang', 'Binjai', 'Pematangsiantar', 'Tebing Tinggi'],
    'Sumatera Barat': ['Padang', 'Bukittinggi', 'Payakumbuh', 'Pariaman', 'Solok'],
    'Riau': ['Pekanbaru', 'Dumai', 'Kampar', 'Bengkalis', 'Siak'],
    'Kepulauan Riau': ['Batam', 'Tanjungpinang', 'Bintan', 'Karimun'],
    'Jambi': ['Jambi', 'Sungai Penuh', 'Muaro Jambi', 'Bungo'],
    'Sumatera Selatan': ['Palembang', 'Lubuklinggau', 'Prabumulih', 'Banyuasin'],
    'Bangka Belitung': ['Pangkalpinang', 'Bangka', 'Belitung'],
    'Bengkulu': ['Bengkulu', 'Rejang Lebong', 'Mukomuko'],
    'Lampung': ['Bandar Lampung', 'Metro', 'Lampung Selatan', 'Lampung Tengah'],
    'DKI Jakarta': ['Jakarta Pusat', 'Jakarta Selatan', 'Jakarta Barat', 'Jakarta Timur', 'Jakarta Utara', 'Kepulauan Seribu'],
    'Jawa Barat': ['Bandung', 'Bekasi', 'Bogor', 'Depok', 'Cimahi', 'Karawang', 'Sukabumi', 'Cirebon', 'Tasikmalaya'],
    'Banten': ['Tangerang', 'Tangerang Selatan', 'Serang', 'Cilegon', 'Lebak'],
    'Jawa Tengah': ['Semarang', 'Surakarta', 'Magelang', 'Salatiga', 'Pekalongan', 'Tegal', 'Banyumas', 'Cilacap', 'Kudus'],
    'DI Yogyakarta': ['Yogyakarta', 'Sleman', 'Bantul', 'Kulon Progo', 'Gunungkidul'],
    'Jawa Timur': ['Surabaya', 'Malang', 'Sidoarjo', 'Gresik', 'Kediri', 'Madiun', 'Jember', 'Banyuwangi', 'Pasuruan'],
    'Bali': ['Denpasar', 'Badung', 'Gianyar', 'Tabanan', 'Buleleng'],
    'Nusa Tenggara Barat': ['Mataram', 'Bima', 'Lombok Barat', 'Lombok Tengah', 'Sumbawa'],
    'Nusa Tenggara Timur': ['Kupang', 'Ende', 'Manggarai Barat', 'Sikka', 'Sumba Timur'],
    'Kalimantan Barat': ['Pontianak', 'Singkawang', 'Kubu Raya', 'Ketapang'],
    'Kalimantan Tengah': ['Palangka Raya', 'Kotawaringin Timur', 'Kotawaringin Barat'],
    'Kalimantan Selatan': ['Banjarmasin', 'Banjarbaru', 'Banjar', 'Tanah Bumbu'],
    'Kalimantan Timur': ['Samarinda', 'Balikpapan', 'Bontang', 'Kutai Kartanegara', 'Penajam Paser Utara', 'IKN'],
    'Kalimantan Utara': ['Tarakan', 'Bulungan', 'Nunukan'],
    'Sulawesi Utara': ['Manado', 'Bitung', 'Tomohon', 'Minahasa'],
    'Gorontalo': ['Gorontalo', 'Bone Bolango'],
    'Sulawesi Tengah': ['Palu', 'Poso', 'Morowali', 'Banggai'],
    'Sulawesi Barat': ['Mamuju', 'Polewali Mandar'],
    'Sulawesi Selatan': ['Makassar', 'Parepare', 'Palopo', 'Gowa', 'Maros'],
    'Sulawesi Tenggara': ['Kendari', 'Baubau', 'Konawe', 'Kolaka'],
    'Maluku': ['Ambon', 'Tual', 'Maluku Tengah'],
    'Maluku Utara': ['Ternate', 'Tidore Kepulauan', 'Halmahera'],
    'Papua': ['Jayapura', 'Biak Numfor', 'Kepulauan Yapen'],
    'Papua Barat': ['Manokwari', 'Fakfak'],
    'Papua Barat Daya': ['Sorong', 'Raja Ampat'],
    'Papua Tengah': ['Nabire', 'Mimika', 'Timika'],
    'Papua Pegunungan': ['Jayawijaya', 'Wamena'],
    'Papua Selatan': ['Merauke', 'Asmat']
};

const ISSUE_KEYWORDS = {
    politik: ['politik', 'dpr', 'pemilu', 'partai', 'presiden', 'menteri', 'istana', 'pilkada', 'parlemen', 'koalisi'],
    kebijakan: ['kebijakan', 'regulasi', 'perpres', 'pp ', 'uu ', 'aturan', 'apbn', 'subsidi', 'pajak', 'pemerintah'],
    mbg: ['mbg', 'makan bergizi', 'makan siang gratis', 'gizi gratis', 'badan gizi'],
    ikn: ['ikn', 'ibu kota nusantara', 'nusantara', 'penajam', 'oikn'],
    hukum: ['hukum', 'kpk', 'kejaksaan', 'polri', 'korupsi', 'sidang', 'pengadilan', 'tersangka', 'pidana', 'keamanan'],
    ekonomi: ['ekonomi', 'investasi', 'ihsg', 'rupiah', 'inflasi', 'umkm', 'ekspor', 'impor', 'bank', 'bisnis', 'pasar'],
    energi: ['energi', 'bbm', 'listrik', 'pln', 'pertamina', 'tambang', 'nikel', 'tol', 'infrastruktur', 'kereta'],
    lingkungan: ['bencana', 'banjir', 'longsor', 'gempa', 'karhutla', 'kebakaran hutan', 'iklim', 'polusi', 'lingkungan'],
    teknologi: ['teknologi', 'ai', 'kecerdasan buatan', 'digital', 'siber', 'startup', 'aplikasi', 'internet', 'data'],
    kesehatan: ['kesehatan', 'rumah sakit', 'bpjs', 'dokter', 'pendidikan', 'sekolah', 'kampus', 'mahasiswa', 'kurikulum'],
    sosial: ['sosial', 'masyarakat', 'buruh', 'warga', 'komunitas', 'budaya', 'wisata', 'olahraga']
};

/* ============================================================================
   UTILITIES & API HELPERS
   ============================================================================ */

function escapeHtml(str) {
    return String(str ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

function getAuthHeaders() {
    const headers = { 'Content-Type': 'application/json' };
    try {
        const key = localStorage.getItem('ddc_api_key');
        if (key) headers['X-API-Key'] = key;
    } catch (e) {}
    return headers;
}

async function ddcFetch(url, options = {}) {
    const t0 = performance.now();
    const res = await fetch(url, {
        ...options,
        headers: { ...getAuthHeaders(), ...(options.headers || {}) }
    });
    const ms = Math.round(performance.now() - t0);
    const latEl = document.getElementById('bb-api-latency');
    if (latEl) latEl.textContent = `${ms}ms`;
    return res;
}

async function ddcFetchWithFallback(urls, options = {}) {
    let lastErr = null;
    for (const url of urls) {
        try {
            const res = await ddcFetch(url, options);
            if (res.ok) return await res.json();
            if (res.status === 405 && options.method === 'POST' && options.fallbackGetUrl) {
                const getRes = await ddcFetch(options.fallbackGetUrl);
                if (getRes.ok) return await getRes.json();
            }
            lastErr = new Error(`HTTP ${res.status} (${url})`);
        } catch (e) {
            lastErr = e;
        }
    }
    throw lastErr || new Error('Endpoint tidak tersedia');
}

function bbLog(msg, level = 'info') {
    const box = document.getElementById('bb-terminal-log');
    if (!box) return;
    const now = new Date().toLocaleTimeString('id-ID', { hour12: false });
    const color = level === 'error' ? 'text-rose-400' : (level === 'success' ? 'text-emerald-400' : 'text-[var(--bb-text-muted)]');
    const line = document.createElement('div');
    line.className = color;
    line.textContent = `[${now}] ${msg}`;
    box.prepend(line);
    while (box.children.length > 60) box.removeChild(box.lastChild);
}

function bbClearTerminalLog() {
    const box = document.getElementById('bb-terminal-log');
    if (box) box.innerHTML = '<div class="text-[var(--bb-text-muted)]">Log dibersihkan.</div>';
}

function setStatus(msg) {
    const el = document.getElementById('status-text');
    if (el) el.textContent = msg;
}

function startProgress(label, sub = 'Menghubungkan ke engine...') {
    const box = document.getElementById('scraper-progress-box');
    if (!box) return;
    box.classList.remove('hidden');
    document.getElementById('scraper-progress-label').textContent = label;
    document.getElementById('scraper-progress-sub').textContent = sub;
    document.getElementById('scraper-progress-bar').style.width = '18%';
    document.getElementById('scraper-progress-pct').textContent = '18%';

    DDC_STATE.progressStart = Date.now();
    clearInterval(DDC_STATE.progressTimer);
    DDC_STATE.progressTimer = setInterval(() => {
        const sec = Math.floor((Date.now() - DDC_STATE.progressStart) / 1000);
        const mm = String(Math.floor(sec / 60)).padStart(2, '0');
        const ss = String(sec % 60).padStart(2, '0');
        const timerEl = document.getElementById('scraper-elapsed-timer');
        if (timerEl) timerEl.textContent = `${mm}:${ss}`;
        const pct = Math.min(92, 18 + sec * 4);
        document.getElementById('scraper-progress-bar').style.width = `${pct}%`;
        document.getElementById('scraper-progress-pct').textContent = `${pct}%`;
    }, 800);
}

function stopProgress(doneLabel = 'Selesai') {
    clearInterval(DDC_STATE.progressTimer);
    const box = document.getElementById('scraper-progress-box');
    if (!box) return;
    document.getElementById('scraper-progress-label').textContent = doneLabel;
    document.getElementById('scraper-progress-bar').style.width = '100%';
    document.getElementById('scraper-progress-pct').textContent = '100%';
    setTimeout(() => box.classList.add('hidden'), 1200);
}

/* ============================================================================
   DEEP FIELD EXTRACTOR FOR SERVER JSON RECORDS & STATS
   ============================================================================ */

function flattenRecordObject(raw) {
    const merged = {};
    const nestedKeys = ['metadata', 'meta', 'payload', 'data', 'raw_data', 'cleaned_data', 'attributes', 'fields'];
    nestedKeys.forEach(k => {
        let sub = raw?.[k];
        if (typeof sub === 'string' && (sub.startsWith('{') || sub.startsWith('['))) {
            try { sub = JSON.parse(sub); } catch (e) {}
        }
        if (sub && typeof sub === 'object' && !Array.isArray(sub)) {
            Object.assign(merged, sub);
        }
    });
    if (raw && typeof raw === 'object') {
        Object.assign(merged, raw);
    }
    return merged;
}

function pickFirst(obj, keys, fallback = '') {
    const invalid = new Set(['', '-', '--', 'n/a', 'na', 'nan', 'none', 'null', 'undefined']);
    for (const k of keys) {
        const val = obj[k];
        if (val === undefined || val === null || typeof val === 'object') continue;
        const s = String(val).trim();
        if (!invalid.has(s.toLowerCase())) return s;
    }
    return fallback;
}

function normalizeRow(raw) {
    const obj = flattenRecordObject(raw);

    let title = pickFirst(obj, [
        'title', 'judul', 'headline', 'keyword', 'kata_kunci', 'topic', 'topik',
        'caption', 'subject', 'name', 'nama', 'package_name', 'nama_paket',
        'text', 'snippet', 'ringkasan', 'summary', 'description', 'deskripsi', 'content', 'konten', 'isi'
    ]);

    if (!title) {
        // Fallback otomatis ke kolom string terpanjang yang bukan ID/URL/timestamp
        const ignoreKeys = new Set(['id', 'uuid', 'url', 'link', 'source_url', 'domain', 'platform', 'sentiment', 'sentimen', 'published_at', 'scraped_at', 'created_at', 'updated_at']);
        let bestStr = '';
        for (const [k, v] of Object.entries(obj)) {
            if (ignoreKeys.has(k.toLowerCase()) || typeof v !== 'string') continue;
            const clean = v.trim();
            if (clean.length > bestStr.length && !clean.startsWith('http') && !clean.startsWith('{')) {
                bestStr = clean;
            }
        }
        title = bestStr || '(Tanpa Judul)';
    }

    const content = pickFirst(obj, [
        'content', 'konten', 'isi', 'description', 'deskripsi', 'summary', 'ringkasan', 'text', 'snippet', 'body'
    ]);

    const platform = pickFirst(obj, [
        'platform', 'domain', 'source_type', 'category', 'kategori', 'channel', 'kanal'
    ], 'warehouse');

    const source = pickFirst(obj, [
        'source', 'sumber', 'author', 'penulis', 'username', 'publisher', 'media', 'account', 'akun', 'instansi', 'client'
    ], platform);

    const location = pickFirst(obj, [
        'location', 'lokasi', 'province', 'provinsi', 'city', 'kota', 'kabupaten', 'wilayah', 'region', 'daerah'
    ]);

    const sentiment = pickFirst(obj, [
        'sentiment', 'sentimen', 'sentiment_label', 'label', 'polarity'
    ], 'neutral').toLowerCase();

    const dateStr = pickFirst(obj, [
        'published_at', 'scraped_at', 'created_at', 'analyzed_at', 'updated_at', 'tanggal', 'waktu', 'date', 'timestamp', 'pubDate'
    ]);

    const url = pickFirst(obj, [
        'url', 'link', 'source_url', 'article_url', 'post_url', 'tautan'
    ]);

    const engagement = Number(
        obj.engagement ?? obj.likes ?? obj.views ?? obj.score ?? obj.search_volume ?? obj.volume ?? obj.shares ?? obj.comments ?? 0
    ) || 0;

    return {
        ...raw,
        _title: title,
        _content: content,
        _platform: platform,
        _source: source,
        _location: location,
        _sentiment: sentiment,
        _date: dateStr,
        _url: url,
        _engagement: engagement
    };
}

function extractNumericStat(statsPayload, candidateKeys) {
    const visited = new Set();
    const keySet = new Set(candidateKeys.map(k => k.toLowerCase()));

    function walk(node) {
        if (!node || typeof node !== 'object' || visited.has(node)) return null;
        visited.add(node);

        for (const [k, v] of Object.entries(node)) {
            const low = k.toLowerCase();
            if (keySet.has(low)) {
                if (typeof v === 'number' && !isNaN(v)) return v;
                if (typeof v === 'string' && /^\d+$/.test(v.trim())) return Number(v.trim());
                if (v && typeof v === 'object') {
                    const inner = v.count ?? v.total ?? v.rows ?? v.value;
                    if (typeof inner === 'number') return inner;
                }
            }
        }
        for (const v of Object.values(node)) {
            if (v && typeof v === 'object') {
                const found = walk(v);
                if (found !== null) return found;
            }
        }
        return null;
    }

    return walk(statsPayload);
}

/* ============================================================================
   SIDEBAR, THEME, CLOCK & VIEW NAVIGATION
   ============================================================================ */

function ddcToggleMobileSidebar(open) {
    const sb = document.getElementById('ddc-sidebar');
    const ov = document.getElementById('ddc-sidebar-overlay');
    if (!sb) return;
    const show = typeof open === 'boolean' ? open : !sb.classList.contains('ddc-sb-open');
    sb.classList.toggle('ddc-sb-open', show);
    if (ov) ov.classList.toggle('hidden', !show);
}

function ddcToggleDesktopSidebar() {
    document.body.classList.toggle('ddc-sb-collapsed');
    try {
        localStorage.setItem('ddc_sb_collapsed', document.body.classList.contains('ddc-sb-collapsed') ? '1' : '0');
    } catch (e) {}
    setTimeout(() => Object.values(DDC_STATE.charts).forEach(c => c && c.resize()), 220);
}

function ddcToggleTheme() {
    const isDark = document.documentElement.classList.toggle('dark');
    try {
        localStorage.setItem('ddc_theme', isDark ? 'dark' : 'light');
    } catch (e) {}
    if (DDC_STATE.page === 'project') {
        renderProjectCharts(DDC_STATE.filteredProjects);
    } else {
        renderOverviewAndInsightCharts(DDC_STATE.filteredRows);
    }
}

function bbToggleMaximize(btn) {
    const panel = btn.closest('.bb-panel');
    if (!panel) return;
    panel.classList.toggle('bb-maximized');
    Object.values(DDC_STATE.charts).forEach(c => c && c.resize());
}

function ddcSwitchView(view, event) {
    if (DDC_STATE.page !== 'dashboard') return true;
    if (event) event.preventDefault();

    const targetView = VIEW_META[view] ? view : 'overview';
    DDC_STATE.view = targetView;

    Object.keys(VIEW_META).forEach(v => {
        const el = document.getElementById(`view-${v}`);
        if (el) el.classList.toggle('hidden', v !== targetView);
    });

    const meta = VIEW_META[targetView];
    const titleEl = document.getElementById('ddc-page-title');
    const descEl = document.getElementById('ddc-page-desc');
    if (titleEl) titleEl.textContent = meta.title;
    if (descEl) descEl.textContent = meta.desc;

    const filterBar = document.getElementById('global-data-filter-bar');
    if (filterBar) filterBar.classList.toggle('hidden', !meta.showGlobalFilter);

    const tableSec = document.getElementById('shared-table-section');
    if (tableSec) tableSec.classList.toggle('hidden', !meta.showTable);

    document.querySelectorAll('[data-ddc-view]').forEach(link => {
        link.classList.toggle('bb-fkey-active', link.dataset.ddcView === targetView);
    });

    ddcToggleMobileSidebar(false);

    if (targetView === 'overview' || targetView === 'explorer' || targetView === 'insights') {
        applyClientFilters();
    } else if (targetView === 'berita') {
        applyBeritaTabFilters(false);
    } else if (targetView === 'sosmed') {
        toggleSosmedOptions();
        applySosmedTabFilters(false);
    } else if (targetView === 'keyword') {
        applyKeywordTabFilters(false);
    } else if (targetView === 'bank') {
        onBankFilterChange();
    } else if (targetView === 'system') {
        loadSystemAndCronStatus();
    }

    if (window.lucide) lucide.createIcons();
    return false;
}

function startClocks() {
    const update = () => {
        const now = new Date();
        const wib = new Intl.DateTimeFormat('id-ID', {
            timeZone: 'Asia/Jakarta',
            hour: '2-digit',
            minute: '2-digit',
            second: '2-digit',
            hour12: false
        }).format(now);
        const clockEl = document.getElementById('bb-wib-clock');
        if (clockEl) clockEl.textContent = `${wib} WIB`;

        const jakartaNow = new Date(now.toLocaleString('en-US', { timeZone: 'Asia/Jakarta' }));
        const nextHour = (Math.floor(jakartaNow.getHours() / 8) + 1) * 8;
        const target = new Date(jakartaNow);
        target.setHours(nextHour, 0, 0, 0);
        const diffSec = Math.max(0, Math.floor((target - jakartaNow) / 1000));
        const hh = String(Math.floor(diffSec / 3600)).padStart(2, '0');
        const mm = String(Math.floor((diffSec % 3600) / 60)).padStart(2, '0');
        const ss = String(diffSec % 60).padStart(2, '0');
        const cdEl = document.getElementById('bb-cron-countdown');
        if (cdEl && cdEl.textContent !== 'Active') cdEl.textContent = `${hh}:${mm}:${ss}`;

        const cyclePct = Math.min(100, Math.max(0, Math.round(((28800 - diffSec) / 28800) * 100)));
        const sysPanels = document.querySelectorAll('#view-system .bb-panel');
        if (sysPanels[0]) {
            sysPanels[0].querySelectorAll('span, div').forEach(el => {
                if (el.children.length === 0 && el.textContent.trim().endsWith('%') && el.previousElementSibling?.textContent?.includes('Siklus')) {
                    el.textContent = `${cyclePct}%`;
                }
            });
            const bars = sysPanels[0].querySelectorAll('[style*="width"]');
            if (bars.length >= 2) bars[1].style.width = `${cyclePct}%`;
        }
    };
    update();
    setInterval(update, 1000);
}

/* ============================================================================
   COMMAND SEARCH BAR (/)
   ============================================================================ */

function initCommandBar() {
    const input = document.getElementById('bb-cmd-input');
    const ac = document.getElementById('bb-cmd-ac');
    if (!input) return;

    document.addEventListener('keydown', (e) => {
        if (e.key === '/' && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement?.tagName)) {
            e.preventDefault();
            input.focus();
        } else if (e.key === 'Escape') {
            if (ac) ac.classList.add('hidden');
            bbCloseInspector();
        }
    });

    input.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            bbRunCommandFromInput();
        }
    });
}

function bbRunCommandFromInput() {
    const val = (document.getElementById('bb-cmd-input')?.value || '').trim();
    const low = val.toLowerCase();

    if (DDC_STATE.page === 'project') {
        const searchBox = document.getElementById('proj-filter-search');
        if (searchBox) {
            searchBox.value = val;
            ddcApplyProjectAll();
        }
        return;
    }

    const navMap = {
        overview: 'overview',
        explorer: 'explorer',
        tabel: 'explorer',
        sentimen: 'insights',
        wilayah: 'insights',
        berita: 'berita',
        sosmed: 'sosmed',
        keyword: 'keyword',
        bank: 'bank',
        csv: 'bank',
        sistem: 'system',
        cron: 'system'
    };

    if (navMap[low]) {
        ddcSwitchView(navMap[low]);
        return;
    }

    const sbSearch = document.getElementById('sb-search');
    if (sbSearch) {
        sbSearch.value = val;
        if (DDC_STATE.view === 'overview') ddcSwitchView('explorer');
        else applyClientFilters();
    }
}

/* ============================================================================
   REGION & GLOBAL FILTER CONTROLS
   ============================================================================ */

function initRegionSelectors() {
    const provSel = document.getElementById('sb-prov');
    if (!provSel) return;
    const provinces = Object.keys(INDONESIA_REGIONS).sort();
    provSel.innerHTML = '<option value="" selected>Semua Provinsi</option>' +
        provinces.map(p => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join('');
}

function onProvinceChange() {
    const prov = document.getElementById('sb-prov')?.value || '';
    const kabSel = document.getElementById('sb-kab');
    if (!kabSel) return;

    if (!prov || !INDONESIA_REGIONS[prov]) {
        kabSel.innerHTML = '<option value="" selected>Pilih provinsi dahulu</option>';
        kabSel.disabled = true;
    } else {
        const cities = INDONESIA_REGIONS[prov];
        kabSel.innerHTML = '<option value="" selected>Semua Kab / Kota</option>' +
            cities.map(c => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join('');
        kabSel.disabled = false;
    }
    applyClientFilters();
}

function onTimePresetChange() {
    const preset = document.getElementById('sb-time-preset')?.value || 'all';
    const customBox = document.getElementById('sb-custom-dates');
    const fromEl = document.getElementById('sb-date-from');
    const toEl = document.getElementById('sb-date-to');

    if (preset === 'custom') {
        if (customBox) customBox.classList.remove('hidden');
        return;
    }

    if (customBox) customBox.classList.add('hidden');
    if (preset === 'all') {
        if (fromEl) fromEl.value = '';
        if (toEl) toEl.value = '';
    } else {
        const days = parseInt(preset, 10) || 7;
        const now = new Date();
        const past = new Date(now.getTime() - days * 86400000);
        if (fromEl) fromEl.value = past.toISOString().slice(0, 10);
        if (toEl) toEl.value = now.toISOString().slice(0, 10);
    }
    applyClientFilters();
}

function onCustomDateChange() {
    applyClientFilters();
}

function resetSearchFilter() {
    ['sb-news-cat', 'sb-prov', 'sb-search'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
    const kabSel = document.getElementById('sb-kab');
    if (kabSel) {
        kabSel.innerHTML = '<option value="" selected>Pilih provinsi dahulu</option>';
        kabSel.disabled = true;
    }
    const preset = document.getElementById('sb-time-preset');
    if (preset) preset.value = 'all';
    const customBox = document.getElementById('sb-custom-dates');
    if (customBox) customBox.classList.add('hidden');
    const fromEl = document.getElementById('sb-date-from');
    const toEl = document.getElementById('sb-date-to');
    if (fromEl) fromEl.value = '';
    if (toEl) toEl.value = '';
    applyClientFilters();
}

async function onDomainChange() {
    await loadWarehouseRecords();
}

/* ============================================================================
   WAREHOUSE DATA LOADING & FILTERING (REAL SERVER ENDPOINTS)
   ============================================================================ */

async function loadWarehouseRecords(overrideDomain = null) {
    const domain = overrideDomain || document.getElementById('sb-cat')?.value || 'berita';
    const limit = Number(document.getElementById('sb-limit')?.value || 200);
    setStatus(`Memuat data domain "${domain}" dari server...`);

    try {
        const q = new URLSearchParams({ domain, limit: String(Math.max(limit, 300)) }).toString();
        const payload = await ddcFetchWithFallback([
            `/api/v1/warehouse/records?${q}`,
            `/api/v1/warehouse/data?${q}`
        ]);

        const list = Array.isArray(payload) ? payload : (payload.records || payload.data || payload.items || []);
        DDC_STATE.rawRows = list.map(normalizeRow);
        applyClientFilters();
        setStatus(`Menampilkan ${DDC_STATE.filteredRows.length} dari ${DDC_STATE.rawRows.length} rekaman server (${domain}).`);
    } catch (err) {
        bbLog(`Gagal memuat data server: ${err.message}`, 'error');
        setStatus(`Gagal memuat data server: ${err.message}`);
    }
}

function applyClientFilters() {
    const newsCat = (document.getElementById('sb-news-cat')?.value || '').toLowerCase();
    const prov = (document.getElementById('sb-prov')?.value || '').toLowerCase();
    const kab = (document.getElementById('sb-kab')?.value || '').toLowerCase();
    const search = (document.getElementById('sb-search')?.value || '').trim().toLowerCase();
    const dateFrom = document.getElementById('sb-date-from')?.value || '';
    const dateTo = document.getElementById('sb-date-to')?.value || '';
    const limit = Number(document.getElementById('sb-limit')?.value || 200);

    const issueTokens = newsCat && ISSUE_KEYWORDS[newsCat] ? ISSUE_KEYWORDS[newsCat] : [];
    const provCities = prov ? (INDONESIA_REGIONS[document.getElementById('sb-prov').value] || []).map(c => c.toLowerCase()) : [];

    const filtered = DDC_STATE.rawRows.filter(row => {
        const hay = `${row._title} ${row._content} ${row._location} ${row._source}`.toLowerCase();

        if (issueTokens.length && !issueTokens.some(tok => hay.includes(tok))) return false;

        if (prov) {
            const locLow = row._location.toLowerCase();
            const matchProv = locLow.includes(prov) || hay.includes(prov) || provCities.some(c => hay.includes(c));
            if (!matchProv) return false;
        }

        if (kab && !hay.includes(kab)) return false;
        if (search && !hay.includes(search)) return false;

        if (dateFrom || dateTo) {
            const d = row._date.slice(0, 10);
            if (d && /^\d{4}-\d{2}-\d{2}/.test(d)) {
                if (dateFrom && d < dateFrom) return false;
                if (dateTo && d > dateTo) return false;
            }
        }
        return true;
    });

    DDC_STATE.filteredRows = filtered.slice(0, Math.max(1, limit));
    renderDataTable(DDC_STATE.filteredRows);
    renderOverviewAndInsightCharts(filtered);
    updateExecutiveInsights(filtered);
    setStatus(`Tersaring ${DDC_STATE.filteredRows.length} baris dari ${DDC_STATE.rawRows.length} rekaman server.`);
}

/* ============================================================================
   AUTOMATED INSIGHT CARDS & CHARTS
   ============================================================================ */

function getChartTheme() {
    const dark = document.documentElement.classList.contains('dark');
    return {
        text: dark ? '#94a3b8' : '#64748b',
        grid: dark ? 'rgba(148, 163, 184, 0.1)' : 'rgba(15, 23, 42, 0.07)',
        palette: ['#6366f1', '#38bdf8', '#10b981', '#f59e0b', '#f43f5e', '#8b5cf6', '#14b8a6']
    };
}

function destroyChart(key) {
    if (DDC_STATE.charts[key]) {
        DDC_STATE.charts[key].destroy();
        delete DDC_STATE.charts[key];
    }
}

const SCRAPER_INTERNAL_NAMES = new Set([
    'kombine_berita', 'newsdata_berita', 'diffbot_berita', 'apify_berita',
    'warehouse', 'berita', 'social', 'keyword', 'keywords', 'trend',
    'apify', 'diffbot', 'brightdata', 'kombine', 'newsdata', 'unknown', 'none', 'null'
]);

const CITY_TO_PROVINCE = (() => {
    const map = {};
    Object.entries(INDONESIA_REGIONS).forEach(([prov, cities]) => {
        map[prov.toLowerCase()] = prov;
        cities.forEach(c => { map[c.toLowerCase()] = prov; });
    });
    map['jakarta'] = 'DKI Jakarta';
    map['jogja'] = 'DI Yogyakarta';
    map['yogya'] = 'DI Yogyakarta';
    map['solo'] = 'Jawa Tengah';
    map['jateng'] = 'Jawa Tengah';
    map['jabar'] = 'Jawa Barat';
    map['jatim'] = 'Jawa Timur';
    map['sumut'] = 'Sumatera Utara';
    map['sumbar'] = 'Sumatera Barat';
    map['sumsel'] = 'Sumatera Selatan';
    map['kaltim'] = 'Kalimantan Timur';
    map['kalsel'] = 'Kalimantan Selatan';
    map['kalbar'] = 'Kalimantan Barat';
    map['sulsel'] = 'Sulawesi Selatan';
    map['sulut'] = 'Sulawesi Utara';
    map['nusantara'] = 'Kalimantan Timur';
    return map;
})();

function detectProvinceFromRow(r) {
    const rawLoc = (r._location || '').trim();
    if (rawLoc && rawLoc.toLowerCase() !== 'nasional' && rawLoc.toLowerCase() !== 'indonesia') {
        const low = rawLoc.toLowerCase();
        for (const [token, prov] of Object.entries(CITY_TO_PROVINCE)) {
            if (low.includes(token)) return prov;
        }
        return rawLoc;
    }
    const text = ` ${r._title} ${r._content} `.toLowerCase().replace(/[^a-z0-9\s]/g, ' ');
    for (const [token, prov] of Object.entries(CITY_TO_PROVINCE)) {
        if (token.length >= 4 && text.includes(` ${token} `)) return prov;
    }
    return 'Nasional (Umum)';
}

function extractEntityFromRow(r) {
    const m = (r.metadata && typeof r.metadata === 'object') ? r.metadata : {};
    const candidates = [
        m.media, m.publisher, m.source_name, m.author, m.username, m.domain_name,
        r.author, r.publisher, r._source
    ];
    for (const c of candidates) {
        const val = String(c ?? '').trim();
        if (!val || val === '-') continue;
        if (!SCRAPER_INTERNAL_NAMES.has(val.toLowerCase())) {
            return val.replace(/^www\./i, '');
        }
    }
    if (r._url && r._url.startsWith('http')) {
        try {
            const host = new URL(r._url).hostname.replace(/^www\./i, '');
            if (host && !host.includes('example.com')) return host;
        } catch (e) {}
    }
    const suffixMatch = r._title.match(/\s[-–|]\s([A-Z][A-Za-z0-9.\s]{2,28})$/);
    if (suffixMatch) return suffixMatch[1].trim();
    return '';
}

function analyzeRows(rows) {
    const sent = { positive: 0, neutral: 0, negative: 0 };
    const geoMap = {};
    const peopleMap = {};
    const tagMap = {};
    const dateMap = {};

    const stopwords = new Set([
        'yang', 'dan', 'di', 'ke', 'dari', 'ini', 'itu', 'untuk', 'dengan', 'pada',
        'dalam', 'akan', 'atas', 'oleh', 'atau', 'sebagai', 'jadi', 'ada', 'tidak',
        'saat', 'hari', 'tahun', 'baru', 'lebih', 'bisa', 'soal', 'kata', 'tanpa',
        'judul', 'dalam', 'hingga', 'agar', 'para', 'telah', 'masih', 'dapat', 'secara'
    ]);

    rows.forEach(r => {
        if (r._sentiment.includes('pos')) sent.positive++;
        else if (r._sentiment.includes('neg')) sent.negative++;
        else sent.neutral++;

        const prov = detectProvinceFromRow(r);
        geoMap[prov] = (geoMap[prov] || 0) + 1;

        const entity = extractEntityFromRow(r);
        if (entity) {
            peopleMap[entity] = (peopleMap[entity] || 0) + 1;
        }

        const dayMatch = r._date.match(/\d{4}-\d{2}-\d{2}/);
        const day = dayMatch ? dayMatch[0] : (r._date ? r._date.slice(0, 10) : 'Terbaru');
        dateMap[day] = (dateMap[day] || 0) + 1;

        const tags = r._title.match(/#[a-zA-Z0-9_]+/g);
        if (tags && tags.length) {
            tags.forEach(t => {
                const k = t.toLowerCase();
                tagMap[k] = (tagMap[k] || 0) + 1;
            });
        } else {
            r._title.toLowerCase().replace(/[^a-z0-9\s]/g, ' ').split(/\s+/).forEach(w => {
                if (w.length >= 4 && !stopwords.has(w) && !/^\d+$/.test(w)) {
                    tagMap[w] = (tagMap[w] || 0) + 1;
                }
            });
        }
    });

    const sortEntries = (obj, max = 8) => Object.entries(obj).sort((a, b) => b[1] - a[1]).slice(0, max);

    // Pisahkan wilayah spesifik provinsi/kota dari 'Nasional (Umum)' agar tidak mendominasi chart
    const specificGeo = Object.entries(geoMap)
        .filter(([k]) => k !== 'Nasional (Umum)')
        .sort((a, b) => b[1] - a[1])
        .slice(0, 8);
    const finalGeo = specificGeo.length ? specificGeo : sortEntries(geoMap, 8);

    return {
        sent,
        geo: finalGeo,
        allGeo: sortEntries(geoMap, 12),
        people: sortEntries(peopleMap, 8),
        tags: sortEntries(tagMap, 8),
        timeline: Object.entries(dateMap).sort((a, b) => a[0].localeCompare(b[0])).slice(-14)
    };
}

function updateExecutiveInsights(rows) {
    const stats = analyzeRows(rows);
    const total = rows.length;

    const topTag = stats.tags[0];
    const topGeo = stats.geo.find(g => !g[0].startsWith('Nasional')) || stats.geo[0];
    const topPerson = stats.people[0];

    const sentEntries = [
        ['Positif', stats.sent.positive],
        ['Netral', stats.sent.neutral],
        ['Negatif', stats.sent.negative]
    ].sort((a, b) => b[1] - a[1]);

    const ovTopic = document.getElementById('ins-ov-topic');
    const ovTopicSub = document.getElementById('ins-ov-topic-sub');
    if (ovTopic) {
        ovTopic.textContent = topTag ? `Kata kunci "${topTag[0]}" mendominasi (${topTag[1]}x)` : 'Belum ada sampel data';
        ovTopicSub.textContent = stats.tags.length > 1
            ? `Topik terkait: ${stats.tags.slice(1, 4).map(t => t[0]).join(', ')}.`
            : 'Gunakan filter domain atau rentang waktu untuk memperluas sampel.';
    }

    const ovSent = document.getElementById('ins-ov-sentiment');
    const ovSentSub = document.getElementById('ins-ov-sentiment-sub');
    if (ovSent) {
        const domSent = sentEntries[0];
        const pct = total > 0 ? Math.round((domSent[1] / total) * 100) : 0;
        ovSent.textContent = total > 0 ? `Mayoritas ${domSent[0]} (${pct}%)` : 'Menunggu data';
        ovSentSub.textContent = `Positif ${stats.sent.positive} · Netral ${stats.sent.neutral} · Negatif ${stats.sent.negative}`;
    }

    const ovGeo = document.getElementById('ins-ov-geo');
    const ovGeoSub = document.getElementById('ins-ov-geo-sub');
    if (ovGeo) {
        ovGeo.textContent = topGeo ? `${topGeo[0]} (${topGeo[1]} rekaman)` : 'Sebaran Nasional';
        ovGeoSub.textContent = topPerson ? `Sumber teraktif: ${topPerson[0]}` : 'Lintas media & kanal';
    }

    const expTxt = document.getElementById('ins-explorer-text');
    if (expTxt) {
        expTxt.textContent = total > 0
            ? `Ringkasan ${total} baris: Sentimen ${sentEntries[0][0]} dominan, fokus utama "${topTag?.[0] || '-'}", wilayah teratas ${topGeo?.[0] || 'Nasional'}.`
            : 'Tidak ada data yang cocok dengan kombinasi filter saat ini.';
    }

    if (document.getElementById('ins-geo-top')) {
        document.getElementById('ins-geo-top').textContent = topGeo ? `${topGeo[0]} (${topGeo[1]})` : '-';
        document.getElementById('ins-people-top').textContent = topPerson ? `${topPerson[0]} (${topPerson[1]})` : '-';
        document.getElementById('ins-tag-top').textContent = topTag ? `${topTag[0]} (${topTag[1]})` : '-';
    }

    const listBox = document.getElementById('ov-recent-list');
    if (listBox) {
        if (!rows.length) {
            listBox.innerHTML = '<div class="p-6 text-center text-[var(--bb-text-muted)]">Belum ada rekaman yang sesuai filter.</div>';
        } else {
            listBox.innerHTML = rows.slice(0, 5).map((r, idx) => {
                const badgeCls = r._sentiment.includes('pos') ? 'bb-badge-green' : (r._sentiment.includes('neg') ? 'bb-badge-red' : '');
                return `<div onclick='bbOpenInspectorByIndex(${idx})'
                             class="px-4 py-3 flex items-center justify-between gap-3 hover:bg-[var(--bb-panel-hover)] cursor-pointer transition">
                    <div class="min-w-0 space-y-0.5">
                        <div class="font-semibold text-[var(--bb-text)] truncate">${escapeHtml(r._title)}</div>
                        <div class="text-[11px] text-[var(--bb-text-muted)] truncate">
                            ${escapeHtml(r._source)} · ${escapeHtml(r._location || 'Nasional')} · ${escapeHtml(r._date.slice(0, 16))}
                        </div>
                    </div>
                    <span class="bb-badge ${badgeCls} shrink-0">${escapeHtml(r._sentiment)}</span>
                </div>`;
            }).join('');
        }
    }

    const badgeGrid = document.getElementById('loc-badges');
    if (badgeGrid) {
        badgeGrid.innerHTML = (stats.allGeo || stats.geo).map(([loc, cnt]) => `
            <button type="button" onclick="quickFilterLocation('${escapeHtml(loc)}')"
                    class="p-3 rounded-xl bg-[var(--bb-bg-elev)] border border-[var(--bb-border)] hover:border-indigo-500/50 flex items-center justify-between text-left transition">
                <span class="font-medium text-[var(--bb-text)] truncate">${escapeHtml(loc)}</span>
                <span class="font-mono font-bold text-sky-400">${cnt}</span>
            </button>
        `).join('');
    }
}

function quickFilterLocation(loc) {
    if (loc.startsWith('Nasional')) return;
    const provSel = document.getElementById('sb-prov');
    if (provSel && INDONESIA_REGIONS[loc]) {
        provSel.value = loc;
        onProvinceChange();
    } else {
        const searchEl = document.getElementById('sb-search');
        if (searchEl) searchEl.value = loc;
        applyClientFilters();
    }
    ddcSwitchView('explorer');
}

function renderBarChart(canvasId, key, pairs, color) {
    destroyChart(key);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const theme = getChartTheme();
    const safe = pairs && pairs.length ? pairs : [['Belum ada data', 0]];

    DDC_STATE.charts[key] = new Chart(canvas.getContext('2d'), {
        type: 'bar',
        data: {
            labels: safe.map(p => p[0].length > 26 ? p[0].slice(0, 25) + '…' : p[0]),
            datasets: [{
                data: safe.map(p => p[1]),
                backgroundColor: color,
                borderRadius: 6,
                maxBarThickness: 18
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            layout: { padding: { top: 4, right: 16, bottom: 8, left: 4 } },
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: (ctx) => ` ${Number(ctx.parsed.x || 0).toLocaleString('id-ID')} rekaman`
                    }
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    grid: { color: theme.grid },
                    ticks: { color: theme.text, font: { size: 11 }, precision: 0 }
                },
                y: {
                    grid: { display: false },
                    ticks: { color: theme.text, font: { size: 11 }, autoSkip: false }
                }
            }
        }
    });
}

function renderDonutChart(canvasId, key, sent) {
    destroyChart(key);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const theme = getChartTheme();

    DDC_STATE.charts[key] = new Chart(canvas.getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: ['Positif', 'Netral', 'Negatif'],
            datasets: [{
                data: [sent.positive, sent.neutral, sent.negative],
                backgroundColor: ['#10b981', '#64748b', '#f43f5e'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: '66%',
            plugins: {
                legend: { position: 'right', labels: { color: theme.text, boxWidth: 12, font: { size: 11 } } }
            }
        }
    });
}

function renderLineChart(canvasId, key, timeline) {
    destroyChart(key);
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const theme = getChartTheme();
    const safe = timeline.length ? timeline : [['Hari ini', 0]];

    DDC_STATE.charts[key] = new Chart(canvas.getContext('2d'), {
        type: 'line',
        data: {
            labels: safe.map(p => p[0]),
            datasets: [{
                label: 'Volume',
                data: safe.map(p => p[1]),
                borderColor: '#6366f1',
                backgroundColor: 'rgba(99, 102, 241, 0.14)',
                fill: true,
                tension: 0.35,
                borderWidth: 2,
                pointRadius: 3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                x: { grid: { display: false }, ticks: { color: theme.text, font: { size: 11 }, maxRotation: 0 } },
                y: { beginAtZero: true, grid: { color: theme.grid }, ticks: { color: theme.text, font: { size: 11 } } }
            }
        }
    });
}

function renderOverviewAndInsightCharts(rows) {
    const stats = analyzeRows(rows);
    renderLineChart('chartOvTimeline', 'ovTimeline', stats.timeline);
    renderDonutChart('chartOvSentiment', 'ovSentiment', stats.sent);

    renderBarChart('chartLocations', 'locations', stats.geo, '#38bdf8');
    renderDonutChart('chartSentiment', 'sentiment', stats.sent);
    renderBarChart('chartPeople', 'people', stats.people, '#f59e0b');
    renderBarChart('chartHashtags', 'hashtags', stats.tags, '#6366f1');
}

/* ============================================================================
   DEDICATED MODULE CONTROLLERS (BERITA, SOSMED, KEYWORD, BANK CSV)
   ============================================================================ */

async function applyBeritaTabFilters(runScrape = false) {
    const modeSrc = document.getElementById('br-filter-source')?.value || 'db';
    const engine = document.getElementById('br-engine')?.value || '/api/v1/berita/kombine';
    const query = (document.getElementById('br-input')?.value || '').trim();
    const limit = Number(document.getElementById('br-limit')?.value || 30);

    if (runScrape || modeSrc === 'scrape') {
        const kw = query || 'indonesia';
        startProgress(`Scraping Berita (${kw})...`, `Memanggil ${engine}`);
        try {
            const qs = new URLSearchParams({ query: kw, q: kw, limit: String(limit) }).toString();
            await ddcFetchWithFallback([engine], {
                method: 'POST',
                body: JSON.stringify({ query: kw, q: kw, limit }),
                fallbackGetUrl: `${engine}?${qs}`
            });
            bbLog(`Scrape berita selesai untuk "${kw}"`, 'success');
        } catch (err) {
            bbLog(`Scrape berita gagal: ${err.message}`, 'error');
        } finally {
            stopProgress('Scrape berita selesai');
        }
    }

    await loadWarehouseRecords('berita');
    if (query) {
        const filtered = DDC_STATE.rawRows.filter(r =>
            `${r._title} ${r._content} ${r._source}`.toLowerCase().includes(query.toLowerCase())
        ).slice(0, limit);
        DDC_STATE.filteredRows = filtered;
        renderDataTable(filtered);
        const ins = document.getElementById('ins-berita-text');
        if (ins) ins.textContent = `Ditemukan ${filtered.length} artikel berita untuk kata kunci "${query}".`;
    } else {
        const ins = document.getElementById('ins-berita-text');
        if (ins) ins.textContent = `Menampilkan ${DDC_STATE.filteredRows.length} artikel berita terbaru dari database.`;
    }
}

function toggleSosmedOptions() {
    const plat = document.getElementById('sm-platform')?.value || 'instagram';
    const engSel = document.getElementById('sm-engine');
    if (!engSel) return;
    if (plat === 'linkedin') {
        engSel.innerHTML = '<option value="brightdata">Bright Data</option><option value="apify">Apify Actor</option>';
    } else {
        engSel.innerHTML = '<option value="apify">Apify Actor</option><option value="diffbot">Diffbot AI</option>';
    }
}

async function applySosmedTabFilters(runScrape = false) {
    const plat = document.getElementById('sm-platform')?.value || 'instagram';
    const srcMode = document.getElementById('sm-filter-source')?.value || 'auto';
    const engine = document.getElementById('sm-engine')?.value || 'apify';
    const mode = document.getElementById('sm-mode')?.value || 'bersih';
    const query = (document.getElementById('sm-input')?.value || '').trim();
    const limit = Number(document.getElementById('sm-limit')?.value || 30);

    if (runScrape || srcMode === 'scrape') {
        const kw = query || 'indonesia';
        startProgress(`Scraping ${plat.toUpperCase()} (${kw})...`, `Engine: ${engine} · Mode: ${mode}`);
        try {
            const ep = `/api/v1/sosmed/${plat}`;
            const qs = new URLSearchParams({ keyword: kw, q: kw, engine, mode, limit: String(limit) }).toString();
            await ddcFetchWithFallback([ep, `/api/v1/${plat}`], {
                method: 'POST',
                body: JSON.stringify({ keyword: kw, q: kw, engine, mode, limit }),
                fallbackGetUrl: `${ep}?${qs}`
            });
            bbLog(`Scrape ${plat} selesai untuk "${kw}"`, 'success');
        } catch (err) {
            bbLog(`Scrape ${plat} gagal: ${err.message}`, 'error');
        } finally {
            stopProgress('Scrape sosmed selesai');
        }
    }

    const domainTarget = srcMode === 'db_all_sosmed' ? 'social' : plat;
    await loadWarehouseRecords(domainTarget);

    let rows = DDC_STATE.rawRows;
    if (query) {
        rows = rows.filter(r => `${r._title} ${r._content} ${r._source}`.toLowerCase().includes(query.toLowerCase()));
    }
    DDC_STATE.filteredRows = rows.slice(0, limit);
    renderDataTable(DDC_STATE.filteredRows);

    const ins = document.getElementById('ins-sosmed-text');
    if (ins) {
        ins.textContent = `Menampilkan ${DDC_STATE.filteredRows.length} postingan ${srcMode === 'db_all_sosmed' ? 'semua sosmed' : plat.toUpperCase()}${query ? ` dengan kata kunci "${query}"` : ''}.`;
    }
}

function resetSosmedTabFilters() {
    const inp = document.getElementById('sm-input');
    const src = document.getElementById('sm-filter-source');
    if (inp) inp.value = '';
    if (src) src.value = 'auto';
    applySosmedTabFilters(false);
}

async function applyKeywordTabFilters(runScrape = false) {
    const srcMode = document.getElementById('kw-filter-source')?.value || 'auto';
    const endpoint = document.getElementById('kw-mode')?.value || '/api/v1/keyword/search';
    const query = (document.getElementById('kw-input')?.value || '').trim();
    const limit = Number(document.getElementById('kw-limit')?.value || 30);

    if (runScrape || srcMode === 'scrape') {
        const kw = query || 'indonesia';
        startProgress(`Riset Keyword (${kw})...`, `Endpoint: ${endpoint}`);
        try {
            const qs = new URLSearchParams({ keyword: kw, q: kw, limit: String(limit) }).toString();
            await ddcFetchWithFallback([endpoint], {
                method: 'POST',
                body: JSON.stringify({ keyword: kw, q: kw, limit }),
                fallbackGetUrl: `${endpoint}?${qs}`
            });
            bbLog(`Riset keyword "${kw}" selesai`, 'success');
        } catch (err) {
            bbLog(`Riset keyword gagal: ${err.message}`, 'error');
        } finally {
            stopProgress('Riset keyword selesai');
        }
    }

    await loadWarehouseRecords('keyword');
    let rows = DDC_STATE.rawRows;
    if (query) {
        rows = rows.filter(r => `${r._title} ${r._content}`.toLowerCase().includes(query.toLowerCase()));
    }
    DDC_STATE.filteredRows = rows.slice(0, limit);
    renderDataTable(DDC_STATE.filteredRows);

    const kwStats = analyzeRows(DDC_STATE.filteredRows);
    const hasRealVol = DDC_STATE.filteredRows.some(r => r._engagement > 0);
    const kwPairs = hasRealVol
        ? DDC_STATE.filteredRows.filter(r => r._engagement > 0).slice(0, 10).map(r => [r._title, r._engagement])
        : kwStats.tags.slice(0, 10);
    renderBarChart('chartKeywords', 'keywords', kwPairs, '#f59e0b');
}

function resetKeywordTabFilters() {
    const inp = document.getElementById('kw-input');
    const src = document.getElementById('kw-filter-source');
    if (inp) inp.value = '';
    if (src) src.value = 'auto';
    applyKeywordTabFilters(false);
}

async function onBankFilterChange() {
    const cat = document.getElementById('bd-cat')?.value || 'semua';
    const tool = document.getElementById('bd-tool')?.value || 'semua';
    const fileSel = document.getElementById('bd-file');
    const dlBtn = document.getElementById('btn-download');

    try {
        const qs = new URLSearchParams({ category: cat, tool }).toString();
        const payload = await ddcFetchWithFallback([
            `/api/v1/bank/files?${qs}`,
            `/api/v1/csv/files?${qs}`
        ]);
        const files = Array.isArray(payload) ? payload : (payload.files || payload.data || []);
        if (fileSel) {
            const current = fileSel.value;
            fileSel.innerHTML = '<option value="semua">Semua File</option>' +
                files.map(f => {
                    const name = typeof f === 'string' ? f : (f.filename || f.name || '');
                    return `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`;
                }).join('');
            if ([...fileSel.options].some(o => o.value === current)) fileSel.value = current;
        }
    } catch (e) {}

    const selectedFile = fileSel?.value || 'semua';
    if (dlBtn) {
        if (selectedFile && selectedFile !== 'semua') {
            dlBtn.href = `/api/v1/bank/download?file=${encodeURIComponent(selectedFile)}`;
            dlBtn.classList.remove('hidden');
        } else {
            dlBtn.classList.add('hidden');
        }
    }

    await loadBankCsvData();
}

async function loadBankCsvData() {
    const cat = document.getElementById('bd-cat')?.value || 'semua';
    const tool = document.getElementById('bd-tool')?.value || 'semua';
    const file = document.getElementById('bd-file')?.value || 'semua';
    const search = (document.getElementById('bd-search')?.value || '').trim().toLowerCase();
    const limit = Number(document.getElementById('bd-limit')?.value || 200);

    try {
        const qs = new URLSearchParams({ category: cat, tool, file, limit: String(limit) }).toString();
        const payload = await ddcFetchWithFallback([
            `/api/v1/bank/data?${qs}`,
            `/api/v1/csv/data?${qs}`
        ]);
        const rows = (Array.isArray(payload) ? payload : (payload.data || payload.rows || [])).map(normalizeRow);
        const filtered = search
            ? rows.filter(r => JSON.stringify(r).toLowerCase().includes(search))
            : rows;
        DDC_STATE.filteredRows = filtered.slice(0, limit);
        renderDataTable(DDC_STATE.filteredRows);
    } catch (err) {
        setStatus(`Arsip CSV: ${err.message}`);
    }
}

/* ============================================================================
   TABLE RENDERING, QUICK FILTER & INSPECTOR DRAWER
   ============================================================================ */

function renderDataTable(rows) {
    const thead = document.getElementById('table-head');
    const tbody = document.getElementById('table-body');
    const countEl = document.getElementById('row-count');
    if (countEl) countEl.textContent = rows.length.toLocaleString('id-ID');
    if (!thead || !tbody) return;

    thead.innerHTML = `<tr>
        <th>Sumber / Kanal</th>
        <th>Judul / Konten</th>
        <th>Wilayah</th>
        <th>Sentimen</th>
        <th>Waktu</th>
    </tr>`;

    if (!rows.length) {
        tbody.innerHTML = '<tr><td colspan="5" class="p-8 text-center text-xs text-[var(--bb-text-muted)]">Tidak ada data yang cocok dengan filter aktif.</td></tr>';
        return;
    }

    tbody.innerHTML = rows.map((r, idx) => {
        const badgeCls = r._sentiment.includes('pos') ? 'bb-badge-green' : (r._sentiment.includes('neg') ? 'bb-badge-red' : '');
        return `<tr onclick="bbOpenInspectorByIndex(${idx})" class="cursor-pointer">
            <td>
                <div class="font-semibold text-[var(--bb-text)]">${escapeHtml(r._platform)}</div>
                <div class="text-[11px] text-[var(--bb-text-muted)] truncate max-w-[140px]">${escapeHtml(r._source)}</div>
            </td>
            <td class="max-w-lg">
                <div class="font-medium text-[var(--bb-text)] line-clamp-2">${escapeHtml(r._title)}</div>
                ${r._content && r._content !== r._title ? `<div class="text-[11px] text-[var(--bb-text-muted)] truncate max-w-md mt-0.5">${escapeHtml(r._content)}</div>` : ''}
            </td>
            <td class="text-[var(--bb-text-muted)] whitespace-nowrap">${escapeHtml(r._location || 'Nasional')}</td>
            <td><span class="bb-badge ${badgeCls}">${escapeHtml(r._sentiment)}</span></td>
            <td class="font-mono text-[11px] text-[var(--bb-text-muted)] whitespace-nowrap">${escapeHtml(r._date.slice(0, 16) || '-')}</td>
        </tr>`;
    }).join('');
}

function bbQuickFilterTable(val) {
    const q = (val || '').trim().toLowerCase();
    const tbody = document.getElementById('table-body');
    if (!tbody) return;
    let visible = 0;
    [...tbody.querySelectorAll('tr')].forEach(tr => {
        const match = !q || tr.textContent.toLowerCase().includes(q);
        tr.style.display = match ? '' : 'none';
        if (match) visible++;
    });
    const countEl = document.getElementById('row-count');
    if (countEl) countEl.textContent = visible.toLocaleString('id-ID');
}

function bbOpenInspectorByIndex(idx) {
    const list = DDC_STATE.page === 'project' ? DDC_STATE.currentTierRows : DDC_STATE.filteredRows;
    const row = list?.[idx];
    if (row) bbOpenInspector(row);
}

function bbOpenInspector(row) {
    DDC_STATE.inspectorRow = row;
    const drawer = document.getElementById('bb-inspector-drawer');
    if (!drawer) return;
    drawer.classList.remove('hidden');

    const title = row._title || row.title || row.package_name || 'Detail Rekaman';
    document.getElementById('bb-inspector-title').textContent = title;

    const linkEl = document.getElementById('bb-inspector-link');
    const url = row._url || row.url || row.link;
    if (linkEl) {
        if (url && url.startsWith('http')) {
            linkEl.href = url;
            linkEl.classList.remove('hidden');
        } else {
            linkEl.classList.add('hidden');
        }
    }

    const metaBox = document.getElementById('bb-inspector-meta');
    const readBox = document.getElementById('bb-inspector-readable');
    const jsonBox = document.getElementById('bb-inspector-json');

    const cleanEntries = Object.entries(row).filter(([k, v]) => !k.startsWith('_') && v !== null && v !== '' && typeof v !== 'object');
    if (metaBox) {
        metaBox.innerHTML = cleanEntries.slice(0, 6).map(([k, v]) => `
            <div class="p-2.5 rounded-lg bg-[var(--bb-bg-elev)] border border-[var(--bb-border)]">
                <div class="text-[10.5px] uppercase text-[var(--bb-text-muted)]">${escapeHtml(k)}</div>
                <div class="font-semibold text-[var(--bb-text)] truncate mt-0.5">${escapeHtml(String(v))}</div>
            </div>
        `).join('');
    }

    if (readBox) {
        readBox.innerHTML = cleanEntries.map(([k, v]) => `
            <div class="p-2.5 rounded-lg bg-[var(--bb-bg-elev)]/60 border border-[var(--bb-border)]">
                <div class="text-[11px] font-semibold text-[var(--bb-text-muted)]">${escapeHtml(k)}</div>
                <div class="text-[var(--bb-text)] mt-0.5 break-words">${escapeHtml(String(v))}</div>
            </div>
        `).join('');
    }

    if (jsonBox) {
        const rawCopy = {};
        Object.entries(row).forEach(([k, v]) => { if (!k.startsWith('_')) rawCopy[k] = v; });
        jsonBox.textContent = JSON.stringify(rawCopy, null, 2);
    }
    bbSetInspectorTab('read');
}

function bbCloseInspector() {
    document.getElementById('bb-inspector-drawer')?.classList.add('hidden');
}

function bbSetInspectorTab(tab) {
    const isJson = tab === 'json';
    document.getElementById('bb-inspector-readable')?.classList.toggle('hidden', isJson);
    document.getElementById('bb-inspector-meta')?.classList.toggle('hidden', isJson);
    document.getElementById('bb-inspector-json')?.classList.toggle('hidden', !isJson);
    document.getElementById('bb-insp-tab-read')?.classList.toggle('bb-scr-active', !isJson);
    document.getElementById('bb-insp-tab-json')?.classList.toggle('bb-scr-active', isJson);
}

function bbCopyInspectorJson() {
    const text = document.getElementById('bb-inspector-json')?.textContent || '';
    navigator.clipboard?.writeText(text);
    bbLog('JSON disalin ke clipboard.', 'success');
}

/* ============================================================================
   SYSTEM STATS & CRON STATUS (DEEP KEY RESOLVER)
   ============================================================================ */

async function loadSystemAndCronStatus() {
    try {
        const payload = await ddcFetchWithFallback(['/api/v1/warehouse/stats', '/api/v1/stats']);

        const setTxt = (id, val) => {
            const el = document.getElementById(id);
            if (el) el.textContent = Number(val ?? 0).toLocaleString('id-ID');
        };

        const totalClean = extractNumericStat(payload, ['total_clean', 'domain_clean', 'clean_records', 'domain.clean_records', 'total_records', 'total']) ?? 0;
        const newsCount = extractNumericStat(payload, ['news_articles', 'news.articles', 'berita', 'news', 'articles']) ?? 0;
        const kwCount = extractNumericStat(payload, ['keywords', 'keyword.keywords', 'keyword_trending', 'keyword', 'trends']) ?? 0;
        const socialCount = extractNumericStat(payload, ['social_posts', 'social.posts', 'sosmed', 'social', 'posts']) ?? 0;
        const trendCount = extractNumericStat(payload, ['trend_snapshots', 'trend.snapshots', 'snapshots']) ?? 0;
        const effectiveClean = totalClean > 0 ? totalClean : ((newsCount + kwCount + socialCount) || trendCount);

        setTxt('kpi-raw', effectiveClean);
        setTxt('kpi-news', newsCount);
        setTxt('kpi-kw', kwCount);
        setTxt('kpi-social', socialCount);

        setTxt('st-sources', extractNumericStat(payload, ['core_sources', 'core.sources', 'sources']) ?? 9);
        setTxt('st-jobs', extractNumericStat(payload, ['scraper_jobs', 'scraper.jobs', 'jobs']) ?? 0);
        setTxt('st-raw', totalClean);
        setTxt('st-news', newsCount);
        setTxt('st-keywords', kwCount);
        setTxt('st-trends', extractNumericStat(payload, ['trend_snapshots', 'trend.snapshots', 'snapshots']) ?? 0);
        setTxt('st-accounts', extractNumericStat(payload, ['social_accounts', 'social.accounts', 'accounts']) ?? 0);
        setTxt('st-posts', socialCount);
        setTxt('st-sentiment', extractNumericStat(payload, ['analytics_sentiment', 'analytics.sentiment_results', 'sentiment_results', 'sentiment']) ?? 0);

        const c = payload.cron || payload.scheduler || {};
        if (c && typeof c === 'object' && document.getElementById('cron-status')) {
            if (c.status) document.getElementById('cron-status').textContent = c.status;
            if (c.next_run) document.getElementById('cron-next').textContent = c.next_run;
            if (c.last_run) document.getElementById('cron-last').textContent = c.last_run;
        }
    } catch (e) {}

    try {
        const cron = await ddcFetchWithFallback(['/api/v1/scheduler/status', '/api/v1/cron/status']);
        const c = cron.cron || cron.scheduler || cron;
        if (document.getElementById('cron-status')) {
            document.getElementById('cron-status').textContent = c.status || 'active';
            if (c.next_run) document.getElementById('cron-next').textContent = c.next_run;
            if (c.last_run) document.getElementById('cron-last').textContent = c.last_run;
        }
    } catch (e) {}

    const wibNow = new Date(new Date().toLocaleString('en-US', { timeZone: 'Asia/Jakarta' }));
    const h = wibNow.getHours();
    const nextSlot = h < 8 ? '08:00 WIB' : (h < 16 ? '16:00 WIB' : '00:00 WIB');
    const prevSlot = h < 8 ? '00:00 WIB' : (h < 16 ? '08:00 WIB' : '16:00 WIB');
    const nextEl = document.getElementById('cron-next');
    const lastEl = document.getElementById('cron-last');
    if (nextEl && (!nextEl.textContent || nextEl.textContent.trim() === '-')) nextEl.textContent = nextSlot;
    if (lastEl && (!lastEl.textContent || lastEl.textContent.trim() === '-')) lastEl.textContent = prevSlot;

    renderApiEngineReadiness();
}

async function renderApiEngineReadiness() {
    const panels = [...document.querySelectorAll('#view-system .bb-panel')];
    const targetPanel = panels.find(p =>
        p.textContent.includes('Service & API Pulse') || p.textContent.includes('Kesiapan Engine API')
    );
    if (!targetPanel) return;

    targetPanel.style.display = 'flex';
    targetPanel.style.flexDirection = 'column';
    targetPanel.style.justifyContent = 'flex-start';

    const headerEl = targetPanel.firstElementChild;
    if (headerEl) {
        headerEl.classList.remove('mb-4', 'mb-6');
        headerEl.style.marginBottom = '8px';
    }

    // Kosongkan elemen kosong/canvas tak terpakai setelah header kecuali #ddc-api-readiness-list
    [...targetPanel.children].forEach((child, idx) => {
        if (idx > 0 && child.id !== 'ddc-api-readiness-list') {
            if (child.tagName === 'CANVAS' || child.textContent.trim() === '') {
                child.remove();
            }
        }
    });

    let box = targetPanel.querySelector('#ddc-api-readiness-list');
    if (!box) {
        box = document.createElement('div');
        box.id = 'ddc-api-readiness-list';
        targetPanel.appendChild(box);
    }
    box.className = 'grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs';
    box.style.marginTop = '0';

    const checks = [
        { name: 'Warehouse Stats', url: '/api/v1/warehouse/stats' },
        { name: 'Warehouse Records', url: '/api/v1/warehouse/records?domain=berita&limit=1' },
        { name: 'Global Analytics', url: '/api/v1/warehouse/analytics?limit=10' },
        { name: 'Job Hunter Matcher', url: '/api/v1/project/records?limit=1' },
        { name: 'Portal Berita Engine', url: '/api/v1/warehouse/records?domain=berita&limit=5' },
        { name: 'Social Media Stream', url: '/api/v1/warehouse/records?domain=social&limit=5' },
        { name: 'Keyword & Trend', url: '/api/v1/warehouse/records?domain=keyword&limit=5' },
        { name: 'OpenAPI / Swagger', url: '/docs' }
    ];

    const results = await Promise.all(checks.map(async item => {
        const t0 = performance.now();
        try {
            const res = await fetch(item.url, { headers: getAuthHeaders() });
            const ms = Math.round(performance.now() - t0);
            return { ...item, ok: res.ok, status: res.status, ms };
        } catch (e) {
            return { ...item, ok: false, status: 'ERR', ms: 0 };
        }
    }));

    box.innerHTML = results.map(r => `
        <div class="px-3 py-2 rounded-xl bg-[var(--bb-bg-elev)] border border-[var(--bb-border)] flex items-center justify-between gap-2">
            <div class="min-w-0">
                <div class="font-semibold text-[var(--bb-text)] truncate">${escapeHtml(r.name)}</div>
                <div class="font-mono text-[10.5px] text-[var(--bb-text-muted)] truncate">${escapeHtml(r.url)}</div>
            </div>
            <span class="bb-badge ${r.ok ? 'bb-badge-green' : 'bb-badge-red'} font-mono shrink-0">
                ${r.ok ? `${r.status} · ${r.ms}ms` : r.status}
            </span>
        </div>
    `).join('');

    const okCnt = results.filter(r => r.ok).length;
    const avgMs = Math.round(results.filter(r => r.ok).reduce((a, b) => a + b.ms, 0) / Math.max(1, okCnt));
    bbLog(`Service & API Pulse: ${okCnt}/${results.length} endpoint sehat (rata-rata ${avgMs}ms).`, 'success');
}

async function renderApiEngineReadiness() {
    const panels = [...document.querySelectorAll('#view-system .bb-panel')];
    const targetPanel = panels.find(p => p.textContent.includes('Kesiapan Engine API'));
    if (!targetPanel) return;

    let box = targetPanel.querySelector('#ddc-api-readiness-list');
    if (!box) {
        box = document.createElement('div');
        box.id = 'ddc-api-readiness-list';
        box.className = 'grid grid-cols-1 sm:grid-cols-2 gap-2.5 mt-3 text-xs';
        targetPanel.appendChild(box);
    }

    const checks = [
        { name: 'Warehouse Stats', url: '/api/v1/warehouse/stats' },
        { name: 'Warehouse Records', url: '/api/v1/warehouse/records?domain=berita&limit=1' },
        { name: 'Global Analytics', url: '/api/v1/warehouse/analytics?limit=10' },
        { name: 'Job Hunter Matcher', url: '/api/v1/project/records?limit=1' },
        { name: 'OpenAPI / Swagger', url: '/docs' }
    ];

    const results = await Promise.all(checks.map(async item => {
        const t0 = performance.now();
        try {
            const res = await fetch(item.url, { headers: getAuthHeaders() });
            const ms = Math.round(performance.now() - t0);
            return { ...item, ok: res.ok, status: res.status, ms };
        } catch (e) {
            return { ...item, ok: false, status: 'ERR', ms: 0 };
        }
    }));

    box.innerHTML = results.map(r => `
        <div class="p-2.5 rounded-xl bg-[var(--bb-bg-elev)] border border-[var(--bb-border)] flex items-center justify-between gap-2">
            <div class="min-w-0">
                <div class="font-semibold text-[var(--bb-text)] truncate">${escapeHtml(r.name)}</div>
                <div class="font-mono text-[10.5px] text-[var(--bb-text-muted)] truncate">${escapeHtml(r.url)}</div>
            </div>
            <span class="bb-badge ${r.ok ? 'bb-badge-green' : 'bb-badge-red'} font-mono shrink-0">
                ${r.ok ? `${r.status} · ${r.ms}ms` : r.status}
            </span>
        </div>
    `).join('');
}

async function triggerCronNow() {
    const btn = document.getElementById('btn-cron');
    if (btn) btn.disabled = true;
    startProgress('Menjalankan Batch Cron 1.000 Baris...', 'Mengumpulkan data lintas domain');
    try {
        await ddcFetchWithFallback(['/api/v1/cron/trigger', '/api/v1/scheduler/trigger'], { method: 'POST' });
        bbLog('Trigger cron berhasil dijalankan.', 'success');
        await forceReloadAll();
    } catch (err) {
        bbLog(`Trigger cron gagal: ${err.message}`, 'error');
    } finally {
        stopProgress('Batch selesai');
        if (btn) btn.disabled = false;
    }
}

async function syncCsvToSupabase() {
    const btn = document.getElementById('btn-sync');
    if (btn) btn.disabled = true;
    startProgress('Menyinkronkan arsip CSV ke PostgreSQL...', 'ELT Warehouse Sync');
    try {
        await ddcFetch('/api/v1/warehouse/sync-csv', { method: 'POST' });
        bbLog('Sinkronisasi CSV ke database selesai.', 'success');
        await forceReloadAll();
    } catch (err) {
        bbLog(`Sinkronisasi CSV gagal: ${err.message}`, 'error');
    } finally {
        stopProgress('Sinkronisasi selesai');
        if (btn) btn.disabled = false;
    }
}

async function forceReloadAll() {
    bbLog('Menginisialisasi koneksi PostgreSQL & Warehouse ELT...', 'info');
    await loadSystemAndCronStatus();
    bbLog('Inventaris 9 skema warehouse & jadwal cron 8-jam tersinkron.', 'success');
    await loadWarehouseRecords();
}

/* ============================================================================
   JOB HUNTER CONTROLLER (project.html — /api/v1/project/records)
   ============================================================================ */

function normalizeProject(raw) {
    const obj = flattenRecordObject(raw);
    const score = Number(obj.confidence_score ?? obj.fit_score ?? obj.match_score ?? obj.score ?? 0) || 0;
    let conf = String(obj.confidence_status ?? obj.confidence ?? '').toLowerCase();
    if (!conf) {
        if (score >= 80) conf = 'fix bisa masuk';
        else if (score >= 40) conf = 'fifty-fifty';
        else conf = 'tidak bisa';
    }

    const source = pickFirst(obj, ['platform', 'source', 'portal', 'sumber'], 'Portal');
    const urlStr = pickFirst(obj, ['url', 'link', 'source_url'], '');
    const sigStr = pickFirst(obj, ['signal_type', 'signal', 'jenis_sinyal'], '');
    const checkPriorityStr = `${source} ${urlStr} ${sigStr}`.toLowerCase();
    const isPriority = checkPriorityStr.includes('linkedin') || checkPriorityStr.includes('threads');

    return {
        ...raw,
        _title: pickFirst(obj, ['title', 'judul', 'package_name', 'nama_paket', 'name'], 'Peluang Project'),
        _client: pickFirst(obj, ['client', 'institution', 'satker', 'instansi', 'company', 'perusahaan', 'author'], '-'),
        _source: source,
        _isPriority: isPriority,
        _score: score,
        _conf: conf,
        _signal: pickFirst(obj, ['signal_type', 'signal', 'jenis_sinyal'], isPriority ? 'Priority' : 'Direct Tender').toLowerCase(),
        _stage: pickFirst(obj, ['stage', 'status', 'tahap'], 'open').toLowerCase(),
        _service: pickFirst(obj, ['service_type', 'service', 'category', 'layanan'], 'Web & Mobile').toLowerCase(),
        _budget: pickFirst(obj, ['budget', 'hps', 'pagu', 'value', 'nilai'], '-'),
        _contact: pickFirst(obj, ['contact', 'kontak', 'email', 'phone'], ''),
        _url: pickFirst(obj, ['url', 'link', 'source_url'], ''),
        _date: pickFirst(obj, ['published_at', 'created_at', 'scraped_at', 'tanggal'], '')
    };
}

async function loadProjectsFromDb() {
    setStatus('Memuat peluang project dari server...');
    try {
        const payload = await ddcFetchWithFallback([
            '/api/v1/project/records?limit=500',
            '/api/v1/project/list?limit=500',
            '/api/v1/warehouse/records?domain=project&limit=500'
        ]);
        const list = Array.isArray(payload) ? payload : (payload.records || payload.data || payload.projects || payload.items || []);
        DDC_STATE.allProjects = list.map(normalizeProject);
        ddcApplyProjectAll();
    } catch (err) {
        setStatus(`Gagal memuat project dari server: ${err.message}`);
    }
}

async function huntProjectsLive() {
    const sources = document.getElementById('proj-sources')?.value || 'all';
    const keyword = (document.getElementById('proj-input')?.value || 'web developer aplikasi').trim();
    const region = document.getElementById('proj-region')?.value || 'id';
    const limit = Number(document.getElementById('proj-limit')?.value || 20);

    startProgress(`Hunting Project "${keyword}"...`, `Target portal: ${sources.toUpperCase()}`);
    try {
        const qs = new URLSearchParams({ sources, keyword, q: keyword, region, limit: String(limit) }).toString();
        await ddcFetchWithFallback(['/api/v1/project/hunt', '/api/v1/project/scrape'], {
            method: 'POST',
            body: JSON.stringify({ sources, keyword, q: keyword, region, limit }),
            fallbackGetUrl: `/api/v1/project/hunt?${qs}`
        });
    } catch (err) {
        setStatus(`Hunt gagal: ${err.message}`);
    } finally {
        stopProgress('Hunt project selesai');
    }
    await loadProjectsFromDb();
}

function ddcQuickProjectConf(conf) {
    const sel = document.getElementById('proj-filter-conf');
    if (sel) sel.value = conf;
    ddcApplyProjectAll();
}

function ddcResetProjectFilters() {
    ['proj-filter-conf', 'proj-filter-signal', 'proj-filter-source', 'proj-filter-stage', 'proj-filter-service', 'proj-filter-time', 'proj-filter-search'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.value = '';
    });
    ddcApplyProjectAll();
}

function ddcApplyProjectAll() {
    const fConf = (document.getElementById('proj-filter-conf')?.value || '').toLowerCase();
    const fSig = (document.getElementById('proj-filter-signal')?.value || '').toLowerCase();
    const fSrc = (document.getElementById('proj-filter-source')?.value || '').toLowerCase();
    const fStage = (document.getElementById('proj-filter-stage')?.value || '').toLowerCase();
    const fServ = (document.getElementById('proj-filter-service')?.value || '').toLowerCase();
    const fTime = document.getElementById('proj-filter-time')?.value || '';
    const fSearch = (document.getElementById('proj-filter-search')?.value || '').trim().toLowerCase();

    const nowMs = Date.now();
    const maxAgeMs = fTime ? (parseInt(fTime, 10) * 86400000) : 0;

    const filtered = DDC_STATE.allProjects.filter(p => {
        if (fConf && !p._conf.includes(fConf)) return false;
        if (fSig && !p._signal.includes(fSig)) return false;
        if (fSrc && !p._source.toLowerCase().includes(fSrc)) return false;
        if (fStage && !p._stage.includes(fStage)) return false;
        if (fServ && !p._service.includes(fServ)) return false;
        if (maxAgeMs && p._date) {
            const ts = Date.parse(p._date);
            if (!isNaN(ts) && (nowMs - ts) > maxAgeMs) return false;
        }
        if (fSearch) {
            const hay = `${p._title} ${p._client} ${p._source} ${p._service} ${p._budget}`.toLowerCase();
            if (!hay.includes(fSearch)) return false;
        }
        return true;
    });

    DDC_STATE.filteredProjects = filtered;

    const fixCnt = filtered.filter(p => p._conf.includes('fix')).length;
    const fiftyCnt = filtered.filter(p => p._conf.includes('fifty')).length;
    const noCnt = filtered.filter(p => p._conf.includes('tidak')).length;
    const avgScore = filtered.length ? Math.round(filtered.reduce((a, b) => a + b._score, 0) / filtered.length) : 0;

    document.getElementById('pkpi-fix').textContent = fixCnt;
    document.getElementById('pkpi-fifty').textContent = fiftyCnt;
    document.getElementById('pkpi-no').textContent = noCnt;
    document.getElementById('pkpi-total').textContent = `${filtered.length} total`;
    document.getElementById('pkpi-avg').textContent = `${avgScore}%`;

    const best = [...filtered].sort((a, b) => b._score - a._score)[0];
    document.getElementById('ins-proj-best').textContent = best ? `${best._title} (${best._score}%)` : 'Belum ada peluang cocok';
    document.getElementById('ins-proj-best-sub').textContent = best ? `Klien: ${best._client} · Sumber: ${best._source}` : 'Ubah kombinasi filter atau jalankan Hunt baru.';

    const servCounts = {};
    const srcCounts = {};
    filtered.forEach(p => {
        servCounts[p._service] = (servCounts[p._service] || 0) + 1;
        srcCounts[p._source] = (srcCounts[p._source] || 0) + 1;
    });
    const topServ = Object.entries(servCounts).sort((a, b) => b[1] - a[1])[0];
    const topSrc = Object.entries(srcCounts).sort((a, b) => b[1] - a[1])[0];

    document.getElementById('ins-proj-stack').textContent = topServ ? `${topServ[0].toUpperCase()} (${topServ[1]} peluang)` : '-';
    document.getElementById('ins-proj-source').textContent = topSrc ? `${topSrc[0]} (${topSrc[1]} leads)` : '-';

    const prioRows = filtered.filter(p => p._isPriority);
    const secRows = filtered.filter(p => !p._isPriority);
    document.getElementById('proj-tier-count-priority').textContent = prioRows.length;
    document.getElementById('proj-tier-count-secondary').textContent = secRows.length;

    if (DDC_STATE.projectTier === 'priority' && prioRows.length === 0 && secRows.length > 0) {
        ddcSetProjectTier('secondary');
    } else {
        renderProjectTable();
    }
    renderProjectCharts(filtered);
    setStatus(`Tersaring ${filtered.length} peluang project dari server (${prioRows.length} Priority, ${secRows.length} Secondary).`);
}

function ddcSetProjectTier(tier) {
    DDC_STATE.projectTier = tier === 'secondary' ? 'secondary' : 'priority';
    const isPrio = DDC_STATE.projectTier === 'priority';

    const tabPrio = document.getElementById('proj-tier-tab-priority');
    const tabSec = document.getElementById('proj-tier-tab-secondary');
    const badge = document.getElementById('proj-active-tier-badge');

    if (tabPrio && tabSec) {
        tabPrio.className = isPrio
            ? 'flex items-center justify-between gap-3 px-4 py-2.5 rounded-xl border border-[var(--bb-amber)] bg-[var(--bb-amber)]/10 text-left transition-all cursor-pointer'
            : 'flex items-center justify-between gap-3 px-4 py-2.5 rounded-xl border border-[var(--bb-border)] bg-[var(--bb-panel)] hover:border-[var(--bb-border-strong)] text-left transition-all cursor-pointer';
        tabSec.className = !isPrio
            ? 'flex items-center justify-between gap-3 px-4 py-2.5 rounded-xl border border-[var(--bb-amber)] bg-[var(--bb-amber)]/10 text-left transition-all cursor-pointer'
            : 'flex items-center justify-between gap-3 px-4 py-2.5 rounded-xl border border-[var(--bb-border)] bg-[var(--bb-panel)] hover:border-[var(--bb-border-strong)] text-left transition-all cursor-pointer';
    }
    if (badge) {
        badge.textContent = isPrio ? 'PRIORITY · LINKEDIN & THREADS' : 'SECONDARY · LPSE · BUMN · MARKETPLACE';
    }
    renderProjectTable();
}

function ddcSetProjectSubtab(subtab) {
    DDC_STATE.projectSubtab = subtab === 'charts' ? 'charts' : 'table';
    const isCharts = DDC_STATE.projectSubtab === 'charts';
    document.getElementById('proj-panel-table')?.classList.toggle('hidden', isCharts);
    document.getElementById('proj-panel-charts')?.classList.toggle('hidden', !isCharts);
    document.getElementById('proj-subtab-table')?.classList.toggle('bb-scr-active', !isCharts);
    document.getElementById('proj-subtab-charts')?.classList.toggle('bb-scr-active', isCharts);
    if (isCharts) Object.values(DDC_STATE.charts).forEach(c => c && c.resize());
}

function renderProjectTable() {
    const isPrio = DDC_STATE.projectTier === 'priority';
    const rows = DDC_STATE.filteredProjects.filter(p => isPrio ? p._isPriority : !p._isPriority);
    DDC_STATE.currentTierRows = rows;

    const thead = document.getElementById('table-head');
    const tbody = document.getElementById('table-body');
    const countEl = document.getElementById('row-count');
    if (countEl) countEl.textContent = rows.length;
    if (!thead || !tbody) return;

    thead.innerHTML = `<tr>
        <th>Skor Fit</th>
        <th>Judul Project &amp; Instansi</th>
        <th>Portal</th>
        <th>Layanan</th>
        <th>HPS / Budget</th>
        <th>Tahap</th>
    </tr>`;

    if (!rows.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="p-8 text-center text-xs text-[var(--bb-text-muted)]">Tidak ada leads pada tier ${isPrio ? 'Priority' : 'Secondary'} untuk filter ini.</td></tr>`;
        return;
    }

    tbody.innerHTML = rows.map((p, idx) => {
        const scoreCls = p._score >= 80 ? 'bb-badge-green' : (p._score >= 40 ? 'bb-badge-amber' : 'bb-badge-red');
        const stageCls = p._stage.includes('open') || p._stage.includes('buka') ? 'bb-badge-green' : '';
        return `<tr onclick="bbOpenInspectorByIndex(${idx})" class="cursor-pointer">
            <td><span class="bb-badge ${scoreCls} font-mono">${p._score}%</span></td>
            <td class="max-w-md">
                <div class="font-semibold text-[var(--bb-text)] line-clamp-2">${escapeHtml(p._title)}</div>
                <div class="text-[11px] text-[var(--bb-text-muted)] truncate">${escapeHtml(p._client)}</div>
            </td>
            <td><span class="bb-badge">${escapeHtml(p._source)}</span></td>
            <td class="text-xs text-[var(--bb-text-muted)]">${escapeHtml(p._service)}</td>
            <td class="font-mono text-xs text-[var(--bb-text)] whitespace-nowrap">${escapeHtml(p._budget)}</td>
            <td><span class="bb-badge ${stageCls}">${escapeHtml(p._stage.toUpperCase())}</span></td>
        </tr>`;
    }).join('');
}

function renderProjectCharts(rows) {
    const fix = rows.filter(p => p._conf.includes('fix')).length;
    const fifty = rows.filter(p => p._conf.includes('fifty')).length;
    const no = rows.filter(p => p._conf.includes('tidak')).length;
    renderDonutChart('chartProjConfidence', 'projConf', { positive: fix, neutral: fifty, negative: no });

    const srcMap = {};
    const srvMap = {};
    const dateMap = {};
    rows.forEach(p => {
        srcMap[p._source] = (srcMap[p._source] || 0) + 1;
        srvMap[p._service] = (srvMap[p._service] || 0) + 1;
        const d = p._date ? p._date.slice(0, 10) : 'Terbaru';
        dateMap[d] = (dateMap[d] || 0) + 1;
    });

    const sortTop = (m) => Object.entries(m).sort((a, b) => b[1] - a[1]).slice(0, 7);
    renderBarChart('chartProjSources', 'projSrc', sortTop(srcMap), '#38bdf8');
    renderBarChart('chartProjServices', 'projSrv', sortTop(srvMap), '#6366f1');

    const topScored = [...rows].sort((a, b) => b._score - a._score).slice(0, 6).map(p => [p._title, p._score]);
    renderBarChart('chartProjTopScores', 'projTop', topScored, '#10b981');

    renderBarChart('chartProjSkills', 'projSkills', sortTop(srvMap), '#f59e0b');
    renderBarChart('chartProjScoreDist', 'projDist', [['≥80% Fix', fix], ['40–79% Fifty', fifty], ['<40% No', no]], '#8b5cf6');
    renderLineChart('chartProjTimeline', 'projTime', Object.entries(dateMap).sort((a, b) => a[0].localeCompare(b[0])).slice(-12));
}

function ddcReloadProjectPage() {
    loadProjectsFromDb();
}

/* ============================================================================
   UNIFIED ACTION DISPATCHER & BOOTSTRAP
   ============================================================================ */

async function executeAction(isScrape = false) {
    if (DDC_STATE.page === 'project') {
        if (isScrape) await huntProjectsLive();
        else await loadProjectsFromDb();
        return;
    }

    if (DDC_STATE.view === 'berita') return applyBeritaTabFilters(isScrape);
    if (DDC_STATE.view === 'sosmed') return applySosmedTabFilters(isScrape);
    if (DDC_STATE.view === 'keyword') return applyKeywordTabFilters(isScrape);
    if (DDC_STATE.view === 'bank') return loadBankCsvData();
    return applyClientFilters();
}

document.addEventListener('DOMContentLoaded', async () => {
    try {
        if (localStorage.getItem('ddc_sb_collapsed') === '1') {
            document.body.classList.add('ddc-sb-collapsed');
        }
    } catch (e) {}

    startClocks();
    initCommandBar();
    if (window.lucide) lucide.createIcons();

    if (DDC_STATE.page === 'project') {
        await loadProjectsFromDb();
        return;
    }

    initRegionSelectors();

    const path = window.location.pathname;
    const tabParam = new URLSearchParams(window.location.search).get('tab');
    let initialView = 'overview';
    if (tabParam && VIEW_META[tabParam]) initialView = tabParam;
    else if (path.includes('/berita')) initialView = 'berita';
    else if (path.includes('/sosmed')) initialView = 'sosmed';
    else if (path.includes('/keyword')) initialView = 'keyword';
    else if (path.includes('/bank')) initialView = 'bank';

    ddcSwitchView(initialView);
    bbLog('Menginisialisasi koneksi PostgreSQL & Warehouse ELT...', 'info');
    await loadSystemAndCronStatus();
    bbLog('Inventaris 9 skema warehouse & jadwal cron 8-jam tersinkron.', 'success');
    await loadWarehouseRecords('berita');
});

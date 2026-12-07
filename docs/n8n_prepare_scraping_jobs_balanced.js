// const API_BASE = 'https://warehouse.geekgarden.my.id'.replace(/\/+$/, '');
const API_BASE = 'http://192.168.2.112:7860'.replace(/\/+$/, '');

const runStartedAt = new Date().toISOString();

// Kuota seimbang lintas domain:
// - Berita: ~240 baris (6 topik x 40)
// - Keyword/Trend: ~240 baris (6 topik x 40)
// - Sosmed: ~600 baris merata (~100 per platform: IG, FB, TT, X, Threads, LinkedIn)
// - Project Hunter: 8 query beragam lintas sumber (hindari duplikasi SPSE/SIRUP)
const LIMITS = {
  berita: 40,
  keyword: 40,
  instagram: 25,
  facebook: 25,
  tiktok: 25,
  twitter: 25,
  threads: 25,
  linkedin: 25,
};

const KEYWORDS = {
  // 6 topik bisnis, teknologi, digitalisasi, & ekonomi RI agar seimbang dengan sosmed
  berita: [
    'ekonomi digital indonesia',
    'startup teknologi AI indonesia',
    'transformasi digital BUMN pemerintahan',
    'keamanan siber data indonesia',
    'pengadaan sistem informasi pemerintah',
    'industri perangkat lunak indonesia',
  ],

  // Keyword & Trend agar kartu KW_&_TRENDS ikut ter-update otomatis setiap 8 jam
  keyword: [
    'software house indonesia',
    'jasa pembuatan aplikasi',
    'transformasi digital',
    'artificial intelligence indonesia',
    'cloud computing indonesia',
    'cyber security indonesia',
  ],

  instagram: [
    'teknologiindonesia',
    'startupindonesia',
    'digitalisasi',
    'softwarehouseindonesia',
  ],

  facebook: [
    'teknologi digital indonesia',
    'cari vendor aplikasi website',
    'software house indonesia',
    'transformasi digital umkm',
  ],

  tiktok: [
    'teknologi',
    'codingindonesia',
    'startupindonesia',
    'digitalisasiindonesia',
  ],

  twitter: [
    'AI teknologi indonesia',
    'startup digital indonesia',
    'cari vendor aplikasi',
    'transformasi digital',
  ],

  // Sinyal Priority Project & Tech Discussion dari Threads
  threads: [
    'cari vendor aplikasi',
    'butuh software house',
    'jasa pembuatan website aplikasi',
    'software developer indonesia',
  ],

  // Sinyal Priority Project & Tech Talent dari LinkedIn (campuran post & profile)
  linkedin: [
    'cari vendor software house',
    'butuh vendor aplikasi',
    'Backend Developer',
    'Fullstack Software Engineer',
  ],
};

// Variasikan keyword antar sumber agar tidak menumpuk duplikat paket yang sama
const PROJECT_JOBS = [
  { keyword: 'sistem informasi', project_sources: 'lpse', max_results: 35 },
  { keyword: 'aplikasi web', project_sources: 'lpse', max_results: 35 },
  { keyword: 'dashboard data', project_sources: 'sirup', max_results: 35 },
  { keyword: 'integrasi erp', project_sources: 'sirup', max_results: 35 },
  { keyword: 'keamanan siber', project_sources: 'bumn', max_results: 30 },
  { keyword: 'aplikasi mobile', project_sources: 'projects_coid', max_results: 30 },
  { keyword: 'software developer', project_sources: 'all', max_results: 35 },
  { keyword: 'digitalisasi portal', project_sources: 'all', max_results: 35 },
];

function uniqueKeywords(list) {
  const seen = new Set();
  const clean = [];
  for (const raw of list || []) {
    const kw = String(raw ?? '').replace(/\s+/g, ' ').trim();
    if (!kw) continue;
    const key = kw.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    clean.push(kw);
  }
  return clean;
}

function uniqueHashtags(list) {
  const seen = new Set();
  const clean = [];
  for (const raw of list || []) {
    const tag = String(raw ?? '').replace(/^#+/, '').replace(/\s+/g, '').trim();
    if (!tag) continue;
    const key = tag.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    clean.push(tag);
  }
  return clean;
}

const jobs = [
  ...uniqueKeywords(KEYWORDS.berita).map((kw) => ({
    source_code: 'berita',
    data_type: 'news_article',
    keyword: kw,
    url: `${API_BASE}/api/v1/berita/kombine`,
    payload: { keyword_or_url: kw, max_results: LIMITS.berita },
  })),

  ...uniqueKeywords(KEYWORDS.keyword).map((kw) => ({
    source_code: 'keyword_trending',
    data_type: 'keyword_trend',
    keyword: kw,
    url: `${API_BASE}/api/v1/keyword/trending`,
    payload: { keyword: kw, max_results: LIMITS.keyword },
  })),

  ...uniqueHashtags(KEYWORDS.instagram).map((kw) => ({
    source_code: 'instagram',
    data_type: 'social_post',
    keyword: kw,
    url: `${API_BASE}/api/v1/sosmed/instagram`,
    payload: { keyword_or_hashtag: kw, max_results: LIMITS.instagram },
  })),

  ...uniqueKeywords(KEYWORDS.facebook).map((kw) => ({
    source_code: 'facebook',
    data_type: 'social_post',
    keyword: kw,
    url: `${API_BASE}/api/v1/sosmed/facebook`,
    payload: { keyword_or_url: kw, max_results: LIMITS.facebook },
  })),

  ...uniqueHashtags(KEYWORDS.tiktok).map((kw) => ({
    source_code: 'tiktok',
    data_type: 'social_post',
    keyword: kw,
    url: `${API_BASE}/api/v1/sosmed/tiktok`,
    payload: { keyword_or_hashtag: kw, max_results: LIMITS.tiktok },
  })),

  ...uniqueKeywords(KEYWORDS.twitter).map((kw) => ({
    source_code: 'twitter',
    data_type: 'social_post',
    keyword: kw,
    url: `${API_BASE}/api/v1/sosmed/twitter`,
    payload: { keyword: kw, max_results: LIMITS.twitter },
  })),

  ...uniqueKeywords(KEYWORDS.threads).map((kw) => ({
    source_code: 'threads',
    data_type: 'social_post',
    keyword: kw,
    url: `${API_BASE}/api/v1/sosmed/threads`,
    payload: { keyword: kw, engine: 'diffbot', max_results: LIMITS.threads },
  })),

  ...uniqueKeywords(KEYWORDS.linkedin).map((kw) => ({
    source_code: 'linkedin',
    data_type: 'social_post',
    keyword: kw,
    url: `${API_BASE}/api/v1/sosmed/linkedin`,
    payload: {
      keyword: kw,
      region_indonesia: true,
      max_results: LIMITS.linkedin,
      search_mode: /vendor|outsourcing/i.test(kw) ? 'post' : 'profile',
    },
  })),

  ...PROJECT_JOBS.map((p) => ({
    source_code: 'project',
    data_type: 'project',
    keyword: p.keyword,
    url: `${API_BASE}/api/v1/project/search`,
    payload: {
      keyword: p.keyword,
      project_sources: p.project_sources,
      region_indonesia: true,
      max_results: p.max_results,
    },
  })),
];

return jobs.map((job, idx) => ({
  json: {
    ...job,
    job_index: idx + 1,
    total_jobs: jobs.length,
    is_hf_mode: false,
    run_started_at: runStartedAt,
  },
}));

// const API_BASE = 'https://warehouse.geekgarden.my.id'.replace(/\/+$/, '');
const API_BASE = 'http://192.168.2.112:7860'.replace(/\/+$/, '');

const runStartedAt = new Date().toISOString();

// Kuota seimbang lintas domain:
// - Berita: dibatasi ~200-250 baris total (4 topik x limit 8 per portal, tidak tembus 1.000+)
// - Keyword/Trend: ~240 baris (6 topik x 40)
// - Sosmed: target ~100 baris bersih per platform (5 query x 25 = 125 kuota per platform)
// - Project Hunter: 12 variasi query lintas sumber (LPSE, SiRUP, BUMN, Projects.co.id)
const LIMITS = {
  berita: 8,
  keyword: 40,
  instagram: 25,
  facebook: 25,
  tiktok: 25,
  twitter: 25,
  threads: 25,
  linkedin: 25,
};

const KEYWORDS = {
  // 4 topik inti (limit 8 per query agar total gabungan portal tetap ~200-250 baris)
  berita: [
    'ekonomi digital indonesia',
    'startup teknologi AI indonesia',
    'transformasi digital pemerintahan BUMN',
    'keamanan siber sistem informasi',
  ],

  keyword: [
    'software house indonesia',
    'jasa pembuatan aplikasi',
    'transformasi digital',
    'artificial intelligence indonesia',
    'cloud computing indonesia',
    'cyber security indonesia',
  ],

  // 5 query x 25 = 125 kuota -> target ~100 baris bersih per platform
  instagram: [
    'teknologiindonesia',
    'startupindonesia',
    'digitalisasi',
    'softwarehouseindonesia',
    'programmerindonesia',
  ],

  facebook: [
    'teknologi digital indonesia',
    'cari vendor aplikasi website',
    'software house indonesia',
    'transformasi digital umkm',
    'jasa pembuatan sistem informasi',
  ],

  tiktok: [
    'teknologi',
    'codingindonesia',
    'startupindonesia',
    'digitalisasiindonesia',
    'belajarprogramming',
  ],

  twitter: [
    'AI teknologi indonesia',
    'startup digital indonesia',
    'cari vendor aplikasi',
    'transformasi digital',
    'software engineer indonesia',
  ],

  threads: [
    'cari vendor aplikasi',
    'butuh software house',
    'jasa pembuatan website aplikasi',
    'software developer indonesia',
    'teknologi AI indonesia',
  ],

  linkedin: [
    'cari vendor software house',
    'butuh vendor aplikasi',
    'Backend Developer',
    'Fullstack Software Engineer',
    'IT Project Manager Indonesia',
  ],
};

const PROJECT_JOBS = [
  { keyword: 'sistem informasi', project_sources: 'lpse', max_results: 40 },
  { keyword: 'aplikasi web', project_sources: 'lpse', max_results: 40 },
  { keyword: 'pengembangan aplikasi', project_sources: 'sirup', max_results: 40 },
  { keyword: 'dashboard data', project_sources: 'sirup', max_results: 40 },
  { keyword: 'integrasi erp', project_sources: 'sirup', max_results: 40 },
  { keyword: 'keamanan siber', project_sources: 'bumn', max_results: 40 },
  { keyword: 'aplikasi mobile android', project_sources: 'projects_coid', max_results: 40 },
  { keyword: 'pembuatan website', project_sources: 'projects_coid', max_results: 40 },
  { keyword: 'software developer', project_sources: 'all', max_results: 45 },
  { keyword: 'digitalisasi portal', project_sources: 'all', max_results: 45 },
  { keyword: 'data analytics big data', project_sources: 'all', max_results: 45 },
  { keyword: 'jasa konsultansi it', project_sources: 'all', max_results: 45 },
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

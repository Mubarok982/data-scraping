import csv
import json
import os
import threading
import time
from pathlib import Path

_SNAPSHOT_LOCK = threading.Lock()
_LAST_RUN_TS = 0.0
_MIN_INTERVAL_SEC = 1800  # minimal jeda 30 menit kecuali force=True

SNAPSHOT_CATEGORIES = (
    "berita",
    "keyword_trending",
    "instagram",
    "facebook",
    "tiktok",
    "twitter",
    "threads",
    "linkedin",
)

BASE_DIR = Path(__file__).resolve().parent.parent
SNAPSHOT_DIR = BASE_DIR / "output_csv" / "supabase_export"


def _flatten_cell(val):
    if val is None:
        return ""
    if isinstance(val, (dict, list)):
        return json.dumps(val, ensure_ascii=False)
    return str(val)


def _write_csv_atomic(target: Path, rows: list[dict]) -> int:
    if not rows:
        return 0
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    fieldnames = []
    seen = set()
    for r in rows:
        if isinstance(r, dict):
            for k in r.keys():
                if k not in seen:
                    seen.add(k)
                    fieldnames.append(k)
    if not fieldnames:
        return 0

    tmp_path = target.with_suffix(".csv.tmp")
    with open(tmp_path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for r in rows:
            if isinstance(r, dict):
                writer.writerow({k: _flatten_cell(r.get(k)) for k in fieldnames})
    os.replace(tmp_path, target)
    return len(rows)


def generate_bank_data_snapshots(limit_per_cat: int = 500, force: bool = False) -> dict:
    """Ekspor snapshot CSV terbaru per kategori dari DB ke output_csv/supabase_export/."""
    global _LAST_RUN_TS
    now = time.time()
    if not force and (now - _LAST_RUN_TS) < _MIN_INTERVAL_SEC:
        existing = list(SNAPSHOT_DIR.glob("db_*_latest.csv")) if SNAPSHOT_DIR.exists() else []
        if existing:
            return {"status": "skipped_cooldown", "files": len(existing)}

    if not _SNAPSHOT_LOCK.acquire(blocking=False):
        return {"status": "already_running"}

    summary = {}
    try:
        from backend.db import query_warehouse_records

        for cat in SNAPSHOT_CATEGORIES:
            try:
                rows = query_warehouse_records(category=cat, search_query="", limit=limit_per_cat)
                if rows:
                    out_file = SNAPSHOT_DIR / f"db_{cat}_latest.csv"
                    cnt = _write_csv_atomic(out_file, rows)
                    summary[cat] = cnt
            except Exception as e_cat:
                print(f"⚠️ [CSV Snapshot] Gagal ekspor kategori '{cat}': {e_cat}")

        _LAST_RUN_TS = time.time()
        print(f"✅ [CSV Snapshot] Selesai update {len(summary)} kategori: {summary}")
        return {"status": "ok", "categories": summary, "total_files": len(summary)}
    finally:
        _SNAPSHOT_LOCK.release()


def ensure_snapshots_if_empty(limit_per_cat: int = 500) -> bool:
    """Bangun snapshot otomatis hanya jika belum ada file snapshot di output_csv/supabase_export."""
    has_any = SNAPSHOT_DIR.exists() and any(SNAPSHOT_DIR.glob("*.csv"))
    if has_any:
        return False
    res = generate_bank_data_snapshots(limit_per_cat=limit_per_cat, force=True)
    return res.get("status") == "ok" and res.get("total_files", 0) > 0

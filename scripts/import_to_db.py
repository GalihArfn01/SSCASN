"""Import hasil scraper terbaru ke Neon Postgres.

Cara pakai:
    set DATABASE_URL=postgresql://user:pass@host/db?sslmode=require
    python scripts/import_to_db.py

Script ini membaca file terproses terbaru di storage/processed/, bukan
melakukan scraping ulang, sehingga bisa dijalankan ulang dengan aman.
"""

from __future__ import annotations

import argparse
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scraper.config import settings  # noqa: E402
from scraper.storage.db_store import PostgresStore  # noqa: E402


def latest_processed() -> Path:
    files = sorted(
        settings.PROCESSED_DIR.glob("formations_*.json.gz"),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    if not files:
        raise FileNotFoundError(
            f"Tidak ada data terproses di {settings.PROCESSED_DIR}. "
            "Jalankan scraper dulu."
        )
    return files[0]


def main() -> int:
    parser = argparse.ArgumentParser(description="Import data formasi ke Postgres")
    parser.add_argument("--dsn", default=None, help="DSN Postgres (default: DATABASE_URL)")
    parser.add_argument("--file", default=None, help="File .json.gz tertentu")
    args = parser.parse_args()

    path = Path(args.file) if args.file else latest_processed()
    manifest_path = settings.PROCESSED_DIR / settings.MANIFEST_FILENAME
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    with gzip.open(path, "rt", encoding="utf-8") as handle:
        records = json.load(handle)

    summary = {
        "status": "SUCCESS",
        "event_id": manifest["event_id"],
        "nama_event": manifest.get("nama_event"),
        "started_at": manifest.get("generated_at"),
        "finished_at": manifest.get("generated_at"),
        "fetched": len(records),
        "invalid": 0,
        "duplicates": 0,
        "error": None,
    }

    # Schema DDL sebaiknya lewat koneksi direct (bukan -pooler).
    dsn = args.dsn or settings.DATABASE_URL_UNPOOLED or settings.DATABASE_URL
    store = PostgresStore(dsn)
    stats = store.sync(records, summary)
    print(
        json.dumps(
            {"source": str(path), "records": len(records), **stats},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

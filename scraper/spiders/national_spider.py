"""Collector untuk Seleksi CASN Nasional 2026.

Jalankan dari root proyek:

    python -m scraper.spiders.national_spider
    python -m scraper.spiders.national_spider --limit 20 --dry-run
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scraper.config import settings  # noqa: E402
from scraper.pipelines.pipeline import run  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Ambil formasi Seleksi CASN Nasional 2026 dari SSCASN"
    )
    parser.add_argument(
        "--event-name",
        default=settings.TARGET_EVENT_NAME,
        help="Nama event yang dicari (default: %(default)s)",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Batasi jumlah record yang diproses (tidak menimpa manifest)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Jangan menulis file apa pun",
    )
    parser.add_argument(
        "--no-raw",
        action="store_true",
        help="Jangan menyimpan JSON mentah hasil unduhan",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Tampilkan log debug",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)-7s %(name)s: %(message)s",
    )
    summary = run(
        event_name=args.event_name,
        limit=args.limit,
        dry_run=args.dry_run,
        save_raw=not args.no_raw,
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["status"] == "SUCCESS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Penyimpanan raw JSON, data normalisasi, manifest, dan log.

File besar disimpan terkompresi (.json.gz) agar satu siklus sinkronisasi
tidak memakan ratusan MB. Manifest dan log tetap plain JSON.
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scraper.config import settings

logger = logging.getLogger(__name__)


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _atomic_gzip_json(path: Path, payload: Any) -> Path:
    import gzip

    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with gzip.open(temporary, "wt", encoding="utf-8", compresslevel=6) as handle:
        json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
    os.replace(temporary, path)
    return path


def _atomic_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
    os.replace(temporary, path)
    return path


def save_raw(event_id: str, payload: dict[str, Any], stamp: str) -> Path:
    path = settings.RAW_DIR / f"spf_{event_id}_{stamp}.json.gz"
    saved = _atomic_gzip_json(path, payload)
    logger.info("RAW disimpan: %s", saved)
    return saved


def save_processed(event_id: str, records: list[dict[str, Any]], stamp: str) -> Path:
    path = settings.PROCESSED_DIR / f"formations_{event_id}_{stamp}.json.gz"
    saved = _atomic_gzip_json(path, records)
    logger.info("DATA TERPROSES disimpan: %s (%d record)", saved, len(records))
    return saved


def manifest_path() -> Path:
    return settings.PROCESSED_DIR / settings.MANIFEST_FILENAME


def load_manifest() -> dict[str, Any] | None:
    path = manifest_path()
    if not path.exists():
        return None
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as exc:
        logger.warning("Manifest lama tidak dapat dibaca: %s", exc)
        return None


def build_manifest(
    event_id: str,
    nama_event: str,
    records: list[dict[str, Any]],
    stats: dict[str, Any],
    previous: dict[str, Any] | None = None,
) -> dict[str, Any]:
    record_map = {item["external_id"]: item["record_hash"] for item in records}
    generated_at = utc_iso()
    if previous and previous.get("records") == record_map:
        generated_at = previous.get("generated_at", generated_at)
    return {
        "event_id": event_id,
        "nama_event": nama_event,
        "generated_at": generated_at,
        "total_records": len(records),
        "records": record_map,
        "stats": stats,
    }


def save_manifest(manifest: dict[str, Any]) -> Path:
    return _atomic_json(manifest_path(), manifest)


def save_run_log(summary: dict[str, Any], stamp: str) -> Path:
    path = settings.LOG_DIR / f"sync_{stamp}.json"
    saved = _atomic_json(path, summary)
    line = (
        f"{summary.get('finished_at')} status={summary.get('status')} "
        f"event={summary.get('nama_event')} fetched={summary.get('fetched')} "
        f"valid={summary.get('valid')} invalid={summary.get('invalid')} "
        f"inserted={summary.get('inserted')} updated={summary.get('updated')} "
        f"unchanged={summary.get('unchanged')}\n"
    )
    with (settings.LOG_DIR / "scraper.log").open("a", encoding="utf-8") as handle:
        handle.write(line)
    logger.info("LOG disimpan: %s", saved)
    return saved

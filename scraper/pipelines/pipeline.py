"""Pipeline: discovery -> extraction -> validation -> normalization -> storage.

Fokus saat ini hanya event Seleksi CASN Nasional 2026.
"""

from __future__ import annotations

import logging
from typing import Any

from scraper.config import settings
from scraper.extractors.api_client import APIError, SSCASNClient
from scraper.processors.normalizer import normalize_record
from scraper.storage import json_store
from scraper.validators.formation import validate_dataset

logger = logging.getLogger(__name__)


class PipelineError(RuntimeError):
    """Raised saat pipeline dibatalkan demi menjaga data lama tetap aman."""


def _diff_with_previous(
    records: list[dict[str, Any]], event_id: str
) -> tuple[int, int, int]:
    previous = json_store.load_manifest()
    if not previous or previous.get("event_id") != event_id:
        return len(records), 0, 0

    old_hashes: dict[str, str] = previous.get("records") or {}
    inserted = updated = unchanged = 0
    for item in records:
        old = old_hashes.get(item["external_id"])
        if old is None:
            inserted += 1
        elif old != item["record_hash"]:
            updated += 1
        else:
            unchanged += 1
    return inserted, updated, unchanged


def run(
    *,
    event_name: str | None = None,
    limit: int | None = None,
    dry_run: bool = False,
    save_raw: bool = True,
) -> dict[str, Any]:
    stamp = json_store.utc_stamp()
    summary: dict[str, Any] = {
        "status": "RUNNING",
        "event_id": None,
        "nama_event": None,
        "started_at": json_store.utc_iso(),
        "finished_at": None,
        "fetched": 0,
        "valid": 0,
        "invalid": 0,
        "duplicates": 0,
        "inserted": 0,
        "updated": 0,
        "unchanged": 0,
        "partial": bool(limit),
        "dry_run": dry_run,
        "outputs": [],
        "error": None,
    }
    outputs: list[str] = []

    try:
        with SSCASNClient() as client:
            events = client.get_events()
            event = client.resolve_target_event(events, event_name)
            event_id = str(event["event_id"])
            payload = client.get_formations_payload(event_id)
            rows: list[dict[str, Any]] = payload["data"]

        summary["event_id"] = event_id
        summary["nama_event"] = event.get("nama_event")
        summary["fetched"] = len(rows)

        if save_raw and not dry_run:
            raw_payload = {
                "captured_at": json_store.utc_iso(),
                "endpoint": settings.FORMATION_ENDPOINT.format(event_id=event_id),
                "event": event,
                "payload": payload,
            }
            outputs.append(str(json_store.save_raw(event_id, raw_payload, stamp)))

        if limit is not None and limit >= 0:
            rows = rows[:limit]

        validation = validate_dataset(rows)
        summary["valid"] = len(validation.valid)
        summary["invalid"] = len(validation.invalid)
        if validation.unknown_fields:
            logger.warning(
                "Field baru dari sumber (belum dipetakan): %s",
                ", ".join(validation.unknown_fields),
            )
        if validation.invalid:
            logger.warning("Contoh record invalid: %s", validation.invalid[:3])

        if validation.invalid_ratio > settings.INVALID_THRESHOLD:
            raise PipelineError(
                f"Sebesar {validation.invalid_ratio:.1%} record gagal validasi "
                f"(ambang {settings.INVALID_THRESHOLD:.1%}); siklus dibatalkan"
            )

        fetched_at = json_store.utc_iso()
        records: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw in validation.valid:
            item = normalize_record(raw, fetched_at)
            identifier = item["external_id"]
            if identifier in seen:
                summary["duplicates"] += 1
                continue
            seen.add(identifier)
            records.append(item)

        if summary["duplicates"]:
            logger.warning("Duplikat id sumber ditemukan: %d", summary["duplicates"])

        inserted, updated, unchanged = _diff_with_previous(records, event_id)
        summary.update(
            inserted=inserted, updated=updated, unchanged=unchanged
        )

        stats = {
            "jenis_formasi": _count(records, "jenis_formasi"),
            "jenis_instansi": _count(records, "jenis_instansi"),
            "pendidikan": _count_flattened(records, "pendidikan"),
            "region_status": _count(records, "region_status"),
            "provinsi": _count(records, "provinsi"),
            "total_quota": sum(int(item.get("jumlah") or 0) for item in records),
        }

        if not dry_run and not limit:
            outputs.append(str(json_store.save_processed(event_id, records, stamp)))
            manifest = json_store.build_manifest(
                event_id,
                str(event.get("nama_event")),
                records,
                stats,
                previous=json_store.load_manifest(),
            )
            outputs.append(str(json_store.save_manifest(manifest)))
        elif limit:
            logger.info(
                "--limit dipakai: manifest dan data terproses tidak ditimpa"
            )

        summary["outputs"] = outputs
        summary["status"] = "SUCCESS"
        summary["stats"] = stats
    except (APIError, PipelineError, OSError, ValueError) as exc:
        summary["status"] = "FAILED"
        summary["error"] = str(exc)
        logger.error("Sinkronisasi gagal: %s", exc)
    finally:
        summary["finished_at"] = json_store.utc_iso()

    if not dry_run:
        summary["outputs"].append(str(json_store.save_run_log(summary, stamp)))

    return summary


def _count(records: list[dict[str, Any]], field: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for item in records:
        key = str(item.get(field) or "NULL")
        result[key] = result.get(key, 0) + 1
    return dict(sorted(result.items(), key=lambda pair: -pair[1]))


def _count_flattened(records: list[dict[str, Any]], field: str) -> dict[str, int]:
    result: dict[str, int] = {}
    for item in records:
        for value in item.get(field) or []:
            key = str(value)
            result[key] = result.get(key, 0) + 1
    return dict(sorted(result.items(), key=lambda pair: -pair[1]))

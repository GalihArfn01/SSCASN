"""Penyimpanan hasil normalisasi ke Neon Postgres.

Semua perubahan terjadi dalam satu transaksi. Record yang tidak muncul pada satu siklus
sinkronisasi sengaja tidak dihapus (PRD 5.8).
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

import psycopg

from scraper.config import settings
from scraper.processors.region_resolver import load_entries

logger = logging.getLogger(__name__)


def _timestamp(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _chunks(items: list[Any], size: int = 1000) -> Iterable[list[Any]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


class PostgresStore:
    def __init__(self, dsn: str | None = None) -> None:
        self.dsn = dsn or settings.DATABASE_URL
        if not self.dsn:
            raise ValueError(
                "DATABASE_URL belum diset. Contoh: postgresql://user:pass@host/db?sslmode=require"
            )

    def init_schema(self, cursor: psycopg.Cursor) -> None:
        sql = Path(settings.SCHEMA_PATH).read_text(encoding="utf-8")
        cursor.execute(sql)

    def sync(
        self, records: list[dict[str, Any]], summary: dict[str, Any]
    ) -> dict[str, int]:
        event_id = summary.get("event_id")
        nama_event = summary.get("nama_event") or "Seleksi CASN"
        if not event_id:
            raise ValueError("summary tidak memiliki event_id")

        stats = {"inserted": 0, "updated": 0, "unchanged": 0}
        with psycopg.connect(self.dsn) as connection:
            with connection.cursor() as cursor:
                self.init_schema(cursor)

                cursor.execute(
                    """
                    INSERT INTO events (event_id, nama_event) VALUES (%s, %s)
                    ON CONFLICT (event_id) DO UPDATE SET nama_event = EXCLUDED.nama_event
                    """,
                    (event_id, nama_event),
                )

                self._upsert_regions(cursor)
                institution_ids = self._upsert_institutions(cursor, records)
                position_ids = self._upsert_positions(cursor, records)
                self._upsert_jobdescriptions(cursor, records)
                self._upsert_requirements(cursor, records)

                cursor.execute("SELECT external_id, record_hash FROM formations")
                existing = dict(cursor.fetchall())

                changed: list[str] = []
                formation_rows: list[tuple[Any, ...]] = []
                for record in records:
                    identifier = record["external_id"]
                    if existing.get(identifier) == record["record_hash"]:
                        stats["unchanged"] += 1
                        continue
                    formation_rows.append(self._formation_row(
                        record, event_id, institution_ids, position_ids
                    ))
                    changed.append(identifier)
                    if identifier in existing:
                        stats["updated"] += 1
                    else:
                        stats["inserted"] += 1

                if formation_rows:
                    for batch in _chunks(formation_rows):
                        cursor.executemany(
                            """
                            INSERT INTO formations (
                                external_id, event_id, rekrutmen_id, institution_id,
                                position_id, formation_name, formation_type, unit_name,
                                lokasi_formasi, total_quota, qualification_description,
                                pendidikan_group, pendidikan_list, is_disabilitas,
                                is_butuh_str, usia_min, usia_max, penghasilan_min,
                                penghasilan_max, jobdesc_sha, source_url, source_status,
                                record_hash, last_synced_at, fetched_at, search_document,
                                updated_at
                            ) VALUES (
                                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, now()
                            )
                            ON CONFLICT (external_id) DO UPDATE SET
                                event_id = EXCLUDED.event_id,
                                rekrutmen_id = EXCLUDED.rekrutmen_id,
                                institution_id = EXCLUDED.institution_id,
                                position_id = EXCLUDED.position_id,
                                formation_name = EXCLUDED.formation_name,
                                formation_type = EXCLUDED.formation_type,
                                unit_name = EXCLUDED.unit_name,
                                lokasi_formasi = EXCLUDED.lokasi_formasi,
                                total_quota = EXCLUDED.total_quota,
                                qualification_description = EXCLUDED.qualification_description,
                                pendidikan_group = EXCLUDED.pendidikan_group,
                                pendidikan_list = EXCLUDED.pendidikan_list,
                                is_disabilitas = EXCLUDED.is_disabilitas,
                                is_butuh_str = EXCLUDED.is_butuh_str,
                                usia_min = EXCLUDED.usia_min,
                                usia_max = EXCLUDED.usia_max,
                                penghasilan_min = EXCLUDED.penghasilan_min,
                                penghasilan_max = EXCLUDED.penghasilan_max,
                                jobdesc_sha = EXCLUDED.jobdesc_sha,
                                source_url = EXCLUDED.source_url,
                                source_status = EXCLUDED.source_status,
                                record_hash = EXCLUDED.record_hash,
                                last_synced_at = EXCLUDED.last_synced_at,
                                fetched_at = EXCLUDED.fetched_at,
                                search_document = EXCLUDED.search_document,
                                updated_at = now()
                            """,
                            batch,
                        )

                self._replace_children(cursor, changed, records)

                cursor.execute(
                    """
                    INSERT INTO sync_logs (
                        sync_type, started_at, completed_at, status, total_fetched,
                        total_inserted, total_updated, total_unchanged, total_failed,
                        total_duplicates, error_message
                    ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (
                        "automatic" if summary.get("status") == "SUCCESS" else "manual",
                        _timestamp(summary.get("started_at")),
                        _timestamp(summary.get("finished_at")),
                        summary.get("status"),
                        summary.get("fetched", 0),
                        stats["inserted"],
                        stats["updated"],
                        stats["unchanged"],
                        summary.get("invalid", 0),
                        summary.get("duplicates", 0),
                        summary.get("error"),
                    ),
                )

        logger.info(
            "DB sinkron: inserted=%d updated=%d unchanged=%d",
            stats["inserted"],
            stats["updated"],
            stats["unchanged"],
        )
        return stats

    def _upsert_regions(self, cursor: psycopg.Cursor) -> None:
        rows = [
            (entry.kode, entry.nama, int(entry.level), entry.parent_code or None, entry.nama_normalized)
            for entry in load_entries()
        ]
        for batch in _chunks(rows):
            cursor.executemany(
                """
                INSERT INTO regions (kode, nama, level, parent_code, nama_normalized)
                VALUES (%s,%s,%s,%s,%s)
                ON CONFLICT (kode) DO UPDATE SET
                    nama = EXCLUDED.nama,
                    level = EXCLUDED.level,
                    parent_code = EXCLUDED.parent_code,
                    nama_normalized = EXCLUDED.nama_normalized
                """,
                batch,
            )

    @staticmethod
    def _upsert_institutions(
        cursor: psycopg.Cursor, records: list[dict[str, Any]]
    ) -> dict[str, int]:
        names = sorted({str(record.get("instansi") or "") for record in records} - {""})
        for batch in _chunks([(name, "PUSAT") for name in names]):
            cursor.executemany(
                """
                INSERT INTO institutions (nama, jenis_instansi) VALUES (%s, %s)
                ON CONFLICT (nama) DO NOTHING
                """,
                batch,
            )
        cursor.execute("SELECT id, nama FROM institutions")
        return {nama: identifier for identifier, nama in cursor.fetchall()}

    @staticmethod
    def _upsert_positions(
        cursor: psycopg.Cursor, records: list[dict[str, Any]]
    ) -> dict[str, int]:
        pairs = sorted(
            {
                (str(record.get("jabatan_kode") or ""), str(record.get("nama_jabatan") or ""))
                for record in records
            }
            - {("", "")}
        )
        for batch in _chunks(pairs):
            cursor.executemany(
                """
                INSERT INTO positions (kode, nama) VALUES (%s, %s)
                ON CONFLICT (kode) DO UPDATE SET nama = EXCLUDED.nama
                """,
                batch,
            )
        cursor.execute("SELECT id, kode FROM positions")
        return {kode: identifier for identifier, kode in cursor.fetchall()}

    @staticmethod
    def _upsert_jobdescriptions(
        cursor: psycopg.Cursor, records: list[dict[str, Any]]
    ) -> None:
        rows = {
            (_sha256(text), text)
            for record in records
            if (text := record.get("jobdesc"))
        }
        for batch in _chunks(sorted(rows)):
            cursor.executemany(
                """
                INSERT INTO job_descriptions (sha256, description) VALUES (%s, %s)
                ON CONFLICT (sha256) DO NOTHING
                """,
                batch,
            )

    @staticmethod
    def _upsert_requirements(
        cursor: psycopg.Cursor, records: list[dict[str, Any]]
    ) -> None:
        rows: dict[str, tuple[str, str, int]] = {}
        for record in records:
            for item in record.get("persyaratan") or []:
                if not isinstance(item, dict) or not item.get("id"):
                    continue
                rows[str(item["id"])] = (
                    str(item["id"]),
                    str(item.get("nama") or ""),
                    int(item.get("mandatory") or 0),
                )
        for batch in _chunks(sorted(rows.values())):
            cursor.executemany(
                """
                INSERT INTO requirements (id, nama, mandatory) VALUES (%s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    nama = EXCLUDED.nama, mandatory = EXCLUDED.mandatory
                """,
                batch,
            )

    @staticmethod
    def _formation_row(
        record: dict[str, Any],
        event_id: str,
        institution_ids: dict[str, int],
        position_ids: dict[str, int],
    ) -> tuple[Any, ...]:
        search_parts = [
            record.get("nama_jabatan"),
            record.get("instansi"),
            record.get("unit_name"),
            record.get("lokasi_formasi"),
            record.get("group_pendidikan"),
            record.get("nama_pendidikan"),
            record.get("jabatan_kode"),
            record.get("jenis_formasi"),
        ]
        jobdesc = record.get("jobdesc")
        return (
            record["external_id"],
            event_id,
            record.get("rekrutmen_id"),
            institution_ids.get(str(record.get("instansi") or "")),
            position_ids.get(str(record.get("jabatan_kode") or "")),
            record.get("formation_name"),
            record.get("jenis_formasi"),
            record.get("unit_name"),
            record.get("lokasi_formasi"),
            int(record.get("jumlah") or 0),
            record.get("nama_pendidikan"),
            record.get("group_pendidikan"),
            psycopg.types.json.Jsonb(record.get("pendidikan") or []),
            record.get("is_disabilitas"),
            record.get("is_butuh_str"),
            record.get("usia_min"),
            record.get("usia_max"),
            record.get("penghasilan_min"),
            record.get("penghasilan_max"),
            _sha256(jobdesc) if jobdesc else None,
            record.get("source_url"),
            record.get("source_status") or "ACTIVE",
            record["record_hash"],
            _timestamp(record.get("last_synced_at")),
            _timestamp(record.get("fetched_at")),
            " ".join(str(part) for part in search_parts if part),
        )

    @staticmethod
    def _replace_children(
        cursor: psycopg.Cursor,
        changed: list[str],
        records: list[dict[str, Any]],
    ) -> None:
        if not changed:
            return
        changed_set = set(changed)
        for table in ("formation_educations", "formation_locations", "formation_requirements"):
            cursor.execute(
                f"DELETE FROM {table} WHERE formation_id = ANY(%s)",
                (changed,),
            )

        education_rows: list[tuple[Any, ...]] = []
        location_rows: list[tuple[Any, ...]] = []
        requirement_rows: list[tuple[str, str]] = []
        for record in records:
            identifier = record["external_id"]
            if identifier not in changed_set:
                continue
            for item in record.get("educations") or []:
                education_rows.append(
                    (
                        identifier,
                        item.get("jenjang") or "",
                        item.get("jurusan") or "",
                        item.get("major_normalized") or "",
                        bool(item.get("is_wildcard")),
                    )
                )
            for code in {
                record.get("kabupaten_kota_code"),
                record.get("provinsi_code"),
            } - {None, ""}:
                location_rows.append((identifier, str(code), record.get("lokasi_formasi")))
            for item in record.get("persyaratan") or []:
                if isinstance(item, dict) and item.get("id"):
                    requirement_rows.append((identifier, str(item["id"])))

        for table, rows, sql in (
            (
                "formation_educations",
                education_rows,
                "INSERT INTO formation_educations "
                "(formation_id, education_level, jurusan, major_normalized, is_wildcard) "
                "VALUES (%s,%s,%s,%s,%s)",
            ),
            (
                "formation_locations",
                location_rows,
                "INSERT INTO formation_locations "
                "(formation_id, region_code, raw_segment) VALUES (%s,%s,%s) "
                "ON CONFLICT DO NOTHING",
            ),
            (
                "formation_requirements",
                requirement_rows,
                "INSERT INTO formation_requirements "
                "(formation_id, requirement_id) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            ),
        ):
            for batch in _chunks(rows):
                cursor.executemany(sql, batch)

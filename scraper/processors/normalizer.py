"""Normalisasi data ke format yang siap disimpan ke MySQL / Meilisearch.

Aturan pemecahan teks mengikuti parser resmi portal SSCASN:
pemisah ``|`` dan ``/`` hanya diproses ketika berada di luar tanda kurung.
Wildcard jurusan resmi adalah ``SEMUA JURUSAN``.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import Any

from scraper.config import settings
from scraper.processors.region_resolver import RegionResolver

_resolver = RegionResolver()

JENJANG_MAP: dict[str, str] = {
    "SLTA": "SMA",
    "SMA": "SMA",
    "SLTA KEGURUAN": "SMA",
    "SLTA KEJURUAN": "SMK",
    "SMK": "SMK",
    "D-I": "D1",
    "D1": "D1",
    "DIPLOMA I": "D1",
    "D-II": "D2",
    "D2": "D2",
    "DIPLOMA II": "D2",
    "D-III": "D3",
    "D3": "D3",
    "DIPLOMA III": "D3",
    "D-IV": "D4",
    "D4": "D4",
    "DIPLOMA IV": "D4",
    "S-1": "S1",
    "S1": "S1",
    "SARJANA": "S1",
    "S-2": "S2",
    "S2": "S2",
    "MAGISTER": "S2",
    "S-3": "S3",
    "S3": "S3",
    "DOKTOR": "S3",
    "PROFESI": "PROFESI",
    "SUBSPESIALIS": "SUBSPESIALIS",
}

WILDCARD = "SEMUA JURUSAN"


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    return " ".join(text.split()).upper()


def split_qualified(value: Any, separators: tuple[str, ...] = ("|", "/")) -> list[str]:
    """Pecah teks pada separator di luar tanda kurung."""
    if value is None:
        return []
    text = str(value)
    parts: list[str] = []
    buffer: list[str] = []
    depth = 0
    for char in text:
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        if char in separators and depth == 0:
            parts.append("".join(buffer).strip())
            buffer = []
        else:
            buffer.append(char)
    parts.append("".join(buffer).strip())
    return [part for part in parts if part]


def map_jenjang(value: str) -> str | None:
    text = normalize_text(value)
    if not text:
        return None
    if text in JENJANG_MAP:
        return JENJANG_MAP[text]
    for key, canonical in JENJANG_MAP.items():
        if text.startswith(key + " "):
            return canonical
    return text


def parse_education(raw_group: Any, raw_majors: Any) -> dict[str, Any]:
    jenjang: list[str] = []
    for token in split_qualified(raw_group):
        canonical = map_jenjang(token)
        if canonical and canonical not in jenjang:
            jenjang.append(canonical)

    educations: list[dict[str, Any]] = []
    for raw in split_qualified(raw_majors):
        normalized = normalize_text(raw)
        pieces = normalized.split(" ", 1)
        raw_jenjang = pieces[0]
        jurusan = pieces[1] if len(pieces) > 1 else ""
        educations.append(
            {
                "jenjang": map_jenjang(raw_jenjang),
                "jurusan": jurusan,
                "major_normalized": normalized,
                "is_wildcard": normalized == WILDCARD or jurusan == WILDCARD,
                "raw": raw,
            }
        )
    return {
        "group_pendidikan": str(raw_group) if raw_group is not None else None,
        "nama_pendidikan": str(raw_majors) if raw_majors is not None else None,
        "pendidikan": jenjang,
        "educations": educations,
    }


def parse_location(raw: Any) -> dict[str, Any]:
    """Lokasi teks bebas dipetakan ke kamus Kemendagri; NULL bila tidak ada."""
    segments = split_qualified(raw, separators=("|",))
    if len(segments) >= 3:
        unit_name = " | ".join(segments[2:])
    elif len(segments) == 2:
        unit_name = segments[1]
    else:
        unit_name = None

    region = _resolver.resolve(raw, segments)
    return {
        "lokasi_formasi": str(raw) if raw is not None else None,
        "lokasi_segments": segments,
        "unit_name": unit_name,
        **region,
    }


def derive_institution_type(instansi: Any) -> str:
    text = normalize_text(instansi)
    if text.startswith(
        ("PEMERINTAH PROVINSI", "PEMERINTAH KABUPATEN", "PEMERINTAH KOTA", "DINAS ")
    ):
        return "DAERAH"
    return "PUSAT"


def normalize_bool(value: Any) -> bool | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    text = normalize_text(value)
    if text in {"1", "TRUE", "YA", "IYA"}:
        return True
    if text in {"0", "FALSE", "TIDAK", "TIDAK ADA"}:
        return False
    return None


def record_hash(record: dict[str, Any]) -> str:
    """Hash field bisnis untuk deteksi perubahan antar siklus sinkronisasi."""
    comparable = {
        "id": record.get("id"),
        "event_id": record.get("event_id"),
        "instansi": record.get("instansi"),
        "rekrutmen_id": record.get("rekrutmen_id"),
        "jabatan_kode": record.get("jabatan_kode"),
        "nama_jabatan": record.get("nama_jabatan"),
        "jenis_formasi": record.get("jenis_formasi"),
        "jumlah": record.get("jumlah"),
        "group_pendidikan": record.get("group_pendidikan"),
        "nama_pendidikan": record.get("nama_pendidikan"),
        "lokasi_formasi": record.get("lokasi_formasi"),
        "usia_min": record.get("usia_min"),
        "usia_max": record.get("usia_max"),
        "jobdesc": record.get("jobdesc"),
        "penghasilan_min": record.get("penghasilan_min"),
        "penghasilan_max": record.get("penghasilan_max"),
        "persyaratan": [
            {"id": item.get("id"), "nama": item.get("nama"), "mandatory": item.get("mandatory")}
            for item in (record.get("persyaratan") or [])
            if isinstance(item, dict)
        ],
    }
    encoded = json.dumps(
        comparable, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def normalize_record(record: dict[str, Any], fetched_at: str) -> dict[str, Any]:
    education = parse_education(
        record.get("group_pendidikan"), record.get("nama_pendidikan")
    )
    location = parse_location(record.get("lokasi_formasi"))

    normalized = {
        "external_id": str(record["id"]),
        "event_id": record.get("event_id"),
        "nama_event": record.get("nama_event"),
        "rekrutmen_id": record.get("rekrutmen_id"),
        "instansi": record.get("instansi"),
        "jenis_instansi": derive_institution_type(record.get("instansi")),
        "jenis_pengadaan": record.get("jenis_pengadaan"),
        "jenis_formasi": record.get("jenis_formasi"),
        "periode": record.get("periode"),
        "jabatan_kode": record.get("jabatan_kode"),
        "nama_jabatan": record.get("nama_jabatan"),
        "formation_name": record.get("nama_jabatan"),
        **location,
        **education,
        "is_disabilitas": normalize_bool(record.get("is_disabilitas")),
        "is_butuh_str": normalize_bool(record.get("is_butuh_str")),
        "jumlah": record.get("jumlah"),
        "usia_min": record.get("usia_min"),
        "usia_max": record.get("usia_max"),
        "jobdesc": record.get("jobdesc"),
        "penghasilan_min": record.get("penghasilan_min"),
        "penghasilan_max": record.get("penghasilan_max"),
        "persyaratan": record.get("persyaratan") or [],
        "source_url": settings.SOURCE_URL_FALLBACK,
        "source_status": "ACTIVE",
        "last_synced_at": fetched_at,
        "fetched_at": fetched_at,
    }
    # Hash dihitung dari data sumber, bukan field turunan, agar perubahan
    # parser tidak dianggap sebagai perubahan data sumber.
    normalized["record_hash"] = record_hash(record)
    return normalized

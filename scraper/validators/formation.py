"""Validasi record formasi mentah.

Validasi bersifat non-destruktif: record yang bermasalah dikumpulkan dalam
laporan, tidak langsung menggagalkan seluruh siklus (kecuali melebihi ambang).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

REQUIRED_FIELDS = (
    "id",
    "event_id",
    "instansi",
    "nama_jabatan",
    "jenis_pengadaan",
    "jenis_formasi",
    "lokasi_formasi",
    "jumlah",
)

NUMERIC_FIELDS = ("jumlah", "usia_min", "usia_max", "periode")

OPTIONAL_FIELDS = (
    "nama_event",
    "rekrutmen_id",
    "group_pendidikan",
    "nama_pendidikan",
    "jobdesc",
    "penghasilan_min",
    "penghasilan_max",
    "is_butuh_str",
    "is_disabilitas",
    "jabatan_kode",
    "persyaratan",
)

EXPECTED_FIELDS = set(REQUIRED_FIELDS) | set(OPTIONAL_FIELDS) | set(NUMERIC_FIELDS)


@dataclass
class ValidationResult:
    total: int = 0
    valid: list[dict[str, Any]] = field(default_factory=list)
    invalid: list[dict[str, Any]] = field(default_factory=list)
    unknown_fields: list[str] = field(default_factory=list)

    @property
    def invalid_ratio(self) -> float:
        return len(self.invalid) / self.total if self.total else 0.0


def validate_record(record: Any, index: int) -> list[str]:
    issues: list[str] = []
    if not isinstance(record, dict):
        return [f"[{index}] record bukan objek JSON"]

    for name in REQUIRED_FIELDS:
        value = record.get(name)
        if value is None or (isinstance(value, str) and not value.strip()):
            issues.append(f"[{index}] field wajib kosong: {name}")

    identifier = record.get("id")
    if identifier is not None and len(str(identifier)) != 36:
        issues.append(f"[{index}] id bukan UUID 36 karakter: {identifier!r}")

    for name in NUMERIC_FIELDS:
        value = record.get(name)
        if value is not None and not isinstance(value, (int, float)):
            issues.append(f"[{index}] {name} bukan angka: {value!r}")

    quota = record.get("jumlah")
    if isinstance(quota, (int, float)) and quota < 0:
        issues.append(f"[{index}] jumlah kebutuhan negatif: {quota}")

    requirements = record.get("persyaratan")
    if requirements is not None and not isinstance(requirements, list):
        issues.append(f"[{index}] persyaratan bukan array")

    return issues


def validate_dataset(rows: list[Any]) -> ValidationResult:
    result = ValidationResult(total=len(rows))
    for index, record in enumerate(rows):
        issues = validate_record(record, index)
        if issues:
            result.invalid.append(
                {
                    "index": index,
                    "id": record.get("id") if isinstance(record, dict) else None,
                    "issues": issues,
                }
            )
        else:
            result.valid.append(record)

    for record in rows:
        if isinstance(record, dict):
            for name in record:
                if name not in EXPECTED_FIELDS and name not in result.unknown_fields:
                    result.unknown_fields.append(name)
    return result

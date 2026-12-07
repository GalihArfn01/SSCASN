"""Resolver wilayah memakai kamus kode wilayah Kemendagri.

Kamus: scraper/config/wilayah_kemendagri.csv (38 provinsi + 514 kab/kota).
Sumber: cahyadsn/wilayah (MIT), Kepmendagri No. 300.2.2-2138 Tahun 2025.

Record yang lokasinya tidak menyebut wilayah dibiarkan NULL. Kita tidak
menebak provinsi dari nama instansi.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

KAMUS_PATH = Path(__file__).resolve().parents[1] / "config" / "wilayah_kemendagri.csv"


def upper_collapse(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    return " ".join(text.split()).upper()


@dataclass(frozen=True)
class RegionEntry:
    kode: str
    nama: str
    level: str
    parent_code: str
    nama_normalized: str


@lru_cache(maxsize=1)
def load_entries(path: str = str(KAMUS_PATH)) -> tuple[RegionEntry, ...]:
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        return tuple(
            RegionEntry(
                kode=row["kode"],
                nama=row["nama"],
                level=row["level"],
                parent_code=row["parent_code"],
                nama_normalized=row["nama_normalized"],
            )
            for row in csv.DictReader(handle)
        )


class RegionResolver:
    def __init__(self, path: str | Path | None = None) -> None:
        entries = load_entries(str(path) if path else str(KAMUS_PATH))
        self.provinces = [entry for entry in entries if entry.level == "1"]
        self.regencies = [entry for entry in entries if entry.level == "2"]
        self.prov_by_code = {entry.kode: entry for entry in self.provinces}

        self.regency_tokens: dict[str, list[RegionEntry]] = {}
        for entry in self.regencies:
            for token in {upper_collapse(entry.nama), entry.nama_normalized}:
                if token:
                    self.regency_tokens.setdefault(token, []).append(entry)

        self.province_tokens: dict[str, list[RegionEntry]] = {}
        for entry in self.provinces:
            for token in {upper_collapse(entry.nama), entry.nama_normalized}:
                if token:
                    self.province_tokens.setdefault(token, []).append(entry)

        self.regency_pattern = self._compile(self.regency_tokens)
        self.province_pattern = self._compile(self.province_tokens)

    @staticmethod
    def _compile(tokens: dict[str, list[RegionEntry]]) -> re.Pattern[str] | None:
        if not tokens:
            return None
        ordered = sorted(tokens, key=len, reverse=True)
        alternatives = "|".join(re.escape(token) for token in ordered)
        return re.compile(r"(?<![A-Z0-9])(" + alternatives + r")(?![A-Z0-9])")

    def _pick(
        self,
        token: str,
        text: str,
        start: int,
        tokens: dict[str, list[RegionEntry]],
    ) -> RegionEntry | None:
        candidates = tokens.get(token, [])
        if not candidates:
            return None
        if len(candidates) == 1:
            return candidates[0]

        # Bedakan "Kabupaten Tasikmalaya" dan "Kota Tasikmalaya" dari
        # kata sebelum nama yang cocok.
        prefix = upper_collapse(text[max(0, start - 24) : start])
        if "KABUPATEN" in prefix or "KAB." in prefix:
            filtered = [
                entry
                for entry in candidates
                if upper_collapse(entry.nama).startswith("KABUPATEN")
            ]
            if len(filtered) == 1:
                return filtered[0]
        if "KOTA" in prefix:
            filtered = [
                entry
                for entry in candidates
                if upper_collapse(entry.nama).startswith("KOTA")
            ]
            if len(filtered) == 1:
                return filtered[0]

        # Nama sama (mis. "Tasikmalaya") tanpa awalan tidak bisa diputuskan
        # kab/kotanya; jangan menebak.
        return None

    def resolve(self, lokasi_formasi: Any, segments: list[str] | None = None) -> dict[str, Any]:
        raw = " | ".join(segments) if segments else str(lokasi_formasi or "")
        text = upper_collapse(raw)
        result: dict[str, Any] = {
            "provinsi": None,
            "provinsi_code": None,
            "kabupaten_kota": None,
            "kabupaten_kota_code": None,
            "region_status": "TIDAK_DISEBUTKAN",
            "region_match": None,
        }
        if not text:
            return result

        if self.regency_pattern:
            match = self.regency_pattern.search(text)
            if match:
                token = match.group(1)
                prefix = upper_collapse(text[max(0, match.start() - 24) : match.start()])

                # "Jambi", "Gorontalo", dll adalah nama provinsi sekaligus
                # nama kota. Tanpa awalan eksplisit, pilih provinsi saja.
                if token in self.province_tokens and not any(
                    word in prefix for word in ("KOTA", "KABUPATEN", "KAB.")
                ):
                    province = self._pick(
                        token, text, match.start(), self.province_tokens
                    )
                    if province:
                        result.update(
                            provinsi=province.nama,
                            provinsi_code=province.kode,
                            region_status="PROVINSI",
                            region_match=token,
                        )
                        return result

                entry = self._pick(token, text, match.start(), self.regency_tokens)
                if entry:
                    province = self.prov_by_code.get(entry.parent_code)
                    result.update(
                        provinsi=province.nama if province else None,
                        provinsi_code=entry.parent_code,
                        kabupaten_kota=entry.nama,
                        kabupaten_kota_code=entry.kode,
                        region_status="KABUPATEN_KOTA",
                        region_match=match.group(1),
                    )
                    return result

                # Nama kab/kota ambigu: jika semua kandidat satu provinsi,
                # provinsinya tetap dipakai tanpa menebak kab/kotanya.
                candidates = self.regency_tokens.get(token, [])
                parents = {item.parent_code for item in candidates}
                if len(parents) == 1:
                    province = self.prov_by_code.get(next(iter(parents)))
                    if province:
                        result.update(
                            provinsi=province.nama,
                            provinsi_code=province.kode,
                            region_status="PROVINSI",
                            region_match=token,
                        )
                        return result

        if self.province_pattern:
            match = self.province_pattern.search(text)
            if match:
                entry = self._pick(match.group(1), text, match.start(), self.province_tokens)
                if entry:
                    result.update(
                        provinsi=entry.nama,
                        provinsi_code=entry.kode,
                        region_status="PROVINSI",
                        region_match=match.group(1),
                    )
        return result

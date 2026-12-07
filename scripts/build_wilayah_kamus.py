"""Bangun kamus wilayah ringkas dari dump SQL Kemendagri.

Sumber: https://github.com/cahyadsn/wilayah (MIT), db/wilayah.sql,
Kepmendagri No. 300.2.2-2138 Tahun 2025.

Cara pakai:
    python scripts/build_wilayah_kamus.py

Output: scraper/config/wilayah_kemendagri.csv (38 provinsi + 514 kab/kota).
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "storage" / "reference" / "wilayah_kemendagri_sumber.sql"
OUTPUT = ROOT / "scraper" / "config" / "wilayah_kemendagri.csv"

ROW = re.compile(r"^\('([0-9.]+)','((?:[^']|'')*)'\),?$")
PREFIXES = (
    "KABUPATEN ADMINISTRASI ",
    "KOTA ADMINISTRASI ",
    "KABUPATEN ",
    "KOTA ",
    "KAB. ",
)
ALIASES = {
    "DAERAH KHUSUS IBUKOTA JAKARTA": "DKI JAKARTA",
    "DAERAH ISTIMEWA YOGYAKARTA": "DI YOGYAKARTA",
}


def normalize(name: str) -> str:
    text = " ".join(name.replace("''", "'").upper().split())
    for prefix in PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    return ALIASES.get(text, text)


def main() -> None:
    rows: list[dict[str, str]] = []
    with SOURCE.open("r", encoding="utf-8") as handle:
        for line in handle:
            match = ROW.match(line.strip())
            if not match:
                continue
            code, name = match.group(1), match.group(2).replace("''", "'")
            dots = code.count(".")
            if dots == 0:
                level, parent = "1", ""
            elif dots == 1:
                level, parent = "2", code.split(".")[0]
            else:
                continue
            rows.append(
                {
                    "kode": code,
                    "nama": name,
                    "level": level,
                    "parent_code": parent,
                    "nama_normalized": normalize(name),
                }
            )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["kode", "nama", "level", "parent_code", "nama_normalized"],
        )
        writer.writeheader()
        writer.writerows(rows)

    provinsi = sum(1 for row in rows if row["level"] == "1")
    kabkota = sum(1 for row in rows if row["level"] == "2")
    print(f"Kamus ditulis: {OUTPUT} ({provinsi} provinsi, {kabkota} kab/kota)")


if __name__ == "__main__":
    main()

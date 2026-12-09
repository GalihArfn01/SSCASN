import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env.local")
os.environ["DATABASE_URL"] = (
    os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL") or ""
)

sys.path.insert(0, str(ROOT / "api"))
import index  # noqa: E402

with index._connect() as conn, conn.cursor() as cur:
    options = index.filters(cur)
    for key, values in options.items():
        print(key, ":", len(values))
        print("   sample:", values[:3])

    print("\n-- search tanpa filter --")
    result = index.search(cur, {"limit": "3", "offset": "0"})
    print("total:", result["total"])
    for row in result["results"]:
        print("  ", row["nama_jabatan"], "|", row["instansi"], "|", row["lokasi_formasi"][:60])

    print("\n-- filter jabatan --")
    jabatan = options["jabatan"][0]
    result = index.search(cur, {"jabatan": jabatan, "limit": "3"})
    print("jabatan:", jabatan, "total:", result["total"])
    for row in result["results"]:
        print("  ", row["nama_jabatan"])

    print("\n-- filter lokasi --")
    lokasi = options["lokasi"][0]
    result = index.search(cur, {"lokasi": lokasi, "limit": "3"})
    print("lokasi:", lokasi, "total:", result["total"])

    print("\n-- filter jenis --")
    for jenis in options["jenis_formasi"]:
        result = index.search(cur, {"jenis_formasi": jenis, "limit": "1"})
        print("  ", jenis, "total:", result["total"])

    print("\n-- filter pendidikan --")
    for pendidikan in options["pendidikan"][:3]:
        result = index.search(cur, {"nama_pendidikan": pendidikan, "limit": "1"})
        print("  ", pendidikan, "total:", result["total"])

    print("\n-- multi jabatan (OR dalam satu filter) --")
    jabatan_a, jabatan_b = options["jabatan"][0], options["jabatan"][1]
    total_a = index.search(cur, {"jabatan": jabatan_a, "limit": "1"})["total"]
    total_b = index.search(cur, {"jabatan": jabatan_b, "limit": "1"})["total"]
    total_multi = index.search(cur, {"jabatan": [jabatan_a, jabatan_b], "limit": "1"})["total"]
    print("  ", jabatan_a, "=", total_a)
    print("  ", jabatan_b, "=", total_b)
    print("   gabungan =", total_multi, "(maks", total_a + total_b, ")")

    print("\n-- multi pendidikan --")
    pendidikan_duo = options["pendidikan"][:2]
    totals = [
        index.search(cur, {"nama_pendidikan": value, "limit": "1"})["total"]
        for value in pendidikan_duo
    ]
    total_multi = index.search(
        cur, {"nama_pendidikan": pendidikan_duo, "limit": "1"}
    )["total"]
    print("  ", pendidikan_duo, "=", totals, "gabungan =", total_multi)

    print("\n-- kombinasi multi jabatan + multi pendidikan --")
    combined = index.search(
        cur,
        {
            "jabatan": [jabatan_a, jabatan_b],
            "nama_pendidikan": pendidikan_duo,
            "limit": "2",
        },
    )
    print("   total:", combined["total"], "rows:", len(combined["results"]))

    print("\n-- detail --")
    first = index.search(cur, {"limit": "1"})["results"][0]
    detail = index.detail(cur, first["external_id"])
    print("  ", detail["nama_jabatan"], "| event:", detail.get("nama_event"))
    print("   usia:", detail.get("usia_min"), detail.get("usia_max"))
    print("   gaji:", detail.get("penghasilan_min"), detail.get("penghasilan_max"))
    print("   requirements:", len(detail.get("requirements") or []))

import json
import urllib.request
from pathlib import Path

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36"
    )
}
EVENT = "01a1f6d0-b9de-7098-8ffc-ea929f5ad285"
CACHE = Path(r"C:\Users\Desktop\AppData\Local\Temp\opencode\spf-cache.json")

if not CACHE.exists():
    url = f"https://api-rekrutmen.bkn.go.id/portal/api/spf/{EVENT}"
    print("fetch", url)
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=180).read()
    CACHE.write_bytes(data)
    print("bytes", len(data))

payload = json.loads(CACHE.read_text(encoding="utf-8"))
rows = payload.get("data") or []
print("records:", len(rows), "error:", payload.get("error"))

targets = {
    "54823482-b7f9-4281-b18b-31fce9dfc2b1": "MA penelaah",
    "00261547-6a04-4ea1-adc5-eb20c1e42ddc": "BGN penelaah",
}
for row in rows:
    if row.get("id") in targets:
        print("\n==", targets[row["id"]], "==")
        for key in (
            "id",
            "nama_jabatan",
            "nama_instansi",
            "nama_pendidikan",
            "lokasi_formasi",
            "jenis_formasi",
            "jumlah",
            "usia_min",
            "usia_max",
            "penghasilan_min",
            "penghasilan_max",
        ):
            print(f"  {key}: {row.get(key)}")

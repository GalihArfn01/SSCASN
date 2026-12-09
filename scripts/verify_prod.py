import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://sscasn-search-engine-rho.vercel.app"

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36"
    )
}


def get(path, expect_json=False):
    url = BASE + path
    req = urllib.request.Request(url, headers=UA)
    start = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = resp.read()
            elapsed = int((time.time() - start) * 1000)
            payload = None
            if expect_json:
                payload = json.loads(body.decode("utf-8"))
            return resp.status, len(body), elapsed, payload
    except urllib.error.HTTPError as exc:
        return exc.code, 0, 0, None


def check_page(path):
    status, size, ms, _ = get(path)
    print(f"{status}  {size:>9} bytes  {ms:>5} ms  {path}")


def check_api(params):
    status, size, ms, payload = get(
        "/api?" + urllib.parse.urlencode(params, doseq=True), expect_json=True
    )
    extra = ""
    if payload is not None:
        if "total" in payload:
            extra = f"total={payload['total']} rows={len(payload.get('results') or [])}"
        elif "jabatan" in payload:
            extra = (
                "jabatan=%d instansi=%d lokasi=%d jenis=%d pendidikan=%d jenjang=%d"
                % (
                    len(payload.get("jabatan") or []),
                    len(payload.get("instansi") or []),
                    len(payload.get("lokasi") or []),
                    len(payload.get("jenis_formasi") or []),
                    len(payload.get("pendidikan") or []),
                    len(payload.get("jenjang") or []),
                )
            )
        elif "nama_jabatan" in payload:
            extra = f"{payload['nama_jabatan'][:40]} | event={payload.get('nama_event')}"
        elif "error" in payload:
            extra = f"ERROR {payload['error']}"
    print(f"{status}  {size:>9} bytes  {ms:>5} ms  {urllib.parse.urlencode(params, doseq=True)}  {extra}")
    return payload


print("== Halaman & aset ==")
for path in (
    "/",
    "/style.css",
    "/app.js",
    "/assets/sscasn-tailwind.css",
    "/assets/sscasn.png",
    "/assets/logo/pancasila.webp",
    "/assets/indo_2.svg",
    "/assets/logo/casn_phtc_2026/logo_kementerian_imigrasi_dan_pemasyarakatan_kemenimipas.webp",
    "/assets/logo/casn_phtc_2026/logo_mahkamah_agung_ma.webp",
):
    check_page(path)

print("\n== API ==")
filters = check_api({"action": "filters"})
check_api({"action": "search", "limit": "3"})
check_api({"action": "search", "jabatan": "PENELAAH TEKNIS KEBIJAKAN", "limit": "2"})
check_api(
    {
        "action": "search",
        "jabatan": "PENELAAH TEKNIS KEBIJAKAN",
        "nama_pendidikan": "S-1 HUKUM",
        "limit": "2",
    }
)
check_api({"action": "search", "jenis_formasi": "LULUSAN TERBAIK", "limit": "1"})
check_api(
    {
        "action": "search",
        "jabatan": ["ANALIS PERKARA PERADILAN", "Administrator Kesehatan Ahli Pertama"],
        "limit": "1",
    }
)
check_api(
    {
        "action": "search",
        "nama_pendidikan": ["S-1 HUKUM", "S-1 HUKUM ADMINISTRASI"],
        "limit": "1",
    }
)
check_api(
    {
        "action": "search",
        "jenis_formasi": ["LULUSAN TERBAIK", "PENYANDANG DISABILITAS"],
        "limit": "1",
    }
)
check_api({"action": "search", "instansi": "Badan Gizi Nasional", "limit": "2"})
check_api({"action": "search", "provinsi": "31", "limit": "2"})
check_api({"action": "search", "pendidikan": "S1", "limit": "2"})
check_api({"action": "search", "jurusan": "KEBIDIKAN", "limit": "2"})
check_api({"action": "search", "min_quota": "1000", "limit": "2"})
check_api({"action": "search", "max_quota": "10", "limit": "2"})
check_api(
    {
        "action": "search",
        "instansi": "Badan Gizi Nasional",
        "pendidikan": "S1",
        "min_quota": "5",
        "limit": "1",
    }
)
check_api({"action": "stats"})
check_api({"action": "detail", "id": "54823482-b7f9-4281-b18b-31fce9dfc2b1"})

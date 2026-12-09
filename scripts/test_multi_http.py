import json
import urllib.parse
import urllib.request

BASE = "http://127.0.0.1:4173"


def get(params):
    url = BASE + "/api?" + urllib.parse.urlencode(params, doseq=True)
    with urllib.request.urlopen(url, timeout=180) as resp:
        data = json.loads(resp.read())
        return resp.status, data


status, data = get(
    {
        "action": "search",
        "jabatan": ["ANALIS PERKARA PERADILAN", "Administrator Kesehatan Ahli Pertama"],
        "limit": "2",
    }
)
print("multi jabatan:", status, "total:", data["total"], "rows:", len(data["results"]))

status, data = get(
    {
        "action": "search",
        "nama_pendidikan": ["AKADEMI KEPERAWATAN GIGI", "AKADEMI KESEHATAN GIGI"],
        "limit": "2",
    }
)
print("multi pendidikan:", status, "total:", data["total"], "rows:", len(data["results"]))

status, data = get(
    {
        "action": "search",
        "jenis_formasi": ["LULUSAN TERBAIK", "PENYANDANG DISABILITAS"],
        "limit": "1",
    }
)
print("multi jenis:", status, "total:", data["total"])

status, data = get(
    {
        "action": "search",
        "jabatan": ["ANALIS PERKARA PERADILAN", "Administrator Kesehatan Ahli Pertama"],
        "jenis_formasi": ["UMUM"],
        "limit": "1",
    }
)
print("kombinasi:", status, "total:", data["total"])

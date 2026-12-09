import urllib.request
from pathlib import Path

UA = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/152.0.0.0 Safari/537.36"
    )
}
BASE = "https://sscasn.bkn.go.id"
ROOT = Path(r"D:\SSCASN\web\assets")

casn_logos = [
    "logo_badan_pengawasan_keuangan_dan_pembangunan_bpkp.webp",
    "logo_badan_pemeriksa_keuangan_bpk.webp",
    "logo_badan_gizi_nasional_bgn.webp",
    "logo_badan_intelijen_negara_bin.webp",
    "logo_badan_pusat_statistik_bps.webp",
    "logo_badan_siber_dan_sandi_negara_bssn.webp",
    "logo_kejaksaan_agung_kejagung.webp",
    "logo_kementerian_agama_kemenag.webp",
    "logo_kementerian_hak_asasi_manusia_kemenham.webp",
    "logo_kementerian_hukum_kemenkum.webp",
    "logo_kementerian_imigrasi_dan_pemasyarakatan_kemenimipas.webp",
    "logo_kementerian_kehutanan_kemenhut.webp",
    "logo_kementerian_kelautan_dan_perikanan_kkp.webp",
    "logo_kementerian_kependudukan_dan_pembangunan_keluarga_kemendukbangga.webp",
    "logo_kementerian_kesehatan_kemenkes.webp",
    "logo_kementerian_keuangan_kemenkeu.webp",
    "logo_kementerian_koperasi_kemenkop.webp",
    "logo_kementerian_luar_negeri_kemlu.webp",
    "logo_kementerian_pemuda_dan_olahraga_kemenpora.webp",
    "logo_kementerian_pendidikan_dasar_dan_menengah_kemendikdasmen.webp",
    "logo_kementerian_pendidikan_tinggi_sains_dan_teknologi_kemdiktisaintek.webp",
    "logo_kementerian_pertanian_kementan.webp",
    "logo_kepolisian_negara_republik_indonesia_polri.webp",
    "logo_mahkamah_agung_ma.webp",
]

generic_logos = [
    "pancasila.webp",
    "logokemendagri.webp",
    "logo_kemenkeu.webp",
    "logo_kemhan.webp",
    "logo_bkn.webp",
    "logo_bssn.webp",
    "logo_kemenkop.webp",
    "logo_kemenpanrb.webp",
    "logo_komdigi.webp",
    "logo_setneg.webp",
    "logo_kemensos.webp",
]


def download(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print("skip", dest.name)
        return
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=60).read()
    dest.write_bytes(data)
    print("ok  ", dest.name, len(data))


for name in casn_logos:
    download(f"{BASE}/assets/logo/casn_phtc_2026/{name}", ROOT / "logo" / "casn_phtc_2026" / name)

for name in generic_logos:
    download(f"{BASE}/assets/logo/{name}", ROOT / "logo" / name)

download(f"{BASE}/assets/indo_2.svg", ROOT / "indo_2.svg")
print("DONE")

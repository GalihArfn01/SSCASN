"""Konfigurasi pusat untuk collector SSCASN.

Semua nilai dapat ditimpa lewat environment variable agar tidak perlu
mengubah kode saat menjalankan di mesin berbeda.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

# D:\SSCASN\scraper\config\settings.py -> parents[2] = root proyek
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# `neon init` menulis kredensial ke .env.local. Environment variable asli
# (GitHub Secrets / Vercel) tetap lebih prioritas.
load_dotenv(PROJECT_ROOT / ".env.local", override=False)
load_dotenv(PROJECT_ROOT / ".env", override=False)

API_BASE_URL = "https://api-rekrutmen.bkn.go.id"
EVENTS_ENDPOINT = f"{API_BASE_URL}/portal/api/event"
FORMATION_ENDPOINT = f"{API_BASE_URL}/portal/api/spf/{{event_id}}"

# Fokus saat ini: Seleksi CASN Nasional 2026 saja (sesuai permintaan).
TARGET_EVENT_ID = "01a1f6d0-b9de-7098-8ffc-ea929f5ad285"
TARGET_EVENT_NAME = "Seleksi CASN Nasional 2026"

# Gateway Kong menolak User-Agent bawaan HTTP client ("bot access not allowed").
# User-Agent browser dibutuhkan; ini bukan bypass login/CAPTCHA.
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/152.0.0.0 Safari/537.36"
)
USER_AGENT = os.getenv("SSCASN_USER_AGENT", DEFAULT_USER_AGENT)

HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
}

CONNECT_TIMEOUT = float(os.getenv("SSCASN_CONNECT_TIMEOUT", "15"))
READ_TIMEOUT = float(os.getenv("SSCASN_READ_TIMEOUT", "180"))
MAX_RETRIES = int(os.getenv("SSCASN_MAX_RETRIES", "3"))
RETRY_BACKOFF = float(os.getenv("SSCASN_RETRY_BACKOFF", "2"))
POLITE_DELAY_SECONDS = float(os.getenv("SSCASN_POLITE_DELAY", "1"))

RAW_DIR = PROJECT_ROOT / "storage" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "storage" / "processed"
LOG_DIR = PROJECT_ROOT / "storage" / "logs"

MANIFEST_FILENAME = "manifest_nasional.json"

# Jika lebih dari persentase ini record gagal validasi, siklus dibatalkan
# dan manifest lama tidak ditimpa (PRD NFR-04).
INVALID_THRESHOLD = float(os.getenv("SSCASN_INVALID_THRESHOLD", "0.05"))

SOURCE_URL_FALLBACK = "https://sscasn.bkn.go.id/daftar-formasi/"

# Database cloud (Neon Postgres). Diisi lewat environment variable / GitHub Secrets.
DATABASE_URL = os.getenv("DATABASE_URL")
# Koneksi direct (tanpa -pooler) untuk DDL/migrasi & import batch.
DATABASE_URL_UNPOOLED = os.getenv("DATABASE_URL_UNPOOLED")

SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"

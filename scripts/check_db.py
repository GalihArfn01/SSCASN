"""Cek koneksi dan isi database Neon (tanpa mencetak kredensial)."""

from __future__ import annotations

import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scraper.config import settings  # noqa: E402
from scraper.storage.db_store import PostgresStore  # noqa: E402


def main() -> int:
    if not settings.DATABASE_URL:
        print("DATABASE_URL belum tersedia.")
        return 1
    store = PostgresStore()
    with psycopg.connect(store.dsn) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) FROM information_schema.tables "
                "WHERE table_schema = 'public'"
            )
            tables = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM formations")
            formations = cursor.fetchone()[0]
            cursor.execute(
                "SELECT status, total_fetched, created_at FROM sync_logs ORDER BY id DESC LIMIT 1"
            )
            last_sync = cursor.fetchone()
    print(f"Terhubung. Tabel: {tables}, formasi: {formations}")
    print(f"Sinkronisasi terakhir: {last_sync}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

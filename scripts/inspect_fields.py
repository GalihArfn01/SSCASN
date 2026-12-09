import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg

load_dotenv(Path(__file__).resolve().parents[1] / ".env.local")
dsn = os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL")

with psycopg.connect(dsn) as conn, conn.cursor() as cur:
    print("== TABLES ==")
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY 1")
    for row in cur.fetchall():
        print(" ", row[0])

    print("\n== formation_type ==")
    cur.execute("SELECT formation_type, COUNT(*) FROM formations GROUP BY 1 ORDER BY 2 DESC")
    for row in cur.fetchall():
        print(" ", row)

    print("\n== sample formations ==")
    cur.execute("""
        SELECT external_id, formation_name, formation_type, unit_name, lokasi_formasi, total_quota
        FROM formations LIMIT 3
    """)
    for row in cur.fetchall():
        print(" ", row)

    print("\n== education levels ==")
    cur.execute("SELECT DISTINCT education_level FROM formation_educations ORDER BY 1")
    for row in cur.fetchall():
        print(" ", row[0])

    print("\n== sample educations ==")
    cur.execute("""
        SELECT education_level, jurusan, major_normalized, is_wildcard
        FROM formation_educations LIMIT 8
    """)
    for row in cur.fetchall():
        print(" ", row)

    print("\n== counts ==")
    cur.execute("SELECT COUNT(*), COUNT(DISTINCT lokasi_formasi) FROM formations")
    print("  formations / distinct lokasi:", cur.fetchone())
    cur.execute("SELECT COUNT(*), COUNT(DISTINCT nama) FROM positions")
    print("  positions / distinct nama:", cur.fetchone())
    cur.execute("SELECT COUNT(*) FROM formation_educations")
    print("  formation_educations:", cur.fetchone())

    print("\n== sample positions ==")
    cur.execute("SELECT nama FROM positions ORDER BY 1 LIMIT 10")
    for row in cur.fetchall():
        print(" ", row[0])

    print("\n== sample unique pendidikan pairs ==")
    cur.execute("""
        SELECT DISTINCT education_level, jurusan FROM formation_educations
        ORDER BY 1, 2 LIMIT 10
    """)
    for row in cur.fetchall():
        print(" ", row)

    print("\n== institutions ==")
    cur.execute("SELECT nama, jenis_instansi FROM institutions ORDER BY 1")
    for row in cur.fetchall():
        print(" ", row)

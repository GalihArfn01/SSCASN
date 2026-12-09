import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg

load_dotenv(Path(__file__).resolve().parents[1] / ".env.local")
dsn = os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL")

with psycopg.connect(dsn) as conn, conn.cursor() as cur:
    print("== events columns ==")
    cur.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name='events' ORDER BY ordinal_position")
    for row in cur.fetchall():
        print(" ", row)

    print("\n== events rows ==")
    cur.execute("SELECT * FROM events")
    cols = [d.name for d in cur.description]
    for row in cur.fetchall():
        print(" ", dict(zip(cols, row)))

    print("\n== formations columns ==")
    cur.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name='formations' ORDER BY ordinal_position")
    for row in cur.fetchall():
        print(" ", row)

    print("\n== distinct major_normalized ==")
    cur.execute("SELECT COUNT(DISTINCT major_normalized) FROM formation_educations WHERE NOT is_wildcard")
    print(" ", cur.fetchone())

    print("\n== sample major_normalized ==")
    cur.execute("SELECT DISTINCT major_normalized FROM formation_educations WHERE NOT is_wildcard ORDER BY 1 LIMIT 8")
    for row in cur.fetchall():
        print(" ", row[0])

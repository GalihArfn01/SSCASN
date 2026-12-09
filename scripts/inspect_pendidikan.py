import os
from pathlib import Path

from dotenv import load_dotenv
import psycopg

load_dotenv(Path(__file__).resolve().parents[1] / ".env.local")
dsn = os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL")

with psycopg.connect(dsn) as conn, conn.cursor() as cur:
    cur.execute(
        """
        SELECT COUNT(DISTINCT trim(seg))
        FROM formations, unnest(string_to_array(qualification_description, '|')) seg
        WHERE trim(seg) <> ''
        """
    )
    print("distinct pendidikan:", cur.fetchone()[0])

    cur.execute(
        """
        SELECT DISTINCT trim(seg)
        FROM formations, unnest(string_to_array(qualification_description, '|')) seg
        WHERE trim(seg) <> ''
        ORDER BY 1 LIMIT 20
        """
    )
    for row in cur.fetchall():
        print(repr(row[0]))

    cur.execute("SELECT COUNT(*) FROM formations WHERE qualification_description LIKE '%/%'")
    print("with slash:", cur.fetchone()[0])

    cur.execute(
        "SELECT qualification_description FROM formations "
        "WHERE qualification_description LIKE '%/%' LIMIT 3"
    )
    for row in cur.fetchall():
        print((row[0] or "")[:400])

    cur.execute("SELECT COUNT(*) FROM formations WHERE qualification_description LIKE '%(%'")
    print("with paren:", cur.fetchone()[0])

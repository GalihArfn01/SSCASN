"""Vercel serverless API untuk SSCASN Search Engine.

Routes (semua lewat query parameter `action`):
  /api?action=search&q=...&pendidikan=S1&provinsi=32&limit=50&offset=0
  /api?action=detail&id=<external_id>
  /api?action=stats
  /api?action=meta

Environment: DATABASE_URL (connection string Neon, sebaiknya yang -pooler).
"""

from __future__ import annotations

import json
import os
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse

import psycopg

DSN = os.getenv("DATABASE_URL")


def _clean_dsn(dsn: str) -> str:
    idx = dsn.lower().find("postgresql://")
    if idx > 0:
        return dsn[idx:]
    return dsn


def _connect() -> psycopg.Connection:
    if not DSN:
        raise RuntimeError("DATABASE_URL belum diset di Vercel")
    dsn = _clean_dsn(DSN)
    parsed = urllib.parse.urlparse(dsn)
    kwargs: dict[str, object] = {}
    if parsed.hostname:
        kwargs["host"] = parsed.hostname
    if parsed.port:
        kwargs["port"] = parsed.port
    kwargs["dbname"] = (parsed.path or "").lstrip("/") or "neondb"
    if parsed.username:
        kwargs["user"] = urllib.parse.unquote(parsed.username)
    if parsed.password:
        kwargs["password"] = urllib.parse.unquote(parsed.password)
    kwargs["sslmode"] = "require"
    params = {k: v for k, v in kwargs.items() if v is not None}
    if not params.get("host"):
        # Fallback: terus pakai DSN mentah.
        return psycopg.connect(dsn)
    return psycopg.connect(**params)


def _rows(cursor: psycopg.Cursor) -> list[dict]:
    columns = [description[0] for description in cursor.description or []]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _one(cursor: psycopg.Cursor) -> dict | None:
    rows = _rows(cursor)
    return rows[0] if rows else None


def _as_int(value: str | None) -> int | None:
    try:
        return int(value) if value not in (None, "") else None
    except ValueError:
        return None


def search(cursor: psycopg.Cursor, query: dict[str, str]) -> dict:
    conditions: list[str] = []
    params: list[object] = []

    if query.get("q"):
        term = re.sub(r"[^A-Za-z0-9 ]", " ", query["q"]).strip()
        if term:
            conditions.append(
                "(f.search_tsv @@ plainto_tsquery('simple', %s) "
                "OR f.search_document ILIKE %s)"
            )
            params.extend([term, f"%{term}%"])

    if query.get("pendidikan"):
        conditions.append(
            "EXISTS (SELECT 1 FROM formation_educations e "
            "WHERE e.formation_id = f.external_id AND e.education_level = %s)"
        )
        params.append(query["pendidikan"])

    if query.get("jurusan"):
        conditions.append(
            "EXISTS (SELECT 1 FROM formation_educations e "
            "WHERE e.formation_id = f.external_id "
            "AND (e.major_normalized ILIKE %s OR e.is_wildcard))"
        )
        params.append(f"%{query['jurusan']}%")

    if query.get("instansi"):
        conditions.append("i.nama = %s")
        params.append(query["instansi"])

    if query.get("provinsi"):
        conditions.append(
            "EXISTS (SELECT 1 FROM formation_locations fl "
            "JOIN regions r ON r.kode = fl.region_code "
            "WHERE fl.formation_id = f.external_id "
            "AND (r.kode = %s OR r.parent_code = %s))"
        )
        code = query["provinsi"]
        params.extend([code, code])

    if query.get("jenis_formasi"):
        conditions.append("f.formation_type = %s")
        params.append(query["jenis_formasi"])

    minimum = _as_int(query.get("min_quota"))
    maximum = _as_int(query.get("max_quota"))
    if minimum is not None:
        conditions.append("f.total_quota >= %s")
        params.append(minimum)
    if maximum is not None:
        conditions.append("f.total_quota <= %s")
        params.append(maximum)

    where = " AND ".join(conditions) if conditions else "TRUE"
    limit = min(_as_int(query.get("limit")) or 50, 200)
    offset = max(_as_int(query.get("offset")) or 0, 0)

    sql = f"""
        WITH filtered AS (
            SELECT f.external_id, f.formation_name, f.formation_type,
                   f.unit_name, f.lokasi_formasi, f.total_quota,
                   f.qualification_description, f.pendidikan_group,
                   f.source_url, f.last_synced_at,
                   i.nama AS instansi, i.jenis_instansi,
                   p.nama AS nama_jabatan,
                   COUNT(*) OVER() AS total
            FROM formations f
            LEFT JOIN institutions i ON i.id = f.institution_id
            LEFT JOIN positions p ON p.id = f.position_id
            WHERE {where}
        )
        SELECT external_id, formation_name, formation_type, unit_name,
               lokasi_formasi, total_quota, qualification_description,
               pendidikan_group, source_url, last_synced_at,
               instansi, jenis_instansi, nama_jabatan, total,
               (SELECT string_agg(DISTINCT r.nama, ', ')
                  FROM formation_locations fl
                  JOIN regions r ON r.kode = fl.region_code
                 WHERE fl.formation_id = filtered.external_id AND r.level = 1) AS provinsi,
               (SELECT string_agg(DISTINCT r.nama, ', ')
                  FROM formation_locations fl
                  JOIN regions r ON r.kode = fl.region_code
                 WHERE fl.formation_id = filtered.external_id AND r.level = 2) AS kabupaten_kota
        FROM filtered
        ORDER BY total_quota DESC, external_id
        LIMIT %s OFFSET %s
    """
    cursor.execute(sql, (*params, limit, offset))
    rows = _rows(cursor)
    total = rows[0]["total"] if rows else 0
    return {"total": total, "limit": limit, "offset": offset, "results": rows}


def detail(cursor: psycopg.Cursor, identifier: str | None) -> dict:
    if not identifier:
        return {"error": "id wajib diisi"}
    cursor.execute(
        """
        SELECT f.external_id, f.formation_name, f.formation_type, f.unit_name,
               f.lokasi_formasi, f.total_quota, f.qualification_description,
               f.pendidikan_group, f.usia_min, f.usia_max,
               f.penghasilan_min, f.penghasilan_max, f.source_url,
               f.last_synced_at,
               i.nama AS instansi, i.jenis_instansi, p.nama AS nama_jabatan,
               j.description AS jobdesc
        FROM formations f
        LEFT JOIN institutions i ON i.id = f.institution_id
        LEFT JOIN positions p ON p.id = f.position_id
        LEFT JOIN job_descriptions j ON j.sha256 = f.jobdesc_sha
        WHERE f.external_id = %s
        """,
        (identifier,),
    )
    record = _one(cursor)
    if not record:
        return {"error": "Formasi tidak ditemukan"}

    cursor.execute(
        "SELECT education_level, jurusan, major_normalized, is_wildcard "
        "FROM formation_educations WHERE formation_id = %s",
        (identifier,),
    )
    record["educations"] = _rows(cursor)
    cursor.execute(
        """
        SELECT r.nama, r.level, r.parent_code
        FROM formation_locations fl JOIN regions r ON r.kode = fl.region_code
        WHERE fl.formation_id = %s
        """,
        (identifier,),
    )
    record["regions"] = _rows(cursor)
    cursor.execute(
        """
        SELECT req.nama, req.mandatory
        FROM formation_requirements fr
        JOIN requirements req ON req.id = fr.requirement_id
        WHERE fr.formation_id = %s
        """,
        (identifier,),
    )
    record["requirements"] = _rows(cursor)
    return record


def stats(cursor: psycopg.Cursor) -> dict:
    result: dict[str, object] = {}
    cursor.execute(
        "SELECT COUNT(*) AS total_formasi, "
        "COALESCE(SUM(total_quota), 0) AS total_kebutuhan FROM formations"
    )
    result.update(_one(cursor) or {})

    for key, sql in (
        (
            "instansi",
            "SELECT i.nama AS label, COUNT(*) AS value FROM formations f "
            "JOIN institutions i ON i.id = f.institution_id "
            "GROUP BY i.nama ORDER BY value DESC LIMIT 30",
        ),
        (
            "provinsi",
            "SELECT r.nama AS label, COUNT(*) AS value FROM formation_locations fl "
            "JOIN regions r ON r.kode = fl.region_code AND r.level = 1 "
            "GROUP BY r.nama ORDER BY value DESC",
        ),
        (
            "pendidikan",
            "SELECT e.education_level AS label, COUNT(DISTINCT e.formation_id) AS value "
            "FROM formation_educations e GROUP BY e.education_level ORDER BY value DESC",
        ),
        (
            "jenis_formasi",
            "SELECT formation_type AS label, COUNT(*) AS value FROM formations "
            "GROUP BY formation_type ORDER BY value DESC",
        ),
    ):
        cursor.execute(sql)
        result[key] = _rows(cursor)
    return result


def majors(cursor: psycopg.Cursor) -> dict:
    cursor.execute(
        "SELECT DISTINCT education_level, jurusan FROM formation_educations "
        "WHERE NOT is_wildcard ORDER BY education_level, jurusan"
    )
    rows = _rows(cursor)
    return {
        "majors": [
            {"value": row.get("jurusan") or "", "label": row.get("jurusan") or ""}
            for row in rows
            if row.get("jurusan")
        ]
    }


def meta(cursor: psycopg.Cursor) -> dict:
    cursor.execute(
        """
        SELECT status, total_fetched, total_inserted, total_updated,
               total_unchanged, created_at
        FROM sync_logs ORDER BY id DESC LIMIT 1
        """
    )
    log = _one(cursor)
    cursor.execute("SELECT COUNT(*) AS total FROM formations")
    count = _one(cursor)
    return {"last_sync": log, "total_formations": count.get("total") if count else 0}


class handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
        action = query.get("action", "search")
        try:
            with _connect() as connection:
                with connection.cursor() as cursor:
                    if action == "stats":
                        payload = stats(cursor)
                    elif action == "majors":
                        payload = majors(cursor)
                    elif action == "detail":
                        payload = detail(cursor, query.get("id"))
                    elif action == "meta":
                        payload = meta(cursor)
                    else:
                        payload = search(cursor, query)
            self._respond(200, payload)
        except Exception as exc:  # pragma: no cover
            import traceback

            print("API_ERROR", action, "DSN_SET", bool(DSN), flush=True)
            traceback.print_exc()
            self._respond(500, {"error": str(exc)})

    def _respond(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        return

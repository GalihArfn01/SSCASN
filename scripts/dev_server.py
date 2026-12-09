"""Server lokal untuk menguji web + API SSCASN Search Engine.

Jalankan: python scripts/dev_server.py
Buka   : http://localhost:4173
"""

from __future__ import annotations

import json
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env.local")
os.environ["DATABASE_URL"] = (
    os.environ.get("DATABASE_URL_UNPOOLED") or os.environ.get("DATABASE_URL") or ""
)

sys.path.insert(0, str(ROOT / "api"))
import index  # noqa: E402

PORT = int(os.environ.get("PORT", "4173"))


class DevHandler(SimpleHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        if parsed.path == "/api":
            raw_query = parse_qs(parsed.query, keep_blank_values=False)
            query: dict[str, object] = {
                key: values if len(values) > 1 else values[0]
                for key, values in raw_query.items()
            }
            action = index._query_text(query, "action") or "search"
            try:
                with index._connect() as connection:
                    with connection.cursor() as cursor:
                        if action == "stats":
                            payload = index.stats(cursor)
                        elif action == "filters":
                            payload = index.filters(cursor)
                        elif action == "majors":
                            payload = index.majors(cursor)
                        elif action == "detail":
                            payload = index.detail(cursor, index._query_text(query, "id") or None)
                        elif action == "meta":
                            payload = index.meta(cursor)
                        else:
                            payload = index.search(cursor, query)
                self._json(200, payload)
            except Exception as exc:  # pragma: no cover
                import traceback

                traceback.print_exc()
                self._json(500, {"error": str(exc)})
            return
        if parsed.path == "/":
            self.path = "/index.html"
        super().do_GET()

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: object) -> None:
        sys.stderr.write("%s - %s\n" % (self.address_string(), format % args))


if __name__ == "__main__":
    handler = partial(DevHandler, directory=str(ROOT / "web"))
    server = ThreadingHTTPServer(("127.0.0.1", PORT), handler)
    print(f"Server lokal: http://localhost:{PORT}")
    server.serve_forever()

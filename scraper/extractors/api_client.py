"""HTTP client untuk endpoint publik api-rekrutmen.bkn.go.id.

Endpoint tidak memerlukan login/token. Permintaan server-side tidak mengirim
header Origin, sehingga pembatasan CORS browser tidak berlaku.
"""

from __future__ import annotations

import logging
import time
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from scraper.config import settings

logger = logging.getLogger(__name__)


class APIError(RuntimeError):
    """Raised saat endpoint tidak dapat dipakai."""


class SSCASNClient:
    def __init__(self) -> None:
        self.session = requests.Session()
        self.session.headers.update(settings.HEADERS)
        retry = Retry(
            total=settings.MAX_RETRIES,
            connect=settings.MAX_RETRIES,
            read=settings.MAX_RETRIES,
            backoff_factor=settings.RETRY_BACKOFF,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry)
        self.session.mount("https://", adapter)
        self.session.mount("http://", adapter)

    def close(self) -> None:
        self.session.close()

    def __enter__(self) -> "SSCASNClient":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _get_json(self, url: str) -> dict[str, Any]:
        started = time.monotonic()
        try:
            response = self.session.get(
                url,
                timeout=(settings.CONNECT_TIMEOUT, settings.READ_TIMEOUT),
            )
        except requests.RequestException as exc:
            raise APIError(f"Gagal menghubungi {url}: {exc}") from exc
        elapsed = time.monotonic() - started

        if response.status_code != 200:
            raise APIError(
                f"HTTP {response.status_code} dari {url}: {response.text[:200]}"
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise APIError(f"Respons bukan JSON dari {url}: {exc}") from exc
        if not isinstance(payload, dict):
            raise APIError(f"Format respons tidak dikenal dari {url}")
        if payload.get("error") or payload.get("status") != 200:
            raise APIError(
                f"API mengembalikan error untuk {url}: "
                f"status={payload.get('status')} message={payload.get('message')}"
            )
        if not isinstance(payload.get("data"), list):
            raise APIError(f"Field 'data' bukan array pada {url}")

        logger.info(
            "FETCH %s -> status=%s bytes=%d elapsed=%.1fs",
            url,
            response.status_code,
            len(response.content),
            elapsed,
        )
        if settings.POLITE_DELAY_SECONDS > 0:
            time.sleep(settings.POLITE_DELAY_SECONDS)
        return payload

    def get_events(self) -> list[dict[str, Any]]:
        return self._get_json(settings.EVENTS_ENDPOINT)["data"]

    def get_formations(self, event_id: str) -> list[dict[str, Any]]:
        url = settings.FORMATION_ENDPOINT.format(event_id=event_id)
        return self._get_json(url)["data"]

    def get_formations_payload(self, event_id: str) -> dict[str, Any]:
        """Ambil payload lengkap (untuk disimpan sebagai data mentah)."""
        url = settings.FORMATION_ENDPOINT.format(event_id=event_id)
        return self._get_json(url)

    @staticmethod
    def resolve_target_event(
        events: list[dict[str, Any]],
        event_name: str | None = None,
    ) -> dict[str, Any]:
        """Pilih event nasional. Nama lebih diutamakan, lalu ID tetap."""
        wanted_name = (event_name or settings.TARGET_EVENT_NAME).strip()
        for event in events:
            if event.get("nama_event", "").strip() == wanted_name:
                return event
        for event in events:
            if event.get("event_id") == settings.TARGET_EVENT_ID:
                logger.warning(
                    "Event '%s' tidak ditemukan; memakai ID tetap %s",
                    wanted_name,
                    settings.TARGET_EVENT_ID,
                )
                return event
        available = ", ".join(
            f"{e.get('nama_event')} ({e.get('event_id')})" for e in events
        )
        raise APIError(f"Event tidak ditemukan. Tersedia: {available}")

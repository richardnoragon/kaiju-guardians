#!/usr/bin/env python3
"""Internal REST client for legacy adapter diagnostics."""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass
from typing import Callable, Dict, Optional
from urllib import error, request
from urllib.parse import urljoin

logger = logging.getLogger(__name__)

_DEFAULT_BASE_URL = "https://internal.kaiju-guardians.local/api/"
_DEFAULT_TIMEOUT = 5.0
_DEFAULT_MAX_RETRIES = 3
_DEFAULT_BACKOFF_FACTOR = 0.5
_MAX_BACKOFF = 5.0
_RETRY_STATUS_CODES = {429, 500, 502, 503, 504}

TokenResolver = Callable[[], Optional[str]]


def _default_token_resolver() -> Optional[str]:
    return os.environ.get("KJ_INTERNAL_TOKEN")


@dataclass(frozen=True)
class DiagnosticsResponse:
    """Response payload returned by the diagnostics API."""

    report_path: Optional[str]
    warnings_count: int
    status_code: int


class DiagnosticsClientError(RuntimeError):
    """Raised when diagnostics requests fail after retries."""


class DiagnosticsClient:
    """Client for `/diagnostics/service-registry/adapter` endpoint."""

    def __init__(
        self,
        base_url: str = _DEFAULT_BASE_URL,
        *,
        token_resolver: Optional[TokenResolver] = None,
        timeout: float = _DEFAULT_TIMEOUT,
        max_retries: int = _DEFAULT_MAX_RETRIES,
        backoff_factor: float = _DEFAULT_BACKOFF_FACTOR,
    ) -> None:
        if not base_url:
            raise ValueError("base_url must be provided")

        self._base_url = base_url if base_url.endswith("/") else f"{base_url}/"
        self._token_resolver = token_resolver or _default_token_resolver
        self._timeout = max(0.1, timeout)
        self._max_retries = max(1, max_retries)
        self._backoff_factor = max(0.0, backoff_factor)

    def trigger_adapter_diagnostics(
        self,
        *,
        adapter_id: str,
        diagnostics_enabled: bool,
        include_warnings: bool = True,
    ) -> DiagnosticsResponse:
        if not adapter_id:
            raise ValueError("adapter_id must be provided")

        payload = {
            "adapterId": adapter_id,
            "diagnosticsEnabled": diagnostics_enabled,
            "includeWarnings": include_warnings,
        }
        data = json.dumps(payload).encode("utf-8")
        url = urljoin(self._base_url, "diagnostics/service-registry/adapter")

        for attempt in range(1, self._max_retries + 1):
            try:
                response = self._perform_request(url, data)
                body = response.read().decode("utf-8")
                status = response.getcode()
                return self._build_response(body, status)
            except DiagnosticsClientError:
                raise
            except error.HTTPError as exc:
                if self._should_retry(exc.code, attempt):
                    self._sleep_backoff(attempt)
                    continue
                raise DiagnosticsClientError(
                    f"Diagnostics endpoint responded with status {exc.code}"
                ) from exc
            except error.URLError as exc:
                if self._should_retry(None, attempt):
                    self._sleep_backoff(attempt)
                    continue
                raise DiagnosticsClientError(
                    "Diagnostics endpoint unreachable"
                ) from exc

        raise DiagnosticsClientError("Exceeded retry budget for diagnostics request")

    def _perform_request(self, url: str, data: bytes):
        headers = self._build_headers()
        req = request.Request(url, data=data, headers=headers, method="POST")
        return request.urlopen(req, timeout=self._timeout)

    def _build_headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        token = self._resolve_token()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _resolve_token(self) -> Optional[str]:
        try:
            return self._token_resolver() if self._token_resolver else None
        except Exception as exc:  # pragma: no cover - defensive logging
            logger.warning("Token resolver raised an exception: %s", exc)
            return None

    def _should_retry(self, status_code: Optional[int], attempt: int) -> bool:
        if attempt >= self._max_retries:
            return False
        if status_code is None:
            return True
        return status_code in _RETRY_STATUS_CODES

    def _sleep_backoff(self, attempt: int) -> None:
        delay = min(_MAX_BACKOFF, self._backoff_factor * (2 ** (attempt - 1)))
        time.sleep(delay)

    def _build_response(self, body: str, status: int) -> DiagnosticsResponse:
        if status not in (200, 202):
            raise DiagnosticsClientError(f"Unexpected status code: {status}")

        payload: Dict[str, object] = {}
        if body:
            try:
                payload = json.loads(body)
            except json.JSONDecodeError as exc:
                raise DiagnosticsClientError(
                    "Diagnostics response was not JSON"
                ) from exc

        report_path = payload.get("reportPath") if isinstance(payload, dict) else None
        warnings_count = 0
        if isinstance(payload, dict) and "warningsCount" in payload:
            try:
                warnings_count = int(payload["warningsCount"])
            except (TypeError, ValueError):
                warnings_count = 0

        return DiagnosticsResponse(
            report_path=report_path if isinstance(report_path, str) else None,
            warnings_count=warnings_count,
            status_code=status,
        )


__all__ = [
    "DiagnosticsClient",
    "DiagnosticsClientError",
    "DiagnosticsResponse",
]

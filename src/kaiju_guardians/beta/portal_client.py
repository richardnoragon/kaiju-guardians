"""Async client for syncing consent state to the beta portal."""

from __future__ import annotations

from typing import Any, Dict, Optional

import aiohttp

from .models import BetaTesterRecord


class PortalClientError(RuntimeError):
    """Raised when the portal cannot accept an update."""


class PortalClient:
    """Send consent state updates to the external beta portal."""

    def __init__(
        self,
        base_url: str,
        *,
        session: Optional[aiohttp.ClientSession] = None,
        timeout_seconds: float = 10.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._session = session
        self._owns_session = session is None

    async def __aenter__(self) -> "PortalClient":
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self

    async def __aexit__(self, *exc_info: object) -> None:
        await self.close()

    async def close(self) -> None:
        """Dispose of any owned aiohttp session."""

        if self._owns_session and self._session is not None:
            await self._session.close()
            self._session = None

    async def post_consent_update(self, record: BetaTesterRecord) -> None:
        """Send consent status for a tester to the beta portal."""

        session = await self._ensure_session()
        url = f"{self._base_url}/api/webhooks/consent"
        payload = self._serialize_record(record)
        async with session.post(url, json=payload) as response:
            if response.status >= 400:
                message = await response.text()
                raise PortalClientError(
                    "Portal rejected consent update " f"({response.status}): {message}"
                )

    async def post_feedback_sync(
        self,
        tester_id: str,
        payload: Dict[str, Any],
    ) -> None:
        """Send feedback sync payloads when the dashboard needs updates."""

        session = await self._ensure_session()
        url = f"{self._base_url}/api/webhooks/feedback/{tester_id}"
        async with session.post(url, json=payload) as response:
            if response.status >= 400:
                message = await response.text()
                raise PortalClientError(
                    "Portal rejected feedback sync " f"({response.status}): {message}"
                )

    async def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self._session

    def _serialize_record(self, record: BetaTesterRecord) -> Dict[str, Any]:
        return {
            "tester_id": str(record.tester_id),
            "enrollment_status": record.enrollment_status.value,
            "age_band": record.age_band.value,
            "region": record.region.value,
            "guardian_verification_status": (record.guardian_verification_status.value),
            "guardian_verification_timestamp": (
                record.guardian_verification_timestamp.isoformat()
                if record.guardian_verification_timestamp
                else None
            ),
            "consent_artifact_path": record.consent_artifact_path,
            "participation_milestones": {
                key: value.isoformat()
                for key, value in record.participation_milestones.items()
            },
        }

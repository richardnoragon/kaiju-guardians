"""Async sync client for submitting feedback payloads with retry/backoff."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from types import TracebackType
from typing import Awaitable, Callable, Optional

import aiohttp

from kaiju_guardians.qa.feedback.models import (
    FeedbackSubmission,
    feedback_submission_to_dict,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_SECONDS = 2.0
DEFAULT_TIMEOUT_SECONDS = 10.0
SUBMIT_PATH = "/qa/feedback/submit"


@dataclass(frozen=True)
class FeedbackSyncEvent:
    """Structured troubleshooting payload for sync operations."""

    name: str
    timestamp: datetime
    details: dict[str, object]

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
        }
        payload = {**payload, **self.details}
        return payload


@dataclass(frozen=True)
class FeedbackSyncResult:
    """Outcome of a feedback sync attempt."""

    success: bool
    status_code: Optional[int]
    response_body: Optional[str]
    error: Optional[str]
    attempts: int


class FeedbackSyncError(RuntimeError):
    """Raised when sync attempts exhaust retries."""


class FeedbackSyncClient:
    """Posts feedback submissions to the dashboard endpoint with retries."""

    def __init__(
        self,
        base_url: str,
        *,
        session: Optional[aiohttp.ClientSession] = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_seconds: float = DEFAULT_BACKOFF_SECONDS,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        event_logger: Optional[Callable[[FeedbackSyncEvent], None]] = None,
        sleep_fn: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._session = session
        self._owns_session = session is None
        self._max_retries = max(0, max_retries)
        self._backoff_seconds = max(0.0, backoff_seconds)
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._event_logger = event_logger
        self._sleep = sleep_fn
        self._events: list[FeedbackSyncEvent] = []

        self._record_event(
            "feedback_sync_client_initialized",
            {
                "base_url": self._base_url,
                "max_retries": self._max_retries,
                "backoff_seconds": self._backoff_seconds,
                "timeout_seconds": timeout_seconds,
            },
        )

    async def submit_feedback(
        self,
        submission: FeedbackSubmission,
    ) -> FeedbackSyncResult:
        payload = feedback_submission_to_dict(submission)
        url = f"{self._base_url}{SUBMIT_PATH}"
        attempts = 0
        response_body: Optional[str] = None
        status_code: Optional[int] = None
        error: Optional[str] = None

        session = self._ensure_session()
        while True:
            attempts += 1
            self._record_event(
                "feedback_sync_attempt_started",
                {
                    "feedback_id": str(submission.feedback_id),
                    "attempt": attempts,
                },
            )
            try:
                async with session.post(
                    url,
                    json=payload,
                    timeout=self._timeout,
                ) as response:
                    status_code = response.status
                    response_body = await response.text()
                    if 200 <= status_code < 300:
                        self._record_event(
                            "feedback_sync_attempt_succeeded",
                            {
                                "feedback_id": str(submission.feedback_id),
                                "attempt": attempts,
                                "status_code": status_code,
                            },
                        )
                        return FeedbackSyncResult(
                            success=True,
                            status_code=status_code,
                            response_body=response_body,
                            error=None,
                            attempts=attempts,
                        )
                    error = response_body
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                error = str(exc)

            should_retry = attempts <= self._max_retries
            self._record_event(
                "feedback_sync_attempt_failed",
                {
                    "feedback_id": str(submission.feedback_id),
                    "attempt": attempts,
                    "status_code": status_code,
                    "error": error,
                    "will_retry": should_retry,
                },
            )
            if not should_retry:
                raise FeedbackSyncError(
                    "Failed to sync feedback " f"{submission.feedback_id}: {error}"
                )
            backoff = self._backoff_seconds * attempts
            if backoff > 0:
                self._record_event(
                    "feedback_sync_backoff_scheduled",
                    {
                        "feedback_id": str(submission.feedback_id),
                        "attempt": attempts,
                        "delay_seconds": backoff,
                    },
                )
                await self._sleep(backoff)

    async def close(self) -> None:
        if self._owns_session and self._session is not None:
            await self._session.close()
            self._session = None
            self._record_event("feedback_sync_client_closed", {})

    def get_event_history(self) -> list[dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=self._timeout)
        return self._session

    def _record_event(self, name: str, details: dict[str, object]) -> None:
        event = FeedbackSyncEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        LOGGER.debug("Feedback sync event: %s", details)
        if self._event_logger is not None:
            self._event_logger(event)

    async def __aenter__(self) -> "FeedbackSyncClient":
        self._ensure_session()
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        await self.close()


__all__ = [
    "FeedbackSyncClient",
    "FeedbackSyncEvent",
    "FeedbackSyncError",
    "FeedbackSyncResult",
]

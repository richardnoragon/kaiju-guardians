"""Guided tutorial orchestration with event logging.

The tutorial sequence integrates with the game mode runtime and telemetry
collector to provide deterministic onboarding flows for the UX beta.  Each run
of the sequence captures rich event diagnostics so test suites and support
engineers can trace the lifecycle when issues are reported.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional

from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector

logger = logging.getLogger(__name__)

TutorialLoader = Callable[[], bool]
EventLogger = Callable[["TutorialEvent"], None]


@dataclass(frozen=True)
class TutorialEvent:
    """Structured record describing a tutorial lifecycle milestone."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
        }
        payload.update(self.details)
        return payload


@dataclass(frozen=True)
class TutorialOutcome:
    """Result returned after attempting to run the tutorial sequence."""

    completed: bool
    duration_ms: int


class TutorialSequence:
    """Coordinates tutorial startup and tracks diagnostic events."""

    def __init__(
        self,
        *,
        telemetry: Optional[UXTelemetryCollector] = None,
        event_logger: Optional[EventLogger] = None,
    ) -> None:
        self._telemetry = telemetry
        self._event_logger = event_logger
        self._events: List[TutorialEvent] = []
        self._attempts = 0
        self._last_outcome: Optional[TutorialOutcome] = None

    @property
    def last_outcome(self) -> Optional[TutorialOutcome]:
        return self._last_outcome

    @property
    def attempts(self) -> int:
        return self._attempts

    def run(self, loader: TutorialLoader) -> TutorialOutcome:
        """Execute the tutorial loader and record milestone events."""

        self._attempts += 1
        attempt = self._attempts
        start_label = "tutorial_restart" if self._last_outcome else "tutorial_start"
        self._record_event(start_label, attempt=attempt)

        started_at = time.perf_counter()
        try:
            loader_success = loader()
        except Exception as exc:  # noqa: BLE001 - defensive wrapper
            duration_ms = int((time.perf_counter() - started_at) * 1000)
            self._record_event(
                "tutorial_loader_exception",
                attempt=attempt,
                error=str(exc),
            )
            logger.exception("Tutorial loader raised an exception")
            outcome = TutorialOutcome(completed=False, duration_ms=duration_ms)
            self._last_outcome = outcome
            return outcome

        if not loader_success:
            duration_ms = int((time.perf_counter() - started_at) * 1000)
            self._record_event(
                "tutorial_loader_failed",
                attempt=attempt,
            )
            outcome = TutorialOutcome(completed=False, duration_ms=duration_ms)
            self._last_outcome = outcome
            return outcome

        self._record_event("tutorial_state_ready", attempt=attempt)

        metric = self._telemetry.active_metric if self._telemetry else None
        if metric is None:
            self._record_event("telemetry_session_missing", attempt=attempt)
        else:
            self._record_event(
                "telemetry_session_confirmed",
                attempt=attempt,
                session_id=str(metric.session_id),
            )

        duration_ms = max(1, int((time.perf_counter() - started_at) * 1000))
        outcome = TutorialOutcome(completed=True, duration_ms=duration_ms)
        self._last_outcome = outcome
        self._record_event(
            "tutorial_completed",
            attempt=attempt,
            duration_ms=duration_ms,
        )
        return outcome

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Return a serialisable history of recorded events."""

        return [event.to_dict() for event in self._events]

    def _record_event(self, name: str, **details: Any) -> None:
        event = TutorialEvent(
            name=name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        if self._event_logger:
            self._event_logger(event)
        logger.debug("Tutorial event %s: %s", name, details)

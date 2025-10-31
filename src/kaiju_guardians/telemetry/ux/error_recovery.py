from __future__ import annotations

import json
import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Deque, Dict, Iterable, List, Optional

from .models import (
    ErrorRecoveryEvent,
    ErrorRecoveryType,
    UXSessionMetric,
    apply_error_events,
)

LoggerHook = Optional[Callable[["ErrorRecoveryDiagnostic"], None]]

LOGGER = logging.getLogger(__name__)
DEFAULT_MAX_CACHED_EVENTS = 250
DEFAULT_LOG_PATH = Path("reports/ux/telemetry/error_recovery.jsonl")


@dataclass(frozen=True)
class ErrorRecoveryDiagnostic:
    """Structured troubleshooting payload for resilience incidents."""

    name: str
    timestamp: datetime
    event: ErrorRecoveryEvent
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
            "error_type": self.event.error_type.value,
            "recovered": self.event.recovered,
            "recovery_duration_ms": self.event.recovery_duration_ms,
            "occurred_at": self.event.occurred_at.isoformat(),
            "details": dict(self.details),
        }
        return payload


class TelemetryErrorRecoveryLogger:
    """Records error recovery incidents for telemetry diagnostics."""

    def __init__(
        self,
        log_path: Path | str = DEFAULT_LOG_PATH,
        *,
        max_cached_events: int = DEFAULT_MAX_CACHED_EVENTS,
        event_logger: LoggerHook = None,
    ) -> None:
        self._log_path = Path(log_path)
        self._log_path.parent.mkdir(parents=True, exist_ok=True)
        self._events: Deque[ErrorRecoveryDiagnostic] = deque(
            maxlen=max(1, max_cached_events)
        )
        self._event_logger = event_logger

    def get_recent_events(self) -> List[Dict[str, object]]:
        """Return recently recorded diagnostics for troubleshooting."""

        return [event.to_dict() for event in self._events]

    def log_network_failure(
        self,
        *,
        endpoint: str,
        attempts: int,
        recovered: bool,
        recovery_duration_ms: int,
        status_code: Optional[int] = None,
        error: Optional[str] = None,
    ) -> ErrorRecoveryEvent:
        details: Dict[str, object] = {
            "endpoint": endpoint,
            "attempts": int(attempts),
            "status_code": status_code,
            "error": error,
        }
        return self._log_event(
            name="telemetry_network_failure",
            error_type=ErrorRecoveryType.NETWORK,
            recovery_duration_ms=recovery_duration_ms,
            recovered=recovered,
            details=details,
        )

    def log_save_corruption(
        self,
        *,
        file_path: Path | str,
        recovered: bool,
        recovery_duration_ms: int,
        action: str,
    ) -> ErrorRecoveryEvent:
        details: Dict[str, object] = {
            "file_path": str(file_path),
            "action": action,
        }
        return self._log_event(
            name="telemetry_save_corruption",
            error_type=ErrorRecoveryType.SAVE_CORRUPT,
            recovery_duration_ms=recovery_duration_ms,
            recovered=recovered,
            details=details,
        )

    def log_feedback_throttled(
        self,
        *,
        queue_size: int,
        recovered: bool,
        recovery_duration_ms: int,
    ) -> ErrorRecoveryEvent:
        details: Dict[str, object] = {
            "queue_size": int(queue_size),
        }
        return self._log_event(
            name="telemetry_feedback_throttled",
            error_type=ErrorRecoveryType.FEEDBACK_THROTTLE,
            recovery_duration_ms=recovery_duration_ms,
            recovered=recovered,
            details=details,
        )

    def log_custom(
        self,
        *,
        error_type: ErrorRecoveryType,
        name: str,
        recovered: bool,
        recovery_duration_ms: int,
        details: Optional[Dict[str, object]] = None,
    ) -> ErrorRecoveryEvent:
        return self._log_event(
            name=name,
            error_type=error_type,
            recovery_duration_ms=recovery_duration_ms,
            recovered=recovered,
            details=dict(details or {}),
        )

    def attach_events_to_metric(
        self,
        metric: UXSessionMetric,
        events: Iterable[ErrorRecoveryEvent],
    ) -> None:
        """Append recorded events to a telemetry metric."""

        apply_error_events(metric, events)

    def _log_event(
        self,
        *,
        name: str,
        error_type: ErrorRecoveryType,
        recovery_duration_ms: int,
        recovered: bool,
        details: Dict[str, object],
    ) -> ErrorRecoveryEvent:
        event = ErrorRecoveryEvent(
            error_type=error_type,
            occurred_at=datetime.now(timezone.utc),
            recovery_duration_ms=max(0, int(recovery_duration_ms)),
            recovered=recovered,
        )
        diagnostic = ErrorRecoveryDiagnostic(
            name=name,
            timestamp=datetime.now(timezone.utc),
            event=event,
            details=details,
        )
        self._events.append(diagnostic)
        self._write_log_entry(diagnostic)
        LOGGER.debug("Error recovery event %s: %s", name, details)
        if self._event_logger is not None:
            self._event_logger(diagnostic)
        return event

    def _write_log_entry(self, diagnostic: ErrorRecoveryDiagnostic) -> None:
        line = json.dumps(diagnostic.to_dict(), ensure_ascii=False)
        with self._log_path.open("a", encoding="utf-8") as stream:
            stream.write(line)
            stream.write("\n")


__all__ = [
    "TelemetryErrorRecoveryLogger",
    "ErrorRecoveryDiagnostic",
]

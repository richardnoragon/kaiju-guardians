from __future__ import annotations

import json
import logging
import traceback
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import TracebackType
from typing import Callable, Deque, Dict, List, Optional
from uuid import UUID, uuid4

LOGGER = logging.getLogger(__name__)

DEFAULT_HISTORY_SIZE = 10
DEFAULT_OUTPUT_DIR = Path("reports/ux/telemetry/crash_reports")


@dataclass(frozen=True)
class CrashReporterEvent:
    """Diagnostic payload recording reporter lifecycle events."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
            "details": dict(self.details),
        }
        return payload


@dataclass(frozen=True)
class CrashReport:
    """Serialized crash report stored on disk."""

    report_id: UUID
    occurred_at: datetime
    exception_type: str
    message: str
    stack_trace: str
    user_actions: List[Dict[str, object]]
    context: Dict[str, object]
    path: Path

    def to_dict(self) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "report_id": str(self.report_id),
            "occurred_at": self.occurred_at.isoformat(),
            "exception_type": self.exception_type,
            "message": self.message,
            "stack_trace": self.stack_trace,
            "user_actions": list(self.user_actions),
            "context": dict(self.context),
            "path": str(self.path),
        }
        return payload


class CrashReporter:
    """Captures crashes with recent user actions and stack traces."""

    def __init__(
        self,
        *,
        output_dir: Path | str = DEFAULT_OUTPUT_DIR,
        history_size: int = DEFAULT_HISTORY_SIZE,
        event_logger: Optional[Callable[[CrashReporterEvent], None]] = None,
    ) -> None:
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._history: Deque[Dict[str, object]] = deque(maxlen=max(1, history_size))
        self._events: List[CrashReporterEvent] = []
        self._event_logger = event_logger

        self._record_event(
            "crash_reporter_initialized",
            {
                "output_dir": str(self._output_dir),
                "history_size": history_size,
            },
        )

    def record_action(
        self,
        action: str,
        *,
        metadata: Optional[Dict[str, object]] = None,
    ) -> None:
        """Record a user action for inclusion with future crash reports."""

        metadata_payload: Dict[str, object] = dict(metadata or {})
        entry: Dict[str, object] = {
            "action": action,
            "metadata": metadata_payload,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        self._history.append(entry)
        self._record_event(
            "crash_report_action_recorded",
            {"action": action},
        )

    def capture_exception(
        self,
        exc: BaseException,
        *,
        context: Optional[Dict[str, object]] = None,
    ) -> CrashReport:
        """Capture an exception and persist a crash report."""

        occurred_at = datetime.now(timezone.utc)
        frame_summary = traceback.format_exception(
            type(exc),
            exc,
            exc.__traceback__,
        )
        stack_trace = "".join(frame_summary)
        report_id = uuid4()
        report_path = self._output_dir / self._build_filename(
            occurred_at,
            report_id,
        )
        report_context = dict(context or {})
        report = CrashReport(
            report_id=report_id,
            occurred_at=occurred_at,
            exception_type=type(exc).__name__,
            message=str(exc),
            stack_trace=stack_trace,
            user_actions=list(self._history),
            context=report_context,
            path=report_path,
        )
        self._write_report(report)
        self._record_event(
            "crash_report_captured",
            {
                "report_id": str(report_id),
                "path": str(report_path),
            },
        )
        return report

    def capture_message(
        self,
        message: str,
        *,
        context: Optional[Dict[str, object]] = None,
    ) -> CrashReport:
        """Capture a non-exception crash message."""

        try:
            raise RuntimeError(message)
        except RuntimeError as exc:  # pragma: no cover - control flow utility
            return self.capture_exception(exc, context=context)

    def install_excepthook(self) -> None:
        """Install a sys.excepthook handler that records crash reports."""

        import sys

        original_hook = sys.excepthook

        def _hook(
            exc_type: type[BaseException],
            exc: BaseException,
            tb: TracebackType | None,
        ) -> None:  # pragma: no cover - runtime integration
            report = self.capture_exception(exc)
            LOGGER.error("Unhandled exception captured: %s", report.path)
            original_hook(exc_type, exc, tb)

        sys.excepthook = _hook
        self._record_event("crash_reporter_hook_installed", {})

    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def _build_filename(self, occurred_at: datetime, report_id: UUID) -> str:
        timestamp = occurred_at.strftime("%Y%m%dT%H%M%SZ")
        return f"crash_{timestamp}_{report_id.hex}.json"

    def _write_report(self, report: CrashReport) -> None:
        payload = report.to_dict()
        report.path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = CrashReporterEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        LOGGER.debug("Crash reporter event %s: %s", name, details)
        if self._event_logger is not None:
            self._event_logger(event)


__all__ = [
    "CrashReporter",
    "CrashReporterEvent",
    "CrashReport",
]

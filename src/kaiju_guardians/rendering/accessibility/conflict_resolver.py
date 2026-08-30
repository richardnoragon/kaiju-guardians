"""Helpers for resolving accessibility theme conflicts."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Deque, Dict, List, Optional

from kaiju_guardians.telemetry.ux.models import ColorblindMode


@dataclass(frozen=True)
class ConflictResolutionResult:
    """Outcome generated after evaluating a configuration for conflicts."""

    colorblind_mode: ColorblindMode
    high_contrast_enabled: bool
    conflicted: bool
    warnings: List[str]
    changes: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        return {
            "colorblind_mode": self.colorblind_mode.value,
            "high_contrast_enabled": self.high_contrast_enabled,
            "conflicted": self.conflicted,
            "warnings": list(self.warnings),
            "changes": dict(self.changes),
        }


@dataclass
class ConflictResolverEvent:
    """Structured payload recorded for troubleshooting."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class AccessibilityConflictResolver:
    """Determine safe combinations for colorblind filters and high contrast."""

    def __init__(
        self,
        *,
        event_logger: Optional[Callable[[ConflictResolverEvent], None]] = None,
        history_size: int = 200,
    ) -> None:
        self._event_logger = event_logger
        self._events: Deque[ConflictResolverEvent] = deque(maxlen=history_size)

    def resolve(
        self,
        *,
        colorblind_mode: ColorblindMode,
        high_contrast_enabled: bool,
    ) -> ConflictResolutionResult:
        """Return a safe combination for the provided configuration."""

        warnings: List[str] = []
        changes: Dict[str, object] = {}
        conflicted = False
        resolved_high_contrast = high_contrast_enabled
        resolved_mode = colorblind_mode
        layered = False

        if high_contrast_enabled and colorblind_mode != ColorblindMode.OFF:
            layered = True
            warnings.append(
                "High contrast layered with colorblind filter; verify"
                " combined contrast ratios during visual QA."
            )

        result = ConflictResolutionResult(
            colorblind_mode=resolved_mode,
            high_contrast_enabled=resolved_high_contrast,
            conflicted=conflicted,
            warnings=warnings,
            changes=changes,
        )

        event_name = "combination_layered" if layered else "combination_validated"
        self._record_event(
            event_name,
            {
                "colorblind_mode": colorblind_mode.value,
                "high_contrast_requested": high_contrast_enabled,
                "high_contrast_applied": resolved_high_contrast,
                "conflicted": conflicted,
                "layered": layered,
            },
        )

        return result

    def get_event_history(self) -> List[Dict[str, object]]:
        """Expose recorded events for diagnostics."""

        return [event.to_dict() for event in self._events]

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = ConflictResolverEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            try:
                self._event_logger(event)
            except Exception:  # pragma: no cover - diagnostic hook
                pass


__all__ = [
    "AccessibilityConflictResolver",
    "ConflictResolutionResult",
    "ConflictResolverEvent",
]

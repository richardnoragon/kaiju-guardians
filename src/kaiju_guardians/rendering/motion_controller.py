"""Motion reduction controls for animations and camera movement."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Deque, Dict, Optional

from kaiju_guardians.telemetry.ux.models import MotionReductionLevel

ScaleLookup = Dict[MotionReductionLevel, float]
Listener = Callable[[MotionReductionLevel], None]

_SCALE_FACTORS: ScaleLookup = {
    MotionReductionLevel.OFF: 1.0,
    MotionReductionLevel.REDUCED: 0.6,
    MotionReductionLevel.MINIMAL: 0.35,
}

_MAX_EVENT_HISTORY = 200


@dataclass
class MotionControllerEvent:
    """Event emitted by the motion controller for diagnostics."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class MotionController:
    """Manage motion reduction settings and notify interested systems."""

    def __init__(
        self,
        *,
        event_logger: Optional[Callable[[MotionControllerEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
    ) -> None:
        self._event_logger = event_logger
        self._events: Deque[MotionControllerEvent] = deque(maxlen=history_size)
        self._listeners: Dict[str, Listener] = {}
        self._listener_seq = 0
        self._level = MotionReductionLevel.OFF
        self._record_event(
            "controller_initialized",
            {
                "level": self._level.value,
                "factor": _SCALE_FACTORS[self._level],
            },
        )

    def get_level(self) -> MotionReductionLevel:
        return self._level

    def set_level(self, level: MotionReductionLevel) -> None:
        if not isinstance(level, MotionReductionLevel):
            level = MotionReductionLevel(str(level))
        if level == self._level:
            return
        previous = self._level
        self._level = level
        self._record_event(
            "level_changed",
            {
                "previous": previous.value,
                "current": self._level.value,
                "factor": _SCALE_FACTORS[self._level],
            },
        )
        for callback in self._listeners.values():
            callback(self._level)

    def get_scale_factor(self) -> float:
        factor = _SCALE_FACTORS[self._level]
        self._record_event(
            "factor_resolved",
            {"level": self._level.value, "factor": factor},
        )
        return factor

    def apply_scalar(self, value: float) -> float:
        factor = _SCALE_FACTORS[self._level]
        result = value * factor
        self._record_event(
            "motion_applied",
            {
                "level": self._level.value,
                "input": value,
                "output": result,
            },
        )
        return result

    def add_listener(self, callback: Listener) -> str:
        listener_id = f"listener-{self._listener_seq}"
        self._listener_seq += 1
        self._listeners[listener_id] = callback
        self._record_event("listener_added", {"listener_id": listener_id})
        return listener_id

    def remove_listener(self, listener_id: str) -> bool:
        removed = self._listeners.pop(listener_id, None) is not None
        if removed:
            self._record_event(
                "listener_removed",
                {"listener_id": listener_id},
            )
        return removed

    def clear_listeners(self) -> None:
        self._listeners.clear()
        self._record_event("listeners_cleared", {})

    def get_event_history(self) -> Deque[Dict[str, object]]:
        return deque(event.to_dict() for event in self._events)

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = MotionControllerEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)


__all__ = [
    "MotionController",
    "MotionControllerEvent",
]

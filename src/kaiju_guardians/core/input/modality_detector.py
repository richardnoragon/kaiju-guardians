"""Detects active input modality (keyboard/controller/mixed)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Deque, Dict, Optional

from kaiju_guardians.telemetry.ux.models import InputModality

Listener = Callable[[InputModality], None]

_KEYBOARD_EVENT_NAMES = {
    "KEYDOWN",
    "KEYUP",
    "TEXTINPUT",
    "MOUSEBUTTONDOWN",
    "MOUSEBUTTONUP",
}

_CONTROLLER_EVENT_NAMES = {
    "JOYAXISMOTION",
    "JOYHATMOTION",
    "JOYBALLMOTION",
    "JOYBUTTONDOWN",
    "JOYBUTTONUP",
    "CONTROLLERAXISMOTION",
    "CONTROLLERBUTTONDOWN",
    "CONTROLLERBUTTONUP",
}

_DEFAULT_MIX_WINDOW_SECONDS = 2.0
_MAX_EVENT_HISTORY = 200


@dataclass
class ModalityEvent:
    """Diagnostic event emitted by input modality detector."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class InputModalityDetector:
    """Tracks recent input events to derive the active modality."""

    def __init__(
        self,
        *,
        mix_window_seconds: float = _DEFAULT_MIX_WINDOW_SECONDS,
        event_logger: Optional[Callable[[ModalityEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
    ) -> None:
        self._mix_window = mix_window_seconds
        self._event_logger = event_logger
        self._events: Deque[ModalityEvent] = deque(maxlen=history_size)
        self._listeners: Dict[str, Listener] = {}
        self._listener_seq = 0
        self._active_modality: Optional[InputModality] = None
        self._last_keyboard_event: Optional[datetime] = None
        self._last_controller_event: Optional[datetime] = None

    def process_event(self, event: object) -> InputModality:
        event_name = _normalise_event_type(event)
        timestamp = datetime.now(timezone.utc)

        if event_name in _KEYBOARD_EVENT_NAMES:
            self._last_keyboard_event = timestamp
        elif event_name in _CONTROLLER_EVENT_NAMES:
            self._last_controller_event = timestamp
        else:
            self._record_event(
                "event_ignored",
                {"event": event_name},
            )
            return self._active_modality or InputModality.KEYBOARD

        resolved = self._resolve_modality(timestamp)
        if resolved != self._active_modality:
            previous = self._active_modality
            self._active_modality = resolved
            self._record_event(
                "modality_changed",
                {
                    "previous": previous.value if previous else None,
                    "current": resolved.value,
                },
            )
            for callback in self._listeners.values():
                callback(resolved)
        else:
            self._record_event(
                "modality_observed",
                {
                    "event": event_name,
                    "current": resolved.value,
                },
            )

        return resolved

    def get_active_modality(self) -> InputModality:
        if self._active_modality is None:
            return InputModality.KEYBOARD
        return self._active_modality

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

    def _resolve_modality(self, timestamp: datetime) -> InputModality:
        if self._last_keyboard_event and self._last_controller_event:
            delta = abs(
                (
                    self._last_keyboard_event - self._last_controller_event
                ).total_seconds()
            )
            if delta <= self._mix_window:
                return InputModality.MIXED
            return (
                InputModality.KEYBOARD
                if self._last_keyboard_event > self._last_controller_event
                else InputModality.CONTROLLER
            )
        if self._last_keyboard_event:
            return InputModality.KEYBOARD
        if self._last_controller_event:
            return InputModality.CONTROLLER
        return self._active_modality or InputModality.KEYBOARD

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = ModalityEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)


def _normalise_event_type(event: object) -> str:
    event_type = getattr(event, "type", None)
    if isinstance(event_type, str):
        return event_type.upper()
    if isinstance(event_type, int):
        try:
            import pygame

            return pygame.event.event_name(event_type).upper()
        except Exception:  # pragma: no cover - pygame not available
            return str(event_type)
    if hasattr(event, "__class__"):
        return event.__class__.__name__.upper()
    return "UNKNOWN"


__all__ = [
    "InputModalityDetector",
    "ModalityEvent",
]

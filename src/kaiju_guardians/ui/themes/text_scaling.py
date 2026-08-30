"""Helpers for applying text scaling across UI themes."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import (
    Callable,
    Deque,
    Dict,
    Mapping,
    MutableMapping,
    Optional,
    Tuple,
)

from kaiju_guardians.telemetry.ux.models import TextScale

ScaleEventDetails = Dict[str, object]

_SCALE_FACTORS: Dict[TextScale, float] = {
    TextScale.SCALE_100: 1.0,
    TextScale.SCALE_125: 1.25,
    TextScale.SCALE_150: 1.5,
    TextScale.SCALE_200: 2.0,
}

_MIN_FONT_SIZE = 8
_MAX_EVENT_HISTORY = 200


@dataclass
class TextScalingEvent:
    """Diagnostic event emitted by the text scaling helpers."""

    name: str
    timestamp: datetime
    details: ScaleEventDetails

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class TextScalingController:
    """Scale typography while recording troubleshooting events."""

    def __init__(
        self,
        *,
        event_logger: Optional[Callable[[TextScalingEvent], None]] = None,
        history_size: int = _MAX_EVENT_HISTORY,
    ) -> None:
        self._event_logger = event_logger
        self._events: Deque[TextScalingEvent] = deque(maxlen=history_size)

    def get_scale_factor(self, scale: TextScale) -> float:
        factor = _SCALE_FACTORS[scale]
        self._record_event(
            "scale_factor_resolved",
            {"scale": int(scale), "factor": factor},
        )
        return factor

    def scale_font_size(self, base_size: int, scale: TextScale) -> int:
        factor = self.get_scale_factor(scale)
        scaled = max(_MIN_FONT_SIZE, int(round(base_size * factor)))
        self._record_event(
            "font_scaled",
            {
                "scale": int(scale),
                "base_size": base_size,
                "scaled_size": scaled,
            },
        )
        return scaled

    def scale_spacing(
        self,
        spacing: Mapping[str, int],
        scale: TextScale,
        *,
        minimum: int = 1,
    ) -> Dict[str, int]:
        factor = self.get_scale_factor(scale)
        scaled: Dict[str, int] = {}
        for key, value in spacing.items():
            scaled[key] = max(minimum, int(round(value * factor)))
        self._record_event(
            "spacing_scaled",
            {
                "scale": int(scale),
                "keys": sorted(spacing.keys()),
            },
        )
        return scaled

    def scale_dimensions(
        self,
        width: int,
        height: int,
        scale: TextScale,
        *,
        max_size: Optional[Tuple[int, int]] = None,
    ) -> Tuple[int, int]:
        factor = self.get_scale_factor(scale)
        scaled_width = max(1, int(round(width * factor)))
        scaled_height = max(1, int(round(height * factor)))
        if max_size:
            scaled_width = min(scaled_width, max_size[0])
            scaled_height = min(scaled_height, max_size[1])
        self._record_event(
            "dimensions_scaled",
            {
                "scale": int(scale),
                "width": width,
                "height": height,
                "scaled_width": scaled_width,
                "scaled_height": scaled_height,
                "bounded": bool(max_size),
            },
        )
        return scaled_width, scaled_height

    def apply_to_spacing_mutable(
        self,
        spacing: MutableMapping[str, int],
        scale: TextScale,
        *,
        minimum: int = 1,
    ) -> None:
        updates = self.scale_spacing(spacing, scale, minimum=minimum)
        spacing.update(updates)

    def get_event_history(self) -> Deque[Dict[str, object]]:
        return deque(event.to_dict() for event in self._events)

    def clear_history(self) -> None:
        self._events.clear()

    def _record_event(self, name: str, details: ScaleEventDetails) -> None:
        event = TextScalingEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)


def get_scale_factor(scale: TextScale) -> float:
    """Return the numeric multiplier for the given ``TextScale``."""

    return _SCALE_FACTORS[scale]


def scale_font_size(base_size: int, scale: TextScale) -> int:
    """Scale a font size using default controller settings."""

    controller = TextScalingController(history_size=1)
    return controller.scale_font_size(base_size, scale)


def scale_dimensions(
    width: int,
    height: int,
    scale: TextScale,
    *,
    max_size: Optional[Tuple[int, int]] = None,
) -> Tuple[int, int]:
    """Scale width/height values using the shared controller helper."""

    controller = TextScalingController(history_size=1)
    return controller.scale_dimensions(width, height, scale, max_size=max_size)


def scale_spacing(
    spacing: Mapping[str, int],
    scale: TextScale,
    *,
    minimum: int = 1,
) -> Dict[str, int]:
    """Scale spacing tokens and return a mutable copy."""

    controller = TextScalingController(history_size=1)
    return controller.scale_spacing(spacing, scale, minimum=minimum)


__all__ = [
    "TextScalingController",
    "TextScalingEvent",
    "get_scale_factor",
    "scale_dimensions",
    "scale_font_size",
    "scale_spacing",
]

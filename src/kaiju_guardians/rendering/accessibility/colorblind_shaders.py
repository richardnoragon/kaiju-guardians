"""Colorblind shader helpers for runtime filtering and diagnostics."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import (
    TYPE_CHECKING,
    Callable,
    Deque,
    Dict,
    List,
    Optional,
    Sequence,
    Tuple,
    TypedDict,
)

from kaiju_guardians.telemetry.ux.models import ColorblindMode

ColorTuple = Tuple[int, int, int]

if TYPE_CHECKING:  # pragma: no cover - import used for typing hints only
    import pygame


Matrix3x3 = Tuple[
    Tuple[float, float, float],
    Tuple[float, float, float],
    Tuple[float, float, float],
]

# Transformation matrices adapted from the Brettel/Vienot colour vision
# deficiency simulation algorithm. Values are tuned to provide consistent
# results across platforms and match the UX accessibility design baselines.
COLORBLIND_MATRICES: Dict[ColorblindMode, Matrix3x3] = {
    ColorblindMode.OFF: (
        (1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, 0.0, 1.0),
    ),
    ColorblindMode.PROTANOPIA: (
        (0.56667, 0.43333, 0.0),
        (0.55833, 0.44167, 0.0),
        (0.0, 0.24167, 0.75833),
    ),
    ColorblindMode.DEUTERANOPIA: (
        (0.625, 0.375, 0.0),
        (0.7, 0.3, 0.0),
        (0.0, 0.3, 0.7),
    ),
    ColorblindMode.TRITANOPIA: (
        (0.95, 0.05, 0.0),
        (0.0, 0.43333, 0.56667),
        (0.0, 0.475, 0.525),
    ),
    ColorblindMode.MONOCHROME: (
        (0.299, 0.587, 0.114),
        (0.299, 0.587, 0.114),
        (0.299, 0.587, 0.114),
    ),
}

MAX_EVENT_HISTORY = 200


class ShaderEventPayload(TypedDict, total=False):
    """Structured payload emitted for shader troubleshooting."""

    mode: str
    color_in: Tuple[int, int, int]
    color_out: Tuple[int, int, int]
    palette_size: int
    surface_size: Tuple[int, int]
    duration_ms: float
    previous: str


@dataclass
class ColorblindShaderEvent:
    """Represents a colorblind shader diagnostic event."""

    name: str
    timestamp: datetime
    details: ShaderEventPayload

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class ColorblindShader:
    """Applies colorblind transforms and records troubleshooting events."""

    def __init__(
        self,
        mode: ColorblindMode,
        *,
        event_logger: Optional[Callable[[ColorblindShaderEvent], None]] = None,
        history_size: int = MAX_EVENT_HISTORY,
    ) -> None:
        self._mode = mode
        self._event_logger = event_logger
        self._events: Deque[ColorblindShaderEvent] = deque(maxlen=history_size)

    @property
    def mode(self) -> ColorblindMode:
        return self._mode

    def set_mode(self, mode: ColorblindMode) -> None:
        if mode == self._mode:
            return
        previous = self._mode
        self._mode = mode
        self._record_event(
            "shader_mode_changed",
            {
                "mode": mode.value,
                "previous": previous.value,
            },
        )

    def transform_color(self, color: ColorTuple) -> ColorTuple:
        matrix = get_matrix(self._mode)
        transformed = _apply_matrix(color, matrix)
        self._record_event(
            "color_transformed",
            {
                "mode": self._mode.value,
                "color_in": color,
                "color_out": transformed,
            },
        )
        return transformed

    def transform_palette(self, palette: Sequence[ColorTuple]) -> List[ColorTuple]:
        matrix = get_matrix(self._mode)
        transformed_palette = [_apply_matrix(color, matrix) for color in palette]
        self._record_event(
            "palette_transformed",
            {
                "mode": self._mode.value,
                "palette_size": len(palette),
            },
        )
        return transformed_palette

    def apply_surface(self, surface: "pygame.Surface") -> "pygame.Surface":
        """Return a transformed copy of a pygame surface.

        The implementation relies on ``pygame.surfarray`` and ``numpy``. When
        those modules are missing the method raises ``RuntimeError`` with the
        original import failure as context. The original surface is left
        untouched.
        """

        matrix = get_matrix(self._mode)
        try:
            import numpy as np
            import pygame
        except ModuleNotFoundError as exc:  # pragma: no cover
            raise RuntimeError(
                "pygame and numpy are required for surface transforms"
            ) from exc

        start = datetime.now(timezone.utc)
        source_array = pygame.surfarray.array3d(surface).astype("float32")
        flat = source_array.reshape(-1, 3)
        transform = np.array(matrix, dtype="float32")
        transformed_flat = flat @ transform.T
        transformed_flat = np.clip(transformed_flat, 0.0, 255.0).astype("uint8")
        transformed_array = transformed_flat.reshape(source_array.shape)
        result = pygame.Surface(surface.get_size(), flags=surface.get_flags())
        pygame.surfarray.blit_array(result, transformed_array)
        duration = datetime.now(timezone.utc) - start
        self._record_event(
            "surface_transformed",
            {
                "mode": self._mode.value,
                "surface_size": surface.get_size(),
                "duration_ms": duration.total_seconds() * 1000.0,
            },
        )
        return result

    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def _record_event(self, name: str, details: ShaderEventPayload) -> None:
        event = ColorblindShaderEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            self._event_logger(event)


def get_matrix(mode: ColorblindMode) -> Matrix3x3:
    """Return the transformation matrix for the provided colorblind mode."""

    return COLORBLIND_MATRICES[mode]


def apply_color_transform(
    color: ColorTuple,
    mode: ColorblindMode,
    *,
    event_logger: Optional[Callable[[ColorblindShaderEvent], None]] = None,
) -> ColorTuple:
    """Convenience helper to transform a single colour tuple."""

    shader = ColorblindShader(mode, event_logger=event_logger, history_size=1)
    return shader.transform_color(color)


def apply_palette_transform(
    palette: Sequence[ColorTuple],
    mode: ColorblindMode,
    *,
    event_logger: Optional[Callable[[ColorblindShaderEvent], None]] = None,
) -> List[ColorTuple]:
    """Transform an iterable of colour tuples and return a list."""

    shader = ColorblindShader(mode, event_logger=event_logger, history_size=4)
    return shader.transform_palette(palette)


def _apply_matrix(color: ColorTuple, matrix: Matrix3x3) -> ColorTuple:
    r, g, b = color
    new_r = r * matrix[0][0] + g * matrix[0][1] + b * matrix[0][2]
    new_g = r * matrix[1][0] + g * matrix[1][1] + b * matrix[1][2]
    new_b = r * matrix[2][0] + g * matrix[2][1] + b * matrix[2][2]
    return _clamp_rgb(new_r, new_g, new_b)


def _clamp_rgb(r: float, g: float, b: float) -> ColorTuple:
    return tuple(
        int(round(max(0.0, min(255.0, component)))) for component in (r, g, b)
    )  # type: ignore[return-value]


__all__ = [
    "ColorTuple",
    "ColorblindShader",
    "ColorblindShaderEvent",
    "COLORBLIND_MATRICES",
    "apply_color_transform",
    "apply_palette_transform",
    "get_matrix",
]

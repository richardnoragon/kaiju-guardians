"""Responsive layout helpers for adaptive UI surfaces."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Deque, Dict, List, Optional, Tuple

# Rectangles are represented as ``(x, y, width, height)`` tuples to avoid
# a hard dependency on pygame at import time.
RectTuple = Tuple[int, int, int, int]

_MIN_SCALE = 0.75
_MAX_SCALE = 1.25
_SAFE_ASPECT = 16 / 9
_MIN_CONTENT_HEIGHT = 240


@dataclass(frozen=True)
class ResponsiveLayoutDecision:
    """Resolved layout metadata for a given resolution."""

    resolution: Tuple[int, int]
    profile: str
    aspect_ratio: float
    safe_area: RectTuple
    ui_scale: float
    pillarbox: int
    letterbox: int


@dataclass(frozen=True)
class MainMenuLayout:
    """Computed rectangles for the main menu presentation."""

    decision: ResponsiveLayoutDecision
    title_rect: RectTuple
    button_panel_rect: RectTuple
    placeholder_panel_rect: RectTuple
    placeholder_text_rect: RectTuple
    placeholder_button_rect: RectTuple


@dataclass
class ResponsiveLayoutEvent:
    """Structured payload for troubleshooting responsive behaviour."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


class ResponsiveLayoutManager:
    """Resolve layout profiles and rectangles for supported aspect ratios."""

    def __init__(
        self,
        *,
        event_logger: Optional[Callable[[ResponsiveLayoutEvent], None]] = None,
        history_size: int = 200,
    ) -> None:
        self._event_logger = event_logger
        self._events: Deque[ResponsiveLayoutEvent] = deque(maxlen=history_size)

    def get_event_history(self) -> List[Dict[str, object]]:
        """Expose a copy of recorded layout events."""

        return [event.to_dict() for event in self._events]

    def resolve(self, resolution: Tuple[int, int]) -> ResponsiveLayoutDecision:
        """Return the layout decision for the provided resolution."""

        width, height = resolution
        if width <= 0 or height <= 0:
            raise ValueError("Resolution dimensions must be positive")

        aspect_ratio = round(width / height, 4)
        pillarbox = 0
        letterbox = 0

        if aspect_ratio > _SAFE_ASPECT:
            safe_width = int(round(height * _SAFE_ASPECT))
            safe_height = height
            pillarbox = (width - safe_width) // 2
            safe_left = pillarbox
            safe_top = 0
        elif aspect_ratio < _SAFE_ASPECT:
            safe_width = width
            safe_height = int(round(width / _SAFE_ASPECT))
            safe_left = 0
            letterbox = (height - safe_height) // 2
            safe_top = letterbox
        else:
            safe_width = width
            safe_height = height
            safe_left = 0
            safe_top = 0

        safe_area: RectTuple = (safe_left, safe_top, safe_width, safe_height)

        ui_scale = min(safe_width / 1920.0, safe_height / 1080.0)
        ui_scale = max(_MIN_SCALE, min(_MAX_SCALE, ui_scale))

        if width <= 1280 and height <= 720:
            profile = "minimum_spec"
        elif aspect_ratio < 2.2:
            profile = "standard_16_9"
        elif aspect_ratio < 3.0:
            profile = "ultrawide_21_9"
        else:
            profile = "ultrawide_32_9"

        decision = ResponsiveLayoutDecision(
            resolution=resolution,
            profile=profile,
            aspect_ratio=aspect_ratio,
            safe_area=safe_area,
            ui_scale=round(ui_scale, 4),
            pillarbox=pillarbox,
            letterbox=letterbox,
        )

        self._record_event(
            "layout_profile_resolved",
            {
                "resolution": list(resolution),
                "profile": profile,
                "aspect_ratio": aspect_ratio,
                "safe_area": list(safe_area),
                "ui_scale": decision.ui_scale,
                "pillarbox": pillarbox,
                "letterbox": letterbox,
            },
        )

        return decision

    def build_main_menu_layout(
        self,
        resolution: Tuple[int, int],
    ) -> MainMenuLayout:
        """Compute rectangles used by the main menu for the resolution."""

        decision = self.resolve(resolution)
        safe_left, safe_top, safe_width, safe_height = decision.safe_area

        top_margin = max(40, int(round(safe_height * 0.08)))
        bottom_margin = max(32, int(round(safe_height * 0.06)))
        content_top = safe_top + top_margin
        content_bottom = (safe_top + safe_height) - bottom_margin
        content_height = max(
            _MIN_CONTENT_HEIGHT,
            content_bottom - content_top,
        )

        gutter = max(32, int(round(safe_width * 0.05)))
        button_width = max(360, min(520, safe_width - (gutter * 2)))
        button_height = int(round(content_height * 0.52))
        button_height = max(280, min(420, button_height))
        button_height = min(button_height, content_height - 120)

        center_x = safe_left + safe_width // 2
        button_x = center_x - button_width // 2
        button_y = content_top + max(10, int(round(content_height * 0.1)))

        placeholder_width = min(
            safe_width - (gutter * 2),
            int(round(button_width * 1.35)),
        )
        placeholder_width = max(button_width + 60, placeholder_width)
        placeholder_height = max(
            240,
            min(420, int(round(button_height * 0.8))),
        )
        placeholder_x = center_x - placeholder_width // 2
        placeholder_y = (
            button_y
            + button_height
            + max(
                20,
                int(round(content_height * 0.06)),
            )
        )
        if placeholder_y + placeholder_height > content_bottom:
            placeholder_y = max(
                content_top,
                content_bottom - placeholder_height,
            )

        title_height = max(54, min(96, int(round(content_height * 0.12))))
        title_y = max(
            safe_top + 24,
            content_top - int(round(title_height * 1.05)),
        )
        title_rect: RectTuple = (
            safe_left,
            title_y,
            safe_width,
            title_height,
        )

        placeholder_padding = max(18, int(round(placeholder_width * 0.06)))
        text_width = placeholder_width - (placeholder_padding * 2)
        text_height = placeholder_height - placeholder_padding - 80
        placeholder_text_rect: RectTuple = (
            placeholder_x + placeholder_padding,
            placeholder_y + placeholder_padding,
            max(200, text_width),
            max(120, text_height),
        )

        button_inner_width = min(
            placeholder_width - (placeholder_padding * 2),
            max(220, int(round(button_width * 0.6))),
        )
        placeholder_button_rect: RectTuple = (
            placeholder_x + (placeholder_width - button_inner_width) // 2,
            (placeholder_y + placeholder_height) - (placeholder_padding + 48),
            button_inner_width,
            42,
        )

        layout = MainMenuLayout(
            decision=decision,
            title_rect=title_rect,
            button_panel_rect=(
                button_x,
                button_y,
                button_width,
                button_height,
            ),
            placeholder_panel_rect=(
                placeholder_x,
                placeholder_y,
                placeholder_width,
                placeholder_height,
            ),
            placeholder_text_rect=placeholder_text_rect,
            placeholder_button_rect=placeholder_button_rect,
        )

        self._record_event(
            "main_menu_layout_resolved",
            {
                "resolution": list(resolution),
                "button_panel": list(layout.button_panel_rect),
                "placeholder_panel": list(layout.placeholder_panel_rect),
                "title_rect": list(layout.title_rect),
            },
        )

        return layout

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = ResponsiveLayoutEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        if self._event_logger is not None:
            try:
                self._event_logger(event)
            except Exception:  # pragma: no cover - diagnostics only
                pass


__all__ = [
    "ResponsiveLayoutDecision",
    "ResponsiveLayoutEvent",
    "ResponsiveLayoutManager",
    "MainMenuLayout",
]

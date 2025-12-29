from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional

from kaiju_guardians.utils.pygame_compat import pygame

pygame_gui = importlib.import_module("pygame_gui")
pygame_gui_core = importlib.import_module("pygame_gui.core")
pygame_gui_elements = importlib.import_module("pygame_gui.elements")

Rect = pygame.Rect
ObjectID = pygame_gui_core.ObjectID
UIPanel = pygame_gui_elements.UIPanel
UILabel = pygame_gui_elements.UILabel
UIButton = pygame_gui_elements.UIButton

LOGGER = logging.getLogger(__name__)
USEREVENT = getattr(pygame, "USEREVENT", 32867)
PROMPT_CLASS_ID = "@satisfaction_prompt"
DEFAULT_AUTO_DISMISS_SECONDS = 30.0

if TYPE_CHECKING:  # pragma: no cover - type hint helpers
    from pygame import Surface as PygameSurface
    from pygame.event import Event as PygameEvent
    from pygame_gui import UIManager as UIManagerType
else:  # pragma: no cover - runtime fallback
    PygameSurface = pygame.Surface
    PygameEvent = pygame.event.Event
    UIManagerType = pygame_gui.UIManager


@dataclass(frozen=True)
class SatisfactionPromptEvent:
    """Serialized diagnostic payload for troubleshooting the prompt."""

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


class SatisfactionPromptHUD:
    """HUD overlay prompting testers for satisfaction ratings."""

    def __init__(
        self,
        resolution: tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        response_hook: Optional[Callable[[str, bool, Optional[int]], None]] = None,
        event_logger: Optional[Callable[[SatisfactionPromptEvent], None]] = None,
    ) -> None:
        pygame.init()  # pylint: disable=no-member
        pygame.font.init()  # pylint: disable=no-member

        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._response_hook = response_hook
        self._event_logger = event_logger
        self._visible = False
        self._prompt_id: Optional[str] = None
        self._auto_dismiss_seconds: Optional[float] = DEFAULT_AUTO_DISMISS_SECONDS
        self._elapsed = 0.0
        self._events: List[SatisfactionPromptEvent] = []

        panel_width = 400
        panel_height = 200
        origin_x = (resolution[0] - panel_width) // 2
        origin_y = (resolution[1] - panel_height) // 2
        self._panel = UIPanel(
            relative_rect=Rect(origin_x, origin_y, panel_width, panel_height),
            starting_height=1,
            manager=self._manager,
            object_id=ObjectID(class_id=PROMPT_CLASS_ID, object_id="#panel"),
        )
        self._panel.hide()

        self._title = UILabel(
            relative_rect=Rect(16, 16, panel_width - 32, 28),
            text="How was that experience?",
            manager=self._manager,
            container=self._panel,
            object_id=ObjectID(class_id=PROMPT_CLASS_ID, object_id="#title"),
        )
        self._message = UILabel(
            # Design System v2.0: y=48 (SpacingScale.XXXL) instead of 50
            relative_rect=Rect(16, 48, panel_width - 32, 24),
            text="Give us a quick rating to keep improving the beta!",
            manager=self._manager,
            container=self._panel,
            object_id=ObjectID(class_id=PROMPT_CLASS_ID, object_id="#message"),
        )

        button_width = 56
        spacing = 12
        total_button_width = button_width * 5 + spacing * 4
        start_x = (panel_width - total_button_width) // 2
        self._rating_buttons: List[Any] = []
        for index in range(5):
            rect = Rect(
                start_x + index * (button_width + spacing),
                92,
                button_width,
                48,
            )
            button = UIButton(
                relative_rect=rect,
                text=str(index + 1),
                manager=self._manager,
                container=self._panel,
                object_id=ObjectID(
                    class_id=PROMPT_CLASS_ID,
                    object_id=f"#rating_{index + 1}",
                ),
            )
            self._rating_buttons.append(button)

        self._remind_button = UIButton(
            relative_rect=Rect(16, panel_height - 56, 160, 36),
            text="Remind me later",
            manager=self._manager,
            container=self._panel,
            object_id=ObjectID(
                class_id=PROMPT_CLASS_ID,
                object_id="#remind_later",
            ),
        )
        self._dismiss_button = UIButton(
            relative_rect=Rect(panel_width - 176, panel_height - 56, 160, 36),
            text="Dismiss",
            manager=self._manager,
            container=self._panel,
            object_id=ObjectID(class_id=PROMPT_CLASS_ID, object_id="#dismiss"),
        )

    # ------------------------------------------------------------------
    # Prompt lifecycle
    # ------------------------------------------------------------------
    @property
    def visible(self) -> bool:
        return self._visible

    def trigger(
        self,
        prompt_id: str,
        *,
        message: Optional[str] = None,
        auto_dismiss_seconds: Optional[float] = DEFAULT_AUTO_DISMISS_SECONDS,
    ) -> None:
        self._prompt_id = prompt_id
        self._auto_dismiss_seconds = auto_dismiss_seconds
        self._elapsed = 0.0
        if message:
            self._message.text = message
        self._panel.show()
        self._visible = True
        self._record_event(
            "satisfaction_prompt_shown",
            {
                "prompt_id": prompt_id,
                "auto_dismiss_seconds": auto_dismiss_seconds,
            },
        )
        self._notify_response(False, None)

    def dismiss(self, *, reason: str = "dismissed") -> None:
        if not self._visible:
            return
        self._panel.hide()
        self._visible = False
        self._record_event(
            "satisfaction_prompt_dismissed",
            {
                "prompt_id": self._prompt_id,
                "reason": reason,
            },
        )
        self._notify_response(False, None)

    # ------------------------------------------------------------------
    # UI lifecycle
    # ------------------------------------------------------------------
    def update(self, delta_time: float) -> None:
        if not self._visible:
            return
        self._manager.update(delta_time)
        if self._auto_dismiss_seconds is not None:
            self._elapsed += delta_time
            if self._elapsed >= self._auto_dismiss_seconds:
                self.dismiss(reason="timeout")

    def render(self, surface: PygameSurface) -> None:
        if not self._visible:
            return
        self._manager.draw_ui(surface)

    def handle_event(self, event: PygameEvent) -> bool:
        if not self._visible:
            return False
        self._manager.process_events(event)
        if event.type != USEREVENT:
            return False
        user_type = getattr(event, "user_type", None)
        element = getattr(event, "ui_element", None)
        if user_type == pygame_gui.UI_BUTTON_PRESSED:
            if element in self._rating_buttons:
                rating = self._rating_buttons.index(element) + 1
                self._on_rating_selected(rating)
                return True
            if element == self._remind_button:
                self.dismiss(reason="remind_later")
                return True
            if element == self._dismiss_button:
                self.dismiss(reason="dismiss_button")
                return True
        return False

    # ------------------------------------------------------------------
    # Diagnostics
    # ------------------------------------------------------------------
    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def set_response_hook(
        self,
        callback: Optional[Callable[[str, bool, Optional[int]], None]],
    ) -> None:
        self._response_hook = callback

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _on_rating_selected(self, rating: int) -> None:
        self._record_event(
            "satisfaction_prompt_rating_selected",
            {
                "prompt_id": self._prompt_id,
                "rating": rating,
            },
        )
        self._notify_response(True, rating)
        self._panel.hide()
        self._visible = False

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = SatisfactionPromptEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        LOGGER.debug("Satisfaction prompt event %s: %s", name, details)
        if self._event_logger is not None:
            self._event_logger(event)

    def _notify_response(self, responded: bool, value: Optional[int]) -> None:
        if self._prompt_id is None:
            return
        if responded:
            self._record_event(
                "satisfaction_prompt_response_recorded",
                {
                    "prompt_id": self._prompt_id,
                    "response_value": value,
                },
            )
        if self._response_hook is not None:
            self._response_hook(self._prompt_id, responded, value)


__all__ = [
    "SatisfactionPromptHUD",
    "SatisfactionPromptEvent",
]

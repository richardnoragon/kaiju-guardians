"""Feedback capture menu leveraging pygame_gui elements."""

from __future__ import annotations

import importlib
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Callable, Dict, List, Optional
from uuid import UUID

from kaiju_guardians.qa.feedback.models import (
    MAX_ATTACHMENTS,
    MAX_DESCRIPTION_LENGTH,
    FeedbackCategory,
    FeedbackSeverity,
    FeedbackSubmission,
    feedback_submission_to_dict,
    validate_feedback_submission,
)
from kaiju_guardians.qa.feedback.screenshot_capture import (
    FeedbackScreenshotCapture,
    ScreenshotCaptureError,
)
from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)
from kaiju_guardians.utils.pygame_compat import pygame

pygame_gui = importlib.import_module("pygame_gui")
pygame_gui_core = importlib.import_module("pygame_gui.core")
pygame_gui_elements = importlib.import_module("pygame_gui.elements")

Rect = pygame.Rect
ObjectID = pygame_gui_core.ObjectID
UIButton = pygame_gui_elements.UIButton
UILabel = pygame_gui_elements.UILabel
UIPanel = pygame_gui_elements.UIPanel
UITextBox = pygame_gui_elements.UITextBox
UITextEntryLine = pygame_gui_elements.UITextEntryLine
UIDropDownMenu = pygame_gui_elements.UIDropDownMenu

LOGGER = logging.getLogger(__name__)
USEREVENT = getattr(pygame, "USEREVENT", 32867)
MENU_CLASS_ID = "@feedback_menu"

if TYPE_CHECKING:
    from pygame import Surface as PygameSurface
    from pygame.event import Event as PygameEvent
    from pygame_gui import UIManager as UIManagerType
else:  # pragma: no cover - runtime aliasing
    PygameSurface = pygame.Surface
    PygameEvent = pygame.event.Event
    UIManagerType = object


@dataclass(frozen=True)
class FeedbackMenuEvent:
    """Serialized diagnostic payload for troubleshooting."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
        }
        payload.update(self.details)
        return payload


class FeedbackMenu(MotionReductionMixin):
    """UI panel allowing testers to file structured UX feedback.

    Motion reduction support (WCAG 2.3.3) enabled.
    """

    # Animation durations (subject to motion reduction)
    _DIALOG_SHOW_MS = 200
    _DIALOG_HIDE_MS = 150
    _DROPDOWN_ANIMATION_MS = 150

    def __init__(
        self,
        resolution: tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        capture_service: Optional[FeedbackScreenshotCapture] = None,
        event_logger: Optional[Callable[[FeedbackMenuEvent], None]] = None,
    ) -> None:
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        pygame.init()  # pylint: disable=no-member
        pygame.font.init()  # pylint: disable=no-member

        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._capture_service = capture_service
        self._event_logger = event_logger
        self._visible = True

        self._current_category = FeedbackCategory.BUG
        self._current_severity = FeedbackSeverity.MEDIUM
        self._description: str = ""
        self._attachments: List[str] = []
        self._events: List[FeedbackMenuEvent] = []

        self._root_panel = UIPanel(
            relative_rect=Rect(0, 0, *resolution),
            manager=self._manager,
            starting_height=0,
            object_id=ObjectID(class_id=MENU_CLASS_ID, object_id="#root"),
        )
        self._title = UILabel(
            relative_rect=Rect(32, 32, resolution[0] - 64, 36),
            text="Feedback Reporter",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(class_id=MENU_CLASS_ID, object_id="#title"),
        )
        self._instructions = UITextBox(
            html_text=(
                "<b>Share actionable feedback with the QA team.</b><br>"
                "Categorize the issue, describe what happened, and attach "
                "screenshots where applicable."
            ),
            relative_rect=Rect(32, 80, resolution[0] - 64, 96),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#instructions",
            ),
        )
        self._category_label = UILabel(
            relative_rect=Rect(32, 190, 180, 30),
            text="Category",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#category_label",
            ),
        )
        self._category_dropdown = UIDropDownMenu(
            options_list=[item.value for item in FeedbackCategory],
            starting_option=self._current_category.value,
            relative_rect=Rect(32, 220, 240, 32),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#category_dropdown",
            ),
        )
        self._severity_label = UILabel(
            relative_rect=Rect(296, 190, 180, 30),
            text="Severity",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#severity_label",
            ),
        )
        self._severity_dropdown = UIDropDownMenu(
            options_list=[item.value for item in FeedbackSeverity],
            starting_option=self._current_severity.value,
            relative_rect=Rect(296, 220, 240, 32),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#severity_dropdown",
            ),
        )
        self._description_label = UILabel(
            relative_rect=Rect(32, 270, 220, 30),
            text="Summary",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#description_label",
            ),
        )
        self._description_entry = UITextEntryLine(
            relative_rect=Rect(32, 300, resolution[0] - 64, 36),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#description_entry",
            ),
        )
        self._description_entry.set_text_length_limit(MAX_DESCRIPTION_LENGTH)
        self._char_count_label = UILabel(
            relative_rect=Rect(32, 342, 220, 24),
            text=self._format_char_count(0),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#char_count",
            ),
        )
        self._screenshot_button = UIButton(
            relative_rect=Rect(32, 380, 240, 40),
            text="Capture Screenshot",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#screenshot_button",
            ),
        )
        if self._capture_service is None:
            self._screenshot_button.disable()
        self._attachment_label = UILabel(
            relative_rect=Rect(296, 380, resolution[0] - 328, 40),
            text=self._format_attachment_label(),
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MENU_CLASS_ID,
                object_id="#attachment_label",
            ),
        )

        self._record_event(
            "feedback_menu_initialized",
            {
                "category": self._current_category.value,
                "severity": self._current_severity.value,
            },
        )

    # ------------------------------------------------------------------
    # Visibility control
    # ------------------------------------------------------------------
    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        self._visible = value
        if value:
            self._root_panel.show()
            self._record_event("feedback_menu_shown", {})
        else:
            self._root_panel.hide()
            self._record_event("feedback_menu_hidden", {})

    # ------------------------------------------------------------------
    # UI lifecycle
    # ------------------------------------------------------------------
    def update(self, delta_time: float) -> None:
        if not self._visible:
            return
        self._manager.update(delta_time)

    def render(self, surface: PygameSurface) -> None:
        if not self._visible:
            return
        self._manager.draw_ui(surface)

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_event(self, event: PygameEvent) -> bool:
        if not self._visible:
            return False

        handled = False
        self._manager.process_events(event)
        if event.type == USEREVENT:
            user_type = getattr(event, "user_type", None)
            element = getattr(event, "ui_element", None)
            if user_type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
                handled = self._on_dropdown_changed(
                    element,
                    getattr(event, "text", ""),
                )
            elif user_type == pygame_gui.UI_TEXT_ENTRY_CHANGED:
                handled = self._on_description_changed(
                    getattr(event, "text", ""),
                )
            elif (
                user_type == pygame_gui.UI_BUTTON_PRESSED
                and element == self._screenshot_button
            ):
                handled = self._on_screenshot_requested()
        return handled

    # ------------------------------------------------------------------
    # Public accessors
    # ------------------------------------------------------------------
    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def get_category(self) -> FeedbackCategory:
        return self._current_category

    def get_severity(self) -> FeedbackSeverity:
        return self._current_severity

    def get_description(self) -> str:
        return self._description

    def get_attachments(self) -> List[str]:
        return list(self._attachments)

    def reset_form(self) -> None:
        self._current_category = FeedbackCategory.BUG
        self._current_severity = FeedbackSeverity.MEDIUM
        self._description = ""
        self._attachments.clear()
        self._category_dropdown.selected_option = self._current_category.value
        self._severity_dropdown.selected_option = self._current_severity.value
        self._description_entry.set_text("")
        self._attachment_label.set_text(self._format_attachment_label())
        self._char_count_label.set_text(self._format_char_count(0))
        self._record_event("feedback_menu_reset", {})

    def build_submission(
        self,
        *,
        feedback_id: UUID,
        tester_id: UUID,
        session_id: Optional[UUID] = None,
        satisfaction_rating: Optional[int] = None,
    ) -> FeedbackSubmission:
        submission = FeedbackSubmission(
            feedback_id=feedback_id,
            tester_id=tester_id,
            category=self._current_category,
            description=self._description,
            submitted_at=datetime.now(timezone.utc),
            session_id=session_id,
            satisfaction_rating=satisfaction_rating,
            attachments=list(self._attachments),
            severity=self._current_severity,
        )
        validate_feedback_submission(submission)
        self._record_event(
            "feedback_submission_built",
            feedback_submission_to_dict(submission),
        )
        return submission

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _format_char_count(self, count: int) -> str:
        return f"{count}/{MAX_DESCRIPTION_LENGTH} characters"

    def _format_attachment_label(self) -> str:
        if not self._attachments:
            return "No attachments"
        return ", ".join(self._attachments[:3]) + (
            "" if len(self._attachments) <= 3 else " (more...)"
        )

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = FeedbackMenuEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        LOGGER.debug("Feedback menu event: %s", details)
        if self._event_logger is not None:
            self._event_logger(event)

    def _on_dropdown_changed(self, element: object, value: str) -> bool:
        if element == self._category_dropdown:
            self._current_category = FeedbackCategory(value)
            self._record_event(
                "feedback_category_selected",
                {"category": self._current_category.value},
            )
            return True
        if element == self._severity_dropdown:
            self._current_severity = FeedbackSeverity(value)
            self._record_event(
                "feedback_severity_selected",
                {"severity": self._current_severity.value},
            )
            return True
        return False

    def _on_description_changed(self, text: str) -> bool:
        sanitized = text[:MAX_DESCRIPTION_LENGTH]
        if sanitized != text:
            self._description_entry.set_text(sanitized)
        self._description = sanitized
        self._char_count_label.set_text(self._format_char_count(len(self._description)))
        self._record_event(
            "feedback_description_changed",
            {"length": len(self._description)},
        )
        return True

    def _on_screenshot_requested(self) -> bool:
        if self._capture_service is None:
            return False
        if len(self._attachments) >= MAX_ATTACHMENTS:
            self._record_event(
                "feedback_attachment_limit_reached",
                {"limit": MAX_ATTACHMENTS},
            )
            return True
        try:
            result = self._capture_service.capture()
        except ScreenshotCaptureError as exc:  # pragma: no cover - defensive
            LOGGER.error("Screenshot capture failed: %s", exc)
            self._record_event(
                "feedback_screenshot_failed",
                {"error": str(exc)},
            )
            return True
        self._attachments.append(str(result.relative_path))
        self._attachment_label.set_text(self._format_attachment_label())
        self._record_event(
            "feedback_screenshot_attached",
            {
                "path": str(result.relative_path),
                "count": len(self._attachments),
            },
        )
        return True


__all__ = [
    "FeedbackMenu",
    "FeedbackMenuEvent",
]

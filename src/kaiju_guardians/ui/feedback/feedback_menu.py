"""
Feedback Menu - Integrated In-Game Feedback System

Main menu interface for the feedback collection system:
- Bug reporter access
- Quick satisfaction rating
- Open-ended feedback form
- Telemetry consent management

Accessible via pause menu or dedicated hotkey.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

import pygame

from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)
from kaiju_guardians.ui.feedback.bug_reporter import (
    BugCategory,
    BugReportData,
    BugReporter,
    BugReproducibility,
    BugSeverity,
)
from kaiju_guardians.ui.feedback.feedback_form import (
    FeedbackForm,
    FeedbackFormConfig,
    FeedbackFormData,
    FeedbackPriority,
    FeedbackType,
)
from kaiju_guardians.ui.feedback.satisfaction_rating import (
    RatingContext,
    RatingTrigger,
    SatisfactionRatingConfig,
    SatisfactionRatingData,
    SatisfactionRatingWidget,
)
from kaiju_guardians.ui.feedback.telemetry_manager import (
    ConsentStatus,
    TelemetryCategory,
    TelemetryConfig,
    TelemetryManager,
)

LOGGER = logging.getLogger(__name__)


class FeedbackMenuState(str, Enum):
    """State of the feedback menu."""

    CLOSED = "closed"
    MAIN = "main"  # Main menu showing options
    BUG_REPORT = "bug_report"  # Bug report form
    SATISFACTION = "satisfaction"  # Star rating
    FEEDBACK_FORM = "feedback_form"  # Open feedback form
    CONSENT_PROMPT = "consent_prompt"  # Telemetry consent
    SUCCESS = "success"  # Success message
    ERROR = "error"  # Error message


@dataclass(slots=True)
class FeedbackMenuConfig:
    """Configuration for the feedback menu."""

    position: Tuple[int, int] = (100, 100)
    size: Tuple[int, int] = (600, 500)
    hotkey: int = pygame.K_F12  # Default hotkey to open
    enable_bug_reporter: bool = True
    enable_satisfaction_rating: bool = True
    enable_feedback_form: bool = True
    enable_telemetry: bool = True
    require_consent_first: bool = True
    show_consent_reminder: bool = True
    auto_capture_screenshot: bool = True
    success_message_duration: float = 2.0
    colors: Dict[str, Tuple[int, int, int]] = field(
        default_factory=lambda: {
            "background": (25, 25, 30),
            "panel": (35, 35, 42),
            "text": (255, 255, 255),
            "text_secondary": (180, 180, 190),
            "accent": (100, 150, 255),
            "accent_hover": (120, 170, 255),
            "success": (100, 200, 100),
            "error": (255, 100, 100),
            "border": (60, 60, 70),
            "button": (70, 130, 200),
            "button_hover": (90, 150, 220),
            "button_secondary": (60, 60, 70),
        }
    )


class FeedbackMenu(MotionReductionMixin):
    """
    Main feedback menu integrating all feedback tools.

    Features:
    - Unified menu for all feedback types
    - Telemetry consent management
    - Bug reporter with screenshot
    - Quick satisfaction rating
    - Open-ended feedback form
    - Keyboard and controller navigation
    - Accessibility support
    - Motion reduction support (WCAG 2.3.3)
    """

    # Animation durations (subject to motion reduction)
    _MENU_SHOW_MS = 250
    _MENU_HIDE_MS = 200
    _SUBMENU_TRANSITION_MS = 200
    _MESSAGE_FADE_MS = 150

    def __init__(
        self,
        tester_id: UUID,
        output_dir: Path | str,
        game_version: str = "0.0.0",
        config: Optional[FeedbackMenuConfig] = None,
    ) -> None:
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self._tester_id = tester_id
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._game_version = game_version
        self._config = config or FeedbackMenuConfig()

        self._session_id = uuid4()
        self._state = FeedbackMenuState.CLOSED
        self._previous_state = FeedbackMenuState.CLOSED
        self._consent_granted = False
        self._game_location: Optional[str] = None
        self._current_screen: Optional[pygame.Surface] = None

        # Message state
        self._message: Optional[str] = None
        self._message_type: Optional[str] = None
        self._message_timer: float = 0.0

        # Menu navigation
        self._selected_option: int = 0
        self._menu_options = [
            ("📸 Report a Bug", FeedbackMenuState.BUG_REPORT),
            ("⭐ Rate Your Experience", FeedbackMenuState.SATISFACTION),
            ("💬 Share Feedback", FeedbackMenuState.FEEDBACK_FORM),
            ("⚙️ Telemetry Settings", FeedbackMenuState.CONSENT_PROMPT),
        ]

        # Initialize sub-components
        self._bug_reporter = BugReporter(
            output_dir=self._output_dir / "bug_reports",
            tester_id=tester_id,
            game_version=game_version,
            session_id=self._session_id,
        )

        self._satisfaction_widget = SatisfactionRatingWidget(
            tester_id=tester_id,
            session_id=self._session_id,
        )

        self._feedback_form = FeedbackForm(
            tester_id=tester_id,
            session_id=self._session_id,
        )

        telemetry_config = TelemetryConfig(
            enabled=False,
            storage_path=self._output_dir / "telemetry",
        )
        self._telemetry = TelemetryManager(
            config=telemetry_config,
            storage_path=self._output_dir / "telemetry",
        )

        # Event callbacks
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self._on_bug_report: Optional[Callable[[BugReportData], None]] = None
        self._on_rating: Optional[Callable[[SatisfactionRatingData], None]] = None
        self._on_feedback: Optional[Callable[[FeedbackFormData], None]] = None

        # Set up internal callbacks
        self._setup_internal_callbacks()

    def _setup_internal_callbacks(self) -> None:
        """Set up callbacks between components."""

        def handle_event(name: str, details: Dict[str, Any]) -> None:
            self._emit_event(name, details)
            self._telemetry.track_event(
                TelemetryCategory.FEEDBACK,
                name,
                details,
            )

        self._bug_reporter.register_event_callback(handle_event)
        self._satisfaction_widget.register_event_callback(handle_event)
        self._feedback_form.register_event_callback(handle_event)

        self._satisfaction_widget.set_on_rating_complete(self._on_rating_complete)
        self._feedback_form.set_on_submit(self._on_feedback_submit)
        self._feedback_form.set_on_cancel(self._on_form_cancel)

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for menu events."""
        self._event_callbacks.append(callback)

    def set_on_bug_report(
        self,
        callback: Callable[[BugReportData], None],
    ) -> None:
        """Set callback for bug report submission."""
        self._on_bug_report = callback

    def set_on_rating(
        self,
        callback: Callable[[SatisfactionRatingData], None],
    ) -> None:
        """Set callback for rating submission."""
        self._on_rating = callback

    def set_on_feedback(
        self,
        callback: Callable[[FeedbackFormData], None],
    ) -> None:
        """Set callback for feedback submission."""
        self._on_feedback = callback

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_consent(self, granted: bool) -> None:
        """Set consent status for data collection."""
        self._consent_granted = granted
        self._bug_reporter._consent_granted = granted
        self._satisfaction_widget.set_consent(granted)
        self._feedback_form.set_consent(granted)

        if granted:
            from kaiju_guardians.ui.feedback.telemetry_manager import PrivacyLevel

            self._telemetry.grant_consent(
                self._tester_id,
                categories=set(TelemetryCategory),
                privacy_level=PrivacyLevel.ANONYMOUS,
            )
        else:
            self._telemetry.deny_consent()

    def set_game_location(self, location: str) -> None:
        """Set the current game location for context."""
        self._game_location = location
        self._feedback_form.set_game_location(location)

    def set_game_state_provider(
        self,
        provider: Callable[[], Dict[str, Any]],
    ) -> None:
        """Set a callback to capture current game state."""
        self._bug_reporter.set_game_state_provider(provider)

    def toggle(self, screen: Optional[pygame.Surface] = None) -> None:
        """Toggle the feedback menu open/closed."""
        if self._state == FeedbackMenuState.CLOSED:
            self.open(screen)
        else:
            self.close()

    def open(self, screen: Optional[pygame.Surface] = None) -> None:
        """Open the feedback menu."""
        self._current_screen = screen

        if self._config.require_consent_first and not self._consent_granted:
            if self._telemetry.get_consent_status() == ConsentStatus.NOT_ASKED:
                self._state = FeedbackMenuState.CONSENT_PROMPT
                self._emit_event("feedback_menu_consent_prompt", {})
                return

        self._state = FeedbackMenuState.MAIN
        self._selected_option = 0

        self._emit_event(
            "feedback_menu_opened",
            {
                "session_id": str(self._session_id),
            },
        )

        self._telemetry.track_screen_view("feedback_menu")

    def close(self) -> None:
        """Close the feedback menu."""
        self._state = FeedbackMenuState.CLOSED
        self._satisfaction_widget.hide()
        self._feedback_form.hide()

        self._emit_event("feedback_menu_closed", {})

    def is_open(self) -> bool:
        """Check if the menu is currently open."""
        return self._state != FeedbackMenuState.CLOSED

    def get_state(self) -> FeedbackMenuState:
        """Get the current menu state."""
        return self._state

    # ------------------------------------------------------------------
    # Event Handling
    # ------------------------------------------------------------------

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame events.

        Returns:
            True if the event was consumed, False otherwise.
        """
        # Hotkey to toggle menu
        if event.type == pygame.KEYDOWN:
            if event.key == self._config.hotkey:
                self.toggle(pygame.display.get_surface())
                return True

        if self._state == FeedbackMenuState.CLOSED:
            return False

        # Handle based on current state
        if self._state == FeedbackMenuState.MAIN:
            return self._handle_main_event(event)
        elif self._state == FeedbackMenuState.SATISFACTION:
            return self._satisfaction_widget.handle_event(event)
        elif self._state == FeedbackMenuState.FEEDBACK_FORM:
            return self._feedback_form.handle_event(event)
        elif self._state == FeedbackMenuState.CONSENT_PROMPT:
            return self._handle_consent_event(event)
        elif self._state in (FeedbackMenuState.SUCCESS, FeedbackMenuState.ERROR):
            return self._handle_message_event(event)

        return False

    def _handle_main_event(self, event: pygame.event.Event) -> bool:
        """Handle events in main menu state."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self._selected_option = (self._selected_option - 1) % len(
                    self._menu_options
                )
                return True
            elif event.key == pygame.K_DOWN:
                self._selected_option = (self._selected_option + 1) % len(
                    self._menu_options
                )
                return True
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._select_option(self._selected_option)
                return True
            elif event.key == pygame.K_ESCAPE:
                self.close()
                return True

        return False

    def _handle_consent_event(self, event: pygame.event.Event) -> bool:
        """Handle events in consent prompt state."""
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_y:
                self.set_consent(True)
                self._state = FeedbackMenuState.MAIN
                self._show_message("Telemetry enabled. Thank you!", "success")
                return True
            elif event.key == pygame.K_n:
                self.set_consent(False)
                self._state = FeedbackMenuState.MAIN
                self._show_message(
                    "Telemetry disabled. You can change this in settings.", "info"
                )
                return True
            elif event.key == pygame.K_ESCAPE:
                self.close()
                return True

        return False

    def _handle_message_event(self, event: pygame.event.Event) -> bool:
        """Handle events in message state."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                self._state = FeedbackMenuState.MAIN
                return True
        return False

    def _select_option(self, index: int) -> None:
        """Select a menu option."""
        if index >= len(self._menu_options):
            return

        _, target_state = self._menu_options[index]
        self._previous_state = self._state
        self._state = target_state

        self._emit_event(
            "feedback_menu_option_selected",
            {
                "option_index": index,
                "target_state": target_state.value,
            },
        )

        # Initialize the selected component
        if target_state == FeedbackMenuState.BUG_REPORT:
            self._start_bug_report()
        elif target_state == FeedbackMenuState.SATISFACTION:
            self._satisfaction_widget.show(
                context=RatingContext.OVERALL,
                trigger=RatingTrigger.MANUAL,
            )
        elif target_state == FeedbackMenuState.FEEDBACK_FORM:
            self._feedback_form.show(
                position=(self._config.position[0] + 50, self._config.position[1] + 50),
                size=(self._config.size[0] - 100, self._config.size[1] - 100),
            )

    def _start_bug_report(self) -> None:
        """Start a bug report flow."""
        # In a real implementation, this would show a bug report form
        # For now, create a quick report
        if self._current_screen and self._config.auto_capture_screenshot:
            self._emit_event(
                "bug_report_started",
                {
                    "auto_screenshot": True,
                },
            )

    def _show_message(self, message: str, message_type: str) -> None:
        """Show a temporary message."""
        self._message = message
        self._message_type = message_type
        self._message_timer = self._config.success_message_duration

    # ------------------------------------------------------------------
    # Callbacks
    # ------------------------------------------------------------------

    def _on_rating_complete(self, data: SatisfactionRatingData) -> None:
        """Handle rating completion."""
        self._show_message("Thanks for your rating!", "success")
        self._state = FeedbackMenuState.SUCCESS

        if self._on_rating:
            try:
                self._on_rating(data)
            except Exception as e:
                LOGGER.error("Rating callback failed: %s", e)

    def _on_feedback_submit(self, data: FeedbackFormData) -> None:
        """Handle feedback submission."""
        self._show_message("Thank you for your feedback!", "success")
        self._state = FeedbackMenuState.SUCCESS

        if self._on_feedback:
            try:
                self._on_feedback(data)
            except Exception as e:
                LOGGER.error("Feedback callback failed: %s", e)

    def _on_form_cancel(self) -> None:
        """Handle form cancellation."""
        self._state = FeedbackMenuState.MAIN

    # ------------------------------------------------------------------
    # Quick Bug Report
    # ------------------------------------------------------------------

    def quick_bug_report(
        self,
        title: str,
        description: str,
        category: BugCategory = BugCategory.OTHER,
        severity: BugSeverity = BugSeverity.MEDIUM,
        screen: Optional[pygame.Surface] = None,
    ) -> Optional[BugReportData]:
        """
        Create a quick bug report with minimal input.

        Args:
            title: Brief bug title
            description: Bug description
            category: Bug category
            severity: Bug severity
            screen: Optional screen surface for screenshot

        Returns:
            BugReportData if successful, None otherwise
        """
        if not self._consent_granted:
            LOGGER.warning("Bug report declined: consent not granted")
            return None

        report = self._bug_reporter.create_report(
            title=title,
            description=description,
            category=category,
            severity=severity,
            reproducibility=BugReproducibility.UNKNOWN,
            steps_to_reproduce=[],
            expected_behavior="",
            actual_behavior=description,
            screen=screen,
            capture_screenshot=True,
            consent_granted=self._consent_granted,
        )

        if self._on_bug_report:
            try:
                self._on_bug_report(report)
            except Exception as e:
                LOGGER.error("Bug report callback failed: %s", e)

        return report

    # ------------------------------------------------------------------
    # Update & Render
    # ------------------------------------------------------------------

    def update(self, delta_time: float) -> None:
        """Update menu state."""
        if self._state == FeedbackMenuState.CLOSED:
            return

        # Update message timer
        if self._message_timer > 0:
            self._message_timer -= delta_time
            if self._message_timer <= 0:
                self._message = None
                self._state = FeedbackMenuState.MAIN

        # Update sub-components
        if self._state == FeedbackMenuState.SATISFACTION:
            self._satisfaction_widget.update(delta_time)
        elif self._state == FeedbackMenuState.FEEDBACK_FORM:
            self._feedback_form.update(delta_time)

    def render(self, screen: pygame.Surface) -> None:
        """Render the feedback menu."""
        if self._state == FeedbackMenuState.CLOSED:
            return

        colors = self._config.colors
        pos = self._config.position
        size = self._config.size

        # Draw semi-transparent overlay
        overlay = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (0, 0))

        # Draw main panel
        panel_rect = pygame.Rect(pos[0], pos[1], size[0], size[1])
        pygame.draw.rect(screen, colors["background"], panel_rect)
        pygame.draw.rect(screen, colors["border"], panel_rect, 2)

        # Render based on state
        if self._state == FeedbackMenuState.MAIN:
            self._render_main_menu(screen)
        elif self._state == FeedbackMenuState.SATISFACTION:
            self._render_satisfaction(screen)
        elif self._state == FeedbackMenuState.FEEDBACK_FORM:
            self._feedback_form.render(
                screen,
                (pos[0] + 50, pos[1] + 50),
                (size[0] - 100, size[1] - 100),
            )
        elif self._state == FeedbackMenuState.CONSENT_PROMPT:
            self._render_consent_prompt(screen)
        elif self._state in (FeedbackMenuState.SUCCESS, FeedbackMenuState.ERROR):
            self._render_message(screen)

    def _render_main_menu(self, screen: pygame.Surface) -> None:
        """Render the main menu."""
        colors = self._config.colors
        pos = self._config.position
        size = self._config.size

        # Title
        font_large = pygame.font.Font(None, 32)  # Typography.H3
        font_normal = pygame.font.Font(None, 24)  # Typography.H4

        title = font_large.render("Feedback & Support", True, colors["text"])
        screen.blit(title, (pos[0] + 20, pos[1] + 20))

        # Subtitle
        subtitle = font_normal.render(
            "Help us improve your experience",
            True,
            colors["text_secondary"],
        )
        screen.blit(subtitle, (pos[0] + 20, pos[1] + 60))

        # Menu options
        option_y = pos[1] + 120
        option_height = 50

        for i, (label, _) in enumerate(self._menu_options):
            option_rect = pygame.Rect(
                pos[0] + 20,
                option_y + i * option_height,
                size[0] - 40,
                option_height - 10,
            )

            # Highlight selected
            if i == self._selected_option:
                pygame.draw.rect(
                    screen, colors["accent"], option_rect, border_radius=6
                )  # Design System v2.0: MD
                text_color = colors["text"]
            else:
                pygame.draw.rect(
                    screen, colors["panel"], option_rect, border_radius=6
                )  # Design System v2.0: MD
                text_color = colors["text_secondary"]

            option_text = font_normal.render(label, True, text_color)
            text_rect = option_text.get_rect(
                midleft=(option_rect.x + 15, option_rect.centery)
            )
            screen.blit(option_text, text_rect)

        # Instructions
        font_small = pygame.font.Font(None, 20)  # Typography.H5
        instructions = font_small.render(
            "↑↓ Navigate | Enter Select | Esc Close",
            True,
            colors["text_secondary"],
        )
        screen.blit(instructions, (pos[0] + 20, pos[1] + size[1] - 40))

    def _render_satisfaction(self, screen: pygame.Surface) -> None:
        """Render the satisfaction rating."""
        pos = self._config.position
        size = self._config.size

        center_x = pos[0] + size[0] // 2
        center_y = pos[1] + size[1] // 2

        self._satisfaction_widget.render(screen, (center_x, center_y))

    def _render_consent_prompt(self, screen: pygame.Surface) -> None:
        """Render the consent prompt."""
        colors = self._config.colors
        pos = self._config.position
        size = self._config.size

        font_large = pygame.font.Font(None, 32)
        font_normal = pygame.font.Font(None, 24)

        # Title
        title = font_large.render("Help Us Improve", True, colors["text"])
        screen.blit(title, (pos[0] + 20, pos[1] + 20))

        # Explanation text
        lines = [
            "We'd like to collect anonymous usage data to improve the game.",
            "",
            "This includes:",
            "• Navigation patterns (which menus you visit)",
            "• Performance metrics (FPS, load times)",
            "• Feature usage statistics",
            "• Accessibility feature preferences",
            "",
            "We DO NOT collect:",
            "• Personal information",
            "• Chat messages or usernames",
            "• Exact gameplay recordings",
            "",
            "You can change this setting at any time.",
        ]

        line_y = pos[1] + 70
        for line in lines:
            text = font_normal.render(line, True, colors["text_secondary"])
            screen.blit(text, (pos[0] + 30, line_y))
            line_y += 28

        # Buttons
        font_button = pygame.font.Font(None, 24)  # Typography.H4

        # Yes button
        yes_rect = pygame.Rect(pos[0] + 100, pos[1] + size[1] - 80, 150, 40)
        pygame.draw.rect(
            screen, colors["success"], yes_rect, border_radius=6
        )  # Design System v2.0: MD (buttons)
        yes_text = font_button.render("Yes (Y)", True, colors["text"])
        yes_text_rect = yes_text.get_rect(center=yes_rect.center)
        screen.blit(yes_text, yes_text_rect)

        # No button
        no_rect = pygame.Rect(pos[0] + size[0] - 250, pos[1] + size[1] - 80, 150, 40)
        pygame.draw.rect(
            screen, colors["button_secondary"], no_rect, border_radius=6
        )  # Design System v2.0: MD (buttons)
        no_text = font_button.render("No (N)", True, colors["text"])
        no_text_rect = no_text.get_rect(center=no_rect.center)
        screen.blit(no_text, no_text_rect)

    def _render_message(self, screen: pygame.Surface) -> None:
        """Render success/error message."""
        if not self._message:
            return

        colors = self._config.colors
        pos = self._config.position
        size = self._config.size

        color = (
            colors["success"] if self._message_type == "success" else colors["error"]
        )

        font = pygame.font.Font(None, 32)  # Typography.H3
        text = font.render(self._message, True, color)
        text_rect = text.get_rect(center=(pos[0] + size[0] // 2, pos[1] + size[1] // 2))
        screen.blit(text, text_rect)

        # Progress indicator
        progress = 1.0 - (self._message_timer / self._config.success_message_duration)
        bar_width = size[0] - 100
        bar_rect = pygame.Rect(
            pos[0] + 50,
            pos[1] + size[1] // 2 + 50,
            int(bar_width * progress),
            4,
        )
        pygame.draw.rect(screen, color, bar_rect)

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get feedback collection statistics."""
        return {
            "session_id": str(self._session_id),
            "bug_reports": self._bug_reporter.get_report_count(),
            "satisfaction_ratings": self._satisfaction_widget.get_rating_count(),
            "feedback_submissions": self._feedback_form.get_submission_count(),
            "average_rating": self._satisfaction_widget.get_average_rating(),
            "telemetry_enabled": self._telemetry.is_consent_granted(),
            "telemetry_events": self._telemetry.get_event_count(),
            "consent_status": self._telemetry.get_consent_status().value,
        }


__all__ = [
    "FeedbackMenuState",
    "FeedbackMenuConfig",
    "FeedbackMenu",
]

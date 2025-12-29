"""Main menu implementation backed by pygame_gui.

DEPRECATED: This module is deprecated as of 2025-12-24.
Use MainMenuV2 from kaiju_guardians.ui.menus.main_menu_v2 instead.

This legacy implementation will be removed in version 2.0.
See docs/migration/main_menu_v1_to_v2.md for migration guide.
"""

from __future__ import annotations

import importlib
import logging
import time
import warnings
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Tuple,
    cast,
)

from kaiju_guardians.gameplay.game_modes import (
    arcade_mode_loader,
    get_settings_menu,
    open_settings_panel,
    quit_to_desktop,
    story_mode_loader,
    tutorial_sequence_loader,
)
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.models import TelemetryValidationError
from kaiju_guardians.ui.themes.responsive_layouts import (
    MainMenuLayout,
    ResponsiveLayoutManager,
)
from kaiju_guardians.utils.pygame_compat import (
    ensure_direction_constants,
    pygame,
)

ensure_direction_constants()

pygame_gui = importlib.import_module("pygame_gui")
pygame_gui_core = importlib.import_module("pygame_gui.core")
pygame_gui_elements = importlib.import_module("pygame_gui.elements")

Rect = pygame.Rect
ObjectID = pygame_gui_core.ObjectID
UIPanel = pygame_gui_elements.UIPanel
UIButton = pygame_gui_elements.UIButton
UILabel = pygame_gui_elements.UILabel
UITextBox = pygame_gui_elements.UITextBox

if TYPE_CHECKING:
    import pygame as PygameModule
    from pygame_gui import UIManager as UIManagerType
    from pygame_gui.elements import UIButton as UIButtonType

    from kaiju_guardians.ui.menus.settings_menu import SettingsMenu
else:
    UIManagerType = Any
    UIButtonType = Any
    PygameModule = pygame

logger = logging.getLogger(__name__)

MAIN_MENU_CLASS_ID = "@main_menu"
MAIN_MENU_BUTTON_CLASS_ID = "@main_menu_button"
MAIN_MENU_LABEL_CLASS_ID = "@main_menu_label"
MAIN_MENU_TITLE_CLASS_ID = "@main_menu_title"
SRCALPHA = getattr(pygame, "SRCALPHA", 65536)
KEYDOWN = getattr(pygame, "KEYDOWN", 768)
K_ESCAPE = getattr(pygame, "K_ESCAPE", 27)
K_BACKSPACE = getattr(pygame, "K_BACKSPACE", 8)
USEREVENT = getattr(pygame, "USEREVENT", 32867)
PYGAME_ERROR = getattr(pygame, "error", RuntimeError)
if isinstance(PYGAME_ERROR, type) and issubclass(PYGAME_ERROR, BaseException):
    BACKGROUND_EXCEPTIONS: Tuple[type[BaseException], ...] = (
        PYGAME_ERROR,
        OSError,
    )
else:
    BACKGROUND_EXCEPTIONS = (OSError,)

FONT_PRELOAD_EXCEPTIONS: Tuple[type[BaseException], ...] = BACKGROUND_EXCEPTIONS + (
    ValueError,
)


class MenuAction(Enum):
    """Supported navigation actions."""

    STORY = auto()
    ARCADE = auto()
    SETTINGS = auto()
    TUTORIAL = auto()
    QUIT = auto()
    BACK = auto()


@dataclass(frozen=True)
class MainMenuEvent:
    """Structured diagnostic payload for menu activity."""

    name: str
    timestamp: float
    view: str
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
            "view": self.view,
        }
        payload.update(self.details)
        return payload


MenuCallback = Callable[[], Optional[bool]]


class MenuCallbackError(RuntimeError):
    """Raised when a menu callback signals a failure."""


class MainMenu:
    """Primary beta navigation menu using pygame_gui widgets.

    .. deprecated:: 2025-12-24
        This class is deprecated. Use :class:`MainMenuV2` instead.
        See docs/migration/main_menu_v1_to_v2.md for migration guide.

    This legacy implementation will be removed in version 2.0.
    """

    # Deprecation tracking
    _deprecation_warning_issued = False
    _instance_count = 0

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        background_image: Optional[Path | str] = None,
        telemetry: Optional[UXTelemetryCollector] = None,
        callbacks: Optional[Dict[MenuAction, MenuCallback]] = None,
        layout_manager: Optional[ResponsiveLayoutManager] = None,
        event_logger: Optional[Callable[[MainMenuEvent], None]] = None,
    ) -> None:
        # Issue deprecation warning (only once per process unless forced)
        MainMenu._instance_count += 1
        if not MainMenu._deprecation_warning_issued:
            warnings.warn(
                "MainMenu is deprecated and will be removed in version 2.0. "
                "Please migrate to MainMenuV2. See docs/migration/main_menu_v1_to_v2.md",
                DeprecationWarning,
                stacklevel=2,
            )
            MainMenu._deprecation_warning_issued = True

        # Log usage for monitoring
        logger.warning(
            "Deprecated MainMenu instantiated (instance #%d). "
            "Consider migrating to MainMenuV2.",
            MainMenu._instance_count,
        )

        pygame.init()  # pylint: disable=no-member
        pygame.font.init()  # pylint: disable=no-member

        self._resolution = resolution
        self._layout_manager = layout_manager or ResponsiveLayoutManager()
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._preload_fonts()
        self._active_update_interval = 1.0 / 60.0
        self._idle_update_interval = 1.0 / 20.0
        self._activity_boost_duration = 0.6
        self._activity_time_remaining = self._activity_boost_duration
        self._max_accumulated_time = 0.1
        self._pending_update_time = 0.0
        self._force_update = True
        temp_surface = pygame.Surface(resolution)
        self._composited_surface = temp_surface.convert()
        self._ui_dirty = True
        self._telemetry = telemetry
        self._event_logger = event_logger
        default_callbacks: Dict[MenuAction, MenuCallback] = {
            MenuAction.STORY: story_mode_loader,
            MenuAction.ARCADE: arcade_mode_loader,
            MenuAction.SETTINGS: open_settings_panel,
            MenuAction.TUTORIAL: tutorial_sequence_loader,
            MenuAction.QUIT: quit_to_desktop,
        }
        self._callbacks = dict(default_callbacks)
        if callbacks:
            self._callbacks.update(callbacks)
        self._visible = True
        self._current_view = "root"
        self._events: List[MainMenuEvent] = []
        self._last_action: Optional[MenuAction] = None

        self._background = self._build_background(background_image)
        layout: MainMenuLayout = self._layout_manager.build_main_menu_layout(
            resolution,
        )
        self._layout = layout
        self._record_event(
            "layout_profile_selected",
            profile=layout.decision.profile,
            aspect_ratio=layout.decision.aspect_ratio,
            safe_area=list(layout.decision.safe_area),
            ui_scale=layout.decision.ui_scale,
        )
        self._root_panel = UIPanel(
            relative_rect=Rect(0, 0, *resolution),
            manager=self._manager,
            starting_height=0,
            object_id=ObjectID(
                class_id=MAIN_MENU_CLASS_ID,
                object_id="#root_panel",
            ),
        )

        self._title_label = UILabel(
            relative_rect=Rect(*layout.title_rect),
            text="Kaiju Guardians",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_TITLE_CLASS_ID,
                object_id="#heading",
            ),
        )

        self._button_area = UIPanel(
            relative_rect=Rect(*layout.button_panel_rect),
            manager=self._manager,
            container=self._root_panel,
            starting_height=1,
            object_id=ObjectID(
                class_id=MAIN_MENU_CLASS_ID,
                object_id="#button_panel",
            ),
        )

        self._buttons: Dict[MenuAction, UIButtonType] = {}
        self._element_actions: Dict[Any, MenuAction] = {}
        self._settings_menu: Optional["SettingsMenu"] = None
        self._build_navigation_buttons()

        self._placeholder_panel = UIPanel(
            relative_rect=Rect(*layout.placeholder_panel_rect),
            manager=self._manager,
            starting_height=2,
            visible=False,
            object_id=ObjectID(
                class_id=MAIN_MENU_CLASS_ID,
                object_id="#placeholder",
            ),
        )
        self._placeholder_text = UITextBox(
            html_text="",
            relative_rect=Rect(*layout.placeholder_text_rect),
            manager=self._manager,
            container=self._placeholder_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_CLASS_ID,
                object_id="#placeholder_text",
            ),
        )
        self._placeholder_back = UIButton(
            relative_rect=Rect(*layout.placeholder_button_rect),
            text="Return to Main Menu",
            manager=self._manager,
            container=self._placeholder_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_BUTTON_CLASS_ID,
                object_id="#placeholder_back",
            ),
        )

        self._element_actions[self._placeholder_back] = MenuAction.BACK

        self._record_event("menu_initialized")
        self._prime_render_cache()

    # ------------------------------------------------------------------
    # Menu lifecycle
    # ------------------------------------------------------------------
    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        self._visible = value
        self._flag_ui_refresh()
        if value:
            self._record_event("menu_shown")
        else:
            self._record_event("menu_hidden")
        self._root_panel.visible = value
        if not value:
            self._placeholder_panel.hide()
            if self._settings_menu is not None:
                self._settings_menu.hide()

    @property
    def last_action(self) -> Optional[MenuAction]:
        return self._last_action

    @property
    def current_view(self) -> str:
        return self._current_view

    def show(self) -> None:
        self.visible = True

    def hide(self) -> None:
        self.visible = False

    def reset(self) -> None:
        self._last_action = None
        self._current_view = "root"
        self._placeholder_panel.hide()
        self._root_panel.show()
        if self._settings_menu is not None:
            self._settings_menu.hide()
        self._flag_ui_refresh()

    # ------------------------------------------------------------------
    # Rendering pipeline
    # ------------------------------------------------------------------
    def update(self, delta_time: float) -> None:
        if not self._visible:
            return
        self._tick_ui_manager(delta_time)
        if self._current_view == "settings" and self._settings_menu is not None:
            self._settings_menu.update(delta_time)

    def render(self, surface: PygameModule.Surface) -> None:
        if not self._visible:
            return
        if self._current_view == "settings" and self._settings_menu is not None:
            surface.blit(self._background, (0, 0))
            self._settings_menu.render(surface)
        else:
            self._render_cached_ui(surface)

    def _tick_ui_manager(self, delta_time: float) -> None:
        if delta_time <= 0:
            return
        self._activity_time_remaining = max(
            0.0,
            self._activity_time_remaining - delta_time,
        )
        is_active = self._activity_time_remaining > 0.0
        if not is_active and not self._force_update:
            self._pending_update_time = 0.0
            return
        target_interval = (
            self._active_update_interval if is_active else self._idle_update_interval
        )
        self._pending_update_time = min(
            self._pending_update_time + delta_time,
            self._max_accumulated_time,
        )
        should_force = self._force_update and self._pending_update_time > 0.0
        should_update = self._pending_update_time >= target_interval or should_force
        if not should_update:
            return
        step = self._pending_update_time if should_force else target_interval
        self._manager.update(step)
        self._pending_update_time = max(self._pending_update_time - step, 0.0)
        self._ui_dirty = True
        self._force_update = False

    def _render_cached_ui(self, surface: PygameModule.Surface) -> None:
        if self._ui_dirty:
            self._composited_surface.blit(self._background, (0, 0))
            self._manager.draw_ui(self._composited_surface)
            self._ui_dirty = False
        surface.blit(self._composited_surface, (0, 0))

    def _preload_fonts(self) -> None:
        preload_fonts = getattr(self._manager, "preload_fonts", None)
        if not callable(preload_fonts):
            return
        font_requests = [
            {
                "name": "noto_sans",
                "point_size": 14,
                "style": "regular",
                "antialiased": 1,
            },
            {
                "name": "noto_sans",
                "point_size": 14,
                "style": "bold",
                "antialiased": 1,
            },
            {
                "name": "noto_sans",
                "point_size": 18,
                "style": "bold",
                "antialiased": 1,
            },
            {
                "name": "noto_sans",
                "point_size": 24,
                "style": "bold",
                "antialiased": 1,
            },
        ]
        try:
            preload_fonts(font_requests)
        except FONT_PRELOAD_EXCEPTIONS:  # pragma: no cover
            logger.debug("Font preload skipped", exc_info=True)

    def _flag_ui_refresh(self) -> None:
        self._force_update = True
        self._ui_dirty = True
        self._mark_activity()

    def _mark_activity(self) -> None:
        self._activity_time_remaining = self._activity_boost_duration

    def _prime_render_cache(self) -> None:
        temp_surface = pygame.Surface(self._resolution).convert()
        self._render_cached_ui(temp_surface)
        self._force_update = False

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def handle_event(self, event: PygameModule.event.Event) -> bool:
        if not self._visible:
            return False

        if event.type == KEYDOWN and event.key in {K_ESCAPE, K_BACKSPACE}:
            if self._handle_back_navigation():
                return True

        if self._current_view == "settings" and self._settings_menu is not None:
            return self._settings_menu.handle_event(event)

        consumed = False
        self._manager.process_events(event)
        self._flag_ui_refresh()
        if event.type == USEREVENT:
            user_type = getattr(event, "user_type", None)
            element = getattr(event, "ui_element", None)
            if (
                user_type == pygame_gui.UI_BUTTON_PRESSED
                and element in self._element_actions
            ):
                action = self._element_actions[element]
                self._on_action_invoked(action)
                consumed = True

        return consumed

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------
    def register_callback(
        self,
        action: MenuAction,
        callback: MenuCallback,
    ) -> None:
        self._callbacks[action] = callback

    def get_button(self, action: MenuAction) -> UIButtonType:
        return self._buttons[action]

    def get_event_history(self) -> List[Dict[str, Any]]:
        return [event.to_dict() for event in self._events]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _build_background(
        self,
        background_image: Optional[Path | str],
    ) -> PygameModule.Surface:
        surface = pygame.Surface(self._resolution).convert()
        surface.fill((10, 12, 28))

        if background_image:
            try:
                image_path = Path(background_image)
                loaded = pygame.image.load(image_path).convert()
                scaled = pygame.transform.scale(loaded, self._resolution)
                surface.blit(scaled, (0, 0))
                self._record_event("background_loaded", path=str(image_path))
                return cast(PygameModule.Surface, surface)
            except BACKGROUND_EXCEPTIONS as exc:
                # pragma: no cover - defensive
                logger.warning("Failed to load main menu background: %s", exc)

        # Gradient colors - use theme colors if available
        theme = getattr(self, "_theme", None)
        if theme:
            bg = theme.get_color("background")
            primary = theme.get_color("primary")
            top_color = pygame.Color(bg.r, bg.g + 10, bg.b + 30)
            bottom_color = pygame.Color(primary.r, primary.g, primary.b + 20)
        else:
            top_color = pygame.Color(18, 28, 58)
            bottom_color = pygame.Color(64, 30, 84)
        width, height = self._resolution
        for y in range(height):
            blend = y / max(height - 1, 1)
            color = top_color.lerp(bottom_color, blend)
            pygame.draw.line(surface, color, (0, y), (width, y), 1)

        # Dark overlay for readability - use theme background with alpha
        overlay = pygame.Surface(self._resolution, SRCALPHA)
        if theme:
            bg = theme.get_color("background")
            overlay.fill((bg.r, bg.g, bg.b + 6, 140))
        else:
            overlay.fill((16, 16, 22, 140))
        surface.blit(overlay, (0, 0))
        return cast(PygameModule.Surface, surface)

    def _build_navigation_buttons(self) -> None:
        labels = {
            MenuAction.STORY: "Story Mode",
            MenuAction.ARCADE: "Arcade Mode",
            MenuAction.SETTINGS: "Settings",
            MenuAction.TUTORIAL: "Tutorial",
            MenuAction.QUIT: "Quit",
        }

        y_offset = 20
        for action, label in labels.items():
            button = UIButton(
                relative_rect=Rect(50, y_offset, 300, 50),
                text=label,
                manager=self._manager,
                container=self._button_area,
                object_id=ObjectID(
                    class_id=MAIN_MENU_BUTTON_CLASS_ID,
                    object_id=f"#{action.name.lower()}",
                ),
            )
            self._buttons[action] = button
            self._element_actions[button] = action
            y_offset += 60

        subtitle = UILabel(
            relative_rect=Rect(0, y_offset + 10, 400, 30),
            text="Beta build navigation",
            manager=self._manager,
            container=self._button_area,
            object_id=ObjectID(
                class_id=MAIN_MENU_LABEL_CLASS_ID,
                object_id="#subtitle",
            ),
        )
        subtitle.set_text("Beta build navigation")

    def _on_action_invoked(self, action: MenuAction) -> None:
        self._last_action = action
        source_view = self._current_view
        self._record_event(
            "button_pressed",
            action=action.name,
            view=self._current_view,
        )

        start = time.perf_counter()
        try:
            handled = self._invoke_callback(action)
        except MenuCallbackError as exc:
            self._record_event(
                "callback_error",
                action=action.name,
                error=str(exc),
            )
            logger.exception("Menu callback failed for %s", action.name)
            handled = False
        duration_ms = int((time.perf_counter() - start) * 1000)

        if handled:
            self._record_event("callback_handled", action=action.name)
            if action == MenuAction.SETTINGS:
                self._show_settings_overlay()
            elif action in {
                MenuAction.STORY,
                MenuAction.ARCADE,
                MenuAction.TUTORIAL,
                MenuAction.QUIT,
            }:
                self.hide()
        else:
            self._record_event("callback_unhandled", action=action.name)
            self._show_placeholder(action)

        self._record_transition_telemetry(
            action,
            source_view,
            handled,
            duration_ms,
        )

    def _record_transition_telemetry(
        self,
        action: MenuAction,
        source_view: str,
        handled: bool,
        duration_ms: int,
    ) -> None:
        if not self._telemetry or action == MenuAction.BACK:
            return
        callback_ref = self._callbacks.get(action)
        metadata: Dict[str, Any] = {}
        if callback_ref is not None:
            callback_name = getattr(callback_ref, "__name__", None)
            metadata["callback"] = (
                callback_name if callback_name else repr(callback_ref)
            )
        try:
            self._telemetry.record_menu_transition(
                target=action.name.lower(),
                source_view=source_view,
                duration_ms=duration_ms,
                handled=handled,
                result_view=self._current_view,
                metadata=metadata or None,
            )
        except TelemetryValidationError as exc:
            # pragma: no cover - defensive
            logger.warning(
                "Failed to record menu transition telemetry: %s",
                exc,
            )

    def _invoke_callback(self, action: MenuAction) -> bool:
        callback = self._callbacks.get(action)
        if callback is None:
            callback = self._create_stub_callback(action)
            self._callbacks[action] = callback

        try:
            result = callback()
        except Exception as exc:  # noqa: BLE001
            raise MenuCallbackError(str(exc)) from exc
        return True if result is None else bool(result)

    def _show_placeholder(self, action: MenuAction) -> None:
        if action == MenuAction.BACK:
            self._return_to_main()
            return

        message = self._placeholder_message_for(action)
        self._placeholder_text.set_text(message)
        self._placeholder_panel.show()
        self._root_panel.hide()
        self._current_view = action.name.lower()
        self._record_event("view_changed", view=self._current_view)

    def _show_settings_overlay(self) -> None:
        menu = get_settings_menu()
        if menu is None:
            self._record_event("settings_menu_missing")
            self._show_placeholder(MenuAction.SETTINGS)
            return
        self._settings_menu = menu
        self._settings_menu.show()
        self._root_panel.hide()
        self._placeholder_panel.hide()
        self._current_view = "settings"
        self._record_event("view_changed", view=self._current_view)

    def _placeholder_message_for(self, action: MenuAction) -> str:
        if action == MenuAction.SETTINGS:
            return (
                "<b>Settings menu unavailable</b><br/>\n"
                "The settings panel failed to initialise. "
                "Press ESC or click Return to Main Menu."
            )
        if action == MenuAction.TUTORIAL:
            return (
                "<b>Tutorial launch</b><br/>\n"
                "Tutorial loader will hand off to the guided onboarding when"
                " available."
            )
        if action == MenuAction.STORY:
            return (
                "<b>Story mode</b><br/>\n"
                "Story mode loader is pending integration; "
                "this stub keeps the telemetry counters consistent."
            )
        if action == MenuAction.ARCADE:
            return "<b>Arcade mode</b><br/>\n" "Arcade hand-off is under construction."
        if action == MenuAction.QUIT:
            return (
                "<b>Quit</b><br/>\n"
                "The quit handler is not wired; dismiss to stay on the main"
                " menu."
            )
        return "Navigation placeholder."

    def _handle_back_navigation(self) -> bool:
        settings_visible = (
            self._settings_menu is not None and self._settings_menu.visible
        )
        if (
            self._current_view == "root"
            and not self._placeholder_panel.visible
            and not settings_visible
        ):
            return False
        self._record_event("escape_to_main_menu", view=self._current_view)
        self._return_to_main()
        back_callback = self._callbacks.get(MenuAction.BACK)
        if back_callback:
            try:
                self._invoke_callback(MenuAction.BACK)
            except MenuCallbackError as exc:
                self._record_event(
                    "callback_error",
                    action=MenuAction.BACK.name,
                    error=str(exc),
                )
                logger.warning("Back callback failed: %s", exc)
        return True

    def _return_to_main(self) -> None:
        self._placeholder_panel.hide()
        self._root_panel.show()
        if self._settings_menu is not None:
            self._settings_menu.hide()
        self._current_view = "root"
        self._record_event("view_changed", view=self._current_view)

    def _record_event(self, name: str, **details: Any) -> None:
        event = MainMenuEvent(
            name=name,
            timestamp=time.time(),
            view=self._current_view,
            details=details,
        )
        self._events.append(event)
        if self._event_logger:
            self._event_logger(event)
        logger.debug("MainMenu event %s: %s", name, details)

    def _create_stub_callback(self, action: MenuAction) -> MenuCallback:
        def _stub() -> bool:
            logger.info("Main menu action %s stub invoked", action.name)
            return False

        return _stub

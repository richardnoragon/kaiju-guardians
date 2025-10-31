"""Settings menu implementation with tabbed panes and live persistence."""

from __future__ import annotations

import logging
from collections import deque
from contextlib import suppress
from dataclasses import asdict, dataclass
from typing import (
    TYPE_CHECKING,
    Any,
    Callable,
    Deque,
    Dict,
    List,
    Optional,
    Tuple,
    cast,
)

import pygame_gui
import pygame_gui.elements

from kaiju_guardians.rendering.accessibility import (
    AccessibilityProfileService,
    ColorblindShader,
    profile_to_dict,
    profile_to_snapshot,
)
from kaiju_guardians.rendering.accessibility.models import (
    AccessibilityProfile,
    AccessibilityProfileValidationError,
)
from kaiju_guardians.rendering.motion_controller import MotionController
from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.models import (
    ColorblindMode,
    MotionReductionLevel,
    TelemetryValidationError,
    TextScale,
)
from kaiju_guardians.ui.themes.text_scaling import TextScalingController
from kaiju_guardians.utils.pygame_compat import (
    ensure_direction_constants,
    pygame,
)

ensure_direction_constants()

Rect = pygame.Rect
UIButton = pygame_gui.elements.UIButton
UILabel = pygame_gui.elements.UILabel
UIPanel = pygame_gui.elements.UIPanel
UIHorizontalSlider = pygame_gui.elements.UIHorizontalSlider
UIDropDownMenu = pygame_gui.elements.UIDropDownMenu
ObjectID = pygame_gui.core.ObjectID

KEYDOWN = getattr(pygame, "KEYDOWN", 768)
K_Z = getattr(pygame, "K_z", ord("z"))
KMOD_CTRL = getattr(pygame, "KMOD_CTRL", 0x0001)
KMOD_META = getattr(pygame, "KMOD_META", 0x0000)
KMOD_NONE = getattr(pygame, "KMOD_NONE", 0x0000)

logger = logging.getLogger(__name__)

PYGAME_ERROR = getattr(pygame, "error", RuntimeError)
if isinstance(PYGAME_ERROR, type) and issubclass(PYGAME_ERROR, BaseException):
    FONT_PRELOAD_EXCEPTIONS: Tuple[type[BaseException], ...] = (
        PYGAME_ERROR,
        OSError,
        ValueError,
    )
else:
    FONT_PRELOAD_EXCEPTIONS = (OSError, ValueError)

_ACCESSIBILITY_FIELD_MAP = {
    "colorblind_mode": "colorblind_mode",
    "text_scale": "text_scale",
    "high_contrast_mode": "high_contrast_enabled",
    "motion_reduction_level": "motion_reduction_level",
}

if TYPE_CHECKING:
    from pygame import Surface
    from pygame.event import Event as PygameEvent
    from pygame_gui import UIManager


@dataclass(frozen=True)
class SettingsMenuEvent:
    """Structured event payload for menu diagnostics."""

    name: str
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {"name": self.name}
        payload.update(self.details)
        return payload


@dataclass
class ControlBinding:
    """Maps a UI control to a settings attribute."""

    category: str
    attribute: str
    control_type: str
    value_type: str
    label_text: str
    element: Any
    label_element: Optional[UILabel] = None
    options: Optional[List[str]] = None
    value_range: Optional[Tuple[float, float]] = None


class SettingsMenu:
    """Tabbed settings surface backed by SettingsManager persistence."""

    _TAB_ORDER = ["video", "audio", "accessibility", "controls", "gameplay"]

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional["UIManager"] = None,
        settings_manager: Optional[SettingsManager] = None,
        telemetry: Optional[UXTelemetryCollector] = None,
        accessibility_service: Optional[AccessibilityProfileService] = None,
        colorblind_shader: Optional[ColorblindShader] = None,
        text_scaling_controller: Optional[TextScalingController] = None,
        motion_controller: Optional[MotionController] = None,
        event_logger: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> None:
        pygame.init()
        pygame.font.init()

        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._preload_fonts()
        self._active_update_interval = 1.0 / 60.0
        self._idle_update_interval = 1.0 / 20.0
        self._activity_boost_duration = 0.8
        self._activity_time_remaining = self._activity_boost_duration
        self._max_accumulated_time = 0.1
        self._pending_update_time = 0.0
        self._force_update = True
        self._ui_dirty = True

        self._external_event_logger = event_logger

        self.settings_manager = settings_manager or SettingsManager()
        self._telemetry = telemetry
        self._colorblind_shader = colorblind_shader
        self._text_scaling_controller = text_scaling_controller
        self._motion_controller = motion_controller

        self._profile = self.settings_manager.load_settings()

        self._own_accessibility_service = accessibility_service is None
        self._accessibility_service = (
            accessibility_service
            if accessibility_service is not None
            else AccessibilityProfileService(self.settings_manager)
        )
        self._accessibility_history: Deque[AccessibilityProfile] = deque(maxlen=20)
        self._high_contrast_active = bool(
            self._profile.accessibility.high_contrast_mode
        )

        self._events: List[SettingsMenuEvent] = []
        self._setting_bindings: Dict[Tuple[str, str], ControlBinding] = {}
        self._control_bindings: Dict[Any, ControlBinding] = {}
        self._reset_buttons: Dict[str, UIButton] = {}
        self._tab_buttons: Dict[str, UIButton] = {}
        self._tab_panels: Dict[str, UIPanel] = {}

        self._active_tab: str = "video"
        self._visible = True

        self._ui_surface = self._allocate_render_surface()
        self._background_surface = self._allocate_render_surface()

        self._root_panel = UIPanel(
            relative_rect=Rect(0, 0, *resolution),
            manager=self._manager,
            starting_height=1,
            object_id=ObjectID(class_id="@settings_menu", object_id="#root"),
        )

        self._build_tab_header()
        self._build_tabs()
        self._activate_tab(self._active_tab)
        self._sync_controls_from_profile()
        self._ensure_accessibility_helpers_initialised()
        self._initialise_background_surface()
        self._record_event(
            "settings_menu_initialized",
            active_tab=self._active_tab,
            categories=list(self._TAB_ORDER),
        )
        self._prime_render_cache()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    @property
    def visible(self) -> bool:
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        self._visible = value
        if value:
            self._root_panel.show()
            self._record_event("menu_shown", active_tab=self._active_tab)
        else:
            self._root_panel.hide()
            self._record_event("menu_hidden", active_tab=self._active_tab)
        self._flag_ui_refresh()

    @property
    def active_tab(self) -> str:
        return self._active_tab

    def show(self) -> None:
        self.visible = True

    def hide(self) -> None:
        self.visible = False

    def update(self, delta_time: float) -> None:
        if not self._visible:
            return
        self._tick_ui_manager(delta_time)

    def render(self, surface: "Surface") -> None:
        if not self._visible:
            return
        self._render_cached_ui(surface)

    def dispose(self) -> None:
        """Release UI resources created for the settings menu."""

        self._record_event(
            "settings_menu_teardown_start",
            active_tab=self._active_tab,
            event_count=len(self._events),
        )

        service_closed = False
        if self._own_accessibility_service and self._accessibility_service is not None:
            with suppress(Exception):
                self._accessibility_service.close()
                service_closed = True

        released_panels = len(self._tab_panels)
        released_tab_buttons = len(self._tab_buttons)
        released_reset_buttons = len(self._reset_buttons)

        with suppress(Exception):
            for panel in self._tab_panels.values():
                panel.kill()
        with suppress(Exception):
            for button in self._tab_buttons.values():
                button.kill()
        with suppress(Exception):
            for button in self._reset_buttons.values():
                button.kill()
        with suppress(Exception):
            if self._root_panel is not None:
                self._root_panel.kill()
        self._tab_panels.clear()
        self._tab_buttons.clear()
        self._reset_buttons.clear()
        self._control_bindings.clear()
        self._setting_bindings.clear()
        self._root_panel = None

        manager = self._manager
        with suppress(Exception):
            if manager is not None:
                manager.clear_and_reset()
        self._manager = None

        ui_surface_present = bool(getattr(self, "_ui_surface", None))
        background_surface_present = bool(getattr(self, "_background_surface", None))
        self._ui_surface = None
        self._background_surface = None
        self._force_update = False
        self._ui_dirty = False

        self._record_event(
            "settings_menu_teardown_complete",
            active_tab=self._active_tab,
            remaining_events=len(self._events),
            service_closed=service_closed,
            released_panels=released_panels,
            released_tab_buttons=released_tab_buttons,
            released_reset_buttons=released_reset_buttons,
            ui_surface_released=ui_surface_present,
            background_surface_released=background_surface_present,
        )
        self._external_event_logger = None

    def handle_event(self, event: "PygameEvent") -> bool:
        if not self._visible:
            return False

        if event.type == KEYDOWN and self._active_tab == "accessibility":
            modifiers = getattr(event, "mod", KMOD_NONE)
            if (
                modifiers & (KMOD_CTRL | KMOD_META)
                and getattr(event, "key", None) == K_Z
            ):
                return self._undo_last_accessibility_change()

        consumed = False
        if event.type == pygame.USEREVENT:
            if event.user_type == pygame_gui.UI_BUTTON_PRESSED:
                consumed = self._handle_button_press(event.ui_element)
            elif event.user_type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
                consumed = self._handle_slider_moved(
                    event.ui_element,
                    event.value,
                )
            elif event.user_type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
                consumed = self._handle_dropdown_changed(
                    event.ui_element,
                    event.text,
                )

        self._manager.process_events(event)
        self._flag_ui_refresh()
        return consumed

    def get_event_history(self) -> List[Dict[str, Any]]:
        return [event.to_dict() for event in self._events]

    def get_control(self, category: str, attribute: str) -> Optional[Any]:
        binding = self._setting_bindings.get((category, attribute))
        return binding.element if binding else None

    def get_reset_button(self, category: str) -> Optional[UIButton]:
        return self._reset_buttons.get(category)

    def get_tab_button(self, category: str) -> Optional[UIButton]:
        return self._tab_buttons.get(category)

    # ------------------------------------------------------------------
    # Internal construction helpers
    # ------------------------------------------------------------------
    def _build_tab_header(self) -> None:
        button_width = (self._resolution[0] - 40) // len(self._TAB_ORDER)
        for index, category in enumerate(self._TAB_ORDER):
            button_rect = Rect(
                20 + index * button_width,
                10,
                button_width - 5,
                40,
            )
            button = UIButton(
                relative_rect=button_rect,
                text=category.title(),
                manager=self._manager,
                container=self._root_panel,
                object_id=ObjectID(
                    class_id="@settings_menu_tab_button",
                    object_id=f"#tab_{category}",
                ),
            )
            self._tab_buttons[category] = button

    def _build_tabs(self) -> None:
        for index, category in enumerate(self._TAB_ORDER):
            panel_rect = Rect(
                20,
                60,
                self._resolution[0] - 40,
                self._resolution[1] - 120,
            )
            panel = UIPanel(
                relative_rect=panel_rect,
                starting_height=index,
                manager=self._manager,
                container=self._root_panel,
                object_id=ObjectID(
                    class_id="@settings_menu_tab_panel",
                    object_id=f"#panel_{category}",
                ),
            )
            self._tab_panels[category] = panel
            if category == "video":
                self._build_video_controls(panel)
            elif category == "audio":
                self._build_audio_controls(panel)
            elif category == "accessibility":
                self._build_accessibility_controls(panel)
            elif category == "controls":
                self._build_controls_controls(panel)
            elif category == "gameplay":
                self._build_gameplay_controls(panel)
            self._create_reset_button(panel, category)

    def _build_video_controls(self, panel: UIPanel) -> None:
        self._create_toggle(
            panel,
            "Fullscreen",
            "video",
            "fullscreen",
            (20, 20),
        )
        self._create_toggle(
            panel,
            "VSync",
            "video",
            "vsync",
            (220, 20),
        )
        self._create_slider(
            panel,
            label="Brightness",
            category="video",
            attribute="brightness",
            position=(20, 100),
            width=360,
            value_range=(0.5, 1.5),
            value_type="float",
        )

    def _build_audio_controls(self, panel: UIPanel) -> None:
        self._create_slider(
            panel,
            label="Master Volume",
            category="audio",
            attribute="master_volume",
            position=(20, 20),
            width=360,
            value_range=(0.0, 1.0),
            value_type="float",
        )
        self._create_slider(
            panel,
            label="Music Volume",
            category="audio",
            attribute="music_volume",
            position=(20, 100),
            width=360,
            value_range=(0.0, 1.0),
            value_type="float",
        )

    def _build_accessibility_controls(self, panel: UIPanel) -> None:
        accessibility_options = [
            "off",
            "protanopia",
            "deuteranopia",
            "tritanopia",
            "monochromacy",
        ]
        self._create_dropdown(
            panel,
            label="Colorblind Mode",
            category="accessibility",
            attribute="colorblind_mode",
            position=(20, 20),
            options=accessibility_options,
            value_type="str",
            initial=str(self._profile.accessibility.colorblind_mode),
        )
        text_scale_options = ["100", "125", "150", "175", "200"]
        self._create_dropdown(
            panel,
            label="Text Scale",
            category="accessibility",
            attribute="text_scale",
            position=(20, 100),
            options=text_scale_options,
            value_type="int",
            initial=str(self._profile.accessibility.text_scale),
        )
        self._create_toggle(
            panel,
            "High Contrast",
            "accessibility",
            "high_contrast_mode",
            (20, 180),
        )
        motion_options = [
            MotionReductionLevel.OFF.value,
            MotionReductionLevel.REDUCED.value,
            MotionReductionLevel.MINIMAL.value,
        ]
        self._create_dropdown(
            panel,
            label="Motion Reduction",
            category="accessibility",
            attribute="motion_reduction_level",
            position=(20, 260),
            options=motion_options,
            value_type="str",
            initial=str(self._profile.accessibility.motion_reduction_level),
        )

    def _build_controls_controls(self, panel: UIPanel) -> None:
        self._create_toggle(
            panel,
            "Invert Y Axis",
            "controls",
            "invert_y_axis",
            (20, 20),
        )
        self._create_slider(
            panel,
            label="Sensitivity",
            category="controls",
            attribute="sensitivity",
            position=(20, 100),
            width=360,
            value_range=(0.5, 2.0),
            value_type="float",
        )

    def _build_gameplay_controls(self, panel: UIPanel) -> None:
        self._create_dropdown(
            panel,
            label="Difficulty",
            category="gameplay",
            attribute="difficulty",
            position=(20, 20),
            options=["story", "normal", "challenge"],
            value_type="str",
            initial=str(self._profile.gameplay.difficulty),
        )
        self._create_toggle(
            panel,
            "Tutorials Enabled",
            "gameplay",
            "tutorials_enabled",
            (20, 100),
        )
        self._create_toggle(
            panel,
            "Hints Enabled",
            "gameplay",
            "hints_enabled",
            (220, 100),
        )

    def _create_toggle(
        self,
        panel: UIPanel,
        label: str,
        category: str,
        attribute: str,
        position: Tuple[int, int],
    ) -> None:
        button = UIButton(
            relative_rect=Rect(position[0], position[1], 180, 40),
            text=f"{label}: --",
            manager=self._manager,
            container=panel,
            object_id=ObjectID(
                class_id="@settings_menu_toggle",
                object_id=f"#{category}_{attribute}",
            ),
        )
        binding = ControlBinding(
            category=category,
            attribute=attribute,
            control_type="toggle",
            value_type="bool",
            label_text=label,
            element=button,
        )
        self._register_binding(binding)

    def _create_slider(
        self,
        panel: UIPanel,
        *,
        label: str,
        category: str,
        attribute: str,
        position: Tuple[int, int],
        width: int,
        value_range: Tuple[float, float],
        value_type: str,
    ) -> None:
        label_element = UILabel(
            relative_rect=Rect(position[0], position[1], width, 24),
            text=f"{label}: --",
            manager=self._manager,
            container=panel,
            object_id=ObjectID(
                class_id="@settings_menu_label",
                object_id=f"#label_{category}_{attribute}",
            ),
        )
        slider = UIHorizontalSlider(
            relative_rect=Rect(position[0], position[1] + 30, width, 30),
            start_value=value_range[0],
            value_range=value_range,
            manager=self._manager,
            container=panel,
            object_id=ObjectID(
                class_id="@settings_menu_slider",
                object_id=f"#{category}_{attribute}",
            ),
        )
        binding = ControlBinding(
            category=category,
            attribute=attribute,
            control_type="slider",
            value_type=value_type,
            label_text=label,
            element=slider,
            label_element=label_element,
            value_range=value_range,
        )
        self._register_binding(binding)

    def _create_dropdown(
        self,
        panel: UIPanel,
        *,
        label: str,
        category: str,
        attribute: str,
        position: Tuple[int, int],
        options: List[str],
        value_type: str = "str",
        initial: Optional[str] = None,
    ) -> None:
        UILabel(
            relative_rect=Rect(position[0], position[1], 200, 24),
            text=label,
            manager=self._manager,
            container=panel,
            object_id=ObjectID(
                class_id="@settings_menu_label",
                object_id=f"#label_{category}_{attribute}",
            ),
        )
        starting_option = initial or options[0]
        dropdown = UIDropDownMenu(
            options_list=cast(
                List[str | Tuple[str, str]],
                options,
            ),
            starting_option=starting_option,
            relative_rect=Rect(position[0], position[1] + 30, 200, 30),
            manager=self._manager,
            container=panel,
            object_id=ObjectID(
                class_id="@settings_menu_dropdown",
                object_id=f"#{category}_{attribute}",
            ),
        )
        binding = ControlBinding(
            category=category,
            attribute=attribute,
            control_type="dropdown",
            value_type=value_type,
            label_text=label,
            element=dropdown,
            options=options,
        )
        self._register_binding(binding)

    def _create_reset_button(self, panel: UIPanel, category: str) -> None:
        panel_rect = panel.relative_rect
        assert panel_rect is not None
        reset_rect = Rect(
            panel_rect.width - 220,
            panel_rect.height - 60,
            200,
            40,
        )
        reset_button = UIButton(
            relative_rect=reset_rect,
            text=f"Reset {category.title()} Defaults",
            manager=self._manager,
            container=panel,
            object_id=ObjectID(
                class_id="@settings_menu_reset_button",
                object_id=f"#reset_{category}",
            ),
        )
        self._reset_buttons[category] = reset_button

    def _register_binding(self, binding: ControlBinding) -> None:
        key = (binding.category, binding.attribute)
        self._setting_bindings[key] = binding
        self._control_bindings[binding.element] = binding

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------
    def _handle_button_press(self, element: Any) -> bool:
        if element in self._tab_buttons.values():
            tab = self._tab_from_button(element)
            if tab:
                self._activate_tab(tab)
                return True
            return False

        category = self._category_from_reset_button(element)
        if category:
            self._reset_category(category)
            return True

        binding = self._control_bindings.get(element)
        if not binding or binding.control_type != "toggle":
            return False

        current = self._current_value(binding)
        new_value = not bool(current)
        self._apply_setting(binding, new_value)
        return True

    def _handle_slider_moved(self, element: Any, raw_value: float) -> bool:
        binding = self._control_bindings.get(element)
        if not binding or binding.control_type != "slider":
            return False

        value: Any
        if binding.value_type == "int":
            value = int(round(raw_value))
        else:
            value = float(round(raw_value, 3))
        self._apply_setting(binding, value)
        return True

    def _handle_dropdown_changed(self, element: Any, selection: str) -> bool:
        binding = self._control_bindings.get(element)
        if not binding or binding.control_type != "dropdown":
            return False
        if binding.value_type == "int":
            value: Any = int(selection)
        elif binding.value_type == "float":
            value = float(selection)
        else:
            value = selection
        self._apply_setting(binding, value)
        return True

    def _activate_tab(self, tab: str) -> None:
        if tab not in self._TAB_ORDER:
            return
        changed = self._active_tab != tab
        self._active_tab = tab
        for name, panel in self._tab_panels.items():
            if name == tab:
                panel.show()
            else:
                panel.hide()
        if changed:
            self._record_event("tab_selected", tab=tab)
        self._flag_ui_refresh()

    def _reset_category(self, category: str) -> None:
        before_snapshot = self._category_snapshot(category)
        self._record_event("reset_invoked", category=category)
        try:
            restored = self.settings_manager.reset_to_defaults(category)
            self._profile = restored
            self._sync_controls_from_profile()
        except TelemetryValidationError as exc:
            logger.warning("Telemetry validation during reset: %s", exc)
            self._record_event(
                "reset_failed",
                category=category,
                error=str(exc),
            )
        except (OSError, ValueError) as exc:
            logger.exception("Settings reset failed for %s", category)
            self._record_event(
                "reset_failed",
                category=category,
                error=str(exc),
            )
        else:
            self._record_event("reset_completed", category=category)
            if self._telemetry is not None:
                after_snapshot = self._category_snapshot(category)
                self._telemetry.record_settings_change(
                    category=category,
                    attribute="*",
                    change_type="reset",
                    before_value=before_snapshot,
                    after_value=after_snapshot,
                    snapshot_before=before_snapshot,
                    snapshot_after=after_snapshot,
                )

    def _apply_setting(self, binding: ControlBinding, value: Any) -> None:
        before_snapshot = self._category_snapshot(binding.category)
        before_value = before_snapshot.get(binding.attribute)

        if self._should_skip_accessibility_noop(binding, before_value, value):
            return

        previous_profile = self._prepare_value_change(binding, value)
        success, updated_profile = self._persist_setting_value(binding, value)
        self._finalise_setting_change(
            binding=binding,
            value=value,
            before_value=before_value,
            before_snapshot=before_snapshot,
            success=success,
            updated_profile=updated_profile,
            previous_profile=previous_profile,
        )

    def _should_skip_accessibility_noop(
        self,
        binding: ControlBinding,
        before_value: Any,
        value: Any,
    ) -> bool:
        if binding.category != "accessibility":
            return False
        if before_value == value:
            self._record_event(
                "accessibility_noop",
                attribute=binding.attribute,
                value=value,
            )
            return True
        return False

    def _prepare_value_change(
        self,
        binding: ControlBinding,
        value: Any,
    ) -> Optional[AccessibilityProfile]:
        previous_profile = (
            self._capture_accessibility_profile_state()
            if binding.category == "accessibility"
            else None
        )
        self._set_profile_value(binding.category, binding.attribute, value)
        self._update_control_display(binding, value)
        self._record_event(
            "value_changed",
            category=binding.category,
            attribute=binding.attribute,
            value=value,
        )
        if binding.category == "accessibility":
            self._preview_accessibility_change(binding.attribute, value)
        return previous_profile

    def _persist_setting_value(
        self,
        binding: ControlBinding,
        value: Any,
    ) -> Tuple[bool, Optional[AccessibilityProfile]]:
        if (
            binding.category == "accessibility"
            and self._accessibility_service is not None
        ):
            return self._persist_accessibility_change(binding, value)
        return self._persist_profile(binding), None

    def _finalise_setting_change(
        self,
        *,
        binding: ControlBinding,
        value: Any,
        before_value: Any,
        before_snapshot: Dict[str, Any],
        success: bool,
        updated_profile: Optional[AccessibilityProfile],
        previous_profile: Optional[AccessibilityProfile],
    ) -> None:
        if success:
            after_snapshot = self._category_snapshot(binding.category)
            after_value = after_snapshot.get(binding.attribute)
            self._record_event(
                "value_saved",
                category=binding.category,
                attribute=binding.attribute,
                value=value,
            )
            if self._telemetry is not None:
                self._telemetry.record_settings_change(
                    category=binding.category,
                    attribute=binding.attribute,
                    change_type="value",
                    before_value=before_value,
                    after_value=after_value,
                    snapshot_before=before_snapshot,
                    snapshot_after=after_snapshot,
                )
            if binding.category == "accessibility":
                if previous_profile is not None:
                    self._push_accessibility_history(previous_profile)
                profile_for_snapshot = updated_profile or (
                    self._capture_accessibility_profile_state()
                )
                if profile_for_snapshot is not None:
                    self._emit_accessibility_snapshot(profile_for_snapshot)
            return

        self._record_event(
            "save_failed",
            category=binding.category,
            attribute=binding.attribute,
            value=value,
        )
        self._profile = self.settings_manager.load_settings()
        self._sync_controls_from_profile()
        if binding.category == "accessibility" and previous_profile is not None:
            self._preview_accessibility_profile(previous_profile)
        if self._telemetry is not None:
            restored_snapshot = self._category_snapshot(binding.category)
            restored_value = restored_snapshot.get(binding.attribute)
            self._telemetry.record_settings_change(
                category=binding.category,
                attribute=binding.attribute,
                change_type="error",
                before_value=before_value,
                after_value=restored_value,
                snapshot_before=before_snapshot,
                snapshot_after=restored_snapshot,
            )

    def _persist_profile(self, binding: ControlBinding) -> bool:
        try:
            saved = self.settings_manager.save_settings(
                self._profile,
                source="settings_menu",
            )
        except (OSError, ValueError) as exc:
            logger.exception(
                "Saving settings failed for %s.%s: %s",
                binding.category,
                binding.attribute,
                exc,
            )
            return False
        if saved:
            self._profile = self.settings_manager.load_settings()
        return saved

    # ------------------------------------------------------------------
    # Accessibility helpers
    # ------------------------------------------------------------------
    def _ensure_accessibility_helpers_initialised(self) -> None:
        try:
            color_mode = ColorblindMode(self._profile.accessibility.colorblind_mode)
        except ValueError:
            color_mode = ColorblindMode.OFF
        if self._colorblind_shader is None:
            self._colorblind_shader = ColorblindShader(color_mode)
        else:
            self._colorblind_shader.set_mode(color_mode)

        if self._text_scaling_controller is None:
            self._text_scaling_controller = TextScalingController()
        try:
            text_scale = TextScale(self._profile.accessibility.text_scale)
        except ValueError:
            text_scale = TextScale.SCALE_100
        if self._text_scaling_controller is not None:
            self._text_scaling_controller.get_scale_factor(text_scale)

        if self._motion_controller is None:
            self._motion_controller = MotionController()
        try:
            motion_level = MotionReductionLevel(
                self._profile.accessibility.motion_reduction_level
            )
        except ValueError:
            motion_level = MotionReductionLevel.OFF
        if self._motion_controller is not None:
            self._motion_controller.set_level(motion_level)

    def _capture_accessibility_profile_state(
        self,
    ) -> Optional[AccessibilityProfile]:
        if self._accessibility_service is None:
            return None
        active = self._accessibility_service.get_active_profile()
        if active is None:
            return None
        self._record_event(
            "accessibility_profile_snapshot",
            profile_id=str(active.profile_id),
        )
        return active

    def _preview_accessibility_change(
        self,
        attribute: str,
        value: Any,
    ) -> None:
        if attribute == "colorblind_mode" and self._colorblind_shader is not None:
            try:
                mode = ColorblindMode(str(value))
            except ValueError:
                self._record_event(
                    "accessibility_preview_skipped",
                    attribute=attribute,
                    value=value,
                    reason="invalid_colorblind_mode",
                )
                return
            self._colorblind_shader.set_mode(mode)
            self._record_event(
                "accessibility_preview_applied",
                attribute=attribute,
                value=mode.value,
            )
            return

        if attribute == "text_scale" and self._text_scaling_controller is not None:
            try:
                scale = TextScale(int(value))
            except (TypeError, ValueError):
                self._record_event(
                    "accessibility_preview_skipped",
                    attribute=attribute,
                    value=value,
                    reason="invalid_text_scale",
                )
                return
            factor = self._text_scaling_controller.get_scale_factor(scale)
            self._record_event(
                "accessibility_preview_applied",
                attribute=attribute,
                value=int(scale),
                factor=factor,
            )
            return

        if attribute == "high_contrast_mode":
            self._high_contrast_active = bool(value)
            self._record_event(
                "accessibility_preview_applied",
                attribute=attribute,
                value=self._high_contrast_active,
            )
            return

        if (
            attribute == "motion_reduction_level"
            and self._motion_controller is not None
        ):
            try:
                level = MotionReductionLevel(str(value))
            except ValueError:
                self._record_event(
                    "accessibility_preview_skipped",
                    attribute=attribute,
                    value=value,
                    reason="invalid_motion_level",
                )
                return
            self._motion_controller.set_level(level)
            self._record_event(
                "accessibility_preview_applied",
                attribute=attribute,
                value=level.value,
            )

    def _persist_accessibility_change(
        self,
        binding: ControlBinding,
        value: Any,
    ) -> Tuple[bool, Optional[AccessibilityProfile]]:
        if self._accessibility_service is None:
            return False, None
        profile = self._accessibility_service.get_active_profile()
        if profile is None:
            self._record_event(
                "accessibility_persist_skipped",
                attribute=binding.attribute,
                reason="no_active_profile",
            )
            return False, None

        field_name = _ACCESSIBILITY_FIELD_MAP.get(
            binding.attribute,
            binding.attribute,
        )
        updates = {field_name: value}
        try:
            updated = self._accessibility_service.update_profile(
                profile.profile_id,
                updates,
            )
        except AccessibilityProfileValidationError as exc:
            logger.warning(
                "Accessibility update failed for %s: %s",
                binding.attribute,
                exc,
            )
            self._record_event(
                "accessibility_persist_failed",
                attribute=binding.attribute,
                value=value,
                error=str(exc),
            )
            return False, None

        self._record_event(
            "accessibility_persisted",
            attribute=binding.attribute,
            value=value,
        )
        self._profile = self.settings_manager.load_settings()
        return True, updated

    def _push_accessibility_history(
        self,
        profile: AccessibilityProfile,
    ) -> None:
        self._accessibility_history.append(profile)
        self._record_event(
            "accessibility_history_pushed",
            profile_id=str(profile.profile_id),
            history_size=len(self._accessibility_history),
        )

    def _undo_last_accessibility_change(self) -> bool:
        self._record_event(
            "accessibility_undo_requested",
            history_size=len(self._accessibility_history),
        )
        if not self._accessibility_history:
            self._record_event("accessibility_undo_empty")
            return False
        if self._accessibility_service is None:
            self._record_event(
                "accessibility_undo_skipped",
                reason="service_missing",
            )
            return False

        previous = self._accessibility_history.pop()
        updates = profile_to_dict(previous)
        filtered_updates = {
            key: updates[key]
            for key in (
                "colorblind_mode",
                "text_scale",
                "high_contrast_enabled",
                "motion_reduction_level",
                "input_modality",
            )
        }

        try:
            restored = self._accessibility_service.update_profile(
                previous.profile_id,
                filtered_updates,
            )
        except AccessibilityProfileValidationError as exc:
            logger.warning("Accessibility undo failed: %s", exc)
            self._record_event(
                "accessibility_undo_failed",
                error=str(exc),
            )
            return False

        self._profile = self.settings_manager.load_settings()
        self._sync_controls_from_profile()
        self._preview_accessibility_profile(restored)
        self._emit_accessibility_snapshot(restored)
        self._record_event(
            "accessibility_undo_applied",
            profile_id=str(restored.profile_id),
            history_size=len(self._accessibility_history),
        )
        return True

    def _emit_accessibility_snapshot(
        self,
        profile: AccessibilityProfile,
    ) -> None:
        if self._telemetry is None:
            return
        snapshot = profile_to_snapshot(profile)
        self._telemetry.record_accessibility_snapshot(snapshot)
        self._record_event(
            "accessibility_snapshot_recorded",
            profile_id=str(profile.profile_id),
        )

    def _preview_accessibility_profile(
        self,
        profile: AccessibilityProfile,
    ) -> None:
        self._preview_accessibility_change(
            "colorblind_mode",
            profile.colorblind_mode.value,
        )
        self._preview_accessibility_change(
            "text_scale",
            int(profile.text_scale),
        )
        self._preview_accessibility_change(
            "high_contrast_mode",
            profile.high_contrast_enabled,
        )
        self._preview_accessibility_change(
            "motion_reduction_level",
            profile.motion_reduction_level.value,
        )

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------
    def _tab_from_button(self, element: Any) -> Optional[str]:
        for tab, button in self._tab_buttons.items():
            if button == element:
                return tab
        return None

    def _category_from_reset_button(self, element: Any) -> Optional[str]:
        for category, button in self._reset_buttons.items():
            if button == element:
                return category
        return None

    def _current_value(self, binding: ControlBinding) -> Any:
        category_obj = getattr(self._profile, binding.category)
        return getattr(category_obj, binding.attribute)

    def _set_profile_value(
        self,
        category: str,
        attribute: str,
        value: Any,
    ) -> None:
        category_obj = getattr(self._profile, category)
        setattr(category_obj, attribute, value)
        if category == "accessibility" and attribute == "motion_reduction_level":
            setattr(
                category_obj,
                "motion_reduction",
                str(value) != MotionReductionLevel.OFF.value,
            )

    def _update_control_display(
        self,
        binding: ControlBinding,
        value: Any,
    ) -> None:
        if binding.control_type == "toggle":
            label = f"{binding.label_text}: {'On' if value else 'Off'}"
            binding.element.set_text(label)
        elif binding.control_type == "slider" and binding.label_element:
            display_value = value
            if binding.value_type == "float":
                display_value = f"{float(value):.2f}"
            elif binding.value_type == "int":
                display_value = str(int(round(float(value))))
            label_text = f"{binding.label_text}: {display_value}"
            binding.label_element.set_text(label_text)
            binding.element.set_current_value(float(value))
        elif binding.control_type == "dropdown":
            binding.element.selected_option = str(value)
            binding.element.rebuild()
        self._flag_ui_refresh()

    def _sync_controls_from_profile(self) -> None:
        for binding in self._setting_bindings.values():
            value = self._current_value(binding)
            if binding.control_type == "slider":
                binding.element.set_current_value(float(value))
            elif binding.control_type == "dropdown":
                binding.element.selected_option = str(value)
                binding.element.rebuild()
            self._update_control_display(binding, value)
        self._flag_ui_refresh()

    def _record_event(self, name: str, **details: Any) -> None:
        event = SettingsMenuEvent(name=name, details=details)
        self._events.append(event)
        if self._external_event_logger is not None:
            with suppress(Exception):
                self._external_event_logger(event.to_dict())
        logger.debug("SettingsMenu event %s: %s", name, details)

    def _category_snapshot(self, category: str) -> Dict[str, Any]:
        region = getattr(self._profile, category, None)
        if region is None:
            return {}
        if hasattr(region, "to_dict") and callable(region.to_dict):
            return dict(region.to_dict())
        try:
            return dict(asdict(region))
        except TypeError:
            return {
                key: value
                for key, value in vars(region).items()
                if not key.startswith("_")
            }

    # ------------------------------------------------------------------
    # Rendering helpers
    # ------------------------------------------------------------------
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

    def _render_cached_ui(self, surface: "Surface") -> None:
        if self._ui_dirty:
            self._ui_surface.blit(self._background_surface, (0, 0))
            self._manager.draw_ui(self._ui_surface)
            self._ui_dirty = False
        surface.blit(self._ui_surface, (0, 0))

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
            logger.debug("Settings font preload skipped", exc_info=True)

    def _flag_ui_refresh(self) -> None:
        self._force_update = True
        self._ui_dirty = True
        self._mark_activity()

    def _mark_activity(self) -> None:
        self._activity_time_remaining = self._activity_boost_duration

    def _prime_render_cache(self) -> None:
        temp_surface = self._allocate_render_surface()
        self._render_cached_ui(temp_surface)
        self._force_update = False

    def _allocate_render_surface(self) -> "Surface":
        display_surface = pygame.display.get_surface()
        base_surface = pygame.Surface(self._resolution)
        if display_surface is not None:
            try:
                return base_surface.convert(display_surface)
            except PYGAME_ERROR:
                return base_surface
        return base_surface

    def _initialise_background_surface(self) -> None:
        panel_image = getattr(self._root_panel, "image", None)
        background_surface = self._allocate_render_surface()
        if panel_image is not None:
            try:
                if panel_image.get_size() != background_surface.get_size():
                    panel_copy = pygame.transform.smoothscale(
                        panel_image,
                        background_surface.get_size(),
                    )
                else:
                    panel_copy = panel_image
                background_surface.blit(panel_copy, (0, 0))
            except (PYGAME_ERROR, AttributeError, ValueError):
                background_surface.fill(self._fallback_background_colour())
        else:
            background_surface.fill(self._fallback_background_colour())
        self._background_surface = background_surface

    @staticmethod
    def _fallback_background_colour() -> Tuple[int, int, int]:
        return (16, 18, 24)

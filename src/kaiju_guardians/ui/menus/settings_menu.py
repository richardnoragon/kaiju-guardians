"""Settings menu implementation with tabbed panes and live persistence."""

from __future__ import annotations

import logging
import time
from dataclasses import asdict, dataclass
from typing import Any, Dict, List, Optional, Tuple, cast

import pygame_gui  # type: ignore
import pygame_gui.elements  # type: ignore

from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.models import TelemetryValidationError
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

logger = logging.getLogger(__name__)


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


@dataclass
class SettingsChange:
    """Records a settings change for undo support."""

    category: str
    attribute: str
    previous_value: Any
    new_value: Any
    previous_snapshot: Dict[str, Any]
    timestamp: float


class SettingsMenu:
    """Tabbed settings surface backed by SettingsManager persistence."""

    _TAB_ORDER = ["video", "audio", "accessibility", "controls", "gameplay"]

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional[pygame_gui.core.UIManager] = None,
        settings_manager: Optional[SettingsManager] = None,
        telemetry: Optional[UXTelemetryCollector] = None,
    ) -> None:
        pygame.init()
        pygame.font.init()

        self._resolution = resolution
        self._manager = manager or pygame_gui.UIManager(resolution)
        self.settings_manager = settings_manager or SettingsManager()
        self._profile = self.settings_manager.load_settings()
        self._telemetry = telemetry

        self._events: List[SettingsMenuEvent] = []
        self._setting_bindings: Dict[Tuple[str, str], ControlBinding] = {}
        self._control_bindings: Dict[Any, ControlBinding] = {}
        self._reset_buttons: Dict[str, UIButton] = {}
        self._tab_buttons: Dict[str, UIButton] = {}
        self._tab_panels: Dict[str, UIPanel] = {}
        self._active_tab: str = "video"
        self._visible = True
        self._change_history: List[SettingsChange] = []
        self._max_history_size: int = 50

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
        self._record_event(
            "settings_menu_initialized",
            active_tab=self._active_tab,
            categories=list(self._TAB_ORDER),
        )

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
        self._manager.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        if not self._visible:
            return
        self._manager.draw_ui(surface)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self._visible:
            return False

        consumed = False
        
        # Handle keyboard shortcuts
        if event.type == pygame.KEYDOWN:
            # Ctrl+Z (or Cmd+Z on Mac) for undo
            if event.key == pygame.K_z and (
                event.mod & pygame.KMOD_CTRL or event.mod & pygame.KMOD_META
            ):
                consumed = self.undo_last_change()
        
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

    def undo_last_change(self) -> bool:
        """Revert the most recent settings change.
        
        Returns:
            True if a change was undone, False if no history available.
        """
        if not self._change_history:
            logger.info("No settings changes to undo")
            self._record_event("undo_attempted", success=False, reason="empty_history")
            return False
        
        change = self._change_history.pop()
        logger.info(
            "Undoing change: %s.%s from %s to %s",
            change.category,
            change.attribute,
            change.new_value,
            change.previous_value,
        )
        
        # Restore the previous value without adding to history
        self._set_profile_value(change.category, change.attribute, change.previous_value)
        
        # Update the UI control
        binding = self._setting_bindings.get((change.category, change.attribute))
        if binding:
            self._update_control_display(binding, change.previous_value)
        
        # Persist the change
        saved = self.settings_manager.save_settings(self._profile)
        if saved:
            self._profile = self.settings_manager.load_settings()
            self._record_event(
                "undo_completed",
                category=change.category,
                attribute=change.attribute,
                restored_value=change.previous_value,
            )
            if self._telemetry is not None:
                after_snapshot = self._category_snapshot(change.category)
                self._telemetry.record_settings_change(
                    category=change.category,
                    attribute=change.attribute,
                    change_type="undo",
                    before_value=change.new_value,
                    after_value=change.previous_value,
                    snapshot_before={},
                    snapshot_after=after_snapshot,
                )
            return True
        
        logger.warning("Failed to save undo operation")
        self._record_event("undo_failed", category=change.category, attribute=change.attribute)
        # Restore the profile from disk
        self._profile = self.settings_manager.load_settings()
        self._sync_controls_from_profile()
        return False

    def can_undo(self) -> bool:
        """Check if there are changes available to undo."""
        return len(self._change_history) > 0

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
        except Exception as exc:  # noqa: BLE001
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
        
        # Track the change for undo support
        change = SettingsChange(
            category=binding.category,
            attribute=binding.attribute,
            previous_value=before_value,
            new_value=value,
            previous_snapshot=before_snapshot,
            timestamp=time.time(),
        )
        
        self._set_profile_value(binding.category, binding.attribute, value)
        self._update_control_display(binding, value)
        self._record_event(
            "value_changed",
            category=binding.category,
            attribute=binding.attribute,
            value=value,
        )
        success = self._persist_profile(binding)
        if success:
            # Add to history only on successful save
            self._change_history.append(change)
            # Limit history size
            if len(self._change_history) > self._max_history_size:
                self._change_history.pop(0)
            
            self._record_event(
                "value_saved",
                category=binding.category,
                attribute=binding.attribute,
                value=value,
            )
            if self._telemetry is not None:
                after_snapshot = self._category_snapshot(binding.category)
                after_value = after_snapshot.get(binding.attribute)
                self._telemetry.record_settings_change(
                    category=binding.category,
                    attribute=binding.attribute,
                    change_type="value",
                    before_value=before_value,
                    after_value=after_value,
                    snapshot_before=before_snapshot,
                    snapshot_after=after_snapshot,
                )
        else:
            self._record_event(
                "save_failed",
                category=binding.category,
                attribute=binding.attribute,
                value=value,
            )
            self._profile = self.settings_manager.load_settings()
            self._sync_controls_from_profile()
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
            )
        except Exception as exc:  # noqa: BLE001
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
            binding.label_element.set_text(f"{binding.label_text}: {display_value}")
            binding.element.set_current_value(float(value))
        elif binding.control_type == "dropdown":
            binding.element.selected_option = str(value)
            binding.element.rebuild()

    def _sync_controls_from_profile(self) -> None:
        for binding in self._setting_bindings.values():
            value = self._current_value(binding)
            if binding.control_type == "slider":
                binding.element.set_current_value(float(value))
            elif binding.control_type == "dropdown":
                binding.element.selected_option = str(value)
                binding.element.rebuild()
            self._update_control_display(binding, value)

    def _record_event(self, name: str, **details: Any) -> None:
        event = SettingsMenuEvent(name=name, details=details)
        self._events.append(event)
        logger.debug("SettingsMenu event %s: %s", name, details)

    def _category_snapshot(self, category: str) -> Dict[str, Any]:
        region = getattr(self._profile, category, None)
        if region is None:
            return {}
        if hasattr(region, "to_dict") and callable(region.to_dict):
            return dict(region.to_dict())
        try:
            return cast(Dict[str, Any], asdict(region))
        except TypeError:
            return {
                key: value
                for key, value in vars(region).items()
                if not key.startswith("_")
            }

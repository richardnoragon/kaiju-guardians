"""
Controls Settings Panel

Comprehensive input configuration:
- Keyboard key bindings with conflict detection
- Controller button mapping
- Sensitivity sliders for analog inputs
- Deadzone adjustment
- Invert axis options
- Preset layouts (Default, Alternate, Custom)
- Import/Export bindings
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Optional

import pygame
import pygame_gui
from pygame_gui.elements import (
    UIButton,
    UIDropDownMenu,
    UIHorizontalSlider,
    UILabel,
    UIPanel,
)

from kaiju_guardians.ui.menus.settings.base_settings_panel import (
    BaseSettingsPanel,
    SettingConfig,
    SettingType,
)

logger = logging.getLogger(__name__)


class ControllerType(Enum):
    """Supported controller types."""

    KEYBOARD_MOUSE = "Keyboard & Mouse"
    XBOX = "Xbox Controller"
    PLAYSTATION = "PlayStation Controller"
    SWITCH = "Switch Controller"
    GENERIC = "Generic Gamepad"


class ControlPreset(Enum):
    """Control layout presets."""

    DEFAULT = "Default"
    ALTERNATE = "Alternate"
    LEFTY = "Left-Handed"
    CUSTOM = "Custom"


@dataclass
class KeyBinding:
    """Represents a key or button binding."""

    action: str
    display_name: str
    primary_key: int = 0  # pygame key constant or button number
    secondary_key: int = 0  # Alternative binding
    is_rebindable: bool = True
    category: str = "Movement"

    def get_key_name(self, key: int) -> str:
        """Get display name for a key."""
        if key == 0:
            return "None"
        return pygame.key.name(key).upper()

    @property
    def primary_name(self) -> str:
        return self.get_key_name(self.primary_key)

    @property
    def secondary_name(self) -> str:
        return self.get_key_name(self.secondary_key)


# Default key bindings
DEFAULT_BINDINGS = {
    # Movement
    "move_up": KeyBinding(
        "move_up", "Move Up", pygame.K_w, pygame.K_UP, category="Movement"
    ),
    "move_down": KeyBinding(
        "move_down", "Move Down", pygame.K_s, pygame.K_DOWN, category="Movement"
    ),
    "move_left": KeyBinding(
        "move_left", "Move Left", pygame.K_a, pygame.K_LEFT, category="Movement"
    ),
    "move_right": KeyBinding(
        "move_right", "Move Right", pygame.K_d, pygame.K_RIGHT, category="Movement"
    ),
    "jump": KeyBinding("jump", "Jump", pygame.K_SPACE, 0, category="Movement"),
    "dash": KeyBinding("dash", "Dash", pygame.K_LSHIFT, 0, category="Movement"),
    # Combat
    "attack": KeyBinding("attack", "Attack", pygame.K_j, 0, category="Combat"),
    "special": KeyBinding(
        "special", "Special Attack", pygame.K_k, 0, category="Combat"
    ),
    "block": KeyBinding("block", "Block/Parry", pygame.K_l, 0, category="Combat"),
    "ultimate": KeyBinding("ultimate", "Ultimate", pygame.K_u, 0, category="Combat"),
    # Interaction
    "interact": KeyBinding(
        "interact", "Interact", pygame.K_e, 0, category="Interaction"
    ),
    "inventory": KeyBinding(
        "inventory", "Inventory", pygame.K_i, 0, category="Interaction"
    ),
    "map": KeyBinding("map", "Map", pygame.K_m, 0, category="Interaction"),
    # System
    "pause": KeyBinding(
        "pause", "Pause", pygame.K_ESCAPE, 0, category="System", is_rebindable=False
    ),
    "quick_save": KeyBinding(
        "quick_save", "Quick Save", pygame.K_F5, 0, category="System"
    ),
    "quick_load": KeyBinding(
        "quick_load", "Quick Load", pygame.K_F9, 0, category="System"
    ),
}


class ControlsSettingsPanel(BaseSettingsPanel):
    """
    Controls settings panel with key binding and controller configuration.

    Features:
    - Full keyboard remapping with conflict detection
    - Controller button mapping
    - Sensitivity and deadzone adjustment
    - Axis inversion options
    - Preset control schemes
    - Live binding capture
    - Reset to defaults
    """

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        container: Optional[UIPanel] = None,
        visible: bool = True,
        on_binding_change: Optional[Callable[[str, int], None]] = None,
    ):
        """
        Initialize controls settings panel.

        Args:
            rect: Panel dimensions
            manager: pygame_gui UI manager
            container: Parent container
            visible: Initial visibility
            on_binding_change: Callback when binding changes
        """
        self._on_binding_change = on_binding_change

        # Key bindings
        self._bindings: dict[str, KeyBinding] = {}
        self._binding_buttons: dict[str, UIButton] = {}
        self._awaiting_key: Optional[str] = None
        self._binding_conflicts: dict[str, list[str]] = {}

        # Controller settings
        self._controller_dropdown: Optional[UIDropDownMenu] = None
        self._preset_dropdown: Optional[UIDropDownMenu] = None

        # Sensitivity controls
        self._mouse_sens_slider: Optional[UIHorizontalSlider] = None
        self._stick_sens_slider: Optional[UIHorizontalSlider] = None
        self._deadzone_slider: Optional[UIHorizontalSlider] = None

        # Labels
        self._mouse_sens_label: Optional[UILabel] = None
        self._stick_sens_label: Optional[UILabel] = None
        self._deadzone_label: Optional[UILabel] = None

        # Toggle buttons
        self._invert_x_button: Optional[UIButton] = None
        self._invert_y_button: Optional[UIButton] = None
        self._vibration_button: Optional[UIButton] = None

        # Reset buttons
        self._reset_keyboard_button: Optional[UIButton] = None
        self._reset_controller_button: Optional[UIButton] = None

        # Binding capture overlay
        self._capture_panel: Optional[UIPanel] = None
        self._capture_label: Optional[UILabel] = None

        super().__init__(rect, manager, container, visible)

        # Initialize bindings from defaults
        self._load_bindings()

    @property
    def category_name(self) -> str:
        return "Controls"

    @property
    def category_icon(self) -> str:
        return "gamepad"

    def _register_settings(self) -> None:
        """Register all control settings."""
        # Controller selection
        self.register_setting(
            SettingConfig(
                key="controller_type",
                label="Controller Type",
                setting_type=SettingType.DROPDOWN,
                default_value=ControllerType.KEYBOARD_MOUSE.value,
                options=[c.value for c in ControllerType],
                accessibility_label="Controller type selection",
            ),
            section="Controller",
        )

        self.register_setting(
            SettingConfig(
                key="control_preset",
                label="Control Preset",
                setting_type=SettingType.DROPDOWN,
                default_value=ControlPreset.DEFAULT.value,
                options=[p.value for p in ControlPreset],
                accessibility_label="Control preset selection",
            ),
            section="Controller",
        )

        # Sensitivity settings
        self.register_setting(
            SettingConfig(
                key="mouse_sensitivity",
                label="Mouse Sensitivity",
                setting_type=SettingType.SLIDER,
                default_value=50,
                min_value=10,
                max_value=100,
                step=5,
                description="Mouse look sensitivity",
                accessibility_label="Mouse sensitivity slider",
            ),
            section="Sensitivity",
        )

        self.register_setting(
            SettingConfig(
                key="stick_sensitivity",
                label="Stick Sensitivity",
                setting_type=SettingType.SLIDER,
                default_value=50,
                min_value=10,
                max_value=100,
                step=5,
                description="Controller stick sensitivity",
                accessibility_label="Stick sensitivity slider",
            ),
            section="Sensitivity",
        )

        self.register_setting(
            SettingConfig(
                key="deadzone",
                label="Stick Deadzone",
                setting_type=SettingType.SLIDER,
                default_value=15,
                min_value=0,
                max_value=50,
                step=5,
                description="Controller stick deadzone",
                accessibility_label="Deadzone slider",
            ),
            section="Sensitivity",
        )

        # Axis options
        self.register_setting(
            SettingConfig(
                key="invert_x",
                label="Invert X Axis",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                accessibility_label="Invert X axis toggle",
            ),
            section="Axis",
        )

        self.register_setting(
            SettingConfig(
                key="invert_y",
                label="Invert Y Axis",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                accessibility_label="Invert Y axis toggle",
            ),
            section="Axis",
        )

        self.register_setting(
            SettingConfig(
                key="vibration",
                label="Vibration",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Controller vibration feedback",
                accessibility_label="Vibration toggle",
            ),
            section="Axis",
        )

    def _load_bindings(self) -> None:
        """Load key bindings from defaults or saved config."""
        # Start with defaults
        for action, binding in DEFAULT_BINDINGS.items():
            self._bindings[action] = KeyBinding(
                action=binding.action,
                display_name=binding.display_name,
                primary_key=binding.primary_key,
                secondary_key=binding.secondary_key,
                is_rebindable=binding.is_rebindable,
                category=binding.category,
            )

    def _create_setting_controls(self) -> None:
        """Create UI controls for control settings."""
        y_pos = self.PANEL_PADDING
        control_x = self.PANEL_PADDING + self.LABEL_WIDTH + 20

        # === Controller Section ===
        _, y_pos = self.create_section_header("Controller", y_pos)

        # Controller type dropdown
        _, y_pos = self.create_setting_row(
            "controller_type", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        controller_options = [c.value for c in ControllerType]
        current_controller = (
            self.get_setting_value("controller_type") or controller_options[0]
        )

        self._controller_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=controller_options,
            starting_option=current_controller,
            manager=self.manager,
            container=self._panel,
        )
        self._elements["controller_type"] = self._controller_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Control preset dropdown
        _, y_pos = self.create_setting_row(
            "control_preset", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        preset_options = [p.value for p in ControlPreset]
        current_preset = self.get_setting_value("control_preset") or preset_options[0]

        self._preset_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=preset_options,
            starting_option=current_preset,
            manager=self.manager,
            container=self._panel,
        )
        self._elements["control_preset"] = self._preset_dropdown
        y_pos += self.SETTING_HEIGHT + self.SECTION_SPACING

        # === Key Bindings Section ===
        _, y_pos = self.create_section_header("Key Bindings", y_pos)

        # Group bindings by category
        categories = {}
        for action, binding in self._bindings.items():
            cat = binding.category
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(action)

        # Create binding rows for each category
        for category, actions in categories.items():
            # Category sub-header
            cat_label = UILabel(
                relative_rect=pygame.Rect(
                    self.PANEL_PADDING + 10,
                    y_pos,
                    200,
                    24,
                ),
                text=category,
                manager=self.manager,
                container=self._panel,
            )
            y_pos += 28

            for action in actions:
                binding = self._bindings[action]
                y_pos = self._create_binding_row(action, binding, y_pos, control_x)

            y_pos += 8

        # Reset keyboard bindings button
        self._reset_keyboard_button = UIButton(
            relative_rect=pygame.Rect(
                self.PANEL_PADDING,
                y_pos,
                180,
                40,
            ),
            text="Reset Keyboard",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += 50 + self.SECTION_SPACING

        # === Sensitivity Section ===
        _, y_pos = self.create_section_header("Sensitivity", y_pos)

        # Mouse sensitivity
        _, y_pos = self.create_setting_row(
            "mouse_sensitivity", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        mouse_sens = self.get_setting_value("mouse_sensitivity") or 50
        self._mouse_sens_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=mouse_sens,
            value_range=(10, 100),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["mouse_sensitivity"] = self._mouse_sens_slider

        self._mouse_sens_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=str(int(mouse_sens)),
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Stick sensitivity
        _, y_pos = self.create_setting_row(
            "stick_sensitivity", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        stick_sens = self.get_setting_value("stick_sensitivity") or 50
        self._stick_sens_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=stick_sens,
            value_range=(10, 100),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["stick_sensitivity"] = self._stick_sens_slider

        self._stick_sens_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=str(int(stick_sens)),
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Deadzone
        _, y_pos = self.create_setting_row("deadzone", y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        deadzone = self.get_setting_value("deadzone") or 15
        self._deadzone_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=deadzone,
            value_range=(0, 50),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["deadzone"] = self._deadzone_slider

        self._deadzone_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(deadzone)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SECTION_SPACING

        # === Axis Options Section ===
        _, y_pos = self.create_section_header("Axis Options", y_pos)

        # Invert X
        y_pos = self._create_toggle_row("invert_x", y_pos, control_x)

        # Invert Y
        y_pos = self._create_toggle_row("invert_y", y_pos, control_x)

        # Vibration
        y_pos = self._create_toggle_row("vibration", y_pos, control_x)

        # Create key capture overlay (initially hidden)
        self._create_capture_overlay()

    def _create_binding_row(
        self,
        action: str,
        binding: KeyBinding,
        y_pos: int,
        control_x: int,
    ) -> int:
        """Create a key binding row."""
        # Action label
        label = UILabel(
            relative_rect=pygame.Rect(
                self.PANEL_PADDING + 20,
                y_pos,
                self.LABEL_WIDTH - 20,
                36,
            ),
            text=binding.display_name,
            manager=self.manager,
            container=self._panel,
        )

        # Primary binding button
        primary_button = UIButton(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                120,
                36,
            ),
            text=binding.primary_name,
            manager=self.manager,
            container=self._panel,
        )

        if not binding.is_rebindable:
            primary_button.disable()

        self._binding_buttons[f"{action}_primary"] = primary_button

        # Secondary binding button
        secondary_button = UIButton(
            relative_rect=pygame.Rect(
                control_x + 130,
                y_pos,
                120,
                36,
            ),
            text=binding.secondary_name,
            manager=self.manager,
            container=self._panel,
        )

        if not binding.is_rebindable:
            secondary_button.disable()

        self._binding_buttons[f"{action}_secondary"] = secondary_button

        return y_pos + 40

    def _create_toggle_row(
        self,
        key: str,
        y_pos: int,
        control_x: int,
    ) -> int:
        """Create a toggle button row."""
        _, y_pos = self.create_setting_row(key, y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        value = self.get_setting_value(key) or False
        button = UIButton(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                100,
                self.SETTING_HEIGHT,
            ),
            text="ON" if value else "OFF",
            manager=self.manager,
            container=self._panel,
        )
        self._elements[key] = button

        if key == "invert_x":
            self._invert_x_button = button
        elif key == "invert_y":
            self._invert_y_button = button
        elif key == "vibration":
            self._vibration_button = button

        return y_pos + self.SETTING_HEIGHT + self.SETTING_SPACING

    def _create_capture_overlay(self) -> None:
        """Create the key capture overlay."""
        # Center overlay
        overlay_width = 400
        overlay_height = 150
        overlay_x = (self.rect.width - overlay_width) // 2
        overlay_y = (self.rect.height - overlay_height) // 2

        self._capture_panel = UIPanel(
            relative_rect=pygame.Rect(
                overlay_x,
                overlay_y,
                overlay_width,
                overlay_height,
            ),
            manager=self.manager,
            container=self._panel,
        )

        self._capture_label = UILabel(
            relative_rect=pygame.Rect(
                10,
                20,
                overlay_width - 20,
                40,
            ),
            text="Press any key...",
            manager=self.manager,
            container=self._capture_panel,
        )

        cancel_button = UIButton(
            relative_rect=pygame.Rect(
                (overlay_width - 100) // 2,
                90,
                100,
                40,
            ),
            text="Cancel",
            manager=self.manager,
            container=self._capture_panel,
        )
        self._capture_cancel = cancel_button

        # Hide initially
        self._capture_panel.hide()

    def _start_key_capture(self, action: str, is_primary: bool) -> None:
        """Start capturing a key press for rebinding."""
        self._awaiting_key = f"{action}_{'primary' if is_primary else 'secondary'}"
        binding = self._bindings.get(action)

        if binding:
            self._capture_label.set_text(
                f"Press key for: {binding.display_name}\n"
                f"(ESC to cancel, DELETE to clear)"
            )

        self._capture_panel.show()

    def _finish_key_capture(self, key: int) -> None:
        """Finish key capture and apply binding."""
        if not self._awaiting_key:
            return

        parts = self._awaiting_key.rsplit("_", 1)
        action = parts[0]
        is_primary = parts[1] == "primary"

        # Check for conflicts
        conflicts = self._check_binding_conflicts(key, action)
        if conflicts:
            logger.warning(f"Key conflict with: {conflicts}")
            # Could show conflict dialog here

        # Apply binding
        if action in self._bindings:
            binding = self._bindings[action]
            if is_primary:
                binding.primary_key = key
            else:
                binding.secondary_key = key

            # Update button text
            button_key = f"{action}_{'primary' if is_primary else 'secondary'}"
            if button_key in self._binding_buttons:
                self._binding_buttons[button_key].set_text(
                    binding.primary_name if is_primary else binding.secondary_name
                )

            # Notify callback
            if self._on_binding_change:
                self._on_binding_change(action, key)

        self._awaiting_key = None
        self._capture_panel.hide()

    def _check_binding_conflicts(self, key: int, exclude_action: str) -> list[str]:
        """Check if a key is already bound to another action."""
        conflicts = []
        for action, binding in self._bindings.items():
            if action == exclude_action:
                continue
            if binding.primary_key == key or binding.secondary_key == key:
                conflicts.append(binding.display_name)
        return conflicts

    def _reset_keyboard_bindings(self) -> None:
        """Reset all keyboard bindings to defaults."""
        for action, default_binding in DEFAULT_BINDINGS.items():
            if action in self._bindings:
                self._bindings[action].primary_key = default_binding.primary_key
                self._bindings[action].secondary_key = default_binding.secondary_key

                # Update buttons
                primary_key = f"{action}_primary"
                secondary_key = f"{action}_secondary"

                if primary_key in self._binding_buttons:
                    self._binding_buttons[primary_key].set_text(
                        self._bindings[action].primary_name
                    )
                if secondary_key in self._binding_buttons:
                    self._binding_buttons[secondary_key].set_text(
                        self._bindings[action].secondary_name
                    )

        logger.info("Reset all keyboard bindings to defaults")

    def _load_current_values(self) -> dict[str, Any]:
        """Load current control settings."""
        return {
            "controller_type": ControllerType.KEYBOARD_MOUSE.value,
            "control_preset": ControlPreset.DEFAULT.value,
            "mouse_sensitivity": 50,
            "stick_sensitivity": 50,
            "deadzone": 15,
            "invert_x": False,
            "invert_y": False,
            "vibration": True,
        }

    def _save_values(self, values: dict[str, Any]) -> bool:
        """Save control settings."""
        try:
            logger.info(f"Saving control settings: {values}")
            return True
        except Exception as e:
            logger.error(f"Failed to save control settings: {e}")
            return False

    def process_event(self, event: pygame.event.Event) -> bool:
        """Process UI events."""
        if not self._is_visible:
            return False

        # Handle key capture mode
        if self._awaiting_key:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    # Cancel capture
                    self._awaiting_key = None
                    self._capture_panel.hide()
                    return True
                elif event.key == pygame.K_DELETE:
                    # Clear binding
                    self._finish_key_capture(0)
                    return True
                else:
                    # Apply new binding
                    self._finish_key_capture(event.key)
                    return True

        # Handle binding button clicks
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            # Check binding buttons
            for button_key, button in self._binding_buttons.items():
                if event.ui_element == button:
                    parts = button_key.rsplit("_", 1)
                    action = parts[0]
                    is_primary = parts[1] == "primary"
                    self._start_key_capture(action, is_primary)
                    return True

            # Check reset button
            if event.ui_element == self._reset_keyboard_button:
                self._reset_keyboard_bindings()
                return True

            # Check capture cancel
            if (
                hasattr(self, "_capture_cancel")
                and event.ui_element == self._capture_cancel
            ):
                self._awaiting_key = None
                self._capture_panel.hide()
                return True

            # Check toggles
            toggle_map = {
                self._invert_x_button: "invert_x",
                self._invert_y_button: "invert_y",
                self._vibration_button: "vibration",
            }

            for button, key in toggle_map.items():
                if event.ui_element == button:
                    current = self.get_setting_value(key)
                    new_value = not current
                    self.set_setting_value(key, new_value)
                    button.set_text("ON" if new_value else "OFF")
                    return True

        # Handle dropdown changes
        elif event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if event.ui_element == self._controller_dropdown:
                self.set_setting_value("controller_type", event.text)
                return True
            elif event.ui_element == self._preset_dropdown:
                self.set_setting_value("control_preset", event.text)
                # Could apply preset bindings here
                return True

        # Handle slider changes
        elif event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            if event.ui_element == self._mouse_sens_slider:
                value = int(event.value)
                self.set_setting_value("mouse_sensitivity", value)
                self._mouse_sens_label.set_text(str(value))
                return True
            elif event.ui_element == self._stick_sens_slider:
                value = int(event.value)
                self.set_setting_value("stick_sensitivity", value)
                self._stick_sens_label.set_text(str(value))
                return True
            elif event.ui_element == self._deadzone_slider:
                value = int(event.value)
                self.set_setting_value("deadzone", value)
                self._deadzone_label.set_text(f"{value}%")
                return True

        return super().process_event(event)

    def _refresh_controls(self) -> None:
        """Refresh controls to match current values."""
        # Refresh sliders
        if self._mouse_sens_slider:
            value = self.get_setting_value("mouse_sensitivity")
            if value:
                self._mouse_sens_slider.set_current_value(value)
                self._mouse_sens_label.set_text(str(int(value)))

        if self._stick_sens_slider:
            value = self.get_setting_value("stick_sensitivity")
            if value:
                self._stick_sens_slider.set_current_value(value)
                self._stick_sens_label.set_text(str(int(value)))

        if self._deadzone_slider:
            value = self.get_setting_value("deadzone")
            if value:
                self._deadzone_slider.set_current_value(value)
                self._deadzone_label.set_text(f"{int(value)}%")

        # Refresh toggles
        toggle_map = {
            "invert_x": self._invert_x_button,
            "invert_y": self._invert_y_button,
            "vibration": self._vibration_button,
        }

        for key, button in toggle_map.items():
            value = self.get_setting_value(key)
            if button:
                button.set_text("ON" if value else "OFF")

    def get_bindings(self) -> dict[str, KeyBinding]:
        """Get all current key bindings."""
        return self._bindings.copy()

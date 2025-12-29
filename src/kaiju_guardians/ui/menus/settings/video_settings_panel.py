"""
Video Settings Panel

Handles all video-related settings:
- Resolution selection with aspect ratio display
- Fullscreen/windowed/borderless modes
- VSync toggle
- Quality presets (Low/Medium/High/Ultra/Custom)
- Individual quality settings when Custom selected
- Frame rate limit
- Gamma/brightness adjustment
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Optional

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


class DisplayMode(Enum):
    """Display mode options."""

    WINDOWED = "Windowed"
    FULLSCREEN = "Fullscreen"
    BORDERLESS = "Borderless Fullscreen"


class QualityPreset(Enum):
    """Graphics quality presets."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    ULTRA = "Ultra"
    CUSTOM = "Custom"


@dataclass
class Resolution:
    """Display resolution with aspect ratio."""

    width: int
    height: int

    @property
    def aspect_ratio(self) -> str:
        """Get aspect ratio string."""
        from math import gcd

        divisor = gcd(self.width, self.height)
        w = self.width // divisor
        h = self.height // divisor
        # Normalize common ratios
        if (w, h) == (8, 5):
            return "16:10"
        elif (w, h) == (16, 9):
            return "16:9"
        elif (w, h) == (4, 3):
            return "4:3"
        elif (w, h) == (21, 9):
            return "21:9"
        elif (w, h) == (32, 9):
            return "32:9"
        return f"{w}:{h}"

    @property
    def display_string(self) -> str:
        """Get display string with aspect ratio."""
        return f"{self.width}x{self.height} ({self.aspect_ratio})"

    def __str__(self) -> str:
        return self.display_string


# Common resolutions
COMMON_RESOLUTIONS = [
    Resolution(1280, 720),  # HD
    Resolution(1366, 768),  # Common laptop
    Resolution(1600, 900),  # HD+
    Resolution(1920, 1080),  # Full HD
    Resolution(2560, 1080),  # Ultrawide FHD
    Resolution(2560, 1440),  # QHD
    Resolution(3440, 1440),  # Ultrawide QHD
    Resolution(3840, 2160),  # 4K UHD
    Resolution(5120, 2160),  # Ultrawide 4K
]


class VideoSettingsPanel(BaseSettingsPanel):
    """
    Video settings panel with resolution, display mode, and quality options.

    Features:
    - Resolution dropdown with aspect ratio display
    - Display mode (windowed/fullscreen/borderless)
    - VSync toggle
    - Quality presets with per-setting override
    - Frame rate limiting
    - Brightness/gamma adjustment
    - Preview changes before apply
    """

    QUALITY_SETTINGS = [
        "texture_quality",
        "shadow_quality",
        "particle_density",
        "anti_aliasing",
        "ambient_occlusion",
    ]

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        container: Optional[UIPanel] = None,
        visible: bool = True,
    ):
        """Initialize video settings panel."""
        self._resolution_dropdown: Optional[UIDropDownMenu] = None
        self._display_mode_dropdown: Optional[UIDropDownMenu] = None
        self._vsync_button: Optional[UIButton] = None
        self._quality_preset_dropdown: Optional[UIDropDownMenu] = None
        self._fps_limit_slider: Optional[UIHorizontalSlider] = None
        self._brightness_slider: Optional[UIHorizontalSlider] = None
        self._quality_controls: dict[str, UIDropDownMenu] = {}

        super().__init__(rect, manager, container, visible)

    @property
    def category_name(self) -> str:
        return "Video"

    @property
    def category_icon(self) -> str:
        return "display"

    def _register_settings(self) -> None:
        """Register all video settings."""
        # Display settings
        self.register_setting(
            SettingConfig(
                key="resolution",
                label="Resolution",
                setting_type=SettingType.DROPDOWN,
                default_value="1920x1080",
                description="Screen resolution",
                options=[str(r) for r in COMMON_RESOLUTIONS],
                requires_restart=False,
                accessibility_label="Display resolution selection",
            ),
            section="Display",
        )

        self.register_setting(
            SettingConfig(
                key="display_mode",
                label="Display Mode",
                setting_type=SettingType.DROPDOWN,
                default_value=DisplayMode.FULLSCREEN.value,
                description="Windowed, fullscreen, or borderless",
                options=[m.value for m in DisplayMode],
                requires_restart=False,
                accessibility_label="Display mode selection",
            ),
            section="Display",
        )

        self.register_setting(
            SettingConfig(
                key="vsync",
                label="VSync",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Synchronize with display refresh rate",
                accessibility_label="Vertical sync toggle",
            ),
            section="Display",
        )

        self.register_setting(
            SettingConfig(
                key="fps_limit",
                label="FPS Limit",
                setting_type=SettingType.SLIDER,
                default_value=60,
                min_value=30,
                max_value=240,
                step=10,
                description="Maximum frame rate (0 = unlimited)",
                accessibility_label="Frame rate limit slider",
            ),
            section="Display",
        )

        # Quality settings
        self.register_setting(
            SettingConfig(
                key="quality_preset",
                label="Quality Preset",
                setting_type=SettingType.DROPDOWN,
                default_value=QualityPreset.HIGH.value,
                description="Graphics quality preset",
                options=[p.value for p in QualityPreset],
                accessibility_label="Graphics quality preset selection",
            ),
            section="Quality",
        )

        quality_levels = ["Low", "Medium", "High", "Ultra"]

        self.register_setting(
            SettingConfig(
                key="texture_quality",
                label="Texture Quality",
                setting_type=SettingType.DROPDOWN,
                default_value="High",
                options=quality_levels,
                description="Texture resolution and filtering",
            ),
            section="Quality",
        )

        self.register_setting(
            SettingConfig(
                key="shadow_quality",
                label="Shadow Quality",
                setting_type=SettingType.DROPDOWN,
                default_value="High",
                options=quality_levels,
                description="Shadow map resolution and softness",
            ),
            section="Quality",
        )

        self.register_setting(
            SettingConfig(
                key="particle_density",
                label="Particle Density",
                setting_type=SettingType.DROPDOWN,
                default_value="High",
                options=quality_levels,
                description="Number and detail of particle effects",
            ),
            section="Quality",
        )

        self.register_setting(
            SettingConfig(
                key="anti_aliasing",
                label="Anti-Aliasing",
                setting_type=SettingType.DROPDOWN,
                default_value="FXAA",
                options=["Off", "FXAA", "SMAA", "MSAA 2x", "MSAA 4x"],
                description="Edge smoothing method",
            ),
            section="Quality",
        )

        self.register_setting(
            SettingConfig(
                key="ambient_occlusion",
                label="Ambient Occlusion",
                setting_type=SettingType.DROPDOWN,
                default_value="High",
                options=["Off", "Low", "Medium", "High"],
                description="Contact shadows in crevices",
            ),
            section="Quality",
        )

        # Visual adjustments
        self.register_setting(
            SettingConfig(
                key="brightness",
                label="Brightness",
                setting_type=SettingType.SLIDER,
                default_value=50,
                min_value=0,
                max_value=100,
                step=5,
                description="Display brightness adjustment",
                accessibility_label="Brightness slider",
            ),
            section="Visual",
        )

        self.register_setting(
            SettingConfig(
                key="gamma",
                label="Gamma",
                setting_type=SettingType.SLIDER,
                default_value=50,
                min_value=0,
                max_value=100,
                step=5,
                description="Gamma correction",
                accessibility_label="Gamma slider",
            ),
            section="Visual",
        )

    def _create_setting_controls(self) -> None:
        """Create UI controls for video settings."""
        y_pos = self.PANEL_PADDING
        control_x = self.PANEL_PADDING + self.LABEL_WIDTH + 20

        # === Display Section ===
        _, y_pos = self.create_section_header("Display", y_pos)

        # Resolution dropdown
        _, y_pos = self.create_setting_row(
            "resolution", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING  # Back up to add control

        resolution_options = [str(r) for r in COMMON_RESOLUTIONS]
        current_resolution = self.get_setting_value("resolution") or "1920x1080"

        self._resolution_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=resolution_options,
            starting_option=(
                current_resolution
                if current_resolution in resolution_options
                else resolution_options[3]
            ),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["resolution"] = self._resolution_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Display mode dropdown
        _, y_pos = self.create_setting_row(
            "display_mode", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        mode_options = [m.value for m in DisplayMode]
        current_mode = (
            self.get_setting_value("display_mode") or DisplayMode.FULLSCREEN.value
        )

        self._display_mode_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=mode_options,
            starting_option=(
                current_mode if current_mode in mode_options else mode_options[1]
            ),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["display_mode"] = self._display_mode_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # VSync toggle
        _, y_pos = self.create_setting_row("vsync", y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        vsync_enabled = self.get_setting_value("vsync")
        self._vsync_button = UIButton(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                100,
                self.SETTING_HEIGHT,
            ),
            text="ON" if vsync_enabled else "OFF",
            manager=self.manager,
            container=self._panel,
        )
        self._elements["vsync"] = self._vsync_button
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # FPS Limit slider
        _, y_pos = self.create_setting_row(
            "fps_limit", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        fps_value = self.get_setting_value("fps_limit") or 60
        self._fps_limit_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=fps_value,
            value_range=(30, 240),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["fps_limit"] = self._fps_limit_slider

        # FPS value label
        self._fps_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=str(int(fps_value)),
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SECTION_SPACING

        # === Quality Section ===
        _, y_pos = self.create_section_header("Quality", y_pos)

        # Quality preset dropdown
        _, y_pos = self.create_setting_row(
            "quality_preset", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        preset_options = [p.value for p in QualityPreset]
        current_preset = (
            self.get_setting_value("quality_preset") or QualityPreset.HIGH.value
        )

        self._quality_preset_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=preset_options,
            starting_option=(
                current_preset
                if current_preset in preset_options
                else preset_options[2]
            ),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["quality_preset"] = self._quality_preset_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Individual quality settings (shown when Custom)
        quality_keys = [
            "texture_quality",
            "shadow_quality",
            "particle_density",
            "anti_aliasing",
            "ambient_occlusion",
        ]

        for key in quality_keys:
            _, y_pos = self.create_setting_row(key, y_pos, include_description=False)
            y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

            config = self._settings[key].config
            current_value = self.get_setting_value(key) or config.default_value

            dropdown = UIDropDownMenu(
                relative_rect=pygame.Rect(
                    control_x,
                    y_pos,
                    self.CONTROL_WIDTH,
                    self.SETTING_HEIGHT,
                ),
                options_list=config.options,
                starting_option=(
                    current_value
                    if current_value in config.options
                    else config.options[2]
                ),
                manager=self.manager,
                container=self._panel,
            )
            self._quality_controls[key] = dropdown
            self._elements[key] = dropdown
            y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Update quality control visibility
        self._update_quality_controls_visibility()

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Visual Section ===
        _, y_pos = self.create_section_header("Visual Adjustments", y_pos)

        # Brightness slider
        _, y_pos = self.create_setting_row(
            "brightness", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        brightness_value = self.get_setting_value("brightness") or 50
        self._brightness_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=brightness_value,
            value_range=(0, 100),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["brightness"] = self._brightness_slider

        # Brightness value label
        self._brightness_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(brightness_value)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Gamma slider
        _, y_pos = self.create_setting_row("gamma", y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        gamma_value = self.get_setting_value("gamma") or 50
        self._gamma_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=gamma_value,
            value_range=(0, 100),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["gamma"] = self._gamma_slider

        # Gamma value label
        self._gamma_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(gamma_value)}%",
            manager=self.manager,
            container=self._panel,
        )

    def _update_quality_controls_visibility(self) -> None:
        """Show/hide individual quality controls based on preset."""
        current_preset = self.get_setting_value("quality_preset")
        is_custom = current_preset == QualityPreset.CUSTOM.value

        for key, dropdown in self._quality_controls.items():
            if is_custom:
                dropdown.show()
            else:
                dropdown.hide()

    def _apply_quality_preset(self, preset: str) -> None:
        """Apply a quality preset to all quality settings."""
        presets = {
            QualityPreset.LOW.value: {
                "texture_quality": "Low",
                "shadow_quality": "Low",
                "particle_density": "Low",
                "anti_aliasing": "Off",
                "ambient_occlusion": "Off",
            },
            QualityPreset.MEDIUM.value: {
                "texture_quality": "Medium",
                "shadow_quality": "Medium",
                "particle_density": "Medium",
                "anti_aliasing": "FXAA",
                "ambient_occlusion": "Low",
            },
            QualityPreset.HIGH.value: {
                "texture_quality": "High",
                "shadow_quality": "High",
                "particle_density": "High",
                "anti_aliasing": "SMAA",
                "ambient_occlusion": "Medium",
            },
            QualityPreset.ULTRA.value: {
                "texture_quality": "Ultra",
                "shadow_quality": "Ultra",
                "particle_density": "Ultra",
                "anti_aliasing": "MSAA 4x",
                "ambient_occlusion": "High",
            },
        }

        if preset in presets:
            for key, value in presets[preset].items():
                self.set_setting_value(key, value)

    def _load_current_values(self) -> dict[str, Any]:
        """Load current video settings."""
        # In a real implementation, this would load from SettingsManager
        # For now, return defaults
        return {
            "resolution": "1920x1080",
            "display_mode": DisplayMode.FULLSCREEN.value,
            "vsync": True,
            "fps_limit": 60,
            "quality_preset": QualityPreset.HIGH.value,
            "texture_quality": "High",
            "shadow_quality": "High",
            "particle_density": "High",
            "anti_aliasing": "SMAA",
            "ambient_occlusion": "Medium",
            "brightness": 50,
            "gamma": 50,
        }

    def _save_values(self, values: dict[str, Any]) -> bool:
        """Save video settings."""
        try:
            # In a real implementation, this would save via SettingsManager
            logger.info(f"Saving video settings: {values}")
            return True
        except Exception as e:
            logger.error(f"Failed to save video settings: {e}")
            return False

    def process_event(self, event: pygame.event.Event) -> bool:
        """Process UI events."""
        if not self._is_visible:
            return False

        # Handle pygame_gui events
        if event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if event.ui_element == self._resolution_dropdown:
                self.set_setting_value("resolution", event.text)
                return True
            elif event.ui_element == self._display_mode_dropdown:
                self.set_setting_value("display_mode", event.text)
                return True
            elif event.ui_element == self._quality_preset_dropdown:
                self.set_setting_value("quality_preset", event.text)
                if event.text != QualityPreset.CUSTOM.value:
                    self._apply_quality_preset(event.text)
                self._update_quality_controls_visibility()
                return True
            else:
                # Check quality controls
                for key, dropdown in self._quality_controls.items():
                    if event.ui_element == dropdown:
                        self.set_setting_value(key, event.text)
                        # Switch to custom if individual setting changed
                        self.set_setting_value(
                            "quality_preset", QualityPreset.CUSTOM.value
                        )
                        return True

        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self._vsync_button:
                current = self.get_setting_value("vsync")
                new_value = not current
                self.set_setting_value("vsync", new_value)
                self._vsync_button.set_text("ON" if new_value else "OFF")
                return True

        elif event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            if event.ui_element == self._fps_limit_slider:
                value = int(event.value)
                self.set_setting_value("fps_limit", value)
                self._fps_label.set_text(str(value))
                return True
            elif event.ui_element == self._brightness_slider:
                value = int(event.value)
                self.set_setting_value("brightness", value)
                self._brightness_label.set_text(f"{value}%")
                return True
            elif event.ui_element == self._gamma_slider:
                value = int(event.value)
                self.set_setting_value("gamma", value)
                self._gamma_label.set_text(f"{value}%")
                return True

        return super().process_event(event)

    def _refresh_controls(self) -> None:
        """Refresh all controls to match current values."""
        # Resolution
        resolution = self.get_setting_value("resolution")
        if self._resolution_dropdown and resolution:
            # UIDropDownMenu doesn't have a direct set method, would need recreation
            pass

        # VSync
        vsync = self.get_setting_value("vsync")
        if self._vsync_button:
            self._vsync_button.set_text("ON" if vsync else "OFF")

        # FPS
        fps = self.get_setting_value("fps_limit")
        if self._fps_limit_slider and fps:
            self._fps_limit_slider.set_current_value(fps)
            self._fps_label.set_text(str(int(fps)))

        # Brightness
        brightness = self.get_setting_value("brightness")
        if self._brightness_slider and brightness:
            self._brightness_slider.set_current_value(brightness)
            self._brightness_label.set_text(f"{int(brightness)}%")

        # Gamma
        gamma = self.get_setting_value("gamma")
        if self._gamma_slider and gamma:
            self._gamma_slider.set_current_value(gamma)
            self._gamma_label.set_text(f"{int(gamma)}%")

        # Update quality controls visibility
        self._update_quality_controls_visibility()

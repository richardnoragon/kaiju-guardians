"""
Accessibility Settings Panel

Comprehensive accessibility options for inclusive gameplay:
- Colorblind modes (Deuteranopia, Protanopia, Tritanopia)
- Text size scaling
- High contrast mode
- Motion reduction
- Subtitle settings (size, background, speaker identification)
- Screen reader support
- Input timing adjustments
- Audio cues for visual events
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


class ColorblindMode(Enum):
    """Colorblind assistance modes."""

    OFF = "Off"
    DEUTERANOPIA = "Deuteranopia (Green-Blind)"
    PROTANOPIA = "Protanopia (Red-Blind)"
    TRITANOPIA = "Tritanopia (Blue-Blind)"
    ACHROMATOPSIA = "Achromatopsia (Grayscale)"


class TextSize(Enum):
    """Text size options."""

    SMALL = "Small"
    MEDIUM = "Medium"
    LARGE = "Large"
    EXTRA_LARGE = "Extra Large"


class SubtitleBackground(Enum):
    """Subtitle background options."""

    NONE = "None"
    SEMI_TRANSPARENT = "Semi-Transparent"
    OPAQUE = "Opaque"


class MotionReduction(Enum):
    """Motion reduction levels."""

    OFF = "Off"
    REDUCED = "Reduced"
    MINIMAL = "Minimal"


class AccessibilitySettingsPanel(BaseSettingsPanel):
    """
    Accessibility settings panel with comprehensive options.

    Features:
    - Multiple colorblind filter modes
    - Scalable text size (100%-200%)
    - High contrast mode for visibility
    - Motion reduction for vestibular sensitivity
    - Detailed subtitle customization
    - Screen reader compatibility
    - Input timing adjustments
    - Audio cues for visual events
    - Focus indicators
    """

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        container: Optional[UIPanel] = None,
        visible: bool = True,
    ):
        """Initialize accessibility settings panel."""
        # Visual controls
        self._colorblind_dropdown: Optional[UIDropDownMenu] = None
        self._text_size_dropdown: Optional[UIDropDownMenu] = None
        self._ui_scale_slider: Optional[UIHorizontalSlider] = None
        self._high_contrast_button: Optional[UIButton] = None
        self._motion_reduction_dropdown: Optional[UIDropDownMenu] = None

        # Subtitle controls
        self._subtitles_button: Optional[UIButton] = None
        self._subtitle_size_dropdown: Optional[UIDropDownMenu] = None
        self._subtitle_bg_dropdown: Optional[UIDropDownMenu] = None
        self._speaker_id_button: Optional[UIButton] = None
        self._subtitle_opacity_slider: Optional[UIHorizontalSlider] = None

        # Audio controls
        self._audio_cues_button: Optional[UIButton] = None
        self._screen_reader_button: Optional[UIButton] = None

        # Input controls
        self._hold_to_press_button: Optional[UIButton] = None
        self._input_timing_slider: Optional[UIHorizontalSlider] = None
        self._focus_indicators_button: Optional[UIButton] = None

        # Labels for dynamic values
        self._ui_scale_label: Optional[UILabel] = None
        self._subtitle_opacity_label: Optional[UILabel] = None
        self._input_timing_label: Optional[UILabel] = None

        super().__init__(rect, manager, container, visible)

    @property
    def category_name(self) -> str:
        return "Accessibility"

    @property
    def category_icon(self) -> str:
        return "accessibility"

    def _register_settings(self) -> None:
        """Register all accessibility settings."""
        # Visual settings
        self.register_setting(
            SettingConfig(
                key="colorblind_mode",
                label="Colorblind Mode",
                setting_type=SettingType.DROPDOWN,
                default_value=ColorblindMode.OFF.value,
                description="Apply color correction filters",
                options=[m.value for m in ColorblindMode],
                accessibility_label="Colorblind mode selection",
            ),
            section="Visual",
        )

        self.register_setting(
            SettingConfig(
                key="text_size",
                label="Text Size",
                setting_type=SettingType.DROPDOWN,
                default_value=TextSize.MEDIUM.value,
                description="Adjust all text size",
                options=[s.value for s in TextSize],
                accessibility_label="Text size selection",
            ),
            section="Visual",
        )

        self.register_setting(
            SettingConfig(
                key="ui_scale",
                label="UI Scale",
                setting_type=SettingType.SLIDER,
                default_value=100,
                min_value=75,
                max_value=200,
                step=25,
                description="Scale all UI elements",
                accessibility_label="UI scale slider",
            ),
            section="Visual",
        )

        self.register_setting(
            SettingConfig(
                key="high_contrast",
                label="High Contrast",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Increase color contrast for visibility",
                accessibility_label="High contrast mode toggle",
            ),
            section="Visual",
        )

        self.register_setting(
            SettingConfig(
                key="motion_reduction",
                label="Motion Reduction",
                setting_type=SettingType.DROPDOWN,
                default_value=MotionReduction.OFF.value,
                description="Reduce screen motion and effects",
                options=[m.value for m in MotionReduction],
                accessibility_label="Motion reduction selection",
            ),
            section="Visual",
        )

        self.register_setting(
            SettingConfig(
                key="screen_shake",
                label="Screen Shake",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Enable camera shake effects",
                accessibility_label="Screen shake toggle",
            ),
            section="Visual",
        )

        # Subtitle settings
        self.register_setting(
            SettingConfig(
                key="subtitles_enabled",
                label="Subtitles",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show subtitles for dialogue",
                accessibility_label="Subtitles toggle",
            ),
            section="Subtitles",
        )

        self.register_setting(
            SettingConfig(
                key="subtitle_size",
                label="Subtitle Size",
                setting_type=SettingType.DROPDOWN,
                default_value=TextSize.MEDIUM.value,
                description="Size of subtitle text",
                options=[s.value for s in TextSize],
                accessibility_label="Subtitle size selection",
            ),
            section="Subtitles",
        )

        self.register_setting(
            SettingConfig(
                key="subtitle_background",
                label="Subtitle Background",
                setting_type=SettingType.DROPDOWN,
                default_value=SubtitleBackground.SEMI_TRANSPARENT.value,
                description="Background behind subtitles",
                options=[b.value for b in SubtitleBackground],
                accessibility_label="Subtitle background selection",
            ),
            section="Subtitles",
        )

        self.register_setting(
            SettingConfig(
                key="subtitle_opacity",
                label="Background Opacity",
                setting_type=SettingType.SLIDER,
                default_value=70,
                min_value=0,
                max_value=100,
                step=10,
                description="Opacity of subtitle background",
                accessibility_label="Subtitle background opacity slider",
            ),
            section="Subtitles",
        )

        self.register_setting(
            SettingConfig(
                key="speaker_identification",
                label="Speaker Labels",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show speaker name with subtitles",
                accessibility_label="Speaker identification toggle",
            ),
            section="Subtitles",
        )

        self.register_setting(
            SettingConfig(
                key="sound_captions",
                label="Sound Captions",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Show captions for sound effects",
                accessibility_label="Sound captions toggle",
            ),
            section="Subtitles",
        )

        # Audio cues
        self.register_setting(
            SettingConfig(
                key="audio_cues",
                label="Audio Cues",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Play sounds for UI events",
                accessibility_label="Audio cues toggle",
            ),
            section="Audio",
        )

        self.register_setting(
            SettingConfig(
                key="screen_reader",
                label="Screen Reader",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Enable screen reader support",
                accessibility_label="Screen reader toggle",
            ),
            section="Audio",
        )

        self.register_setting(
            SettingConfig(
                key="navigation_sounds",
                label="Navigation Sounds",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Play sounds for menu navigation",
                accessibility_label="Navigation sounds toggle",
            ),
            section="Audio",
        )

        # Input settings
        self.register_setting(
            SettingConfig(
                key="hold_to_press",
                label="Hold to Confirm",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Hold buttons instead of tap",
                accessibility_label="Hold to confirm toggle",
            ),
            section="Input",
        )

        self.register_setting(
            SettingConfig(
                key="input_timing_tolerance",
                label="Input Timing",
                setting_type=SettingType.SLIDER,
                default_value=100,
                min_value=50,
                max_value=200,
                step=10,
                description="Adjust input timing windows",
                accessibility_label="Input timing slider",
            ),
            section="Input",
        )

        self.register_setting(
            SettingConfig(
                key="focus_indicators",
                label="Focus Indicators",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show focus outlines on UI elements",
                accessibility_label="Focus indicators toggle",
            ),
            section="Input",
        )

        self.register_setting(
            SettingConfig(
                key="sticky_keys",
                label="Sticky Keys",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Hold modifier keys without holding",
                accessibility_label="Sticky keys toggle",
            ),
            section="Input",
        )

    def _create_setting_controls(self) -> None:
        """Create UI controls for accessibility settings."""
        y_pos = self.PANEL_PADDING
        control_x = self.PANEL_PADDING + self.LABEL_WIDTH + 20

        # === Visual Section ===
        _, y_pos = self.create_section_header("Visual", y_pos)

        # Colorblind mode
        y_pos = self._create_dropdown_row(
            "colorblind_mode",
            y_pos,
            control_x,
            [m.value for m in ColorblindMode],
        )

        # Text size
        y_pos = self._create_dropdown_row(
            "text_size",
            y_pos,
            control_x,
            [s.value for s in TextSize],
        )

        # UI Scale slider
        _, y_pos = self.create_setting_row("ui_scale", y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        ui_scale = self.get_setting_value("ui_scale") or 100
        self._ui_scale_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=ui_scale,
            value_range=(75, 200),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["ui_scale"] = self._ui_scale_slider

        self._ui_scale_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(ui_scale)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # High contrast toggle
        y_pos = self._create_toggle_row("high_contrast", y_pos, control_x)

        # Motion reduction
        y_pos = self._create_dropdown_row(
            "motion_reduction",
            y_pos,
            control_x,
            [m.value for m in MotionReduction],
        )

        # Screen shake toggle
        y_pos = self._create_toggle_row("screen_shake", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Subtitles Section ===
        _, y_pos = self.create_section_header("Subtitles", y_pos)

        # Subtitles enabled
        y_pos = self._create_toggle_row("subtitles_enabled", y_pos, control_x)

        # Subtitle size
        y_pos = self._create_dropdown_row(
            "subtitle_size",
            y_pos,
            control_x,
            [s.value for s in TextSize],
        )

        # Subtitle background
        y_pos = self._create_dropdown_row(
            "subtitle_background",
            y_pos,
            control_x,
            [b.value for b in SubtitleBackground],
        )

        # Subtitle opacity slider
        _, y_pos = self.create_setting_row(
            "subtitle_opacity", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        opacity = self.get_setting_value("subtitle_opacity") or 70
        self._subtitle_opacity_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=opacity,
            value_range=(0, 100),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["subtitle_opacity"] = self._subtitle_opacity_slider

        self._subtitle_opacity_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(opacity)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Speaker identification
        y_pos = self._create_toggle_row("speaker_identification", y_pos, control_x)

        # Sound captions
        y_pos = self._create_toggle_row("sound_captions", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Audio Section ===
        _, y_pos = self.create_section_header("Audio Accessibility", y_pos)

        # Audio cues
        y_pos = self._create_toggle_row("audio_cues", y_pos, control_x)

        # Screen reader
        y_pos = self._create_toggle_row("screen_reader", y_pos, control_x)

        # Navigation sounds
        y_pos = self._create_toggle_row("navigation_sounds", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Input Section ===
        _, y_pos = self.create_section_header("Input Accessibility", y_pos)

        # Hold to confirm
        y_pos = self._create_toggle_row("hold_to_press", y_pos, control_x)

        # Input timing slider
        _, y_pos = self.create_setting_row(
            "input_timing_tolerance", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        timing = self.get_setting_value("input_timing_tolerance") or 100
        self._input_timing_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=timing,
            value_range=(50, 200),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["input_timing_tolerance"] = self._input_timing_slider

        self._input_timing_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(timing)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Focus indicators
        y_pos = self._create_toggle_row("focus_indicators", y_pos, control_x)

        # Sticky keys
        y_pos = self._create_toggle_row("sticky_keys", y_pos, control_x)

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

        # Store reference for specific buttons
        if key == "high_contrast":
            self._high_contrast_button = button
        elif key == "subtitles_enabled":
            self._subtitles_button = button
        elif key == "speaker_identification":
            self._speaker_id_button = button
        elif key == "audio_cues":
            self._audio_cues_button = button
        elif key == "screen_reader":
            self._screen_reader_button = button
        elif key == "hold_to_press":
            self._hold_to_press_button = button
        elif key == "focus_indicators":
            self._focus_indicators_button = button

        return y_pos + self.SETTING_HEIGHT + self.SETTING_SPACING

    def _create_dropdown_row(
        self,
        key: str,
        y_pos: int,
        control_x: int,
        options: list[str],
    ) -> int:
        """Create a dropdown selection row."""
        _, y_pos = self.create_setting_row(key, y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        current_value = self.get_setting_value(key) or options[0]

        dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=options,
            starting_option=current_value if current_value in options else options[0],
            manager=self.manager,
            container=self._panel,
        )
        self._elements[key] = dropdown

        # Store reference for specific dropdowns
        if key == "colorblind_mode":
            self._colorblind_dropdown = dropdown
        elif key == "text_size":
            self._text_size_dropdown = dropdown
        elif key == "motion_reduction":
            self._motion_reduction_dropdown = dropdown
        elif key == "subtitle_size":
            self._subtitle_size_dropdown = dropdown
        elif key == "subtitle_background":
            self._subtitle_bg_dropdown = dropdown

        return y_pos + self.SETTING_HEIGHT + self.SETTING_SPACING

    def _load_current_values(self) -> dict[str, Any]:
        """Load current accessibility settings."""
        return {
            "colorblind_mode": ColorblindMode.OFF.value,
            "text_size": TextSize.MEDIUM.value,
            "ui_scale": 100,
            "high_contrast": False,
            "motion_reduction": MotionReduction.OFF.value,
            "screen_shake": True,
            "subtitles_enabled": True,
            "subtitle_size": TextSize.MEDIUM.value,
            "subtitle_background": SubtitleBackground.SEMI_TRANSPARENT.value,
            "subtitle_opacity": 70,
            "speaker_identification": True,
            "sound_captions": False,
            "audio_cues": False,
            "screen_reader": False,
            "navigation_sounds": True,
            "hold_to_press": False,
            "input_timing_tolerance": 100,
            "focus_indicators": True,
            "sticky_keys": False,
        }

    def _save_values(self, values: dict[str, Any]) -> bool:
        """Save accessibility settings."""
        try:
            logger.info(f"Saving accessibility settings: {values}")
            return True
        except Exception as e:
            logger.error(f"Failed to save accessibility settings: {e}")
            return False

    def process_event(self, event: pygame.event.Event) -> bool:
        """Process UI events."""
        if not self._is_visible:
            return False

        # Handle button presses (toggles)
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            for key, element in self._elements.items():
                if isinstance(element, UIButton) and event.ui_element == element:
                    current = self.get_setting_value(key)
                    new_value = not current
                    self.set_setting_value(key, new_value)
                    element.set_text("ON" if new_value else "OFF")
                    return True

        # Handle dropdown changes
        elif event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            for key, element in self._elements.items():
                if isinstance(element, UIDropDownMenu) and event.ui_element == element:
                    self.set_setting_value(key, event.text)
                    return True

        # Handle slider changes
        elif event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            if event.ui_element == self._ui_scale_slider:
                value = int(event.value)
                self.set_setting_value("ui_scale", value)
                self._ui_scale_label.set_text(f"{value}%")
                return True
            elif event.ui_element == self._subtitle_opacity_slider:
                value = int(event.value)
                self.set_setting_value("subtitle_opacity", value)
                self._subtitle_opacity_label.set_text(f"{value}%")
                return True
            elif event.ui_element == self._input_timing_slider:
                value = int(event.value)
                self.set_setting_value("input_timing_tolerance", value)
                self._input_timing_label.set_text(f"{value}%")
                return True

        return super().process_event(event)

    def _refresh_controls(self) -> None:
        """Refresh all controls to match current values."""
        # Refresh toggles
        toggle_keys = [
            "high_contrast",
            "screen_shake",
            "subtitles_enabled",
            "speaker_identification",
            "sound_captions",
            "audio_cues",
            "screen_reader",
            "navigation_sounds",
            "hold_to_press",
            "focus_indicators",
            "sticky_keys",
        ]

        for key in toggle_keys:
            value = self.get_setting_value(key)
            if key in self._elements:
                element = self._elements[key]
                if isinstance(element, UIButton):
                    element.set_text("ON" if value else "OFF")

        # Refresh sliders
        if self._ui_scale_slider:
            value = self.get_setting_value("ui_scale")
            if value:
                self._ui_scale_slider.set_current_value(value)
                self._ui_scale_label.set_text(f"{int(value)}%")

        if self._subtitle_opacity_slider:
            value = self.get_setting_value("subtitle_opacity")
            if value:
                self._subtitle_opacity_slider.set_current_value(value)
                self._subtitle_opacity_label.set_text(f"{int(value)}%")

        if self._input_timing_slider:
            value = self.get_setting_value("input_timing_tolerance")
            if value:
                self._input_timing_slider.set_current_value(value)
                self._input_timing_label.set_text(f"{int(value)}%")

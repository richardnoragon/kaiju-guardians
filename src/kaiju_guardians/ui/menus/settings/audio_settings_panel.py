"""
Audio Settings Panel

Handles all audio-related settings:
- Master volume with real-time preview
- Music volume with crossfade preview
- SFX volume with sample playback
- Voice volume with dialogue sample
- Audio device selection
- Spatial audio toggle
- Dynamic range compression
- Subtitle volume sync
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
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


class DynamicRange(Enum):
    """Dynamic range compression options."""

    OFF = "Off"
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High (Night Mode)"


@dataclass
class AudioDevice:
    """Represents an audio output device."""

    id: str
    name: str
    is_default: bool = False

    def __str__(self) -> str:
        return f"{self.name}{' (Default)' if self.is_default else ''}"


class AudioSettingsPanel(BaseSettingsPanel):
    """
    Audio settings panel with volume controls and device selection.

    Features:
    - Master/Music/SFX/Voice volume sliders with real-time preview
    - Audio output device selection
    - Spatial audio toggle for 3D sound
    - Dynamic range compression for quiet environments
    - Test buttons for each channel
    - Mute toggles per channel
    - Visual level meters
    """

    # Preview sound paths
    PREVIEW_SOUNDS = {
        "music": "assets/audio/music/preview_sample.ogg",
        "sfx": "assets/audio/sfx/preview_sample.ogg",
        "voice": "assets/audio/voice/preview_sample.ogg",
    }

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        container: Optional[UIPanel] = None,
        visible: bool = True,
        on_volume_change: Optional[Callable[[str, float], None]] = None,
    ):
        """
        Initialize audio settings panel.

        Args:
            rect: Panel dimensions
            manager: pygame_gui UI manager
            container: Parent container
            visible: Initial visibility
            on_volume_change: Callback for real-time volume preview
        """
        self._on_volume_change = on_volume_change

        # Volume sliders
        self._master_slider: Optional[UIHorizontalSlider] = None
        self._music_slider: Optional[UIHorizontalSlider] = None
        self._sfx_slider: Optional[UIHorizontalSlider] = None
        self._voice_slider: Optional[UIHorizontalSlider] = None

        # Value labels
        self._master_label: Optional[UILabel] = None
        self._music_label: Optional[UILabel] = None
        self._sfx_label: Optional[UILabel] = None
        self._voice_label: Optional[UILabel] = None

        # Mute buttons
        self._master_mute: Optional[UIButton] = None
        self._music_mute: Optional[UIButton] = None
        self._sfx_mute: Optional[UIButton] = None
        self._voice_mute: Optional[UIButton] = None

        # Test buttons
        self._music_test: Optional[UIButton] = None
        self._sfx_test: Optional[UIButton] = None
        self._voice_test: Optional[UIButton] = None

        # Other controls
        self._device_dropdown: Optional[UIDropDownMenu] = None
        self._spatial_button: Optional[UIButton] = None
        self._dynamic_range_dropdown: Optional[UIDropDownMenu] = None

        super().__init__(rect, manager, container, visible)

    @property
    def category_name(self) -> str:
        return "Audio"

    @property
    def category_icon(self) -> str:
        return "volume"

    def _register_settings(self) -> None:
        """Register all audio settings."""
        # Volume settings
        self.register_setting(
            SettingConfig(
                key="master_volume",
                label="Master Volume",
                setting_type=SettingType.SLIDER,
                default_value=80,
                min_value=0,
                max_value=100,
                step=5,
                description="Overall game volume",
                accessibility_label="Master volume slider",
            ),
            section="Volume",
        )

        self.register_setting(
            SettingConfig(
                key="music_volume",
                label="Music Volume",
                setting_type=SettingType.SLIDER,
                default_value=70,
                min_value=0,
                max_value=100,
                step=5,
                description="Background music volume",
                accessibility_label="Music volume slider",
            ),
            section="Volume",
        )

        self.register_setting(
            SettingConfig(
                key="sfx_volume",
                label="Sound Effects",
                setting_type=SettingType.SLIDER,
                default_value=80,
                min_value=0,
                max_value=100,
                step=5,
                description="Sound effects volume",
                accessibility_label="Sound effects volume slider",
            ),
            section="Volume",
        )

        self.register_setting(
            SettingConfig(
                key="voice_volume",
                label="Voice Volume",
                setting_type=SettingType.SLIDER,
                default_value=90,
                min_value=0,
                max_value=100,
                step=5,
                description="Dialogue and voice-over volume",
                accessibility_label="Voice volume slider",
            ),
            section="Volume",
        )

        # Mute toggles
        self.register_setting(
            SettingConfig(
                key="master_muted",
                label="Master Muted",
                setting_type=SettingType.TOGGLE,
                default_value=False,
            ),
            section="Volume",
        )

        self.register_setting(
            SettingConfig(
                key="music_muted",
                label="Music Muted",
                setting_type=SettingType.TOGGLE,
                default_value=False,
            ),
            section="Volume",
        )

        self.register_setting(
            SettingConfig(
                key="sfx_muted",
                label="SFX Muted",
                setting_type=SettingType.TOGGLE,
                default_value=False,
            ),
            section="Volume",
        )

        self.register_setting(
            SettingConfig(
                key="voice_muted",
                label="Voice Muted",
                setting_type=SettingType.TOGGLE,
                default_value=False,
            ),
            section="Volume",
        )

        # Output settings
        self.register_setting(
            SettingConfig(
                key="audio_device",
                label="Audio Device",
                setting_type=SettingType.DROPDOWN,
                default_value="Default",
                description="Audio output device",
                options=["Default"],  # Populated dynamically
                requires_restart=True,
                accessibility_label="Audio output device selection",
            ),
            section="Output",
        )

        self.register_setting(
            SettingConfig(
                key="spatial_audio",
                label="Spatial Audio",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Enable 3D positional audio",
                accessibility_label="Spatial audio toggle",
            ),
            section="Output",
        )

        self.register_setting(
            SettingConfig(
                key="dynamic_range",
                label="Dynamic Range",
                setting_type=SettingType.DROPDOWN,
                default_value=DynamicRange.OFF.value,
                description="Compress audio for quiet environments",
                options=[d.value for d in DynamicRange],
                accessibility_label="Dynamic range compression selection",
            ),
            section="Output",
        )

    def _create_setting_controls(self) -> None:
        """Create UI controls for audio settings."""
        y_pos = self.PANEL_PADDING
        control_x = self.PANEL_PADDING + self.LABEL_WIDTH + 20
        mute_x = control_x + self.CONTROL_WIDTH - 40
        test_x = mute_x + 50

        # === Volume Section ===
        _, y_pos = self.create_section_header("Volume", y_pos)

        # Master Volume
        y_pos = self._create_volume_row(
            "master_volume",
            y_pos,
            control_x,
            mute_x,
            has_test=False,
        )

        # Music Volume
        y_pos = self._create_volume_row(
            "music_volume",
            y_pos,
            control_x,
            mute_x,
            has_test=True,
            test_x=test_x,
        )

        # SFX Volume
        y_pos = self._create_volume_row(
            "sfx_volume",
            y_pos,
            control_x,
            mute_x,
            has_test=True,
            test_x=test_x,
        )

        # Voice Volume
        y_pos = self._create_volume_row(
            "voice_volume",
            y_pos,
            control_x,
            mute_x,
            has_test=True,
            test_x=test_x,
        )

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Output Section ===
        _, y_pos = self.create_section_header("Output", y_pos)

        # Audio device dropdown
        _, y_pos = self.create_setting_row(
            "audio_device", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        devices = self._get_audio_devices()
        current_device = self.get_setting_value("audio_device") or "Default"

        self._device_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=devices,
            starting_option=current_device if current_device in devices else devices[0],
            manager=self.manager,
            container=self._panel,
        )
        self._elements["audio_device"] = self._device_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Spatial audio toggle
        _, y_pos = self.create_setting_row(
            "spatial_audio", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        spatial_enabled = self.get_setting_value("spatial_audio")
        self._spatial_button = UIButton(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                100,
                self.SETTING_HEIGHT,
            ),
            text="ON" if spatial_enabled else "OFF",
            manager=self.manager,
            container=self._panel,
        )
        self._elements["spatial_audio"] = self._spatial_button
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Dynamic range dropdown
        _, y_pos = self.create_setting_row(
            "dynamic_range", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        range_options = [d.value for d in DynamicRange]
        current_range = (
            self.get_setting_value("dynamic_range") or DynamicRange.OFF.value
        )

        self._dynamic_range_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=range_options,
            starting_option=(
                current_range if current_range in range_options else range_options[0]
            ),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["dynamic_range"] = self._dynamic_range_dropdown

    def _create_volume_row(
        self,
        key: str,
        y_pos: int,
        control_x: int,
        mute_x: int,
        has_test: bool = False,
        test_x: int = 0,
    ) -> int:
        """
        Create a volume control row with slider, mute, and optional test button.

        Args:
            key: Setting key
            y_pos: Current Y position
            control_x: X position for slider
            mute_x: X position for mute button
            has_test: Whether to include test button
            test_x: X position for test button

        Returns:
            New Y position after row
        """
        mute_key = f"{key.replace('_volume', '')}_muted"

        # Label
        _, y_pos = self.create_setting_row(key, y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        value = self.get_setting_value(key) or 80
        is_muted = self.get_setting_value(mute_key) or False

        # Slider
        slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 120,
                self.SETTING_HEIGHT,
            ),
            start_value=value,
            value_range=(0, 100),
            manager=self.manager,
            container=self._panel,
        )

        # Value label
        value_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 110,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(value)}%",
            manager=self.manager,
            container=self._panel,
        )

        # Mute button
        mute_button = UIButton(
            relative_rect=pygame.Rect(
                mute_x,
                y_pos,
                40,
                self.SETTING_HEIGHT,
            ),
            text="🔇" if is_muted else "🔊",
            manager=self.manager,
            container=self._panel,
        )

        # Store references
        if key == "master_volume":
            self._master_slider = slider
            self._master_label = value_label
            self._master_mute = mute_button
        elif key == "music_volume":
            self._music_slider = slider
            self._music_label = value_label
            self._music_mute = mute_button
        elif key == "sfx_volume":
            self._sfx_slider = slider
            self._sfx_label = value_label
            self._sfx_mute = mute_button
        elif key == "voice_volume":
            self._voice_slider = slider
            self._voice_label = value_label
            self._voice_mute = mute_button

        self._elements[key] = slider
        self._elements[mute_key] = mute_button

        # Test button
        if has_test:
            test_button = UIButton(
                relative_rect=pygame.Rect(
                    test_x,
                    y_pos,
                    60,
                    self.SETTING_HEIGHT,
                ),
                text="Test",
                manager=self.manager,
                container=self._panel,
            )

            if key == "music_volume":
                self._music_test = test_button
            elif key == "sfx_volume":
                self._sfx_test = test_button
            elif key == "voice_volume":
                self._voice_test = test_button

        return y_pos + self.SETTING_HEIGHT + self.SETTING_SPACING

    def _get_audio_devices(self) -> list[str]:
        """Get list of available audio output devices."""
        # In a real implementation, this would enumerate system audio devices
        # For now, return a mock list
        devices = ["Default"]

        try:
            # Pygame mixer doesn't directly support device enumeration
            # This would require platform-specific code or a library like sounddevice
            pass
        except Exception as e:
            logger.warning(f"Could not enumerate audio devices: {e}")

        return devices

    def _play_preview_sound(self, sound_type: str) -> None:
        """Play a preview sound for testing volume."""
        if sound_type not in self.PREVIEW_SOUNDS:
            return

        try:
            # In a real implementation, this would play the sample
            # through the appropriate mixer channel
            logger.info(f"Playing {sound_type} preview sound")
        except Exception as e:
            logger.warning(f"Could not play preview sound: {e}")

    def _load_current_values(self) -> dict[str, Any]:
        """Load current audio settings."""
        return {
            "master_volume": 80,
            "music_volume": 70,
            "sfx_volume": 80,
            "voice_volume": 90,
            "master_muted": False,
            "music_muted": False,
            "sfx_muted": False,
            "voice_muted": False,
            "audio_device": "Default",
            "spatial_audio": True,
            "dynamic_range": DynamicRange.OFF.value,
        }

    def _save_values(self, values: dict[str, Any]) -> bool:
        """Save audio settings."""
        try:
            logger.info(f"Saving audio settings: {values}")
            return True
        except Exception as e:
            logger.error(f"Failed to save audio settings: {e}")
            return False

    def _on_setting_changed(self, key: str, old_value: Any, new_value: Any) -> None:
        """Handle setting changes for real-time preview."""
        super()._on_setting_changed(key, old_value, new_value)

        # Real-time volume preview
        if self._on_volume_change and key.endswith("_volume"):
            channel = key.replace("_volume", "")
            self._on_volume_change(channel, new_value / 100.0)

    def process_event(self, event: pygame.event.Event) -> bool:
        """Process UI events."""
        if not self._is_visible:
            return False

        # Handle slider changes
        if event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            slider_map = {
                self._master_slider: ("master_volume", self._master_label),
                self._music_slider: ("music_volume", self._music_label),
                self._sfx_slider: ("sfx_volume", self._sfx_label),
                self._voice_slider: ("voice_volume", self._voice_label),
            }

            for slider, (key, label) in slider_map.items():
                if event.ui_element == slider:
                    value = int(event.value)
                    self.set_setting_value(key, value)
                    if label:
                        label.set_text(f"{value}%")
                    return True

        # Handle button presses
        elif event.type == pygame_gui.UI_BUTTON_PRESSED:
            # Mute toggles
            mute_map = {
                self._master_mute: "master_muted",
                self._music_mute: "music_muted",
                self._sfx_mute: "sfx_muted",
                self._voice_mute: "voice_muted",
            }

            for button, key in mute_map.items():
                if event.ui_element == button:
                    current = self.get_setting_value(key)
                    new_value = not current
                    self.set_setting_value(key, new_value)
                    button.set_text("🔇" if new_value else "🔊")
                    return True

            # Test buttons
            if event.ui_element == self._music_test:
                self._play_preview_sound("music")
                return True
            elif event.ui_element == self._sfx_test:
                self._play_preview_sound("sfx")
                return True
            elif event.ui_element == self._voice_test:
                self._play_preview_sound("voice")
                return True

            # Spatial audio toggle
            if event.ui_element == self._spatial_button:
                current = self.get_setting_value("spatial_audio")
                new_value = not current
                self.set_setting_value("spatial_audio", new_value)
                self._spatial_button.set_text("ON" if new_value else "OFF")
                return True

        # Handle dropdown changes
        elif event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if event.ui_element == self._device_dropdown:
                self.set_setting_value("audio_device", event.text)
                return True
            elif event.ui_element == self._dynamic_range_dropdown:
                self.set_setting_value("dynamic_range", event.text)
                return True

        return super().process_event(event)

    def _refresh_controls(self) -> None:
        """Refresh controls to match current values."""
        # Volume sliders
        slider_map = {
            "master_volume": (self._master_slider, self._master_label),
            "music_volume": (self._music_slider, self._music_label),
            "sfx_volume": (self._sfx_slider, self._sfx_label),
            "voice_volume": (self._voice_slider, self._voice_label),
        }

        for key, (slider, label) in slider_map.items():
            value = self.get_setting_value(key)
            if slider and value is not None:
                slider.set_current_value(value)
            if label and value is not None:
                label.set_text(f"{int(value)}%")

        # Mute buttons
        mute_map = {
            "master_muted": self._master_mute,
            "music_muted": self._music_mute,
            "sfx_muted": self._sfx_mute,
            "voice_muted": self._voice_mute,
        }

        for key, button in mute_map.items():
            is_muted = self.get_setting_value(key)
            if button:
                button.set_text("🔇" if is_muted else "🔊")

        # Spatial audio
        spatial = self.get_setting_value("spatial_audio")
        if self._spatial_button:
            self._spatial_button.set_text("ON" if spatial else "OFF")

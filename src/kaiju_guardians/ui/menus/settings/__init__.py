"""
Settings Menu Module

Comprehensive settings system with categorized panels:
- Video: Resolution, fullscreen, VSync, quality presets
- Audio: Master/Music/SFX/Voice volumes, audio device selection
- Accessibility: Colorblind modes, text size, motion reduction, subtitles
- Controls: Keyboard/controller remapping, sensitivity adjustment
- Gameplay: Difficulty presets, co-op settings, tutorial toggles

Each setting persists across sessions with validation and backup.
"""

from kaiju_guardians.ui.menus.settings.accessibility_settings_panel import (
    AccessibilitySettingsPanel,
)
from kaiju_guardians.ui.menus.settings.audio_settings_panel import AudioSettingsPanel
from kaiju_guardians.ui.menus.settings.controls_settings_panel import (
    ControlsSettingsPanel,
)
from kaiju_guardians.ui.menus.settings.gameplay_settings_panel import (
    GameplaySettingsPanel,
)
from kaiju_guardians.ui.menus.settings.settings_menu_v2 import (
    SettingConfig,
    SettingsCategory,
    SettingsMenuV2,
    SettingsMenuV2Event,
    SettingType,
)
from kaiju_guardians.ui.menus.settings.video_settings_panel import VideoSettingsPanel

__all__ = [
    "SettingsMenuV2",
    "SettingsMenuV2Event",
    "SettingsCategory",
    "SettingType",
    "SettingConfig",
    "VideoSettingsPanel",
    "AudioSettingsPanel",
    "AccessibilitySettingsPanel",
    "ControlsSettingsPanel",
    "GameplaySettingsPanel",
]

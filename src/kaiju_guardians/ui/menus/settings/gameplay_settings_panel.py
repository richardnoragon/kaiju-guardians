"""
Gameplay Settings Panel

Game behavior and difficulty settings:
- Difficulty presets with custom mode
- Combat assistance options
- HUD customization
- Tutorial and hint settings
- Auto-save configuration
- Co-op game settings
- Language selection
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


class Difficulty(Enum):
    """Game difficulty presets."""

    STORY = "Story Mode"
    EASY = "Easy"
    NORMAL = "Normal"
    HARD = "Hard"
    NIGHTMARE = "Nightmare"
    CUSTOM = "Custom"


class HUDPreset(Enum):
    """HUD visibility presets."""

    FULL = "Full"
    MINIMAL = "Minimal"
    IMMERSIVE = "Immersive"
    CUSTOM = "Custom"


class AutoSaveFrequency(Enum):
    """Auto-save frequency options."""

    OFF = "Off"
    FREQUENT = "Frequent (2 min)"
    NORMAL = "Normal (5 min)"
    INFREQUENT = "Infrequent (10 min)"
    CHECKPOINTS = "Checkpoints Only"


class Language(Enum):
    """Supported languages."""

    ENGLISH = "English"
    SPANISH = "Español"
    FRENCH = "Français"
    GERMAN = "Deutsch"
    ITALIAN = "Italiano"
    PORTUGUESE = "Português"
    JAPANESE = "日本語"
    KOREAN = "한국어"
    CHINESE_SIMPLIFIED = "简体中文"
    CHINESE_TRADITIONAL = "繁體中文"


@dataclass
class DifficultySettings:
    """Individual difficulty parameters."""

    enemy_damage: float = 1.0  # Multiplier for enemy damage
    player_damage: float = 1.0  # Multiplier for player damage
    enemy_health: float = 1.0  # Multiplier for enemy health
    resource_drops: float = 1.0  # Multiplier for resource drops
    timing_windows: float = 1.0  # Multiplier for timing windows
    aim_assist: bool = False  # Enable aim assistance
    auto_heal: bool = False  # Auto-heal when out of combat


# Preset difficulty configurations
DIFFICULTY_PRESETS = {
    Difficulty.STORY.value: DifficultySettings(
        enemy_damage=0.5,
        player_damage=2.0,
        enemy_health=0.5,
        resource_drops=2.0,
        timing_windows=1.5,
        aim_assist=True,
        auto_heal=True,
    ),
    Difficulty.EASY.value: DifficultySettings(
        enemy_damage=0.75,
        player_damage=1.25,
        enemy_health=0.75,
        resource_drops=1.5,
        timing_windows=1.25,
        aim_assist=True,
        auto_heal=False,
    ),
    Difficulty.NORMAL.value: DifficultySettings(
        enemy_damage=1.0,
        player_damage=1.0,
        enemy_health=1.0,
        resource_drops=1.0,
        timing_windows=1.0,
        aim_assist=False,
        auto_heal=False,
    ),
    Difficulty.HARD.value: DifficultySettings(
        enemy_damage=1.5,
        player_damage=0.85,
        enemy_health=1.5,
        resource_drops=0.75,
        timing_windows=0.85,
        aim_assist=False,
        auto_heal=False,
    ),
    Difficulty.NIGHTMARE.value: DifficultySettings(
        enemy_damage=2.0,
        player_damage=0.75,
        enemy_health=2.0,
        resource_drops=0.5,
        timing_windows=0.7,
        aim_assist=False,
        auto_heal=False,
    ),
}


class GameplaySettingsPanel(BaseSettingsPanel):
    """
    Gameplay settings panel for game behavior configuration.

    Features:
    - Difficulty presets with custom fine-tuning
    - Combat assistance options
    - HUD visibility customization
    - Tutorial and hint controls
    - Auto-save configuration
    - Co-op network settings
    - Language selection
    """

    def __init__(
        self,
        rect: pygame.Rect,
        manager: pygame_gui.UIManager,
        container: Optional[UIPanel] = None,
        visible: bool = True,
    ):
        """Initialize gameplay settings panel."""
        # Difficulty controls
        self._difficulty_dropdown: Optional[UIDropDownMenu] = None
        self._enemy_damage_slider: Optional[UIHorizontalSlider] = None
        self._player_damage_slider: Optional[UIHorizontalSlider] = None
        self._aim_assist_button: Optional[UIButton] = None
        self._auto_heal_button: Optional[UIButton] = None

        # HUD controls
        self._hud_preset_dropdown: Optional[UIDropDownMenu] = None
        self._show_health_button: Optional[UIButton] = None
        self._show_minimap_button: Optional[UIButton] = None
        self._show_damage_numbers_button: Optional[UIButton] = None
        self._hud_opacity_slider: Optional[UIHorizontalSlider] = None

        # Tutorial controls
        self._tutorials_button: Optional[UIButton] = None
        self._hints_button: Optional[UIButton] = None
        self._tooltips_button: Optional[UIButton] = None

        # Save controls
        self._autosave_dropdown: Optional[UIDropDownMenu] = None
        self._confirm_overwrite_button: Optional[UIButton] = None

        # Co-op controls
        self._coop_enabled_button: Optional[UIButton] = None
        self._friendly_fire_button: Optional[UIButton] = None
        self._shared_lives_button: Optional[UIButton] = None

        # Language
        self._language_dropdown: Optional[UIDropDownMenu] = None

        # Labels
        self._enemy_damage_label: Optional[UILabel] = None
        self._player_damage_label: Optional[UILabel] = None
        self._hud_opacity_label: Optional[UILabel] = None

        super().__init__(rect, manager, container, visible)

    @property
    def category_name(self) -> str:
        return "Gameplay"

    @property
    def category_icon(self) -> str:
        return "joystick"

    def _register_settings(self) -> None:
        """Register all gameplay settings."""
        # Difficulty settings
        self.register_setting(
            SettingConfig(
                key="difficulty",
                label="Difficulty",
                setting_type=SettingType.DROPDOWN,
                default_value=Difficulty.NORMAL.value,
                description="Game difficulty preset",
                options=[d.value for d in Difficulty],
                accessibility_label="Difficulty selection",
            ),
            section="Difficulty",
        )

        self.register_setting(
            SettingConfig(
                key="enemy_damage_multiplier",
                label="Enemy Damage",
                setting_type=SettingType.SLIDER,
                default_value=100,
                min_value=25,
                max_value=200,
                step=25,
                description="Enemy damage multiplier",
                accessibility_label="Enemy damage slider",
            ),
            section="Difficulty",
        )

        self.register_setting(
            SettingConfig(
                key="player_damage_multiplier",
                label="Player Damage",
                setting_type=SettingType.SLIDER,
                default_value=100,
                min_value=25,
                max_value=200,
                step=25,
                description="Player damage multiplier",
                accessibility_label="Player damage slider",
            ),
            section="Difficulty",
        )

        self.register_setting(
            SettingConfig(
                key="aim_assist",
                label="Aim Assist",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Enable targeting assistance",
                accessibility_label="Aim assist toggle",
            ),
            section="Difficulty",
        )

        self.register_setting(
            SettingConfig(
                key="auto_heal",
                label="Auto Heal",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Regenerate health out of combat",
                accessibility_label="Auto heal toggle",
            ),
            section="Difficulty",
        )

        # HUD settings
        self.register_setting(
            SettingConfig(
                key="hud_preset",
                label="HUD Style",
                setting_type=SettingType.DROPDOWN,
                default_value=HUDPreset.FULL.value,
                description="HUD visibility preset",
                options=[h.value for h in HUDPreset],
                accessibility_label="HUD preset selection",
            ),
            section="HUD",
        )

        self.register_setting(
            SettingConfig(
                key="show_health_bar",
                label="Health Bar",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show health bar",
                accessibility_label="Health bar toggle",
            ),
            section="HUD",
        )

        self.register_setting(
            SettingConfig(
                key="show_minimap",
                label="Minimap",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show minimap",
                accessibility_label="Minimap toggle",
            ),
            section="HUD",
        )

        self.register_setting(
            SettingConfig(
                key="show_damage_numbers",
                label="Damage Numbers",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show floating damage numbers",
                accessibility_label="Damage numbers toggle",
            ),
            section="HUD",
        )

        self.register_setting(
            SettingConfig(
                key="hud_opacity",
                label="HUD Opacity",
                setting_type=SettingType.SLIDER,
                default_value=100,
                min_value=25,
                max_value=100,
                step=5,
                description="Overall HUD transparency",
                accessibility_label="HUD opacity slider",
            ),
            section="HUD",
        )

        # Tutorial settings
        self.register_setting(
            SettingConfig(
                key="tutorials_enabled",
                label="Tutorials",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show in-game tutorials",
                accessibility_label="Tutorials toggle",
            ),
            section="Tutorials",
        )

        self.register_setting(
            SettingConfig(
                key="hints_enabled",
                label="Gameplay Hints",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show contextual hints",
                accessibility_label="Hints toggle",
            ),
            section="Tutorials",
        )

        self.register_setting(
            SettingConfig(
                key="tooltips_enabled",
                label="Tooltips",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Show item and ability tooltips",
                accessibility_label="Tooltips toggle",
            ),
            section="Tutorials",
        )

        # Save settings
        self.register_setting(
            SettingConfig(
                key="autosave_frequency",
                label="Auto-Save",
                setting_type=SettingType.DROPDOWN,
                default_value=AutoSaveFrequency.NORMAL.value,
                description="How often to auto-save",
                options=[f.value for f in AutoSaveFrequency],
                accessibility_label="Auto-save frequency selection",
            ),
            section="Saves",
        )

        self.register_setting(
            SettingConfig(
                key="confirm_overwrite",
                label="Confirm Overwrite",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Ask before overwriting saves",
                accessibility_label="Confirm overwrite toggle",
            ),
            section="Saves",
        )

        # Co-op settings
        self.register_setting(
            SettingConfig(
                key="coop_enabled",
                label="Co-op Mode",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Enable local co-op",
                accessibility_label="Co-op mode toggle",
            ),
            section="Co-op",
        )

        self.register_setting(
            SettingConfig(
                key="friendly_fire",
                label="Friendly Fire",
                setting_type=SettingType.TOGGLE,
                default_value=False,
                description="Players can damage each other",
                accessibility_label="Friendly fire toggle",
            ),
            section="Co-op",
        )

        self.register_setting(
            SettingConfig(
                key="shared_lives",
                label="Shared Lives",
                setting_type=SettingType.TOGGLE,
                default_value=True,
                description="Share lives between players",
                accessibility_label="Shared lives toggle",
            ),
            section="Co-op",
        )

        # Language
        self.register_setting(
            SettingConfig(
                key="language",
                label="Language",
                setting_type=SettingType.DROPDOWN,
                default_value=Language.ENGLISH.value,
                description="Game language",
                options=[l.value for l in Language],
                requires_restart=True,
                accessibility_label="Language selection",
            ),
            section="Localization",
        )

    def _create_setting_controls(self) -> None:
        """Create UI controls for gameplay settings."""
        y_pos = self.PANEL_PADDING
        control_x = self.PANEL_PADDING + self.LABEL_WIDTH + 20

        # === Difficulty Section ===
        _, y_pos = self.create_section_header("Difficulty", y_pos)

        # Difficulty preset
        _, y_pos = self.create_setting_row(
            "difficulty", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        difficulty_options = [d.value for d in Difficulty]
        current_difficulty = (
            self.get_setting_value("difficulty") or Difficulty.NORMAL.value
        )

        self._difficulty_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=difficulty_options,
            starting_option=current_difficulty,
            manager=self.manager,
            container=self._panel,
        )
        self._elements["difficulty"] = self._difficulty_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Enemy damage slider
        _, y_pos = self.create_setting_row(
            "enemy_damage_multiplier", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        enemy_damage = self.get_setting_value("enemy_damage_multiplier") or 100
        self._enemy_damage_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=enemy_damage,
            value_range=(25, 200),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["enemy_damage_multiplier"] = self._enemy_damage_slider

        self._enemy_damage_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(enemy_damage)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Player damage slider
        _, y_pos = self.create_setting_row(
            "player_damage_multiplier", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        player_damage = self.get_setting_value("player_damage_multiplier") or 100
        self._player_damage_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=player_damage,
            value_range=(25, 200),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["player_damage_multiplier"] = self._player_damage_slider

        self._player_damage_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(player_damage)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # Aim assist toggle
        y_pos = self._create_toggle_row("aim_assist", y_pos, control_x)

        # Auto heal toggle
        y_pos = self._create_toggle_row("auto_heal", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === HUD Section ===
        _, y_pos = self.create_section_header("HUD", y_pos)

        # HUD preset
        _, y_pos = self.create_setting_row(
            "hud_preset", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        hud_options = [h.value for h in HUDPreset]
        current_hud = self.get_setting_value("hud_preset") or HUDPreset.FULL.value

        self._hud_preset_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=hud_options,
            starting_option=current_hud,
            manager=self.manager,
            container=self._panel,
        )
        self._elements["hud_preset"] = self._hud_preset_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        # HUD toggles
        y_pos = self._create_toggle_row("show_health_bar", y_pos, control_x)
        y_pos = self._create_toggle_row("show_minimap", y_pos, control_x)
        y_pos = self._create_toggle_row("show_damage_numbers", y_pos, control_x)

        # HUD opacity
        _, y_pos = self.create_setting_row(
            "hud_opacity", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        hud_opacity = self.get_setting_value("hud_opacity") or 100
        self._hud_opacity_slider = UIHorizontalSlider(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH - 60,
                self.SETTING_HEIGHT,
            ),
            start_value=hud_opacity,
            value_range=(25, 100),
            manager=self.manager,
            container=self._panel,
        )
        self._elements["hud_opacity"] = self._hud_opacity_slider

        self._hud_opacity_label = UILabel(
            relative_rect=pygame.Rect(
                control_x + self.CONTROL_WIDTH - 50,
                y_pos,
                50,
                self.SETTING_HEIGHT,
            ),
            text=f"{int(hud_opacity)}%",
            manager=self.manager,
            container=self._panel,
        )
        y_pos += self.SETTING_HEIGHT + self.SECTION_SPACING

        # === Tutorials Section ===
        _, y_pos = self.create_section_header("Tutorials & Hints", y_pos)

        y_pos = self._create_toggle_row("tutorials_enabled", y_pos, control_x)
        y_pos = self._create_toggle_row("hints_enabled", y_pos, control_x)
        y_pos = self._create_toggle_row("tooltips_enabled", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Saves Section ===
        _, y_pos = self.create_section_header("Saves", y_pos)

        # Auto-save frequency
        _, y_pos = self.create_setting_row(
            "autosave_frequency", y_pos, include_description=False
        )
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        autosave_options = [f.value for f in AutoSaveFrequency]
        current_autosave = (
            self.get_setting_value("autosave_frequency")
            or AutoSaveFrequency.NORMAL.value
        )

        self._autosave_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=autosave_options,
            starting_option=current_autosave,
            manager=self.manager,
            container=self._panel,
        )
        self._elements["autosave_frequency"] = self._autosave_dropdown
        y_pos += self.SETTING_HEIGHT + self.SETTING_SPACING

        y_pos = self._create_toggle_row("confirm_overwrite", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Co-op Section ===
        _, y_pos = self.create_section_header("Co-op", y_pos)

        y_pos = self._create_toggle_row("coop_enabled", y_pos, control_x)
        y_pos = self._create_toggle_row("friendly_fire", y_pos, control_x)
        y_pos = self._create_toggle_row("shared_lives", y_pos, control_x)

        y_pos += self.SECTION_SPACING - self.SETTING_SPACING

        # === Language Section ===
        _, y_pos = self.create_section_header("Localization", y_pos)

        _, y_pos = self.create_setting_row("language", y_pos, include_description=False)
        y_pos -= self.SETTING_HEIGHT + self.SETTING_SPACING

        language_options = [l.value for l in Language]
        current_language = self.get_setting_value("language") or Language.ENGLISH.value

        self._language_dropdown = UIDropDownMenu(
            relative_rect=pygame.Rect(
                control_x,
                y_pos,
                self.CONTROL_WIDTH,
                self.SETTING_HEIGHT,
            ),
            options_list=language_options,
            starting_option=current_language,
            manager=self.manager,
            container=self._panel,
        )
        self._elements["language"] = self._language_dropdown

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

        # Store references
        if key == "aim_assist":
            self._aim_assist_button = button
        elif key == "auto_heal":
            self._auto_heal_button = button
        elif key == "show_health_bar":
            self._show_health_button = button
        elif key == "show_minimap":
            self._show_minimap_button = button
        elif key == "show_damage_numbers":
            self._show_damage_numbers_button = button
        elif key == "tutorials_enabled":
            self._tutorials_button = button
        elif key == "hints_enabled":
            self._hints_button = button
        elif key == "tooltips_enabled":
            self._tooltips_button = button
        elif key == "confirm_overwrite":
            self._confirm_overwrite_button = button
        elif key == "coop_enabled":
            self._coop_enabled_button = button
        elif key == "friendly_fire":
            self._friendly_fire_button = button
        elif key == "shared_lives":
            self._shared_lives_button = button

        return y_pos + self.SETTING_HEIGHT + self.SETTING_SPACING

    def _apply_difficulty_preset(self, preset: str) -> None:
        """Apply difficulty preset values."""
        if preset not in DIFFICULTY_PRESETS:
            return

        settings = DIFFICULTY_PRESETS[preset]

        # Apply multipliers (convert to percentage)
        self.set_setting_value(
            "enemy_damage_multiplier", int(settings.enemy_damage * 100)
        )
        self.set_setting_value(
            "player_damage_multiplier", int(settings.player_damage * 100)
        )
        self.set_setting_value("aim_assist", settings.aim_assist)
        self.set_setting_value("auto_heal", settings.auto_heal)

        # Refresh controls
        self._refresh_difficulty_controls()

    def _refresh_difficulty_controls(self) -> None:
        """Refresh difficulty-related controls."""
        enemy_damage = self.get_setting_value("enemy_damage_multiplier")
        if self._enemy_damage_slider and enemy_damage:
            self._enemy_damage_slider.set_current_value(enemy_damage)
            self._enemy_damage_label.set_text(f"{int(enemy_damage)}%")

        player_damage = self.get_setting_value("player_damage_multiplier")
        if self._player_damage_slider and player_damage:
            self._player_damage_slider.set_current_value(player_damage)
            self._player_damage_label.set_text(f"{int(player_damage)}%")

        aim_assist = self.get_setting_value("aim_assist")
        if self._aim_assist_button:
            self._aim_assist_button.set_text("ON" if aim_assist else "OFF")

        auto_heal = self.get_setting_value("auto_heal")
        if self._auto_heal_button:
            self._auto_heal_button.set_text("ON" if auto_heal else "OFF")

    def _load_current_values(self) -> dict[str, Any]:
        """Load current gameplay settings."""
        return {
            "difficulty": Difficulty.NORMAL.value,
            "enemy_damage_multiplier": 100,
            "player_damage_multiplier": 100,
            "aim_assist": False,
            "auto_heal": False,
            "hud_preset": HUDPreset.FULL.value,
            "show_health_bar": True,
            "show_minimap": True,
            "show_damage_numbers": True,
            "hud_opacity": 100,
            "tutorials_enabled": True,
            "hints_enabled": True,
            "tooltips_enabled": True,
            "autosave_frequency": AutoSaveFrequency.NORMAL.value,
            "confirm_overwrite": True,
            "coop_enabled": False,
            "friendly_fire": False,
            "shared_lives": True,
            "language": Language.ENGLISH.value,
        }

    def _save_values(self, values: dict[str, Any]) -> bool:
        """Save gameplay settings."""
        try:
            logger.info(f"Saving gameplay settings: {values}")
            return True
        except Exception as e:
            logger.error(f"Failed to save gameplay settings: {e}")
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

                    # If difficulty-related, switch to Custom
                    if key in ["aim_assist", "auto_heal"]:
                        self.set_setting_value("difficulty", Difficulty.CUSTOM.value)

                    return True

        # Handle dropdown changes
        elif event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if event.ui_element == self._difficulty_dropdown:
                self.set_setting_value("difficulty", event.text)
                if event.text != Difficulty.CUSTOM.value:
                    self._apply_difficulty_preset(event.text)
                return True

            for key, element in self._elements.items():
                if isinstance(element, UIDropDownMenu) and event.ui_element == element:
                    self.set_setting_value(key, event.text)
                    return True

        # Handle slider changes
        elif event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            if event.ui_element == self._enemy_damage_slider:
                value = int(event.value)
                self.set_setting_value("enemy_damage_multiplier", value)
                self._enemy_damage_label.set_text(f"{value}%")
                # Switch to custom difficulty
                self.set_setting_value("difficulty", Difficulty.CUSTOM.value)
                return True
            elif event.ui_element == self._player_damage_slider:
                value = int(event.value)
                self.set_setting_value("player_damage_multiplier", value)
                self._player_damage_label.set_text(f"{value}%")
                self.set_setting_value("difficulty", Difficulty.CUSTOM.value)
                return True
            elif event.ui_element == self._hud_opacity_slider:
                value = int(event.value)
                self.set_setting_value("hud_opacity", value)
                self._hud_opacity_label.set_text(f"{value}%")
                return True

        return super().process_event(event)

    def _refresh_controls(self) -> None:
        """Refresh all controls to match current values."""
        self._refresh_difficulty_controls()

        # HUD opacity
        hud_opacity = self.get_setting_value("hud_opacity")
        if self._hud_opacity_slider and hud_opacity:
            self._hud_opacity_slider.set_current_value(hud_opacity)
            self._hud_opacity_label.set_text(f"{int(hud_opacity)}%")

        # Refresh all toggles
        toggle_keys = [
            "show_health_bar",
            "show_minimap",
            "show_damage_numbers",
            "tutorials_enabled",
            "hints_enabled",
            "tooltips_enabled",
            "confirm_overwrite",
            "coop_enabled",
            "friendly_fire",
            "shared_lives",
        ]

        for key in toggle_keys:
            value = self.get_setting_value(key)
            if key in self._elements:
                element = self._elements[key]
                if isinstance(element, UIButton):
                    element.set_text("ON" if value else "OFF")

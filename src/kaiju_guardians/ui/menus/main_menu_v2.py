"""
Main Menu v2 Implementation

Redesigned main menu with improved UX for beta testing readiness.
Features:
- Single-player / Co-op mode selection with visual preview
- Character selection preview panel
- Settings access (≤2 clicks)
- Visual feedback for all interactions
- WCAG 2.1 AA accessibility compliance
- Responsive layout across all supported resolutions

Target: 100% of testers successfully start game within 30 seconds
        Zero navigation confusion reports
"""

from __future__ import annotations

import importlib
import logging
import time
from dataclasses import dataclass, field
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
from kaiju_guardians.telemetry.ux.models import (
    MotionReductionLevel,
    TelemetryValidationError,
)
from kaiju_guardians.ui.core.animation_easing import (
    AnimationDuration,
    EasingType,
)
from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)
from kaiju_guardians.ui.themes.responsive_layouts import (
    GridLayout,
    MainMenuLayout,
    ResponsiveLayoutDecision,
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
UIImage = pygame_gui_elements.UIImage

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

# Style constants
MAIN_MENU_CLASS_ID = "@main_menu_v2"
MAIN_MENU_BUTTON_CLASS_ID = "@main_menu_v2_button"
MAIN_MENU_PRIMARY_BUTTON_CLASS_ID = "@main_menu_v2_primary_button"
MAIN_MENU_LABEL_CLASS_ID = "@main_menu_v2_label"
MAIN_MENU_TITLE_CLASS_ID = "@main_menu_v2_title"
MAIN_MENU_SUBTITLE_CLASS_ID = "@main_menu_v2_subtitle"
MAIN_MENU_MODE_PANEL_CLASS_ID = "@main_menu_v2_mode_panel"
MAIN_MENU_CHARACTER_PREVIEW_CLASS_ID = "@main_menu_v2_character_preview"

# Pygame constants
SRCALPHA = getattr(pygame, "SRCALPHA", 65536)
KEYDOWN = getattr(pygame, "KEYDOWN", 768)
K_ESCAPE = getattr(pygame, "K_ESCAPE", 27)
K_BACKSPACE = getattr(pygame, "K_BACKSPACE", 8)
K_TAB = getattr(pygame, "K_TAB", 9)
K_RETURN = getattr(pygame, "K_RETURN", 13)
K_UP = getattr(pygame, "K_UP", 273)
K_DOWN = getattr(pygame, "K_DOWN", 274)
K_LEFT = getattr(pygame, "K_LEFT", 276)
K_RIGHT = getattr(pygame, "K_RIGHT", 275)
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


class GameMode(Enum):
    """Game mode selection options."""

    STORY_SINGLE = auto()
    STORY_COOP = auto()
    ARCADE = auto()
    TUTORIAL = auto()


class MenuAction(Enum):
    """Supported navigation actions."""

    STORY = auto()
    STORY_COOP = auto()
    ARCADE = auto()
    SETTINGS = auto()
    TUTORIAL = auto()
    QUIT = auto()
    BACK = auto()
    CHARACTER_SELECT = auto()
    START_GAME = auto()


class MenuView(Enum):
    """Menu view states for navigation tracking."""

    ROOT = "root"
    MODE_SELECT = "mode_select"
    CHARACTER_SELECT = "character_select"
    SETTINGS = "settings"
    PLACEHOLDER = "placeholder"


@dataclass
class CharacterPreview:
    """Character preview data for selection screen."""

    character_id: str
    name: str
    description: str
    icon_path: Optional[Path] = None
    abilities: List[str] = field(default_factory=list)
    unlocked: bool = True


@dataclass(frozen=True)
class MainMenuV2Event:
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


@dataclass
class MainMenuV2Layout:
    """Computed layout for the v2 main menu."""

    decision: ResponsiveLayoutDecision
    title_rect: Tuple[int, int, int, int]
    subtitle_rect: Tuple[int, int, int, int]
    mode_panel_rect: Tuple[int, int, int, int]
    character_preview_rect: Tuple[int, int, int, int]
    action_panel_rect: Tuple[int, int, int, int]
    nav_hint_rect: Tuple[int, int, int, int]


class MainMenuV2(MotionReductionMixin):
    """
    Redesigned main menu for beta testing readiness.

    Features:
    - Clear mode selection (Single-Player Story, Co-op Story, Arcade)
    - Character selection preview with ability display
    - Quick settings access (2 clicks maximum)
    - Full keyboard/controller navigation
    - Responsive layout system
    - Telemetry integration for UX metrics
    - Motion reduction support (WCAG 2.3.3)
    """

    # Navigation configuration
    _NAVIGATION_TIMEOUT_MS = 30000  # 30 second target for game start
    _FOCUS_RING_COLOR = (240, 180, 40)
    _FOCUS_RING_WIDTH = 4

    # Animation durations (subject to motion reduction)
    # VIS-007: Using standardized durations from AnimationDuration
    _HOVER_TRANSITION_MS = AnimationDuration.HOVER_TRANSITION  # 150ms with ease-out
    _VIEW_TRANSITION_MS = AnimationDuration.VIEW_TRANSITION  # 300ms
    _FADE_DURATION_MS = AnimationDuration.STANDARD  # 200ms
    _HOVER_EASING = EasingType.EASE_OUT  # A01: Added easing for hover

    def __init__(
        self,
        resolution: Tuple[int, int],
        *,
        manager: Optional[UIManagerType] = None,
        background_image: Optional[Path | str] = None,
        telemetry: Optional[UXTelemetryCollector] = None,
        callbacks: Optional[Dict[MenuAction, MenuCallback]] = None,
        layout_manager: Optional[ResponsiveLayoutManager] = None,
        event_logger: Optional[Callable[[MainMenuV2Event], None]] = None,
    ) -> None:
        pygame.init()
        pygame.font.init()

        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self._resolution = resolution
        self._layout_manager = layout_manager or ResponsiveLayoutManager()
        self._manager = manager or pygame_gui.UIManager(resolution)
        self._preload_fonts()

        # Update timing
        self._active_update_interval = 1.0 / 60.0
        self._idle_update_interval = 1.0 / 20.0
        self._activity_boost_duration = 0.6
        self._activity_time_remaining = self._activity_boost_duration
        self._max_accumulated_time = 0.1
        self._pending_update_time = 0.0
        self._force_update = True

        # Render surfaces
        temp_surface = pygame.Surface(resolution)
        self._composited_surface = temp_surface.convert()
        self._ui_dirty = True

        # Telemetry and logging
        self._telemetry = telemetry
        self._event_logger = event_logger

        # Callbacks
        default_callbacks: Dict[MenuAction, MenuCallback] = {
            MenuAction.STORY: story_mode_loader,
            MenuAction.STORY_COOP: story_mode_loader,
            MenuAction.ARCADE: arcade_mode_loader,
            MenuAction.SETTINGS: open_settings_panel,
            MenuAction.TUTORIAL: tutorial_sequence_loader,
            MenuAction.QUIT: quit_to_desktop,
        }
        self._callbacks = dict(default_callbacks)
        if callbacks:
            self._callbacks.update(callbacks)

        # State tracking
        self._visible = True
        self._current_view = MenuView.ROOT
        self._selected_mode: Optional[GameMode] = None
        self._selected_character: Optional[str] = None
        self._selected_character_index: int = -1  # No character pre-selected
        self._events: List[MainMenuV2Event] = []
        self._last_action: Optional[MenuAction] = None
        self._session_start_time = time.time()

        # Focus management
        self._focused_button_index = 0
        self._focusable_elements: List[Any] = []

        # Character data
        self._characters = self._load_character_data()

        # Build UI
        self._background = self._build_background(background_image)
        self._layout = self._compute_layout()

        self._record_event(
            "layout_profile_selected",
            profile=self._layout.decision.profile,
            aspect_ratio=self._layout.decision.aspect_ratio,
            safe_area=list(self._layout.decision.safe_area),
            ui_scale=self._layout.decision.ui_scale,
        )

        # UI Panels
        self._root_panel: Optional[UIPanel] = None
        self._mode_select_panel: Optional[UIPanel] = None
        self._character_panel: Optional[UIPanel] = None
        self._settings_menu: Optional["SettingsMenu"] = None

        # Button references
        self._buttons: Dict[MenuAction, UIButtonType] = {}
        self._mode_buttons: Dict[GameMode, UIButtonType] = {}
        self._element_actions: Dict[Any, MenuAction] = {}

        self._build_ui()
        self._record_event("menu_initialized")
        self._prime_render_cache()

    # ------------------------------------------------------------------
    # Layout computation
    # ------------------------------------------------------------------

    def _compute_layout(self) -> MainMenuV2Layout:
        """Compute responsive layout for the v2 menu."""
        decision = self._layout_manager.resolve(self._resolution)
        safe_left, safe_top, safe_width, safe_height = decision.safe_area
        scale = decision.ui_scale

        # Title area - top 15%
        title_height = int(80 * scale)
        title_rect = (
            safe_left,
            safe_top + int(40 * scale),
            safe_width,
            title_height,
        )

        # Subtitle
        subtitle_rect = (
            safe_left,
            title_rect[1] + title_height + int(10 * scale),
            safe_width,
            int(30 * scale),
        )

        # Mode panel - left side, 45% width
        mode_panel_width = int(safe_width * 0.42)
        mode_panel_height = int(safe_height * 0.55)
        mode_panel_rect = (
            safe_left + int(40 * scale),
            subtitle_rect[1] + subtitle_rect[3] + int(30 * scale),
            mode_panel_width,
            mode_panel_height,
        )

        # Character preview - right side, 50% width
        preview_width = int(safe_width * 0.48)
        preview_height = mode_panel_height
        character_preview_rect = (
            safe_left + safe_width - preview_width - int(40 * scale),
            mode_panel_rect[1],
            preview_width,
            preview_height,
        )

        # Action panel - bottom area
        action_panel_height = int(80 * scale)
        action_panel_rect = (
            safe_left,
            safe_top + safe_height - action_panel_height - int(30 * scale),
            safe_width,
            action_panel_height,
        )

        # Navigation hints - very bottom
        nav_hint_rect = (
            safe_left,
            safe_top + safe_height - int(25 * scale),
            safe_width,
            int(20 * scale),
        )

        return MainMenuV2Layout(
            decision=decision,
            title_rect=title_rect,
            subtitle_rect=subtitle_rect,
            mode_panel_rect=mode_panel_rect,
            character_preview_rect=character_preview_rect,
            action_panel_rect=action_panel_rect,
            nav_hint_rect=nav_hint_rect,
        )

    # ------------------------------------------------------------------
    # UI Construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        """Construct all UI panels and elements."""
        self._root_panel = UIPanel(
            relative_rect=Rect(0, 0, *self._resolution),
            manager=self._manager,
            starting_height=0,
            object_id=ObjectID(
                class_id=MAIN_MENU_CLASS_ID,
                object_id="#root_panel",
            ),
        )

        self._build_title_section()
        self._build_mode_selection_panel()
        self._build_character_preview_panel()
        self._build_action_panel()
        self._build_navigation_hints()
        self._update_focusable_elements()

    def _build_title_section(self) -> None:
        """Build title and subtitle labels."""
        layout = self._layout

        self._title_label = UILabel(
            relative_rect=Rect(*layout.title_rect),
            text="KAIJU GUARDIANS",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_TITLE_CLASS_ID,
                object_id="#title",
            ),
        )

        self._subtitle_label = UILabel(
            relative_rect=Rect(*layout.subtitle_rect),
            text="Earth's Protectors",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_SUBTITLE_CLASS_ID,
                object_id="#subtitle",
            ),
        )

    def _build_mode_selection_panel(self) -> None:
        """Build the game mode selection panel."""
        layout = self._layout
        panel_rect = layout.mode_panel_rect
        scale = layout.decision.ui_scale

        self._mode_select_panel = UIPanel(
            relative_rect=Rect(*panel_rect),
            manager=self._manager,
            container=self._root_panel,
            starting_height=1,
            object_id=ObjectID(
                class_id=MAIN_MENU_MODE_PANEL_CLASS_ID,
                object_id="#mode_panel",
            ),
        )

        # Panel title
        UILabel(
            relative_rect=Rect(
                int(20 * scale),
                int(15 * scale),
                panel_rect[2] - int(40 * scale),
                int(35 * scale),
            ),
            text="SELECT GAME MODE",
            manager=self._manager,
            container=self._mode_select_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_LABEL_CLASS_ID,
                object_id="#mode_panel_title",
            ),
        )

        # Mode buttons
        button_width = panel_rect[2] - int(60 * scale)
        button_height = int(65 * scale)
        button_x = int(30 * scale)
        button_y = int(65 * scale)
        button_spacing = int(15 * scale)

        # VIS-011: Enhanced screen reader hints for mode selection buttons
        mode_configs = [
            (
                GameMode.STORY_SINGLE,
                "🎮 Story Mode",
                "Play the single-player campaign adventure with full story progression",
            ),
            (
                GameMode.STORY_COOP,
                "👥 Co-op Story",
                "Team up with a friend for cooperative story campaign gameplay",
            ),
            (
                GameMode.ARCADE,
                "⚡ Arcade Mode",
                "Quick action gameplay with score challenges and endless waves",
            ),
            (
                GameMode.TUTORIAL,
                "📖 Tutorial",
                "Learn the game basics including controls, combat, and abilities",
            ),
        ]

        for mode, label, description in mode_configs:
            button = UIButton(
                relative_rect=Rect(button_x, button_y, button_width, button_height),
                text=label,
                manager=self._manager,
                container=self._mode_select_panel,
                object_id=ObjectID(
                    class_id=MAIN_MENU_PRIMARY_BUTTON_CLASS_ID,
                    object_id=f"#mode_{mode.name.lower()}",
                ),
            )
            # Store tooltip/description for accessibility
            button.tool_tip_text = description

            self._mode_buttons[mode] = button
            action = self._mode_to_action(mode)
            self._element_actions[button] = action
            self._buttons[action] = button

            button_y += button_height + button_spacing

    def _build_character_preview_panel(self) -> None:
        """Build the character preview panel."""
        layout = self._layout
        panel_rect = layout.character_preview_rect
        scale = layout.decision.ui_scale

        self._character_panel = UIPanel(
            relative_rect=Rect(*panel_rect),
            manager=self._manager,
            container=self._root_panel,
            starting_height=1,
            object_id=ObjectID(
                class_id=MAIN_MENU_CHARACTER_PREVIEW_CLASS_ID,
                object_id="#character_panel",
            ),
        )

        # Panel title
        self._character_panel_title = UILabel(
            relative_rect=Rect(
                int(20 * scale),
                int(15 * scale),
                panel_rect[2] - int(40 * scale),
                int(35 * scale),
            ),
            text="FEATURED CHARACTERS",
            manager=self._manager,
            container=self._character_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_LABEL_CLASS_ID,
                object_id="#character_panel_title",
            ),
        )

        # Character preview description
        self._character_description = UITextBox(
            html_text=self._get_default_character_html(),
            relative_rect=Rect(
                int(20 * scale),
                int(60 * scale),
                panel_rect[2] - int(40 * scale),
                panel_rect[3] - int(80 * scale),
            ),
            manager=self._manager,
            container=self._character_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_CLASS_ID,
                object_id="#character_description",
            ),
        )

    def _build_action_panel(self) -> None:
        """Build the bottom action panel with settings and quit."""
        layout = self._layout
        panel_rect = layout.action_panel_rect
        scale = layout.decision.ui_scale

        button_width = int(180 * scale)
        button_height = int(50 * scale)
        button_spacing = int(20 * scale)

        # Settings button - left aligned
        settings_x = panel_rect[0] + int(40 * scale)
        settings_button = UIButton(
            relative_rect=Rect(
                settings_x,
                panel_rect[1] + (panel_rect[3] - button_height) // 2,
                button_width,
                button_height,
            ),
            text="⚙️ Settings",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_BUTTON_CLASS_ID,
                object_id="#settings_button",
            ),
        )
        # VIS-011: Add screen reader hint for settings button
        settings_button.tool_tip_text = "Open game settings to adjust video, audio, controls, and accessibility options"
        self._buttons[MenuAction.SETTINGS] = settings_button
        self._element_actions[settings_button] = MenuAction.SETTINGS

        # Quit button - right aligned
        quit_x = panel_rect[0] + panel_rect[2] - button_width - int(40 * scale)
        quit_button = UIButton(
            relative_rect=Rect(
                quit_x,
                panel_rect[1] + (panel_rect[3] - button_height) // 2,
                button_width,
                button_height,
            ),
            text="🚪 Quit",
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_BUTTON_CLASS_ID,
                object_id="#quit_button",
            ),
        )
        # VIS-011: Add screen reader hint for quit button
        quit_button.tool_tip_text = "Exit the game and return to desktop"
        self._buttons[MenuAction.QUIT] = quit_button
        self._element_actions[quit_button] = MenuAction.QUIT

    def _build_navigation_hints(self) -> None:
        """Build keyboard/controller navigation hints."""
        layout = self._layout
        scale = layout.decision.ui_scale

        hint_text = "↑↓ Navigate  |  ←→ Character  |  Enter Select  |  Esc Back  |  Tab Settings"

        self._nav_hint_label = UILabel(
            relative_rect=Rect(*layout.nav_hint_rect),
            text=hint_text,
            manager=self._manager,
            container=self._root_panel,
            object_id=ObjectID(
                class_id=MAIN_MENU_LABEL_CLASS_ID,
                object_id="#nav_hints",
            ),
        )

    def _update_focusable_elements(self) -> None:
        """Update the list of focusable elements for keyboard navigation."""
        self._focusable_elements = []

        # Add mode buttons in order
        for mode in [
            GameMode.STORY_SINGLE,
            GameMode.STORY_COOP,
            GameMode.ARCADE,
            GameMode.TUTORIAL,
        ]:
            if mode in self._mode_buttons:
                self._focusable_elements.append(self._mode_buttons[mode])

        # Add action buttons
        if MenuAction.SETTINGS in self._buttons:
            self._focusable_elements.append(self._buttons[MenuAction.SETTINGS])
        if MenuAction.QUIT in self._buttons:
            self._focusable_elements.append(self._buttons[MenuAction.QUIT])

    # ------------------------------------------------------------------
    # Character data
    # ------------------------------------------------------------------

    def _load_character_data(self) -> List[CharacterPreview]:
        """Load character preview data."""
        # Base path for character SVG icons
        base_icon_path = Path("assets/art/ui/icons/characters/svg")

        return [
            CharacterPreview(
                character_id="godzilla",
                name="Godzilla",
                description="The King of the Monsters. "
                "A powerful defender with devastating atomic breath.",
                icon_path=base_icon_path / "char_godzilla.svg",
                abilities=["Atomic Breath", "Nuclear Pulse", "Tail Swipe"],
                unlocked=True,
            ),
            CharacterPreview(
                character_id="kong",
                name="Kong",
                description="The mighty protector of Skull Island. "
                "A versatile brawler with incredible strength.",
                icon_path=base_icon_path / "char_kong.svg",
                abilities=["Primal Rage", "Boulder Throw", "Ground Pound"],
                unlocked=True,
            ),
            CharacterPreview(
                character_id="suko",
                name="Suko",
                description="A young and agile Titan. "
                "Fast and nimble with surprising power.",
                icon_path=base_icon_path
                / "char_rodan.svg",  # Using rodan.svg as Suko placeholder
                abilities=["Swift Strike", "Climbing Assault", "Pack Call"],
                unlocked=True,
            ),
        ]

    def _get_default_character_html(self) -> str:
        """Generate default character preview HTML."""
        chars = self._characters[:3]  # Show first 3 characters
        html = "<font size='4'><b>Choose Your Guardian!</b></font><br/><br/>"
        html += "<font size='3' color='#FFD700'>⬅️ Press ←→ to select a character ➡️</font><br/><br/>"

        for char in chars:
            status = "✓" if char.unlocked else "🔒"
            html += f"<b>{status} {char.name}</b><br/>"
            html += f"<font size='3'>{char.description[:80]}...</font><br/><br/>"

        html += "<br/><font size='3' color='#B8C4D0'>"
        html += "No character pre-selected - choose your hero!</font>"
        return html

    # ------------------------------------------------------------------
    # Background rendering
    # ------------------------------------------------------------------

    def _build_background(
        self,
        background_image: Optional[Path | str],
    ) -> PygameModule.Surface:
        """Build the menu background surface."""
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
                logger.warning("Failed to load main menu background: %s", exc)

        # Gradient fallback - use theme colors if available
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
            self._session_start_time = time.time()
        else:
            self._record_event("menu_hidden")
        if self._root_panel:
            self._root_panel.visible = value
        if not value:
            if self._settings_menu is not None:
                self._settings_menu.hide()

    @property
    def last_action(self) -> Optional[MenuAction]:
        return self._last_action

    @property
    def current_view(self) -> str:
        return self._current_view.value

    @property
    def selected_mode(self) -> Optional[GameMode]:
        return self._selected_mode

    @property
    def selected_character(self) -> Optional[str]:
        """Get the selected character ID, or None if no character selected."""
        return self._selected_character

    @property
    def selected_character_index(self) -> int:
        """Get the selected character index (-1 if none selected)."""
        return self._selected_character_index

    def show(self) -> None:
        self.visible = True

    def hide(self) -> None:
        self.visible = False

    def reset(self) -> None:
        """Reset menu to initial state."""
        self._last_action = None
        self._current_view = MenuView.ROOT
        self._selected_mode = None
        self._selected_character = None
        self._selected_character_index = -1  # No character pre-selected
        self._focused_button_index = 0
        if self._root_panel:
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
        if self._current_view == MenuView.SETTINGS and self._settings_menu is not None:
            self._settings_menu.update(delta_time)

    def render(self, surface: PygameModule.Surface) -> None:
        if not self._visible:
            return
        if self._current_view == MenuView.SETTINGS and self._settings_menu is not None:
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
            {"name": "noto_sans", "point_size": 14, "style": "bold", "antialiased": 1},
            {"name": "noto_sans", "point_size": 18, "style": "bold", "antialiased": 1},
            {"name": "noto_sans", "point_size": 24, "style": "bold", "antialiased": 1},
            {"name": "noto_sans", "point_size": 32, "style": "bold", "antialiased": 1},
        ]
        try:
            preload_fonts(font_requests)
        except FONT_PRELOAD_EXCEPTIONS:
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

        # Handle keyboard navigation
        if event.type == KEYDOWN:
            if event.key in {K_ESCAPE, K_BACKSPACE}:
                if self._handle_back_navigation():
                    return True
            elif event.key == K_TAB:
                # Quick settings access
                self._on_action_invoked(MenuAction.SETTINGS)
                return True
            elif event.key in {K_UP, K_DOWN}:
                self._handle_focus_navigation(event.key)
                return True
            elif event.key in {K_LEFT, K_RIGHT}:
                self._handle_character_selection(event.key)
                return True
            elif event.key == K_RETURN:
                self._activate_focused_element()
                return True

        # Handle settings menu events
        if self._current_view == MenuView.SETTINGS and self._settings_menu is not None:
            return self._settings_menu.handle_event(event)

        # Process pygame_gui events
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

    def _handle_focus_navigation(self, key: int) -> None:
        """Navigate focus between elements."""
        if not self._focusable_elements:
            return

        direction = -1 if key == K_UP else 1
        self._focused_button_index = (self._focused_button_index + direction) % len(
            self._focusable_elements
        )

        self._record_event(
            "focus_changed",
            index=self._focused_button_index,
            direction="up" if direction == -1 else "down",
        )

    def _handle_character_selection(self, key: int) -> None:
        """Handle character selection with left/right navigation."""
        if not self._characters:
            return

        # Determine direction (-1 for left, +1 for right)
        direction = -1 if key == K_LEFT else 1

        # If no character selected yet, start from first (right) or last (left)
        if self._selected_character_index < 0:
            if direction == 1:
                self._selected_character_index = 0
            else:
                self._selected_character_index = len(self._characters) - 1
        else:
            # Cycle through characters
            self._selected_character_index = (
                self._selected_character_index + direction
            ) % len(self._characters)

        # Update selected character
        selected_char = self._characters[self._selected_character_index]
        self._selected_character = selected_char.character_id

        # Update the character preview display
        self._update_character_preview(selected_char)

        self._record_event(
            "character_selected",
            character_id=selected_char.character_id,
            character_name=selected_char.name,
            index=self._selected_character_index,
            direction="left" if direction == -1 else "right",
        )

        self._flag_ui_refresh()

    def _update_character_preview(self, character: CharacterPreview) -> None:
        """Update the character preview panel with the selected character."""
        if (
            not hasattr(self, "_character_description")
            or self._character_description is None
        ):
            return

        # Build HTML for the selected character
        status = "✅ SELECTED" if character.unlocked else "🔒 LOCKED"
        abilities_html = (
            ", ".join(character.abilities[:3]) if character.abilities else "None"
        )

        html = f"<font size='5'><b>{character.name}</b></font><br/>"
        html += f"<font size='3' color='#90EE90'>{status}</font><br/><br/>"
        html += f"<font size='4'>{character.description}</font><br/><br/>"
        html += f"<font size='3'><b>Abilities:</b> {abilities_html}</font><br/><br/>"
        html += (
            f"<font size='3' color='#B8C4D0'>Use ←→ to select another character</font>"
        )

        self._character_description.set_text(html)

    def _activate_focused_element(self) -> None:
        """Activate the currently focused element."""
        if not self._focusable_elements:
            return

        focused = self._focusable_elements[self._focused_button_index]
        if focused in self._element_actions:
            action = self._element_actions[focused]
            self._on_action_invoked(action)

    def _handle_back_navigation(self) -> bool:
        """Handle back navigation."""
        settings_visible = (
            self._settings_menu is not None and self._settings_menu.visible
        )
        if self._current_view == MenuView.ROOT and not settings_visible:
            return False

        self._record_event("back_navigation", view=self._current_view.value)
        self._return_to_main()
        return True

    def _return_to_main(self) -> None:
        """Return to the main menu view."""
        if self._root_panel:
            self._root_panel.show()
        if self._settings_menu is not None:
            self._settings_menu.hide()
        self._current_view = MenuView.ROOT
        self._record_event("view_changed", view=self._current_view.value)

    # ------------------------------------------------------------------
    # Action handling
    # ------------------------------------------------------------------

    def _mode_to_action(self, mode: GameMode) -> MenuAction:
        """Convert game mode to menu action."""
        mode_action_map = {
            GameMode.STORY_SINGLE: MenuAction.STORY,
            GameMode.STORY_COOP: MenuAction.STORY_COOP,
            GameMode.ARCADE: MenuAction.ARCADE,
            GameMode.TUTORIAL: MenuAction.TUTORIAL,
        }
        return mode_action_map.get(mode, MenuAction.STORY)

    def _on_action_invoked(self, action: MenuAction) -> None:
        """Handle menu action invocation."""
        self._last_action = action
        source_view = self._current_view

        # Calculate time to action for UX metrics
        time_to_action = int((time.time() - self._session_start_time) * 1000)

        self._record_event(
            "button_pressed",
            action=action.name,
            view=self._current_view.value,
            time_to_action_ms=time_to_action,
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
                MenuAction.STORY_COOP,
                MenuAction.ARCADE,
                MenuAction.TUTORIAL,
            }:
                self._selected_mode = self._action_to_mode(action)
                self.hide()
        else:
            self._record_event("callback_unhandled", action=action.name)

        # Record telemetry
        self._record_transition_telemetry(
            action,
            source_view.value,
            handled,
            duration_ms,
        )

    def _action_to_mode(self, action: MenuAction) -> Optional[GameMode]:
        """Convert menu action to game mode."""
        action_mode_map = {
            MenuAction.STORY: GameMode.STORY_SINGLE,
            MenuAction.STORY_COOP: GameMode.STORY_COOP,
            MenuAction.ARCADE: GameMode.ARCADE,
            MenuAction.TUTORIAL: GameMode.TUTORIAL,
        }
        return action_mode_map.get(action)

    def _invoke_callback(self, action: MenuAction) -> bool:
        """Invoke the callback for an action."""
        callback = self._callbacks.get(action)
        if callback is None:
            return False
        try:
            result = callback()
        except Exception as exc:
            raise MenuCallbackError(str(exc)) from exc
        return True if result is None else bool(result)

    def _show_settings_overlay(self) -> None:
        """Show the settings menu overlay."""
        menu = get_settings_menu()
        if menu is None:
            self._record_event("settings_menu_missing")
            return
        self._settings_menu = menu
        self._settings_menu.show()
        if self._root_panel:
            self._root_panel.hide()
        self._current_view = MenuView.SETTINGS
        self._record_event("view_changed", view=self._current_view.value)

    def _record_transition_telemetry(
        self,
        action: MenuAction,
        source_view: str,
        handled: bool,
        duration_ms: int,
    ) -> None:
        """Record menu transition telemetry."""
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
                result_view=self._current_view.value,
                metadata=metadata or None,
            )
        except TelemetryValidationError as exc:
            logger.warning(
                "Failed to record menu transition telemetry: %s",
                exc,
            )

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    def register_callback(
        self,
        action: MenuAction,
        callback: MenuCallback,
    ) -> None:
        """Register a callback for a menu action."""
        self._callbacks[action] = callback

    def get_button(self, action: MenuAction) -> Optional[UIButtonType]:
        """Get button element for an action."""
        return self._buttons.get(action)

    def get_mode_button(self, mode: GameMode) -> Optional[UIButtonType]:
        """Get button element for a game mode."""
        return self._mode_buttons.get(mode)

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get event history for debugging."""
        return [event.to_dict() for event in self._events]

    def get_session_metrics(self) -> Dict[str, Any]:
        """Get session metrics for UX analysis."""
        return {
            "session_start_time": self._session_start_time,
            "current_view": self._current_view.value,
            "selected_mode": self._selected_mode.name if self._selected_mode else None,
            "event_count": len(self._events),
            "last_action": self._last_action.name if self._last_action else None,
            "motion_reduction_active": self._is_motion_reduced(),
        }

    # ------------------------------------------------------------------
    # Motion reduction helpers (WCAG 2.3.3)
    # ------------------------------------------------------------------

    def _get_view_transition_duration(self) -> int:
        """Get motion-reduced duration for view transitions."""
        return self._get_reduced_duration(
            self._VIEW_TRANSITION_MS,
            TransitionType.PAGE_TRANSITION,
        )

    def _get_hover_transition_duration(self) -> int:
        """Get motion-reduced duration for hover effects."""
        return self._get_reduced_duration(
            self._HOVER_TRANSITION_MS,
            TransitionType.HOVER,
        )

    def _handle_motion_level_change(
        self,
        previous: MotionReductionLevel,
        current: MotionReductionLevel,
    ) -> None:
        """Handle motion reduction level changes."""
        self._record_event(
            "motion_reduction_changed",
            previous=previous.value,
            current=current.value,
        )
        # Force UI refresh to apply new animation settings
        self._flag_ui_refresh()

    # ------------------------------------------------------------------
    # Event recording
    # ------------------------------------------------------------------

    def _record_event(self, name: str, **details: Any) -> None:
        """Record a menu event."""
        event = MainMenuV2Event(
            name=name,
            timestamp=time.time(),
            view=self._current_view.value,
            details=details,
        )
        self._events.append(event)
        if self._event_logger:
            self._event_logger(event)
        logger.debug("MainMenuV2 event %s: %s", name, details)


__all__ = [
    "MainMenuV2",
    "MainMenuV2Event",
    "MainMenuV2Layout",
    "MenuAction",
    "MenuView",
    "GameMode",
    "CharacterPreview",
    "MenuCallback",
    "MenuCallbackError",
]

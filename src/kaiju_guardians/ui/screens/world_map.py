"""
World Map Screen Implementation

Displays a navigable world map with regions and interactive doors for zone selection.
Integrates with the game's screen management system and receives character selection data.

Regions:
1. Sky Rift (y: 0-360) - Upper atmosphere, electric and chaotic
2. Surface World (y: 360-720) - Inhabited land and oceans
3. Hollow Earth (y: 720-1080) - Underground caverns
4. Kaiju Camp - Facility within the Surface World
"""

from __future__ import annotations

import logging
import random
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING, Any, Callable, Dict, List, Optional, Tuple

from kaiju_guardians.utils.pygame_compat import pygame

if TYPE_CHECKING:
    import pygame as PygameModule

logger = logging.getLogger(__name__)


# --- Constants ---
DEFAULT_SCREEN_WIDTH = 1920
DEFAULT_SCREEN_HEIGHT = 1080

# Colors (Godzilla / Kaiju Theme)
COLOR_SKY_BG = (20, 24, 82)  # Deep Night Blue
COLOR_SKY_RIFT = (100, 200, 255)  # Electric Cyan
COLOR_SURFACE_WATER = (20, 40, 60)  # Dark Ocean
COLOR_SURFACE_LAND = (34, 139, 34)  # Forest Green
COLOR_HOLLOW_BG = (48, 25, 52)  # Dark Purple/Red
COLOR_HOLLOW_ROCK = (80, 40, 40)  # Dried Lava
COLOR_CAMP = (169, 169, 169)  # Concrete Grey
COLOR_DOOR_DEFAULT = (255, 215, 0)  # Gold
COLOR_DOOR_HOVER = (255, 69, 0)  # Red-Orange (Atomic Breath color)
COLOR_DOOR_LOCKED = (100, 100, 100)  # Gray for locked doors
COLOR_TEXT = (255, 255, 255)
COLOR_BACK_BUTTON = (200, 80, 80)  # Red for back button
COLOR_BACK_HOVER = (255, 100, 100)  # Lighter red on hover


class WorldRegion(Enum):
    """World map regions."""

    SKY_RIFT = "sky_rift"
    SURFACE_WORLD = "surface_world"
    HOLLOW_EARTH = "hollow_earth"
    KAIJU_CAMP = "kaiju_camp"


class ZoneAction(Enum):
    """Actions that can be performed from the world map."""

    ENTER_ZONE = auto()
    BACK_TO_MENU = auto()
    OPEN_CAMP = auto()


@dataclass
class Door:
    """Interactive door/portal element on the world map."""

    rect: pygame.Rect
    region: WorldRegion
    label: str
    zone_id: str
    is_hovered: bool = False
    is_locked: bool = False
    unlock_requirement: Optional[str] = None

    def update(self, mouse_pos: Tuple[int, int]) -> None:
        """Update hover state based on mouse position."""
        self.is_hovered = self.rect.collidepoint(mouse_pos)

    def draw(
        self,
        surface: pygame.Surface,
        font: pygame.font.Font,
        scale: float = 1.0,
    ) -> None:
        """Draw the door with visual effects."""
        # Color logic
        if self.is_locked:
            color = COLOR_DOOR_LOCKED
            thickness = 2
        elif self.is_hovered:
            color = COLOR_DOOR_HOVER
            thickness = 5
        else:
            color = COLOR_DOOR_DEFAULT
            thickness = 3

        # Draw the "Door" (Portal) frame
        pygame.draw.rect(surface, color, self.rect, thickness, border_radius=10)

        # Draw a subtle fill to indicate it's interactable
        fill_surface = pygame.Surface(
            (self.rect.width, self.rect.height),
            pygame.SRCALPHA,
        )
        fill_alpha = 100 if self.is_hovered and not self.is_locked else 30
        fill_surface.fill((*color, fill_alpha))
        surface.blit(fill_surface, (self.rect.x, self.rect.y))

        # Draw Label
        display_label = f"🔒 {self.label}" if self.is_locked else self.label
        text_surf = font.render(display_label, True, color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def check_click(self, mouse_pos: Tuple[int, int]) -> bool:
        """Check if door was clicked."""
        return self.rect.collidepoint(mouse_pos) and not self.is_locked


@dataclass(frozen=True)
class WorldMapEvent:
    """Structured event for world map activity tracking."""

    name: str
    timestamp: float
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
        }
        payload.update(self.details)
        return payload


@dataclass
class CharacterData:
    """Character data passed from character selection."""

    character_id: str
    name: str
    abilities: List[str] = field(default_factory=list)
    level: int = 1
    unlocked_zones: List[str] = field(default_factory=list)


class WorldMapScreen:
    """
    World map screen for zone navigation.

    Displays an interactive world map after character selection, allowing
    players to choose their destination zone before entering gameplay.

    Features:
    - Three main regions (Sky Rift, Surface World, Hollow Earth)
    - Interactive door portals for zone selection
    - Character info display
    - Zone unlock progression
    - Keyboard and mouse navigation
    - Back to menu functionality
    """

    # Pygame constants
    SRCALPHA = getattr(pygame, "SRCALPHA", 65536)
    KEYDOWN = getattr(pygame, "KEYDOWN", 768)
    MOUSEBUTTONDOWN = getattr(pygame, "MOUSEBUTTONDOWN", 1025)
    K_ESCAPE = getattr(pygame, "K_ESCAPE", 27)
    K_UP = getattr(pygame, "K_UP", 273)
    K_DOWN = getattr(pygame, "K_DOWN", 274)
    K_LEFT = getattr(pygame, "K_LEFT", 276)
    K_RIGHT = getattr(pygame, "K_RIGHT", 275)
    K_RETURN = getattr(pygame, "K_RETURN", 13)
    K_BACKSPACE = getattr(pygame, "K_BACKSPACE", 8)

    def __init__(
        self,
        resolution: Tuple[int, int] = (DEFAULT_SCREEN_WIDTH, DEFAULT_SCREEN_HEIGHT),
        *,
        character_data: Optional[CharacterData] = None,
        on_zone_selected: Optional[Callable[[str, WorldRegion], None]] = None,
        on_back_to_menu: Optional[Callable[[], None]] = None,
        event_logger: Optional[Callable[[WorldMapEvent], None]] = None,
    ) -> None:
        """
        Initialize the world map screen.

        Args:
            resolution: Screen resolution (width, height)
            character_data: Selected character information
            on_zone_selected: Callback when a zone is selected
            on_back_to_menu: Callback for returning to menu
            event_logger: Optional event logging callback
        """
        pygame.init()
        pygame.font.init()

        self._resolution = resolution
        self._character_data = character_data
        self._on_zone_selected = on_zone_selected
        self._on_back_to_menu = on_back_to_menu
        self._event_logger = event_logger

        # State
        self._visible = False
        self._selected_door_index = 0
        self._events: List[WorldMapEvent] = []

        # UI elements
        self._doors: List[Door] = []
        self._back_button_rect: Optional[pygame.Rect] = None
        self._back_button_hovered = False

        # Fonts
        self._font_large: Optional[pygame.font.Font] = None
        self._font_header: Optional[pygame.font.Font] = None
        self._font_small: Optional[pygame.font.Font] = None

        # Random seed for procedural elements
        self._rift_lines: List[Tuple[Tuple[int, int], Tuple[int, int]]] = []
        self._stalactites: List[Tuple[int, int]] = []

        # Build UI
        self._initialize_fonts()
        self._create_doors()
        self._generate_procedural_elements()
        self._create_back_button()

        self._record_event("world_map_initialized", resolution=list(resolution))

        logger.info(
            "WorldMapScreen initialized: %dx%d, character=%s",
            resolution[0],
            resolution[1],
            character_data.character_id if character_data else "None",
        )

    def _initialize_fonts(self) -> None:
        """Initialize font objects."""
        try:
            self._font_large = pygame.font.Font(None, 24)
            self._font_header = pygame.font.Font(None, 40)
            self._font_small = pygame.font.Font(None, 20)
        except Exception as exc:
            logger.warning("Failed to load fonts: %s", exc)
            self._font_large = pygame.font.SysFont("Arial", 24)
            self._font_header = pygame.font.SysFont("Arial", 40)
            self._font_small = pygame.font.SysFont("Arial", 20)

    def _create_doors(self) -> None:
        """Create interactive door elements scaled to resolution."""
        width, height = self._resolution
        scale_x = width / DEFAULT_SCREEN_WIDTH
        scale_y = height / DEFAULT_SCREEN_HEIGHT

        # Get unlocked zones from character data
        unlocked = set()
        if self._character_data and self._character_data.unlocked_zones:
            unlocked = set(self._character_data.unlocked_zones)

        # Default unlocked zones for all characters
        default_unlocked = {"stratosphere", "city_alpha", "core_alpha", "containment"}
        unlocked.update(default_unlocked)

        door_configs = [
            # Sky Rift (2 Doors) - Top Region
            (
                100,
                50,
                200,
                100,
                WorldRegion.SKY_RIFT,
                "Portal: Stratosphere",
                "stratosphere",
            ),
            (1620, 50, 200, 100, WorldRegion.SKY_RIFT, "Portal: Vortex", "vortex"),
            # Surface World (3 Doors) - Middle Region
            (
                50,
                400,
                150,
                150,
                WorldRegion.SURFACE_WORLD,
                "Gate: City Alpha",
                "city_alpha",
            ),
            (
                1720,
                400,
                150,
                150,
                WorldRegion.SURFACE_WORLD,
                "Gate: Island Omega",
                "island_omega",
            ),
            (
                885,
                350,
                150,
                80,
                WorldRegion.SURFACE_WORLD,
                "Elevator: Up",
                "elevator_up",
            ),
            # Hollow Earth (3 Doors) - Bottom Region
            (
                50,
                850,
                150,
                150,
                WorldRegion.HOLLOW_EARTH,
                "Tunnel: Core Alpha",
                "core_alpha",
            ),
            (
                885,
                950,
                150,
                80,
                WorldRegion.HOLLOW_EARTH,
                "Elevator: Down",
                "elevator_down",
            ),
            (
                1720,
                850,
                150,
                150,
                WorldRegion.HOLLOW_EARTH,
                "Tunnel: Core Omega",
                "core_omega",
            ),
            # Kaiju Camp (1 Door) - Inside Surface World (Center)
            (
                910,
                500,
                100,
                80,
                WorldRegion.KAIJU_CAMP,
                "Entry: Containment",
                "containment",
            ),
        ]

        self._doors = []
        for x, y, w, h, region, label, zone_id in door_configs:
            scaled_rect = pygame.Rect(
                int(x * scale_x),
                int(y * scale_y),
                int(w * scale_x),
                int(h * scale_y),
            )
            is_locked = zone_id not in unlocked
            self._doors.append(
                Door(
                    rect=scaled_rect,
                    region=region,
                    label=label,
                    zone_id=zone_id,
                    is_locked=is_locked,
                )
            )

    def _create_back_button(self) -> None:
        """Create the back to menu button."""
        width, height = self._resolution
        scale_x = width / DEFAULT_SCREEN_WIDTH

        button_width = int(150 * scale_x)
        button_height = int(50 * scale_x)
        margin = int(20 * scale_x)

        self._back_button_rect = pygame.Rect(
            margin,
            height - button_height - margin,
            button_width,
            button_height,
        )

    def _generate_procedural_elements(self) -> None:
        """Generate random procedural art elements."""
        width, height = self._resolution
        scale_y = height / DEFAULT_SCREEN_HEIGHT

        # Generate rift lines for Sky Rift region
        self._rift_lines = []
        rift_height = int(360 * scale_y)
        for _ in range(20):
            start_x = random.randint(0, width)
            start_y = random.randint(0, rift_height)
            end_x = random.randint(0, width)
            end_y = random.randint(0, rift_height)
            self._rift_lines.append(((start_x, start_y), (end_x, end_y)))

        # Generate stalactites for Hollow Earth region
        self._stalactites = []
        hollow_start = int(720 * scale_y)
        for x in range(0, width, int(100 * (width / DEFAULT_SCREEN_WIDTH))):
            height_val = random.randint(50, 200)
            self._stalactites.append((x, height_val))

    # --- Properties ---

    @property
    def visible(self) -> bool:
        """Check if world map is visible."""
        return self._visible

    @visible.setter
    def visible(self, value: bool) -> None:
        """Set world map visibility."""
        self._visible = value
        if value:
            self._record_event("world_map_shown")
        else:
            self._record_event("world_map_hidden")

    @property
    def character_data(self) -> Optional[CharacterData]:
        """Get the current character data."""
        return self._character_data

    @character_data.setter
    def character_data(self, data: Optional[CharacterData]) -> None:
        """Set character data and update door locks."""
        self._character_data = data
        # Refresh door lock states
        self._create_doors()
        self._record_event(
            "character_data_updated",
            character_id=data.character_id if data else None,
        )

    @property
    def selected_door(self) -> Optional[Door]:
        """Get the currently selected door for keyboard navigation."""
        if 0 <= self._selected_door_index < len(self._doors):
            return self._doors[self._selected_door_index]
        return None

    # --- Lifecycle ---

    def show(self) -> None:
        """Show the world map screen."""
        self.visible = True

    def hide(self) -> None:
        """Hide the world map screen."""
        self.visible = False

    def reset(self) -> None:
        """Reset world map to initial state."""
        self._selected_door_index = 0
        self._record_event("world_map_reset")

    # --- Update and Render ---

    def update(self, delta_time: float) -> None:
        """Update world map state."""
        if not self._visible:
            return

        # Update door hover states
        mouse_pos = pygame.mouse.get_pos()
        for door in self._doors:
            door.update(mouse_pos)

        # Update back button hover
        if self._back_button_rect:
            self._back_button_hovered = self._back_button_rect.collidepoint(mouse_pos)

    def render(self, surface: pygame.Surface) -> None:
        """Render the world map to the given surface."""
        if not self._visible:
            return

        width, height = self._resolution
        scale_y = height / DEFAULT_SCREEN_HEIGHT

        # Draw regions (background art)
        self._draw_sky_rift(surface, int(360 * scale_y))
        self._draw_surface_world(surface, int(360 * scale_y), int(720 * scale_y))
        self._draw_hollow_earth(surface, int(720 * scale_y))
        self._draw_kaiju_camp(surface)

        # Draw region labels
        self._draw_region_labels(surface, scale_y)

        # Draw character info panel
        self._draw_character_panel(surface)

        # Draw doors
        for door in self._doors:
            if self._font_large:
                door.draw(surface, self._font_large)

        # Draw back button
        self._draw_back_button(surface)

        # Draw navigation hints
        self._draw_navigation_hints(surface)

    def _draw_sky_rift(self, surface: pygame.Surface, rift_height: int) -> None:
        """Draw the Sky Rift region."""
        width = self._resolution[0]

        # Fill background
        pygame.draw.rect(surface, COLOR_SKY_BG, (0, 0, width, rift_height))

        # Draw "Rift" lines
        for start, end in self._rift_lines:
            pygame.draw.line(surface, COLOR_SKY_RIFT, start, end, 2)

    def _draw_surface_world(
        self,
        surface: pygame.Surface,
        start_y: int,
        end_y: int,
    ) -> None:
        """Draw the Surface World region."""
        width = self._resolution[0]
        height = end_y - start_y
        scale_x = width / DEFAULT_SCREEN_WIDTH
        scale_y = self._resolution[1] / DEFAULT_SCREEN_HEIGHT

        # Fill water
        pygame.draw.rect(surface, COLOR_SURFACE_WATER, (0, start_y, width, height))

        # Draw procedural landmasses
        points1 = [
            (0, int(500 * scale_y)),
            (int(300 * scale_x), int(400 * scale_y)),
            (int(600 * scale_x), int(450 * scale_y)),
            (int(500 * scale_x), int(600 * scale_y)),
            (int(200 * scale_x), end_y),
        ]
        pygame.draw.polygon(surface, COLOR_SURFACE_LAND, points1)

        points2 = [
            (width, int(400 * scale_y)),
            (int(1500 * scale_x), int(350 * scale_y)),
            (int(1300 * scale_x), int(600 * scale_y)),
            (width, int(600 * scale_y)),
        ]
        pygame.draw.polygon(surface, COLOR_SURFACE_LAND, points2)

    def _draw_hollow_earth(self, surface: pygame.Surface, start_y: int) -> None:
        """Draw the Hollow Earth region."""
        width, height = self._resolution
        region_height = height - start_y
        scale_x = width / DEFAULT_SCREEN_WIDTH

        # Fill background
        pygame.draw.rect(surface, COLOR_HOLLOW_BG, (0, start_y, width, region_height))

        # Draw stalactites/magma veins
        for x, stalactite_height in self._stalactites:
            points = [
                (x, start_y),
                (x + int(50 * scale_x), start_y + stalactite_height),
                (x + int(100 * scale_x), start_y),
            ]
            pygame.draw.polygon(surface, COLOR_HOLLOW_ROCK, points)

    def _draw_kaiju_camp(self, surface: pygame.Surface) -> None:
        """Draw the Kaiju Camp facility."""
        width, height = self._resolution
        scale_x = width / DEFAULT_SCREEN_WIDTH
        scale_y = height / DEFAULT_SCREEN_HEIGHT

        center_x = int(960 * scale_x)
        center_y = int(540 * scale_y)
        radius = int(120 * min(scale_x, scale_y))

        # Base structure
        pygame.draw.circle(surface, COLOR_CAMP, (center_x, center_y), radius)
        pygame.draw.circle(
            surface,
            (50, 50, 50),
            (center_x, center_y),
            radius - 10,
            5,
        )

        # "Warning" stripes
        offset = int(50 * min(scale_x, scale_y))
        pygame.draw.line(
            surface,
            (0, 0, 0),
            (center_x - offset, center_y - offset),
            (center_x + offset, center_y + offset),
            5,
        )

    def _draw_region_labels(self, surface: pygame.Surface, scale_y: float) -> None:
        """Draw region name labels."""
        if not self._font_header:
            return

        labels = [
            ("SKY RIFT", (150, 200, 255), (20, 20)),
            ("SURFACE WORLD", (100, 255, 100), (20, int(380 * scale_y))),
            ("HOLLOW EARTH", (255, 100, 100), (20, int(740 * scale_y))),
        ]

        for text, color, pos in labels:
            text_surf = self._font_header.render(text, True, color)
            surface.blit(text_surf, pos)

        # Kaiju Camp label (smaller)
        if self._font_large:
            scale_x = self._resolution[0] / DEFAULT_SCREEN_WIDTH
            camp_text = self._font_large.render("KAIJU CAMP", True, (200, 200, 200))
            surface.blit(
                camp_text,
                (int(880 * scale_x), int(640 * scale_y)),
            )

    def _draw_character_panel(self, surface: pygame.Surface) -> None:
        """Draw character info panel in the top-right corner."""
        if not self._character_data or not self._font_large:
            return

        width, height = self._resolution
        scale = min(width / DEFAULT_SCREEN_WIDTH, height / DEFAULT_SCREEN_HEIGHT)

        panel_width = int(280 * scale)
        panel_height = int(150 * scale)
        panel_x = width - panel_width - int(20 * scale)
        panel_y = int(20 * scale)

        # Panel background
        panel_surface = pygame.Surface((panel_width, panel_height), self.SRCALPHA)
        panel_surface.fill((0, 0, 0, 180))
        surface.blit(panel_surface, (panel_x, panel_y))

        # Border
        pygame.draw.rect(
            surface,
            COLOR_DOOR_DEFAULT,
            (panel_x, panel_y, panel_width, panel_height),
            2,
            border_radius=5,
        )

        # Character name
        name_text = self._font_header.render(
            self._character_data.name,
            True,
            COLOR_DOOR_DEFAULT,
        )
        surface.blit(name_text, (panel_x + int(10 * scale), panel_y + int(10 * scale)))

        # Level
        level_text = self._font_large.render(
            f"Level: {self._character_data.level}",
            True,
            COLOR_TEXT,
        )
        surface.blit(level_text, (panel_x + int(10 * scale), panel_y + int(55 * scale)))

        # Abilities (first 2)
        abilities = self._character_data.abilities[:2]
        if abilities:
            abilities_str = ", ".join(abilities)
            abilities_text = self._font_small.render(
                f"Abilities: {abilities_str}",
                True,
                (180, 180, 180),
            )
            surface.blit(
                abilities_text,
                (panel_x + int(10 * scale), panel_y + int(85 * scale)),
            )

    def _draw_back_button(self, surface: pygame.Surface) -> None:
        """Draw the back to menu button."""
        if not self._back_button_rect or not self._font_large:
            return

        color = COLOR_BACK_HOVER if self._back_button_hovered else COLOR_BACK_BUTTON

        # Button background
        pygame.draw.rect(surface, color, self._back_button_rect, border_radius=5)
        pygame.draw.rect(
            surface,
            COLOR_TEXT,
            self._back_button_rect,
            2,
            border_radius=5,
        )

        # Button text
        text = self._font_large.render("← Back", True, COLOR_TEXT)
        text_rect = text.get_rect(center=self._back_button_rect.center)
        surface.blit(text, text_rect)

    def _draw_navigation_hints(self, surface: pygame.Surface) -> None:
        """Draw keyboard navigation hints."""
        if not self._font_small:
            return

        width, height = self._resolution
        scale = min(width / DEFAULT_SCREEN_WIDTH, height / DEFAULT_SCREEN_HEIGHT)

        hint_text = "Arrow Keys: Navigate  |  Enter: Select Zone  |  Esc: Back to Menu"
        hint_surf = self._font_small.render(hint_text, True, (150, 150, 150))
        hint_rect = hint_surf.get_rect(
            center=(width // 2, height - int(15 * scale)),
        )
        surface.blit(hint_surf, hint_rect)

    # --- Event Handling ---

    def handle_event(self, event: pygame.event.Event) -> bool:
        """
        Handle pygame events.

        Args:
            event: Pygame event to handle

        Returns:
            True if event was consumed
        """
        if not self._visible:
            return False

        # Keyboard navigation
        if event.type == self.KEYDOWN:
            if event.key in (self.K_ESCAPE, self.K_BACKSPACE):
                self._handle_back()
                return True
            elif event.key in (self.K_UP, self.K_LEFT):
                self._navigate_doors(-1)
                return True
            elif event.key in (self.K_DOWN, self.K_RIGHT):
                self._navigate_doors(1)
                return True
            elif event.key == self.K_RETURN:
                self._activate_selected_door()
                return True

        # Mouse clicks
        elif event.type == self.MOUSEBUTTONDOWN:
            if event.button == 1:  # Left click
                mouse_pos = event.pos

                # Check back button
                if self._back_button_rect and self._back_button_rect.collidepoint(
                    mouse_pos
                ):
                    self._handle_back()
                    return True

                # Check doors
                for door in self._doors:
                    if door.check_click(mouse_pos):
                        self._on_door_selected(door)
                        return True

        return False

    def _navigate_doors(self, direction: int) -> None:
        """Navigate between doors with keyboard."""
        if not self._doors:
            return

        # Filter to only unlocked doors
        unlocked_indices = [
            i for i, door in enumerate(self._doors) if not door.is_locked
        ]

        if not unlocked_indices:
            return

        # Find current position in unlocked list
        try:
            current_pos = unlocked_indices.index(self._selected_door_index)
        except ValueError:
            current_pos = 0

        # Move to next/prev unlocked door
        new_pos = (current_pos + direction) % len(unlocked_indices)
        self._selected_door_index = unlocked_indices[new_pos]

        self._record_event(
            "door_navigation",
            door_index=self._selected_door_index,
            door_label=self._doors[self._selected_door_index].label,
        )

    def _navigate_up(self) -> None:
        """Navigate to previous door (for input handler callback)."""
        self._navigate_doors(-1)

    def _navigate_down(self) -> None:
        """Navigate to next door (for input handler callback)."""
        self._navigate_doors(1)

    def _activate_selected_door(self) -> None:
        """Activate the currently selected door."""
        door = self.selected_door
        if door and not door.is_locked:
            self._on_door_selected(door)

    def _on_door_selected(self, door: Door) -> None:
        """Handle door selection."""
        self._record_event(
            "door_selected",
            zone_id=door.zone_id,
            region=door.region.value,
            label=door.label,
        )

        logger.info(
            "Zone selected: %s in region %s",
            door.zone_id,
            door.region.value,
        )

        if self._on_zone_selected:
            self._on_zone_selected(door.zone_id, door.region)

    def _handle_back(self) -> None:
        """Handle back to menu action."""
        self._record_event("back_to_menu_requested")
        logger.info("Back to menu requested from world map")

        if self._on_back_to_menu:
            self._on_back_to_menu()

    # --- Public Methods ---

    def set_character(
        self,
        character_id: str,
        name: str,
        abilities: Optional[List[str]] = None,
        level: int = 1,
        unlocked_zones: Optional[List[str]] = None,
    ) -> None:
        """
        Set the character data for the world map.

        Args:
            character_id: Character identifier
            name: Display name
            abilities: List of ability names
            level: Character level
            unlocked_zones: List of unlocked zone IDs
        """
        self.character_data = CharacterData(
            character_id=character_id,
            name=name,
            abilities=abilities or [],
            level=level,
            unlocked_zones=unlocked_zones or [],
        )

    def unlock_zone(self, zone_id: str) -> bool:
        """
        Unlock a zone for navigation.

        Args:
            zone_id: Zone identifier to unlock

        Returns:
            True if zone was found and unlocked
        """
        for door in self._doors:
            if door.zone_id == zone_id:
                door.is_locked = False
                self._record_event("zone_unlocked", zone_id=zone_id)
                return True
        return False

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get the event history for diagnostics."""
        return [event.to_dict() for event in self._events]

    # --- Event Recording ---

    def _record_event(self, name: str, **details: Any) -> None:
        """Record a world map event."""
        event = WorldMapEvent(
            name=name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)

        if self._event_logger:
            self._event_logger(event)

        logger.debug("WorldMapScreen event %s: %s", name, details)


__all__ = [
    "WorldMapScreen",
    "WorldRegion",
    "ZoneAction",
    "CharacterData",
    "Door",
    "WorldMapEvent",
]

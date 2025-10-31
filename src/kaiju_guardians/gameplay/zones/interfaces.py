"""
Interfaces for the zone system in Kaiju Guardians.

Defines core abstractions for zones, zone elements, and zone management.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

import pygame


class ZoneState(Enum):
    """State of a zone in its lifecycle."""

    UNLOADED = auto()  # Not loaded in memory
    LOADING = auto()  # Currently loading assets
    LOADED = auto()  # Loaded but not active
    ACTIVE = auto()  # Currently active and being played
    PAUSED = auto()  # Active but paused
    UNLOADING = auto()  # Being unloaded
    ERROR = auto()  # Error state


class ElementType(Enum):
    """Types of zone elements."""

    SPAWN_POINT = auto()  # Player/NPC spawn location
    COLLECTIBLE = auto()  # Items to collect
    INTERACTIVE = auto()  # Objects players can interact with
    NAVIGATION = auto()  # Navigation waypoints/nodes
    TRIGGER = auto()  # Area triggers for events
    BOUNDARY = auto()  # Zone boundaries
    OBSTACLE = auto()  # Collision objects
    DECORATION = auto()  # Visual-only elements


class ZoneTransitionType(Enum):
    """Types of zone transitions."""

    INSTANT = auto()  # Immediate transition
    FADE = auto()  # Fade to black transition
    SLIDE = auto()  # Sliding camera transition
    PORTAL = auto()  # Portal animation
    CUSTOM = auto()  # Custom transition logic


@dataclass
class ZoneMetadata:
    """Metadata about a zone."""

    zone_id: str
    name: str
    description: str
    difficulty: int  # 1-10 scale
    recommended_level: int
    estimated_time_minutes: int
    required_abilities: List[str]
    unlocked_by: Optional[str]  # Zone ID that unlocks this
    tags: Set[str]  # e.g., "puzzle", "combat", "exploration"


@dataclass
class ZoneBounds:
    """Defines the boundaries of a zone."""

    min_x: float
    min_y: float
    max_x: float
    max_y: float
    width: float
    height: float


@dataclass
class CollisionData:
    """Collision information for zone elements."""

    rect: pygame.Rect
    is_solid: bool
    collision_layer: int  # Bitmask for layer-based collision
    damage_on_touch: float
    bounce_factor: float  # 0.0 = no bounce, 1.0 = full bounce


class IZoneElement(ABC):
    """
    Interface for elements within a zone.

    Zone elements are objects in the game world like spawn points,
    collectibles, interactive objects, etc.
    """

    @abstractmethod
    def get_element_id(self) -> str:
        """Get the unique identifier for this element."""
        pass

    @abstractmethod
    def get_element_type(self) -> ElementType:
        """Get the type of this element."""
        pass

    @abstractmethod
    def get_position(self) -> Tuple[float, float]:
        """Get the (x, y) position of this element."""
        pass

    @abstractmethod
    def set_position(self, x: float, y: float) -> None:
        """Set the position of this element."""
        pass

    @abstractmethod
    def is_active(self) -> bool:
        """Check if this element is currently active."""
        pass

    @abstractmethod
    def set_active(self, active: bool) -> None:
        """Set the active state of this element."""
        pass

    @abstractmethod
    def get_collision_data(self) -> Optional[CollisionData]:
        """Get collision data for this element, if any."""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update element state (called every frame)."""
        pass

    @abstractmethod
    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """
        Render the element to the given surface.

        Args:
            surface: The pygame surface to render to
            camera_offset: (x, y) camera offset for world space
        """
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Serialize element to dictionary for saving."""
        pass

    @abstractmethod
    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load element state from dictionary."""
        pass


class IZone(ABC):
    """
    Interface for game zones.

    Zones represent distinct areas in the game world with their own
    elements, puzzles, enemies, and navigation.
    """

    @abstractmethod
    def get_zone_id(self) -> str:
        """Get the unique identifier for this zone."""
        pass

    @abstractmethod
    def get_metadata(self) -> ZoneMetadata:
        """Get metadata about this zone."""
        pass

    @abstractmethod
    def get_state(self) -> ZoneState:
        """Get the current state of this zone."""
        pass

    @abstractmethod
    def get_bounds(self) -> ZoneBounds:
        """Get the boundaries of this zone."""
        pass

    @abstractmethod
    async def load(self) -> bool:
        """
        Load zone assets and initialize elements.

        Returns:
            True if load successful, False otherwise
        """
        pass

    @abstractmethod
    async def unload(self) -> bool:
        """
        Unload zone assets and cleanup resources.

        Returns:
            True if unload successful, False otherwise
        """
        pass

    @abstractmethod
    def activate(self) -> None:
        """Activate the zone (make it the current active zone)."""
        pass

    @abstractmethod
    def deactivate(self) -> None:
        """Deactivate the zone."""
        pass

    @abstractmethod
    def pause(self) -> None:
        """Pause zone activity."""
        pass

    @abstractmethod
    def resume(self) -> None:
        """Resume zone activity from pause."""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """
        Update zone state and all elements.

        Args:
            delta_time: Time elapsed since last update (seconds)
        """
        pass

    @abstractmethod
    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """
        Render the zone and all visible elements.

        Args:
            surface: The pygame surface to render to
            camera_offset: (x, y) camera offset for world space
        """
        pass

    @abstractmethod
    def add_element(self, element: IZoneElement) -> bool:
        """
        Add an element to this zone.

        Returns:
            True if added successfully, False if element already exists
        """
        pass

    @abstractmethod
    def remove_element(self, element_id: str) -> bool:
        """
        Remove an element from this zone.

        Returns:
            True if removed, False if element not found
        """
        pass

    @abstractmethod
    def get_element(self, element_id: str) -> Optional[IZoneElement]:
        """Get an element by its ID."""
        pass

    @abstractmethod
    def get_elements_by_type(self, element_type: ElementType) -> List[IZoneElement]:
        """Get all elements of a specific type."""
        pass

    @abstractmethod
    def get_elements_in_area(
        self, x: float, y: float, width: float, height: float
    ) -> List[IZoneElement]:
        """Get all elements within a rectangular area."""
        pass

    @abstractmethod
    def check_collision(
        self, x: float, y: float, width: float, height: float
    ) -> List[IZoneElement]:
        """
        Check for collisions with zone elements.

        Returns:
            List of elements that collide with the given rectangle
        """
        pass

    @abstractmethod
    def get_spawn_point(self, spawn_id: Optional[str] = None) -> Tuple[float, float]:
        """
        Get a spawn point position.

        Args:
            spawn_id: Specific spawn point ID, or None for default

        Returns:
            (x, y) position for spawning
        """
        pass

    @abstractmethod
    def get_progress(self) -> Dict[str, Any]:
        """
        Get player progress in this zone.

        Returns:
            Dictionary with progress data (puzzles solved, collectibles, etc.)
        """
        pass

    @abstractmethod
    def set_progress(self, progress: Dict[str, Any]) -> None:
        """Set player progress in this zone."""
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Serialize zone state to dictionary."""
        pass

    @abstractmethod
    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load zone state from dictionary."""
        pass


class IZoneManager(ABC):
    """
    Interface for managing multiple zones.

    Handles zone loading/unloading, transitions, and the currently active zone.
    """

    @abstractmethod
    def register_zone(self, zone: IZone) -> bool:
        """
        Register a zone with the manager.

        Returns:
            True if registered successfully, False if zone already exists
        """
        pass

    @abstractmethod
    def unregister_zone(self, zone_id: str) -> bool:
        """
        Unregister a zone from the manager.

        Returns:
            True if unregistered, False if zone not found
        """
        pass

    @abstractmethod
    def get_zone(self, zone_id: str) -> Optional[IZone]:
        """Get a zone by its ID."""
        pass

    @abstractmethod
    def get_current_zone(self) -> Optional[IZone]:
        """Get the currently active zone."""
        pass

    @abstractmethod
    async def load_zone(self, zone_id: str) -> bool:
        """
        Load a zone's assets.

        Returns:
            True if load successful, False otherwise
        """
        pass

    @abstractmethod
    async def unload_zone(self, zone_id: str) -> bool:
        """
        Unload a zone's assets.

        Returns:
            True if unload successful, False otherwise
        """
        pass

    @abstractmethod
    async def transition_to_zone(
        self,
        zone_id: str,
        spawn_id: Optional[str] = None,
        transition_type: ZoneTransitionType = ZoneTransitionType.FADE,
        transition_duration: float = 1.0,
    ) -> bool:
        """
        Transition to a different zone.

        Args:
            zone_id: ID of zone to transition to
            spawn_id: Spawn point to use, or None for default
            transition_type: Type of transition animation
            transition_duration: Duration of transition in seconds

        Returns:
            True if transition successful, False otherwise
        """
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update the current zone and handle transitions."""
        pass

    @abstractmethod
    def render(self, surface: pygame.Surface) -> None:
        """Render the current zone."""
        pass

    @abstractmethod
    def get_all_zones(self) -> List[IZone]:
        """Get list of all registered zones."""
        pass

    @abstractmethod
    def get_loaded_zones(self) -> List[IZone]:
        """Get list of currently loaded zones."""
        pass

    @abstractmethod
    def to_dict(self) -> Dict[str, Any]:
        """Serialize manager state to dictionary."""
        pass

    @abstractmethod
    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load manager state from dictionary."""
        pass

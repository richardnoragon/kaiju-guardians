"""
Base implementation for game zones.

Provides common functionality for all zone types.
"""

import asyncio
import logging
from typing import Any, Dict, List, Optional, Tuple

import pygame

from .interfaces import (
    CollisionData,
    ElementType,
    IZone,
    IZoneElement,
    ZoneBounds,
    ZoneMetadata,
    ZoneState,
)

logger = logging.getLogger(__name__)


class ZoneBase(IZone):
    """
    Base implementation of IZone interface.

    Provides common zone functionality that can be extended by specific zones.
    """

    def __init__(
        self,
        zone_id: str,
        metadata: ZoneMetadata,
        bounds: ZoneBounds,
        background_color: Tuple[int, int, int] = (20, 30, 40),
    ):
        """
        Initialize zone base.

        Args:
            zone_id: Unique identifier for this zone
            metadata: Zone metadata
            bounds: Zone boundaries
            background_color: RGB background color
        """
        self._zone_id = zone_id
        self._metadata = metadata
        self._bounds = bounds
        self._background_color = background_color

        self._state = ZoneState.UNLOADED
        self._elements: Dict[str, IZoneElement] = {}
        self._elements_by_type: Dict[ElementType, List[IZoneElement]] = {
            element_type: [] for element_type in ElementType
        }

        self._progress: Dict[str, Any] = {
            "puzzles_completed": [],
            "collectibles_found": [],
            "npcs_met": [],
            "secrets_discovered": [],
            "time_spent": 0.0,
            "visits": 0,
        }

        self._background_surface: Optional[pygame.Surface] = None
        self._layers: Dict[int, pygame.Surface] = {}

        logger.info(f"Zone '{zone_id}' initialized")

    # IZone interface implementation

    def get_zone_id(self) -> str:
        """Get the unique identifier for this zone."""
        return self._zone_id

    def get_metadata(self) -> ZoneMetadata:
        """Get metadata about this zone."""
        return self._metadata

    def get_state(self) -> ZoneState:
        """Get the current state of this zone."""
        return self._state

    def get_bounds(self) -> ZoneBounds:
        """Get the boundaries of this zone."""
        return self._bounds

    async def load(self) -> bool:
        """Load zone assets and initialize elements."""
        if self._state not in [ZoneState.UNLOADED, ZoneState.ERROR]:
            logger.warning(
                f"Zone '{self._zone_id}' cannot load " f"from state {self._state}"
            )
            return False

        try:
            self._state = ZoneState.LOADING
            logger.info(f"Loading zone '{self._zone_id}'...")

            # Load background
            await self._load_background()

            # Load assets for all elements
            await self._load_elements()

            # Initialize layers
            self._initialize_layers()

            self._state = ZoneState.LOADED
            logger.info(
                f"Zone '{self._zone_id}' loaded successfully "
                f"({len(self._elements)} elements)"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to load zone '{self._zone_id}': {e}")
            self._state = ZoneState.ERROR
            return False

    async def unload(self) -> bool:
        """Unload zone assets and cleanup resources."""
        if self._state == ZoneState.UNLOADED:
            return True

        try:
            self._state = ZoneState.UNLOADING
            logger.info(f"Unloading zone '{self._zone_id}'...")

            # Cleanup elements
            self._elements.clear()
            for element_list in self._elements_by_type.values():
                element_list.clear()

            # Cleanup surfaces
            if self._background_surface:
                self._background_surface = None

            self._layers.clear()

            self._state = ZoneState.UNLOADED
            logger.info(f"Zone '{self._zone_id}' unloaded")
            return True

        except Exception as e:
            logger.error(f"Failed to unload zone '{self._zone_id}': {e}")
            self._state = ZoneState.ERROR
            return False

    def activate(self) -> None:
        """Activate the zone (make it the current active zone)."""
        if self._state != ZoneState.LOADED:
            logger.warning(
                f"Cannot activate zone '{self._zone_id}' " f"in state {self._state}"
            )
            return

        self._state = ZoneState.ACTIVE
        self._progress["visits"] += 1
        logger.info(f"Zone '{self._zone_id}' activated")

    def deactivate(self) -> None:
        """Deactivate the zone."""
        if self._state not in [ZoneState.ACTIVE, ZoneState.PAUSED]:
            return

        self._state = ZoneState.LOADED
        logger.info(f"Zone '{self._zone_id}' deactivated")

    def pause(self) -> None:
        """Pause zone activity."""
        if self._state == ZoneState.ACTIVE:
            self._state = ZoneState.PAUSED
            logger.debug(f"Zone '{self._zone_id}' paused")

    def resume(self) -> None:
        """Resume zone activity from pause."""
        if self._state == ZoneState.PAUSED:
            self._state = ZoneState.ACTIVE
            logger.debug(f"Zone '{self._zone_id}' resumed")

    def update(self, delta_time: float) -> None:
        """Update zone state and all elements."""
        if self._state != ZoneState.ACTIVE:
            return

        # Track time spent in zone
        self._progress["time_spent"] += delta_time

        # Update all active elements
        for element in self._elements.values():
            if element.is_active():
                element.update(delta_time)

    def render(
        self, surface: pygame.Surface, camera_offset: Tuple[float, float]
    ) -> None:
        """Render the zone and all visible elements."""
        if self._state not in [ZoneState.ACTIVE, ZoneState.PAUSED]:
            return

        # Render background
        if self._background_surface:
            surface.blit(self._background_surface, (0, 0))
        else:
            surface.fill(self._background_color)

        # Render elements by type (layer order)
        render_order = [
            ElementType.DECORATION,
            ElementType.OBSTACLE,
            ElementType.COLLECTIBLE,
            ElementType.INTERACTIVE,
            ElementType.SPAWN_POINT,
            ElementType.NAVIGATION,
            ElementType.TRIGGER,
        ]

        for element_type in render_order:
            for element in self._elements_by_type[element_type]:
                if element.is_active():
                    element.render(surface, camera_offset)

    def add_element(self, element: IZoneElement) -> bool:
        """Add an element to this zone."""
        element_id = element.get_element_id()

        if element_id in self._elements:
            logger.warning(
                f"Element '{element_id}' already exists in " f"zone '{self._zone_id}'"
            )
            return False

        self._elements[element_id] = element
        element_type = element.get_element_type()
        self._elements_by_type[element_type].append(element)

        logger.debug(f"Added element '{element_id}' " f"to zone '{self._zone_id}'")
        return True

    def remove_element(self, element_id: str) -> bool:
        """Remove an element from this zone."""
        if element_id not in self._elements:
            return False

        element = self._elements[element_id]
        element_type = element.get_element_type()

        del self._elements[element_id]
        self._elements_by_type[element_type].remove(element)

        logger.debug(f"Removed element '{element_id}' " f"from zone '{self._zone_id}'")
        return True

    def get_element(self, element_id: str) -> Optional[IZoneElement]:
        """Get an element by its ID."""
        return self._elements.get(element_id)

    def get_elements_by_type(self, element_type: ElementType) -> List[IZoneElement]:
        """Get all elements of a specific type."""
        return self._elements_by_type[element_type].copy()

    def get_elements_in_area(
        self, x: float, y: float, width: float, height: float
    ) -> List[IZoneElement]:
        """Get all elements within a rectangular area."""
        area_rect = pygame.Rect(x, y, width, height)
        result = []

        for element in self._elements.values():
            collision_data = element.get_collision_data()
            if collision_data and area_rect.colliderect(collision_data.rect):
                result.append(element)

        return result

    def check_collision(
        self, x: float, y: float, width: float, height: float
    ) -> List[IZoneElement]:
        """Check for collisions with zone elements."""
        collision_rect = pygame.Rect(x, y, width, height)
        collisions = []

        for element in self._elements.values():
            collision_data = element.get_collision_data()
            if (
                collision_data
                and collision_data.is_solid
                and collision_rect.colliderect(collision_data.rect)
            ):
                collisions.append(element)

        return collisions

    def get_spawn_point(self, spawn_id: Optional[str] = None) -> Tuple[float, float]:
        """Get a spawn point position."""
        spawn_points = self.get_elements_by_type(ElementType.SPAWN_POINT)

        if not spawn_points:
            # Default to center of zone
            return (
                self._bounds.min_x + self._bounds.width / 2,
                self._bounds.min_y + self._bounds.height / 2,
            )

        if spawn_id:
            # Find specific spawn point
            for spawn in spawn_points:
                if spawn.get_element_id() == spawn_id:
                    return spawn.get_position()

        # Return first spawn point (default)
        return spawn_points[0].get_position()

    def get_progress(self) -> Dict[str, Any]:
        """Get player progress in this zone."""
        return self._progress.copy()

    def set_progress(self, progress: Dict[str, Any]) -> None:
        """Set player progress in this zone."""
        self._progress.update(progress)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize zone state to dictionary."""
        return {
            "zone_id": self._zone_id,
            "state": self._state.name,
            "progress": self._progress,
            "elements": {
                element_id: element.to_dict()
                for element_id, element in self._elements.items()
            },
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load zone state from dictionary."""
        if data.get("zone_id") != self._zone_id:
            logger.warning(
                f"Zone ID mismatch: expected {self._zone_id}, "
                f"got {data.get('zone_id')}"
            )
            return

        # Restore progress
        if "progress" in data:
            self._progress.update(data["progress"])

        # Restore element states
        if "elements" in data:
            for element_id, element_data in data["elements"].items():
                element = self.get_element(element_id)
                if element:
                    element.from_dict(element_data)

        logger.info(f"Zone '{self._zone_id}' state restored")

    # Protected methods for subclasses

    async def _load_background(self) -> None:
        """Load background assets. Override in subclasses."""
        # Default: create solid color background
        width = int(self._bounds.width)
        height = int(self._bounds.height)
        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)
        await asyncio.sleep(0)  # Yield to event loop

    async def _load_elements(self) -> None:
        """Load element assets. Override in subclasses."""
        await asyncio.sleep(0)  # Yield to event loop

    def _initialize_layers(self) -> None:
        """Initialize rendering layers. Override in subclasses."""
        pass

    def _create_default_elements(self) -> None:
        """Create default zone elements. Override in subclasses."""
        pass

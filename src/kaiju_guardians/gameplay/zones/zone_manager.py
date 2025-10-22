"""Zone manager for managing multiple zones and transitions."""

import asyncio
import logging
from typing import Any, Dict, List, Optional

import pygame

from .interfaces import IZone, IZoneManager, ZoneState, ZoneTransitionType

logger = logging.getLogger(__name__)


class ZoneManager(IZoneManager):
    """
    Manages multiple zones and handles transitions between them.

    Responsible for loading/unloading zones, managing the active zone,
    and coordinating smooth transitions.
    """

    def __init__(self, screen: pygame.Surface):
        """
        Initialize zone manager.

        Args:
            screen: Main game screen surface
        """
        self._screen = screen
        self._zones: Dict[str, IZone] = {}
        self._current_zone: Optional[IZone] = None
        self._transitioning = False
        self._transition_progress = 0.0
        self._camera_offset = [0.0, 0.0]

        logger.info("ZoneManager initialized")

    def register_zone(self, zone: IZone) -> bool:
        """Register a zone with the manager."""
        zone_id = zone.get_zone_id()

        if zone_id in self._zones:
            logger.warning(f"Zone '{zone_id}' already registered")
            return False

        self._zones[zone_id] = zone
        logger.info(f"Registered zone '{zone_id}'")
        return True

    def unregister_zone(self, zone_id: str) -> bool:
        """Unregister a zone from the manager."""
        if zone_id not in self._zones:
            return False

        # Unload if loaded
        zone = self._zones[zone_id]
        if zone.get_state() != ZoneState.UNLOADED:
            asyncio.create_task(zone.unload())

        del self._zones[zone_id]
        logger.info(f"Unregistered zone '{zone_id}'")
        return True

    def get_zone(self, zone_id: str) -> Optional[IZone]:
        """Get a zone by its ID."""
        return self._zones.get(zone_id)

    def get_current_zone(self) -> Optional[IZone]:
        """Get the currently active zone."""
        return self._current_zone

    async def load_zone(self, zone_id: str) -> bool:
        """Load a zone's assets."""
        zone = self.get_zone(zone_id)
        if not zone:
            logger.error(f"Zone '{zone_id}' not found")
            return False

        if zone.get_state() == ZoneState.LOADED:
            logger.info(f"Zone '{zone_id}' already loaded")
            return True

        success = await zone.load()
        if success:
            logger.info(f"Zone '{zone_id}' loaded successfully")
        else:
            logger.error(f"Failed to load zone '{zone_id}'")

        return success

    async def unload_zone(self, zone_id: str) -> bool:
        """Unload a zone's assets."""
        zone = self.get_zone(zone_id)
        if not zone:
            return False

        if zone == self._current_zone:
            logger.warning(f"Cannot unload active zone '{zone_id}'")
            return False

        return await zone.unload()

    async def transition_to_zone(
        self,
        zone_id: str,
        spawn_id: Optional[str] = None,
        transition_type: ZoneTransitionType = ZoneTransitionType.FADE,
        transition_duration: float = 1.0,
    ) -> bool:
        """Transition to a different zone."""
        if self._transitioning:
            logger.warning("Already transitioning between zones")
            return False

        target_zone = self.get_zone(zone_id)
        if not target_zone:
            logger.error(f"Target zone '{zone_id}' not found")
            return False

        # Load target zone if not loaded
        if target_zone.get_state() == ZoneState.UNLOADED:
            success = await self.load_zone(zone_id)
            if not success:
                return False

        # Start transition
        self._transitioning = True
        self._transition_progress = 0.0

        # Deactivate current zone
        if self._current_zone:
            self._current_zone.deactivate()

        # Execute transition animation
        await self._execute_transition(transition_type, transition_duration)

        # Activate new zone
        target_zone.activate()
        self._current_zone = target_zone

        # Set spawn position (would need player reference)
        spawn_pos = target_zone.get_spawn_point(spawn_id)
        logger.info(f"Transitioned to zone '{zone_id}' " f"at spawn {spawn_pos}")

        self._transitioning = False
        return True

    async def _execute_transition(
        self, transition_type: ZoneTransitionType, duration: float
    ) -> None:
        """Execute transition animation."""
        if transition_type == ZoneTransitionType.FADE:
            await self._fade_transition(duration)
        elif transition_type == ZoneTransitionType.INSTANT:
            pass  # No animation
        else:
            # Default to instant for unimplemented types
            await asyncio.sleep(0.1)

    async def _fade_transition(self, duration: float) -> None:
        """Fade to black transition."""
        steps = 30
        step_duration = duration / steps

        # Fade out
        for i in range(steps):
            self._transition_progress = i / steps
            await asyncio.sleep(step_duration)

        # Fade in
        for i in range(steps):
            self._transition_progress = 1.0 - (i / steps)
            await asyncio.sleep(step_duration)

        self._transition_progress = 0.0

    def update(self, delta_time: float) -> None:
        """Update the current zone and handle transitions."""
        if self._current_zone and not self._transitioning:
            self._current_zone.update(delta_time)

    def render(self, surface: pygame.Surface) -> None:
        """Render the current zone."""
        if self._current_zone:
            self._current_zone.render(surface, tuple(self._camera_offset))

        # Render transition overlay
        if self._transitioning and self._transition_progress > 0:
            alpha = int(255 * self._transition_progress)
            overlay = pygame.Surface(surface.get_size())
            overlay.set_alpha(alpha)
            overlay.fill((0, 0, 0))
            surface.blit(overlay, (0, 0))

    def get_all_zones(self) -> List[IZone]:
        """Get list of all registered zones."""
        return list(self._zones.values())

    def get_loaded_zones(self) -> List[IZone]:
        """Get list of currently loaded zones."""
        return [
            zone
            for zone in self._zones.values()
            if zone.get_state() in [ZoneState.LOADED, ZoneState.ACTIVE]
        ]

    def set_camera_offset(self, x: float, y: float) -> None:
        """Set camera offset for rendering."""
        self._camera_offset = [x, y]

    def get_camera_offset(self) -> tuple[float, float]:
        """Get current camera offset."""
        return tuple(self._camera_offset)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize manager state to dictionary."""
        return {
            "current_zone": (
                self._current_zone.get_zone_id() if self._current_zone else None
            ),
            "camera_offset": self._camera_offset,
            "zones": {
                zone_id: zone.to_dict()
                for zone_id, zone in self._zones.items()
                if zone.get_state() != ZoneState.UNLOADED
            },
        }

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Load manager state from dictionary."""
        # Restore camera
        if "camera_offset" in data:
            self._camera_offset = data["camera_offset"]

        # Restore zone states
        if "zones" in data:
            for zone_id, zone_data in data["zones"].items():
                zone = self.get_zone(zone_id)
                if zone:
                    zone.from_dict(zone_data)

        # Restore current zone
        if "current_zone" in data and data["current_zone"]:
            zone = self.get_zone(data["current_zone"])
            if zone and zone.get_state() == ZoneState.LOADED:
                zone.activate()
                self._current_zone = zone

        logger.info("ZoneManager state restored")

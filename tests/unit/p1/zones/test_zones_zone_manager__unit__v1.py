"""Unit tests for ZoneManager."""

import pygame
import pytest

from kaiju_guardians.gameplay.zones.interfaces import (
    ZoneBounds,
    ZoneMetadata,
    ZoneState,
    ZoneTransitionType,
)
from kaiju_guardians.gameplay.zones.zone_base import ZoneBase
from kaiju_guardians.gameplay.zones.zone_manager import ZoneManager


@pytest.fixture
def pygame_screen():
    """Create pygame screen for tests."""
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    yield screen
    pygame.quit()


@pytest.fixture
def zone_manager(pygame_screen):
    """Create zone manager instance."""
    return ZoneManager(pygame_screen)


@pytest.fixture
def sample_zone():
    """Create sample zone for testing."""
    metadata = ZoneMetadata(
        zone_id="zone1",
        name="Zone 1",
        description="Test zone 1",
        difficulty=1,
        recommended_level=1,
        estimated_time_minutes=10,
        required_abilities=[],
        unlocked_by=None,
        tags=set(),
    )
    bounds = ZoneBounds(0, 0, 1000, 800, 1000, 800)
    return ZoneBase("zone1", metadata, bounds)


class TestZoneManager:
    """Test ZoneManager functionality."""

    def test_manager_initialization(self, zone_manager):
        """Test zone manager initialization."""
        assert zone_manager is not None
        assert zone_manager.get_current_zone() is None

    def test_register_zone(self, zone_manager, sample_zone):
        """Test registering a zone."""
        success = zone_manager.register_zone(sample_zone)
        assert success

        zone = zone_manager.get_zone("zone1")
        assert zone is not None
        assert zone.get_zone_id() == "zone1"

    def test_register_duplicate_zone(self, zone_manager, sample_zone):
        """Test registering duplicate zone fails."""
        zone_manager.register_zone(sample_zone)
        success = zone_manager.register_zone(sample_zone)
        assert not success

    def test_unregister_zone(self, zone_manager, sample_zone):
        """Test unregistering a zone."""
        zone_manager.register_zone(sample_zone)
        success = zone_manager.unregister_zone("zone1")
        assert success

        zone = zone_manager.get_zone("zone1")
        assert zone is None

    def test_get_all_zones(self, zone_manager, sample_zone):
        """Test getting all registered zones."""
        zone_manager.register_zone(sample_zone)
        zones = zone_manager.get_all_zones()
        assert len(zones) == 1

    @pytest.mark.asyncio
    async def test_load_zone(self, zone_manager, sample_zone):
        """Test loading a zone."""
        zone_manager.register_zone(sample_zone)
        success = await zone_manager.load_zone("zone1")
        assert success
        assert sample_zone.get_state() == ZoneState.LOADED

    @pytest.mark.asyncio
    async def test_load_nonexistent_zone(self, zone_manager):
        """Test loading nonexistent zone fails."""
        success = await zone_manager.load_zone("nonexistent")
        assert not success

    @pytest.mark.asyncio
    async def test_transition_to_zone(self, zone_manager, sample_zone):
        """Test transitioning to a zone."""
        zone_manager.register_zone(sample_zone)
        success = await zone_manager.transition_to_zone(
            "zone1", transition_type=ZoneTransitionType.INSTANT
        )
        assert success
        assert zone_manager.get_current_zone() == sample_zone
        assert sample_zone.get_state() == ZoneState.ACTIVE

    def test_update(self, zone_manager, sample_zone):
        """Test updating zone manager."""
        zone_manager.register_zone(sample_zone)
        import asyncio

        asyncio.run(zone_manager.transition_to_zone("zone1"))

        # Should not crash
        zone_manager.update(0.016)

    def test_camera_offset(self, zone_manager):
        """Test camera offset management."""
        zone_manager.set_camera_offset(100, 200)
        offset = zone_manager.get_camera_offset()
        assert offset == (100, 200)

    def test_get_loaded_zones(self, zone_manager, sample_zone):
        """Test getting loaded zones."""
        zone_manager.register_zone(sample_zone)
        import asyncio

        asyncio.run(zone_manager.load_zone("zone1"))

        loaded = zone_manager.get_loaded_zones()
        assert len(loaded) == 1

    def test_serialization(self, zone_manager, sample_zone):
        """Test zone manager serialization."""
        zone_manager.register_zone(sample_zone)
        import asyncio

        asyncio.run(zone_manager.transition_to_zone("zone1"))

        data = zone_manager.to_dict()
        assert "current_zone" in data
        assert data["current_zone"] == "zone1"

    def test_deserialization(self, zone_manager, sample_zone):
        """Test zone manager deserialization."""
        zone_manager.register_zone(sample_zone)
        import asyncio

        asyncio.run(zone_manager.transition_to_zone("zone1"))

        data = zone_manager.to_dict()

        # Create new manager and restore state
        manager2 = ZoneManager(zone_manager._screen)
        manager2.register_zone(sample_zone)
        manager2.from_dict(data)

        assert manager2.get_current_zone() == sample_zone

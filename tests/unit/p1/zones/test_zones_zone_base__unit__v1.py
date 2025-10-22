"""Unit tests for zone system interfaces and base classes."""

import pygame
import pytest

from kaiju_guardians.gameplay.zones.interfaces import (
    ElementType,
    ZoneBounds,
    ZoneMetadata,
    ZoneState,
    ZoneTransitionType,
)
from kaiju_guardians.gameplay.zones.zone_base import ZoneBase


@pytest.fixture
def sample_metadata():
    """Create sample zone metadata."""
    return ZoneMetadata(
        zone_id="test_zone",
        name="Test Zone",
        description="A test zone",
        difficulty=5,
        recommended_level=10,
        estimated_time_minutes=30,
        required_abilities=["jump", "dash"],
        unlocked_by="previous_zone",
        tags={"test", "sample"},
    )


@pytest.fixture
def sample_bounds():
    """Create sample zone bounds."""
    return ZoneBounds(
        min_x=0,
        min_y=0,
        max_x=1000,
        max_y=800,
        width=1000,
        height=800,
    )


@pytest.fixture
def pygame_init():
    """Initialize pygame for tests."""
    pygame.init()
    yield
    pygame.quit()


class TestZoneMetadata:
    """Test zone metadata structure."""

    def test_metadata_creation(self, sample_metadata):
        """Test creating zone metadata."""
        assert sample_metadata.zone_id == "test_zone"
        assert sample_metadata.name == "Test Zone"
        assert sample_metadata.difficulty == 5
        assert sample_metadata.recommended_level == 10

    def test_metadata_tags(self, sample_metadata):
        """Test metadata tags."""
        assert "test" in sample_metadata.tags
        assert "sample" in sample_metadata.tags


class TestZoneBounds:
    """Test zone bounds structure."""

    def test_bounds_creation(self, sample_bounds):
        """Test creating zone bounds."""
        assert sample_bounds.min_x == 0
        assert sample_bounds.min_y == 0
        assert sample_bounds.max_x == 1000
        assert sample_bounds.max_y == 800
        assert sample_bounds.width == 1000
        assert sample_bounds.height == 800


class TestZoneBase:
    """Test zone base implementation."""

    def test_zone_initialization(self, sample_metadata, sample_bounds):
        """Test zone initialization."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        assert zone.get_zone_id() == "test"
        assert zone.get_state() == ZoneState.UNLOADED

    def test_zone_metadata(self, sample_metadata, sample_bounds):
        """Test getting zone metadata."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        metadata = zone.get_metadata()
        assert metadata.name == "Test Zone"

    def test_zone_bounds(self, sample_metadata, sample_bounds):
        """Test getting zone bounds."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        bounds = zone.get_bounds()
        assert bounds.width == 1000
        assert bounds.height == 800

    @pytest.mark.asyncio
    async def test_zone_load(self, pygame_init, sample_metadata, sample_bounds):
        """Test loading a zone."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        success = await zone.load()
        assert success
        assert zone.get_state() == ZoneState.LOADED

    @pytest.mark.asyncio
    async def test_zone_unload(self, pygame_init, sample_metadata, sample_bounds):
        """Test unloading a zone."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        await zone.load()
        success = await zone.unload()
        assert success
        assert zone.get_state() == ZoneState.UNLOADED

    def test_zone_activate(self, pygame_init, sample_metadata, sample_bounds):
        """Test activating a zone."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        # Must load before activate
        import asyncio

        asyncio.run(zone.load())

        zone.activate()
        assert zone.get_state() == ZoneState.ACTIVE

    def test_zone_deactivate(self, pygame_init, sample_metadata, sample_bounds):
        """Test deactivating a zone."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        import asyncio

        asyncio.run(zone.load())
        zone.activate()

        zone.deactivate()
        assert zone.get_state() == ZoneState.LOADED

    def test_zone_pause_resume(self, pygame_init, sample_metadata, sample_bounds):
        """Test pausing and resuming a zone."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        import asyncio

        asyncio.run(zone.load())
        zone.activate()

        zone.pause()
        assert zone.get_state() == ZoneState.PAUSED

        zone.resume()
        assert zone.get_state() == ZoneState.ACTIVE

    def test_zone_update(self, pygame_init, sample_metadata, sample_bounds):
        """Test updating a zone."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        import asyncio

        asyncio.run(zone.load())
        zone.activate()

        # Should not crash
        zone.update(0.016)

        # Check time tracking
        progress = zone.get_progress()
        assert progress["time_spent"] > 0

    def test_zone_spawn_point_default(
        self, pygame_init, sample_metadata, sample_bounds
    ):
        """Test getting default spawn point."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)
        spawn = zone.get_spawn_point()

        # Should return center of zone
        assert spawn == (500, 400)

    def test_zone_progress_tracking(self, pygame_init, sample_metadata, sample_bounds):
        """Test zone progress tracking."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)

        progress = zone.get_progress()
        assert "puzzles_completed" in progress
        assert "collectibles_found" in progress
        assert "time_spent" in progress

    def test_zone_serialization(self, pygame_init, sample_metadata, sample_bounds):
        """Test zone serialization to dict."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)

        data = zone.to_dict()
        assert data["zone_id"] == "test"
        assert "state" in data
        assert "progress" in data

    def test_zone_deserialization(self, pygame_init, sample_metadata, sample_bounds):
        """Test zone deserialization from dict."""
        zone = ZoneBase("test", sample_metadata, sample_bounds)

        # Set some progress
        zone.set_progress({"puzzles_completed": ["puzzle1"]})

        # Serialize and deserialize
        data = zone.to_dict()
        zone2 = ZoneBase("test", sample_metadata, sample_bounds)
        zone2.from_dict(data)

        progress = zone2.get_progress()
        assert "puzzle1" in progress["puzzles_completed"]

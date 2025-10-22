"""
Unit tests for all zone implementations (Zones 2-7).

Tests cover:
- Zone initialization
- Background loading
- Element creation
- Progression tracking
- Serialization
- Completion criteria
"""

import asyncio

import pygame
import pytest

from kaiju_guardians.gameplay.zones import (
    CoastalCity,
    CrystalCaverns,
    SkyRift,
    SukosTunnelRun,
    TitanArena,
    VolcanicRidge,
)
from kaiju_guardians.gameplay.zones.interfaces import (
    ElementType,
    ZoneState,
)


@pytest.fixture
def pygame_init():
    """Initialize pygame for testing."""
    pygame.init()
    pygame.display.set_mode((800, 600))
    yield
    pygame.quit()


class TestCrystalCaverns:
    """Test suite for Crystal Caverns zone."""

    def test_initialization(self):
        """Test zone initializes correctly."""
        zone = CrystalCaverns()

        assert zone.get_zone_id() == "crystal_caverns"
        assert zone.get_state() == ZoneState.UNLOADED

        metadata = zone.get_metadata()
        assert metadata.name == "Crystal Caverns"
        assert metadata.difficulty == 4
        assert metadata.recommended_level == 3
        assert "light_manipulation" in metadata.required_abilities

    @pytest.mark.asyncio
    async def test_loading(self, pygame_init):
        """Test zone loads successfully."""
        zone = CrystalCaverns()

        success = await zone.load()

        assert success is True
        assert zone.get_state() == ZoneState.LOADED
        assert len(zone._elements) > 0

    def test_spawn_points(self):
        """Test spawn points are created."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        spawns = zone.get_elements_by_type(ElementType.SPAWN_POINT)

        assert len(spawns) == 4
        assert any("entrance" in s.get_element_id() for s in spawns)

    def test_puzzles_created(self):
        """Test light puzzles are created."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        puzzles = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "puzzle" in e.get_element_id()
        ]

        assert len(puzzles) == 4

    def test_collectibles_created(self):
        """Test collectibles are created."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        collectibles = zone.get_elements_by_type(ElementType.COLLECTIBLE)

        assert len(collectibles) > 10
        assert any("crystal" in c.get_element_id() for c in collectibles)

    def test_puzzle_completion(self):
        """Test puzzle completion tracking."""
        zone = CrystalCaverns()

        zone.mark_puzzle_completed("mirror_puzzle_1")
        zone.mark_puzzle_completed("refraction_puzzle_1")

        assert len(zone._puzzles_completed) == 2
        assert not zone.is_zone_complete()

        zone.mark_puzzle_completed("prism_puzzle_1")
        assert zone.is_zone_complete()

    def test_completion_percentage(self):
        """Test completion percentage calculation."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        # No progress
        assert zone.get_completion_percentage() == 0.0

        # Some puzzles completed
        zone.mark_puzzle_completed("mirror_puzzle_1")
        zone.mark_puzzle_completed("refraction_puzzle_1")

        percentage = zone.get_completion_percentage()
        assert 0 < percentage < 100

    def test_serialization(self):
        """Test zone state serialization."""
        zone = CrystalCaverns()
        zone.mark_puzzle_completed("mirror_puzzle_1")

        state = zone.to_dict()

        assert state["zone_id"] == "crystal_caverns"
        assert "mirror_puzzle_1" in state["progress"]["puzzles_completed"]


class TestSukosTunnelRun:
    """Test suite for Suko's Tunnel Run zone."""

    def test_initialization(self):
        """Test zone initializes correctly."""
        zone = SukosTunnelRun()

        assert zone.get_zone_id() == "sukos_tunnel_run"
        assert zone.get_state() == ZoneState.UNLOADED

        metadata = zone.get_metadata()
        assert metadata.name == "Suko's Tunnel Run"
        assert metadata.difficulty == 5
        assert "speed_boost" in metadata.required_abilities

    @pytest.mark.asyncio
    async def test_loading(self, pygame_init):
        """Test zone loads successfully."""
        zone = SukosTunnelRun()

        success = await zone.load()

        assert success is True
        assert zone.get_state() == ZoneState.LOADED

    def test_time_trials_created(self):
        """Test time trial challenges are created."""
        zone = SukosTunnelRun()
        asyncio.run(zone.load())

        trials = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "trial" in e.get_element_id()
        ]

        assert len(trials) == 4

    def test_obstacles_created(self):
        """Test obstacles are created."""
        zone = SukosTunnelRun()
        asyncio.run(zone.load())

        obstacles = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "obstacle" in e.get_element_id()
        ]

        assert len(obstacles) > 5

    def test_trial_completion(self):
        """Test time trial completion tracking."""
        zone = SukosTunnelRun()

        zone.mark_trial_completed("trial_sprint_1", 12.5)
        zone.mark_trial_completed("trial_obstacle_course", 22.0)

        assert len(zone._time_trials_completed) == 2
        assert zone._best_times["trial_sprint_1"] == 12.5

    def test_best_time_tracking(self):
        """Test best time tracking."""
        zone = SukosTunnelRun()

        zone.mark_trial_completed("trial_sprint_1", 15.0)
        zone.mark_trial_completed("trial_sprint_1", 12.5)
        zone.mark_trial_completed("trial_sprint_1", 14.0)

        assert zone._best_times["trial_sprint_1"] == 12.5


class TestCoastalCity:
    """Test suite for Coastal City zone."""

    def test_initialization(self):
        """Test zone initializes correctly."""
        zone = CoastalCity()

        assert zone.get_zone_id() == "coastal_city"
        metadata = zone.get_metadata()
        assert metadata.name == "Coastal City"
        assert metadata.difficulty == 5
        assert "tech_interface" in metadata.required_abilities

    @pytest.mark.asyncio
    async def test_loading(self, pygame_init):
        """Test zone loads successfully."""
        zone = CoastalCity()
        success = await zone.load()
        assert success is True

    def test_circuit_puzzles_created(self):
        """Test circuit puzzles are created."""
        zone = CoastalCity()
        asyncio.run(zone.load())

        puzzles = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "puzzle" in e.get_element_id()
        ]

        assert len(puzzles) == 4

    def test_npcs_created(self):
        """Test NPCs are created."""
        zone = CoastalCity()
        asyncio.run(zone.load())

        npcs = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "npc" in e.get_element_id()
        ]

        assert len(npcs) == 4

    def test_circuit_completion(self):
        """Test circuit puzzle completion."""
        zone = CoastalCity()

        zone.mark_circuit_completed("basic_circuit")
        zone.mark_circuit_completed("traffic_control")
        zone.mark_circuit_completed("security_network")

        assert zone.is_zone_complete()


class TestVolcanicRidge:
    """Test suite for Volcanic Ridge zone."""

    def test_initialization(self):
        """Test zone initializes correctly."""
        zone = VolcanicRidge()

        assert zone.get_zone_id() == "volcanic_ridge"
        metadata = zone.get_metadata()
        assert metadata.name == "Volcanic Ridge"
        assert metadata.difficulty == 6
        assert "heat_resistance" in metadata.required_abilities

    @pytest.mark.asyncio
    async def test_loading(self, pygame_init):
        """Test zone loads successfully."""
        zone = VolcanicRidge()
        success = await zone.load()
        assert success is True

    def test_heat_puzzles_created(self):
        """Test heat puzzles are created."""
        zone = VolcanicRidge()
        asyncio.run(zone.load())

        puzzles = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "puzzle" in e.get_element_id()
        ]

        assert len(puzzles) == 4

    def test_hazard_zones_created(self):
        """Test hazard zones are created."""
        zone = VolcanicRidge()
        asyncio.run(zone.load())

        triggers = zone.get_elements_by_type(ElementType.TRIGGER)
        hazard_triggers = [t for t in triggers if "hazard" in t.get_element_id()]

        assert len(hazard_triggers) > 0

    def test_puzzle_completion(self):
        """Test heat puzzle completion."""
        zone = VolcanicRidge()

        zone.mark_puzzle_completed("lava_bridge")
        zone.mark_puzzle_completed("heat_vents")
        zone.mark_puzzle_completed("magma_chamber")

        assert zone.is_zone_complete()


class TestTitanArena:
    """Test suite for Titan Arena zone."""

    def test_initialization(self):
        """Test zone initializes correctly."""
        zone = TitanArena()

        assert zone.get_zone_id() == "titan_arena"
        metadata = zone.get_metadata()
        assert metadata.name == "Titan Arena"
        assert metadata.difficulty == 7
        assert "combat_mastery" in metadata.required_abilities

    @pytest.mark.asyncio
    async def test_loading(self, pygame_init):
        """Test zone loads successfully."""
        zone = TitanArena()
        success = await zone.load()
        assert success is True

    def test_arena_challenges_created(self):
        """Test arena challenges are created."""
        zone = TitanArena()
        asyncio.run(zone.load())

        challenges = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "challenge" in e.get_element_id()
        ]

        assert len(challenges) == 4

    def test_boss_encounters_created(self):
        """Test boss encounters are created."""
        zone = TitanArena()
        asyncio.run(zone.load())

        bosses = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "boss" in e.get_element_id()
        ]

        assert len(bosses) == 3

    def test_challenge_completion(self):
        """Test arena challenge completion."""
        zone = TitanArena()

        zone.mark_challenge_completed("combat_trial_tactics")
        zone.mark_challenge_completed("combat_trial_speed")
        zone.mark_challenge_completed("combat_trial_endurance")

        assert len(zone._arena_challenges_completed) == 3

    def test_boss_defeat_tracking(self):
        """Test boss defeat tracking."""
        zone = TitanArena()

        zone.mark_boss_defeated("mini_boss_north")
        zone.mark_boss_defeated("mini_boss_south")

        assert len(zone._bosses_defeated) == 2

    def test_zone_completion_requires_both(self):
        """Test zone requires both challenges and bosses."""
        zone = TitanArena()

        # Only challenges
        zone.mark_challenge_completed("combat_trial_tactics")
        zone.mark_challenge_completed("combat_trial_speed")
        zone.mark_challenge_completed("combat_trial_endurance")
        assert not zone.is_zone_complete()

        # Add bosses
        zone.mark_boss_defeated("mini_boss_north")
        zone.mark_boss_defeated("mini_boss_south")
        assert zone.is_zone_complete()


class TestSkyRift:
    """Test suite for Sky Rift zone."""

    def test_initialization(self):
        """Test zone initializes correctly."""
        zone = SkyRift()

        assert zone.get_zone_id() == "sky_rift"
        metadata = zone.get_metadata()
        assert metadata.name == "Sky Rift"
        assert metadata.difficulty == 8
        assert "reality_shift" in metadata.required_abilities

    @pytest.mark.asyncio
    async def test_loading(self, pygame_init):
        """Test zone loads successfully."""
        zone = SkyRift()
        success = await zone.load()
        assert success is True

    def test_dimension_puzzles_created(self):
        """Test dimensional puzzles are created."""
        zone = SkyRift()
        asyncio.run(zone.load())

        puzzles = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "puzzle" in e.get_element_id()
        ]

        assert len(puzzles) == 5

    def test_rift_stabilizers_created(self):
        """Test rift stabilizers are created."""
        zone = SkyRift()
        asyncio.run(zone.load())

        stabilizers = [
            e
            for e in zone.get_elements_by_type(ElementType.INTERACTIVE)
            if "stabilizer" in e.get_element_id()
        ]

        assert len(stabilizers) == 4

    def test_final_boss_created(self):
        """Test final boss is created."""
        zone = SkyRift()
        asyncio.run(zone.load())

        boss = zone.get_element("boss_final_titan")
        assert boss is not None

    def test_rift_stabilization(self):
        """Test rift stabilization tracking."""
        zone = SkyRift()

        zone._stabilize_rift("rift_stabilizer_nw")
        zone._stabilize_rift("rift_stabilizer_ne")
        zone._stabilize_rift("rift_stabilizer_sw")

        assert len(zone._rifts_stabilized) == 3

    def test_final_completion_requirements(self):
        """Test final zone completion requirements."""
        zone = SkyRift()

        # Add puzzles
        for i in range(4):
            zone.mark_puzzle_completed(f"puzzle_{i}")

        # Add rifts
        for i in range(3):
            zone._stabilize_rift(f"rift_{i}")

        # Still incomplete without boss
        assert not zone.is_zone_complete()

        # Add boss defeat
        zone._progress["bosses_defeated"] = ["boss_final_titan"]
        assert zone.is_zone_complete()

    def test_completion_percentage_weights(self):
        """Test completion percentage calculation weights."""
        zone = SkyRift()
        asyncio.run(zone.load())

        # Boss should have highest weight (40%)
        zone._progress["bosses_defeated"] = ["boss_final_titan"]
        boss_only_percentage = zone.get_completion_percentage()

        assert boss_only_percentage >= 35  # Should be ~40%


# Integration tests
class TestZoneProgression:
    """Test zone progression and dependencies."""

    def test_zone_unlock_chain(self):
        """Test zones unlock in correct order."""
        zones = [
            CrystalCaverns(),
            SukosTunnelRun(),
            CoastalCity(),
            VolcanicRidge(),
            TitanArena(),
            SkyRift(),
        ]

        expected_unlocks = [
            "temple_of_titans",
            "crystal_caverns",
            "sukos_tunnel_run",
            "coastal_city",
            "volcanic_ridge",
            "titan_arena",
        ]

        for zone, expected in zip(zones, expected_unlocks):
            metadata = zone.get_metadata()
            assert metadata.unlocked_by == expected

    def test_difficulty_progression(self):
        """Test difficulty increases through zones."""
        zones = [
            CrystalCaverns(),
            SukosTunnelRun(),
            CoastalCity(),
            VolcanicRidge(),
            TitanArena(),
            SkyRift(),
        ]

        difficulties = [z.get_metadata().difficulty for z in zones]

        # Should be monotonically increasing
        assert all(
            difficulties[i] <= difficulties[i + 1] for i in range(len(difficulties) - 1)
        )


# Performance tests
class TestZonePerformance:
    """Test zone performance characteristics."""

    @pytest.mark.asyncio
    async def test_load_time(self, pygame_init):
        """Test zone loads within acceptable time."""
        import time

        zone = CrystalCaverns()

        start = time.time()
        await zone.load()
        duration = time.time() - start

        # Should load in < 2 seconds
        assert duration < 2.0

    def test_element_count_reasonable(self):
        """Test zones have reasonable element counts."""
        zones = [
            CrystalCaverns(),
            SukosTunnelRun(),
            CoastalCity(),
            VolcanicRidge(),
            TitanArena(),
            SkyRift(),
        ]

        for zone in zones:
            asyncio.run(zone.load())
            element_count = len(zone._elements)

            # Should have between 20 and 200 elements
            assert 20 <= element_count <= 200

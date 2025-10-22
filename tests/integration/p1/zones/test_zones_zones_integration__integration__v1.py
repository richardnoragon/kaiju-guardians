"""
Integration tests for zones 2-7.

Tests cover:
- Zone transitions
- Element interactions
- Puzzle system integration
- Manager coordination
- End-to-end workflows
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
    ZoneManager,
)
from kaiju_guardians.gameplay.zones.interfaces import (
    ZoneState,
    ZoneTransitionType,
)


@pytest.fixture
def pygame_init():
    """Initialize pygame for testing."""
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    yield screen
    pygame.quit()


@pytest.fixture
def zone_manager(pygame_init):
    """Create zone manager with all zones registered."""
    manager = ZoneManager(pygame_init)

    # Register all zones
    zones = [
        CrystalCaverns(),
        SukosTunnelRun(),
        CoastalCity(),
        VolcanicRidge(),
        TitanArena(),
        SkyRift(),
    ]

    for zone in zones:
        manager.register_zone(zone)

    return manager


class TestZoneTransitions:
    """Test zone transition workflows."""

    @pytest.mark.asyncio
    async def test_transition_to_crystal_caverns(self, zone_manager):
        """Test transitioning to Crystal Caverns."""
        success = await zone_manager.transition_to_zone(
            "crystal_caverns",
            spawn_point_id="spawn_entrance",
            transition_type=ZoneTransitionType.FADE,
            transition_duration=0.5,
        )

        assert success is True
        assert zone_manager.get_current_zone() == "crystal_caverns"

        current = zone_manager.get_zone("crystal_caverns")
        assert current.get_state() == ZoneState.ACTIVE

    @pytest.mark.asyncio
    async def test_transition_chain(self, zone_manager):
        """Test transitioning through multiple zones."""
        zones_to_visit = [
            "crystal_caverns",
            "sukos_tunnel_run",
            "coastal_city",
        ]

        for zone_id in zones_to_visit:
            success = await zone_manager.transition_to_zone(
                zone_id,
                transition_type=ZoneTransitionType.INSTANT,
            )

            assert success is True
            assert zone_manager.get_current_zone() == zone_id

    @pytest.mark.asyncio
    async def test_previous_zone_deactivated(self, zone_manager):
        """Test previous zone is properly deactivated."""
        # Transition to first zone
        await zone_manager.transition_to_zone("crystal_caverns")

        # Transition to second zone
        await zone_manager.transition_to_zone("sukos_tunnel_run")

        # First zone should be deactivated
        crystal = zone_manager.get_zone("crystal_caverns")
        assert crystal.get_state() in [
            ZoneState.LOADED,
            ZoneState.UNLOADED,
        ]


class TestElementInteractions:
    """Test interactions with zone elements."""

    def test_spawn_point_retrieval(self):
        """Test retrieving spawn points."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        # Get default spawn
        default_spawn = zone.get_spawn_point()
        assert default_spawn is not None

        # Get specific spawn
        specific_spawn = zone.get_spawn_point("spawn_entrance")
        assert specific_spawn is not None
        assert specific_spawn[0] == 300
        assert specific_spawn[1] == 400

    def test_collectible_discovery(self):
        """Test collectible collection workflow."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        from kaiju_guardians.gameplay.zones.interfaces import ElementType

        collectibles = zone.get_elements_by_type(ElementType.COLLECTIBLE)
        assert len(collectibles) > 0

        # Simulate collecting
        first_collectible = collectibles[0]
        collectible_id = first_collectible.get_element_id()

        zone._progress.setdefault("collectibles_found", []).append(collectible_id)

        assert collectible_id in zone._progress["collectibles_found"]

    def test_npc_interaction_tracking(self):
        """Test NPC interaction tracking."""
        zone = CoastalCity()
        asyncio.run(zone.load())

        # Interact with NPCs
        zone._talk_to_npc("npc_harbor_master")
        zone._talk_to_npc("npc_engineer")

        assert "npc_harbor_master" in zone._progress["npcs_met"]
        assert "npc_engineer" in zone._progress["npcs_met"]


class TestPuzzleIntegration:
    """Test puzzle system integration."""

    def test_puzzle_completion_workflow(self):
        """Test complete puzzle workflow."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        # Complete puzzles in sequence
        puzzles = ["mirror_puzzle_1", "refraction_puzzle_1", "prism_puzzle_1"]

        for puzzle_id in puzzles:
            zone.mark_puzzle_completed(puzzle_id)

        # Check progression
        assert zone.is_zone_complete()
        assert zone.get_completion_percentage() > 50

    def test_time_trial_completion(self):
        """Test time trial completion workflow."""
        zone = SukosTunnelRun()
        asyncio.run(zone.load())

        # Complete trials with different times
        zone.mark_trial_completed("trial_sprint_1", 12.5)
        zone.mark_trial_completed("trial_obstacle_course", 22.0)
        zone.mark_trial_completed("trial_reflex_gauntlet", 28.5)

        assert zone.is_zone_complete()
        assert len(zone._best_times) == 3

    def test_circuit_puzzle_progression(self):
        """Test circuit puzzle progression."""
        zone = CoastalCity()
        asyncio.run(zone.load())

        # Complete circuits
        zone.mark_circuit_completed("basic_circuit")
        zone.mark_circuit_completed("traffic_control")
        zone.mark_circuit_completed("security_network")

        assert zone.is_zone_complete()


class TestCombatIntegration:
    """Test combat system integration in Titan Arena."""

    def test_arena_challenge_progression(self):
        """Test arena challenge progression."""
        zone = TitanArena()
        asyncio.run(zone.load())

        # Complete challenges
        challenges = [
            "combat_trial_tactics",
            "combat_trial_speed",
            "combat_trial_endurance",
        ]

        for challenge in challenges:
            zone.mark_challenge_completed(challenge)

        assert len(zone._arena_challenges_completed) == 3

    def test_boss_encounter_workflow(self):
        """Test boss encounter workflow."""
        zone = TitanArena()
        asyncio.run(zone.load())

        # Defeat bosses
        zone.mark_boss_defeated("mini_boss_north")
        zone.mark_boss_defeated("mini_boss_south")

        assert len(zone._bosses_defeated) == 2

    def test_combined_completion(self):
        """Test zone requires both challenges and bosses."""
        zone = TitanArena()
        asyncio.run(zone.load())

        # Complete challenges
        zone.mark_challenge_completed("combat_trial_tactics")
        zone.mark_challenge_completed("combat_trial_speed")
        zone.mark_challenge_completed("combat_trial_endurance")

        # Complete bosses
        zone.mark_boss_defeated("mini_boss_north")
        zone.mark_boss_defeated("mini_boss_south")

        assert zone.is_zone_complete()


class TestFinalBossWorkflow:
    """Test final boss and game completion workflow."""

    def test_sky_rift_full_completion(self):
        """Test complete Sky Rift workflow."""
        zone = SkyRift()
        asyncio.run(zone.load())

        # Stabilize rifts
        zone._stabilize_rift("rift_stabilizer_nw")
        zone._stabilize_rift("rift_stabilizer_ne")
        zone._stabilize_rift("rift_stabilizer_sw")

        # Complete puzzles
        zone.mark_puzzle_completed("dimensional_shift_1")
        zone.mark_puzzle_completed("dimensional_shift_2")
        zone.mark_puzzle_completed("reality_weave_1")
        zone.mark_puzzle_completed("nexus_convergence")

        # Defeat final boss
        zone._progress["bosses_defeated"] = ["boss_final_titan"]

        # Check completion
        assert zone.is_zone_complete()
        assert zone.get_completion_percentage() >= 90


class TestProgressPersistence:
    """Test progress saving and loading."""

    def test_save_and_restore_progress(self):
        """Test saving and restoring zone progress."""
        zone = CrystalCaverns()
        asyncio.run(zone.load())

        # Make progress
        zone.mark_puzzle_completed("mirror_puzzle_1")
        zone._progress["collectibles_found"] = ["collectible_crystal_0"]
        zone._progress["npcs_met"] = ["npc_crystal_keeper"]

        # Save state
        state = zone.to_dict()

        # Create new zone and restore
        new_zone = CrystalCaverns()
        asyncio.run(new_zone.load())
        new_zone.from_dict(state)

        # Verify restoration
        assert "mirror_puzzle_1" in new_zone._progress["puzzles_completed"]
        assert "collectible_crystal_0" in new_zone._progress["collectibles_found"]

    def test_multiple_zone_states(self):
        """Test managing multiple zone states."""
        zones = {
            "crystal_caverns": CrystalCaverns(),
            "sukos_tunnel_run": SukosTunnelRun(),
            "coastal_city": CoastalCity(),
        }

        states = {}

        # Make progress in each
        for zone_id, zone in zones.items():
            asyncio.run(zone.load())

            if zone_id == "crystal_caverns":
                zone.mark_puzzle_completed("mirror_puzzle_1")
            elif zone_id == "sukos_tunnel_run":
                zone.mark_trial_completed("trial_sprint_1", 14.0)
            elif zone_id == "coastal_city":
                zone.mark_circuit_completed("basic_circuit")

            states[zone_id] = zone.to_dict()

        # Verify all states captured
        assert len(states) == 3
        assert all("progress" in state for state in states.values())


class TestEndToEndGameplay:
    """Test complete gameplay workflows."""

    @pytest.mark.asyncio
    async def test_full_zone_playthrough(self, zone_manager):
        """Test playing through a complete zone."""
        # Transition to zone
        await zone_manager.transition_to_zone("crystal_caverns")

        zone = zone_manager.get_zone("crystal_caverns")

        # Simulate gameplay
        zone.activate()

        # Update zone
        for _ in range(10):
            zone.update(1.0 / 60.0)  # 60 FPS

        # Complete objectives
        zone.mark_puzzle_completed("mirror_puzzle_1")
        zone.mark_puzzle_completed("refraction_puzzle_1")
        zone.mark_puzzle_completed("prism_puzzle_1")

        # Check completion
        assert zone.is_zone_complete()

    def test_speed_run_workflow(self):
        """Test speed run through Suko's Tunnel."""
        zone = SukosTunnelRun()
        asyncio.run(zone.load())
        zone.activate()

        # Simulate fast completion
        times = [10.5, 18.0, 24.5]
        trials = [
            "trial_sprint_1",
            "trial_obstacle_course",
            "trial_reflex_gauntlet",
        ]

        for trial, time in zip(trials, times):
            zone.mark_trial_completed(trial, time)

        # Verify speed run completion
        assert zone.is_zone_complete()
        assert all(t < 30.0 for t in zone._best_times.values())


class TestPerformanceIntegration:
    """Test performance in integrated scenarios."""

    @pytest.mark.asyncio
    async def test_rapid_zone_switching(self, zone_manager):
        """Test rapidly switching between zones."""
        import time

        zones = [
            "crystal_caverns",
            "sukos_tunnel_run",
            "coastal_city",
        ]

        start = time.time()

        for zone_id in zones:
            await zone_manager.transition_to_zone(
                zone_id, transition_type=ZoneTransitionType.INSTANT
            )

        duration = time.time() - start

        # Should complete in < 5 seconds
        assert duration < 5.0

    def test_large_zone_update_performance(self):
        """Test update performance with large zone."""
        import time

        zone = SkyRift()  # Largest zone
        asyncio.run(zone.load())
        zone.activate()

        # Measure update time
        start = time.time()

        for _ in range(60):  # 1 second at 60 FPS
            zone.update(1.0 / 60.0)

        duration = time.time() - start

        # Should complete 60 updates in < 100ms
        assert duration < 0.1

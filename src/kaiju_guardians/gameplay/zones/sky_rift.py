"""
Sky Rift - Zone 7 Implementation.

Reality distortion finale zone featuring advanced puzzles,
floating platforms, dimensional rifts, and final boss area.
"""

import asyncio
import logging
import random

import pygame

from ..puzzles.factories.puzzle_factory import PuzzleFactory
from ..puzzles.interfaces import PuzzleDifficulty
from .elements import (
    Collectible,
    InteractiveObject,
    NavigationNode,
    SpawnPoint,
    ZoneTrigger,
)
from .interfaces import ZoneBounds, ZoneMetadata
from .zone_base import ZoneBase

logger = logging.getLogger(__name__)


class SkyRift(ZoneBase):
    """
    Sky Rift zone implementation.

    Features:
    - Reality distortion mechanics
    - Advanced multi-stage puzzles
    - Floating platform navigation
    - Dimensional rifts and portals
    - Final boss encounter
    - Climactic finale environment
    """

    ZONE_ID = "sky_rift"
    ZONE_WIDTH = 4400
    ZONE_HEIGHT = 4000

    def __init__(self):
        """Initialize Sky Rift zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Sky Rift",
            description="Reality-bending dimension where the final battle awaits",
            difficulty=8,
            recommended_level=8,
            estimated_time_minutes=40,
            required_abilities=[
                "reality_shift",
                "dimensional_travel",
                "all_mastery",
            ],
            unlocked_by="titan_arena",
            tags={"finale", "puzzle", "boss", "dimensional", "climax"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Otherworldly color scheme
        background_color = (15, 5, 35)  # Deep purple-black

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._dimension_puzzles_completed = set()
        self._rifts_stabilized = set()

        logger.info("Sky Rift zone initialized")

    async def _load_background(self) -> None:
        """Load otherworldly background."""
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)

        # Add dimensional effects
        self._add_dimensional_effects()

        # Add floating platforms
        self._add_floating_platforms()

        # Add reality rifts
        self._add_reality_rifts()

        await asyncio.sleep(0)
        logger.info("Sky Rift background loaded")

    def _add_dimensional_effects(self) -> None:
        """Add dimensional distortion effects."""
        if not self._background_surface:
            return

        # Starfield effect
        star_colors = [(200, 200, 255), (255, 200, 255), (200, 255, 255)]
        for _ in range(300):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            color = random.choice(star_colors)
            size = random.randint(1, 3)
            pygame.draw.circle(self._background_surface, color, (x, y), size)

        # Energy waves
        wave_color = (100, 50, 200)
        for y in range(0, int(self._bounds.height), 400):
            for x in range(0, int(self._bounds.width), 100):
                offset = random.randint(-20, 20)
                pygame.draw.line(
                    self._background_surface,
                    wave_color,
                    (x, y + offset),
                    (x + 80, y + offset),
                    2,
                )

    def _add_floating_platforms(self) -> None:
        """Add floating platform structures."""
        if not self._background_surface:
            return

        platform_color = (80, 60, 120)
        # Create grid of platforms
        for x in range(400, int(self._bounds.width), 800):
            for y in range(400, int(self._bounds.height), 800):
                # Platform surface
                pygame.draw.rect(
                    self._background_surface,
                    platform_color,
                    (x, y, 300, 40),
                )
                # Glow effect
                glow_color = (120, 100, 180)
                pygame.draw.rect(
                    self._background_surface,
                    glow_color,
                    (x, y, 300, 40),
                    3,
                )

    def _add_reality_rifts(self) -> None:
        """Add dimensional rift effects."""
        if not self._background_surface:
            return

        rift_colors = [
            (255, 100, 255),
            (100, 255, 255),
            (255, 255, 100),
        ]

        rift_positions = [
            (800, 800),
            (3200, 800),
            (800, 3200),
            (3200, 3200),
            (2200, 2000),
        ]

        for x, y in rift_positions:
            color = random.choice(rift_colors)
            # Draw swirling rift effect
            for radius in range(100, 10, -20):
                alpha_color = tuple(c // (6 - radius // 20) for c in color)
                pygame.draw.circle(
                    self._background_surface, alpha_color, (x, y), radius, 5
                )

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        self._create_spawn_points()
        self._create_dimension_puzzles()
        self._create_rift_stabilizers()
        self._create_final_boss()
        self._create_npcs()
        self._create_collectibles()
        self._create_navigation_nodes()
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Sky Rift elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        spawns = [
            ("spawn_entry_rift", (2200, 3600)),
            ("spawn_northwest_platform", (700, 700)),
            ("spawn_northeast_platform", (3500, 700)),
            ("spawn_southwest_platform", (700, 3500)),
            ("spawn_southeast_platform", (3500, 3500)),
            ("spawn_central_nexus", (2200, 2000)),
        ]

        for spawn_id, position in spawns:
            spawn = SpawnPoint(
                element_id=spawn_id,
                position=position,
                spawn_type="player",
                facing_direction=270,
            )
            self.add_element(spawn)

        logger.debug(f"Created {len(spawns)} spawn points")

    def _create_dimension_puzzles(self) -> None:
        """Create advanced dimensional puzzles."""
        puzzles = [
            {
                "id": "dimensional_shift_1",
                "position": (800, 1000),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Dimensional Shift Alpha",
            },
            {
                "id": "dimensional_shift_2",
                "position": (3600, 1000),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Dimensional Shift Beta",
            },
            {
                "id": "reality_weave_1",
                "position": (800, 3000),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Reality Weave Gamma",
            },
            {
                "id": "reality_weave_2",
                "position": (3600, 3000),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Reality Weave Delta",
            },
            {
                "id": "nexus_convergence",
                "position": (2200, 2200),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Nexus Convergence Core",
            },
        ]

        for puzzle in puzzles:
            puzzle_obj = InteractiveObject(
                element_id=f"puzzle_{puzzle['id']}",
                position=puzzle["position"],
                interaction_type="puzzle",
                interaction_text=f"Solve {puzzle['description']}",
                on_interact=lambda pid=puzzle["id"]: self._start_dimension_puzzle(pid),
                width=128,
                height=128,
            )
            self.add_element(puzzle_obj)

            # Add puzzle area trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{puzzle['id']}_area",
                position=(
                    puzzle["position"][0] - 200,
                    puzzle["position"][1] - 200,
                ),
                width=500,
                height=500,
                trigger_type="event",
                on_enter=lambda pid=puzzle["id"]: self._on_puzzle_area_enter(pid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug(f"Created {len(puzzles)} dimension puzzles")

    def _create_rift_stabilizers(self) -> None:
        """Create rift stabilizer mechanisms."""
        stabilizers = [
            ("rift_stabilizer_nw", (800, 800), "Northwest Rift"),
            ("rift_stabilizer_ne", (3600, 800), "Northeast Rift"),
            ("rift_stabilizer_sw", (800, 3200), "Southwest Rift"),
            ("rift_stabilizer_se", (3600, 3200), "Southeast Rift"),
        ]

        for stab_id, position, name in stabilizers:
            stabilizer = InteractiveObject(
                element_id=stab_id,
                position=position,
                interaction_type="mechanism",
                interaction_text=f"Stabilize {name}",
                on_interact=lambda sid=stab_id: self._stabilize_rift(sid),
                width=96,
                height=96,
            )
            self.add_element(stabilizer)

        logger.debug(f"Created {len(stabilizers)} rift stabilizers")

    def _create_final_boss(self) -> None:
        """Create the final boss encounter."""
        boss = InteractiveObject(
            element_id="boss_final_titan",
            position=(2200, 1800),
            interaction_type="boss",
            interaction_text="Challenge the Final Titan",
            on_interact=self._start_final_boss,
            width=256,
            height=256,
        )
        self.add_element(boss)

        # Boss arena trigger
        boss_trigger = ZoneTrigger(
            element_id="trigger_boss_arena",
            position=(1700, 1300),
            width=1000,
            height=1000,
            trigger_type="event",
            on_enter=self._on_boss_arena_enter,
            one_time=True,
        )
        self.add_element(boss_trigger)

        logger.debug("Created final boss encounter")

    def _create_npcs(self) -> None:
        """Create NPCs in Sky Rift."""
        npcs = [
            ("npc_dimensional_sage", (2200, 3700), "Dimensional Sage"),
            ("npc_reality_keeper", (400, 2000), "Reality Keeper"),
            ("npc_void_watcher", (4000, 2000), "Void Watcher"),
        ]

        for npc_id, position, name in npcs:
            npc = InteractiveObject(
                element_id=npc_id,
                position=position,
                interaction_type="npc",
                interaction_text=f"Speak with {name}",
                on_interact=lambda nid=npc_id: self._talk_to_npc(nid),
                width=64,
                height=64,
            )
            self.add_element(npc)

        logger.debug(f"Created {len(npcs)} NPCs")

    def _create_collectibles(self) -> None:
        """Create dimensional collectibles."""
        # Void crystals
        crystal_positions = [
            (600, 1200),
            (1400, 1000),
            (3000, 1200),
            (3800, 1000),
            (600, 2800),
            (1400, 3000),
            (3000, 2800),
            (3800, 3000),
            (2200, 1400),
            (2200, 2600),
        ]

        for i, (x, y) in enumerate(crystal_positions):
            collectible = Collectible(
                element_id=f"collectible_void_crystal_{i}",
                position=(x, y),
                collectible_type="void_crystal",
                value=40.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        # Reality shards
        shard_positions = [
            (400, 400),
            (4000, 400),
            (400, 3600),
            (4000, 3600),
            (2200, 400),
            (2200, 3600),
        ]

        for i, (x, y) in enumerate(shard_positions):
            collectible = Collectible(
                element_id=f"collectible_reality_shard_{i}",
                position=(x, y),
                collectible_type="reality_shard",
                value=60.0,
                respawn_time=60.0,
            )
            self.add_element(collectible)

        # Titan essence (ultimate collectible)
        essence_positions = [
            (100, 100),
            (4300, 100),
            (100, 3900),
        ]

        for i, (x, y) in enumerate(essence_positions):
            collectible = Collectible(
                element_id=f"collectible_titan_essence_{i}",
                position=(x, y),
                collectible_type="titan_essence",
                value=200.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        total = len(crystal_positions) + len(shard_positions) + len(essence_positions)
        logger.debug(f"Created {total} collectibles")

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints through dimensions."""
        nav_nodes = [
            ("nav_entry", (2200, 3600)),
            ("nav_central_lower", (2200, 3000)),
            ("nav_sw_platform", (800, 3200)),
            ("nav_se_platform", (3600, 3200)),
            ("nav_west_path", (800, 2000)),
            ("nav_east_path", (3600, 2000)),
            ("nav_central_nexus", (2200, 2000)),
            ("nav_nw_platform", (800, 800)),
            ("nav_ne_platform", (3600, 800)),
            ("nav_north_approach", (2200, 1200)),
            ("nav_boss_arena", (2200, 1800)),
        ]

        for i, (node_id, position) in enumerate(nav_nodes):
            connections = []
            if i < len(nav_nodes) - 1:
                connections.append(nav_nodes[i + 1][0])

            node = NavigationNode(
                element_id=node_id,
                position=position,
                connections=connections,
                node_type="waypoint",
            )
            self.add_element(node)

        logger.debug(f"Created {len(nav_nodes)} navigation nodes")

    def _create_triggers(self) -> None:
        """Create zone triggers."""
        # Platform triggers
        platforms = [
            ("nw", (500, 500, 600, 600)),
            ("ne", (3300, 500, 600, 600)),
            ("sw", (500, 2900, 600, 600)),
            ("se", (3300, 2900, 600, 600)),
        ]

        for name, (x, y, w, h) in platforms:
            trigger = ZoneTrigger(
                element_id=f"trigger_platform_{name}",
                position=(x, y),
                width=w,
                height=h,
                trigger_type="event",
                on_enter=lambda pn=name: self._on_platform_enter(pn),
                one_time=False,
            )
            self.add_element(trigger)

        # Victory trigger (after final boss)
        victory_trigger = ZoneTrigger(
            element_id="trigger_victory",
            position=(2000, 600),
            width=400,
            height=200,
            trigger_type="transition",
            on_enter=self._on_victory,
            one_time=True,
        )
        self.add_element(victory_trigger)

        logger.debug("Created zone triggers")

    def _start_dimension_puzzle(self, puzzle_id: str) -> None:
        """Start a dimensional puzzle."""
        logger.info(f"Starting dimensional puzzle: {puzzle_id}")

    def _on_puzzle_area_enter(self, puzzle_id: str) -> None:
        """Handle entering a puzzle area."""
        logger.info(f"Entered puzzle area: {puzzle_id}")

    def _stabilize_rift(self, rift_id: str) -> None:
        """Stabilize a reality rift."""
        logger.info(f"Stabilizing rift: {rift_id}")
        self._rifts_stabilized.add(rift_id)
        if "rifts_stabilized" not in self._progress:
            self._progress["rifts_stabilized"] = []
        self._progress["rifts_stabilized"].append(rift_id)

    def _start_final_boss(self) -> None:
        """Start the final boss encounter."""
        logger.info("Starting final boss encounter!")

    def _on_boss_arena_enter(self) -> None:
        """Handle entering the boss arena."""
        logger.info("Entered final boss arena")

    def _talk_to_npc(self, npc_id: str) -> None:
        """Handle NPC interaction."""
        logger.info(f"Talking to NPC: {npc_id}")
        if npc_id not in self._progress.get("npcs_met", []):
            self._progress.setdefault("npcs_met", []).append(npc_id)

    def _on_platform_enter(self, platform_name: str) -> None:
        """Handle entering a floating platform."""
        logger.info(f"Entered platform: {platform_name}")

    def _on_victory(self) -> None:
        """Handle game victory."""
        logger.info("🎉 VICTORY! Game Complete!")

    def mark_puzzle_completed(self, puzzle_id: str) -> None:
        """Mark a dimensional puzzle as completed."""
        self._dimension_puzzles_completed.add(puzzle_id)
        self._progress["puzzles_completed"].append(puzzle_id)
        logger.info(
            f"Dimensional puzzle {puzzle_id} completed. "
            f"Total: {len(self._dimension_puzzles_completed)}/5"
        )

    def is_zone_complete(self) -> bool:
        """Check if zone is complete."""
        puzzles_done = len(self._dimension_puzzles_completed) >= 4
        rifts_done = len(self._rifts_stabilized) >= 3
        boss_done = "boss_final_titan" in self._progress.get("bosses_defeated", [])
        return puzzles_done and rifts_done and boss_done

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        puzzle_progress = len(self._dimension_puzzles_completed) / 5.0
        rift_progress = len(self._rifts_stabilized) / 4.0
        boss_progress = (
            1.0
            if "boss_final_titan" in self._progress.get("bosses_defeated", [])
            else 0.0
        )

        from .interfaces import ElementType

        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        return (
            puzzle_progress * 0.3
            + rift_progress * 0.2
            + boss_progress * 0.4
            + collectible_progress * 0.1
        ) * 100

"""
Volcanic Ridge - Zone 5 Implementation.

Volcanic environment zone featuring environmental hazards,
heat-based puzzles, and lava navigation challenges.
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


class VolcanicRidge(ZoneBase):
    """
    Volcanic Ridge zone implementation.

    Features:
    - Environmental heat hazards
    - Lava flow navigation
    - Heat-based puzzles
    - Fire-resistant collectibles
    - Volcanic landscape
    """

    ZONE_ID = "volcanic_ridge"
    ZONE_WIDTH = 3800
    ZONE_HEIGHT = 3200

    def __init__(self):
        """Initialize Volcanic Ridge zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Volcanic Ridge",
            description="Active volcano with heat-based challenges",
            difficulty=6,
            recommended_level=6,
            estimated_time_minutes=28,
            required_abilities=[
                "heat_resistance",
                "lava_navigation",
            ],
            unlocked_by="coastal_city",
            tags={"hazard", "environmental", "heat", "challenge"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Volcanic color scheme
        background_color = (40, 20, 10)  # Dark red-brown

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._heat_puzzles_completed = set()

        logger.info("Volcanic Ridge zone initialized")

    async def _load_background(self) -> None:
        """Load volcanic background."""
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)

        # Add volcanic rocks
        self._add_volcanic_terrain()

        # Add lava flows
        self._add_lava_flows()

        # Add smoke and effects
        self._add_volcanic_effects()

        await asyncio.sleep(0)
        logger.info("Volcanic Ridge background loaded")

    def _add_volcanic_terrain(self) -> None:
        """Add volcanic rock formations."""
        if not self._background_surface:
            return

        rock_color = (60, 30, 20)
        # Jagged rock patterns
        for _ in range(80):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            size = random.randint(30, 100)
            points = [
                (x, y),
                (x + size, y + random.randint(-20, 20)),
                (x + size // 2, y + size),
            ]
            pygame.draw.polygon(self._background_surface, rock_color, points)

    def _add_lava_flows(self) -> None:
        """Add lava flow patterns."""
        if not self._background_surface:
            return

        lava_colors = [(255, 100, 0), (255, 50, 0), (200, 0, 0)]

        # Create lava rivers
        lava_paths = [
            [(200, 200), (400, 800), (300, 1400), (500, 2000)],
            [(3000, 400), (2800, 1000), (3000, 1600), (2700, 2400)],
            [(1500, 100), (1600, 800), (1400, 1500), (1800, 2200)],
        ]

        for path in lava_paths:
            color = random.choice(lava_colors)
            for i in range(len(path) - 1):
                pygame.draw.line(
                    self._background_surface,
                    color,
                    path[i],
                    path[i + 1],
                    60,
                )

    def _add_volcanic_effects(self) -> None:
        """Add smoke and volcanic effects."""
        if not self._background_surface:
            return

        smoke_color = (80, 70, 60)
        # Smoke patches
        for _ in range(40):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            radius = random.randint(15, 40)
            pygame.draw.circle(self._background_surface, smoke_color, (x, y), radius)

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        self._create_spawn_points()
        self._create_heat_puzzles()
        self._create_npcs()
        self._create_collectibles()
        self._create_navigation_nodes()
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Volcanic Ridge elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        spawns = [
            ("spawn_base_camp", (1900, 3000)),
            ("spawn_lower_ridge", (1000, 2200)),
            ("spawn_mid_caldera", (2500, 1600)),
            ("spawn_summit_approach", (1800, 800)),
        ]

        for spawn_id, position in spawns:
            spawn = SpawnPoint(
                element_id=spawn_id,
                position=position,
                spawn_type="player",
                facing_direction=270,  # Facing up
            )
            self.add_element(spawn)

        logger.debug(f"Created {len(spawns)} spawn points")

    def _create_heat_puzzles(self) -> None:
        """Create heat and lava-based puzzles."""
        puzzles = [
            {
                "id": "lava_bridge",
                "position": (1000, 2600),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Lava Bridge Controls",
            },
            {
                "id": "heat_vents",
                "position": (2800, 2000),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Pressure Vent System",
            },
            {
                "id": "magma_chamber",
                "position": (1200, 1400),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Magma Chamber Lock",
            },
            {
                "id": "volcano_core",
                "position": (1900, 400),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Volcanic Core Stabilizer",
            },
        ]

        for puzzle in puzzles:
            puzzle_obj = InteractiveObject(
                element_id=f"puzzle_{puzzle['id']}",
                position=puzzle["position"],
                interaction_type="puzzle",
                interaction_text=f"Activate {puzzle['description']}",
                on_interact=lambda pid=puzzle["id"]: self._start_heat(pid),
                width=128,
                height=128,
            )
            self.add_element(puzzle_obj)

            # Add hazard area trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{puzzle['id']}_hazard",
                position=(
                    puzzle["position"][0] - 150,
                    puzzle["position"][1] - 150,
                ),
                width=400,
                height=400,
                trigger_type="event",
                on_enter=lambda pid=puzzle["id"]: self._on_hazard_enter(pid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug(f"Created {len(puzzles)} heat puzzles")

    def _create_npcs(self) -> None:
        """Create NPCs in the volcanic area."""
        npcs = [
            ("npc_geologist", (1800, 2900), "Field Geologist"),
            ("npc_fire_shaman", (2900, 1800), "Fire Shaman"),
            ("npc_volcano_guardian", (1900, 600), "Volcano Guardian"),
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
        """Create heat-resistant collectibles."""
        # Obsidian shards
        obsidian_positions = [
            (800, 2800),
            (1400, 2400),
            (2200, 2200),
            (2900, 1900),
            (1000, 1600),
            (2600, 1400),
            (1600, 1000),
            (2200, 600),
        ]

        for i, (x, y) in enumerate(obsidian_positions):
            collectible = Collectible(
                element_id=f"collectible_obsidian_{i}",
                position=(x, y),
                collectible_type="obsidian",
                value=25.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        # Heat crystals
        crystal_positions = [
            (500, 2600),
            (3200, 2400),
            (700, 1200),
            (3000, 800),
        ]

        for i, (x, y) in enumerate(crystal_positions):
            collectible = Collectible(
                element_id=f"collectible_heat_crystal_{i}",
                position=(x, y),
                collectible_type="heat_crystal",
                value=35.0,
                respawn_time=45.0,
            )
            self.add_element(collectible)

        # Phoenix feathers (rare)
        feather_positions = [
            (100, 3100),
            (3700, 100),
            (1900, 200),
        ]

        for i, (x, y) in enumerate(feather_positions):
            collectible = Collectible(
                element_id=f"collectible_feather_{i}",
                position=(x, y),
                collectible_type="phoenix_feather",
                value=100.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        total = (
            len(obsidian_positions) + len(crystal_positions) + len(feather_positions)
        )
        logger.debug(f"Created {total} collectibles")

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints through volcanic terrain."""
        nav_nodes = [
            ("nav_base_camp", (1900, 3000)),
            ("nav_lower_path", (1000, 2600)),
            ("nav_bridge_approach", (1000, 2200)),
            ("nav_east_ridge", (2500, 2000)),
            ("nav_vent_area", (2800, 1800)),
            ("nav_caldera_edge", (1900, 1600)),
            ("nav_magma_chamber", (1200, 1400)),
            ("nav_upper_ridge", (2200, 1000)),
            ("nav_summit_path", (1800, 800)),
            ("nav_volcano_core", (1900, 400)),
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
        # Lava hazard zones
        hazard_zones = [
            ("lava_flow_1", (200, 500, 200, 1500)),
            ("lava_flow_2", (2700, 800, 200, 1600)),
        ]

        for name, (x, y, w, h) in hazard_zones:
            trigger = ZoneTrigger(
                element_id=f"trigger_hazard_{name}",
                position=(x, y),
                width=w,
                height=h,
                trigger_type="event",
                on_enter=lambda hn=name: self._on_lava_enter(hn),
                one_time=False,
            )
            self.add_element(trigger)

        # Exit trigger
        exit_trigger = ZoneTrigger(
            element_id="trigger_zone_exit",
            position=(1700, 100),
            width=400,
            height=200,
            trigger_type="transition",
            on_enter=self._on_zone_exit,
            one_time=False,
        )
        self.add_element(exit_trigger)

        logger.debug("Created zone triggers")

    def _start_heat(self, puzzle_id: str) -> None:
        """Start a heat-based puzzle."""
        logger.info(f"Starting heat puzzle: {puzzle_id}")

    def _on_hazard_enter(self, puzzle_id: str) -> None:
        """Handle entering a hazard area."""
        logger.info(f"Entered hazard area: {puzzle_id}")

    def _talk_to_npc(self, npc_id: str) -> None:
        """Handle NPC interaction."""
        logger.info(f"Talking to NPC: {npc_id}")
        if npc_id not in self._progress.get("npcs_met", []):
            self._progress.setdefault("npcs_met", []).append(npc_id)

    def _on_lava_enter(self, hazard_name: str) -> None:
        """Handle entering lava hazard."""
        logger.info(f"Entered lava hazard: {hazard_name}")

    def _on_zone_exit(self) -> None:
        """Handle zone exit."""
        logger.info("Player reached Volcanic Ridge exit")

    def mark_puzzle_completed(self, puzzle_id: str) -> None:
        """Mark a heat puzzle as completed."""
        self._heat_puzzles_completed.add(puzzle_id)
        self._progress["puzzles_completed"].append(puzzle_id)
        logger.info(
            f"Heat puzzle {puzzle_id} completed. "
            f"Total: {len(self._heat_puzzles_completed)}/4"
        )

    def is_zone_complete(self) -> bool:
        """Check if all required puzzles are completed."""
        return len(self._heat_puzzles_completed) >= 3  # 3 of 4 required

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        puzzle_progress = len(self._heat_puzzles_completed) / 4.0

        from .interfaces import ElementType

        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        return (puzzle_progress * 0.7 + collectible_progress * 0.3) * 100

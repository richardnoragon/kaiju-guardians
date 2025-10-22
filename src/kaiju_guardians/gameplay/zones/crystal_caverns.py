"""
Crystal Caverns - Zone 2 Implementation.

Underground cavern zone featuring light refraction puzzles,
crystal formations, and bioluminescent exploration.
"""

import asyncio
import logging
import random
from typing import Tuple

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


class CrystalCaverns(ZoneBase):
    """
    Crystal Caverns zone implementation.

    Features:
    - Light refraction and mirror puzzles
    - Crystal formations and collectibles
    - Bioluminescent cave environment
    - Underground exploration paths
    - Ancient crystal guardians
    """

    ZONE_ID = "crystal_caverns"
    ZONE_WIDTH = 3600
    ZONE_HEIGHT = 2800

    def __init__(self):
        """Initialize Crystal Caverns zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Crystal Caverns",
            description="Underground caverns filled with mysterious crystals",
            difficulty=4,
            recommended_level=3,
            estimated_time_minutes=25,
            required_abilities=["light_manipulation"],
            unlocked_by="temple_of_titans",
            tags={"puzzle", "exploration", "underground", "light"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Dark cavern color scheme with blue crystals
        background_color = (15, 20, 35)  # Deep blue-black

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._puzzles_completed = set()
        self._crystals_activated = set()

        logger.info("Crystal Caverns zone initialized")

    async def _load_background(self) -> None:
        """Load cavern background with crystal formations."""
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)

        # Add cave wall texture
        self._add_cave_walls()

        # Add crystal formations
        self._add_crystal_formations()

        # Add bioluminescent effects
        self._add_bioluminescence()

        await asyncio.sleep(0)
        logger.info("Crystal Caverns background loaded")

    def _add_cave_walls(self) -> None:
        """Add cave wall patterns."""
        if not self._background_surface:
            return

        wall_color = (25, 30, 45)
        # Irregular rock patterns
        for _ in range(100):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            radius = random.randint(5, 20)
            pygame.draw.circle(self._background_surface, wall_color, (x, y), radius)

    def _add_crystal_formations(self) -> None:
        """Add glowing crystal formations to background."""
        if not self._background_surface:
            return

        crystal_colors = [(100, 150, 255), (150, 200, 255), (80, 120, 200)]
        crystal_positions = [
            (200, 400),
            (800, 300),
            (1400, 500),
            (2000, 400),
            (2600, 600),
            (600, 1200),
            (1600, 1400),
            (2800, 2000),
        ]

        for x, y in crystal_positions:
            color = random.choice(crystal_colors)
            # Draw crystal cluster
            pygame.draw.polygon(
                self._background_surface,
                color,
                [(x, y), (x + 30, y - 60), (x + 60, y)],
            )
            # Glow effect (lighter inner crystal)
            lighter_color = tuple(min(c + 50, 255) for c in color)
            pygame.draw.polygon(
                self._background_surface,
                lighter_color,
                [(x + 15, y), (x + 30, y - 40), (x + 45, y)],
            )

    def _add_bioluminescence(self) -> None:
        """Add bioluminescent patches."""
        if not self._background_surface:
            return

        glow_color = (50, 255, 150)
        for _ in range(50):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            radius = random.randint(3, 8)
            pygame.draw.circle(self._background_surface, glow_color, (x, y), radius)

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        self._create_spawn_points()
        self._create_light_puzzles()
        self._create_npcs()
        self._create_collectibles()
        self._create_navigation_nodes()
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Crystal Caverns elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        spawns = [
            ("spawn_entrance", (300, 400)),
            ("spawn_crystal_chamber", (1200, 800)),
            ("spawn_refraction_hall", (2000, 1200)),
            ("spawn_deep_cavern", (2800, 2000)),
        ]

        for spawn_id, position in spawns:
            spawn = SpawnPoint(
                element_id=spawn_id,
                position=position,
                spawn_type="player",
                facing_direction=90,
            )
            self.add_element(spawn)

        logger.debug(f"Created {len(spawns)} spawn points")

    def _create_light_puzzles(self) -> None:
        """Create light refraction puzzles."""
        puzzles = [
            {
                "id": "mirror_puzzle_1",
                "position": (800, 600),
                "difficulty": PuzzleDifficulty.EASY,
                "description": "Mirror Chamber",
            },
            {
                "id": "refraction_puzzle_1",
                "position": (1600, 1000),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Refraction Hall",
            },
            {
                "id": "prism_puzzle_1",
                "position": (2400, 1600),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Prism Sanctuary",
            },
            {
                "id": "crystal_matrix",
                "position": (3000, 2200),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Crystal Matrix",
            },
        ]

        for puzzle in puzzles:
            puzzle_obj = InteractiveObject(
                element_id=f"puzzle_{puzzle['id']}",
                position=puzzle["position"],
                interaction_type="puzzle",
                interaction_text=f"Solve {puzzle['description']}",
                on_interact=lambda pid=puzzle["id"]: self._start_light_puzzle(pid),
                width=128,
                height=128,
            )
            self.add_element(puzzle_obj)

            # Add chamber trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{puzzle['id']}_enter",
                position=(puzzle["position"][0] - 150, puzzle["position"][1] - 150),
                width=450,
                height=450,
                trigger_type="event",
                on_enter=lambda pid=puzzle["id"]: self._on_puzzle_area_enter(pid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug(f"Created {len(puzzles)} light puzzles")

    def _create_npcs(self) -> None:
        """Create NPCs in the caverns."""
        npcs = [
            ("npc_crystal_keeper", (400, 500), "Crystal Keeper"),
            ("npc_cave_explorer", (1400, 900), "Lost Explorer"),
            ("npc_ancient_guardian", (2800, 2100), "Ancient Crystal Guardian"),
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
        """Create crystal collectibles throughout the caverns."""
        # Crystal shards
        crystal_positions = [
            (400, 600),
            (700, 500),
            (1000, 800),
            (1300, 700),
            (1600, 900),
            (1900, 1100),
            (2200, 1300),
            (2500, 1500),
            (2800, 1700),
            (3100, 1900),
            (500, 1400),
            (1100, 1600),
        ]

        for i, (x, y) in enumerate(crystal_positions):
            collectible = Collectible(
                element_id=f"collectible_crystal_{i}",
                position=(x, y),
                collectible_type="crystal",
                value=15.0,
                respawn_time=60.0,
            )
            self.add_element(collectible)

        # Energy orbs in hidden areas
        energy_positions = [
            (200, 2600),
            (3200, 400),
            (1800, 2400),
            (1200, 1200),
        ]

        for i, (x, y) in enumerate(energy_positions):
            collectible = Collectible(
                element_id=f"collectible_energy_{i}",
                position=(x, y),
                collectible_type="energy",
                value=20.0,
                respawn_time=0.0,  # One-time
            )
            self.add_element(collectible)

        # Rare gems (secrets)
        gem_positions = [
            (100, 100),
            (3400, 2700),
            (1800, 100),
        ]

        for i, (x, y) in enumerate(gem_positions):
            collectible = Collectible(
                element_id=f"collectible_gem_{i}",
                position=(x, y),
                collectible_type="gem",
                value=50.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        logger.debug(
            f"Created {len(crystal_positions) + len(energy_positions) + len(gem_positions)} collectibles"
        )

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints through caverns."""
        nav_nodes = [
            ("nav_entrance", (300, 400)),
            ("nav_crystal_path_1", (600, 600)),
            ("nav_mirror_chamber", (800, 600)),
            ("nav_crystal_path_2", (1200, 800)),
            ("nav_refraction_approach", (1600, 1000)),
            ("nav_deep_tunnel", (2000, 1200)),
            ("nav_prism_approach", (2400, 1600)),
            ("nav_final_chamber", (2800, 2000)),
            ("nav_crystal_matrix", (3000, 2200)),
            ("nav_secret_path_1", (200, 2600)),
            ("nav_secret_path_2", (3200, 400)),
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
        # Exit trigger
        exit_trigger = ZoneTrigger(
            element_id="trigger_zone_exit",
            position=(3200, 2400),
            width=200,
            height=200,
            trigger_type="transition",
            on_enter=self._on_zone_exit,
            one_time=False,
        )
        self.add_element(exit_trigger)

        # Secret area triggers
        secret_triggers = [
            ("trigger_secret_1", (150, 50, 100, 100)),
            ("trigger_secret_2", (3350, 2650, 100, 100)),
        ]

        for trigger_id, (x, y, w, h) in secret_triggers:
            trigger = ZoneTrigger(
                element_id=trigger_id,
                position=(x, y),
                width=w,
                height=h,
                trigger_type="event",
                on_enter=lambda tid=trigger_id: self._on_secret_found(tid),
                one_time=True,
            )
            self.add_element(trigger)

        logger.debug("Created zone triggers")

    def _start_light_puzzle(self, puzzle_id: str) -> None:
        """Start a light refraction puzzle."""
        logger.info(f"Starting light puzzle: {puzzle_id}")

    def _on_puzzle_area_enter(self, puzzle_id: str) -> None:
        """Handle entering a puzzle area."""
        logger.info(f"Entered puzzle area: {puzzle_id}")

    def _talk_to_npc(self, npc_id: str) -> None:
        """Handle NPC interaction."""
        logger.info(f"Talking to NPC: {npc_id}")
        if npc_id not in self._progress.get("npcs_met", []):
            self._progress.setdefault("npcs_met", []).append(npc_id)

    def _on_zone_exit(self) -> None:
        """Handle zone exit."""
        logger.info("Player reached Crystal Caverns exit")

    def _on_secret_found(self, trigger_id: str) -> None:
        """Handle secret area discovery."""
        logger.info(f"Secret area discovered: {trigger_id}")
        if trigger_id not in self._progress.get("secrets_discovered", []):
            self._progress.setdefault("secrets_discovered", []).append(trigger_id)

    def mark_puzzle_completed(self, puzzle_id: str) -> None:
        """Mark a puzzle as completed."""
        self._puzzles_completed.add(puzzle_id)
        self._progress["puzzles_completed"].append(puzzle_id)
        logger.info(
            f"Puzzle {puzzle_id} completed. Total: {len(self._puzzles_completed)}/4"
        )

    def is_zone_complete(self) -> bool:
        """Check if all required puzzles are completed."""
        return len(self._puzzles_completed) >= 3  # 3 of 4 required

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        puzzle_progress = len(self._puzzles_completed) / 4.0

        from .interfaces import ElementType

        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        secrets_progress = len(self._progress.get("secrets_discovered", [])) / 2.0

        return (
            puzzle_progress * 0.6 + collectible_progress * 0.3 + secrets_progress * 0.1
        ) * 100

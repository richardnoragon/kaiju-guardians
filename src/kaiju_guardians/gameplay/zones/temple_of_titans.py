"""
Temple of Titans - First Zone Implementation.

Ancient jungle temple zone featuring pattern recognition puzzles,
environmental exploration, and NPC interactions.
"""

import asyncio
import logging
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


class TempleOfTitans(ZoneBase):
    """
    Temple of Titans zone implementation.

    Features:
    - 3 puzzle chambers with pattern recognition puzzles
    - Elder Titan NPC guide
    - Ancient jungle temple environment
    - Collectibles and secrets throughout
    - Multiple navigation paths
    """

    ZONE_ID = "temple_of_titans"
    ZONE_WIDTH = 3200
    ZONE_HEIGHT = 2400

    def __init__(self):
        """Initialize Temple of Titans zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Temple of Titans",
            description="Ancient jungle temple with mysterious puzzles",
            difficulty=3,
            recommended_level=1,
            estimated_time_minutes=20,
            required_abilities=[],
            unlocked_by=None,  # Starting zone
            tags={"puzzle", "exploration", "tutorial"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Jungle temple color scheme
        background_color = (40, 60, 40)  # Dark green

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._puzzles_completed = set()

        logger.info("Temple of Titans zone initialized")

    async def _load_background(self) -> None:
        """Load temple background assets."""
        # Create layered background
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))

        # Base color
        self._background_surface.fill(self._background_color)

        # Add stone texture pattern (simple grid)
        stone_color = (50, 70, 50)
        for x in range(0, width, 100):
            pygame.draw.line(
                self._background_surface, stone_color, (x, 0), (x, height), 1
            )
        for y in range(0, height, 100):
            pygame.draw.line(
                self._background_surface, stone_color, (0, y), (width, y), 1
            )

        # Add temple decorations
        self._add_temple_decorations()

        await asyncio.sleep(0)  # Yield to event loop
        logger.info("Temple background loaded")

    def _add_temple_decorations(self) -> None:
        """Add decorative temple elements to background."""
        if not self._background_surface:
            return

        # Add stone pillars
        pillar_color = (60, 80, 60)
        pillar_positions = [
            (400, 300),
            (800, 300),
            (1200, 300),
            (400, 1200),
            (800, 1200),
            (1200, 1200),
            (400, 2100),
            (800, 2100),
            (1200, 2100),
        ]

        for x, y in pillar_positions:
            # Draw pillar rectangle
            pygame.draw.rect(self._background_surface, pillar_color, (x, y, 80, 200))
            # Pillar highlights
            pygame.draw.rect(self._background_surface, (70, 90, 70), (x, y, 80, 200), 2)

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        # Create spawn points
        self._create_spawn_points()

        # Create puzzle chambers
        self._create_puzzle_chambers()

        # Create NPCs
        self._create_npcs()

        # Create collectibles
        self._create_collectibles()

        # Create navigation nodes
        self._create_navigation_nodes()

        # Create zone triggers
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Temple elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        # Main entrance spawn
        entrance_spawn = SpawnPoint(
            element_id="spawn_entrance",
            position=(400, 200),
            spawn_type="player",
            facing_direction=90,  # Facing down
        )
        self.add_element(entrance_spawn)

        # Chamber spawn points
        chamber_spawns = [
            ("spawn_chamber1", (800, 600)),
            ("spawn_chamber2", (1600, 1200)),
            ("spawn_chamber3", (2400, 1800)),
        ]

        for spawn_id, position in chamber_spawns:
            spawn = SpawnPoint(
                element_id=spawn_id,
                position=position,
                spawn_type="player",
                facing_direction=0,
            )
            self.add_element(spawn)

        logger.debug("Created 4 spawn points")

    def _create_puzzle_chambers(self) -> None:
        """Create three puzzle chambers with pattern recognition puzzles."""
        chambers = [
            {
                "id": "chamber1",
                "position": (600, 400),
                "difficulty": PuzzleDifficulty.TUTORIAL,
                "description": "Chamber of Awakening",
            },
            {
                "id": "chamber2",
                "position": (1400, 1000),
                "difficulty": PuzzleDifficulty.EASY,
                "description": "Chamber of Wisdom",
            },
            {
                "id": "chamber3",
                "position": (2200, 1600),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Chamber of Mastery",
            },
        ]

        for chamber in chambers:
            # Create puzzle interface object
            puzzle_obj = InteractiveObject(
                element_id=f"puzzle_{chamber['id']}",
                position=chamber["position"],
                interaction_type="puzzle",
                interaction_text=f"Solve {chamber['description']}",
                on_interact=lambda cid=chamber["id"]: self._start_puzzle(cid),
                width=128,
                height=128,
            )
            self.add_element(puzzle_obj)

            # Add chamber entrance trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{chamber['id']}_enter",
                position=(chamber["position"][0] - 100, chamber["position"][1] - 100),
                width=400,
                height=400,
                trigger_type="event",
                on_enter=lambda cid=chamber["id"]: self._on_chamber_enter(cid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug("Created 3 puzzle chambers")

    def _create_npcs(self) -> None:
        """Create NPCs in the zone."""
        # Elder Titan guide at entrance
        elder_titan = InteractiveObject(
            element_id="npc_elder_titan",
            position=(500, 300),
            interaction_type="npc",
            interaction_text="Speak with Elder Titan",
            on_interact=self._talk_to_elder,
            width=64,
            height=64,
        )
        self.add_element(elder_titan)

        logger.debug("Created 1 NPC")

    def _create_collectibles(self) -> None:
        """Create collectible items throughout the zone."""
        # Energy orbs scattered around
        collectible_positions = [
            (300, 500, "energy"),
            (700, 800, "energy"),
            (1100, 1100, "energy"),
            (1500, 1400, "energy"),
            (1900, 1700, "energy"),
            (2300, 2000, "energy"),
            # Health pickups
            (600, 600, "health"),
            (1400, 1200, "health"),
            (2200, 1800, "health"),
            # Secret coins
            (200, 2200, "coin"),
            (2800, 400, "coin"),
            (1600, 2300, "coin"),
        ]

        for i, (x, y, ctype) in enumerate(collectible_positions):
            collectible = Collectible(
                element_id=f"collectible_{ctype}_{i}",
                position=(x, y),
                collectible_type=ctype,
                value=10.0 if ctype == "energy" else 25.0,
                respawn_time=30.0 if ctype != "coin" else 0.0,
            )
            self.add_element(collectible)

        logger.debug(f"Created {len(collectible_positions)} collectibles")

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints."""
        # Create path through temple
        nav_nodes = [
            ("nav_entrance", (400, 200)),
            ("nav_chamber1_approach", (600, 400)),
            ("nav_chamber1_exit", (900, 400)),
            ("nav_hallway1", (1200, 800)),
            ("nav_chamber2_approach", (1400, 1000)),
            ("nav_chamber2_exit", (1700, 1000)),
            ("nav_hallway2", (2000, 1400)),
            ("nav_chamber3_approach", (2200, 1600)),
            ("nav_chamber3_exit", (2500, 1600)),
            ("nav_exit", (2800, 2200)),
        ]

        for i, (node_id, position) in enumerate(nav_nodes):
            node = NavigationNode(
                element_id=node_id,
                position=position,
                connections=[nav_nodes[i + 1][0] if i < len(nav_nodes) - 1 else ""],
                node_type="waypoint",
            )
            self.add_element(node)

        logger.debug(f"Created {len(nav_nodes)} navigation nodes")

    def _create_triggers(self) -> None:
        """Create zone triggers for events."""
        # Exit trigger
        exit_trigger = ZoneTrigger(
            element_id="trigger_zone_exit",
            position=(2700, 2100),
            width=200,
            height=200,
            trigger_type="transition",
            on_enter=self._on_zone_exit,
            one_time=False,
        )
        self.add_element(exit_trigger)

        logger.debug("Created zone triggers")

    def _start_puzzle(self, chamber_id: str) -> None:
        """Start a puzzle in the specified chamber."""
        logger.info(f"Starting puzzle in {chamber_id}")
        # This would integrate with puzzle system
        # For now, just log the event

    def _on_chamber_enter(self, chamber_id: str) -> None:
        """Handle entering a puzzle chamber."""
        logger.info(f"Entered {chamber_id}")
        # Could trigger music change, lighting effects, etc.

    def _talk_to_elder(self) -> None:
        """Handle interaction with Elder Titan."""
        logger.info("Talking to Elder Titan")
        # Would trigger dialogue system

    def _on_zone_exit(self) -> None:
        """Handle reaching zone exit."""
        logger.info("Player reached zone exit")
        # Would trigger zone transition

    def mark_puzzle_completed(self, chamber_id: str) -> None:
        """Mark a puzzle chamber as completed."""
        self._puzzles_completed.add(chamber_id)
        self._progress["puzzles_completed"].append(chamber_id)
        logger.info(
            f"Puzzle {chamber_id} completed. "
            f"Total: {len(self._puzzles_completed)}/3"
        )

    def is_zone_complete(self) -> bool:
        """Check if all puzzles are completed."""
        return len(self._puzzles_completed) >= 3

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        puzzle_progress = len(self._puzzles_completed) / 3.0

        # Count collectibles found
        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        # Weighted average
        return (puzzle_progress * 0.7 + collectible_progress * 0.3) * 100

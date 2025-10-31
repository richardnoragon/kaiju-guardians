"""
Titan Arena - Zone 6 Implementation.

Combat-puzzle hybrid zone featuring boss encounters,
arena challenges, and combat-based progression.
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


class TitanArena(ZoneBase):
    """
    Titan Arena zone implementation.

    Features:
    - Boss encounters with puzzle mechanics
    - Arena combat challenges
    - Combat-based progression
    - Titan battle collectibles
    - Grand arena environment
    """

    ZONE_ID = "titan_arena"
    ZONE_WIDTH = 3600
    ZONE_HEIGHT = 3600

    def __init__(self):
        """Initialize Titan Arena zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Titan Arena",
            description="Ancient arena where combat meets puzzle-solving",
            difficulty=7,
            recommended_level=7,
            estimated_time_minutes=35,
            required_abilities=[
                "combat_mastery",
                "tactical_analysis",
            ],
            unlocked_by="volcanic_ridge",
            tags={"combat", "puzzle", "boss", "arena", "challenge"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Arena color scheme
        background_color = (50, 45, 40)  # Stone grey

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._arena_challenges_completed = set()
        self._bosses_defeated = set()

        logger.info("Titan Arena zone initialized")

    async def _load_background(self) -> None:
        """Load arena background."""
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)

        # Add arena structure
        self._add_arena_structure()

        # Add combat zones
        self._add_combat_zones()

        # Add spectator areas
        self._add_spectator_effects()

        await asyncio.sleep(0)
        logger.info("Titan Arena background loaded")

    def _add_arena_structure(self) -> None:
        """Add main arena structure."""
        if not self._background_surface:
            return

        # Outer walls
        wall_color = (70, 65, 60)
        pygame.draw.rect(
            self._background_surface,
            wall_color,
            (100, 100, int(self._bounds.width) - 200, 50),
        )
        pygame.draw.rect(
            self._background_surface,
            wall_color,
            (100, int(self._bounds.height) - 150, int(self._bounds.width) - 200, 50),
        )
        pygame.draw.rect(
            self._background_surface,
            wall_color,
            (100, 100, 50, int(self._bounds.height) - 200),
        )
        pygame.draw.rect(
            self._background_surface,
            wall_color,
            (int(self._bounds.width) - 150, 100, 50, int(self._bounds.height) - 200),
        )

        # Central circle (main arena)
        center_x = int(self._bounds.width // 2)
        center_y = int(self._bounds.height // 2)
        pygame.draw.circle(
            self._background_surface,
            (60, 55, 50),
            (center_x, center_y),
            800,
            5,
        )

    def _add_combat_zones(self) -> None:
        """Add marked combat zones."""
        if not self._background_surface:
            return

        zone_color = (80, 70, 60)
        # Four quadrant zones
        quadrants = [
            (600, 600, 600, 600),
            (2400, 600, 600, 600),
            (600, 2400, 600, 600),
            (2400, 2400, 600, 600),
        ]

        for x, y, w, h in quadrants:
            pygame.draw.rect(self._background_surface, zone_color, (x, y, w, h), 3)

    def _add_spectator_effects(self) -> None:
        """Add spectator area effects."""
        if not self._background_surface:
            return

        # Torches around the arena
        torch_color = (255, 150, 0)
        for angle in range(0, 360, 30):
            import math

            radius = 1400
            center_x = int(self._bounds.width // 2)
            center_y = int(self._bounds.height // 2)
            x = center_x + int(radius * math.cos(math.radians(angle)))
            y = center_y + int(radius * math.sin(math.radians(angle)))
            pygame.draw.circle(self._background_surface, torch_color, (x, y), 15)

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        self._create_spawn_points()
        self._create_arena_challenges()
        self._create_boss_triggers()
        self._create_npcs()
        self._create_collectibles()
        self._create_navigation_nodes()
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Titan Arena elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        spawns = [
            ("spawn_entrance", (1800, 3200)),
            ("spawn_northwest_arena", (800, 800)),
            ("spawn_northeast_arena", (2800, 800)),
            ("spawn_southwest_arena", (800, 2800)),
            ("spawn_southeast_arena", (2800, 2800)),
            ("spawn_center", (1800, 1800)),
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

    def _create_arena_challenges(self) -> None:
        """Create combat-puzzle arena challenges."""
        challenges = [
            {
                "id": "combat_trial_tactics",
                "position": (900, 900),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Tactical Combat Trial",
            },
            {
                "id": "combat_trial_speed",
                "position": (2700, 900),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Speed Combat Trial",
            },
            {
                "id": "combat_trial_endurance",
                "position": (900, 2700),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Endurance Combat Trial",
            },
            {
                "id": "combat_trial_mastery",
                "position": (2700, 2700),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Mastery Combat Trial",
            },
        ]

        for challenge in challenges:
            challenge_obj = InteractiveObject(
                element_id=f"challenge_{challenge['id']}",
                position=challenge["position"],
                interaction_type="challenge",
                interaction_text=f"Begin {challenge['description']}",
                on_interact=lambda cid=challenge["id"]: self._start_challenge(cid),
                width=128,
                height=128,
            )
            self.add_element(challenge_obj)

            # Add challenge zone trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{challenge['id']}_zone",
                position=(
                    challenge["position"][0] - 250,
                    challenge["position"][1] - 250,
                ),
                width=600,
                height=600,
                trigger_type="event",
                on_enter=lambda cid=challenge["id"]: self._on_challenge_zone_enter(cid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug(f"Created {len(challenges)} arena challenges")

    def _create_boss_triggers(self) -> None:
        """Create boss encounter triggers."""
        bosses = [
            {
                "id": "mini_boss_north",
                "position": (1800, 600),
                "name": "Northern Titan",
            },
            {
                "id": "mini_boss_south",
                "position": (1800, 3000),
                "name": "Southern Titan",
            },
            {
                "id": "final_boss",
                "position": (1800, 1800),
                "name": "Arena Champion",
            },
        ]

        for boss in bosses:
            boss_obj = InteractiveObject(
                element_id=f"boss_{boss['id']}",
                position=boss["position"],
                interaction_type="boss",
                interaction_text=f"Challenge {boss['name']}",
                on_interact=lambda bid=boss["id"]: self._start_boss(bid),
                width=128,
                height=128,
            )
            self.add_element(boss_obj)

        logger.debug(f"Created {len(bosses)} boss encounters")

    def _create_npcs(self) -> None:
        """Create NPCs in the arena."""
        npcs = [
            ("npc_arena_master", (1800, 3300), "Arena Master"),
            ("npc_weapon_smith", (300, 1800), "Legendary Smith"),
            ("npc_champion_ghost", (3300, 1800), "Champion's Spirit"),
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
        """Create combat-related collectibles."""
        # Battle tokens
        token_positions = [
            (500, 500),
            (3100, 500),
            (500, 3100),
            (3100, 3100),
            (1800, 500),
            (500, 1800),
            (3100, 1800),
            (1800, 3100),
        ]

        for i, (x, y) in enumerate(token_positions):
            collectible = Collectible(
                element_id=f"collectible_battle_token_{i}",
                position=(x, y),
                collectible_type="battle_token",
                value=30.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        # Health orbs
        health_positions = [
            (1200, 1200),
            (2400, 1200),
            (1200, 2400),
            (2400, 2400),
        ]

        for i, (x, y) in enumerate(health_positions):
            collectible = Collectible(
                element_id=f"collectible_health_{i}",
                position=(x, y),
                collectible_type="health",
                value=50.0,
                respawn_time=30.0,
            )
            self.add_element(collectible)

        # Champion medals (secrets)
        medal_positions = [
            (200, 200),
            (3400, 200),
            (200, 3400),
        ]

        for i, (x, y) in enumerate(medal_positions):
            collectible = Collectible(
                element_id=f"collectible_medal_{i}",
                position=(x, y),
                collectible_type="champion_medal",
                value=150.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        total = len(token_positions) + len(health_positions) + len(medal_positions)
        logger.debug(f"Created {total} collectibles")

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints through the arena."""
        nav_nodes = [
            ("nav_entrance", (1800, 3200)),
            ("nav_south_approach", (1800, 2600)),
            ("nav_sw_quadrant", (900, 2700)),
            ("nav_se_quadrant", (2700, 2700)),
            ("nav_center", (1800, 1800)),
            ("nav_nw_quadrant", (900, 900)),
            ("nav_ne_quadrant", (2700, 900)),
            ("nav_north_approach", (1800, 1000)),
            ("nav_champion_stand", (1800, 600)),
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
        # Central arena trigger
        center_trigger = ZoneTrigger(
            element_id="trigger_central_arena",
            position=(1000, 1000),
            width=1600,
            height=1600,
            trigger_type="event",
            on_enter=self._on_central_arena_enter,
            one_time=False,
        )
        self.add_element(center_trigger)

        # Exit trigger (requires completion)
        exit_trigger = ZoneTrigger(
            element_id="trigger_zone_exit",
            position=(1600, 100),
            width=400,
            height=200,
            trigger_type="transition",
            on_enter=self._on_zone_exit,
            one_time=False,
        )
        self.add_element(exit_trigger)

        logger.debug("Created zone triggers")

    def _start_challenge(self, challenge_id: str) -> None:
        """Start an arena challenge."""
        logger.info(f"Starting arena challenge: {challenge_id}")

    def _on_challenge_zone_enter(self, challenge_id: str) -> None:
        """Handle entering a challenge zone."""
        logger.info(f"Entered challenge zone: {challenge_id}")

    def _start_boss(self, boss_id: str) -> None:
        """Start a boss encounter."""
        logger.info(f"Starting boss encounter: {boss_id}")

    def _talk_to_npc(self, npc_id: str) -> None:
        """Handle NPC interaction."""
        logger.info(f"Talking to NPC: {npc_id}")
        if npc_id not in self._progress.get("npcs_met", []):
            self._progress.setdefault("npcs_met", []).append(npc_id)

    def _on_central_arena_enter(self) -> None:
        """Handle entering the central arena."""
        logger.info("Entered central arena")

    def _on_zone_exit(self) -> None:
        """Handle zone exit."""
        logger.info("Player reached Titan Arena exit")

    def mark_challenge_completed(self, challenge_id: str) -> None:
        """Mark an arena challenge as completed."""
        self._arena_challenges_completed.add(challenge_id)
        self._progress["puzzles_completed"].append(challenge_id)
        logger.info(
            f"Arena challenge {challenge_id} completed. "
            f"Total: {len(self._arena_challenges_completed)}/4"
        )

    def mark_boss_defeated(self, boss_id: str) -> None:
        """Mark a boss as defeated."""
        self._bosses_defeated.add(boss_id)
        if "bosses_defeated" not in self._progress:
            self._progress["bosses_defeated"] = []
        self._progress["bosses_defeated"].append(boss_id)
        logger.info(
            f"Boss {boss_id} defeated. " f"Total: {len(self._bosses_defeated)}/3"
        )

    def is_zone_complete(self) -> bool:
        """Check if zone is complete."""
        challenges_done = len(self._arena_challenges_completed) >= 3
        bosses_done = len(self._bosses_defeated) >= 2
        return challenges_done and bosses_done

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        challenge_progress = len(self._arena_challenges_completed) / 4.0
        boss_progress = len(self._bosses_defeated) / 3.0

        from .interfaces import ElementType

        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        return (
            challenge_progress * 0.4 + boss_progress * 0.4 + collectible_progress * 0.2
        ) * 100

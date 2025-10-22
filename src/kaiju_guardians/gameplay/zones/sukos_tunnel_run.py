"""
Suko's Tunnel Run - Zone 3 Implementation.

High-speed tunnel zone focusing on reflexes, timing, and speed challenges.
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


class SukosTunnelRun(ZoneBase):
    """
    Suko's Tunnel Run zone implementation.

    Features:
    - High-speed tunnel sections with obstacles
    - Time trial challenges
    - Reflex-based puzzles
    - Speed boost collectibles
    - Suko's signature underground racing track
    """

    ZONE_ID = "sukos_tunnel_run"
    ZONE_WIDTH = 4800
    ZONE_HEIGHT = 2400

    def __init__(self):
        """Initialize Suko's Tunnel Run zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Suko's Tunnel Run",
            description="High-speed underground tunnels testing reflexes and timing",
            difficulty=5,
            recommended_level=4,
            estimated_time_minutes=18,
            required_abilities=["speed_boost", "quick_dodge"],
            unlocked_by="crystal_caverns",
            tags={"speed", "reflexes", "timed", "racing"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Dark tunnel with orange/red accents
        background_color = (20, 15, 10)  # Very dark brown

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._time_trials_completed = set()
        self._best_times = {}

        logger.info("Suko's Tunnel Run zone initialized")

    async def _load_background(self) -> None:
        """Load tunnel background."""
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)

        # Add tunnel walls
        self._add_tunnel_walls()

        # Add speed lines
        self._add_speed_effects()

        # Add hazard markers
        self._add_hazard_markers()

        await asyncio.sleep(0)
        logger.info("Suko's Tunnel Run background loaded")

    def _add_tunnel_walls(self) -> None:
        """Add tunnel wall patterns."""
        if not self._background_surface:
            return

        wall_color = (35, 25, 15)
        # Horizontal tunnel effect
        for y in range(0, int(self._bounds.height), 200):
            pygame.draw.line(
                self._background_surface,
                wall_color,
                (0, y),
                (int(self._bounds.width), y),
                3,
            )

        # Vertical support beams
        for x in range(0, int(self._bounds.width), 400):
            pygame.draw.rect(
                self._background_surface,
                (45, 35, 25),
                (x, 0, 20, int(self._bounds.height)),
            )

    def _add_speed_effects(self) -> None:
        """Add speed lines for motion effect."""
        if not self._background_surface:
            return

        speed_color = (100, 50, 0)
        for _ in range(200):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            length = random.randint(30, 100)
            pygame.draw.line(
                self._background_surface,
                speed_color,
                (x, y),
                (x + length, y),
                1,
            )

    def _add_hazard_markers(self) -> None:
        """Add hazard warning markers."""
        if not self._background_surface:
            return

        hazard_color = (255, 100, 0)
        hazard_positions = [
            800,
            1600,
            2400,
            3200,
            4000,
        ]

        for x in hazard_positions:
            # Hazard stripes
            for i in range(5):
                y = 100 + i * 400
                pygame.draw.polygon(
                    self._background_surface,
                    hazard_color,
                    [(x, y), (x + 50, y), (x + 50, y + 50)],
                )

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        self._create_spawn_points()
        self._create_time_trials()
        self._create_obstacles()
        self._create_collectibles()
        self._create_navigation_nodes()
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Suko's Tunnel Run elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        spawns = [
            ("spawn_start", (200, 1200)),
            ("spawn_checkpoint_1", (1200, 1200)),
            ("spawn_checkpoint_2", (2400, 1200)),
            ("spawn_checkpoint_3", (3600, 1200)),
        ]

        for spawn_id, position in spawns:
            spawn = SpawnPoint(
                element_id=spawn_id,
                position=position,
                spawn_type="player",
                facing_direction=0,  # Facing right
            )
            self.add_element(spawn)

        logger.debug(f"Created {len(spawns)} spawn points")

    def _create_time_trials(self) -> None:
        """Create time trial challenges."""
        trials = [
            {
                "id": "trial_sprint_1",
                "position": (400, 1200),
                "difficulty": PuzzleDifficulty.EASY,
                "description": "Sprint Trial",
                "target_time": 15.0,
            },
            {
                "id": "trial_obstacle_course",
                "position": (1600, 1200),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Obstacle Course",
                "target_time": 25.0,
            },
            {
                "id": "trial_reflex_gauntlet",
                "position": (2800, 1200),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Reflex Gauntlet",
                "target_time": 30.0,
            },
            {
                "id": "trial_final_dash",
                "position": (4000, 1200),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Final Dash",
                "target_time": 20.0,
            },
        ]

        for trial in trials:
            trial_obj = InteractiveObject(
                element_id=f"trial_{trial['id']}",
                position=trial["position"],
                interaction_type="challenge",
                interaction_text=f"Start {trial['description']}",
                on_interact=lambda tid=trial["id"], tt=trial[
                    "target_time"
                ]: self._start_time_trial(tid, tt),
                width=128,
                height=128,
            )
            self.add_element(trial_obj)

            # Add start trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{trial['id']}_start",
                position=(trial["position"][0] - 50, trial["position"][1] - 100),
                width=200,
                height=300,
                trigger_type="event",
                on_enter=lambda tid=trial["id"]: self._on_trial_area_enter(tid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug(f"Created {len(trials)} time trials")

    def _create_obstacles(self) -> None:
        """Create obstacles in the tunnel."""
        # Moving barriers (represented as interactive objects)
        obstacle_positions = [
            (600, 800),
            (600, 1600),
            (1400, 600),
            (1400, 1800),
            (2200, 700),
            (2200, 1700),
            (3000, 900),
            (3000, 1500),
            (3800, 800),
            (3800, 1600),
        ]

        for i, (x, y) in enumerate(obstacle_positions):
            obstacle = InteractiveObject(
                element_id=f"obstacle_barrier_{i}",
                position=(x, y),
                interaction_type="obstacle",
                interaction_text="",
                on_interact=lambda: None,  # Obstacles don't interact
                width=64,
                height=64,
            )
            self.add_element(obstacle)

        logger.debug(f"Created {len(obstacle_positions)} obstacles")

    def _create_collectibles(self) -> None:
        """Create speed boosts and collectibles."""
        # Speed boost pickups
        boost_positions = [
            (500, 1200),
            (1300, 1200),
            (2100, 1200),
            (2900, 1200),
            (3700, 1200),
        ]

        for i, (x, y) in enumerate(boost_positions):
            collectible = Collectible(
                element_id=f"collectible_speed_boost_{i}",
                position=(x, y),
                collectible_type="speed_boost",
                value=30.0,
                respawn_time=10.0,
            )
            self.add_element(collectible)

        # Energy orbs along the track
        energy_positions = [
            (300, 1000),
            (300, 1400),
            (1100, 900),
            (1100, 1500),
            (1900, 1000),
            (1900, 1400),
            (2700, 900),
            (2700, 1500),
            (3500, 1000),
            (3500, 1400),
        ]

        for i, (x, y) in enumerate(energy_positions):
            collectible = Collectible(
                element_id=f"collectible_energy_{i}",
                position=(x, y),
                collectible_type="energy",
                value=10.0,
                respawn_time=15.0,
            )
            self.add_element(collectible)

        # Hidden time reduction tokens
        token_positions = [
            (100, 2200),
            (4600, 200),
            (2400, 100),
        ]

        for i, (x, y) in enumerate(token_positions):
            collectible = Collectible(
                element_id=f"collectible_time_token_{i}",
                position=(x, y),
                collectible_type="token",
                value=100.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        logger.debug(
            f"Created {len(boost_positions) + len(energy_positions) + len(token_positions)} collectibles"
        )

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints through the tunnel."""
        # Create main path nodes every 400 units
        nav_nodes = []
        for i in range(0, int(self._bounds.width), 400):
            nav_nodes.append((f"nav_track_{i}", (i + 200, 1200)))

        # Add alternate paths
        nav_nodes.extend(
            [
                ("nav_upper_path_1", (1200, 600)),
                ("nav_upper_path_2", (2400, 600)),
                ("nav_lower_path_1", (1200, 1800)),
                ("nav_lower_path_2", (2400, 1800)),
            ]
        )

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
        # Checkpoint triggers
        checkpoint_positions = [
            (1200, 1200),
            (2400, 1200),
            (3600, 1200),
        ]

        for i, (x, y) in enumerate(checkpoint_positions):
            trigger = ZoneTrigger(
                element_id=f"trigger_checkpoint_{i}",
                position=(x - 50, y - 100),
                width=100,
                height=200,
                trigger_type="event",
                on_enter=lambda cp=i: self._on_checkpoint_reached(cp),
                one_time=False,
            )
            self.add_element(trigger)

        # Exit trigger
        exit_trigger = ZoneTrigger(
            element_id="trigger_zone_exit",
            position=(4600, 1000),
            width=200,
            height=400,
            trigger_type="transition",
            on_enter=self._on_zone_exit,
            one_time=False,
        )
        self.add_element(exit_trigger)

        logger.debug("Created zone triggers")

    def _start_time_trial(self, trial_id: str, target_time: float) -> None:
        """Start a time trial challenge."""
        logger.info(f"Starting time trial: {trial_id} (target: {target_time}s)")

    def _on_trial_area_enter(self, trial_id: str) -> None:
        """Handle entering a trial area."""
        logger.info(f"Entered trial area: {trial_id}")

    def _on_checkpoint_reached(self, checkpoint: int) -> None:
        """Handle reaching a checkpoint."""
        logger.info(f"Checkpoint {checkpoint} reached")

    def _on_zone_exit(self) -> None:
        """Handle zone exit."""
        logger.info("Player reached Suko's Tunnel Run exit")

    def mark_trial_completed(self, trial_id: str, completion_time: float) -> None:
        """Mark a time trial as completed."""
        self._time_trials_completed.add(trial_id)
        if (
            trial_id not in self._best_times
            or completion_time < self._best_times[trial_id]
        ):
            self._best_times[trial_id] = completion_time

        self._progress["puzzles_completed"].append(trial_id)
        logger.info(
            f"Trial {trial_id} completed in {completion_time:.2f}s. Total: {len(self._time_trials_completed)}/4"
        )

    def is_zone_complete(self) -> bool:
        """Check if all required trials are completed."""
        return len(self._time_trials_completed) >= 3  # 3 of 4 required

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        trial_progress = len(self._time_trials_completed) / 4.0

        from .interfaces import ElementType

        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        return (trial_progress * 0.7 + collectible_progress * 0.3) * 100

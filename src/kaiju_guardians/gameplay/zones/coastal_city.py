"""
Coastal City - Zone 4 Implementation.

Urban technology-focused zone featuring circuit puzzles,
electronic challenges, and modern city environment.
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


class CoastalCity(ZoneBase):
    """
    Coastal City zone implementation.

    Features:
    - Technology and circuit puzzles
    - Urban exploration
    - Electronic collectibles
    - Tech-savvy NPCs
    - Modern coastal city environment
    """

    ZONE_ID = "coastal_city"
    ZONE_WIDTH = 4000
    ZONE_HEIGHT = 3000

    def __init__(self):
        """Initialize Coastal City zone."""
        metadata = ZoneMetadata(
            zone_id=self.ZONE_ID,
            name="Coastal City",
            description="Modern city with advanced technology puzzles",
            difficulty=5,
            recommended_level=5,
            estimated_time_minutes=30,
            required_abilities=["tech_interface", "circuit_manipulation"],
            unlocked_by="sukos_tunnel_run",
            tags={"puzzle", "technology", "urban", "circuit"},
        )

        bounds = ZoneBounds(
            min_x=0,
            min_y=0,
            max_x=self.ZONE_WIDTH,
            max_y=self.ZONE_HEIGHT,
            width=self.ZONE_WIDTH,
            height=self.ZONE_HEIGHT,
        )

        # Modern city color scheme
        background_color = (30, 40, 50)  # Blue-grey

        super().__init__(
            zone_id=self.ZONE_ID,
            metadata=metadata,
            bounds=bounds,
            background_color=background_color,
        )

        self._puzzle_factory = PuzzleFactory()
        self._circuits_completed = set()

        logger.info("Coastal City zone initialized")

    async def _load_background(self) -> None:
        """Load city background."""
        width = int(self._bounds.width)
        height = int(self._bounds.height)

        self._background_surface = pygame.Surface((width, height))
        self._background_surface.fill(self._background_color)

        # Add buildings
        self._add_buildings()

        # Add roads
        self._add_roads()

        # Add tech elements
        self._add_tech_effects()

        await asyncio.sleep(0)
        logger.info("Coastal City background loaded")

    def _add_buildings(self) -> None:
        """Add building structures."""
        if not self._background_surface:
            return

        building_color = (60, 70, 80)
        window_color = (100, 150, 200)

        # Create grid of buildings
        for x in range(200, int(self._bounds.width), 600):
            for y in range(200, int(self._bounds.height), 800):
                height_var = random.randint(300, 600)
                # Building
                pygame.draw.rect(
                    self._background_surface,
                    building_color,
                    (x, y, 400, height_var),
                )
                # Windows
                for wx in range(x + 50, x + 350, 80):
                    for wy in range(y + 50, y + height_var - 50, 80):
                        pygame.draw.rect(
                            self._background_surface,
                            window_color,
                            (wx, wy, 30, 40),
                        )

    def _add_roads(self) -> None:
        """Add road patterns."""
        if not self._background_surface:
            return

        road_color = (40, 45, 50)
        line_color = (200, 200, 0)

        # Horizontal roads
        for y in range(0, int(self._bounds.height), 800):
            pygame.draw.rect(
                self._background_surface,
                road_color,
                (0, y, int(self._bounds.width), 150),
            )
            # Center line
            for x in range(0, int(self._bounds.width), 50):
                pygame.draw.rect(
                    self._background_surface, line_color, (x, y + 70, 30, 10)
                )

        # Vertical roads
        for x in range(0, int(self._bounds.width), 600):
            pygame.draw.rect(
                self._background_surface,
                road_color,
                (x, 0, 150, int(self._bounds.height)),
            )

    def _add_tech_effects(self) -> None:
        """Add technological effects."""
        if not self._background_surface:
            return

        tech_color = (0, 255, 200)
        # Circuit-like patterns
        for _ in range(50):
            x = random.randint(0, int(self._bounds.width))
            y = random.randint(0, int(self._bounds.height))
            length = random.randint(50, 150)
            pygame.draw.line(
                self._background_surface,
                tech_color,
                (x, y),
                (x + length, y),
                2,
            )

    async def _load_elements(self) -> None:
        """Load all zone elements."""
        self._create_spawn_points()
        self._create_circuit_puzzles()
        self._create_npcs()
        self._create_collectibles()
        self._create_navigation_nodes()
        self._create_triggers()

        await asyncio.sleep(0)
        logger.info(f"Coastal City elements loaded: {len(self._elements)} total")

    def _create_spawn_points(self) -> None:
        """Create player spawn points."""
        spawns = [
            ("spawn_harbor", (400, 2600)),
            ("spawn_downtown", (2000, 1500)),
            ("spawn_tech_district", (3000, 800)),
            ("spawn_research_lab", (1500, 500)),
        ]

        for spawn_id, position in spawns:
            spawn = SpawnPoint(
                element_id=spawn_id,
                position=position,
                spawn_type="player",
                facing_direction=0,
            )
            self.add_element(spawn)

        logger.debug(f"Created {len(spawns)} spawn points")

    def _create_circuit_puzzles(self) -> None:
        """Create circuit and technology puzzles."""
        puzzles = [
            {
                "id": "basic_circuit",
                "position": (800, 2400),
                "difficulty": PuzzleDifficulty.EASY,
                "description": "Harbor Power Grid",
            },
            {
                "id": "traffic_control",
                "position": (2000, 1800),
                "difficulty": PuzzleDifficulty.MEDIUM,
                "description": "Traffic Control System",
            },
            {
                "id": "security_network",
                "position": (3200, 1200),
                "difficulty": PuzzleDifficulty.HARD,
                "description": "Security Network Terminal",
            },
            {
                "id": "main_computer",
                "position": (1800, 600),
                "difficulty": PuzzleDifficulty.EXPERT,
                "description": "Research Lab Mainframe",
            },
        ]

        for puzzle in puzzles:
            puzzle_obj = InteractiveObject(
                element_id=f"puzzle_{puzzle['id']}",
                position=puzzle["position"],
                interaction_type="puzzle",
                interaction_text=f"Access {puzzle['description']}",
                on_interact=lambda pid=puzzle["id"]: self._start_circuit(pid),
                width=128,
                height=128,
            )
            self.add_element(puzzle_obj)

            # Add terminal area trigger
            trigger = ZoneTrigger(
                element_id=f"trigger_{puzzle['id']}_area",
                position=(
                    puzzle["position"][0] - 100,
                    puzzle["position"][1] - 100,
                ),
                width=350,
                height=350,
                trigger_type="event",
                on_enter=lambda pid=puzzle["id"]: self._on_terminal_enter(pid),
                one_time=False,
            )
            self.add_element(trigger)

        logger.debug(f"Created {len(puzzles)} circuit puzzles")

    def _create_npcs(self) -> None:
        """Create NPCs in the city."""
        npcs = [
            ("npc_harbor_master", (500, 2700), "Harbor Master"),
            ("npc_engineer", (2100, 1600), "City Engineer"),
            ("npc_security_chief", (3300, 1000), "Security Chief"),
            ("npc_scientist", (1600, 700), "Lead Scientist"),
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
        """Create tech collectibles throughout the city."""
        # Circuit boards
        circuit_positions = [
            (600, 2500),
            (1200, 2200),
            (1800, 1900),
            (2400, 1600),
            (3000, 1300),
            (1400, 1000),
            (2200, 800),
            (3400, 500),
        ]

        for i, (x, y) in enumerate(circuit_positions):
            collectible = Collectible(
                element_id=f"collectible_circuit_{i}",
                position=(x, y),
                collectible_type="circuit",
                value=20.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        # Energy cells
        energy_positions = [
            (400, 2800),
            (2000, 2000),
            (3600, 400),
            (800, 800),
        ]

        for i, (x, y) in enumerate(energy_positions):
            collectible = Collectible(
                element_id=f"collectible_energy_{i}",
                position=(x, y),
                collectible_type="energy",
                value=25.0,
                respawn_time=30.0,
            )
            self.add_element(collectible)

        # Data chips (secrets)
        data_positions = [
            (100, 100),
            (3900, 2900),
            (2000, 2900),
        ]

        for i, (x, y) in enumerate(data_positions):
            collectible = Collectible(
                element_id=f"collectible_data_{i}",
                position=(x, y),
                collectible_type="data_chip",
                value=75.0,
                respawn_time=0.0,
            )
            self.add_element(collectible)

        total = len(circuit_positions) + len(energy_positions) + len(data_positions)
        logger.debug(f"Created {total} collectibles")

    def _create_navigation_nodes(self) -> None:
        """Create navigation waypoints through the city."""
        nav_nodes = [
            ("nav_harbor", (400, 2600)),
            ("nav_main_street", (400, 2000)),
            ("nav_downtown_center", (2000, 1500)),
            ("nav_plaza", (2000, 1000)),
            ("nav_tech_district", (3000, 800)),
            ("nav_research_approach", (2400, 600)),
            ("nav_research_lab", (1500, 500)),
            ("nav_secret_alley_1", (100, 100)),
            ("nav_secret_rooftop", (3900, 2900)),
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
        # District entry triggers
        districts = [
            ("harbor", (400, 2600, 400, 400)),
            ("downtown", (2000, 1500, 600, 600)),
            ("tech_district", (3000, 800, 500, 500)),
        ]

        for name, (x, y, w, h) in districts:
            trigger = ZoneTrigger(
                element_id=f"trigger_district_{name}",
                position=(x, y),
                width=w,
                height=h,
                trigger_type="event",
                on_enter=lambda dn=name: self._on_district_enter(dn),
                one_time=False,
            )
            self.add_element(trigger)

        # Exit trigger
        exit_trigger = ZoneTrigger(
            element_id="trigger_zone_exit",
            position=(1300, 200),
            width=400,
            height=200,
            trigger_type="transition",
            on_enter=self._on_zone_exit,
            one_time=False,
        )
        self.add_element(exit_trigger)

        logger.debug("Created zone triggers")

    def _start_circuit(self, puzzle_id: str) -> None:
        """Start a circuit puzzle."""
        logger.info(f"Starting circuit puzzle: {puzzle_id}")

    def _on_terminal_enter(self, puzzle_id: str) -> None:
        """Handle entering a terminal area."""
        logger.info(f"Entered terminal area: {puzzle_id}")

    def _talk_to_npc(self, npc_id: str) -> None:
        """Handle NPC interaction."""
        logger.info(f"Talking to NPC: {npc_id}")
        if npc_id not in self._progress.get("npcs_met", []):
            self._progress.setdefault("npcs_met", []).append(npc_id)

    def _on_district_enter(self, district_name: str) -> None:
        """Handle entering a city district."""
        logger.info(f"Entered district: {district_name}")

    def _on_zone_exit(self) -> None:
        """Handle zone exit."""
        logger.info("Player reached Coastal City exit")

    def mark_circuit_completed(self, circuit_id: str) -> None:
        """Mark a circuit puzzle as completed."""
        self._circuits_completed.add(circuit_id)
        self._progress["puzzles_completed"].append(circuit_id)
        logger.info(
            f"Circuit {circuit_id} completed. "
            f"Total: {len(self._circuits_completed)}/4"
        )

    def is_zone_complete(self) -> bool:
        """Check if all required circuits are completed."""
        return len(self._circuits_completed) >= 3  # 3 of 4 required

    def get_completion_percentage(self) -> float:
        """Get zone completion percentage."""
        circuit_progress = len(self._circuits_completed) / 4.0

        from .interfaces import ElementType

        collectibles = self.get_elements_by_type(ElementType.COLLECTIBLE)
        total_collectibles = len(collectibles)
        found_collectibles = len(self._progress.get("collectibles_found", []))
        collectible_progress = (
            found_collectibles / total_collectibles if total_collectibles > 0 else 0
        )

        return (circuit_progress * 0.7 + collectible_progress * 0.3) * 100

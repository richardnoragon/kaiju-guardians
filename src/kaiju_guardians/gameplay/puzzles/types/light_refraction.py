"""Light Refraction Puzzle implementation.

Mirror and prism placement puzzle with light path calculation.
"""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from kaiju_guardians.gameplay.puzzles.interfaces import (
    IPuzzle,
    PuzzleConfig,
    PuzzleDifficulty,
    PuzzleResult,
    PuzzleStateData,
    PuzzleStatus,
    PuzzleType,
)


class LightBeam:
    """Represents a light beam with direction and color."""

    def __init__(self, start: Tuple[int, int], direction: str, color: int = 0):
        """Initialize light beam."""
        self.start = start
        self.direction = direction  # 'N', 'S', 'E', 'W'
        self.color = color
        self.path: List[Tuple[int, int]] = []


class LightRefractionPuzzle(IPuzzle):
    """Light refraction puzzle with mirrors and prisms.

    Players rotate mirrors and prisms to direct light beams
    into target crystals.
    """

    def __init__(self) -> None:
        """Initialize the light refraction puzzle."""
        self.puzzle_id: str = str(uuid.uuid4())
        self.config: Optional[PuzzleConfig] = None
        self.status: PuzzleStatus = PuzzleStatus.INACTIVE
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.hints_used: int = 0
        self.attempts: int = 0
        self.grid_width: int = 0
        self.grid_height: int = 0
        self.time_elapsed: float = 0.0
        self.perfect_completion: bool = True

        # Grid stores object types: 0=empty, 1=mirror, 2=prism, 3=target
        self.grid: List[List[int]] = []
        self.rotations: List[List[int]] = []  # 0-3 for 0/90/180/270 deg
        self.light_source: Tuple[int, int] = (0, 0)
        self.light_direction: str = "E"
        self.targets: List[Tuple[int, int]] = []
        self.activated_targets: set = set()

    def initialize(self, config: PuzzleConfig) -> None:
        """Initialize the puzzle with configuration."""
        self.config = config
        self.grid_width = config.grid_size[0]
        self.grid_height = config.grid_size[1]

        # Generate puzzle layout
        self._generate_layout()

        self.status = PuzzleStatus.ACTIVE

    def _generate_layout(self) -> None:
        """Generate the puzzle layout."""
        # Initialize empty grid
        self.grid = [[0] * self.grid_width for _ in range(self.grid_height)]
        self.rotations = [[0] * self.grid_width for _ in range(self.grid_height)]

        # Place light source (left edge)
        self.light_source = (0, self.grid_height // 2)
        self.light_direction = "E"

        # Place targets (right edge)
        complexity = (
            self.config.custom_params.get("complexity", 0.5) if self.config else 0.5
        )
        num_targets = max(1, int(1 + complexity * 2))
        self.targets = []
        for i in range(num_targets):
            target_y = (i + 1) * self.grid_height // (num_targets + 1)
            self.targets.append((self.grid_width - 1, target_y))
            self.grid[target_y][self.grid_width - 1] = 3

        # Place mirrors and prisms
        num_objects = max(2, int(complexity * 8))
        placed = 0
        attempts = 0
        while placed < num_objects and attempts < 100:
            x = 1 + (attempts % (self.grid_width - 2))
            y = 1 + ((attempts // (self.grid_width - 2)) % (self.grid_height - 2))

            if self.grid[y][x] == 0:
                # Place mirror (1) or prism (2)
                self.grid[y][x] = 1 if placed % 2 == 0 else 2
                self.rotations[y][x] = 0
                placed += 1
            attempts += 1

    def start(self) -> None:
        """Start the puzzle."""
        if self.status == PuzzleStatus.ACTIVE:
            self.status = PuzzleStatus.IN_PROGRESS
            self.start_time = datetime.now()
            self._calculate_light_paths()

    def update(self, delta_time: float) -> None:
        """Update puzzle state."""
        if self.status == PuzzleStatus.IN_PROGRESS:
            self.time_elapsed += delta_time

            if self.config and self.config.time_limit:
                if self.time_elapsed >= self.config.time_limit:
                    self.status = PuzzleStatus.FAILED
                    self.end_time = datetime.now()

    def interact(
        self, position: Tuple[int, int], interaction_data: Dict[str, Any]
    ) -> bool:
        """Handle player interaction to rotate objects."""
        if self.status != PuzzleStatus.IN_PROGRESS:
            return False

        x, y = position

        if not (0 <= x < self.grid_width and 0 <= y < self.grid_height):
            return False

        # Only rotate mirrors and prisms
        if self.grid[y][x] not in [1, 2]:
            return False

        action = interaction_data.get("action", "rotate_cw")
        if action == "rotate_cw":
            self.rotations[y][x] = (self.rotations[y][x] + 1) % 4
        elif action == "rotate_ccw":
            self.rotations[y][x] = (self.rotations[y][x] - 1) % 4

        # Recalculate light paths
        self._calculate_light_paths()

        # Check if puzzle is solved
        if self.validate():
            self.status = PuzzleStatus.COMPLETED
            self.end_time = datetime.now()

        return True

    def _calculate_light_paths(self) -> None:
        """Calculate light beam paths through the grid."""
        self.activated_targets.clear()

        # Trace light path
        beam = LightBeam(self.light_source, self.light_direction)
        self._trace_beam(beam)

    def _trace_beam(self, beam: LightBeam, max_steps: int = 100) -> None:
        """Trace a light beam through the grid."""
        x, y = beam.start
        direction = beam.direction

        steps = 0
        while steps < max_steps:
            # Move in current direction
            if direction == "N":
                y -= 1
            elif direction == "S":
                y += 1
            elif direction == "E":
                x += 1
            elif direction == "W":
                x -= 1

            # Check bounds
            if not (0 <= x < self.grid_width and 0 <= y < self.grid_height):
                break

            beam.path.append((x, y))

            # Check what's at this position
            obj = self.grid[y][x]
            rotation = self.rotations[y][x]

            if obj == 1:  # Mirror
                direction = self._reflect_mirror(direction, rotation)
            elif obj == 2:  # Prism
                direction = self._refract_prism(direction, rotation)
            elif obj == 3:  # Target
                self.activated_targets.add((x, y))
                break

            steps += 1

    def _reflect_mirror(self, direction: str, rotation: int) -> str:
        """Calculate reflection off mirror."""
        reflections = {
            0: {"N": "E", "S": "W", "E": "N", "W": "S"},
            1: {"N": "W", "S": "E", "E": "S", "W": "N"},
            2: {"N": "E", "S": "W", "E": "N", "W": "S"},
            3: {"N": "W", "S": "E", "E": "S", "W": "N"},
        }
        return reflections[rotation].get(direction, direction)

    def _refract_prism(self, direction: str, rotation: int) -> str:
        """Calculate refraction through prism."""
        refractions = {
            0: {"N": "E", "S": "W", "E": "N", "W": "S"},
            1: {"N": "W", "S": "E", "E": "S", "W": "N"},
            2: {"N": "E", "S": "W", "E": "N", "W": "S"},
            3: {"N": "W", "S": "E", "E": "S", "W": "N"},
        }
        return refractions[rotation].get(direction, direction)

    def validate(self) -> bool:
        """Validate the puzzle solution."""
        return len(self.activated_targets) == len(self.targets)

    def get_hint(self) -> Optional[str]:
        """Get a hint for the puzzle."""
        if not self.config or self.hints_used >= self.config.max_hints:
            return None

        self.hints_used += 1
        self.perfect_completion = False

        if not self.activated_targets:
            return "Try rotating the mirror closest to the light source"

        missing = len(self.targets) - len(self.activated_targets)
        return f"You still need to activate {missing} more target(s)"

    def reset(self) -> None:
        """Reset the puzzle."""
        self.status = PuzzleStatus.ACTIVE
        self.start_time = None
        self.end_time = None
        self.hints_used = 0
        self.attempts += 1
        self.time_elapsed = 0.0
        self.perfect_completion = True
        self.activated_targets.clear()
        self.rotations = [[0] * self.grid_width for _ in range(self.grid_height)]

    def get_state(self) -> PuzzleStateData:
        """Get the current puzzle state."""
        return PuzzleStateData(
            puzzle_id=self.puzzle_id,
            puzzle_type=PuzzleType.LIGHT_REFRACTION,
            status=self.status,
            progress=self.get_progress(),
            current_config=self.config
            or PuzzleConfig(
                puzzle_type=PuzzleType.LIGHT_REFRACTION,
                difficulty=PuzzleDifficulty.MEDIUM,
            ),
            start_time=self.start_time,
            end_time=self.end_time,
            hints_used=self.hints_used,
            attempts=self.attempts,
            save_data=self.save(),
        )

    def save(self) -> Dict[str, Any]:
        """Save puzzle state."""
        return {
            "puzzle_id": self.puzzle_id,
            "grid": self.grid,
            "rotations": self.rotations,
            "light_source": self.light_source,
            "targets": self.targets,
            "time_elapsed": self.time_elapsed,
            "hints_used": self.hints_used,
            "attempts": self.attempts,
        }

    def load(self, save_data: Dict[str, Any]) -> None:
        """Load puzzle state."""
        self.puzzle_id = save_data.get("puzzle_id", str(uuid.uuid4()))
        self.grid = save_data.get("grid", [])
        self.rotations = save_data.get("rotations", [])
        ls = save_data.get("light_source", (0, 0))
        self.light_source = (ls[0], ls[1]) if len(ls) == 2 else (0, 0)
        self.targets = [tuple(t) for t in save_data.get("targets", [])]
        self.time_elapsed = save_data.get("time_elapsed", 0.0)
        self.hints_used = save_data.get("hints_used", 0)
        self.attempts = save_data.get("attempts", 0)
        self.grid_height = len(self.grid)
        self.grid_width = len(self.grid[0]) if self.grid else 0

    def get_progress(self) -> float:
        """Get completion progress."""
        if not self.targets:
            return 0.0
        return len(self.activated_targets) / len(self.targets)

    def is_completed(self) -> bool:
        """Check if puzzle is completed."""
        return self.status == PuzzleStatus.COMPLETED

    def get_result(self) -> Optional[PuzzleResult]:
        """Get puzzle result if completed."""
        if not self.is_completed() or not self.start_time or not self.end_time:
            return None

        time_taken = (self.end_time - self.start_time).total_seconds()
        base_score = 1000
        time_penalty = int(time_taken * 3)
        hint_penalty = self.hints_used * 150
        attempt_penalty = (self.attempts - 1) * 200

        score = max(0, base_score - time_penalty - hint_penalty - attempt_penalty)

        return PuzzleResult(
            completed=True,
            time_taken=time_taken,
            hints_used=self.hints_used,
            attempts=self.attempts,
            score=score,
            perfect_completion=self.perfect_completion and self.attempts == 1,
        )

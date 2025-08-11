#!/usr/bin/env python3
"""
Game State Data Models
Core data structures for game state management.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from dataclasses import dataclass, field
from typing import Dict, Any, Optional, List
from enum import Enum, auto
import time
import uuid


class GameState(Enum):
    """Core game states with hierarchical support."""

    # Main states
    MENU = "menu"
    LOADING = "loading"
    IN_GAME = "in_game"
    PAUSED = "paused"
    SAVING = "saving"
    GAME_OVER = "game_over"

    # Gameplay substates
    IN_COMBAT = "in_combat"
    IN_PUZZLE = "in_puzzle"
    IN_DIALOGUE = "in_dialogue"
    IN_INVENTORY = "in_inventory"
    IN_SETTINGS = "in_settings"

    # Zone-specific states
    ZONE_TRANSITION = "zone_transition"
    CUTSCENE = "cutscene"


@dataclass
class StateContext:
    """Context information for state transitions."""

    previous_state: Optional[GameState] = None
    transition_reason: str = ""
    timestamp: float = field(default_factory=time.time)
    metadata: Dict[str, Any] = field(default_factory=dict)
    user_initiated: bool = True
    transition_id: str = field(default_factory=lambda: str(uuid.uuid4()))


@dataclass
class CharacterStateData:
    """Character-specific state data."""

    character_id: str
    level: int = 1
    experience: int = 0
    health: float = 100.0
    energy: float = 100.0
    position: Dict[str, float] = field(default_factory=lambda: {"x": 0.0, "y": 0.0})
    abilities: List[str] = field(default_factory=list)
    equipment: Dict[str, Any] = field(default_factory=dict)
    progression: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate character data after initialization."""
        if not self.character_id:
            raise ValueError("Character ID cannot be empty")
        if self.level < 1:
            raise ValueError("Character level must be at least 1")
        if self.health < 0:
            raise ValueError("Character health cannot be negative")
        if self.energy < 0:
            raise ValueError("Character energy cannot be negative")


@dataclass
class PuzzleStateData:
    """Puzzle-specific state data."""

    puzzle_id: str
    completed: bool = False
    best_time: Optional[float] = None
    attempts: int = 0
    difficulty_level: int = 1
    current_progress: Dict[str, Any] = field(default_factory=dict)
    hints_used: int = 0

    def __post_init__(self):
        """Validate puzzle data after initialization."""
        if not self.puzzle_id:
            raise ValueError("Puzzle ID cannot be empty")
        if self.attempts < 0:
            raise ValueError("Puzzle attempts cannot be negative")
        if self.difficulty_level < 1:
            raise ValueError("Puzzle difficulty must be at least 1")
        if self.hints_used < 0:
            raise ValueError("Hints used cannot be negative")


@dataclass
class ZoneStateData:
    """Zone-specific state data."""

    zone_id: str
    unlocked: bool = False
    visited: bool = False
    completion_percentage: float = 0.0
    collectibles_found: List[str] = field(default_factory=list)
    secrets_discovered: List[str] = field(default_factory=list)
    npcs_met: List[str] = field(default_factory=list)

    def __post_init__(self):
        """Validate zone data after initialization."""
        if not self.zone_id:
            raise ValueError("Zone ID cannot be empty")
        if not 0.0 <= self.completion_percentage <= 100.0:
            raise ValueError("Completion percentage must be between 0 and 100")


@dataclass
class GameStateData:
    """Complete game state data structure."""

    # Core state information
    current_state: GameState = GameState.MENU
    state_context: StateContext = field(default_factory=StateContext)

    # Character data
    characters: Dict[str, CharacterStateData] = field(default_factory=dict)
    active_character: Optional[str] = None
    party_members: List[str] = field(default_factory=list)

    # Puzzle progress
    puzzles: Dict[str, PuzzleStateData] = field(default_factory=dict)
    completed_puzzles: List[str] = field(default_factory=list)
    puzzle_statistics: Dict[str, Any] = field(default_factory=dict)

    # Zone progress
    zones: Dict[str, ZoneStateData] = field(default_factory=dict)
    current_zone: Optional[str] = None
    unlocked_zones: List[str] = field(default_factory=list)

    # Game settings and preferences
    settings: Dict[str, Any] = field(default_factory=dict)
    key_bindings: Dict[str, str] = field(default_factory=dict)

    # Achievement and progression data
    achievements: Dict[str, Any] = field(default_factory=dict)
    statistics: Dict[str, Any] = field(default_factory=dict)

    # Session and metadata
    session_start_time: float = field(default_factory=time.time)
    total_play_time: float = 0.0
    save_count: int = 0
    last_save_time: Optional[float] = None

    # Version and integrity
    version: str = "1.0.0"
    checksum: str = ""
    created_timestamp: float = field(default_factory=time.time)
    modified_timestamp: float = field(default_factory=time.time)

    def update_modified_timestamp(self) -> None:
        """Update the modification timestamp."""
        self.modified_timestamp = time.time()

    def get_character(self, character_id: str) -> Optional[CharacterStateData]:
        """Get character data by ID."""
        return self.characters.get(character_id)

    def add_character(self, character_data: CharacterStateData) -> None:
        """Add character data to the state."""
        self.characters[character_data.character_id] = character_data
        self.update_modified_timestamp()

    def remove_character(self, character_id: str) -> bool:
        """Remove character data from the state."""
        if character_id in self.characters:
            del self.characters[character_id]
            # Remove from party if present
            if character_id in self.party_members:
                self.party_members.remove(character_id)
            # Clear active character if it was this one
            if self.active_character == character_id:
                self.active_character = None
            self.update_modified_timestamp()
            return True
        return False

    def get_puzzle(self, puzzle_id: str) -> Optional[PuzzleStateData]:
        """Get puzzle data by ID."""
        return self.puzzles.get(puzzle_id)

    def add_puzzle(self, puzzle_data: PuzzleStateData) -> None:
        """Add puzzle data to the state."""
        self.puzzles[puzzle_data.puzzle_id] = puzzle_data
        if (
            puzzle_data.completed
            and puzzle_data.puzzle_id not in self.completed_puzzles
        ):
            self.completed_puzzles.append(puzzle_data.puzzle_id)
        self.update_modified_timestamp()

    def complete_puzzle(self, puzzle_id: str, completion_time: float) -> bool:
        """Mark a puzzle as completed."""
        if puzzle_id in self.puzzles:
            puzzle = self.puzzles[puzzle_id]
            puzzle.completed = True
            if puzzle.best_time is None or completion_time < puzzle.best_time:
                puzzle.best_time = completion_time
            if puzzle_id not in self.completed_puzzles:
                self.completed_puzzles.append(puzzle_id)
            self.update_modified_timestamp()
            return True
        return False

    def get_zone(self, zone_id: str) -> Optional[ZoneStateData]:
        """Get zone data by ID."""
        return self.zones.get(zone_id)

    def add_zone(self, zone_data: ZoneStateData) -> None:
        """Add zone data to the state."""
        self.zones[zone_data.zone_id] = zone_data
        if zone_data.unlocked and zone_data.zone_id not in self.unlocked_zones:
            self.unlocked_zones.append(zone_data.zone_id)
        self.update_modified_timestamp()

    def unlock_zone(self, zone_id: str) -> bool:
        """Unlock a zone."""
        if zone_id in self.zones:
            zone = self.zones[zone_id]
            zone.unlocked = True
            if zone_id not in self.unlocked_zones:
                self.unlocked_zones.append(zone_id)
            self.update_modified_timestamp()
            return True
        return False

    def visit_zone(self, zone_id: str) -> bool:
        """Mark a zone as visited."""
        if zone_id in self.zones:
            self.zones[zone_id].visited = True
            self.current_zone = zone_id
            self.update_modified_timestamp()
            return True
        return False

    def get_total_completion_percentage(self) -> float:
        """Calculate total game completion percentage."""
        if not self.zones:
            return 0.0

        total_completion = sum(
            zone.completion_percentage for zone in self.zones.values()
        )
        return total_completion / len(self.zones)

    def get_character_count(self) -> int:
        """Get the number of characters."""
        return len(self.characters)

    def get_completed_puzzle_count(self) -> int:
        """Get the number of completed puzzles."""
        return len(self.completed_puzzles)

    def get_unlocked_zone_count(self) -> int:
        """Get the number of unlocked zones."""
        return len(self.unlocked_zones)

    def validate_integrity(self) -> List[str]:
        """Validate the integrity of the state data."""
        errors = []

        # Validate active character exists
        if self.active_character and self.active_character not in self.characters:
            errors.append(
                f"Active character '{self.active_character}' not found in characters"
            )

        # Validate party members exist
        for member in self.party_members:
            if member not in self.characters:
                errors.append(f"Party member '{member}' not found in characters")

        # Validate completed puzzles exist
        for puzzle_id in self.completed_puzzles:
            if puzzle_id not in self.puzzles:
                errors.append(f"Completed puzzle '{puzzle_id}' not found in puzzles")
            elif not self.puzzles[puzzle_id].completed:
                errors.append(
                    f"Puzzle '{puzzle_id}' marked as completed but not completed in data"
                )

        # Validate unlocked zones exist
        for zone_id in self.unlocked_zones:
            if zone_id not in self.zones:
                errors.append(f"Unlocked zone '{zone_id}' not found in zones")
            elif not self.zones[zone_id].unlocked:
                errors.append(
                    f"Zone '{zone_id}' marked as unlocked but not unlocked in data"
                )

        # Validate current zone exists and is unlocked
        if self.current_zone:
            if self.current_zone not in self.zones:
                errors.append(f"Current zone '{self.current_zone}' not found in zones")
            elif not self.zones[self.current_zone].unlocked:
                errors.append(f"Current zone '{self.current_zone}' is not unlocked")

        return errors

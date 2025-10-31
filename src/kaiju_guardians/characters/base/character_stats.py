#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character Stats
Character statistics and position data classes.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import math
from dataclasses import dataclass, field
from typing import Tuple


@dataclass
class Position:
    """
    2D position with utility methods for game world coordinates.

    Provides position tracking and mathematical operations for
    character movement, ability targeting, and spatial calculations.
    """

    x: float = 0.0
    y: float = 0.0

    def __post_init__(self) -> None:
        """Validate position coordinates after initialization."""
        if not isinstance(self.x, (int, float)):
            raise ValueError(f"Position x must be numeric, got {type(self.x)}")
        if not isinstance(self.y, (int, float)):
            raise ValueError(f"Position y must be numeric, got {type(self.y)}")

    def distance_to(self, other: "Position") -> float:
        """
        Calculate Euclidean distance to another position.

        Args:
            other: Target position to calculate distance to

        Returns:
            Distance in world units
        """
        if not isinstance(other, Position):
            raise TypeError("Distance calculation requires Position object")

        dx = self.x - other.x
        dy = self.y - other.y
        return math.sqrt(dx * dx + dy * dy)

    def move_towards(self, target: "Position", distance: float) -> "Position":
        """
        Move towards target position by specified distance.

        Args:
            target: Target position to move towards
            distance: Maximum distance to move

        Returns:
            New position after movement
        """
        if not isinstance(target, Position):
            raise TypeError("Move target must be Position object")

        current_distance = self.distance_to(target)

        # If already at or closer than target distance, return target
        if current_distance <= distance:
            return Position(target.x, target.y)

        # Calculate movement ratio
        ratio = distance / current_distance
        new_x = self.x + (target.x - self.x) * ratio
        new_y = self.y + (target.y - self.y) * ratio

        return Position(new_x, new_y)

    def direction_to(self, target: "Position") -> float:
        """
        Calculate direction angle to target position in radians.

        Args:
            target: Target position to calculate direction to

        Returns:
            Angle in radians (0 = right, π/2 = up, π = left, 3π/2 = down)
        """
        if not isinstance(target, Position):
            raise TypeError("Direction target must be Position object")

        dx = target.x - self.x
        dy = target.y - self.y
        return math.atan2(dy, dx)

    def is_within_range(self, target: "Position", range_limit: float) -> bool:
        """
        Check if target position is within specified range.

        Args:
            target: Target position to check
            range_limit: Maximum allowed distance

        Returns:
            True if target is within range
        """
        return self.distance_to(target) <= range_limit

    def to_tuple(self) -> Tuple[float, float]:
        """Convert position to tuple format."""
        return (self.x, self.y)

    def copy(self) -> "Position":
        """Create a copy of this position."""
        return Position(self.x, self.y)

    def __add__(self, other: "Position") -> "Position":
        """Add two positions together."""
        if not isinstance(other, Position):
            raise TypeError("Can only add Position to Position")
        return Position(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Position") -> "Position":
        """Subtract one position from another."""
        if not isinstance(other, Position):
            raise TypeError("Can only subtract Position from Position")
        return Position(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> "Position":
        """Multiply position by scalar value."""
        if not isinstance(scalar, (int, float)):
            raise TypeError("Can only multiply Position by numeric value")
        return Position(self.x * scalar, self.y * scalar)

    def __eq__(self, other: object) -> bool:
        """Check equality with another position."""
        if not isinstance(other, Position):
            return False
        return abs(self.x - other.x) < 1e-6 and abs(self.y - other.y) < 1e-6

    def __repr__(self) -> str:
        """String representation of position."""
        return f"Position(x={self.x:.2f}, y={self.y:.2f})"


@dataclass
class CharacterStats:
    """
    Character statistics container with validation and utility methods.

    Manages all character numerical attributes including health, energy,
    combat stats, and progression data with automatic validation.
    """

    # Core stats
    max_health: float = 100.0
    current_health: float = 100.0
    max_energy: float = 100.0
    current_energy: float = 100.0

    # Combat stats
    attack_power: float = 10.0
    defense: float = 5.0
    speed: float = 1.0

    # Progression stats
    level: int = 1
    experience: int = 0

    # Resistance stats (0.0 = no resistance, 1.0 = full immunity)
    physical_resistance: float = 0.0
    elemental_resistance: float = 0.0
    status_resistance: float = 0.0

    # Regeneration rates (per second)
    health_regen_rate: float = field(default=0.5)
    energy_regen_rate: float = field(default=2.0)

    def __post_init__(self) -> None:
        """Validate and normalize stats after initialization."""
        self._validate_stats()
        self._normalize_stats()

    def _validate_stats(self) -> None:
        """Validate all stat values are within acceptable ranges."""
        # Validate positive values
        if self.max_health <= 0:
            raise ValueError("Max health must be positive")
        if self.max_energy <= 0:
            raise ValueError("Max energy must be positive")
        if self.attack_power < 0:
            raise ValueError("Attack power cannot be negative")
        if self.defense < 0:
            raise ValueError("Defense cannot be negative")
        if self.speed <= 0:
            raise ValueError("Speed must be positive")
        if self.level < 1:
            raise ValueError("Level must be at least 1")
        if self.experience < 0:
            raise ValueError("Experience cannot be negative")

        # Validate resistance values (0.0 to 1.0)
        for resistance_name, resistance_value in [
            ("physical_resistance", self.physical_resistance),
            ("elemental_resistance", self.elemental_resistance),
            ("status_resistance", self.status_resistance),
        ]:
            if not 0.0 <= resistance_value <= 1.0:
                raise ValueError(
                    f"{resistance_name} must be between 0.0 and 1.0, "
                    f"got {resistance_value}"
                )

        # Validate regeneration rates
        if self.health_regen_rate < 0:
            raise ValueError("Health regeneration rate cannot be negative")
        if self.energy_regen_rate < 0:
            raise ValueError("Energy regeneration rate cannot be negative")

    def _normalize_stats(self) -> None:
        """Normalize current values to be within max limits."""
        self.current_health = max(0, min(self.current_health, self.max_health))
        self.current_energy = max(0, min(self.current_energy, self.max_energy))

    @property
    def health_percentage(self) -> float:
        """Get health as percentage (0.0 to 1.0)."""
        if self.max_health <= 0:
            return 0.0
        return self.current_health / self.max_health

    @property
    def energy_percentage(self) -> float:
        """Get energy as percentage (0.0 to 1.0)."""
        if self.max_energy <= 0:
            return 0.0
        return self.current_energy / self.max_energy

    @property
    def is_alive(self) -> bool:
        """Check if character is alive (has health > 0)."""
        return self.current_health > 0

    @property
    def is_at_full_health(self) -> bool:
        """Check if character is at full health."""
        return abs(self.current_health - self.max_health) < 1e-6

    @property
    def is_at_full_energy(self) -> bool:
        """Check if character is at full energy."""
        return abs(self.current_energy - self.max_energy) < 1e-6

    def take_damage(
        self,
        amount: float,
        damage_type: str = "physical",
        ignore_resistance: bool = False,
    ) -> float:
        """
        Apply damage to character with resistance calculation.

        Args:
            amount: Base damage amount
            damage_type: Type of damage (physical, elemental, status)
            ignore_resistance: Whether to ignore resistance values

        Returns:
            Actual damage dealt after resistance
        """
        if amount <= 0:
            return 0.0

        actual_damage = amount

        # Normalize exotic damage types to the three core categories so that
        # resistances behave consistently across the codebase.
        normalized_type = damage_type.lower()
        if normalized_type in {
            "fire",
            "heat",
            "lava",
            "thunder",
            "lightning",
            "electric",
            "wind",
            "ice",
            "atomic",
            "plasma",
        }:
            normalized_type = "elemental"
        elif normalized_type in {"poison", "toxin", "viral", "status"}:
            normalized_type = "status"
        elif normalized_type not in {"physical", "elemental", "status"}:
            # Any unsupported type defaults to elemental so the defense logic
            # below does not dampen special damage unintentionally.
            normalized_type = "elemental"

        # Apply resistance if not ignored
        if not ignore_resistance:
            if normalized_type == "physical":
                actual_damage *= 1.0 - self.physical_resistance
            elif normalized_type == "elemental":
                actual_damage *= 1.0 - self.elemental_resistance
            elif normalized_type == "status":
                actual_damage *= 1.0 - self.status_resistance

        # Apply defense reduction only to physical damage so elemental attacks
        # (such as thunder/fire) can punch through as tests expect.
        defense_reduction = 0.0
        if normalized_type == "physical":
            defense_reduction = self.defense * 0.5

        actual_damage = max(0, actual_damage - defense_reduction)

        # Apply damage
        old_health = self.current_health
        self.current_health = max(0, self.current_health - actual_damage)

        return old_health - self.current_health

    def heal(self, amount: float) -> float:
        """
        Heal character by specified amount.

        Args:
            amount: Healing amount

        Returns:
            Actual healing done
        """
        if amount <= 0:
            return 0.0

        old_health = self.current_health
        self.current_health = min(
            self.max_health,
            self.current_health + amount,
        )

        return self.current_health - old_health

    def consume_energy(self, amount: float) -> bool:
        """
        Consume energy if available.

        Args:
            amount: Energy amount to consume

        Returns:
            True if energy was consumed successfully
        """
        if amount <= 0:
            return True

        if self.current_energy >= amount:
            self.current_energy -= amount
            return True

        return False

    def restore_energy(self, amount: float) -> float:
        """
        Restore energy by specified amount.

        Args:
            amount: Energy amount to restore

        Returns:
            Actual energy restored
        """
        if amount <= 0:
            return 0.0

        old_energy = self.current_energy
        self.current_energy = min(
            self.max_energy,
            self.current_energy + amount,
        )

        return self.current_energy - old_energy

    def add_experience(self, amount: int) -> bool:
        """
        Add experience points.

        Args:
            amount: Experience points to add

        Returns:
            True if character leveled up
        """
        if amount <= 0:
            return False

        old_level = self.level
        self.experience += amount

        # Check for level up (simple formula: 100 * level XP needed)
        while self.experience >= self._experience_needed_for_next_level():
            self.experience -= self._experience_needed_for_next_level()
            self.level += 1
            self._apply_level_up_bonuses()

        return self.level > old_level

    def _experience_needed_for_next_level(self) -> int:
        """Calculate experience needed for next level."""
        return 100 + (self.level * 50)  # Increasing XP requirement

    def _apply_level_up_bonuses(self) -> None:
        """Apply stat bonuses when leveling up."""
        # Increase max stats
        self.max_health += 10.0
        self.max_energy += 5.0
        self.attack_power += 1.0
        self.defense += 0.5

        # Heal to full on level up
        self.current_health = self.max_health
        self.current_energy = self.max_energy

    def copy(self) -> "CharacterStats":
        """Create a copy of these stats."""
        return CharacterStats(
            max_health=self.max_health,
            current_health=self.current_health,
            max_energy=self.max_energy,
            current_energy=self.current_energy,
            attack_power=self.attack_power,
            defense=self.defense,
            speed=self.speed,
            level=self.level,
            experience=self.experience,
            physical_resistance=self.physical_resistance,
            elemental_resistance=self.elemental_resistance,
            status_resistance=self.status_resistance,
            health_regen_rate=self.health_regen_rate,
            energy_regen_rate=self.energy_regen_rate,
        )

    def to_dict(self) -> dict:
        """Convert stats to dictionary format."""
        return {
            "max_health": self.max_health,
            "current_health": self.current_health,
            "max_energy": self.max_energy,
            "current_energy": self.current_energy,
            "attack_power": self.attack_power,
            "defense": self.defense,
            "speed": self.speed,
            "level": self.level,
            "experience": self.experience,
            "physical_resistance": self.physical_resistance,
            "elemental_resistance": self.elemental_resistance,
            "status_resistance": self.status_resistance,
            "health_regen_rate": self.health_regen_rate,
            "energy_regen_rate": self.energy_regen_rate,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "CharacterStats":
        """Create CharacterStats from dictionary."""
        return cls(**data)

    def __repr__(self) -> str:
        """String representation of character stats."""
        return (
            f"CharacterStats(level={self.level}, "
            f"health={self.current_health:.1f}/{self.max_health:.1f}, "
            f"energy={self.current_energy:.1f}/{self.max_energy:.1f}, "
            f"attack={self.attack_power:.1f}, defense={self.defense:.1f})"
        )

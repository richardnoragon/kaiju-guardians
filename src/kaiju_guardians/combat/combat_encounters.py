#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Encounters
Predefined combat encounters with difficulty scaling and encounter design.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
import random
from enum import Enum
from typing import Any, Dict, List, Optional

from .enemies import EnemyType
from .implementations.combat_factory import CombatFactory
from .interfaces.i_combat_system import ICombatParticipant

logger = logging.getLogger(__name__)


class EncounterDifficulty(Enum):
    """Difficulty levels for combat encounters."""

    TUTORIAL = "tutorial"
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    BOSS = "boss"


class CombatEncounter:
    """
    Represents a predefined combat encounter.

    Attributes:
        encounter_id: Unique identifier
        name: Display name
        description: Encounter description
        enemies: List of enemy types and levels
        difficulty: Encounter difficulty
        zone: Associated zone
        rewards: Encounter completion rewards
    """

    def __init__(
        self,
        encounter_id: str,
        name: str,
        description: str,
        enemies: List[Dict[str, Any]],
        difficulty: EncounterDifficulty,
        zone: str = "unknown",
        rewards: Optional[Dict[str, Any]] = None,
    ):
        """Initialize combat encounter."""
        self.encounter_id = encounter_id
        self.name = name
        self.description = description
        self.enemies = enemies
        self.difficulty = difficulty
        self.zone = zone
        self.rewards = rewards or {}

        logger.info(f"Created encounter: {name} ({difficulty.value})")

    def spawn_enemies(
        self, factory: CombatFactory, level_modifier: int = 0
    ) -> List[ICombatParticipant]:
        """
        Spawn enemies for this encounter.

        Args:
            factory: Combat factory for creating enemies
            level_modifier: Modifier to enemy levels

        Returns:
            List of spawned enemy instances
        """
        spawned = []

        for enemy_data in self.enemies:
            enemy_type = enemy_data["type"]
            level = enemy_data.get("level", 1) + level_modifier
            count = enemy_data.get("count", 1)

            for _ in range(count):
                enemy = factory.create_enemy(enemy_type, level)
                spawned.append(enemy)

        logger.info(f"Spawned {len(spawned)} enemies for encounter '{self.name}'")
        return spawned

    def get_experience_reward(self) -> int:
        """Calculate experience reward for completing encounter."""
        base_exp = self.rewards.get("experience", 0)

        # Add enemy-based experience
        for enemy_data in self.enemies:
            level = enemy_data.get("level", 1)
            count = enemy_data.get("count", 1)
            base_exp += (level * 50) * count

        # Difficulty multiplier
        difficulty_multipliers = {
            EncounterDifficulty.TUTORIAL: 0.5,
            EncounterDifficulty.EASY: 1.0,
            EncounterDifficulty.MEDIUM: 1.5,
            EncounterDifficulty.HARD: 2.0,
            EncounterDifficulty.BOSS: 3.0,
        }

        multiplier = difficulty_multipliers.get(self.difficulty, 1.0)
        return int(base_exp * multiplier)


class EncounterManager:
    """
    Manages combat encounters and encounter generation.

    Features:
    - Predefined encounter library
    - Dynamic encounter generation
    - Difficulty scaling
    - Zone-specific encounters
    - Random encounter generation
    """

    def __init__(self):
        """Initialize encounter manager."""
        self._encounters: Dict[str, CombatEncounter] = {}
        self._factory = CombatFactory()

        # Initialize predefined encounters
        self._initialize_encounters()

        logger.info("EncounterManager initialized")

    def get_encounter(self, encounter_id: str) -> Optional[CombatEncounter]:
        """Get encounter by ID."""
        return self._encounters.get(encounter_id)

    def get_encounters_by_zone(self, zone: str) -> List[CombatEncounter]:
        """Get all encounters for a specific zone."""
        return [enc for enc in self._encounters.values() if enc.zone == zone]

    def get_encounters_by_difficulty(
        self, difficulty: EncounterDifficulty
    ) -> List[CombatEncounter]:
        """Get all encounters of specific difficulty."""
        return [
            enc for enc in self._encounters.values() if enc.difficulty == difficulty
        ]

    def generate_random_encounter(
        self,
        zone: str,
        player_level: int,
        difficulty: Optional[EncounterDifficulty] = None,
    ) -> CombatEncounter:
        """
        Generate random encounter based on zone and level.

        Args:
            zone: Zone for encounter
            player_level: Player level for scaling
            difficulty: Optional specific difficulty

        Returns:
            Generated combat encounter
        """
        # Determine difficulty if not specified
        if difficulty is None:
            difficulty = self._calculate_difficulty(player_level)

        # Generate enemy composition
        enemies = self._generate_enemy_composition(zone, player_level, difficulty)

        # Create encounter
        encounter = CombatEncounter(
            encounter_id=f"random_{random.randint(1000, 9999)}",
            name=f"Random {difficulty.value.title()} Encounter",
            description="Randomly generated combat encounter",
            enemies=enemies,
            difficulty=difficulty,
            zone=zone,
        )

        logger.info(f"Generated random encounter for {zone}")
        return encounter

    def _initialize_encounters(self) -> None:
        """Initialize predefined encounters."""
        # Temple of Titans encounters
        self._add_temple_encounters()

        # Additional zone encounters would be added here

    def _add_temple_encounters(self) -> None:
        """Add Temple of Titans encounters."""
        # Tutorial Encounter - Single Crystal Beast
        self._encounters["temple_tutorial"] = CombatEncounter(
            encounter_id="temple_tutorial",
            name="Guardian Awakening",
            description="A lone Crystal Beast guards the temple entrance.",
            enemies=[{"type": EnemyType.CRYSTAL_BEAST, "level": 1, "count": 1}],
            difficulty=EncounterDifficulty.TUTORIAL,
            zone="temple_of_titans",
            rewards={"experience": 100, "gold": 50},
        )

        # Easy Encounter - Two Shadow Guardians
        self._encounters["temple_shadows"] = CombatEncounter(
            encounter_id="temple_shadows",
            name="Shadow Patrol",
            description="Swift Shadow Guardians patrol the corridors.",
            enemies=[{"type": EnemyType.SHADOW_GUARDIAN, "level": 2, "count": 2}],
            difficulty=EncounterDifficulty.EASY,
            zone="temple_of_titans",
            rewards={"experience": 200, "gold": 100},
        )

        # Medium Encounter - Mixed Group
        self._encounters["temple_defense"] = CombatEncounter(
            encounter_id="temple_defense",
            name="Temple Defense Force",
            description="A mixed group of guardians blocks your path.",
            enemies=[
                {"type": EnemyType.CRYSTAL_BEAST, "level": 3, "count": 1},
                {"type": EnemyType.SHADOW_GUARDIAN, "level": 3, "count": 1},
            ],
            difficulty=EncounterDifficulty.MEDIUM,
            zone="temple_of_titans",
            rewards={"experience": 300, "gold": 150},
        )

        # Hard Encounter - Ancient Construct + Support
        self._encounters["temple_construct"] = CombatEncounter(
            encounter_id="temple_construct",
            name="Ancient Guardian",
            description="An Ancient Construct supported by Crystal Beasts.",
            enemies=[
                {"type": EnemyType.ANCIENT_CONSTRUCT, "level": 4, "count": 1},
                {"type": EnemyType.CRYSTAL_BEAST, "level": 3, "count": 2},
            ],
            difficulty=EncounterDifficulty.HARD,
            zone="temple_of_titans",
            rewards={"experience": 500, "gold": 250},
        )

        # Boss Encounter - Temple Guardian
        self._encounters["temple_boss"] = CombatEncounter(
            encounter_id="temple_boss",
            name="Elder Titan's Challenge",
            description="The ultimate test: all guardian types together.",
            enemies=[
                {"type": EnemyType.ANCIENT_CONSTRUCT, "level": 5, "count": 1},
                {"type": EnemyType.CRYSTAL_BEAST, "level": 4, "count": 1},
                {"type": EnemyType.SHADOW_GUARDIAN, "level": 4, "count": 2},
            ],
            difficulty=EncounterDifficulty.BOSS,
            zone="temple_of_titans",
            rewards={
                "experience": 1000,
                "gold": 500,
                "rare_item": "titan_crystal",
            },
        )

    def _calculate_difficulty(self, player_level: int) -> EncounterDifficulty:
        """Calculate appropriate difficulty based on player level."""
        if player_level <= 2:
            return EncounterDifficulty.EASY
        elif player_level <= 4:
            return random.choice(
                [
                    EncounterDifficulty.EASY,
                    EncounterDifficulty.MEDIUM,
                ]
            )
        elif player_level <= 7:
            return random.choice(
                [
                    EncounterDifficulty.MEDIUM,
                    EncounterDifficulty.HARD,
                ]
            )
        else:
            return EncounterDifficulty.HARD

    def _generate_enemy_composition(
        self,
        zone: str,
        player_level: int,
        difficulty: EncounterDifficulty,
    ) -> List[Dict[str, Any]]:
        """Generate enemy composition for encounter."""
        # Enemy pool by zone
        zone_enemies = {
            "temple_of_titans": [
                EnemyType.CRYSTAL_BEAST,
                EnemyType.SHADOW_GUARDIAN,
                EnemyType.ANCIENT_CONSTRUCT,
            ],
            # Additional zones would have their own enemy pools
        }

        enemy_pool = zone_enemies.get(zone, list(EnemyType))

        # Determine enemy count based on difficulty
        enemy_counts = {
            EncounterDifficulty.TUTORIAL: 1,
            EncounterDifficulty.EASY: random.randint(1, 2),
            EncounterDifficulty.MEDIUM: random.randint(2, 3),
            EncounterDifficulty.HARD: random.randint(3, 4),
            EncounterDifficulty.BOSS: random.randint(4, 5),
        }

        total_enemies = enemy_counts.get(difficulty, 2)

        # Generate enemy list
        enemies = []
        for _ in range(total_enemies):
            enemy_type = random.choice(enemy_pool)
            level = max(1, player_level + random.randint(-1, 1))

            enemies.append(
                {
                    "type": enemy_type,
                    "level": level,
                    "count": 1,
                }
            )

        return enemies


# Predefined encounter sets for easy access
TEMPLE_ENCOUNTERS = {
    "tutorial": "temple_tutorial",
    "shadows": "temple_shadows",
    "defense": "temple_defense",
    "construct": "temple_construct",
    "boss": "temple_boss",
}

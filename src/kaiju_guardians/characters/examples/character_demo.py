#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Character System Demo
Demonstration of the complete character system implementation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Dict, Any

from ..factory.character_factory import CharacterFactory
from ..base.character_stats import Position
from ..implementations.godzilla import Godzilla

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def demonstrate_character_creation():
    """Demonstrate character creation using the factory."""
    print("=== Character Creation Demo ===")

    # Create character factory
    factory = CharacterFactory()

    # Show available character types
    print(f"Available character types: {factory.get_supported_types()}")

    # Create Godzilla using factory
    godzilla = factory.create_character(
        character_type="godzilla",
        character_id="demo_godzilla_001",
        level=1,
        position=Position(100.0, 50.0),
    )

    print(f"Created character: {godzilla}")
    print(f"Character info: {godzilla.get_character_info()}")

    return godzilla, factory


def demonstrate_abilities(character):
    """Demonstrate character abilities."""
    print("\n=== Ability System Demo ===")

    # Show character abilities
    abilities = character.abilities
    print(f"Character abilities: {list(abilities.keys())}")

    # Show ability details
    for ability_name, ability in abilities.items():
        print(f"\n{ability_name}:")
        print(f"  Description: {ability.get_effect_description()}")
        print(f"  Ready: {ability.is_ready}")
        print(f"  Cooldown: {ability.cooldown_remaining:.1f}s")

    # Try using an ability
    print(f"\nUsing Atomic Breath ability...")
    success = character.use_ability("atomic_breath", targets_in_line=[])
    print(f"Ability use successful: {success}")

    # Show updated ability state
    atomic_breath = abilities["atomic_breath"]
    print(f"Atomic Breath cooldown: {atomic_breath.cooldown_remaining:.1f}s")


def demonstrate_character_stats(character):
    """Demonstrate character statistics and progression."""
    print("\n=== Character Stats Demo ===")

    stats = character.stats
    print(f"Health: {stats.current_health:.1f}/{stats.max_health:.1f}")
    print(f"Energy: {stats.current_energy:.1f}/{stats.max_energy:.1f}")
    print(f"Attack Power: {stats.attack_power:.1f}")
    print(f"Defense: {stats.defense:.1f}")
    print(f"Speed: {stats.speed:.1f}")
    print(f"Level: {stats.level}")

    # Demonstrate damage and healing
    print(f"\nTaking 100 damage...")
    damage_dealt = character.take_damage(100.0, "physical", "demo_enemy")
    print(f"Damage dealt: {damage_dealt:.1f}")
    print(f"Health after damage: {character.stats.current_health:.1f}")

    print(f"\nHealing 50 points...")
    healing_done = character.heal(50.0, "demo_potion")
    print(f"Healing done: {healing_done:.1f}")
    print(f"Health after healing: {character.stats.current_health:.1f}")


def demonstrate_character_movement(character):
    """Demonstrate character movement."""
    print("\n=== Movement Demo ===")

    print(f"Current position: {character.position}")

    # Move character
    new_position = Position(200.0, 100.0)
    print(f"Moving to: {new_position}")
    success = character.move_to(new_position)
    print(f"Movement successful: {success}")
    print(f"New position: {character.position}")


def demonstrate_character_update(character):
    """Demonstrate character update cycle."""
    print("\n=== Update Cycle Demo ===")

    # Simulate game update cycles
    delta_time = 1.0  # 1 second

    print(f"Updating character for {delta_time} seconds...")
    character.update(delta_time)

    # Show regeneration effects
    print(f"Health after update: {character.stats.current_health:.1f}")
    print(f"Energy after update: {character.stats.current_energy:.1f}")

    # Show ability cooldowns
    abilities = character.abilities
    for ability_name, ability in abilities.items():
        if ability.cooldown_remaining > 0:
            print(f"{ability_name} cooldown: {ability.cooldown_remaining:.1f}s")


def demonstrate_factory_statistics(factory):
    """Demonstrate factory statistics."""
    print("\n=== Factory Statistics Demo ===")

    stats = factory.get_creation_statistics()
    print(f"Factory statistics:")
    for key, value in stats.items():
        print(f"  {key}: {value}")

    print(f"\nAll created characters:")
    for char_id, character in factory.get_all_characters().items():
        print(f"  {char_id}: {character.name} ({character.character_type})")


def main():
    """Main demonstration function."""
    print("Kaiju Guardians Character System Demonstration")
    print("=" * 50)

    try:
        # Create character
        character, factory = demonstrate_character_creation()

        # Demonstrate various systems
        demonstrate_abilities(character)
        demonstrate_character_stats(character)
        demonstrate_character_movement(character)
        demonstrate_character_update(character)
        demonstrate_factory_statistics(factory)

        print("\n=== Demo Complete ===")
        print("Character system demonstration completed successfully!")

    except Exception as e:
        logger.error(f"Demo failed: {e}")
        raise


if __name__ == "__main__":
    main()

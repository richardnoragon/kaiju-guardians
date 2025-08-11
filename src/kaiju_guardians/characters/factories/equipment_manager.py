#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Equipment Manager Implementation
Comprehensive equipment management for character customization.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
from typing import Dict, List, Optional, Any, TYPE_CHECKING

from .interfaces import IEquipmentManager, CharacterType
from ..exceptions.character_exceptions import CharacterCreationException

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter
    from ...core.dependency_injection.interfaces.i_container import IContainer

logger = logging.getLogger(__name__)


class EquipmentManager(IEquipmentManager):
    """
    Comprehensive equipment manager for character customization.

    This manager handles equipment slots, stat bonuses, equipment effects,
    and equipment validation with support for character-specific equipment
    and dynamic stat calculation.

    Features:
    - Character-specific equipment slots
    - Dynamic stat bonus calculation
    - Equipment validation and compatibility
    - Equipment effect management
    - Performance monitoring
    - Comprehensive error handling
    """

    def __init__(self, container: Optional["IContainer"] = None):
        """
        Initialize the equipment manager.

        Args:
            container: DI container for service resolution
        """
        self._container = container

        # Equipment configurations
        self._equipment_slots: Dict[CharacterType, List[str]] = {}
        self._equipment_items: Dict[str, Dict[str, Any]] = {}
        self._character_equipment: Dict[str, Dict[str, str]] = {}

        # Equipment statistics
        self._equipment_stats = {
            "total_equips": 0,
            "total_unequips": 0,
            "by_character_type": {char_type: 0 for char_type in CharacterType},
            "by_slot_type": {},
            "by_item_type": {},
        }

        # Initialize default configurations
        self._initialize_default_equipment()

        logger.info("EquipmentManager initialized with equipment system")

    def equip_item(self, character: "ICharacter", item_id: str, slot: str) -> bool:
        """
        Equip item to character slot.

        Args:
            character: Character to equip item on
            item_id: Item identifier to equip
            slot: Equipment slot to use

        Returns:
            True if item was equipped successfully

        Raises:
            ValueError: If item or slot is invalid
        """
        try:
            # Get character type
            character_type = self._get_character_type(character)

            # Validate equipment
            if not self.validate_equipment(character_type, item_id, slot):
                raise ValueError(
                    f"Item {item_id} cannot be equipped in slot {slot} "
                    f"for {character_type.value}"
                )

            # Get character equipment
            char_id = character.character_id
            if char_id not in self._character_equipment:
                self._character_equipment[char_id] = {}

            # Unequip existing item in slot if present
            if slot in self._character_equipment[char_id]:
                old_item = self._character_equipment[char_id][slot]
                logger.debug(f"Unequipping {old_item} from {slot}")

            # Equip new item
            self._character_equipment[char_id][slot] = item_id

            # Update statistics
            self._equipment_stats["total_equips"] += 1
            self._equipment_stats["by_character_type"][character_type] += 1

            if slot not in self._equipment_stats["by_slot_type"]:
                self._equipment_stats["by_slot_type"][slot] = 0
            self._equipment_stats["by_slot_type"][slot] += 1

            item_type = self._equipment_items.get(item_id, {}).get("type", "unknown")
            if item_type not in self._equipment_stats["by_item_type"]:
                self._equipment_stats["by_item_type"][item_type] = 0
            self._equipment_stats["by_item_type"][item_type] += 1

            logger.info(f"Equipped {item_id} to {slot} on {character.name}")

            return True

        except Exception as e:
            logger.error(f"Failed to equip item {item_id}: {e}")
            return False

    def unequip_item(self, character: "ICharacter", slot: str) -> Optional[str]:
        """
        Unequip item from character slot.

        Args:
            character: Character to unequip item from
            slot: Equipment slot to clear

        Returns:
            Item ID that was unequipped, None if slot was empty
        """
        try:
            char_id = character.character_id

            if char_id not in self._character_equipment:
                return None

            if slot not in self._character_equipment[char_id]:
                return None

            # Get item being unequipped
            item_id = self._character_equipment[char_id][slot]

            # Remove from equipment
            del self._character_equipment[char_id][slot]

            # Update statistics
            self._equipment_stats["total_unequips"] += 1

            logger.info(f"Unequipped {item_id} from {slot} on {character.name}")

            return item_id

        except Exception as e:
            logger.error(f"Failed to unequip from slot {slot}: {e}")
            return None

    def get_equipment_bonuses(self, character: "ICharacter") -> Dict[str, float]:
        """
        Get stat bonuses from equipped items.

        Args:
            character: Character to get bonuses for

        Returns:
            Dictionary of stat bonuses
        """
        char_id = character.character_id
        bonuses: Dict[str, float] = {}

        if char_id not in self._character_equipment:
            return bonuses

        # Calculate bonuses from each equipped item
        for slot, item_id in self._character_equipment[char_id].items():
            if item_id in self._equipment_items:
                item_data = self._equipment_items[item_id]
                item_bonuses = item_data.get("stat_bonuses", {})

                # Add item bonuses to total
                for stat, bonus in item_bonuses.items():
                    if stat not in bonuses:
                        bonuses[stat] = 0.0
                    bonuses[stat] += bonus

        return bonuses

    def get_available_slots(self, character_type: CharacterType) -> List[str]:
        """
        Get available equipment slots for character type.

        Args:
            character_type: Type of character

        Returns:
            List of available slot names
        """
        return self._equipment_slots.get(character_type, []).copy()

    def validate_equipment(
        self, character_type: CharacterType, item_id: str, slot: str
    ) -> bool:
        """
        Validate if item can be equipped in slot for character type.

        Args:
            character_type: Type of character
            item_id: Item identifier
            slot: Equipment slot

        Returns:
            True if equipment is valid
        """
        # Check if character type has this slot
        available_slots = self.get_available_slots(character_type)
        if slot not in available_slots:
            return False

        # Check if item exists
        if item_id not in self._equipment_items:
            return False

        item_data = self._equipment_items[item_id]

        # Check slot compatibility
        item_slots = item_data.get("compatible_slots", [])
        if slot not in item_slots:
            return False

        # Check character type compatibility
        compatible_types = item_data.get("compatible_characters", [])
        if compatible_types and character_type not in compatible_types:
            return False

        return True

    def get_equipped_items(self, character: "ICharacter") -> Dict[str, str]:
        """
        Get all equipped items for character.

        Args:
            character: Character to get equipment for

        Returns:
            Dictionary mapping slots to item IDs
        """
        char_id = character.character_id
        return self._character_equipment.get(char_id, {}).copy()

    def register_equipment_item(self, item_id: str, item_data: Dict[str, Any]) -> None:
        """
        Register a new equipment item.

        Args:
            item_id: Unique item identifier
            item_data: Item configuration data
        """
        self._equipment_items[item_id] = item_data
        logger.info(f"Registered equipment item: {item_id}")

    def get_equipment_statistics(self) -> Dict[str, Any]:
        """
        Get equipment manager statistics.

        Returns:
            Dictionary containing equipment metrics
        """
        return {
            "total_equips": self._equipment_stats["total_equips"],
            "total_unequips": self._equipment_stats["total_unequips"],
            "equips_by_character_type": {
                char_type.value: count
                for char_type, count in self._equipment_stats[
                    "by_character_type"
                ].items()
            },
            "equips_by_slot_type": dict(self._equipment_stats["by_slot_type"]),
            "equips_by_item_type": dict(self._equipment_stats["by_item_type"]),
            "registered_items": len(self._equipment_items),
            "configured_character_types": len(self._equipment_slots),
            "active_equipment_sets": len(self._character_equipment),
        }

    def _initialize_default_equipment(self) -> None:
        """Initialize default equipment configurations."""
        # Define equipment slots for each character type
        self._equipment_slots[CharacterType.GODZILLA] = [
            "armor_plating",
            "core_enhancement",
            "tail_augmentation",
            "breath_amplifier",
        ]

        self._equipment_slots[CharacterType.KONG] = [
            "gauntlets",
            "chest_armor",
            "leg_guards",
            "storm_conductor",
        ]

        self._equipment_slots[CharacterType.SUKO] = [
            "speed_suit",
            "heat_core",
            "crystal_resonator",
            "tunnel_gear",
        ]

        # Register default equipment items
        self._register_default_items()

        logger.debug("Initialized default equipment configurations")

    def _register_default_items(self) -> None:
        """Register default equipment items."""
        # Godzilla equipment
        self.register_equipment_item(
            "abyssal_plating_mk1",
            {
                "name": "Abyssal Plating Mk I",
                "type": "armor",
                "compatible_slots": ["armor_plating"],
                "compatible_characters": [CharacterType.GODZILLA],
                "stat_bonuses": {
                    "defense": 15.0,
                    "max_health": 50.0,
                },
                "special_effects": ["cosmic_resistance"],
            },
        )

        self.register_equipment_item(
            "oceanic_core",
            {
                "name": "Oceanic Core",
                "type": "enhancement",
                "compatible_slots": ["core_enhancement"],
                "compatible_characters": [CharacterType.GODZILLA],
                "stat_bonuses": {
                    "max_energy": 30.0,
                    "energy_regen_rate": 2.0,
                },
                "special_effects": ["pressure_immunity"],
            },
        )

        # Kong equipment
        self.register_equipment_item(
            "ridge_gauntlets",
            {
                "name": "Ridge Gauntlets",
                "type": "weapon",
                "compatible_slots": ["gauntlets"],
                "compatible_characters": [CharacterType.KONG],
                "stat_bonuses": {
                    "attack_power": 20.0,
                    "critical_chance": 0.1,
                },
                "special_effects": ["melee_enhancement"],
            },
        )

        self.register_equipment_item(
            "stormhide_armor",
            {
                "name": "Stormhide Armor",
                "type": "armor",
                "compatible_slots": ["chest_armor"],
                "compatible_characters": [CharacterType.KONG],
                "stat_bonuses": {
                    "defense": 12.0,
                    "lightning_resistance": 0.5,
                },
                "special_effects": ["lightning_absorption"],
            },
        )

        # Suko equipment
        self.register_equipment_item(
            "ember_suit_mk1",
            {
                "name": "Ember Suit Mk I",
                "type": "suit",
                "compatible_slots": ["speed_suit"],
                "compatible_characters": [CharacterType.SUKO],
                "stat_bonuses": {
                    "speed": 15.0,
                    "heat_resistance": 0.3,
                },
                "special_effects": ["dash_cooldown_reduction"],
            },
        )

        self.register_equipment_item(
            "crystal_core_mk1",
            {
                "name": "Crystal Core Mk I",
                "type": "core",
                "compatible_slots": ["crystal_resonator"],
                "compatible_characters": [CharacterType.SUKO],
                "stat_bonuses": {
                    "ability_damage": 0.15,
                    "trap_damage": 0.25,
                },
                "special_effects": ["crystal_enhancement"],
            },
        )

    def _get_character_type(self, character: "ICharacter") -> CharacterType:
        """Get character type from character instance."""
        character_type_str = character.character_type.lower()

        if "godzilla" in character_type_str or "abyssal" in character_type_str:
            return CharacterType.GODZILLA
        elif "kong" in character_type_str or "primal" in character_type_str:
            return CharacterType.KONG
        elif "suko" in character_type_str or "tunnel" in character_type_str:
            return CharacterType.SUKO
        else:
            # Default fallback
            return CharacterType.GODZILLA

    def __str__(self) -> str:
        """String representation of the manager."""
        return (
            f"EquipmentManager(items={len(self._equipment_items)}, "
            f"equips={self._equipment_stats['total_equips']})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the manager."""
        return (
            f"EquipmentManager("
            f"items={len(self._equipment_items)}, "
            f"character_types={len(self._equipment_slots)}, "
            f"total_equips={self._equipment_stats['total_equips']})"
        )

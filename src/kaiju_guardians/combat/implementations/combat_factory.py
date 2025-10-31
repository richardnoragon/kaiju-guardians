#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Factory Implementation
Factory for creating combat system components with dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import logging
from typing import List, Optional

from ..enemies import (
    AncientConstruct,
    CrystalBeast,
    EnemyBase,
    EnemyType,
    ShadowGuardian,
)
from ..interfaces.i_combat_system import (
    ICombatFactory,
    ICombatParticipant,
    ICombatSystem,
    ICombatUI,
    IDamageCalculator,
    IStatusEffectManager,
    ITurnManager,
)
from .combat_system import CombatSystem
from .damage_calculator import DamageCalculator
from .status_effect_manager import StatusEffectManager
from .turn_manager import TurnManager

logger = logging.getLogger(__name__)


class CombatFactory(ICombatFactory):
    """
    Factory for creating combat system components.

    Features:
    - Dependency injection support
    - Component configuration
    - Singleton pattern for shared components
    - Custom component registration
    """

    def __init__(self):
        """Initialize combat factory."""
        self._damage_calculator_instance: Optional[IDamageCalculator] = None
        self._status_manager_instance: Optional[IStatusEffectManager] = None
        self._turn_manager_class = TurnManager

        logger.info("CombatFactory initialized")

    def create_combat_system(self) -> ICombatSystem:
        """
        Create combat system instance.

        Returns:
            Configured combat system
        """
        damage_calculator = self.create_damage_calculator()
        status_manager = self.create_status_effect_manager()

        combat_system = CombatSystem(
            damage_calculator=damage_calculator,
            status_manager=status_manager,
            turn_manager=None,  # Turn manager created per combat
        )

        logger.info("Created CombatSystem instance")
        return combat_system

    def create_damage_calculator(self) -> IDamageCalculator:
        """
        Create damage calculator.

        Returns:
            Damage calculator instance
        """
        if self._damage_calculator_instance is None:
            self._damage_calculator_instance = DamageCalculator()
            logger.info("Created DamageCalculator instance")

        return self._damage_calculator_instance

    def create_status_effect_manager(self) -> IStatusEffectManager:
        """
        Create status effect manager.

        Returns:
            Status effect manager instance
        """
        if self._status_manager_instance is None:
            self._status_manager_instance = StatusEffectManager()
            logger.info("Created StatusEffectManager instance")

        return self._status_manager_instance

    def create_turn_manager(self) -> ITurnManager:
        """
        Create turn manager.

        Returns:
            Turn manager instance
        """
        turn_manager = self._turn_manager_class()
        logger.info("Created TurnManager instance")
        return turn_manager

    def create_combat_ui(self) -> ICombatUI:
        """
        Create combat UI.

        Returns:
            Combat UI instance
        """
        # For now, return a mock UI implementation
        from .mock_combat_ui import MockCombatUI

        ui = MockCombatUI()
        logger.info("Created MockCombatUI instance")
        return ui

    def configure_damage_calculator(self, calculator: IDamageCalculator) -> None:
        """
        Configure custom damage calculator.

        Args:
            calculator: Custom damage calculator instance
        """
        self._damage_calculator_instance = calculator
        logger.info("Configured custom damage calculator")

    def configure_status_manager(self, manager: IStatusEffectManager) -> None:
        """
        Configure custom status effect manager.

        Args:
            manager: Custom status effect manager instance
        """
        self._status_manager_instance = manager
        logger.info("Configured custom status effect manager")

    def configure_turn_manager_class(self, manager_class) -> None:
        """
        Configure turn manager class.

        Args:
            manager_class: Turn manager class to use
        """
        self._turn_manager_class = manager_class
        logger.info("Configured custom turn manager class")

    def reset_instances(self) -> None:
        """Reset all singleton instances."""
        self._damage_calculator_instance = None
        self._status_manager_instance = None
        logger.info("Reset all factory instances")

    def create_enemy(self, enemy_type: EnemyType, level: int = 1) -> EnemyBase:
        """
        Create enemy instance.

        Args:
            enemy_type: Type of enemy to create
            level: Enemy level

        Returns:
            Enemy instance
        """
        if enemy_type == EnemyType.CRYSTAL_BEAST:
            enemy = CrystalBeast(level=level)
        elif enemy_type == EnemyType.SHADOW_GUARDIAN:
            enemy = ShadowGuardian(level=level)
        elif enemy_type == EnemyType.ANCIENT_CONSTRUCT:
            enemy = AncientConstruct(level=level)
        else:
            raise ValueError(f"Unknown enemy type: {enemy_type}")

        logger.info(f"Created {enemy_type.value} at level {level}")
        return enemy

    def create_enemy_group(
        self, enemy_types: List[EnemyType], level: int = 1
    ) -> List[ICombatParticipant]:
        """
        Create group of enemies.

        Args:
            enemy_types: List of enemy types to create
            level: Base level for enemies

        Returns:
            List of enemy instances
        """
        enemies = []

        for enemy_type in enemy_types:
            enemy = self.create_enemy(enemy_type, level)
            enemies.append(enemy)

        logger.info(f"Created enemy group with {len(enemies)} enemies")
        return enemies

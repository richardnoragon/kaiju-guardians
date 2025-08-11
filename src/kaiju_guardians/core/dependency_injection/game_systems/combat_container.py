#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Container
Specialized container for combat system dependency injection.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Type, TypeVar, Optional, Dict, Any, List
from enum import Enum

from .game_system_container import GameSystemContainer, IGameSystemComponent
from ..interfaces.i_container import IContainer

T = TypeVar("T")
logger = logging.getLogger(__name__)


class CombatPhase(Enum):
    """Enumeration for combat phases."""

    PREPARATION = "preparation"
    ENGAGEMENT = "engagement"
    RESOLUTION = "resolution"
    CLEANUP = "cleanup"


class CombatContainer(GameSystemContainer):
    """
    Specialized container for combat system components.

    Manages combat-related services including:
    - Combat managers
    - Damage calculators
    - Effect systems
    - Turn management
    """

    def __init__(self, parent: Optional[IContainer] = None):
        """
        Initialize the combat container.

        Args:
            parent: Optional parent container
        """
        super().__init__("combat_system", parent)
        self._active_combats: Dict[str, Any] = {}
        self._combat_history: List[Dict[str, Any]] = []

        logger.info("Combat container initialized")

    def register_combat_manager(
        self, manager_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "CombatContainer":
        """
        Register the main combat manager.

        Args:
            manager_type: Combat manager interface type
            implementation_type: Manager implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "combat_manager",
            manager_type,
            implementation_type,
            initialization_order=10,  # Core manager first
        )

        logger.debug("Registered combat manager")
        return self

    def register_damage_calculator(
        self, calculator_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "CombatContainer":
        """
        Register a damage calculation system.

        Args:
            calculator_type: Damage calculator interface type
            implementation_type: Calculator implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "damage_calculator",
            calculator_type,
            implementation_type,
            initialization_order=20,  # After manager
        )

        logger.debug("Registered damage calculator")
        return self

    def register_effect_system(
        self, effect_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "CombatContainer":
        """
        Register an effect management system.

        Args:
            effect_type: Effect system interface type
            implementation_type: Effect system implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "effect_system",
            effect_type,
            implementation_type,
            initialization_order=25,  # After damage calculator
        )

        logger.debug("Registered effect system")
        return self

    def register_turn_manager(
        self, turn_type: Type[T], implementation_type: Optional[Type[T]] = None
    ) -> "CombatContainer":
        """
        Register a turn management system.

        Args:
            turn_type: Turn manager interface type
            implementation_type: Turn manager implementation type

        Returns:
            Self for method chaining
        """
        self.register_system_component(
            "turn_manager",
            turn_type,
            implementation_type,
            initialization_order=30,  # After effect system
        )

        logger.debug("Registered turn manager")
        return self

    def start_combat(self, combat_id: str, participants: List[Any], **kwargs) -> Any:
        """
        Start a new combat encounter.

        Args:
            combat_id: Unique identifier for the combat
            participants: List of combat participants
            **kwargs: Additional parameters for combat setup

        Returns:
            Combat instance

        Raises:
            ServiceNotFoundException: If combat manager not found
        """
        try:
            combat_manager = self.resolve(object, "combat_manager")
            combat = combat_manager.start_combat(combat_id, participants, **kwargs)

            # Store combat instance for management
            self._active_combats[combat_id] = combat

            logger.info(
                f"Started combat: {combat_id} " f"with {len(participants)} participants"
            )
            return combat

        except Exception as e:
            logger.error(f"Failed to start combat {combat_id}: {e}")
            raise

    def end_combat(self, combat_id: str) -> bool:
        """
        End a combat encounter.

        Args:
            combat_id: Combat identifier

        Returns:
            True if combat was ended successfully
        """
        if combat_id not in self._active_combats:
            logger.warning(f"Combat not found: {combat_id}")
            return False

        try:
            combat = self._active_combats.pop(combat_id)
            combat_manager = self.resolve(object, "combat_manager")

            # End the combat
            result = combat_manager.end_combat(combat)

            # Store in history
            self._combat_history.append(
                {
                    "combat_id": combat_id,
                    "ended_at": self._get_current_time(),
                    "result": result,
                }
            )

            logger.info(f"Ended combat: {combat_id}")
            return True

        except Exception as e:
            logger.error(f"Error ending combat {combat_id}: {e}")
            return False

    def get_combat(self, combat_id: str) -> Optional[Any]:
        """
        Get a combat instance by ID.

        Args:
            combat_id: Combat identifier

        Returns:
            Combat instance or None if not found
        """
        return self._active_combats.get(combat_id)

    def calculate_damage(
        self, attacker: Any, target: Any, attack_type: str, **kwargs
    ) -> Dict[str, Any]:
        """
        Calculate damage for an attack.

        Args:
            attacker: Attacking entity
            target: Target entity
            attack_type: Type of attack
            **kwargs: Additional parameters

        Returns:
            Dictionary containing damage calculation results
        """
        try:
            calculator = self.resolve(object, "damage_calculator")
            return calculator.calculate_damage(attacker, target, attack_type, **kwargs)

        except Exception as e:
            logger.error(f"Error calculating damage: {e}")
            return {"damage": 0, "error": str(e)}

    def apply_effect(
        self, target: Any, effect_type: str, duration: float, **kwargs
    ) -> bool:
        """
        Apply an effect to a target.

        Args:
            target: Target entity
            effect_type: Type of effect to apply
            duration: Effect duration
            **kwargs: Additional effect parameters

        Returns:
            True if effect was applied successfully
        """
        try:
            effect_system = self.resolve(object, "effect_system")
            return effect_system.apply_effect(target, effect_type, duration, **kwargs)

        except Exception as e:
            logger.error(f"Error applying effect: {e}")
            return False

    def get_active_combats(self) -> Dict[str, Any]:
        """
        Get all active combat instances.

        Returns:
            Dictionary of combat ID to combat instance
        """
        return self._active_combats.copy()

    def get_combat_history(self) -> List[Dict[str, Any]]:
        """
        Get combat history.

        Returns:
            List of completed combat records
        """
        return self._combat_history.copy()

    def _get_current_time(self) -> float:
        """Get current timestamp."""
        import time

        return time.time()


class ICombatManager(IGameSystemComponent):
    """
    Interface for combat managers.

    Combat managers coordinate combat encounters,
    turn order, and combat flow.
    """

    def start_combat(self, combat_id: str, participants: List[Any], **kwargs) -> Any:
        """
        Start a new combat encounter.

        Args:
            combat_id: Unique identifier for the combat
            participants: List of combat participants
            **kwargs: Additional parameters for combat setup

        Returns:
            Combat instance
        """
        raise NotImplementedError

    def end_combat(self, combat: Any) -> Dict[str, Any]:
        """
        End a combat encounter.

        Args:
            combat: Combat instance to end

        Returns:
            Dictionary containing combat results
        """
        raise NotImplementedError

    def get_combat_phase(self, combat: Any) -> CombatPhase:
        """
        Get the current phase of a combat.

        Args:
            combat: Combat instance

        Returns:
            Current combat phase
        """
        raise NotImplementedError


class IDamageCalculator(IGameSystemComponent):
    """
    Interface for damage calculators.

    Damage calculators compute damage values based on
    attacker stats, target defenses, and attack types.
    """

    def calculate_damage(
        self, attacker: Any, target: Any, attack_type: str, **kwargs
    ) -> Dict[str, Any]:
        """
        Calculate damage for an attack.

        Args:
            attacker: Attacking entity
            target: Target entity
            attack_type: Type of attack
            **kwargs: Additional parameters

        Returns:
            Dictionary containing damage calculation results
        """
        raise NotImplementedError

    def get_damage_types(self) -> List[str]:
        """
        Get list of supported damage types.

        Returns:
            List of damage type names
        """
        raise NotImplementedError


class IEffectSystem(IGameSystemComponent):
    """
    Interface for effect systems.

    Effect systems manage temporary and permanent
    effects on combat participants.
    """

    def apply_effect(
        self, target: Any, effect_type: str, duration: float, **kwargs
    ) -> bool:
        """
        Apply an effect to a target.

        Args:
            target: Target entity
            effect_type: Type of effect to apply
            duration: Effect duration
            **kwargs: Additional effect parameters

        Returns:
            True if effect was applied successfully
        """
        raise NotImplementedError

    def remove_effect(self, target: Any, effect_id: str) -> bool:
        """
        Remove an effect from a target.

        Args:
            target: Target entity
            effect_id: Effect identifier to remove

        Returns:
            True if effect was removed successfully
        """
        raise NotImplementedError

    def update_effects(self, delta_time: float) -> None:
        """
        Update all active effects.

        Args:
            delta_time: Time elapsed since last update
        """
        raise NotImplementedError


class ITurnManager(IGameSystemComponent):
    """
    Interface for turn managers.

    Turn managers handle turn order, initiative,
    and turn-based combat flow.
    """

    def initialize_turn_order(self, participants: List[Any]) -> None:
        """
        Initialize turn order for combat participants.

        Args:
            participants: List of combat participants
        """
        raise NotImplementedError

    def get_current_actor(self) -> Optional[Any]:
        """
        Get the current actor whose turn it is.

        Returns:
            Current actor or None if no active turn
        """
        raise NotImplementedError

    def advance_turn(self) -> Optional[Any]:
        """
        Advance to the next turn.

        Returns:
            Next actor or None if combat is over
        """
        raise NotImplementedError

    def get_turn_order(self) -> List[Any]:
        """
        Get the current turn order.

        Returns:
            List of participants in turn order
        """
        raise NotImplementedError

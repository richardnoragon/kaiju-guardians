#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Base Ability Implementation
Base ability class with cooldown management and effect systems.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import logging
from typing import Dict, Any, Optional, TYPE_CHECKING

from ..interfaces.i_ability import IAbility, AbilityType, AbilityTarget, AbilityMetadata
from ..base.character_stats import Position

if TYPE_CHECKING:
    from ..interfaces.i_character import ICharacter

logger = logging.getLogger(__name__)


class AbilityNotAvailableError(Exception):
    """Raised when an ability is not available for use."""

    def __init__(
        self, message: str, ability_name: str = "", cooldown_remaining: float = 0.0
    ):
        super().__init__(message)
        self.ability_name = ability_name
        self.cooldown_remaining = cooldown_remaining


class InsufficientEnergyError(Exception):
    """Raised when character lacks energy for ability."""

    def __init__(
        self, message: str, required_energy: float = 0.0, current_energy: float = 0.0
    ):
        super().__init__(message)
        self.required_energy = required_energy
        self.current_energy = current_energy


class InvalidTargetError(Exception):
    """Raised when ability target is invalid."""

    def __init__(self, message: str, ability_name: str = "", target_type: str = ""):
        super().__init__(message)
        self.ability_name = ability_name
        self.target_type = target_type


class BaseAbility(IAbility):
    """
    Base implementation of character abilities with comprehensive systems.

    This class provides the foundation for all character abilities,
    including cooldown management, energy costs, targeting validation,
    and effect application. All specific abilities inherit from this class.

    Features:
    - Cooldown management with precise timing
    - Energy cost validation and consumption
    - Target validation and range checking
    - Effect application with duration tracking
    - Animation and sound effect coordination
    - Comprehensive logging and error handling
    """

    def __init__(self, metadata: AbilityMetadata, owner: "ICharacter"):
        """
        Initialize the base ability with metadata and owner.

        Args:
            metadata: Complete ability metadata including costs and effects
            owner: The character that owns this ability
        """
        self._metadata = metadata
        self._owner = owner
        self._last_used: float = 0.0
        self._is_casting: bool = False
        self._cast_start_time: float = 0.0
        self._active_effects: Dict[str, Dict[str, Any]] = {}
        self._upgrade_level: int = 1
        self._usage_count: int = 0
        self._total_damage_dealt: float = 0.0
        self._total_healing_done: float = 0.0

        logger.debug(f"Initialized ability: {self._metadata.name}")

    @property
    def metadata(self) -> AbilityMetadata:
        """Get the ability metadata."""
        return self._metadata

    @property
    def is_ready(self) -> bool:
        """
        Check if ability is ready to use (not on cooldown).

        Returns:
            True if ability can be used immediately
        """
        current_time = time.time()
        effective_cooldown = self.get_effective_cooldown(self._owner)
        cooldown_remaining = self._last_used + effective_cooldown
        return current_time >= cooldown_remaining and not self._is_casting

    @property
    def cooldown_remaining(self) -> float:
        """
        Get remaining cooldown time in seconds.

        Returns:
            Seconds remaining until ability can be used again
        """
        if self.is_ready:
            return 0.0

        current_time = time.time()
        effective_cooldown = self.get_effective_cooldown(self._owner)
        cooldown_end = self._last_used + effective_cooldown
        return max(0.0, cooldown_end - current_time)

    @property
    def is_active(self) -> bool:
        """
        Check if ability is currently active (for duration-based abilities).

        Returns:
            True if ability effect is currently active
        """
        return len(self._active_effects) > 0 or self._is_casting

    @property
    def upgrade_level(self) -> int:
        """
        Get current upgrade level of the ability.

        Returns:
            Current upgrade level (1-5)
        """
        return self._upgrade_level

    @property
    def usage_statistics(self) -> Dict[str, Any]:
        """
        Get ability usage statistics for performance tracking.

        Returns:
            Dictionary containing usage metrics and statistics
        """
        return {
            "usage_count": self._usage_count,
            "total_damage_dealt": self._total_damage_dealt,
            "total_healing_done": self._total_healing_done,
            "upgrade_level": self._upgrade_level,
            "last_used": self._last_used,
            "average_cooldown": self.get_effective_cooldown(self._owner),
            "is_ready": self.is_ready,
            "cooldown_remaining": self.cooldown_remaining,
        }

    def can_use(self, target: Optional[Any] = None) -> bool:
        """
        Check if ability can be used with comprehensive validation.

        Args:
            target: Optional target for the ability

        Returns:
            True if ability can be used successfully
        """
        try:
            self._validate_usage(target)
            return True
        except (AbilityNotAvailableError, InsufficientEnergyError, InvalidTargetError):
            return False

    def use(self, target: Optional[Any] = None, **kwargs) -> bool:
        """
        Use the ability with comprehensive effect application.

        Args:
            target: Optional target for the ability
            **kwargs: Additional parameters for ability usage

        Returns:
            True if ability was used successfully
        """
        try:
            # Validate the ability usage
            self._validate_usage(target)

            # Start casting if required
            if self._metadata.duration > 0:
                self._start_casting()
                logger.debug(
                    f"Started casting {self.metadata.name} "
                    f"(cast time: {self._metadata.duration}s)"
                )
                return True

            # Execute the ability immediately
            return self._execute_ability(target, **kwargs)

        except (
            AbilityNotAvailableError,
            InsufficientEnergyError,
            InvalidTargetError,
        ) as e:
            logger.warning(f"Failed to use ability {self.metadata.name}: {e}")
            return False

    def update(self, delta_time: float) -> None:
        """
        Update ability state including cooldowns and active effects.

        Args:
            delta_time: Time elapsed since last update in seconds
        """
        # Update casting state
        if self._is_casting:
            self._update_casting(delta_time)

        # Update active effects
        self._update_active_effects(delta_time)

    def upgrade(self, new_level: int) -> bool:
        """
        Upgrade ability to a new level with enhanced effects.

        Args:
            new_level: Target upgrade level (1-5)

        Returns:
            True if upgrade was successful
        """
        if new_level < 1 or new_level > 5:
            logger.warning(
                f"Invalid upgrade level {new_level} for {self.metadata.name}"
            )
            return False

        if new_level <= self._upgrade_level:
            logger.warning(
                f"Cannot downgrade ability {self.metadata.name} "
                f"from level {self._upgrade_level} to {new_level}"
            )
            return False

        old_level = self._upgrade_level
        self._upgrade_level = new_level

        logger.info(
            f"Upgraded ability {self.metadata.name} "
            f"from level {old_level} to {new_level}"
        )
        return True

    def get_effect_description(self) -> str:
        """
        Get human-readable effect description with current stats.

        Returns:
            Formatted description string including current damage,
            healing, cooldown, and other relevant statistics
        """
        description = f"{self.metadata.display_name}\n"
        description += f"{self.metadata.description}\n\n"

        # Add scaled stats
        if self.metadata.damage > 0:
            scaled_damage = self.get_scaled_damage(self._owner)
            description += f"Damage: {scaled_damage:.1f}\n"

        if self.metadata.healing > 0:
            scaled_healing = self.get_scaled_healing(self._owner)
            description += f"Healing: {scaled_healing:.1f}\n"

        # Add costs and cooldown
        description += f"Energy Cost: {self.metadata.energy_cost}\n"
        description += f"Cooldown: {self.get_effective_cooldown(self._owner):.1f}s\n"

        # Add range if applicable
        if self.metadata.range > 0:
            description += f"Range: {self.get_effective_range(self._owner):.1f}\n"

        # Add upgrade level
        description += f"Level: {self._upgrade_level}/5"

        return description

    def _validate_usage(self, target: Optional[Any] = None) -> None:
        """
        Validate that the ability can be used.

        Args:
            target: The target for the ability

        Raises:
            AbilityNotAvailableError: If the ability is not available
            InsufficientEnergyError: If owner lacks energy
            InvalidTargetError: If the target is invalid
        """
        # Check if ability is ready
        if not self.is_ready:
            raise AbilityNotAvailableError(
                f"Ability {self.metadata.name} is not ready "
                f"(cooldown: {self.cooldown_remaining:.1f}s)",
                ability_name=self.metadata.name,
                cooldown_remaining=self.cooldown_remaining,
            )

        # Check energy cost
        if self._owner.stats.current_energy < self._metadata.energy_cost:
            raise InsufficientEnergyError(
                f"Insufficient energy for {self.metadata.name}: "
                f"need {self._metadata.energy_cost}, "
                f"have {self._owner.stats.current_energy}",
                required_energy=self._metadata.energy_cost,
                current_energy=self._owner.stats.current_energy,
            )

        # Validate target based on ability requirements
        self._validate_target(target)

    def _validate_target(self, target: Optional[Any] = None) -> None:
        """
        Validate the target for this ability.

        Args:
            target: The target for the ability

        Raises:
            InvalidTargetError: If the target is invalid
        """
        target_type = self._metadata.target_type

        # Check if target is required
        if target_type == AbilityTarget.ENEMY and target is None:
            raise InvalidTargetError(
                f"Ability {self.metadata.name} requires an enemy target",
                ability_name=self.metadata.name,
                target_type="enemy",
            )

        if target_type == AbilityTarget.ALLY and target is None:
            raise InvalidTargetError(
                f"Ability {self.metadata.name} requires an ally target",
                ability_name=self.metadata.name,
                target_type="ally",
            )

        # Check range if target is specified and has position
        if (
            target is not None
            and hasattr(target, "position")
            and self._metadata.range > 0
        ):
            distance = self._owner.position.distance_to(target.position)
            effective_range = self.get_effective_range(self._owner)
            if distance > effective_range:
                raise InvalidTargetError(
                    f"Target is out of range for {self.metadata.name}: "
                    f"{distance:.1f} > {effective_range:.1f}",
                    ability_name=self.metadata.name,
                    target_type="out_of_range",
                )

    def _start_casting(self) -> None:
        """Start the casting process for this ability."""
        self._is_casting = True
        self._cast_start_time = time.time()

    def _update_casting(self, delta_time: float) -> None:
        """Update casting state and complete if ready."""
        if not self._is_casting:
            return

        elapsed = time.time() - self._cast_start_time
        if elapsed >= self._metadata.duration:
            self._is_casting = False
            logger.debug(f"Completed casting {self.metadata.name}")

    def _update_active_effects(self, delta_time: float) -> None:
        """Update active effects and remove expired ones."""
        expired_effects = []

        for effect_id, effect_data in self._active_effects.items():
            effect_data["remaining_time"] -= delta_time
            if effect_data["remaining_time"] <= 0:
                expired_effects.append(effect_id)

        for effect_id in expired_effects:
            del self._active_effects[effect_id]

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """
        Execute the ability's effects.

        This is the core method that subclasses should override
        to implement their specific ability effects.

        Args:
            target: The target for the ability
            **kwargs: Additional ability-specific parameters

        Returns:
            True if ability was executed successfully
        """
        # Consume energy
        energy_cost = self._metadata.energy_cost
        if hasattr(self._owner, "consume_energy"):
            self._owner.consume_energy(energy_cost)
        else:
            # Fallback for interface compatibility
            self._owner.stats.current_energy -= energy_cost

        # Set cooldown
        self._last_used = time.time()

        # Update usage statistics
        self._usage_count += 1

        # Log the ability use
        logger.info(
            f"Character {self._owner.name} used ability {self.metadata.name} "
            f"(energy cost: {energy_cost})"
        )

        # Base implementation returns success
        # Subclasses should override this method
        return True

    def __str__(self) -> str:
        """String representation of the ability."""
        return (
            f"{self.metadata.name} ({self._metadata.ability_type.name}) - "
            f"Cost: {self._metadata.energy_cost} energy, "
            f"Cooldown: {self._metadata.cooldown:.1f}s"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the ability."""
        return (
            f"BaseAbility(name='{self.metadata.name}', "
            f"type={self._metadata.ability_type.name}, "
            f"ready={self.is_ready}, "
            f"cooldown_remaining={self.cooldown_remaining:.1f}s)"
        )

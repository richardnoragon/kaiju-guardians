#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Godzilla Implementation
The Abyssal Warden - Master of atomic energy and deep-sea combat.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
from typing import Dict, Any, Optional, List

from ..base.base_character import BaseCharacter
from ..base.character_stats import CharacterStats, Position
from ..interfaces.i_ability import AbilityMetadata, AbilityType, AbilityTarget
from ..interfaces.i_character import CharacterState
from ..abilities.base_ability import BaseAbility

logger = logging.getLogger(__name__)


class AtomicBreathAbility(BaseAbility):
    """
    Godzilla's signature atomic breath attack.

    A devastating ranged attack that deals massive damage
    and can pierce through multiple enemies.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="atomic_breath",
            display_name="Atomic Breath",
            description="Unleash a devastating beam of atomic energy",
            ability_type=AbilityType.ACTIVE,
            target_type=AbilityTarget.DIRECTION,
            cooldown=8.0,
            energy_cost=40.0,
            range=15.0,
            damage=120.0,
            area_radius=2.0,
            elemental_type="atomic",
            animation_name="godzilla_atomic_breath",
            sound_effect="atomic_charge_blast",
            visual_effect="atomic_beam_blue",
        )
        super().__init__(metadata, owner)

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the atomic breath attack."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Calculate scaled damage
        base_damage = self.get_scaled_damage(self._owner)

        # Apply damage to targets in line
        targets_hit = kwargs.get("targets_in_line", [])
        total_damage = 0.0

        for i, enemy in enumerate(targets_hit):
            # Damage reduces with each target hit
            damage_multiplier = max(0.3, 1.0 - (i * 0.2))
            final_damage = base_damage * damage_multiplier

            if hasattr(enemy, "take_damage"):
                enemy.take_damage(final_damage, "atomic", self._owner.name)
                total_damage += final_damage

        # Update statistics
        self._total_damage_dealt += total_damage

        logger.info(
            f"Godzilla's Atomic Breath hit {len(targets_hit)} targets "
            f"for {total_damage:.1f} total damage"
        )

        return True


class TailWhipAbility(BaseAbility):
    """
    Godzilla's powerful tail attack.

    A close-range area attack that can knock back enemies
    and deal significant damage.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="tail_whip",
            display_name="Tail Whip",
            description="Sweep enemies with a powerful tail attack",
            ability_type=AbilityType.ACTIVE,
            target_type=AbilityTarget.AREA,
            cooldown=5.0,
            energy_cost=25.0,
            range=6.0,
            damage=80.0,
            area_radius=4.0,
            elemental_type="physical",
            animation_name="godzilla_tail_whip",
            sound_effect="tail_whoosh_impact",
            visual_effect="dust_shockwave",
        )
        super().__init__(metadata, owner)

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the tail whip attack."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Calculate scaled damage
        base_damage = self.get_scaled_damage(self._owner)

        # Apply damage and knockback to nearby enemies
        enemies_in_range = kwargs.get("enemies_in_range", [])
        total_damage = 0.0

        for enemy in enemies_in_range:
            if hasattr(enemy, "take_damage"):
                enemy.take_damage(base_damage, "physical", self._owner.name)
                total_damage += base_damage

            # Apply knockback effect
            if hasattr(enemy, "apply_knockback"):
                knockback_force = 8.0 * (self.upgrade_level / 5.0)
                enemy.apply_knockback(self._owner.position, knockback_force)

        # Update statistics
        self._total_damage_dealt += total_damage

        logger.info(
            f"Godzilla's Tail Whip hit {len(enemies_in_range)} enemies "
            f"for {total_damage:.1f} total damage"
        )

        return True


class AbyssalRageAbility(BaseAbility):
    """
    Godzilla's ultimate ability - Abyssal Rage.

    Temporarily increases all stats and makes Godzilla
    immune to damage while dealing area damage over time.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="abyssal_rage",
            display_name="Abyssal Rage",
            description="Enter a rage state with increased power and immunity",
            ability_type=AbilityType.ULTIMATE,
            target_type=AbilityTarget.SELF,
            cooldown=45.0,
            energy_cost=80.0,
            range=0.0,
            damage=50.0,  # Damage per second to nearby enemies
            duration=8.0,
            area_radius=8.0,
            elemental_type="atomic",
            animation_name="godzilla_rage_transformation",
            sound_effect="abyssal_roar_power",
            visual_effect="atomic_aura_red",
        )
        super().__init__(metadata, owner)

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the abyssal rage transformation."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Apply rage buffs
        rage_effect = {
            "type": "abyssal_rage",
            "remaining_time": self._metadata.duration,
            "damage_multiplier": 1.5,
            "speed_multiplier": 1.3,
            "damage_immunity": True,
            "aura_damage": self.get_scaled_damage(self._owner) * 0.5,
        }

        self._active_effects["abyssal_rage"] = rage_effect

        # Apply visual and audio effects
        # Apply visual effects (placeholder for future implementation)
        # if hasattr(self._owner, "apply_visual_effect"):
        #     self._owner.apply_visual_effect("atomic_aura_red", duration)

        logger.info(
            f"Godzilla entered Abyssal Rage state "
            f"for {self._metadata.duration} seconds"
        )

        return True

    def _update_active_effects(self, delta_time: float) -> None:
        """Update rage effects and apply aura damage."""
        super()._update_active_effects(delta_time)

        # Apply aura damage to nearby enemies
        if "abyssal_rage" in self._active_effects:
            rage_data = self._active_effects["abyssal_rage"]
            aura_damage = rage_data["aura_damage"] * delta_time

            # Get enemies in aura range (would be provided by game engine)
            enemies_in_aura = []  # Placeholder

            for enemy in enemies_in_aura:
                if hasattr(enemy, "take_damage"):
                    enemy.take_damage(aura_damage, "atomic", self._owner.name)


class RegenerativeHealingAbility(BaseAbility):
    """
    Godzilla's passive regenerative healing ability.

    Continuously heals Godzilla over time, with increased
    healing when health is low.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="regenerative_healing",
            display_name="Regenerative Healing",
            description="Continuously heal over time",
            ability_type=AbilityType.PASSIVE,
            target_type=AbilityTarget.SELF,
            cooldown=0.0,
            energy_cost=0.0,
            range=0.0,
            healing=15.0,  # Healing per second
            elemental_type="biological",
            animation_name="",
            sound_effect="",
            visual_effect="healing_glow_green",
        )
        super().__init__(metadata, owner)

        # Start the passive effect immediately
        self._active_effects["regeneration"] = {
            "type": "regeneration",
            "remaining_time": float("inf"),  # Infinite duration
            "healing_per_second": metadata.healing,
        }

    def _update_active_effects(self, delta_time: float) -> None:
        """Apply regenerative healing."""
        if "regeneration" not in self._active_effects:
            return

        regen_data = self._active_effects["regeneration"]
        base_healing = regen_data["healing_per_second"]

        # Increase healing when health is low
        health_percentage = (
            self._owner.stats.current_health / self._owner.stats.max_health
        )

        if health_percentage < 0.3:
            healing_multiplier = 2.0  # Double healing when below 30%
        elif health_percentage < 0.6:
            healing_multiplier = 1.5  # 50% more healing when below 60%
        else:
            healing_multiplier = 1.0

        # Apply healing
        healing_amount = base_healing * healing_multiplier * delta_time
        scaled_healing = self.get_scaled_healing(self._owner)
        final_healing = healing_amount * (scaled_healing / base_healing)

        if hasattr(self._owner, "heal"):
            self._owner.heal(final_healing, "regeneration")

        # Update statistics
        self._total_healing_done += final_healing


class Godzilla(BaseCharacter):
    """
    Godzilla - The Abyssal Warden

    The King of Monsters, master of atomic energy and guardian of the deep.
    Godzilla excels in devastating ranged attacks and has incredible durability
    with regenerative abilities.

    Signature Abilities:
    - Atomic Breath: Devastating ranged beam attack
    - Tail Whip: Powerful area melee attack with knockback
    - Abyssal Rage: Ultimate transformation with damage immunity
    - Regenerative Healing: Passive healing over time

    Role: Tank/Damage Dealer
    Strengths: High health, powerful attacks, self-sustaining
    Weaknesses: Slower movement, high energy costs
    """

    def __init__(self, name: str = "Godzilla", position: Optional[Position] = None):
        """
        Initialize Godzilla with his base stats and abilities.

        Args:
            name: Character name (defaults to "Godzilla")
            position: Starting position (defaults to origin)
        """
        # Define Godzilla's base stats
        stats = CharacterStats(
            max_health=800.0,
            current_health=800.0,
            max_energy=200.0,
            current_energy=200.0,
            attack_power=85.0,
            defense=70.0,
            speed=45.0,
            level=1,
            experience=0,
        )

        if position is None:
            position = Position(0.0, 0.0)

        # Initialize base character
        super().__init__(
            character_id=f"godzilla_{id(self)}",
            name=name,
            character_type="Abyssal Warden",
            initial_stats=stats,
            initial_position=position,
        )

        # Initialize Godzilla's abilities
        self._initialize_abilities()

        # Set character-specific properties
        self._elemental_affinity = "atomic"
        self._size_category = "colossal"
        self._movement_types = ["walk", "swim"]

        logger.info(f"Initialized Godzilla: {name} at {position}")

    def _initialize_abilities(self) -> None:
        """Initialize Godzilla's signature abilities."""
        # Create abilities
        atomic_breath = AtomicBreathAbility(self)
        tail_whip = TailWhipAbility(self)
        abyssal_rage = AbyssalRageAbility(self)
        regenerative_healing = RegenerativeHealingAbility(self)

        # Add abilities to character
        self._add_ability("atomic_breath", atomic_breath)
        self._add_ability("tail_whip", tail_whip)
        self._add_ability("abyssal_rage", abyssal_rage)
        self._add_ability("regenerative_healing", regenerative_healing)

        logger.debug("Initialized Godzilla's abilities")

    def get_signature_abilities(self) -> List[str]:
        """Get list of Godzilla's signature abilities."""
        return ["atomic_breath", "tail_whip", "abyssal_rage", "regenerative_healing"]

    def get_elemental_affinity(self) -> str:
        """Get Godzilla's elemental affinity."""
        return self._elemental_affinity

    def get_combat_style(self) -> str:
        """Get Godzilla's combat style."""
        return "Area Control & Elemental Burst"

    def calculate_synergy_bonus(self, other_characters: List[Any]) -> float:
        """
        Calculate synergy bonus with other characters.

        Godzilla has synergies with:
        - Kong: "Titan Bond" - 15% damage bonus
        - Atomic-affinity characters: 12% damage bonus
        - Tank characters: 10% defense bonus

        Args:
            other_characters: List of other characters in the team

        Returns:
            Synergy bonus multiplier
        """
        synergy_bonus = 1.0

        for character in other_characters:
            if hasattr(character, "get_elemental_affinity"):
                affinity = character.get_elemental_affinity()

                # Titan Bond with Kong
                if affinity == "thunder":
                    synergy_bonus += 0.15
                    logger.debug("Godzilla activated Titan Bond synergy with Kong")

                # Atomic synergy
                elif affinity == "atomic":
                    synergy_bonus += 0.12
                    logger.debug("Godzilla activated Atomic synergy")

            # Tank character synergy
            if hasattr(character, "get_combat_style"):
                style = character.get_combat_style()
                if "tank" in style.lower() or "control" in style.lower():
                    synergy_bonus += 0.10
                    logger.debug("Godzilla activated Tank synergy")

        return min(synergy_bonus, 1.5)  # Cap at 50% bonus

    def get_character_info(self) -> Dict[str, Any]:
        """
        Get comprehensive character information.

        Returns:
            Dictionary containing character details and abilities
        """
        base_info = {
            "character_id": self.character_id,
            "name": self.name,
            "character_type": self.character_type,
            "level": self.stats.level,
            "health": f"{self.stats.current_health:.1f}/{self.stats.max_health:.1f}",
            "energy": f"{self.stats.current_energy:.1f}/{self.stats.max_energy:.1f}",
            "position": f"({self.position.x:.1f}, {self.position.y:.1f})",
            "state": self.state.name,
            "abilities": list(self.abilities.keys()),
        }

        # Add Godzilla-specific information
        godzilla_info = {
            "title": "The Abyssal Warden",
            "role": "Tank/Damage Dealer",
            "elemental_affinity": self._elemental_affinity,
            "size_category": self._size_category,
            "movement_types": self._movement_types,
            "signature_abilities": [
                "Atomic Breath",
                "Tail Whip",
                "Abyssal Rage",
                "Regenerative Healing",
            ],
            "strengths": [
                "High durability",
                "Devastating ranged attacks",
                "Self-sustaining healing",
                "Area damage capabilities",
            ],
            "weaknesses": [
                "Slower movement speed",
                "High energy consumption",
                "Vulnerable during ability casting",
            ],
            "lore": (
                "The ancient guardian of Earth's depths, Godzilla has awakened "
                "to defend the planet from otherworldly threats. His atomic "
                "breath can level mountains, and his regenerative abilities "
                "make him nearly unstoppable in prolonged battles."
            ),
        }

        # Merge with base info
        base_info.update(godzilla_info)
        return base_info

    def level_up(self) -> bool:
        """
        Level up Godzilla with stat improvements.

        Returns:
            True if level up was successful
        """
        # Manual level up implementation
        # old_level = self._stats.level  # Unused for now
        self._stats.level += 1

        # Godzilla-specific level up bonuses
        level = self._stats.level

        # Every 5 levels, upgrade abilities
        if level % 5 == 0:
            for ability_name in self._abilities:
                ability = self._abilities[ability_name]
                if ability.upgrade_level < 5:
                    ability.upgrade(ability.upgrade_level + 1)
                    logger.info(
                        f"Upgraded {ability_name} to level " f"{ability.upgrade_level}"
                    )

        # Every 10 levels, gain special bonuses
        if level % 10 == 0:
            # Increase atomic affinity
            self._stats.attack_power += 10.0
            logger.info(f"Godzilla gained atomic mastery bonus at level {level}")

        return True

    def take_damage(
        self, amount: float, damage_type: str = "physical", source: Optional[str] = None
    ) -> float:
        """
        Take damage with Godzilla's resistances.

        Args:
            amount: Base damage amount
            damage_type: Type of damage being dealt
            source: Source of the damage

        Returns:
            Actual damage taken after resistances
        """
        # Godzilla has resistance to atomic damage
        if damage_type == "atomic":
            amount *= 0.5  # 50% resistance to atomic damage

        # Check for damage immunity from Abyssal Rage
        if (
            "abyssal_rage" in self._abilities
            and hasattr(self._abilities["abyssal_rage"], "_active_effects")
            and "abyssal_rage" in self._abilities["abyssal_rage"]._active_effects
        ):
            logger.info("Godzilla is immune to damage during Abyssal Rage")
            return 0.0

        return super().take_damage(amount, damage_type, source)

    def __str__(self) -> str:
        """String representation of Godzilla."""
        return (
            f"Godzilla (Abyssal Warden) - Level {self._stats.level} - "
            f"HP: {self._stats.current_health:.0f}/"
            f"{self._stats.max_health:.0f}"
        )

    def __repr__(self) -> str:
        """Detailed string representation of Godzilla."""
        return (
            f"Godzilla(name='{self._name}', level={self._stats.level}, "
            f"health={self._stats.current_health:.1f}/"
            f"{self._stats.max_health:.1f}, "
            f"position={self._position}, state={self._state.name})"
        )

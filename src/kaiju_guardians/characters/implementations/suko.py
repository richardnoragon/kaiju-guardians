#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Suko Implementation
The Tunnel Runner - Master of speed, heat, and environmental manipulation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import logging
import time
from typing import Dict, Any, Optional, List

from ..base.base_character import BaseCharacter
from ..base.character_stats import CharacterStats, Position
from ..interfaces.i_ability import AbilityMetadata, AbilityType, AbilityTarget

# CharacterState and MovementType available for future use
from ..abilities.base_ability import BaseAbility

logger = logging.getLogger(__name__)


class HeatDashAbility(BaseAbility):
    """
    Suko's signature heat dash ability.

    A kinetic burst that damages enemies and allows phasing through
    hazards while leaving a trail of heat damage.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="heat_dash",
            display_name="Heat Dash",
            description=(
                "Kinetic burst that damages enemies and phases through hazards"
            ),
            ability_type=AbilityType.ACTIVE,
            target_type=AbilityTarget.DIRECTION,
            cooldown=5.0,
            energy_cost=30.0,
            range=10.0,
            damage=60.0,
            duration=1.5,
            elemental_type="heat",
            animation_name="suko_heat_dash",
            sound_effect="heat_dash_whoosh",
            visual_effect="heat_trail_orange",
        )
        super().__init__(metadata, owner)

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the heat dash ability."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Calculate scaled damage
        base_damage = self.get_scaled_damage(self._owner)

        # Get dash direction and distance
        dash_direction = kwargs.get("direction", (1.0, 0.0))
        dash_distance = kwargs.get("distance", self._metadata.range)

        # Apply dash effect
        dash_effect = {
            "type": "heat_dash",
            "remaining_time": self._metadata.duration,
            "direction": dash_direction,
            "distance": dash_distance,
            "speed_multiplier": 3.0 + (self.upgrade_level * 0.5),
            "phase_through_hazards": True,
            "heat_trail": True,
            "trail_damage": base_damage * 0.4,
        }

        self._active_effects["heat_dash"] = dash_effect

        # Apply damage to enemies in dash path
        enemies_hit = kwargs.get("enemies_in_path", [])
        total_damage = 0.0

        for enemy in enemies_hit:
            if hasattr(enemy, "take_damage"):
                # Heat dash deals full damage to enemies in path
                damage_dealt = enemy.take_damage(base_damage, "heat", self._owner.name)
                total_damage += damage_dealt

                # Apply burn effect
                if hasattr(enemy, "apply_status_effect"):
                    burn_duration = 2.0 + (self.upgrade_level * 0.3)
                    burn_damage = base_damage * 0.2
                    enemy.apply_status_effect("burning", burn_duration, burn_damage)

        # Update statistics
        self._total_damage_dealt += total_damage

        logger.info(
            f"Suko's Heat Dash hit {len(enemies_hit)} enemies "
            f"for {total_damage:.1f} total damage"
        )

        return True


class CrystalTrapAbility(BaseAbility):
    """
    Suko's crystal trap deployment ability.

    Deploys explosive crystal mines that react to enemy movement
    and can be triggered manually or automatically.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="crystal_trap",
            display_name="Crystal Trap",
            description=("Deploy explosive crystal mines that react to enemy movement"),
            ability_type=AbilityType.ACTIVE,
            target_type=AbilityTarget.POSITION,
            cooldown=8.0,
            energy_cost=40.0,
            range=8.0,
            damage=80.0,
            area_radius=4.0,
            duration=30.0,  # Trap lifetime
            elemental_type="heat",
            animation_name="suko_crystal_trap",
            sound_effect="crystal_deploy",
            visual_effect="crystal_mine_glow",
        )
        super().__init__(metadata, owner)
        self._active_traps: List[Dict[str, Any]] = []

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the crystal trap deployment."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Get trap position
        trap_position = kwargs.get("target_position")
        if not trap_position:
            logger.warning("Crystal Trap requires target position")
            return False

        # Calculate scaled damage
        base_damage = self.get_scaled_damage(self._owner)

        # Create trap data
        trap_data = {
            "id": f"trap_{len(self._active_traps)}_{time.time()}",
            "position": Position(trap_position[0], trap_position[1]),
            "damage": base_damage,
            "area_radius": self._metadata.area_radius + (self.upgrade_level * 0.5),
            "remaining_time": self._metadata.duration,
            "trigger_range": 3.0,
            "armed": True,
            "owner": self._owner,
        }

        self._active_traps.append(trap_data)

        # Limit number of active traps
        max_traps = 3 + (self.upgrade_level // 2)
        if len(self._active_traps) > max_traps:
            # Remove oldest trap
            oldest_trap = self._active_traps.pop(0)
            logger.debug(f"Removed oldest trap: {oldest_trap['id']}")

        logger.info(
            f"Suko deployed Crystal Trap at "
            f"({trap_position[0]:.1f}, {trap_position[1]:.1f})"
        )

        return True

    def trigger_trap(self, trap_id: str, enemies_in_range: List[Any]) -> float:
        """
        Manually trigger a specific trap.

        Args:
            trap_id: ID of the trap to trigger
            enemies_in_range: List of enemies within blast radius

        Returns:
            Total damage dealt
        """
        trap_data = None
        for trap in self._active_traps:
            if trap["id"] == trap_id:
                trap_data = trap
                break

        if not trap_data:
            logger.warning(f"Trap not found: {trap_id}")
            return 0.0

        # Remove trap from active list
        self._active_traps.remove(trap_data)

        # Apply damage to enemies
        total_damage = 0.0
        for enemy in enemies_in_range:
            if hasattr(enemy, "take_damage"):
                # Calculate distance-based damage falloff
                enemy_pos = getattr(enemy, "position", Position(0, 0))
                distance = trap_data["position"].distance_to(enemy_pos)
                damage_multiplier = max(
                    0.3, 1.0 - (distance / trap_data["area_radius"])
                )

                damage_dealt = enemy.take_damage(
                    trap_data["damage"] * damage_multiplier,
                    "heat",
                    self._owner.name,
                )
                total_damage += damage_dealt

                # Apply crystal shard effect
                if hasattr(enemy, "apply_status_effect"):
                    shard_duration = 1.5
                    enemy.apply_status_effect("crystal_shards", shard_duration)

        # Update statistics
        self._total_damage_dealt += total_damage

        logger.info(f"Crystal Trap {trap_id} exploded for {total_damage:.1f} damage")
        return total_damage

    def get_active_traps(self) -> List[Dict[str, Any]]:
        """Get list of currently active traps."""
        return self._active_traps.copy()

    def _update_active_effects(self, delta_time: float) -> None:
        """Update trap timers and check for auto-triggers."""
        super()._update_active_effects(delta_time)

        # Update trap timers
        expired_traps = []
        for trap in self._active_traps:
            trap["remaining_time"] -= delta_time
            if trap["remaining_time"] <= 0:
                expired_traps.append(trap)

        # Remove expired traps
        for trap in expired_traps:
            self._active_traps.remove(trap)
            logger.debug(f"Trap expired: {trap['id']}")


class TunnelInstinctAbility(BaseAbility):
    """
    Suko's tunnel instinct ability.

    Temporarily slows time during evasive maneuvers, providing
    enhanced reaction time and movement precision.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="tunnel_instinct",
            display_name="Tunnel Instinct",
            description="Temporarily slows time during evasive maneuvers",
            ability_type=AbilityType.ACTIVE,
            target_type=AbilityTarget.SELF,
            cooldown=15.0,
            energy_cost=50.0,
            range=0.0,
            damage=0.0,
            duration=3.0,
            elemental_type="kinetic",
            animation_name="suko_tunnel_instinct",
            sound_effect="time_slow_effect",
            visual_effect="time_distortion_blue",
        )
        super().__init__(metadata, owner)

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the tunnel instinct ability."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Apply time dilation effect
        instinct_effect = {
            "type": "tunnel_instinct",
            "remaining_time": self._metadata.duration + (self.upgrade_level * 0.5),
            "time_dilation": 0.3,  # 30% of normal time speed
            "movement_precision": 2.0,
            "dodge_chance_bonus": 0.4,
            "reaction_time_bonus": 3.0,
            "enhanced_awareness": True,
        }

        self._active_effects["tunnel_instinct"] = instinct_effect

        duration = instinct_effect["remaining_time"]
        logger.info(f"Suko activated Tunnel Instinct for {duration:.1f} seconds")
        return True

    def is_time_dilated(self) -> bool:
        """Check if time dilation is currently active."""
        return "tunnel_instinct" in self._active_effects

    def get_time_scale(self) -> float:
        """Get current time scale multiplier."""
        if "tunnel_instinct" in self._active_effects:
            return self._active_effects["tunnel_instinct"]["time_dilation"]
        return 1.0


class VolcanicBloomAbility(BaseAbility):
    """
    Suko's ultimate ability - Volcanic Bloom.

    Erupts a field of crystal shards that confuse and damage enemies,
    scaling with movement speed and creating area denial.
    """

    def __init__(self, owner):
        metadata = AbilityMetadata(
            name="volcanic_bloom",
            display_name="Volcanic Bloom",
            description=(
                "Erupts a field of crystal shards that confuse and damage enemies"
            ),
            ability_type=AbilityType.ULTIMATE,
            target_type=AbilityTarget.AREA,
            cooldown=60.0,
            energy_cost=80.0,
            range=12.0,
            damage=100.0,
            area_radius=8.0,
            duration=8.0,
            elemental_type="heat",
            animation_name="suko_volcanic_bloom",
            sound_effect="volcanic_eruption",
            visual_effect="crystal_shard_field",
        )
        super().__init__(metadata, owner)

    def _execute_ability(self, target: Optional[Any] = None, **kwargs) -> bool:
        """Execute the volcanic bloom ability."""
        if not super()._execute_ability(target, **kwargs):
            return False

        # Calculate scaled damage based on movement speed
        base_damage = self.get_scaled_damage(self._owner)
        movement_speed = getattr(self._owner, "_movement_speed", 0.0)
        # Up to 2x damage based on movement speed
        speed_multiplier = 1.0 + min(movement_speed / 10.0, 1.0)
        final_damage = base_damage * speed_multiplier

        # Get bloom center position
        bloom_center = kwargs.get("target_position", self._owner.position)

        # Create bloom effect
        bloom_effect = {
            "type": "volcanic_bloom",
            "remaining_time": self._metadata.duration,
            "center_position": bloom_center,
            "area_radius": self._metadata.area_radius + (self.upgrade_level * 1.0),
            "damage_per_second": final_damage * 0.3,
            "confusion_effect": True,
            "movement_impairment": 0.5,  # 50% movement speed reduction
            "crystal_density": 1.0 + (self.upgrade_level * 0.2),
        }

        self._active_effects["volcanic_bloom"] = bloom_effect

        # Apply initial damage to enemies in area
        enemies_in_area = kwargs.get("enemies_in_area", [])
        total_damage = 0.0

        for enemy in enemies_in_area:
            if hasattr(enemy, "take_damage"):
                # Initial eruption damage
                damage_dealt = enemy.take_damage(final_damage, "heat", self._owner.name)
                total_damage += damage_dealt

                # Apply confusion and movement impairment
                if hasattr(enemy, "apply_status_effect"):
                    confusion_duration = 3.0 + (self.upgrade_level * 0.5)
                    enemy.apply_status_effect("confused", confusion_duration)
                    enemy.apply_status_effect("slowed", self._metadata.duration, 0.5)

        # Update statistics
        self._total_damage_dealt += total_damage

        logger.info(
            f"Suko's Volcanic Bloom erupted for {total_damage:.1f} initial "
            f"damage (speed multiplier: {speed_multiplier:.2f})"
        )

        return True

    def _update_active_effects(self, delta_time: float) -> None:
        """Update bloom effects and apply continuous damage."""
        super()._update_active_effects(delta_time)

        # Apply continuous damage during bloom
        if "volcanic_bloom" in self._active_effects:
            # This would apply damage to enemies still in the bloom area
            # Implementation would depend on the game engine's area detection
            pass


class Suko(BaseCharacter):
    """
    Suko - The Tunnel Runner

    The enhanced human survivor from the volcanic tunnels, master of speed,
    heat manipulation, and environmental awareness. Suko excels in hit-and-run
    tactics, trap deployment, and evasive maneuvers.

    Signature Abilities:
    - Heat Dash: Kinetic burst with heat damage and hazard phasing
    - Crystal Trap: Deployable explosive mines with area damage
    - Tunnel Instinct: Time dilation for enhanced evasion and precision
    - Volcanic Bloom: Ultimate area denial with crystal shard field

    Role: Speed Skirmisher/Environmental Manipulator
    Strengths: High mobility, trap deployment, evasion, environmental awareness
    Weaknesses: Lower health, energy-dependent, vulnerable when abilities on
    cooldown
    """

    def __init__(self, name: str = "Suko", position: Optional[Position] = None):
        """
        Initialize Suko with his base stats and abilities.

        Args:
            name: Character name (defaults to "Suko")
            position: Starting position (defaults to origin)
        """
        # Define Suko's base stats (enhanced human)
        stats = CharacterStats(
            max_health=450.0,  # Lower than Kaiju but higher than normal human
            current_health=450.0,
            max_energy=300.0,  # High energy for frequent ability use
            current_energy=300.0,
            attack_power=65.0,
            defense=40.0,  # Lower defense, relies on evasion
            speed=85.0,  # Highest speed of all characters
            level=1,
            experience=0,
        )

        if position is None:
            position = Position(0.0, 0.0)

        # Initialize base character
        super().__init__(
            character_id=f"suko_{id(self)}",
            name=name,
            character_type="Tunnel Runner",
            initial_stats=stats,
            initial_position=position,
        )

        # Initialize Suko's abilities
        self._initialize_abilities()

        # Set character-specific properties
        self._elemental_affinity = "heat"
        self._secondary_affinity = "kinetic"
        self._size_category = "human"
        self._movement_types = ["walk", "run", "dash", "slide", "wall_run"]
        self._combat_style = "Speed Skirmisher & Environmental Manipulator"

        # Suko-specific properties
        self._tunnel_knowledge: Dict[str, Any] = {}
        self._environmental_hazards_immunity: List[str] = [
            "heat",
            "lava",
            "pressure",
        ]
        self._enhanced_reflexes_active = False
        self._heat_resistance = 0.8  # 80% heat resistance

        logger.info(f"Initialized Suko: {name} at {position}")

    def _initialize_abilities(self) -> None:
        """Initialize Suko's signature abilities."""
        # Create abilities
        heat_dash = HeatDashAbility(self)
        crystal_trap = CrystalTrapAbility(self)
        tunnel_instinct = TunnelInstinctAbility(self)
        volcanic_bloom = VolcanicBloomAbility(self)

        # Add abilities to character
        self._add_ability("heat_dash", heat_dash)
        self._add_ability("crystal_trap", crystal_trap)
        self._add_ability("tunnel_instinct", tunnel_instinct)
        self._add_ability("volcanic_bloom", volcanic_bloom)

        logger.debug("Initialized Suko's abilities")

    def get_signature_abilities(self) -> List[str]:
        """Get list of Suko's signature abilities."""
        return [
            "heat_dash",
            "crystal_trap",
            "tunnel_instinct",
            "volcanic_bloom",
        ]

    def get_elemental_affinity(self) -> str:
        """Get Suko's primary elemental affinity."""
        return self._elemental_affinity

    def get_secondary_affinity(self) -> str:
        """Get Suko's secondary elemental affinity."""
        return self._secondary_affinity

    def get_combat_style(self) -> str:
        """Get Suko's combat style."""
        return self._combat_style

    def calculate_synergy_bonus(self, other_characters: List[Any]) -> float:
        """
        Calculate synergy bonus with other characters.

        Suko has synergies with:
        - Godzilla: "Core Overload" - 12% damage bonus
        - Kong: "Primal Spark" - 15% speed bonus
        - Heat-affinity characters: 10% ability cooldown reduction
        - Agile characters: 8% evasion bonus

        Args:
            other_characters: List of other characters in the team

        Returns:
            Synergy bonus multiplier
        """
        synergy_bonus = 1.0

        for character in other_characters:
            if hasattr(character, "get_elemental_affinity"):
                affinity = character.get_elemental_affinity()

                # Core Overload with Godzilla
                if affinity == "atomic":
                    synergy_bonus += 0.12
                    logger.debug("Suko activated Core Overload synergy with Godzilla")

                # Primal Spark with Kong
                elif affinity == "thunder":
                    synergy_bonus += 0.15
                    logger.debug("Suko activated Primal Spark synergy with Kong")

                # Heat synergy
                elif affinity == "heat":
                    synergy_bonus += 0.10
                    logger.debug("Suko activated Heat synergy")

            # Agile character synergy
            if hasattr(character, "get_combat_style"):
                style = character.get_combat_style()
                if "agile" in style.lower() or "speed" in style.lower():
                    synergy_bonus += 0.08
                    logger.debug("Suko activated Agility synergy")

        return min(synergy_bonus, 1.6)  # Cap at 60% bonus

    def can_traverse_hazard(self, hazard_type: str) -> bool:
        """
        Check if Suko can safely traverse a specific hazard.

        Args:
            hazard_type: Type of environmental hazard

        Returns:
            True if Suko can safely traverse the hazard
        """
        return hazard_type in self._environmental_hazards_immunity

    def get_tunnel_knowledge(self, tunnel_id: str) -> Optional[Dict[str, Any]]:
        """
        Get knowledge about a specific tunnel system.

        Args:
            tunnel_id: ID of the tunnel system

        Returns:
            Tunnel knowledge data if available
        """
        return self._tunnel_knowledge.get(tunnel_id)

    def learn_tunnel_layout(self, tunnel_id: str, layout_data: Dict[str, Any]) -> None:
        """
        Learn and store tunnel layout information.

        Args:
            tunnel_id: ID of the tunnel system
            layout_data: Layout and navigation data
        """
        self._tunnel_knowledge[tunnel_id] = {
            "layout": layout_data,
            "learned_at": time.time(),
            "safety_rating": layout_data.get("safety_rating", 0.5),
            "shortcuts": layout_data.get("shortcuts", []),
            "hazards": layout_data.get("hazards", []),
        }
        logger.info(f"Suko learned tunnel layout: {tunnel_id}")

    def activate_enhanced_reflexes(self, duration: float = 5.0) -> None:
        """
        Activate enhanced reflexes for improved reaction time.

        Args:
            duration: Duration of enhanced reflexes in seconds
        """
        self._enhanced_reflexes_active = True
        # This would be handled by a status effect system in a full
        # implementation
        logger.info(f"Suko activated enhanced reflexes for {duration} seconds")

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
            "health": (
                f"{self.stats.current_health:.1f}/" f"{self.stats.max_health:.1f}"
            ),
            "energy": (
                f"{self.stats.current_energy:.1f}/" f"{self.stats.max_energy:.1f}"
            ),
            "position": f"({self.position.x:.1f}, {self.position.y:.1f})",
            "state": self.state.name,
            "abilities": list(self.abilities.keys()),
        }

        # Add Suko-specific information
        suko_info = {
            "title": "The Tunnel Runner",
            "role": "Speed Skirmisher/Environmental Manipulator",
            "species": "Human (Enhanced)",
            "age": 27,
            "elemental_affinity": self._elemental_affinity,
            "secondary_affinity": self._secondary_affinity,
            "size_category": self._size_category,
            "movement_types": self._movement_types,
            "combat_style": self._combat_style,
            "signature_abilities": [
                "Heat Dash",
                "Crystal Trap",
                "Tunnel Instinct",
                "Volcanic Bloom",
            ],
            "strengths": [
                "Exceptional speed and agility",
                "Heat and pressure immunity",
                "Trap deployment and area control",
                "Time dilation abilities",
                "Environmental navigation expertise",
            ],
            "weaknesses": [
                "Lower health than Kaiju characters",
                "High energy dependency",
                "Vulnerable when abilities are on cooldown",
                "Requires tactical positioning",
            ],
            "environmental_immunities": self._environmental_hazards_immunity,
            "tunnel_systems_known": len(self._tunnel_knowledge),
            "heat_resistance": f"{self._heat_resistance * 100:.0f}%",
            "lore": (
                "Born in the collapsing volcanic tunnels, Suko survived where "
                "others perished. Enhanced by rare volcanic crystals, he has "
                "become a master of speed and heat manipulation, using his "
                "knowledge of underground systems to outmaneuver any threat."
            ),
        }

        # Merge with base info
        base_info.update(suko_info)
        return base_info

    def level_up(self) -> bool:
        """
        Level up Suko with stat improvements.

        Returns:
            True if level up was successful
        """
        self._stats.level += 1
        level = self._stats.level

        # Suko-specific level up bonuses
        # Every 2 levels, upgrade abilities
        if level % 2 == 0:
            for ability_name in self._abilities:
                ability = self._abilities[ability_name]
                if ability.upgrade_level < 5:
                    ability.upgrade(ability.upgrade_level + 1)
                    level_info = ability.upgrade_level
                    logger.info(f"Upgraded {ability_name} to level {level_info}")

        # Every 3 levels, gain special bonuses
        if level % 3 == 0:
            # Increase speed and energy
            self._stats.speed += 8.0
            self._stats.max_energy += 20.0
            self._stats.current_energy = self._stats.max_energy
            logger.info(f"Suko gained Speed Mastery bonus at level {level}")

        # Every 5 levels, improve heat resistance
        if level % 5 == 0:
            self._heat_resistance = min(0.95, self._heat_resistance + 0.05)
            logger.info(f"Suko improved heat resistance at level {level}")

        # Every 12 levels, unlock Volcanic Bloom (if not already unlocked)
        if level >= 12 and "volcanic_bloom" not in self._abilities:
            volcanic_bloom = VolcanicBloomAbility(self)
            self._add_ability("volcanic_bloom", volcanic_bloom)
            logger.info("Suko unlocked Volcanic Bloom ability!")

        return True

    def take_damage(
        self,
        amount: float,
        damage_type: str = "physical",
        source: Optional[str] = None,
    ) -> float:
        """
        Take damage with Suko's resistances.

        Args:
            amount: Base damage amount
            damage_type: Type of damage being dealt
            source: Source of the damage

        Returns:
            Actual damage taken after resistances
        """
        # Suko has high resistance to heat damage
        if damage_type in ["heat", "fire", "lava"]:
            amount *= 1.0 - self._heat_resistance

        # Suko takes extra damage from cold/ice
        elif damage_type in ["cold", "ice", "frost"]:
            amount *= 1.3  # 30% extra damage from cold-based attacks

        # Reduced damage during Tunnel Instinct (time dilation)
        if (
            "tunnel_instinct" in self._abilities
            and hasattr(self._abilities["tunnel_instinct"], "_active_effects")
            and "tunnel_instinct" in self._abilities
        ):
            amount *= 0.6  # 40% damage reduction during time dilation

        # Enhanced reflexes provide additional damage reduction
        if self._enhanced_reflexes_active:
            amount *= 0.8  # 20% damage reduction with enhanced reflexes

        return super().take_damage(amount, damage_type, source)

    def __str__(self) -> str:
        """String representation of Suko."""
        return (
            f"Suko (Tunnel Runner) - Level {self._stats.level} - "
            f"HP: {self._stats.current_health:.0f}/"
            f"{self._stats.max_health:.0f}"
        )

    def __repr__(self) -> str:
        """Detailed string representation of Suko."""
        return (
            f"Suko(name='{self._name}', level={self._stats.level}, "
            f"health={self._stats.current_health:.1f}/"
            f"{self._stats.max_health:.1f}, "
            f"position={self._position}, state={self._state.name})"
        )

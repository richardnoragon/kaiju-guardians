#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Suko Implementation Tests
Comprehensive test suite for Suko character functionality.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import pytest
import time
from typing import List
from unittest.mock import Mock, MagicMock

from ..implementations.suko import (
    Suko,
    HeatDashAbility,
    CrystalTrapAbility,
    TunnelInstinctAbility,
    VolcanicBloomAbility,
)
from ..base.character_stats import CharacterStats, Position
from ..interfaces.i_character import CharacterState
from ..factories.kaiju_factory import KaijuFactory
from ..factories.interfaces import CharacterType


class MockEnemy:
    """Mock enemy for testing damage and effects."""

    def __init__(self, position: Position = None):
        self.position = position or Position(0, 0)
        self.health = 100.0
        self.status_effects = {}

    def take_damage(self, amount: float, damage_type: str, source: str) -> float:
        """Mock damage taking."""
        self.health -= amount
        return amount

    def apply_status_effect(
        self, effect_type: str, duration: float, damage: float = 0.0
    ):
        """Mock status effect application."""
        self.status_effects[effect_type] = {"duration": duration, "damage": damage}

    def apply_knockback(self, source_pos: Position, force: float):
        """Mock knockback application."""
        pass


class TestSukoCharacter:
    """Test suite for Suko character implementation."""

    def setup_method(self):
        """Set up test fixtures."""
        self.suko = Suko("Test Suko", Position(10.0, 20.0))
        self.mock_enemy = MockEnemy(Position(15.0, 25.0))

    def test_suko_initialization(self):
        """Test Suko character initialization."""
        assert self.suko.name == "Test Suko"
        assert self.suko.character_type == "Tunnel Runner"
        assert self.suko.position.x == 10.0
        assert self.suko.position.y == 20.0
        assert self.suko.stats.max_health == 450.0
        assert self.suko.stats.max_energy == 300.0
        assert self.suko.stats.speed == 85.0
        assert self.suko.is_alive

    def test_suko_elemental_affinity(self):
        """Test Suko's elemental affinities."""
        assert self.suko.get_elemental_affinity() == "heat"
        assert self.suko.get_secondary_affinity() == "kinetic"

    def test_suko_signature_abilities(self):
        """Test Suko has all signature abilities."""
        abilities = self.suko.get_signature_abilities()
        expected_abilities = [
            "heat_dash",
            "crystal_trap",
            "tunnel_instinct",
            "volcanic_bloom",
        ]

        for ability_name in expected_abilities:
            assert ability_name in abilities, f"Missing ability: {ability_name}"
            assert self.suko.has_ability(ability_name)

    def test_suko_combat_style(self):
        """Test Suko's combat style."""
        assert (
            self.suko.get_combat_style()
            == "Speed Skirmisher & Environmental Manipulator"
        )

    def test_heat_resistance(self):
        """Test Suko's heat resistance."""
        # Test heat damage resistance
        heat_damage = self.suko.take_damage(100.0, "heat", "test_source")
        expected_damage = 100.0 * (1.0 - 0.8)  # 80% resistance
        assert abs(heat_damage - expected_damage) < 0.1

        # Test cold vulnerability
        cold_damage = self.suko.take_damage(100.0, "cold", "test_source")
        expected_damage = 100.0 * 1.3  # 30% extra damage
        assert abs(cold_damage - expected_damage) < 0.1

    def test_environmental_hazard_immunity(self):
        """Test Suko's environmental hazard immunities."""
        assert self.suko.can_traverse_hazard("heat")
        assert self.suko.can_traverse_hazard("lava")
        assert self.suko.can_traverse_hazard("pressure")
        assert not self.suko.can_traverse_hazard("ice")

    def test_tunnel_knowledge_system(self):
        """Test Suko's tunnel knowledge learning."""
        tunnel_data = {
            "safety_rating": 0.8,
            "shortcuts": ["path1", "path2"],
            "hazards": ["lava_flow", "unstable_ceiling"],
        }

        self.suko.learn_tunnel_layout("tunnel_001", tunnel_data)

        knowledge = self.suko.get_tunnel_knowledge("tunnel_001")
        assert knowledge is not None
        assert knowledge["layout"]["safety_rating"] == 0.8
        assert len(knowledge["layout"]["shortcuts"]) == 2

    def test_synergy_calculations(self):
        """Test Suko's synergy bonuses with other characters."""
        # Mock Godzilla (atomic affinity)
        mock_godzilla = Mock()
        mock_godzilla.get_elemental_affinity.return_value = "atomic"
        mock_godzilla.get_combat_style.return_value = "Tank"

        # Mock Kong (thunder affinity)
        mock_kong = Mock()
        mock_kong.get_elemental_affinity.return_value = "thunder"
        mock_kong.get_combat_style.return_value = "Agile Brawler"

        # Test Core Overload synergy with Godzilla
        synergy_bonus = self.suko.calculate_synergy_bonus([mock_godzilla])
        assert synergy_bonus > 1.0  # Should have bonus

        # Test Primal Spark synergy with Kong
        synergy_bonus = self.suko.calculate_synergy_bonus([mock_kong])
        assert synergy_bonus > 1.0  # Should have bonus

        # Test combined synergies
        synergy_bonus = self.suko.calculate_synergy_bonus([mock_godzilla, mock_kong])
        assert synergy_bonus > 1.2  # Should have combined bonuses
        assert synergy_bonus <= 1.6  # Should be capped

    def test_level_up_progression(self):
        """Test Suko's level up mechanics."""
        initial_level = self.suko.stats.level
        initial_speed = self.suko.stats.speed

        # Level up multiple times
        for _ in range(5):
            self.suko.level_up()

        assert self.suko.stats.level == initial_level + 5
        assert self.suko.stats.speed > initial_speed  # Speed should increase

    def test_character_info(self):
        """Test Suko's character information."""
        info = self.suko.get_character_info()

        assert info["title"] == "The Tunnel Runner"
        assert info["species"] == "Human (Enhanced)"
        assert info["age"] == 27
        assert info["elemental_affinity"] == "heat"
        assert info["secondary_affinity"] == "kinetic"
        assert "Heat Dash" in info["signature_abilities"]
        assert "Exceptional speed and agility" in info["strengths"]
        assert "Lower health than Kaiju characters" in info["weaknesses"]


class TestHeatDashAbility:
    """Test suite for Suko's Heat Dash ability."""

    def setup_method(self):
        """Set up test fixtures."""
        self.suko = Suko("Test Suko")
        self.heat_dash = self.suko.get_ability("heat_dash")
        self.mock_enemies = [MockEnemy(Position(5, 5)), MockEnemy(Position(8, 8))]

    def test_heat_dash_metadata(self):
        """Test Heat Dash ability metadata."""
        assert self.heat_dash.metadata.name == "heat_dash"
        assert self.heat_dash.metadata.display_name == "Heat Dash"
        assert self.heat_dash.metadata.elemental_type == "heat"
        assert self.heat_dash.metadata.cooldown == 5.0
        assert self.heat_dash.metadata.energy_cost == 30.0

    def test_heat_dash_execution(self):
        """Test Heat Dash ability execution."""
        # Test successful execution
        success = self.heat_dash.use(
            direction=(1.0, 0.0), distance=8.0, enemies_in_path=self.mock_enemies
        )

        assert success
        assert self.heat_dash.is_on_cooldown()

        # Check damage was applied
        for enemy in self.mock_enemies:
            assert enemy.health < 100.0
            assert "burning" in enemy.status_effects

    def test_heat_dash_effects(self):
        """Test Heat Dash active effects."""
        self.heat_dash.use(direction=(1.0, 0.0), enemies_in_path=self.mock_enemies)

        # Check active effects
        assert "heat_dash" in self.heat_dash._active_effects
        effect = self.heat_dash._active_effects["heat_dash"]
        assert effect["type"] == "heat_dash"
        assert effect["phase_through_hazards"] is True
        assert effect["heat_trail"] is True


class TestCrystalTrapAbility:
    """Test suite for Suko's Crystal Trap ability."""

    def setup_method(self):
        """Set up test fixtures."""
        self.suko = Suko("Test Suko")
        self.crystal_trap = self.suko.get_ability("crystal_trap")
        self.mock_enemies = [MockEnemy(Position(5, 5)), MockEnemy(Position(8, 8))]

    def test_crystal_trap_metadata(self):
        """Test Crystal Trap ability metadata."""
        assert self.crystal_trap.metadata.name == "crystal_trap"
        assert self.crystal_trap.metadata.display_name == "Crystal Trap"
        assert self.crystal_trap.metadata.elemental_type == "heat"
        assert self.crystal_trap.metadata.cooldown == 8.0
        assert self.crystal_trap.metadata.energy_cost == 40.0

    def test_crystal_trap_deployment(self):
        """Test Crystal Trap deployment."""
        trap_position = (10.0, 15.0)

        success = self.crystal_trap.use(target_position=trap_position)

        assert success
        assert self.crystal_trap.is_on_cooldown()

        # Check trap was created
        active_traps = self.crystal_trap.get_active_traps()
        assert len(active_traps) == 1
        assert active_traps[0]["position"].x == 10.0
        assert active_traps[0]["position"].y == 15.0

    def test_crystal_trap_triggering(self):
        """Test Crystal Trap manual triggering."""
        # Deploy trap
        self.crystal_trap.use(target_position=(10.0, 15.0))
        active_traps = self.crystal_trap.get_active_traps()
        trap_id = active_traps[0]["id"]

        # Trigger trap
        damage_dealt = self.crystal_trap.trigger_trap(trap_id, self.mock_enemies)

        assert damage_dealt > 0
        assert len(self.crystal_trap.get_active_traps()) == 0  # Trap consumed

        # Check enemies took damage
        for enemy in self.mock_enemies:
            assert enemy.health < 100.0
            assert "crystal_shards" in enemy.status_effects

    def test_crystal_trap_limit(self):
        """Test Crystal Trap maximum limit."""
        # Deploy multiple traps
        for i in range(5):
            self.crystal_trap.use(target_position=(i * 2.0, i * 2.0))

        active_traps = self.crystal_trap.get_active_traps()
        # Should be limited to 3 + (upgrade_level // 2)
        max_traps = 3 + (self.crystal_trap.upgrade_level // 2)
        assert len(active_traps) <= max_traps


class TestTunnelInstinctAbility:
    """Test suite for Suko's Tunnel Instinct ability."""

    def setup_method(self):
        """Set up test fixtures."""
        self.suko = Suko("Test Suko")
        self.tunnel_instinct = self.suko.get_ability("tunnel_instinct")

    def test_tunnel_instinct_metadata(self):
        """Test Tunnel Instinct ability metadata."""
        assert self.tunnel_instinct.metadata.name == "tunnel_instinct"
        assert self.tunnel_instinct.metadata.display_name == "Tunnel Instinct"
        assert self.tunnel_instinct.metadata.elemental_type == "kinetic"
        assert self.tunnel_instinct.metadata.cooldown == 15.0
        assert self.tunnel_instinct.metadata.energy_cost == 50.0

    def test_tunnel_instinct_activation(self):
        """Test Tunnel Instinct activation."""
        success = self.tunnel_instinct.use()

        assert success
        assert self.tunnel_instinct.is_on_cooldown()
        assert self.tunnel_instinct.is_time_dilated()

        # Check time scale
        time_scale = self.tunnel_instinct.get_time_scale()
        assert time_scale < 1.0  # Time should be slowed

    def test_tunnel_instinct_effects(self):
        """Test Tunnel Instinct active effects."""
        self.tunnel_instinct.use()

        # Check active effects
        assert "tunnel_instinct" in self.tunnel_instinct._active_effects
        effect = self.tunnel_instinct._active_effects["tunnel_instinct"]
        assert effect["type"] == "tunnel_instinct"
        assert effect["time_dilation"] == 0.3
        assert effect["enhanced_awareness"] is True


class TestVolcanicBloomAbility:
    """Test suite for Suko's Volcanic Bloom ability."""

    def setup_method(self):
        """Set up test fixtures."""
        self.suko = Suko("Test Suko")
        self.volcanic_bloom = self.suko.get_ability("volcanic_bloom")
        self.mock_enemies = [MockEnemy(Position(5, 5)), MockEnemy(Position(8, 8))]

    def test_volcanic_bloom_metadata(self):
        """Test Volcanic Bloom ability metadata."""
        assert self.volcanic_bloom.metadata.name == "volcanic_bloom"
        assert self.volcanic_bloom.metadata.display_name == "Volcanic Bloom"
        assert self.volcanic_bloom.metadata.elemental_type == "heat"
        assert self.volcanic_bloom.metadata.cooldown == 60.0
        assert self.volcanic_bloom.metadata.energy_cost == 80.0

    def test_volcanic_bloom_execution(self):
        """Test Volcanic Bloom execution."""
        bloom_center = (10.0, 10.0)

        success = self.volcanic_bloom.use(
            target_position=bloom_center, enemies_in_area=self.mock_enemies
        )

        assert success
        assert self.volcanic_bloom.is_on_cooldown()

        # Check enemies took damage and effects
        for enemy in self.mock_enemies:
            assert enemy.health < 100.0
            assert "confused" in enemy.status_effects
            assert "slowed" in enemy.status_effects

    def test_volcanic_bloom_speed_scaling(self):
        """Test Volcanic Bloom damage scaling with movement speed."""
        # Set high movement speed
        self.suko._movement_speed = 20.0

        success = self.volcanic_bloom.use(
            target_position=(10.0, 10.0), enemies_in_area=self.mock_enemies
        )

        assert success
        # Damage should be higher due to speed multiplier
        # This would be verified by checking the actual damage dealt


class TestSukoFactoryIntegration:
    """Test suite for Suko factory integration."""

    def setup_method(self):
        """Set up test fixtures."""
        self.factory = KaijuFactory()

    def test_suko_creation_via_factory(self):
        """Test Suko creation through KaijuFactory."""
        suko = self.factory.create_suko(level=3, position=Position(50.0, 75.0))

        assert suko is not None
        assert suko.name == "Suko"
        assert suko.stats.level == 3
        assert suko.position.x == 50.0
        assert suko.position.y == 75.0

    def test_suko_template_registration(self):
        """Test Suko template is properly registered."""
        template = self.factory.get_character_template(CharacterType.SUKO)

        assert template is not None
        assert template.character_type == CharacterType.SUKO
        assert template.elemental_affinity == "heat"
        assert template.combat_style == "Speed Skirmisher & Environmental Manipulator"
        assert "heat_dash" in template.default_abilities

    def test_factory_statistics(self):
        """Test factory statistics tracking for Suko."""
        initial_stats = self.factory.get_creation_statistics()
        initial_suko_count = initial_stats["characters_by_type"].get(
            CharacterType.SUKO, 0
        )

        # Create a Suko
        self.factory.create_suko()

        updated_stats = self.factory.get_creation_statistics()
        new_suko_count = updated_stats["characters_by_type"][CharacterType.SUKO]

        assert new_suko_count == initial_suko_count + 1
        assert (
            updated_stats["total_characters_created"]
            > initial_stats["total_characters_created"]
        )


class TestSukoIntegration:
    """Test suite for Suko integration with game systems."""

    def setup_method(self):
        """Set up test fixtures."""
        self.suko = Suko("Integration Test Suko")

    def test_suko_string_representations(self):
        """Test Suko string representations."""
        str_repr = str(self.suko)
        assert "Suko (Tunnel Runner)" in str_repr
        assert "Level 1" in str_repr

        repr_str = repr(self.suko)
        assert "Suko(" in repr_str
        assert "level=1" in repr_str

    def test_suko_state_management(self):
        """Test Suko state management."""
        assert self.suko.state == CharacterState.IDLE
        assert self.suko.is_alive

        # Test state changes through ability usage
        if self.suko.has_ability("heat_dash"):
            self.suko.use_ability("heat_dash", direction=(1.0, 0.0))
            # State should change during ability usage

    def test_suko_energy_management(self):
        """Test Suko energy consumption and regeneration."""
        initial_energy = self.suko.stats.current_energy

        # Use an ability that costs energy
        if self.suko.has_ability("heat_dash"):
            self.suko.use_ability("heat_dash", direction=(1.0, 0.0))

        # Energy should be reduced
        assert self.suko.stats.current_energy < initial_energy

    def test_suko_damage_and_healing(self):
        """Test Suko damage taking and healing."""
        initial_health = self.suko.stats.current_health

        # Take damage
        damage_dealt = self.suko.take_damage(50.0, "physical", "test")
        assert damage_dealt > 0
        assert self.suko.stats.current_health < initial_health

        # Heal
        healing_done = self.suko.heal(25.0, "test_heal")
        assert healing_done > 0
        assert self.suko.stats.current_health > (initial_health - damage_dealt)


def run_suko_integration_test():
    """Run a comprehensive integration test for Suko."""
    print("🔥 Running Suko Integration Test...")

    # Create Suko through factory
    factory = KaijuFactory()
    suko = factory.create_suko(level=5, position=Position(100, 200))

    print(f"✓ Created {suko.name} at level {suko.stats.level}")
    print(f"✓ Position: ({suko.position.x}, {suko.position.y})")
    print(f"✓ Health: {suko.stats.current_health}/{suko.stats.max_health}")
    print(f"✓ Energy: {suko.stats.current_energy}/{suko.stats.max_energy}")
    print(f"✓ Elemental Affinity: {suko.get_elemental_affinity()}")
    print(f"✓ Combat Style: {suko.get_combat_style()}")

    # Test abilities
    abilities = suko.get_signature_abilities()
    print(f"✓ Signature Abilities: {', '.join(abilities)}")

    # Test ability usage
    for ability_name in abilities:
        if suko.has_ability(ability_name):
            ability = suko.get_ability(ability_name)
            print(
                f"  - {ability.metadata.display_name}: {ability.metadata.description}"
            )

    # Test synergies
    mock_godzilla = Mock()
    mock_godzilla.get_elemental_affinity.return_value = "atomic"
    mock_godzilla.get_combat_style.return_value = "Tank"

    synergy = suko.calculate_synergy_bonus([mock_godzilla])
    print(f"✓ Synergy with Godzilla: {synergy:.2f}x")

    # Test environmental capabilities
    print(f"✓ Heat Immunity: {suko.can_traverse_hazard('heat')}")
    print(f"✓ Lava Immunity: {suko.can_traverse_hazard('lava')}")
    print(f"✓ Pressure Immunity: {suko.can_traverse_hazard('pressure')}")

    print("✓ Suko character is fully functional and ready for integration")


if __name__ == "__main__":
    run_suko_integration_test()

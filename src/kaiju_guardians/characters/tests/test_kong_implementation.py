#!/usr/bin/env python3
"""
Kong Character Implementation Tests
Comprehensive tests for Kong character functionality.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import pytest
import time
from typing import List

from ..implementations.kong import Kong
from ..base.character_stats import Position
from ..interfaces.i_character import CharacterState, MovementType
from ..factories.kaiju_factory import KaijuFactory
from ..factories.interfaces import CharacterType


class TestKongImplementation:
    """Test suite for Kong character implementation."""

    def test_kong_initialization(self):
        """Test Kong character initialization."""
        kong = Kong("Test Kong", Position(10.0, 20.0))

        assert kong.name == "Test Kong"
        assert kong.character_type == "Primal Guardian"
        assert kong.position.x == 10.0
        assert kong.position.y == 20.0
        assert kong.is_alive
        assert kong.state == CharacterState.IDLE

        # Check Kong-specific stats
        assert kong.stats.max_health == 650.0
        assert kong.stats.max_energy == 250.0
        assert kong.stats.speed == 70.0  # Higher than Godzilla

        print("✓ Kong initialization test passed")

    def test_kong_abilities(self):
        """Test Kong's signature abilities."""
        kong = Kong()

        # Check all signature abilities are present
        expected_abilities = [
            "barrel_throw",
            "thunder_fist",
            "climbing_leap",
            "primal_rage",
            "environmental_awareness",
        ]

        for ability_name in expected_abilities:
            assert kong.has_ability(ability_name), f"Missing ability: {ability_name}"
            ability = kong.get_ability(ability_name)
            assert ability is not None
            assert ability.metadata.name == ability_name

        print("✓ Kong abilities test passed")

    def test_kong_elemental_affinity(self):
        """Test Kong's elemental affinity and resistances."""
        kong = Kong()

        # Check elemental affinity
        assert kong.get_elemental_affinity() == "thunder"

        # Test thunder resistance
        initial_health = kong.stats.current_health
        thunder_damage = kong.take_damage(100.0, "thunder")
        expected_damage = 100.0 * 0.3  # 70% resistance
        assert abs(thunder_damage - expected_damage) < 1.0

        # Test fire vulnerability
        kong.heal(100.0)  # Reset health
        fire_damage = kong.take_damage(100.0, "fire")
        expected_damage = 100.0 * 1.2  # 20% extra damage
        assert abs(fire_damage - expected_damage) < 1.0

        print("✓ Kong elemental affinity test passed")

    def test_barrel_throw_ability(self):
        """Test Kong's barrel throw ability."""
        kong = Kong()
        barrel_throw = kong.get_ability("barrel_throw")

        assert barrel_throw is not None
        assert barrel_throw.metadata.damage == 75.0
        assert barrel_throw.metadata.range == 12.0
        assert barrel_throw.metadata.elemental_type == "physical"

        # Test ability usage (mock targets)
        mock_targets = [
            {"enemy": MockEnemy(), "direct_hit": True},
            {"enemy": MockEnemy(), "direct_hit": False},
        ]

        success = barrel_throw.use(None, targets_hit=mock_targets)
        assert success

        print("✓ Kong barrel throw test passed")

    def test_thunder_fist_ability(self):
        """Test Kong's thunder fist ability."""
        kong = Kong()
        thunder_fist = kong.get_ability("thunder_fist")

        assert thunder_fist is not None
        assert thunder_fist.metadata.damage == 90.0
        assert thunder_fist.metadata.elemental_type == "thunder"

        # Test ability usage with chain targets
        primary_target = MockEnemy()
        chain_targets = [MockEnemy(), MockEnemy()]

        success = thunder_fist.use(primary_target, chain_targets=chain_targets)
        assert success

        print("✓ Kong thunder fist test passed")

    def test_climbing_leap_ability(self):
        """Test Kong's climbing leap ability."""
        kong = Kong()
        climbing_leap = kong.get_ability("climbing_leap")

        assert climbing_leap is not None
        assert climbing_leap.metadata.range == 15.0
        assert climbing_leap.metadata.duration == 2.0

        # Test leap to target position
        target_position = (50.0, 100.0)
        success = climbing_leap.use(None, target_position=target_position)
        assert success

        print("✓ Kong climbing leap test passed")

    def test_primal_rage_ability(self):
        """Test Kong's ultimate primal rage ability."""
        kong = Kong()
        primal_rage = kong.get_ability("primal_rage")

        assert primal_rage is not None
        assert primal_rage.metadata.ability_type.name == "ULTIMATE"
        assert primal_rage.metadata.duration == 10.0
        assert primal_rage.metadata.cooldown == 50.0

        # Test rage activation
        success = primal_rage.use()
        assert success
        assert primal_rage.is_active

        print("✓ Kong primal rage test passed")

    def test_environmental_awareness(self):
        """Test Kong's environmental awareness ability."""
        kong = Kong()
        env_awareness = kong.get_ability("environmental_awareness")

        assert env_awareness is not None
        assert env_awareness.metadata.ability_type.name == "PASSIVE"
        assert env_awareness.is_active  # Should be active immediately

        print("✓ Kong environmental awareness test passed")

    def test_kong_synergy_calculation(self):
        """Test Kong's synergy bonus calculations."""
        kong = Kong()

        # Test with mock Godzilla (atomic affinity)
        mock_godzilla = MockCharacter("atomic", "Area Control")
        synergy_bonus = kong.calculate_synergy_bonus([mock_godzilla])
        assert synergy_bonus > 1.0  # Should have Titan Bond bonus

        # Test with thunder character
        mock_thunder = MockCharacter("thunder", "Lightning Striker")
        synergy_bonus = kong.calculate_synergy_bonus([mock_thunder])
        assert synergy_bonus > 1.0  # Should have thunder synergy

        print("✓ Kong synergy calculation test passed")

    def test_kong_level_up(self):
        """Test Kong's level up mechanics."""
        kong = Kong()
        initial_level = kong.stats.level

        # Test level up
        success = kong.level_up()
        assert success
        assert kong.stats.level == initial_level + 1

        # Test ability upgrades at level 3
        kong._stats.level = 2
        kong.level_up()  # Should trigger ability upgrades

        print("✓ Kong level up test passed")

    def test_environmental_interaction(self):
        """Test Kong's environmental interaction capabilities."""
        kong = Kong()

        # Test surface climbing check
        mock_wall = MockSurface("wall")
        assert kong.can_climb_surface(mock_wall)

        mock_water = MockSurface("water")
        assert not kong.can_climb_surface(mock_water)

        print("✓ Kong environmental interaction test passed")

    def test_kong_factory_creation(self):
        """Test Kong creation through KaijuFactory."""
        factory = KaijuFactory()

        # Test Kong creation
        kong = factory.create_kong(level=5, position=Position(25.0, 35.0))

        assert kong is not None
        assert kong.name == "Kong"
        assert kong.stats.level == 5
        assert kong.position.x == 25.0
        assert kong.position.y == 35.0

        print("✓ Kong factory creation test passed")

    def test_kong_character_info(self):
        """Test Kong's character information."""
        kong = Kong()
        info = kong.get_character_info()

        assert info["title"] == "The Primal Guardian"
        assert info["role"] == "Agile Brawler/Mobility Specialist"
        assert info["elemental_affinity"] == "thunder"
        assert "High mobility and agility" in info["strengths"]
        assert "Environmental interaction" in info["strengths"]

        print("✓ Kong character info test passed")

    def test_kong_movement_and_state(self):
        """Test Kong's movement and state management."""
        kong = Kong()

        # Test movement
        target_pos = Position(100.0, 150.0)
        success = kong.move_to(target_pos, MovementType.RUN)
        assert success

        # Test state changes
        assert kong.can_act()
        assert kong.is_alive

        print("✓ Kong movement and state test passed")


class MockEnemy:
    """Mock enemy for testing combat abilities."""

    def __init__(self):
        self.health = 100.0
        self.position = Position(0.0, 0.0)

    def take_damage(self, amount: float, damage_type: str, source: str) -> float:
        self.health -= amount
        return amount

    def apply_knockback(self, source_pos: Position, force: float):
        pass

    def apply_status_effect(self, effect_type: str, duration: float):
        pass


class MockCharacter:
    """Mock character for testing synergies."""

    def __init__(self, affinity: str, combat_style: str):
        self._affinity = affinity
        self._combat_style = combat_style

    def get_elemental_affinity(self) -> str:
        return self._affinity

    def get_combat_style(self) -> str:
        return self._combat_style


class MockSurface:
    """Mock surface for testing climbing."""

    def __init__(self, surface_type: str):
        self.surface_type = surface_type


if __name__ == "__main__":
    # Run all tests
    test_suite = TestKongImplementation()

    print("Running Kong Implementation Tests...")
    print("=" * 50)

    try:
        test_suite.test_kong_initialization()
        test_suite.test_kong_abilities()
        test_suite.test_kong_elemental_affinity()
        test_suite.test_barrel_throw_ability()
        test_suite.test_thunder_fist_ability()
        test_suite.test_climbing_leap_ability()
        test_suite.test_primal_rage_ability()
        test_suite.test_environmental_awareness()
        test_suite.test_kong_synergy_calculation()
        test_suite.test_kong_level_up()
        test_suite.test_environmental_interaction()
        test_suite.test_kong_factory_creation()
        test_suite.test_kong_character_info()
        test_suite.test_kong_movement_and_state()

        print("=" * 50)
        print("🎉 All Kong Implementation Tests Passed!")
        print(f"✓ Kong character is fully functional and ready for integration")

    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        raise

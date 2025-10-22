#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Performance Benchmarks
Performance tests for combat system components.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import time

import pytest

from kaiju_guardians.combat.enemies import EnemyType
from kaiju_guardians.combat.implementations.combat_factory import CombatFactory


class TestCombatPerformance:
    """Performance benchmarks for combat system."""

    def test_combat_initialization_performance(self):
        """Test combat initialization performance."""
        factory = CombatFactory()
        enemies = factory.create_enemy_group([EnemyType.CRYSTAL_BEAST] * 10, level=5)

        start = time.perf_counter()
        combat_system = factory.create_combat_system()
        combat_id = combat_system.start_combat(enemies)
        duration = time.perf_counter() - start

        assert duration < 0.1  # Should initialize in <100ms
        combat_system.end_combat(combat_id)

    def test_damage_calculation_performance(self):
        """Test damage calculation speed."""
        factory = CombatFactory()
        calc = factory.create_damage_calculator()
        attacker = factory.create_enemy(EnemyType.CRYSTAL_BEAST, 5)
        target = factory.create_enemy(EnemyType.SHADOW_GUARDIAN, 5)

        from kaiju_guardians.combat.interfaces.i_combat_system import (
            ActionType,
            CombatAction,
            DamageType,
        )

        action = CombatAction(
            action_id="test",
            actor_id=attacker.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=[target.combat_id],
        )

        start = time.perf_counter()
        for _ in range(1000):
            calc.calculate_damage(attacker, target, 50.0, DamageType.PHYSICAL, action)
        duration = time.perf_counter() - start

        # Should handle 1000 calculations in <100ms
        assert duration < 0.1
        assert duration / 1000 < 0.0001  # <0.1ms per calculation


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

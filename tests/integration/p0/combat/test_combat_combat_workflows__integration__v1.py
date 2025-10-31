#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Integration Tests
End-to-end integration tests for complete combat workflows.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import pytest

from kaiju_guardians.combat.combat_encounters import EncounterManager
from kaiju_guardians.combat.enemies import EnemyType
from kaiju_guardians.combat.implementations.combat_factory import CombatFactory


class TestCompleteHuman:
    """Integration tests for complete combat scenarios."""

    def test_full_combat_encounter(self):
        """Test a complete combat encounter from start to finish."""
        factory = CombatFactory()
        combat_system = factory.create_combat_system()

        # Create enemies
        enemies = factory.create_enemy_group(
            [EnemyType.CRYSTAL_BEAST, EnemyType.SHADOW_GUARDIAN], level=3
        )

        # Start combat
        combat_id = combat_system.start_combat(enemies)
        assert combat_id is not None

        # Get combat info
        info = combat_system.get_combat_info(combat_id)
        assert len(info["participants"]) == 2

        # End combat
        results = combat_system.end_combat(combat_id)
        assert "duration" in results

    def test_encounter_manager_workflow(self):
        """Test encounter manager creating and managing encounters."""
        manager = EncounterManager()

        # Get predefined encounter
        encounter = manager.get_encounter("temple_tutorial")
        assert encounter is not None
        assert encounter.difficulty.value == "tutorial"

        # Spawn enemies
        factory = CombatFactory()
        enemies = encounter.spawn_enemies(factory)
        assert len(enemies) > 0

        # Calculate rewards
        exp = encounter.get_experience_reward()
        assert exp > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

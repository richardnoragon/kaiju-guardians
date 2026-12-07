#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat System Unit Tests
Comprehensive unit tests for all combat system components.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

import time
from copy import deepcopy
from typing import List
from unittest.mock import MagicMock, Mock

import pytest

from kaiju_guardians.combat.enemies import (
    AncientConstruct,
    CrystalBeast,
    ShadowGuardian,
)
from kaiju_guardians.combat.implementations.combat_factory import CombatFactory
from kaiju_guardians.combat.implementations.combat_system import CombatSystem
from kaiju_guardians.combat.implementations.damage_calculator import (
    DamageCalculator,
)
from kaiju_guardians.combat.implementations.status_effect_manager import (
    StatusEffectManager,
)
from kaiju_guardians.combat.implementations.turn_manager import TurnManager
from kaiju_guardians.combat.interfaces.i_combat_system import (
    ActionType,
    CombatAction,
    CombatState,
    DamageType,
    StatusEffect,
    StatusEffectType,
)

# Test Fixtures


@pytest.fixture
def mock_participant():
    """Create mock combat participant."""
    participant = Mock()
    participant.combat_id = "test_char_1"
    participant.is_alive = True
    participant.current_health = 100.0
    participant.max_health = 100.0
    participant.get_available_actions.return_value = [
        "basic_attack",
        "defend",
    ]
    participant.can_perform_action.return_value = True
    participant.get_active_status_effects.return_value = []
    participant.get_elemental_affinity.return_value = "physical"

    # Create mock stats
    participant.stats = Mock()
    participant.stats.level = 5
    participant.stats.attack_power = 50
    participant.stats.defense = 30
    participant.stats.speed = 50

    return participant


@pytest.fixture
def damage_calculator():
    """Create damage calculator instance."""
    return DamageCalculator()


@pytest.fixture
def status_manager():
    """Create status effect manager instance."""
    return StatusEffectManager()


@pytest.fixture
def turn_manager():
    """Create turn manager instance."""
    return TurnManager()


@pytest.fixture
def combat_system():
    """Create combat system instance."""
    return CombatSystem()


@pytest.fixture
def combat_factory():
    """Create combat factory instance."""
    return CombatFactory()


# DamageCalculator Tests


class TestDamageCalculator:
    """Test suite for DamageCalculator."""

    def test_basic_damage_calculation(self, damage_calculator, mock_participant):
        """Test basic damage calculation."""
        attacker = mock_participant
        target = mock_participant

        action = CombatAction(
            action_id="test_1",
            actor_id=attacker.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=[target.combat_id],
        )

        result = damage_calculator.calculate_damage(
            attacker, target, 50.0, DamageType.PHYSICAL, action
        )

        assert result is not None
        assert result.base_damage == 50.0
        assert result.final_damage > 0
        assert result.damage_type == DamageType.PHYSICAL

    def test_critical_hit_calculation(self, damage_calculator, mock_participant):
        """Test critical hit mechanics."""
        attacker = mock_participant
        target = mock_participant

        action = CombatAction(
            action_id="test_2",
            actor_id=attacker.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=[target.combat_id],
        )

        # Run multiple times to test probability
        crit_count = 0
        iterations = 100

        for _ in range(iterations):
            is_crit, multiplier = damage_calculator.calculate_critical_hit(
                attacker, target, action
            )
            if is_crit:
                crit_count += 1
                assert multiplier >= 2.0  # At least 2x damage

        # Should have some crits (statistical test)
        assert crit_count > 0
        assert crit_count < iterations  # Not all crits

    def test_elemental_effectiveness(self, damage_calculator):
        """Test elemental effectiveness matrix."""
        # Thunder vs Heat should be effective
        effectiveness = damage_calculator.calculate_elemental_effectiveness(
            "thunder", "heat"
        )
        assert effectiveness > 1.0

        # Same element should resist
        effectiveness = damage_calculator.calculate_elemental_effectiveness(
            "atomic", "atomic"
        )
        assert effectiveness < 1.0

    def test_resistance_application(self, damage_calculator, mock_participant):
        """Test damage resistance mechanics."""
        target = mock_participant

        resisted_damage = damage_calculator.apply_resistances(
            target, 100.0, DamageType.PHYSICAL
        )

        # Should reduce damage based on defense
        assert resisted_damage < 100.0
        assert resisted_damage > 0

    def test_damage_variance(self, damage_calculator, mock_participant):
        """Test random damage variance."""
        attacker = mock_participant
        target = mock_participant

        action = CombatAction(
            action_id="test_3",
            actor_id=attacker.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=[target.combat_id],
        )

        damages = []
        for _ in range(50):
            result = damage_calculator.calculate_damage(
                attacker, target, 50.0, DamageType.PHYSICAL, action
            )
            damages.append(result.final_damage)

        # Should have variance
        assert len(set(damages)) > 1
        assert min(damages) < max(damages)


# StatusEffectManager Tests


class TestStatusEffectManager:
    """Test suite for StatusEffectManager."""

    def test_apply_status_effect(self, status_manager):
        """Test applying status effects."""
        effect = status_manager.create_effect(
            effect_type=StatusEffectType.BURNING,
            source_id="attacker_1",
            target_id="target_1",
            duration=5.0,
            intensity=1.0,
            tick_damage=10.0,
        )

        assert status_manager.apply_effect(effect)

        # Check effect is active
        active_effects = status_manager.get_active_effects("target_1")
        assert len(active_effects) == 1
        assert active_effects[0].effect_type == StatusEffectType.BURNING

    def test_effect_stacking(self, status_manager):
        """Test stackable effect behavior."""
        # Apply first burning effect
        effect1 = status_manager.create_effect(
            effect_type=StatusEffectType.BURNING,
            source_id="attacker_1",
            target_id="target_1",
            duration=5.0,
            intensity=1.0,
            tick_damage=10.0,
        )
        status_manager.apply_effect(effect1)

        # Apply second burning effect
        effect2 = status_manager.create_effect(
            effect_type=StatusEffectType.BURNING,
            source_id="attacker_2",
            target_id="target_1",
            duration=3.0,
            intensity=1.0,
            tick_damage=10.0,
        )
        status_manager.apply_effect(effect2)

        # Should stack intensity
        active_effects = status_manager.get_active_effects("target_1")
        assert len(active_effects) == 1  # Same effect type
        assert active_effects[0].intensity == 2.0  # Stacked

    def test_effect_expiration(self, status_manager):
        """Test effect expiration over time."""
        effect = status_manager.create_effect(
            effect_type=StatusEffectType.STUNNED,
            source_id="attacker_1",
            target_id="target_1",
            duration=1.0,  # Short duration
            intensity=1.0,
        )
        status_manager.apply_effect(effect)

        # Update past duration
        expired = status_manager.update_effects(1.5)

        assert len(expired) == 1
        assert expired[0].effect_type == StatusEffectType.STUNNED

        # Should be removed
        active_effects = status_manager.get_active_effects("target_1")
        assert len(active_effects) == 0

    def test_clear_all_effects(self, status_manager):
        """Test clearing all effects from target."""
        # Apply multiple effects
        for effect_type in [
            StatusEffectType.BURNING,
            StatusEffectType.POISONED,
            StatusEffectType.SLOWED,
        ]:
            effect = status_manager.create_effect(
                effect_type=effect_type,
                source_id="attacker_1",
                target_id="target_1",
                duration=10.0,
                intensity=1.0,
            )
            status_manager.apply_effect(effect)

        # Clear all
        cleared_count = status_manager.clear_effects("target_1")

        assert cleared_count == 3
        assert len(status_manager.get_active_effects("target_1")) == 0

    def test_stat_modifiers(self, status_manager):
        """Test combined stat modifiers from effects."""
        # Apply effect with stat modifiers
        effect = status_manager.create_effect(
            effect_type=StatusEffectType.HASTED,
            source_id="buffer_1",
            target_id="target_1",
            duration=5.0,
            intensity=1.0,
            stat_modifiers={"speed": 0.5, "attack_power": 0.2},
        )
        status_manager.apply_effect(effect)

        modifiers = status_manager.get_stat_modifiers("target_1")

        assert "speed" in modifiers
        assert "attack_power" in modifiers
        assert modifiers["speed"] == 0.5
        assert modifiers["attack_power"] == 0.2


# TurnManager Tests


class TestTurnManager:
    """Test suite for TurnManager."""

    def test_combat_initialization(self, turn_manager, mock_participant):
        """Test combat initialization."""
        participants = [mock_participant, deepcopy(mock_participant)]
        participants[1].combat_id = "test_char_2"

        assert turn_manager.initialize_combat(participants)

        turn_order = turn_manager.get_turn_order()
        assert len(turn_order) == 2
        assert turn_manager.get_current_turn() is not None

    def test_turn_order_by_speed(self, turn_manager):
        """Test turn order based on speed stats."""
        # Create participants with different speeds
        fast = Mock()
        fast.combat_id = "fast"
        fast.is_alive = True
        fast.stats = Mock()
        fast.stats.speed = 80

        slow = Mock()
        slow.combat_id = "slow"
        slow.is_alive = True
        slow.stats = Mock()
        slow.stats.speed = 30

        turn_manager.initialize_combat([fast, slow])
        turn_order = turn_manager.get_turn_order()

        # Fast should be first
        assert turn_order[0] == "fast"
        assert turn_order[1] == "slow"

    def test_add_action(self, turn_manager, mock_participant):
        """Test adding actions to current turn."""
        opponent = deepcopy(mock_participant)
        opponent.combat_id = "target_1"
        opponent.stats.speed = 1
        assert turn_manager.initialize_combat([mock_participant, opponent])

        action = CombatAction(
            action_id="action_1",
            actor_id=mock_participant.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=["target_1"],
        )

        assert turn_manager.add_action(action)

        current_turn = turn_manager.get_current_turn()
        assert len(current_turn.actions) == 1

    def test_turn_advancement(self, turn_manager, mock_participant):
        """Test advancing to next turn."""
        participants = [mock_participant, deepcopy(mock_participant)]
        participants[1].combat_id = "test_char_2"

        turn_manager.initialize_combat(participants)

        first_turn = turn_manager.get_current_turn()
        first_active = first_turn.active_character_id

        turn_manager.advance_turn()

        second_turn = turn_manager.get_current_turn()
        second_active = second_turn.active_character_id

        # Should advance to next character
        assert first_active != second_active

    def test_combat_end_detection(self, turn_manager):
        """Test detecting when combat should end."""
        alive = Mock()
        alive.combat_id = "alive"
        alive.is_alive = True
        alive.stats = Mock()
        alive.stats.speed = 50

        dead = Mock()
        dead.combat_id = "dead"
        dead.is_alive = False
        dead.stats = Mock()
        dead.stats.speed = 50

        turn_manager.initialize_combat([alive, dead])

        # Should end with only one alive
        assert turn_manager.is_combat_ended()


# Enemy Tests


class TestEnemies:
    """Test suite for enemy implementations."""

    def test_crystal_beast_creation(self):
        """Test Crystal Beast creation."""
        beast = CrystalBeast(level=5)

        assert beast.combat_id is not None
        assert beast.is_alive
        assert beast.current_health > 0
        assert beast.get_elemental_affinity() == "atomic"

    def test_shadow_guardian_creation(self):
        """Test Shadow Guardian creation."""
        guardian = ShadowGuardian(level=3)

        assert guardian.combat_id is not None
        assert guardian.is_alive
        assert guardian.get_elemental_affinity() == "thunder"
        assert guardian.stats.speed > 60  # Should be fast

    def test_ancient_construct_creation(self):
        """Test Ancient Construct creation."""
        construct = AncientConstruct(level=7)

        assert construct.combat_id is not None
        assert construct.is_alive
        assert construct.get_elemental_affinity() == "heat"
        assert construct.stats.max_health > 200  # Should be tanky

    def test_enemy_take_damage(self):
        """Test enemy damage handling."""
        beast = CrystalBeast(level=1)
        initial_health = beast.current_health

        result = beast.take_damage(30.0, DamageType.PHYSICAL, "attacker_1")

        assert result.final_damage == 30.0
        assert beast.current_health < initial_health

    def test_enemy_death(self):
        """Test enemy death mechanics."""
        beast = CrystalBeast(level=1)

        # Deal lethal damage
        beast.take_damage(1000.0, DamageType.TRUE, "attacker_1")

        assert not beast.is_alive
        assert beast.current_health <= 0

    def test_enemy_ai_decision(self):
        """Test enemy AI decision making."""
        beast = CrystalBeast(level=1)

        combat_state = {
            "participants": {
                "player_1": {"health": 100, "is_alive": True},
                "player_2": {"health": 50, "is_alive": True},
            }
        }

        action = beast.decide_action(combat_state)

        assert action is not None
        assert action.action_type in [
            ActionType.ATTACK,
            ActionType.ABILITY,
            ActionType.DEFEND,
        ]


# CombatSystem Integration Tests


class TestCombatSystemIntegration:
    """Integration tests for complete combat system."""

    def test_start_combat(self, combat_system, mock_participant):
        """Test starting a combat encounter."""
        participants = [mock_participant, deepcopy(mock_participant)]
        participants[1].combat_id = "test_char_2"

        combat_id = combat_system.start_combat(participants)

        assert combat_id is not None
        assert combat_system.get_combat_state(combat_id) == CombatState.TURN_SELECTION

    def test_submit_action(self, combat_system, mock_participant):
        """Test submitting combat actions."""
        opponent = deepcopy(mock_participant)
        opponent.combat_id = "enemy_1"
        opponent.stats.speed = 1
        participants = [mock_participant, opponent]
        combat_id = combat_system.start_combat(participants)

        action = CombatAction(
            action_id="action_1",
            actor_id=mock_participant.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=["enemy_1"],
        )

        # Should accept action from active character
        result = combat_system.submit_action(combat_id, action)
        assert result is True

    def test_combat_info_retrieval(self, combat_system, mock_participant):
        """Test retrieving combat information."""
        opponent = deepcopy(mock_participant)
        opponent.combat_id = "enemy_1"
        opponent.stats.speed = 1
        participants = [mock_participant, opponent]
        combat_id = combat_system.start_combat(participants)

        info = combat_system.get_combat_info(combat_id)

        assert "combat_id" in info
        assert "participants" in info
        assert "current_turn" in info
        assert "turn_order" in info

    def test_end_combat(self, combat_system, mock_participant):
        """Test ending combat."""
        opponent = deepcopy(mock_participant)
        opponent.combat_id = "enemy_1"
        opponent.stats.speed = 1
        participants = [mock_participant, opponent]
        combat_id = combat_system.start_combat(participants)

        results = combat_system.end_combat(combat_id)

        assert "combat_id" in results
        assert "duration" in results
        assert "winners" in results
        assert "losers" in results


# Factory Tests


class TestCombatFactory:
    """Test suite for CombatFactory."""

    def test_create_combat_system(self, combat_factory):
        """Test combat system creation."""
        system = combat_factory.create_combat_system()

        assert system is not None
        assert isinstance(system, CombatSystem)

    def test_create_damage_calculator(self, combat_factory):
        """Test damage calculator creation."""
        calc = combat_factory.create_damage_calculator()

        assert calc is not None
        assert isinstance(calc, DamageCalculator)

    def test_create_enemy(self, combat_factory):
        """Test enemy creation."""
        from kaiju_guardians.combat.enemies import EnemyType

        enemy = combat_factory.create_enemy(EnemyType.CRYSTAL_BEAST, level=5)

        assert enemy is not None
        assert isinstance(enemy, CrystalBeast)
        assert enemy.stats.level == 5

    def test_create_enemy_group(self, combat_factory):
        """Test creating groups of enemies."""
        from kaiju_guardians.combat.enemies import EnemyType

        enemy_types = [
            EnemyType.CRYSTAL_BEAST,
            EnemyType.SHADOW_GUARDIAN,
        ]

        enemies = combat_factory.create_enemy_group(enemy_types, level=3)

        assert len(enemies) == 2
        assert all(e.is_alive for e in enemies)


# Edge Cases and Error Handling


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_zero_damage(self, damage_calculator, mock_participant):
        """Test handling zero damage."""
        attacker = mock_participant
        target = mock_participant

        action = CombatAction(
            action_id="test",
            actor_id=attacker.combat_id,
            action_type=ActionType.ATTACK,
            target_ids=[target.combat_id],
        )

        result = damage_calculator.calculate_damage(
            attacker, target, 0.0, DamageType.PHYSICAL, action
        )

        # Should apply minimum damage
        assert result.final_damage >= 1.0

    def test_negative_health(self):
        """Test enemy with negative health."""
        beast = CrystalBeast(level=1)
        beast.take_damage(10000.0, DamageType.TRUE, "attacker")

        # Health shouldn't go below 0
        assert beast.current_health <= 0
        assert not beast.is_alive

    def test_empty_action_list(self, turn_manager, mock_participant):
        """Test handling empty action lists."""
        opponent = deepcopy(mock_participant)
        opponent.combat_id = "target_1"
        opponent.stats.speed = 1
        assert turn_manager.initialize_combat([mock_participant, opponent])

        # Execute with no actions
        actions = turn_manager.execute_turn()

        assert isinstance(actions, list)
        assert len(actions) == 0

    def test_invalid_combat_id(self, combat_system):
        """Test handling invalid combat IDs."""
        with pytest.raises(ValueError):
            combat_system.get_combat_state("invalid_id")

    def test_insufficient_participants(self, combat_system):
        """Test starting combat with too few participants."""
        with pytest.raises(ValueError):
            combat_system.start_combat([])  # No participants


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

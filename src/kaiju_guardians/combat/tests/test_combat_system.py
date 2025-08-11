#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat System Tests
Comprehensive test suite for the combat system implementation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import unittest
import time
from unittest.mock import Mock, MagicMock
from typing import List, Dict, Any

from ..interfaces.i_combat_system import (
    ICombatParticipant,
    CombatAction,
    ActionType,
    DamageType,
    StatusEffect,
    StatusEffectType,
)
from ..implementations.combat_system import CombatSystem
from ..implementations.damage_calculator import DamageCalculator
from ..implementations.status_effect_manager import StatusEffectManager
from ..implementations.turn_manager import TurnManager
from ..implementations.combat_factory import CombatFactory


class MockCombatParticipant(ICombatParticipant):
    """Mock combat participant for testing."""

    def __init__(
        self,
        combat_id: str,
        health: float = 100.0,
        elemental_affinity: str = "physical",
    ):
        self._combat_id = combat_id
        self._current_health = health
        self._max_health = health
        self._is_alive = True
        self._elemental_affinity = elemental_affinity
        self._status_effects: List[StatusEffect] = []
        self._available_actions = ["attack", "defend", "ability"]

        # Mock stats
        self.stats = Mock()
        self.stats.attack_power = 50
        self.stats.defense = 25
        self.stats.speed = 50
        self.stats.level = 1

    @property
    def combat_id(self) -> str:
        return self._combat_id

    @property
    def is_alive(self) -> bool:
        return self._is_alive and self._current_health > 0

    @property
    def current_health(self) -> float:
        return self._current_health

    @property
    def max_health(self) -> float:
        return self._max_health

    def take_damage(self, damage: float, damage_type: DamageType, source_id: str):
        self._current_health = max(0, self._current_health - damage)
        if self._current_health <= 0:
            self._is_alive = False

        from ..interfaces.i_combat_system import DamageResult

        return DamageResult(
            base_damage=damage,
            final_damage=damage,
            damage_type=damage_type,
            is_critical=False,
            resistances_applied={},
            status_effects_applied=[],
            blocked=False,
            absorbed=False,
        )

    def heal(self, amount: float, source_id: str) -> float:
        old_health = self._current_health
        self._current_health = min(self._max_health, self._current_health + amount)
        return self._current_health - old_health

    def get_available_actions(self) -> List[str]:
        return self._available_actions.copy()

    def can_perform_action(self, action: CombatAction) -> bool:
        return action.action_type.value in self._available_actions

    def apply_status_effect(self, effect: StatusEffect) -> bool:
        self._status_effects.append(effect)
        return True

    def remove_status_effect(self, effect_id: str) -> bool:
        for i, effect in enumerate(self._status_effects):
            if effect.effect_id == effect_id:
                self._status_effects.pop(i)
                return True
        return False

    def get_elemental_affinity(self) -> str:
        return self._elemental_affinity

    def get_active_status_effects(self) -> List[StatusEffect]:
        return self._status_effects.copy()

    def get_ability(self, ability_name: str) -> Any:
        # Mock ability
        ability = Mock()
        ability.name = ability_name
        ability.damage = 75.0
        ability.status_effect_type = StatusEffectType.BURNING
        return ability


class TestDamageCalculator(unittest.TestCase):
    """Test damage calculation system."""

    def setUp(self):
        self.calculator = DamageCalculator()
        self.attacker = MockCombatParticipant("attacker", 100.0, "atomic")
        self.target = MockCombatParticipant("target", 100.0, "heat")

    def test_basic_damage_calculation(self):
        """Test basic damage calculation."""
        action = CombatAction(
            action_id="test_attack",
            actor_id="attacker",
            action_type=ActionType.ATTACK,
            target_ids=["target"],
        )

        result = self.calculator.calculate_damage(
            self.attacker, self.target, 50.0, DamageType.PHYSICAL, action
        )

        self.assertGreater(result.final_damage, 0)
        self.assertEqual(result.damage_type, DamageType.PHYSICAL)
        self.assertFalse(result.blocked)
        self.assertFalse(result.absorbed)

    def test_elemental_effectiveness(self):
        """Test elemental effectiveness calculations."""
        # Atomic vs Heat should have effectiveness
        effectiveness = self.calculator.calculate_elemental_effectiveness(
            "atomic", "heat"
        )
        self.assertNotEqual(effectiveness, 1.0)

        # Same element should have resistance
        effectiveness = self.calculator.calculate_elemental_effectiveness(
            "atomic", "atomic"
        )
        self.assertEqual(effectiveness, 0.5)

    def test_critical_hit_calculation(self):
        """Test critical hit mechanics."""
        action = CombatAction(
            action_id="test_crit",
            actor_id="attacker",
            action_type=ActionType.ATTACK,
            target_ids=["target"],
        )

        # Test multiple times to check for critical hits
        critical_hits = 0
        for _ in range(100):
            is_crit, multiplier = self.calculator.calculate_critical_hit(
                self.attacker, self.target, action
            )
            if is_crit:
                critical_hits += 1
                self.assertGreater(multiplier, 1.0)

        # Should have some critical hits in 100 attempts
        self.assertGreater(critical_hits, 0)


class TestStatusEffectManager(unittest.TestCase):
    """Test status effect management system."""

    def setUp(self):
        self.manager = StatusEffectManager()
        self.participant = MockCombatParticipant("test_participant")

    def test_apply_status_effect(self):
        """Test applying status effects."""
        effect = self.manager.create_effect(
            StatusEffectType.BURNING, "source", "test_participant", 5.0, 1.0, 10.0
        )

        result = self.manager.apply_effect(effect)
        self.assertTrue(result)

        active_effects = self.manager.get_active_effects("test_participant")
        self.assertEqual(len(active_effects), 1)
        self.assertEqual(active_effects[0].effect_type, StatusEffectType.BURNING)

    def test_effect_stacking(self):
        """Test effect stacking mechanics."""
        # Apply two burning effects
        effect1 = self.manager.create_effect(
            StatusEffectType.BURNING, "source1", "test_participant", 5.0, 1.0
        )
        effect2 = self.manager.create_effect(
            StatusEffectType.BURNING, "source2", "test_participant", 3.0, 1.5
        )

        self.manager.apply_effect(effect1)
        self.manager.apply_effect(effect2)

        active_effects = self.manager.get_active_effects("test_participant")
        # Burning should stack, so only one effect with combined intensity
        self.assertEqual(len(active_effects), 1)
        self.assertEqual(active_effects[0].intensity, 2.5)

    def test_effect_expiration(self):
        """Test effect expiration."""
        effect = self.manager.create_effect(
            StatusEffectType.STUNNED, "source", "test_participant", 0.1
        )

        self.manager.apply_effect(effect)
        self.assertEqual(len(self.manager.get_active_effects("test_participant")), 1)

        # Update with enough time to expire
        expired = self.manager.update_effects(0.2)
        self.assertEqual(len(expired), 1)
        self.assertEqual(len(self.manager.get_active_effects("test_participant")), 0)


class TestTurnManager(unittest.TestCase):
    """Test turn-based combat management."""

    def setUp(self):
        self.manager = TurnManager()
        self.participants = [
            MockCombatParticipant("player1", 100.0),
            MockCombatParticipant("player2", 100.0),
        ]
        # Set different speeds for turn order testing
        self.participants[0].stats.speed = 60
        self.participants[1].stats.speed = 40

    def test_combat_initialization(self):
        """Test combat initialization."""
        result = self.manager.initialize_combat(self.participants)
        self.assertTrue(result)

        turn_order = self.manager.get_turn_order()
        self.assertEqual(len(turn_order), 2)
        # Faster participant should go first
        self.assertEqual(turn_order[0], "player1")

    def test_turn_advancement(self):
        """Test turn advancement."""
        self.manager.initialize_combat(self.participants)

        current_turn = self.manager.get_current_turn()
        self.assertIsNotNone(current_turn)
        self.assertEqual(current_turn.active_character_id, "player1")

        # Advance turn
        next_turn = self.manager.advance_turn()
        self.assertIsNotNone(next_turn)
        self.assertEqual(next_turn.active_character_id, "player2")

    def test_action_submission(self):
        """Test action submission."""
        self.manager.initialize_combat(self.participants)

        action = CombatAction(
            action_id="test_action",
            actor_id="player1",
            action_type=ActionType.ATTACK,
            target_ids=["player2"],
        )

        result = self.manager.add_action(action)
        self.assertTrue(result)

        current_turn = self.manager.get_current_turn()
        self.assertEqual(len(current_turn.actions), 1)


class TestCombatSystem(unittest.TestCase):
    """Test main combat system integration."""

    def setUp(self):
        self.combat_system = CombatSystem()
        self.participants = [
            MockCombatParticipant("godzilla", 200.0, "atomic"),
            MockCombatParticipant("kong", 180.0, "thunder"),
        ]

    def test_combat_start_and_end(self):
        """Test starting and ending combat."""
        combat_id = self.combat_system.start_combat(self.participants)
        self.assertIsNotNone(combat_id)

        # Check combat info
        info = self.combat_system.get_combat_info(combat_id)
        self.assertEqual(len(info["participants"]), 2)
        self.assertIn("godzilla", info["participants"])
        self.assertIn("kong", info["participants"])

        # End combat
        results = self.combat_system.end_combat(combat_id)
        self.assertIn("combat_id", results)
        self.assertIn("duration", results)

    def test_action_submission(self):
        """Test submitting combat actions."""
        combat_id = self.combat_system.start_combat(self.participants)

        action = CombatAction(
            action_id="godzilla_attack",
            actor_id="godzilla",
            action_type=ActionType.ATTACK,
            target_ids=["kong"],
            parameters={"damage": 75.0, "damage_type": "atomic"},
        )

        result = self.combat_system.submit_action(combat_id, action)
        self.assertTrue(result)

    def test_available_actions(self):
        """Test getting available actions."""
        combat_id = self.combat_system.start_combat(self.participants)

        actions = self.combat_system.get_available_actions(combat_id, "godzilla")
        self.assertIn("attack", actions)
        self.assertIn("defend", actions)


class TestCombatFactory(unittest.TestCase):
    """Test combat factory system."""

    def setUp(self):
        self.factory = CombatFactory()

    def test_component_creation(self):
        """Test creating combat components."""
        # Test damage calculator creation
        calculator = self.factory.create_damage_calculator()
        self.assertIsInstance(calculator, DamageCalculator)

        # Test status manager creation
        status_manager = self.factory.create_status_effect_manager()
        self.assertIsInstance(status_manager, StatusEffectManager)

        # Test turn manager creation
        turn_manager = self.factory.create_turn_manager()
        self.assertIsInstance(turn_manager, TurnManager)

        # Test combat system creation
        combat_system = self.factory.create_combat_system()
        self.assertIsInstance(combat_system, CombatSystem)

    def test_singleton_behavior(self):
        """Test singleton behavior for shared components."""
        calc1 = self.factory.create_damage_calculator()
        calc2 = self.factory.create_damage_calculator()
        self.assertIs(calc1, calc2)

        status1 = self.factory.create_status_effect_manager()
        status2 = self.factory.create_status_effect_manager()
        self.assertIs(status1, status2)


class TestCombatIntegration(unittest.TestCase):
    """Integration tests for complete combat scenarios."""

    def setUp(self):
        self.factory = CombatFactory()
        self.combat_system = self.factory.create_combat_system()

        # Create test participants with different characteristics
        self.godzilla = MockCombatParticipant("godzilla", 250.0, "atomic")
        self.godzilla.stats.attack_power = 80
        self.godzilla.stats.defense = 60
        self.godzilla.stats.speed = 40

        self.kong = MockCombatParticipant("kong", 200.0, "thunder")
        self.kong.stats.attack_power = 70
        self.kong.stats.defense = 50
        self.kong.stats.speed = 60

        self.suko = MockCombatParticipant("suko", 150.0, "heat")
        self.suko.stats.attack_power = 60
        self.suko.stats.defense = 40
        self.suko.stats.speed = 80

    def test_three_way_combat(self):
        """Test three-way combat scenario."""
        participants = [self.godzilla, self.kong, self.suko]
        combat_id = self.combat_system.start_combat(participants)

        # Verify combat setup
        info = self.combat_system.get_combat_info(combat_id)
        self.assertEqual(len(info["participants"]), 3)

        # Suko should go first (highest speed)
        self.assertEqual(info["turn_order"][0], "suko")

        # Submit some actions
        attack_action = CombatAction(
            action_id="suko_attack",
            actor_id="suko",
            action_type=ActionType.ATTACK,
            target_ids=["godzilla"],
            parameters={"damage": 50.0, "damage_type": "heat"},
        )

        result = self.combat_system.submit_action(combat_id, attack_action)
        self.assertTrue(result)

        # Check that damage was applied
        updated_info = self.combat_system.get_combat_info(combat_id)
        godzilla_health = updated_info["participants"]["godzilla"]["health"]
        self.assertLess(godzilla_health, 250.0)

    def test_combat_with_abilities(self):
        """Test combat with special abilities."""
        participants = [self.godzilla, self.kong]
        combat_id = self.combat_system.start_combat(participants)

        # Use ability action
        ability_action = CombatAction(
            action_id="atomic_breath",
            actor_id="godzilla",
            action_type=ActionType.ABILITY,
            target_ids=["kong"],
            ability_name="atomic_breath",
        )

        result = self.combat_system.submit_action(combat_id, ability_action)
        self.assertTrue(result)

    def test_combat_until_end(self):
        """Test combat until natural conclusion."""
        # Create participants with low health for quick combat
        weak_godzilla = MockCombatParticipant("godzilla", 50.0, "atomic")
        weak_kong = MockCombatParticipant("kong", 50.0, "thunder")

        participants = [weak_godzilla, weak_kong]
        combat_id = self.combat_system.start_combat(participants)

        # Simulate combat rounds
        max_rounds = 10
        for round_num in range(max_rounds):
            info = self.combat_system.get_combat_info(combat_id)

            if info["state"] == "combat_end":
                break

            # Submit attack action for current turn
            current_turn = info["current_turn"]
            if current_turn:
                actor_id = current_turn["active_character_id"]
                target_id = "kong" if actor_id == "godzilla" else "godzilla"

                action = CombatAction(
                    action_id=f"attack_{round_num}",
                    actor_id=actor_id,
                    action_type=ActionType.ATTACK,
                    target_ids=[target_id],
                    parameters={"damage": 30.0, "damage_type": "physical"},
                )

                self.combat_system.submit_action(combat_id, action)

        # Combat should have ended
        final_info = self.combat_system.get_combat_info(combat_id)
        alive_count = sum(
            1 for p in final_info["participants"].values() if p["is_alive"]
        )
        self.assertLessEqual(alive_count, 1)


if __name__ == "__main__":
    unittest.main()

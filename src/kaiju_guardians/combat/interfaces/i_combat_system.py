#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat System Interfaces
Core interfaces for the comprehensive combat system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class CombatState(Enum):
    """Combat encounter states."""

    INITIALIZING = "initializing"
    TURN_SELECTION = "turn_selection"
    ACTION_SELECTION = "action_selection"
    ACTION_EXECUTION = "action_execution"
    DAMAGE_RESOLUTION = "damage_resolution"
    STATUS_EFFECTS = "status_effects"
    TURN_END = "turn_end"
    COMBAT_END = "combat_end"
    PAUSED = "paused"


class ActionType(Enum):
    """Types of combat actions."""

    ATTACK = "attack"
    ABILITY = "ability"
    DEFEND = "defend"
    ITEM = "item"
    MOVE = "move"
    WAIT = "wait"


class DamageType(Enum):
    """Types of damage in combat."""

    PHYSICAL = "physical"
    ATOMIC = "atomic"
    THUNDER = "thunder"
    HEAT = "heat"
    COLD = "cold"
    POISON = "poison"
    PSYCHIC = "psychic"
    TRUE = "true"  # Ignores all resistances


class StatusEffectType(Enum):
    """Types of status effects."""

    BURNING = "burning"
    STUNNED = "stunned"
    POISONED = "poisoned"
    FROZEN = "frozen"
    CONFUSED = "confused"
    SLOWED = "slowed"
    HASTED = "hasted"
    SHIELDED = "shielded"
    REGENERATING = "regenerating"
    ENRAGED = "enraged"


@dataclass
class DamageResult:
    """Result of damage calculation."""

    base_damage: float
    final_damage: float
    damage_type: DamageType
    is_critical: bool
    resistances_applied: Dict[str, float]
    status_effects_applied: List[str]
    blocked: bool
    absorbed: bool


@dataclass
class CombatAction:
    """Represents a combat action."""

    action_id: str
    actor_id: str
    action_type: ActionType
    target_ids: List[str]
    ability_name: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None
    priority: int = 0
    energy_cost: float = 0.0

    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}


@dataclass
class StatusEffect:
    """Represents a status effect on a character."""

    effect_id: str
    effect_type: StatusEffectType
    source_id: str
    target_id: str
    duration: float
    intensity: float
    tick_damage: float = 0.0
    stat_modifiers: Optional[Dict[str, float]] = None
    created_at: Optional[float] = None

    def __post_init__(self):
        if self.stat_modifiers is None:
            self.stat_modifiers = {}
        if self.created_at is None:
            self.created_at = time.time()


@dataclass
class CombatTurn:
    """Represents a combat turn."""

    turn_number: int
    active_character_id: str
    actions: List[CombatAction]
    start_time: float
    end_time: Optional[float] = None
    duration_limit: float = 30.0  # 30 seconds per turn

    def as_dict(self) -> Dict[str, Any]:
        """Return a plain dictionary view of the turn data."""

        return {
            "turn_number": self.turn_number,
            "active_character_id": self.active_character_id,
            "actions": self.actions,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration_limit": self.duration_limit,
        }

    def __getitem__(self, key: str) -> Any:
        """Allow dictionary-style access used by legacy call sites/tests."""

        return self.as_dict()[key]


class ICombatParticipant(ABC):
    """Interface for entities that can participate in combat."""

    @property
    @abstractmethod
    def combat_id(self) -> str:
        """Get unique combat identifier."""
        pass

    @property
    @abstractmethod
    def is_alive(self) -> bool:
        """Check if participant is alive."""
        pass

    @property
    @abstractmethod
    def current_health(self) -> float:
        """Get current health."""
        pass

    @property
    @abstractmethod
    def max_health(self) -> float:
        """Get maximum health."""
        pass

    @abstractmethod
    def take_damage(
        self, damage: float, damage_type: DamageType, source_id: str
    ) -> DamageResult:
        """Take damage and return result."""
        pass

    @abstractmethod
    def heal(self, amount: float, source_id: str) -> float:
        """Heal and return actual healing done."""
        pass

    @abstractmethod
    def get_available_actions(self) -> List[str]:
        """Get list of available actions."""
        pass

    @abstractmethod
    def can_perform_action(self, action: CombatAction) -> bool:
        """Check if action can be performed."""
        pass

    @abstractmethod
    def apply_status_effect(self, effect: StatusEffect) -> bool:
        """Apply status effect."""
        pass

    @abstractmethod
    def remove_status_effect(self, effect_id: str) -> bool:
        """Remove status effect."""
        pass

    @abstractmethod
    def get_elemental_affinity(self) -> str:
        """Get character's elemental affinity."""
        pass

    @abstractmethod
    def get_active_status_effects(self) -> List[StatusEffect]:
        """Get all active status effects on this participant."""
        pass

    @abstractmethod
    def get_ability(self, ability_name: str) -> Any:
        """Get ability by name."""
        pass

    @property
    def stats(self) -> Any:
        """Get character stats.

        Implementations may override for richer types. The default storage
        helper lets ABC users (for example, test doubles) stash arbitrary data
        without defining their own descriptor.
        """

        return getattr(self, "_stats", None)

    @stats.setter
    def stats(self, value: Any) -> None:
        self._stats = value


class IDamageCalculator(ABC):
    """Interface for damage calculation systems."""

    @abstractmethod
    def calculate_damage(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        base_damage: float,
        damage_type: DamageType,
        action: CombatAction,
    ) -> DamageResult:
        """Calculate final damage after all modifiers."""
        pass

    @abstractmethod
    def calculate_critical_hit(
        self,
        attacker: ICombatParticipant,
        target: ICombatParticipant,
        action: CombatAction,
    ) -> Tuple[bool, float]:
        """Calculate if attack is critical and multiplier."""
        pass

    @abstractmethod
    def apply_resistances(
        self, target: ICombatParticipant, damage: float, damage_type: DamageType
    ) -> float:
        """Apply damage resistances."""
        pass

    @abstractmethod
    def calculate_elemental_effectiveness(
        self, attacker_element: str, target_element: str
    ) -> float:
        """Calculate elemental effectiveness multiplier."""
        pass


class IStatusEffectManager(ABC):
    """Interface for status effect management."""

    @abstractmethod
    def apply_effect(self, effect: StatusEffect) -> bool:
        """Apply status effect to target."""
        pass

    @abstractmethod
    def remove_effect(self, target_id: str, effect_id: str) -> bool:
        """Remove specific status effect."""
        pass

    @abstractmethod
    def update_effects(self, delta_time: float) -> List[StatusEffect]:
        """Update all effects and return expired ones."""
        pass

    @abstractmethod
    def get_active_effects(self, target_id: str) -> List[StatusEffect]:
        """Get all active effects on target."""
        pass

    @abstractmethod
    def clear_effects(self, target_id: str) -> int:
        """Clear all effects from target."""
        pass

    @abstractmethod
    def create_effect(
        self,
        effect_type: StatusEffectType,
        source_id: str,
        target_id: str,
        duration: float,
        intensity: float = 1.0,
        tick_damage: float = 0.0,
        stat_modifiers: Optional[Dict[str, float]] = None,
    ) -> StatusEffect:
        """Create a new status effect."""
        pass


class ITurnManager(ABC):
    """Interface for turn-based combat management."""

    @abstractmethod
    def initialize_combat(self, participants: List[ICombatParticipant]) -> bool:
        """Initialize combat with participants."""
        pass

    @abstractmethod
    def get_turn_order(self) -> List[str]:
        """Get current turn order."""
        pass

    @abstractmethod
    def get_current_turn(self) -> Optional[CombatTurn]:
        """Get current turn information."""
        pass

    @abstractmethod
    def advance_turn(self) -> Optional[CombatTurn]:
        """Advance to next turn."""
        pass

    @abstractmethod
    def add_action(self, action: CombatAction) -> bool:
        """Add action to current turn."""
        pass

    @abstractmethod
    def execute_turn(self) -> List[CombatAction]:
        """Execute all actions in current turn."""
        pass

    @abstractmethod
    def is_combat_ended(self) -> bool:
        """Check if combat has ended."""
        pass


class ICombatSystem(ABC):
    """Main combat system interface."""

    @abstractmethod
    def start_combat(self, participants: List[ICombatParticipant]) -> str:
        """Start new combat encounter."""
        pass

    @abstractmethod
    def end_combat(self, combat_id: str) -> Dict[str, Any]:
        """End combat and return results."""
        pass

    @abstractmethod
    def get_combat_state(self, combat_id: str) -> CombatState:
        """Get current combat state."""
        pass

    @abstractmethod
    def submit_action(self, combat_id: str, action: CombatAction) -> bool:
        """Submit action for current turn."""
        pass

    @abstractmethod
    def get_available_actions(self, combat_id: str, participant_id: str) -> List[str]:
        """Get available actions for participant."""
        pass

    @abstractmethod
    def get_combat_info(self, combat_id: str) -> Dict[str, Any]:
        """Get comprehensive combat information."""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update all active combats."""
        pass


class ICombatUI(ABC):
    """Interface for combat UI integration."""

    @abstractmethod
    def display_combat_state(self, combat_info: Dict[str, Any]) -> None:
        """Display current combat state."""
        pass

    @abstractmethod
    def show_action_menu(self, available_actions: List[str]) -> str:
        """Show action selection menu."""
        pass

    @abstractmethod
    def show_target_selection(self, valid_targets: List[str]) -> str:
        """Show target selection interface."""
        pass

    @abstractmethod
    def display_damage_result(self, result: DamageResult) -> None:
        """Display damage calculation result."""
        pass

    @abstractmethod
    def show_status_effects(self, effects: List[StatusEffect]) -> None:
        """Display active status effects."""
        pass

    @abstractmethod
    def show_turn_timer(self, remaining_time: float) -> None:
        """Show turn timer."""
        pass


class ICombatFactory(ABC):
    """Interface for combat system factory."""

    @abstractmethod
    def create_combat_system(self) -> ICombatSystem:
        """Create combat system instance."""
        pass

    @abstractmethod
    def create_damage_calculator(self) -> IDamageCalculator:
        """Create damage calculator."""
        pass

    @abstractmethod
    def create_status_effect_manager(self) -> IStatusEffectManager:
        """Create status effect manager."""
        pass

    @abstractmethod
    def create_turn_manager(self) -> ITurnManager:
        """Create turn manager."""
        pass

    @abstractmethod
    def create_combat_ui(self) -> ICombatUI:
        """Create combat UI."""
        pass

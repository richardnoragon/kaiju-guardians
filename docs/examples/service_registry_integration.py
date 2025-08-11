#!/usr/bin/env python3
"""
ServiceRegistry Integration Examples
Real-world usage scenarios for the Kaiju Guardians dependency injection system.

This file demonstrates practical integration patterns for game development,
showing how to use the ServiceRegistry in various game systems and scenarios.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from typing import Protocol, List, Optional
from dataclasses import dataclass
from enum import Enum
import time

# Import the ServiceRegistry system
from src.kaiju_guardians.core.dependency_injection import (
    ServiceRegistry,
    ServiceLifetime,
)


# =============================================================================
# Example 1: Game System Integration
# =============================================================================


class IAudioManager(Protocol):
    """Audio management interface."""

    def play_sound_effect(self, sound_name: str) -> None: ...
    def play_background_music(self, track_name: str) -> None: ...
    def set_volume(self, volume: float) -> None: ...


class IEventDispatcher(Protocol):
    """Event system interface."""

    def dispatch(self, event_type: str, data: dict) -> None: ...
    def subscribe(self, event_type: str, handler: callable) -> None: ...


class IGameStateManager(Protocol):
    """Game state management interface."""

    def save_game(self, slot: int) -> bool: ...
    def load_game(self, slot: int) -> bool: ...
    def get_current_level(self) -> str: ...


class AudioManager:
    """Concrete audio manager implementation."""

    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.current_volume = 1.0
        self.current_music = None
        self.sound_effects_played = []

        # Subscribe to game events
        event_dispatcher.subscribe("level_completed", self._on_level_completed)
        event_dispatcher.subscribe("character_damaged", self._on_character_damaged)

    def play_sound_effect(self, sound_name: str) -> None:
        print(f"🔊 Playing sound effect: {sound_name}")
        self.sound_effects_played.append(sound_name)
        self.event_dispatcher.dispatch(
            "sound_effect_played", {"sound_name": sound_name, "timestamp": time.time()}
        )

    def play_background_music(self, track_name: str) -> None:
        print(f"🎵 Playing background music: {track_name}")
        self.current_music = track_name
        self.event_dispatcher.dispatch("music_changed", {"track_name": track_name})

    def set_volume(self, volume: float) -> None:
        self.current_volume = max(0.0, min(1.0, volume))
        print(f"🔊 Volume set to: {self.current_volume:.1%}")

    def _on_level_completed(self, data: dict) -> None:
        self.play_sound_effect("level_complete_fanfare")

    def _on_character_damaged(self, data: dict) -> None:
        character = data.get("character", "unknown")
        self.play_sound_effect(f"{character}_damage_sound")


class EventDispatcher:
    """Concrete event dispatcher implementation."""

    def __init__(self):
        self.subscribers = {}
        self.event_history = []

    def dispatch(self, event_type: str, data: dict) -> None:
        print(f"📡 Dispatching event: {event_type}")

        # Record event
        self.event_history.append(
            {"type": event_type, "data": data, "timestamp": time.time()}
        )

        # Notify subscribers
        if event_type in self.subscribers:
            for handler in self.subscribers[event_type]:
                try:
                    handler(data)
                except Exception as e:
                    print(f"❌ Error in event handler: {e}")

    def subscribe(self, event_type: str, handler: callable) -> None:
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(handler)
        print(f"📝 Subscribed to event: {event_type}")


class GameStateManager:
    """Concrete game state manager implementation."""

    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.current_level = "crystal_caverns"
        self.save_slots = {}

        # Subscribe to state change events
        event_dispatcher.subscribe("level_changed", self._on_level_changed)

    def save_game(self, slot: int) -> bool:
        print(f"💾 Saving game to slot {slot}")
        self.save_slots[slot] = {"level": self.current_level, "timestamp": time.time()}

        self.event_dispatcher.dispatch(
            "game_saved", {"slot": slot, "level": self.current_level}
        )
        return True

    def load_game(self, slot: int) -> bool:
        if slot in self.save_slots:
            save_data = self.save_slots[slot]
            self.current_level = save_data["level"]
            print(f"📁 Loaded game from slot {slot}: {self.current_level}")

            self.event_dispatcher.dispatch(
                "game_loaded", {"slot": slot, "level": self.current_level}
            )
            return True
        return False

    def get_current_level(self) -> str:
        return self.current_level

    def _on_level_changed(self, data: dict) -> None:
        self.current_level = data.get("new_level", self.current_level)
        print(f"🗺️ Level changed to: {self.current_level}")


def example_1_basic_game_systems():
    """
    Example 1: Basic Game Systems Integration

    Demonstrates how to set up core game systems with dependency injection.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 1: Basic Game Systems Integration")
    print("=" * 60)

    # Create service registry
    registry = ServiceRegistry()

    # Register core services
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(IAudioManager, AudioManager)
    registry.register_singleton(IGameStateManager, GameStateManager)

    # Resolve services (dependencies automatically injected)
    event_dispatcher = registry.resolve(IEventDispatcher)
    audio_manager = registry.resolve(IAudioManager)
    game_state = registry.resolve(IGameStateManager)

    # Demonstrate system interaction
    print("\n🎮 Starting game systems...")

    # Play initial music
    audio_manager.play_background_music("crystal_caverns_ambient")

    # Simulate game events
    event_dispatcher.dispatch("level_changed", {"new_level": "volcanic_ridge"})
    event_dispatcher.dispatch("character_damaged", {"character": "godzilla"})
    event_dispatcher.dispatch("level_completed", {"level": "volcanic_ridge"})

    # Save game
    game_state.save_game(1)

    print(f"\n📊 System Status:")
    print(f"  Current Level: {game_state.get_current_level()}")
    print(f"  Current Music: {audio_manager.current_music}")
    print(f"  Sounds Played: {len(audio_manager.sound_effects_played)}")
    print(f"  Events Dispatched: {len(event_dispatcher.event_history)}")


# =============================================================================
# Example 2: Character System with Factory Pattern
# =============================================================================


class CharacterType(Enum):
    GODZILLA = "godzilla"
    KONG = "kong"
    SUKO = "suko"


@dataclass
class CharacterStats:
    health: int
    attack: int
    defense: int
    special_ability: str


class ICharacter(Protocol):
    """Character interface."""

    def get_stats(self) -> CharacterStats: ...
    def use_special_ability(self) -> str: ...
    def take_damage(self, amount: int) -> None: ...


class ICharacterFactory(Protocol):
    """Character factory interface."""

    def create_character(self, char_type: CharacterType) -> ICharacter: ...


class BaseCharacter:
    """Base character implementation."""

    def __init__(self, stats: CharacterStats, audio_manager: IAudioManager):
        self.stats = stats
        self.audio_manager = audio_manager
        self.current_health = stats.health

    def get_stats(self) -> CharacterStats:
        return self.stats

    def take_damage(self, amount: int) -> None:
        self.current_health = max(0, self.current_health - amount)
        self.audio_manager.play_sound_effect("character_damage")

        if self.current_health == 0:
            self.audio_manager.play_sound_effect("character_defeated")


class Godzilla(BaseCharacter):
    """Godzilla character implementation."""

    def __init__(self, audio_manager: IAudioManager):
        stats = CharacterStats(
            health=1000, attack=150, defense=100, special_ability="Atomic Breath"
        )
        super().__init__(stats, audio_manager)

    def use_special_ability(self) -> str:
        self.audio_manager.play_sound_effect("godzilla_atomic_breath")
        return "🔥 Godzilla unleashes devastating Atomic Breath!"


class Kong(BaseCharacter):
    """Kong character implementation."""

    def __init__(self, audio_manager: IAudioManager):
        stats = CharacterStats(
            health=800, attack=120, defense=80, special_ability="Thunder Punch"
        )
        super().__init__(stats, audio_manager)

    def use_special_ability(self) -> str:
        self.audio_manager.play_sound_effect("kong_thunder_punch")
        return "⚡ Kong delivers a powerful Thunder Punch!"


class Suko(BaseCharacter):
    """Suko character implementation."""

    def __init__(self, audio_manager: IAudioManager):
        stats = CharacterStats(
            health=600, attack=100, defense=60, special_ability="Agility Boost"
        )
        super().__init__(stats, audio_manager)

    def use_special_ability(self) -> str:
        self.audio_manager.play_sound_effect("suko_agility_boost")
        return "💨 Suko gains incredible speed and agility!"


class CharacterFactory:
    """Character factory implementation."""

    def __init__(self, audio_manager: IAudioManager):
        self.audio_manager = audio_manager
        self.characters_created = 0

    def create_character(self, char_type: CharacterType) -> ICharacter:
        self.characters_created += 1

        if char_type == CharacterType.GODZILLA:
            return Godzilla(self.audio_manager)
        elif char_type == CharacterType.KONG:
            return Kong(self.audio_manager)
        elif char_type == CharacterType.SUKO:
            return Suko(self.audio_manager)
        else:
            raise ValueError(f"Unknown character type: {char_type}")


def example_2_character_factory():
    """
    Example 2: Character System with Factory Pattern

    Demonstrates factory pattern integration with dependency injection.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 2: Character Factory Pattern")
    print("=" * 60)

    # Create service registry
    registry = ServiceRegistry()

    # Register services
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(IAudioManager, AudioManager)
    registry.register_transient(ICharacterFactory, CharacterFactory)

    # Resolve character factory
    character_factory = registry.resolve(ICharacterFactory)

    print("\n🦖 Creating characters...")

    # Create different characters
    godzilla = character_factory.create_character(CharacterType.GODZILLA)
    kong = character_factory.create_character(CharacterType.KONG)
    suko = character_factory.create_character(CharacterType.SUKO)

    characters = [godzilla, kong, suko]

    # Demonstrate character abilities
    for character in characters:
        stats = character.get_stats()
        print(f"\n📊 Character Stats:")
        print(f"  Health: {stats.health}")
        print(f"  Attack: {stats.attack}")
        print(f"  Defense: {stats.defense}")
        print(f"  Special: {stats.special_ability}")

        # Use special ability
        ability_result = character.use_special_ability()
        print(f"  {ability_result}")

        # Simulate damage
        character.take_damage(50)
        print(f"  Health after damage: {character.current_health}")


# =============================================================================
# Example 3: Scoped Services for Game Sessions
# =============================================================================


class ISessionManager(Protocol):
    """Game session management interface."""

    def start_session(self, player_name: str) -> None: ...
    def end_session(self) -> dict: ...
    def get_session_stats(self) -> dict: ...


class SessionManager:
    """Game session manager implementation."""

    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.session_active = False
        self.player_name = None
        self.session_start_time = None
        self.actions_performed = []

        # Subscribe to session events
        event_dispatcher.subscribe("player_action", self._on_player_action)

    def start_session(self, player_name: str) -> None:
        self.session_active = True
        self.player_name = player_name
        self.session_start_time = time.time()
        self.actions_performed = []

        print(f"🎮 Session started for player: {player_name}")
        self.event_dispatcher.dispatch("session_started", {"player_name": player_name})

    def end_session(self) -> dict:
        if not self.session_active:
            return {}

        session_duration = time.time() - self.session_start_time
        stats = {
            "player_name": self.player_name,
            "duration_seconds": session_duration,
            "actions_count": len(self.actions_performed),
            "actions": self.actions_performed,
        }

        self.session_active = False
        print(f"🏁 Session ended for {self.player_name}")
        print(f"   Duration: {session_duration:.1f} seconds")
        print(f"   Actions: {len(self.actions_performed)}")

        self.event_dispatcher.dispatch("session_ended", stats)
        return stats

    def get_session_stats(self) -> dict:
        if not self.session_active:
            return {}

        return {
            "player_name": self.player_name,
            "duration_seconds": time.time() - self.session_start_time,
            "actions_count": len(self.actions_performed),
        }

    def _on_player_action(self, data: dict) -> None:
        if self.session_active:
            self.actions_performed.append(
                {"action": data.get("action"), "timestamp": time.time()}
            )

    def dispose(self) -> None:
        """Called when scope is disposed."""
        if self.session_active:
            print("🧹 Auto-ending session due to scope disposal")
            self.end_session()


def example_3_scoped_sessions():
    """
    Example 3: Scoped Services for Game Sessions

    Demonstrates scoped service lifecycle management.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 3: Scoped Game Sessions")
    print("=" * 60)

    # Create service registry
    registry = ServiceRegistry()

    # Register services
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(IAudioManager, AudioManager)
    registry.register_scoped(ISessionManager, SessionManager)

    # Get global services
    event_dispatcher = registry.resolve(IEventDispatcher)

    # Simulate multiple game sessions
    for session_num in range(1, 4):
        print(f"\n--- Game Session {session_num} ---")

        with registry.create_scope(f"session_{session_num}") as scope:
            # Each scope gets its own SessionManager instance
            session_manager = registry.resolve(ISessionManager)
            session_manager.start_session(f"Player{session_num}")

            # Simulate player actions
            for action_num in range(3):
                action = f"action_{action_num + 1}"
                event_dispatcher.dispatch(
                    "player_action", {"action": action, "session": session_num}
                )
                time.sleep(0.1)  # Small delay to show time progression

            # Get session stats
            stats = session_manager.get_session_stats()
            print(f"📊 Current session stats: {stats['actions_count']} actions")

            # Session automatically ends when scope exits

        print(f"✅ Session {session_num} scope disposed")


# =============================================================================
# Example 4: Factory Method Registration
# =============================================================================


class IPuzzleManager(Protocol):
    """Puzzle management interface."""

    def create_puzzle(self, puzzle_type: str) -> "IPuzzle": ...
    def get_available_puzzles(self) -> List[str]: ...


class IPuzzle(Protocol):
    """Puzzle interface."""

    def get_description(self) -> str: ...
    def solve(self) -> bool: ...
    def get_difficulty(self) -> int: ...


class GravityPuzzle:
    """Gravity-based puzzle implementation."""

    def __init__(self, audio_manager: IAudioManager):
        self.audio_manager = audio_manager
        self.solved = False

    def get_description(self) -> str:
        return "Manipulate gravitational fields to guide objects to their targets"

    def solve(self) -> bool:
        if not self.solved:
            self.solved = True
            self.audio_manager.play_sound_effect("puzzle_solved")
            return True
        return False

    def get_difficulty(self) -> int:
        return 3


class TemporalPuzzle:
    """Time-based puzzle implementation."""

    def __init__(self, audio_manager: IAudioManager):
        self.audio_manager = audio_manager
        self.solved = False

    def get_description(self) -> str:
        return "Navigate through time distortions to reach the exit"

    def solve(self) -> bool:
        if not self.solved:
            self.solved = True
            self.audio_manager.play_sound_effect("temporal_success")
            return True
        return False

    def get_difficulty(self) -> int:
        return 5


class PuzzleManager:
    """Puzzle manager implementation."""

    def __init__(self, audio_manager: IAudioManager):
        self.audio_manager = audio_manager
        self.available_puzzles = ["gravity", "temporal"]
        self.puzzles_created = 0

    def create_puzzle(self, puzzle_type: str) -> IPuzzle:
        self.puzzles_created += 1

        if puzzle_type == "gravity":
            return GravityPuzzle(self.audio_manager)
        elif puzzle_type == "temporal":
            return TemporalPuzzle(self.audio_manager)
        else:
            raise ValueError(f"Unknown puzzle type: {puzzle_type}")

    def get_available_puzzles(self) -> List[str]:
        return self.available_puzzles.copy()


def example_4_factory_methods():
    """
    Example 4: Factory Method Registration

    Demonstrates advanced factory method registration patterns.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 4: Factory Method Registration")
    print("=" * 60)

    # Create service registry
    registry = ServiceRegistry()

    # Register base services
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(IAudioManager, AudioManager)

    # Register puzzle manager using factory method
    def create_puzzle_manager():
        # Factory can resolve dependencies
        audio_manager = registry.resolve(IAudioManager)
        puzzle_manager = PuzzleManager(audio_manager)

        # Factory can perform additional setup
        print("🏭 Factory: Creating enhanced puzzle manager")
        return puzzle_manager

    registry.register_factory(
        IPuzzleManager, create_puzzle_manager, ServiceLifetime.SINGLETON
    )

    # Resolve and use puzzle manager
    puzzle_manager = registry.resolve(IPuzzleManager)

    print(f"\n🧩 Available puzzles: {puzzle_manager.get_available_puzzles()}")

    # Create and solve puzzles
    for puzzle_type in puzzle_manager.get_available_puzzles():
        print(f"\n--- {puzzle_type.title()} Puzzle ---")
        puzzle = puzzle_manager.create_puzzle(puzzle_type)

        print(f"📝 Description: {puzzle.get_description()}")
        print(f"⭐ Difficulty: {puzzle.get_difficulty()}/5")

        if puzzle.solve():
            print("✅ Puzzle solved successfully!")
        else:
            print("❌ Puzzle already solved")

    print(f"\n📊 Total puzzles created: {puzzle_manager.puzzles_created}")


# =============================================================================
# Example 5: Performance Monitoring
# =============================================================================


def example_5_performance_monitoring():
    """
    Example 5: Performance Monitoring

    Demonstrates ServiceRegistry performance monitoring capabilities.
    """
    print("\n" + "=" * 60)
    print("EXAMPLE 5: Performance Monitoring")
    print("=" * 60)

    # Create service registry
    registry = ServiceRegistry()

    # Register various services
    registry.register_singleton(IEventDispatcher, EventDispatcher)
    registry.register_singleton(IAudioManager, AudioManager)
    registry.register_transient(ICharacterFactory, CharacterFactory)
    registry.register_scoped(ISessionManager, SessionManager)

    print("\n🔧 Performing service resolutions...")

    # Perform many service resolutions for performance testing
    start_time = time.perf_counter()

    for i in range(1000):
        # Resolve singleton (should be very fast after first resolution)
        audio_manager = registry.resolve(IAudioManager)

        # Resolve transient (creates new instance each time)
        if i % 100 == 0:  # Only create factory occasionally
            character_factory = registry.resolve(ICharacterFactory)

    end_time = time.perf_counter()

    # Get performance statistics
    stats = registry.get_service_statistics()

    print(f"\n📊 Performance Statistics:")
    print(f"  Total Services Registered: {stats.total_services}")
    print(f"  Singleton Services: {stats.singleton_count}")
    print(f"  Transient Services: {stats.transient_count}")
    print(f"  Scoped Services: {stats.scoped_count}")
    print(f"  Total Resolutions: {stats.resolution_count}")
    print(f"  Average Resolution Time: {stats.average_resolution_time_ns:.1f}ns")
    print(f"  Cache Hit Rate: {stats.cache_hit_rate:.1%}")
    print(f"  Memory Usage: {stats.memory_usage_bytes / 1024:.1f}KB")

    total_time_ms = (end_time - start_time) * 1000
    print(f"\n⚡ Performance Results:")
    print(f"  1000 resolutions completed in {total_time_ms:.2f}ms")
    print(f"  Average time per resolution: {total_time_ms / 1000:.3f}ms")

    # Test with scoped services
    print(f"\n🔄 Testing scoped service performance...")

    with registry.create_scope("performance_test"):
        scope_start = time.perf_counter()

        for i in range(100):
            session_manager = registry.resolve(ISessionManager)

        scope_end = time.perf_counter()
        scope_time_ms = (scope_end - scope_start) * 1000

        print(f"  100 scoped resolutions: {scope_time_ms:.2f}ms")
        print(f"  Average scoped resolution: {scope_time_ms / 100:.3f}ms")


# =============================================================================
# Main Demo Function
# =============================================================================


def run_all_examples():
    """Run all ServiceRegistry integration examples."""
    print("🎮 Kaiju Guardians ServiceRegistry Integration Examples")
    print("=" * 60)
    print("Demonstrating real-world dependency injection patterns")

    try:
        example_1_basic_game_systems()
        example_2_character_factory()
        example_3_scoped_sessions()
        example_4_factory_methods()
        example_5_performance_monitoring()

        print("\n" + "=" * 60)
        print("✅ All examples completed successfully!")
        print("🚀 ServiceRegistry is ready for game development!")
        print("=" * 60)

    except Exception as e:
        print(f"\n❌ Example failed: {e}")
        raise


if __name__ == "__main__":
    run_all_examples()

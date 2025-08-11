# GameStateManager Integration Examples

> **Document Version**: 1.0  
> **Created**: 2025-08-11  
> **Status**: Integration Examples and Patterns  
> **Priority**: High - Developer Reference

---

## 📋 Overview

This document provides comprehensive integration examples showing how the GameStateManager system integrates with other game systems, particularly the Character System and Puzzle System. These examples demonstrate real-world usage patterns and best practices.

## 🦖 Character System Integration

### Character State Management

```python
# examples/character_state_integration.py
import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass

from kaiju_guardians.core.state import (
    IGameStateManager, GameStateContainer, GameState,
    CharacterStateData, StateTransitionEvent
)
from kaiju_guardians.core.di_container import DIContainer
from kaiju_guardians.characters import ICharacterFactory, CharacterType
from kaiju_guardians.core.events import IEventDispatcher, event_handler

@dataclass
class CharacterProgressionData:
    """Character progression state data."""
    character_id: str
    level: int
    experience: float
    health: float
    energy: float
    abilities: list[str]
    equipment: Dict[str, Any]
    synergy_bonuses: Dict[str, float]

class CharacterStateIntegration:
    """Integration between Character System and GameStateManager."""
    
    def __init__(self, container: DIContainer):
        self.container = container
        self.state_manager: IGameStateManager = None
        self.character_factory: ICharacterFactory = None
        self.event_dispatcher: IEventDispatcher = None
    
    async def initialize(self):
        """Initialize the integration system."""
        # Resolve dependencies
        self.state_manager = self.container.resolve(IGameStateManager)
        self.character_factory = self.container.resolve(ICharacterFactory)
        self.event_dispatcher = self.container.resolve(IEventDispatcher)
        
        # Initialize state manager
        await self.state_manager.initialize()
        
        # Register event handlers
        await self._register_event_handlers()
    
    async def _register_event_handlers(self):
        """Register event handlers for character-state integration."""
        
        @event_handler(StateTransitionEvent)
        class CharacterStateHandler:
            def __init__(self, integration: CharacterStateIntegration):
                self.integration = integration
            
            async def handle(self, event: StateTransitionEvent):
                """Handle state transitions affecting characters."""
                if event.to_state == GameState.CHARACTER_SELECTION:
                    await self.integration._prepare_character_selection()
                elif event.to_state == GameState.IN_GAME:
                    await self.integration._initialize_active_characters()
                elif event.to_state == GameState.MENU:
                    await self.integration._save_character_progress()
        
        # Register the handler
        handler = CharacterStateHandler(self)
        await self.event_dispatcher.subscribe(StateTransitionEvent, handler)
    
    async def create_character_with_state(
        self, 
        character_type: CharacterType, 
        level: int = 1,
        custom_abilities: Optional[list[str]] = None
    ) -> str:
        """Create a character and integrate with state management."""
        
        # Create character through factory
        character = await self.character_factory.create_character(
            character_type=character_type,
            level=level,
            abilities=custom_abilities or []
        )
        
        # Create character state data
        character_state = CharacterStateData(
            character_id=character.character_id,
            character_type=character_type.value,
            level=level,
            experience=0.0,
            health=character.max_health,
            energy=character.max_energy,
            abilities=character.abilities.keys(),
            equipment={},
            synergy_data={},
            progression_data={
                "total_experience": 0.0,
                "abilities_unlocked": len(character.abilities),
                "synergy_level": 1
            }
        )
        
        # Update game state
        current_state_data = self.state_manager.get_state_data()
        current_state_data.characters[character.character_id] = character_state
        await self.state_manager.set_state_data(current_state_data)
        
        # Save state
        await self.state_manager.save_state(
            f"character_created_{character.character_id}",
            {
                "description": f"Character {character_type.value} created",
                "character_id": character.character_id,
                "level": level
            }
        )
        
        return character.character_id
    
    async def level_up_character(self, character_id: str, experience_gained: float):
        """Handle character level up with state persistence."""
        
        # Get current state
        state_data = self.state_manager.get_state_data()
        character_state = state_data.characters.get(character_id)
        
        if not character_state:
            raise ValueError(f"Character {character_id} not found in state")
        
        # Calculate new level and experience
        old_level = character_state.level
        character_state.experience += experience_gained
        
        # Level up logic (simplified)
        experience_per_level = 100.0
        new_level = int(character_state.experience // experience_per_level) + 1
        
        if new_level > old_level:
            character_state.level = new_level
            
            # Unlock new abilities based on level
            new_abilities = await self._unlock_abilities_for_level(
                character_state.character_type, 
                new_level
            )
            character_state.abilities.extend(new_abilities)
            
            # Update health and energy maximums
            character_state.health = min(
                character_state.health + 10,  # Health bonus per level
                100.0 + (new_level - 1) * 10  # Max health formula
            )
            
            # Dispatch level up event
            from kaiju_guardians.characters.events import CharacterLevelUpEvent
            await self.event_dispatcher.dispatch(CharacterLevelUpEvent(
                character_id=character_id,
                old_level=old_level,
                new_level=new_level,
                new_abilities=new_abilities
            ))
        
        # Update state
        await self.state_manager.set_state_data(state_data)
        
        # Auto-save on level up
        if new_level > old_level:
            await self.state_manager.save_state(
                f"level_up_{character_id}_{new_level}",
                {
                    "description": f"Level up to {new_level}",
                    "character_id": character_id,
                    "old_level": old_level,
                    "new_level": new_level
                }
            )
    
    async def calculate_team_synergy(self, character_ids: list[str]) -> Dict[str, float]:
        """Calculate team synergy bonuses and update state."""
        
        state_data = self.state_manager.get_state_data()
        synergy_bonuses = {}
        
        # Get character data
        characters = []
        for char_id in character_ids:
            char_state = state_data.characters.get(char_id)
            if char_state:
                characters.append(char_state)
        
        # Calculate synergy bonuses (simplified logic)
        if len(characters) >= 2:
            # Godzilla + Kong synergy
            godzilla = next((c for c in characters if c.character_type == "godzilla"), None)
            kong = next((c for c in characters if c.character_type == "kong"), None)
            
            if godzilla and kong:
                synergy_bonuses["titan_resonance"] = 1.25  # 25% damage boost
                
                # Update character states with synergy
                godzilla.synergy_data["titan_resonance"] = 1.25
                kong.synergy_data["titan_resonance"] = 1.25
        
        # Update state with synergy data
        await self.state_manager.set_state_data(state_data)
        
        return synergy_bonuses
    
    async def _prepare_character_selection(self):
        """Prepare character selection state."""
        # Load available characters from state
        state_data = self.state_manager.get_state_data()
        
        # Ensure default characters are available
        default_characters = ["godzilla", "kong", "suko"]
        for char_type in default_characters:
            if char_type not in state_data.characters:
                # Create default character state
                await self.create_character_with_state(
                    CharacterType(char_type),
                    level=1
                )
    
    async def _initialize_active_characters(self):
        """Initialize active characters for gameplay."""
        state_data = self.state_manager.get_state_data()
        
        # Get selected characters (from context or state)
        selected_characters = state_data.session_data.get("selected_characters", [])
        
        if selected_characters:
            # Calculate team synergy
            await self.calculate_team_synergy(selected_characters)
            
            # Initialize character instances for gameplay
            for char_id in selected_characters:
                char_state = state_data.characters[char_id]
                character = await self.character_factory.create_character(
                    character_type=CharacterType(char_state.character_type),
                    level=char_state.level,
                    abilities=list(char_state.abilities)
                )
                
                # Restore character state
                character.health = char_state.health
                character.energy = char_state.energy
    
    async def _save_character_progress(self):
        """Save character progress when returning to menu."""
        await self.state_manager.save_state(
            "auto_save_character_progress",
            {
                "description": "Automatic character progress save",
                "timestamp": time.time(),
                "reason": "menu_transition"
            }
        )
    
    async def _unlock_abilities_for_level(self, character_type: str, level: int) -> list[str]:
        """Unlock new abilities based on character level."""
        ability_unlocks = {
            "godzilla": {
                3: ["radiation_pulse"],
                5: ["tectonic_roar"],
                10: ["void_breaker"]
            },
            "kong": {
                3: ["trial_echo"],
                8: ["echo_surge"],
                12: ["primal_fury"]
            },
            "suko": {
                4: ["tunnel_instinct"],
                7: ["crystal_trap"],
                12: ["volcanic_bloom"]
            }
        }
        
        unlocks = ability_unlocks.get(character_type, {})
        return unlocks.get(level, [])

# Usage Example
async def main():
    """Example usage of character-state integration."""
    
    # Setup container and integration
    container = GameStateContainer()
    await container.initialize_system()
    
    integration = CharacterStateIntegration(container)
    await integration.initialize()
    
    # Create characters
    godzilla_id = await integration.create_character_with_state(
        CharacterType.GODZILLA,
        level=1
    )
    
    kong_id = await integration.create_character_with_state(
        CharacterType.KONG,
        level=1
    )
    
    # Level up Godzilla
    await integration.level_up_character(godzilla_id, 250.0)  # Level 3
    
    # Calculate team synergy
    synergy = await integration.calculate_team_synergy([godzilla_id, kong_id])
    print(f"Team synergy bonuses: {synergy}")
    
    # Transition to gameplay
    state_manager = container.resolve(IGameStateManager)
    await state_manager.transition_to(GameState.IN_GAME, {
        "selected_characters": [godzilla_id, kong_id]
    })

if __name__ == "__main__":
    asyncio.run(main())
```

## 🧩 Puzzle System Integration

### Puzzle Progress Management

```python
# examples/puzzle_state_integration.py
import asyncio
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

from kaiju_guardians.core.state import (
    IGameStateManager, GameStateContainer, GameState,
    PuzzleProgressData, StateTransitionEvent
)
from kaiju_guardians.core.di_container import DIContainer
from kaiju_guardians.puzzles import IPuzzleFactory, PuzzleType, DifficultyLevel
from kaiju_guardians.core.events import IEventDispatcher, event_handler

@dataclass
class PuzzleCompletionData:
    """Puzzle completion tracking data."""
    puzzle_id: str
    puzzle_type: PuzzleType
    difficulty: DifficultyLevel
    completion_time: float
    attempts: int
    hints_used: int
    perfect_completion: bool
    character_used: str

class PuzzleStateIntegration:
    """Integration between Puzzle System and GameStateManager."""
    
    def __init__(self, container: DIContainer):
        self.container = container
        self.state_manager: IGameStateManager = None
        self.puzzle_factory: IPuzzleFactory = None
        self.event_dispatcher: IEventDispatcher = None
    
    async def initialize(self):
        """Initialize the puzzle-state integration."""
        # Resolve dependencies
        self.state_manager = self.container.resolve(IGameStateManager)
        self.puzzle_factory = self.container.resolve(IPuzzleFactory)
        self.event_dispatcher = self.container.resolve(IEventDispatcher)
        
        # Initialize state manager
        await self.state_manager.initialize()
        
        # Register event handlers
        await self._register_event_handlers()
    
    async def _register_event_handlers(self):
        """Register event handlers for puzzle-state integration."""
        
        @event_handler(StateTransitionEvent)
        class PuzzleStateHandler:
            def __init__(self, integration: PuzzleStateIntegration):
                self.integration = integration
            
            async def handle(self, event: StateTransitionEvent):
                """Handle state transitions affecting puzzles."""
                if event.to_state == GameState.IN_PUZZLE:
                    await self.integration._initialize_puzzle_session()
                elif event.to_state == GameState.IN_GAME:
                    await self.integration._finalize_puzzle_session()
        
        # Register puzzle completion events
        from kaiju_guardians.puzzles.events import PuzzleCompletedEvent, PuzzleFailedEvent
        
        @event_handler(PuzzleCompletedEvent)
        class PuzzleCompletionHandler:
            def __init__(self, integration: PuzzleStateIntegration):
                self.integration = integration
            
            async def handle(self, event: PuzzleCompletedEvent):
                """Handle puzzle completion."""
                await self.integration.record_puzzle_completion(
                    puzzle_id=event.puzzle_id,
                    completion_time=event.completion_time,
                    attempts=event.attempts,
                    hints_used=event.hints_used,
                    perfect_completion=event.perfect_completion
                )
        
        # Register handlers
        state_handler = PuzzleStateHandler(self)
        completion_handler = PuzzleCompletionHandler(self)
        
        await self.event_dispatcher.subscribe(StateTransitionEvent, state_handler)
        await self.event_dispatcher.subscribe(PuzzleCompletedEvent, completion_handler)
    
    async def create_puzzle_with_state(
        self,
        puzzle_type: PuzzleType,
        zone_id: str,
        difficulty: Optional[DifficultyLevel] = None
    ) -> str:
        """Create a puzzle and integrate with state management."""
        
        # Get current state for adaptive difficulty
        state_data = self.state_manager.get_state_data()
        
        # Calculate adaptive difficulty if not specified
        if difficulty is None:
            difficulty = await self._calculate_adaptive_difficulty(
                puzzle_type, 
                state_data
            )
        
        # Create puzzle through factory
        puzzle = await self.puzzle_factory.create_puzzle({
            "type": puzzle_type,
            "difficulty": difficulty,
            "zone_id": zone_id,
            "adaptive": True
        })
        
        # Create puzzle state data
        puzzle_state = PuzzleProgressData(
            puzzle_id=puzzle.puzzle_id,
            puzzle_type=puzzle_type.value,
            zone_id=zone_id,
            difficulty_level=difficulty.value,
            completed=False,
            best_time=None,
            total_attempts=0,
            hints_used=0,
            first_completion_date=None,
            last_attempt_date=datetime.now().isoformat()
        )
        
        # Update game state
        current_state_data = self.state_manager.get_state_data()
        current_state_data.puzzle_progress[puzzle.puzzle_id] = puzzle_state
        await self.state_manager.set_state_data(current_state_data)
        
        return puzzle.puzzle_id
    
    async def record_puzzle_completion(
        self,
        puzzle_id: str,
        completion_time: float,
        attempts: int,
        hints_used: int,
        perfect_completion: bool
    ):
        """Record puzzle completion and update state."""
        
        # Get current state
        state_data = self.state_manager.get_state_data()
        puzzle_state = state_data.puzzle_progress.get(puzzle_id)
        
        if not puzzle_state:
            raise ValueError(f"Puzzle {puzzle_id} not found in state")
        
        # Update puzzle progress
        puzzle_state.completed = True
        puzzle_state.total_attempts += attempts
        puzzle_state.hints_used += hints_used
        puzzle_state.last_attempt_date = datetime.now().isoformat()
        
        # Update best time
        if puzzle_state.best_time is None or completion_time < puzzle_state.best_time:
            puzzle_state.best_time = completion_time
        
        # Set first completion date if not set
        if puzzle_state.first_completion_date is None:
            puzzle_state.first_completion_date = datetime.now().isoformat()
        
        # Update zone progress
        await self._update_zone_progress(puzzle_state.zone_id, puzzle_id)
        
        # Award experience to active character
        await self._award_puzzle_experience(
            puzzle_state, 
            completion_time, 
            perfect_completion
        )
        
        # Update state
        await self.state_manager.set_state_data(state_data)
        
        # Auto-save on puzzle completion
        await self.state_manager.save_state(
            f"puzzle_completed_{puzzle_id}",
            {
                "description": f"Puzzle {puzzle_state.puzzle_type} completed",
                "puzzle_id": puzzle_id,
                "completion_time": completion_time,
                "perfect": perfect_completion
            }
        )
    
    async def get_zone_puzzle_progress(self, zone_id: str) -> Dict[str, Any]:
        """Get puzzle progress for a specific zone."""
        
        state_data = self.state_manager.get_state_data()
        zone_puzzles = {
            puzzle_id: puzzle_data 
            for puzzle_id, puzzle_data in state_data.puzzle_progress.items()
            if puzzle_data.zone_id == zone_id
        }
        
        # Calculate zone statistics
        total_puzzles = len(zone_puzzles)
        completed_puzzles = sum(1 for p in zone_puzzles.values() if p.completed)
        completion_percentage = (completed_puzzles / total_puzzles * 100) if total_puzzles > 0 else 0
        
        # Calculate average completion time
        completed_times = [
            p.best_time for p in zone_puzzles.values() 
            if p.completed and p.best_time is not None
        ]
        average_time = sum(completed_times) / len(completed_times) if completed_times else None
        
        return {
            "zone_id": zone_id,
            "total_puzzles": total_puzzles,
            "completed_puzzles": completed_puzzles,
            "completion_percentage": completion_percentage,
            "average_completion_time": average_time,
            "puzzles": zone_puzzles
        }
    
    async def unlock_advanced_puzzles(self, zone_id: str) -> list[str]:
        """Unlock advanced puzzles based on zone progress."""
        
        zone_progress = await self.get_zone_puzzle_progress(zone_id)
        
        # Unlock criteria: 80% completion rate
        if zone_progress["completion_percentage"] >= 80.0:
            # Create advanced puzzles
            advanced_puzzle_ids = []
            
            for puzzle_type in [PuzzleType.VOID_UNLEASHED, PuzzleType.CELESTIAL_HARMONY]:
                puzzle_id = await self.create_puzzle_with_state(
                    puzzle_type=puzzle_type,
                    zone_id=zone_id,
                    difficulty=DifficultyLevel.EXPERT
                )
                advanced_puzzle_ids.append(puzzle_id)
            
            # Update zone data
            state_data = self.state_manager.get_state_data()
            zone_data = state_data.zone_progress.get(zone_id, {})
            zone_data["advanced_puzzles_unlocked"] = True
            zone_data["advanced_puzzle_ids"] = advanced_puzzle_ids
            state_data.zone_progress[zone_id] = zone_data
            
            await self.state_manager.set_state_data(state_data)
            
            return advanced_puzzle_ids
        
        return []
    
    async def _calculate_adaptive_difficulty(
        self, 
        puzzle_type: PuzzleType, 
        state_data: Any
    ) -> DifficultyLevel:
        """Calculate adaptive difficulty based on player performance."""
        
        # Get player's performance with this puzzle type
        type_puzzles = [
            p for p in state_data.puzzle_progress.values()
            if p.puzzle_type == puzzle_type.value and p.completed
        ]
        
        if not type_puzzles:
            return DifficultyLevel.EASY  # Start with easy for new puzzle types
        
        # Calculate success metrics
        total_attempts = sum(p.total_attempts for p in type_puzzles)
        total_puzzles = len(type_puzzles)
        average_attempts = total_attempts / total_puzzles
        
        # Calculate average completion time
        completion_times = [p.best_time for p in type_puzzles if p.best_time]
        average_time = sum(completion_times) / len(completion_times) if completion_times else 60.0
        
        # Adaptive difficulty logic
        if average_attempts <= 2 and average_time <= 30.0:
            return DifficultyLevel.EXPERT
        elif average_attempts <= 3 and average_time <= 45.0:
            return DifficultyLevel.HARD
        elif average_attempts <= 5 and average_time <= 60.0:
            return DifficultyLevel.MEDIUM
        else:
            return DifficultyLevel.EASY
    
    async def _update_zone_progress(self, zone_id: str, completed_puzzle_id: str):
        """Update zone progress based on puzzle completion."""
        
        state_data = self.state_manager.get_state_data()
        zone_data = state_data.zone_progress.get(zone_id, {})
        
        # Initialize zone data if needed
        if "completed_puzzles" not in zone_data:
            zone_data["completed_puzzles"] = []
        
        # Add completed puzzle
        if completed_puzzle_id not in zone_data["completed_puzzles"]:
            zone_data["completed_puzzles"].append(completed_puzzle_id)
        
        # Update completion percentage
        zone_progress = await self.get_zone_puzzle_progress(zone_id)
        zone_data["completion_percentage"] = zone_progress["completion_percentage"]
        
        # Check for zone completion
        if zone_progress["completion_percentage"] >= 100.0:
            zone_data["completed"] = True
            zone_data["completion_date"] = datetime.now().isoformat()
            
            # Unlock next zone or advanced content
            await self._unlock_next_content(zone_id)
        
        state_data.zone_progress[zone_id] = zone_data
        await self.state_manager.set_state_data(state_data)
    
    async def _award_puzzle_experience(
        self,
        puzzle_state: PuzzleProgressData,
        completion_time: float,
        perfect_completion: bool
    ):
        """Award experience to active character based on puzzle performance."""
        
        # Base experience calculation
        base_experience = {
            "easy": 10.0,
            "medium": 20.0,
            "hard": 35.0,
            "expert": 50.0
        }.get(puzzle_state.difficulty_level, 10.0)
        
        # Time bonus (faster completion = more experience)
        time_bonus = max(0, 30.0 - completion_time) * 0.5
        
        # Perfect completion bonus
        perfect_bonus = 15.0 if perfect_completion else 0.0
        
        # First completion bonus
        first_completion_bonus = 10.0 if puzzle_state.first_completion_date is None else 0.0
        
        total_experience = base_experience + time_bonus + perfect_bonus + first_completion_bonus
        
        # Award to active character (simplified - would integrate with character system)
        state_data = self.state_manager.get_state_data()
        active_character_id = state_data.session_data.get("active_character")
        
        if active_character_id and active_character_id in state_data.characters:
            character_state = state_data.characters[active_character_id]
            character_state.experience += total_experience
            
            # Dispatch experience gained event
            from kaiju_guardians.characters.events import ExperienceGainedEvent
            await self.event_dispatcher.dispatch(ExperienceGainedEvent(
                character_id=active_character_id,
                experience_gained=total_experience,
                source="puzzle_completion",
                puzzle_id=puzzle_state.puzzle_id
            ))
    
    async def _initialize_puzzle_session(self):
        """Initialize puzzle session state."""
        state_data = self.state_manager.get_state_data()
        
        # Set session data for puzzle mode
        state_data.session_data["puzzle_session_start"] = datetime.now().isoformat()
        state_data.session_data["puzzle_attempts_this_session"] = 0
        
        await self.state_manager.set_state_data(state_data)
    
    async def _finalize_puzzle_session(self):
        """Finalize puzzle session and save progress."""
        await self.state_manager.save_state(
            "puzzle_session_complete",
            {
                "description": "Puzzle session completed",
                "timestamp": datetime.now().isoformat()
            }
        )
    
    async def _unlock_next_content(self, completed_zone_id: str):
        """Unlock next content based on zone completion."""
        
        zone_unlock_sequence = {
            "crystal_caverns": "sukos_tunnel_run",
            "sukos_tunnel_run": "coastal_city",
            "coastal_city": "volcanic_ridge",
            "volcanic_ridge": "titan_arena",
            "titan_arena": "sky_rift"
        }
        
        next_zone = zone_unlock_sequence.get(completed_zone_id)
        if next_zone:
            state_data = self.state_manager.get_state_data()
            
            if next_zone not in state_data.zone_progress:
                state_data.zone_progress[next_zone] = {
                    "unlocked": True,
                    "unlock_date": datetime.now().isoformat(),
                    "unlocked_by": completed_zone_id
                }
                
                await self.state_manager.set_state_data(state_data)
                
                # Dispatch zone unlock event
                from kaiju_guardians.zones.events import ZoneUnlockedEvent
                await self.event_dispatcher.dispatch(ZoneUnlockedEvent(
                    zone_id=next_zone,
                    unlocked_by=completed_zone_id
                ))

# Usage Example
async def main():
    """Example usage of puzzle-state integration."""
    
    # Setup container and integration
    container = GameStateContainer()
    await container.initialize_system()
    
    integration = PuzzleStateIntegration(container)
    await integration.initialize()
    
    # Create puzzles for a zone
    zone_id = "crystal_caverns"
    
    puzzle_ids = []
    for puzzle_type in [PuzzleType.GRAVITY_COLLAPSE, PuzzleType.LIGHT_SINGULARITY]:
        puzzle_id = await integration.create_puzzle_with_state(
            puzzle_type=puzzle_type,
            zone_id=zone_id
        )
        puzzle_ids.append(puzzle_id)
    
    # Simulate puzzle completion
    await integration.record_puzzle_completion(
        puzzle_id=puzzle_ids[0],
        completion_time=25.5,
        attempts=2,
        hints_used=0,
        perfect_completion=True
    )
    
    # Check zone progress
    zone_progress = await integration.get_zone_puzzle_progress(zone_id)
    print(f"Zone progress: {zone_progress['completion_percentage']:.1f}%")
    
    # Try to unlock advanced puzzles
    advanced_puzzles = await integration.unlock_advanced_puzzles(zone_id)
    if advanced_puzzles:
        print(f"Unlocked advanced puzzles: {advanced_puzzles}")

if __name__ == "__main__":
    asyncio.run(main())
```

## 🎮 Complete Game Session Integration

### Full Workflow Example

```python
# examples/complete_game_session.py
import asyncio
from typing import Dict, Any
from datetime import datetime

from kaiju_guardians.core.state import GameStateContainer, IGameStateManager, GameState
from kaiju_guardians.core.di_container import DIContainer

class CompleteGameSession:
    """Complete game session demonstrating full integration."""
    
    def __init__(self):
        self.container: DIContainer = None
        self.state_manager: IGameStateManager = None
        self.character_integration = None
        self.puzzle_integration = None
    
    async def initialize(self):
        """Initialize complete game session."""
        # Setup DI container
        self.container = GameStateContainer()
        await self.container.initialize_system()
        
        # Get state manager
        self.state_manager = self.container.resolve(IGameStateManager)
        await self.state_manager.initialize()
        
        # Setup integrations
        from examples.character_state_integration import CharacterStateIntegration
        from examples.puzzle_state_integration import PuzzleStateIntegration
        
        self.character_integration = CharacterStateIntegration(self.container)
        await self.character_integration.initialize()
        
        self.puzzle_integration = PuzzleStateIntegration(self.container)
        await self.puzzle_integration.initialize()
    
    async def run_complete_session(self):
        """Run a complete game session from start to finish."""
        
        print("🎮 Starting Kaiju Guardians Game Session")
        
        # 1. Game Start (Menu State)
        print("\n📱 Game Menu")
        assert self.state_manager.current_state == GameState.MENU
        

        # 1. Game Start (Menu State)
        print("\n📱 Game Menu")
        assert self.state_manager.current_state == GameState.MENU
        
        # 2. Character Selection
        print("\n🦖 Character Selection")
        await self.state_manager.transition_to(GameState.CHARACTER_SELECTION)
        
        # Create and select characters
        godzilla_id = await self.character_integration.create_character_with_state(
            CharacterType.GODZILLA, level=1
        )
        kong_id = await self.character_integration.create_character_with_state(
            CharacterType.KONG, level=1
        )
        
        # Set selected characters in session
        state_data = self.state_manager.get_state_data()
        state_data.session_data["selected_characters"] = [godzilla_id, kong_id]
        state_data.session_data["active_character"] = godzilla_id
        await self.state_manager.set_state_data(state_data)
        
        print(f"✅ Selected characters: Godzilla ({godzilla_id}), Kong ({kong_id})")
        
        # 3. Enter Game World
        print("\n🌍 Entering Game World")
        await self.state_manager.transition_to(GameState.IN_GAME, {
            "zone_id": "crystal_caverns",
            "selected_characters": [godzilla_id, kong_id]
        })
        
        # Calculate team synergy
        synergy_bonuses = await self.character_integration.calculate_team_synergy([godzilla_id, kong_id])
        print(f"🤝 Team synergy bonuses: {synergy_bonuses}")
        
        # 4. Puzzle Gameplay
        print("\n🧩 Puzzle Gameplay")
        
        # Create puzzles for the zone
        puzzle_ids = []
        for puzzle_type in [PuzzleType.GRAVITY_COLLAPSE, PuzzleType.LIGHT_SINGULARITY]:
            puzzle_id = await self.puzzle_integration.create_puzzle_with_state(
                puzzle_type=puzzle_type,
                zone_id="crystal_caverns"
            )
            puzzle_ids.append(puzzle_id)
            print(f"📝 Created puzzle: {puzzle_type.value} ({puzzle_id})")
        
        # Simulate puzzle solving
        await self.state_manager.transition_to(GameState.IN_PUZZLE, {
            "puzzle_id": puzzle_ids[0]
        })
        
        # Complete first puzzle
        await self.puzzle_integration.record_puzzle_completion(
            puzzle_id=puzzle_ids[0],
            completion_time=28.5,
            attempts=2,
            hints_used=0,
            perfect_completion=True
        )
        print(f"🎉 Completed puzzle {puzzle_ids[0]} in 28.5 seconds!")
        
        # Return to game world
        await self.state_manager.transition_to(GameState.IN_GAME)
        
        # 5. Character Progression
        print("\n⭐ Character Progression")
        
        # Level up Godzilla from puzzle completion experience
        await self.character_integration.level_up_character(godzilla_id, 150.0)
        
        # Check character state
        state_data = self.state_manager.get_state_data()
        godzilla_state = state_data.characters[godzilla_id]
        print(f"📈 Godzilla is now level {godzilla_state.level} with {godzilla_state.experience} XP")
        
        # 6. Zone Progress
        print("\n🗺️ Zone Progress")
        
        zone_progress = await self.puzzle_integration.get_zone_puzzle_progress("crystal_caverns")
        print(f"🏆 Crystal Caverns completion: {zone_progress['completion_percentage']:.1f}%")
        
        # Complete more puzzles to unlock advanced content
        await self.puzzle_integration.record_puzzle_completion(
            puzzle_id=puzzle_ids[1],
            completion_time=35.2,
            attempts=3,
            hints_used=1,
            perfect_completion=False
        )
        
        # 7. Save Game Progress
        print("\n💾 Saving Game Progress")
        
        save_success = await self.state_manager.save_state(
            "main_save_slot",
            {
                "description": "Crystal Caverns progress",
                "zone": "crystal_caverns",
                "characters": [godzilla_id, kong_id],
                "completion_percentage": zone_progress['completion_percentage']
            }
        )
        
        if save_success:
            print("✅ Game saved successfully!")
        
        # 8. Return to Menu
        print("\n🏠 Returning to Menu")
        await self.state_manager.transition_to(GameState.MENU)
        
        # 9. Load Game Demonstration
        print("\n📂 Load Game Demonstration")
        
        # Reset state to simulate fresh start
        await self.state_manager.reset_state()
        
        # Load saved game
        load_success = await self.state_manager.load_state("main_save_slot")
        
        if load_success:
            print("✅ Game loaded successfully!")
            
            # Verify loaded state
            loaded_state = self.state_manager.get_state_data()
            print(f"🔍 Loaded characters: {list(loaded_state.characters.keys())}")
            print(f"🔍 Loaded puzzle progress: {len(loaded_state.puzzle_progress)} puzzles")
        
        # 10. Session Summary
        print("\n📊 Session Summary")
        await self._print_session_summary()
        
        print("\n🎮 Game Session Complete!")
    
    async def _print_session_summary(self):
        """Print comprehensive session summary."""
        
        state_data = self.state_manager.get_state_data()
        
        # Character summary
        print("\n👥 Characters:")
        for char_id, char_data in state_data.characters.items():
            print(f"  • {char_data.character_type.title()}: Level {char_data.level}, {char_data.experience} XP")
        
        # Puzzle summary
        print("\n🧩 Puzzles:")
        completed_puzzles = [p for p in state_data.puzzle_progress.values() if p.completed]
        total_puzzles = len(state_data.puzzle_progress)
        print(f"  • Completed: {len(completed_puzzles)}/{total_puzzles}")
        
        if completed_puzzles:
            avg_time = sum(p.best_time for p in completed_puzzles if p.best_time) / len(completed_puzzles)
            print(f"  • Average completion time: {avg_time:.1f} seconds")
        
        # Zone summary
        print("\n🗺️ Zones:")
        for zone_id, zone_data in state_data.zone_progress.items():
            completion = zone_data.get("completion_percentage", 0)
            print(f"  • {zone_id.replace('_', ' ').title()}: {completion:.1f}% complete")
        
        # Save summary
        saves = await self.state_manager.list_saves()
        print(f"\n💾 Saves: {len(saves)} save files")

# Usage Examples
async def run_character_integration_example():
    """Run character integration example."""
    print("🦖 Character Integration Example")
    
    container = GameStateContainer()
    await container.initialize_system()
    
    integration = CharacterStateIntegration(container)
    await integration.initialize()
    
    # Create and level up characters
    godzilla_id = await integration.create_character_with_state(CharacterType.GODZILLA)
    await integration.level_up_character(godzilla_id, 300.0)  # Level 4
    
    kong_id = await integration.create_character_with_state(CharacterType.KONG)
    
    # Calculate synergy
    synergy = await integration.calculate_team_synergy([godzilla_id, kong_id])
    print(f"Team synergy: {synergy}")

async def run_puzzle_integration_example():
    """Run puzzle integration example."""
    print("🧩 Puzzle Integration Example")
    
    container = GameStateContainer()
    await container.initialize_system()
    
    integration = PuzzleStateIntegration(container)
    await integration.initialize()
    
    # Create and complete puzzles
    puzzle_id = await integration.create_puzzle_with_state(
        PuzzleType.GRAVITY_COLLAPSE,
        "crystal_caverns"
    )
    
    await integration.record_puzzle_completion(
        puzzle_id=puzzle_id,
        completion_time=22.3,
        attempts=1,
        hints_used=0,
        perfect_completion=True
    )
    
    # Check progress
    progress = await integration.get_zone_puzzle_progress("crystal_caverns")
    print(f"Zone progress: {progress}")

async def run_complete_session_example():
    """Run complete game session example."""
    session = CompleteGameSession()
    await session.initialize()
    await session.run_complete_session()

# Main execution
if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        example = sys.argv[1]
        if example == "character":
            asyncio.run(run_character_integration_example())
        elif example == "puzzle":
            asyncio.run(run_puzzle_integration_example())
        elif example == "complete":
            asyncio.run(run_complete_session_example())
        else:
            print("Available examples: character, puzzle, complete")
    else:
        print("Running complete session example...")
        asyncio.run(run_complete_session_example())

## 🔧 Integration Best Practices

### Error Handling Patterns

```python
# Error handling in integrations
class IntegrationErrorHandler:
    """Centralized error handling for integrations."""
    
    @staticmethod
    async def handle_state_error(error: Exception, context: Dict[str, Any]):
        """Handle state management errors."""
        if isinstance(error, StateTransitionError):
            # Log transition error and attempt recovery
            print(f"State transition failed: {error}")
            # Attempt to return to safe state
            return await context["state_manager"].transition_to(GameState.MENU)
        
        elif isinstance(error, StatePersistenceError):
            # Handle save/load errors
            print(f"State persistence failed: {error}")
            # Create backup save
            return await context["state_manager"].save_state("emergency_backup")
        
        else:
            # Generic error handling
            print(f"Unexpected error: {error}")
            return False
```

### Performance Optimization

```python
# Performance optimization patterns
class IntegrationOptimizer:
    """Performance optimization for integrations."""
    
    @staticmethod
    async def batch_state_updates(updates: list[callable]):
        """Batch multiple state updates for efficiency."""
        # Collect all updates
        state_changes = []
        for update_func in updates:
            changes = await update_func()
            state_changes.extend(changes)
        
        # Apply all changes in single transaction
        # This reduces the number of state serialization operations
        return await apply_batch_changes(state_changes)
    
    @staticmethod
    def cache_frequently_accessed_data(state_manager: IGameStateManager):
        """Cache frequently accessed state data."""
        # Cache character data, puzzle progress, etc.
        # Reduces repeated state data access
        pass
```

---

## 📋 Summary

This comprehensive integration examples document provides:

- **Character System Integration**: Complete character state management with progression, synergy, and persistence
- **Puzzle System Integration**: Puzzle progress tracking, adaptive difficulty, and zone progression
- **Complete Game Session**: Full workflow demonstrating all integrations working together
- **Error Handling Patterns**: Robust error handling for production use
- **Performance Optimization**: Best practices for efficient state management
- **Usage Examples**: Multiple examples for different integration scenarios

These examples demonstrate how the GameStateManager seamlessly integrates with other game systems to provide a cohesive, persistent game experience.
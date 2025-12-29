# Converting Kaiju Guardians to Single Player vs Computer

## Overview

This document outlines the changes required to convert **Kaiju Guardians: Earth's Protectors** from a two-player co-op game (local/online) to a single-player experience where the player competes against computer-controlled opponents. This includes AI implementation, game mode modifications, UI updates, and architectural changes.

---

## Table of Contents

1. [Current Architecture Analysis](#current-architecture-analysis)
2. [AI System Implementation](#ai-system-implementation)
3. [Game Mode Modifications](#game-mode-modifications)
4. [Character Controller Changes](#character-controller-changes)
5. [Combat System Updates](#combat-system-updates)
6. [UI/UX Modifications](#uiux-modifications)
7. [Multiplayer System Deprecation](#multiplayer-system-deprecation)
8. [New Systems Required](#new-systems-required)
9. [Testing Strategy](#testing-strategy)
10. [Implementation Phases](#implementation-phases)
11. [Estimated Effort](#estimated-effort)

---

## Current Architecture Analysis

### Existing Components to Modify

| Component                | Current State                    | Required Changes                           |
| ------------------------ | -------------------------------- | ------------------------------------------ |
| `multiplayer/`           | Full network stack (UDP, WebRTC) | Deprecate or repurpose for AI coordination |
| `characters/controller/` | Player input handling            | Add AI controller interface                |
| `combat/`                | Turn-based combat system         | Integrate AI decision-making               |
| `gameplay/game_modes/`   | Co-op mode support               | Add vs. computer mode                      |
| `gameplay/combat/ai/`    | Empty placeholder                | Implement full AI system                   |

### Current Player System

The game currently supports:

- **Single Player**: Player switches between Godzilla and Kong
- **Local Co-op**: Two players on one keyboard/controller
- **Online Co-op**: WebRTC/WebSocket multiplayer

### Target Conversion

Convert to:

- **Single Player vs. AI**: Player controls one character, AI controls opponent(s)
- **Character Selection**: Player chooses Godzilla, Kong, or Suko
- **AI Difficulty Levels**: Easy, Normal, Hard (matching existing difficulty scaling)

---

## AI System Implementation

### 2.1 AI Architecture

Create new package: `src/kaiju_guardians/ai/`

```
ai/
├── __init__.py
├── interfaces/
│   ├── __init__.py
│   ├── i_ai_controller.py      # Abstract AI controller interface
│   └── i_behavior_tree.py      # Behavior tree interface
├── controllers/
│   ├── __init__.py
│   ├── ai_character_controller.py  # Implements ICharacterController
│   ├── difficulty_manager.py       # Manages AI difficulty settings
│   └── personality_profiles.py     # Character-specific AI behaviors
├── decision_making/
│   ├── __init__.py
│   ├── behavior_tree.py        # Behavior tree implementation
│   ├── decision_tree.py        # Simple decision trees
│   ├── utility_ai.py           # Utility-based AI scoring
│   └── state_machine.py        # Finite state machine for AI states
├── strategies/
│   ├── __init__.py
│   ├── combat_strategy.py      # Combat decision logic
│   ├── movement_strategy.py    # Pathfinding and movement
│   ├── ability_strategy.py     # Ability usage timing
│   └── defensive_strategy.py   # When to retreat/heal
└── difficulty/
    ├── __init__.py
    ├── easy_profile.py         # Slower reactions, simple patterns
    ├── normal_profile.py       # Balanced gameplay
    └── hard_profile.py         # Fast reactions, complex strategies
```

### 2.2 AI Controller Interface

```python
# i_ai_controller.py
class IAIController(ICharacterController):
    """AI-controlled character interface."""

    @abstractmethod
    def set_difficulty(self, difficulty: DifficultyLevel) -> None:
        """Set AI difficulty level."""
        pass

    @abstractmethod
    def set_target(self, target: ICharacter) -> None:
        """Set current combat target."""
        pass

    @abstractmethod
    def evaluate_situation(self, game_state: GameState) -> AIDecision:
        """Evaluate game state and decide next action."""
        pass

    @abstractmethod
    def think(self, delta_time: float) -> None:
        """AI thinking/decision cycle."""
        pass
```

### 2.3 Character-Specific AI Behaviors

| Character    | AI Personality              | Combat Style                                         |
| ------------ | --------------------------- | ---------------------------------------------------- |
| **Godzilla** | Tactical, ranged preference | Maintains distance, uses atomic breath, area control |
| **Kong**     | Aggressive, melee-focused   | Closes distance, uses ground slam, throws objects    |
| **Suko**     | Evasive, support-oriented   | Hit-and-run, distracts, fetches power-ups            |

### 2.4 Behavior Tree Structure

```
Root (Selector)
├── Combat Branch (Sequence)
│   ├── Has Target?
│   ├── In Range? → Attack
│   └── Move Toward Target
├── Defense Branch (Sequence)
│   ├── Health Low?
│   ├── Find Cover
│   └── Use Defensive Ability
├── Support Branch (Sequence)
│   ├── Ally Needs Help?
│   ├── Move to Ally
│   └── Support Action
└── Idle Branch
    └── Patrol/Wander
```

---

## Game Mode Modifications

### 3.1 New Game Mode: VS Computer

Create: `src/kaiju_guardians/gameplay/game_modes/vs_computer.py`

```python
class VSComputerMode(GameMode):
    """Single player versus AI mode."""

    def __init__(self, player_character: CharacterType,
                 opponent_count: int = 1,
                 difficulty: DifficultyLevel = DifficultyLevel.NORMAL):
        self.player = None
        self.ai_opponents = []
        self.difficulty = difficulty
```

### 3.2 Mode Selection Flow

```
Main Menu
└── Play
    ├── Story Mode (existing)
    ├── VS Computer (new)
    │   ├── Select Your Character
    │   ├── Select Opponent(s)
    │   ├── Select Difficulty
    │   └── Select Arena/Zone
    └── Practice Mode (optional, no AI combat)
```

### 3.3 Match Types

| Match Type         | Description                        |
| ------------------ | ---------------------------------- |
| **1v1 Battle**     | Player vs single AI opponent       |
| **Survival**       | Player vs waves of AI enemies      |
| **Boss Rush**      | Player vs AI-controlled boss kaiju |
| **Challenge Mode** | Specific objectives against AI     |

---

## Character Controller Changes

### 4.1 Controller Factory Pattern

Modify `CharacterController` to support both human and AI control:

```python
class ControllerFactory:
    @staticmethod
    def create_controller(
        character: ICharacter,
        controller_type: ControllerType,
        difficulty: Optional[DifficultyLevel] = None
    ) -> ICharacterController:
        if controller_type == ControllerType.HUMAN:
            return CharacterController(character)
        elif controller_type == ControllerType.AI:
            return AICharacterController(character, difficulty)
```

### 4.2 Input Abstraction

Current `InputAction` enum remains, but AI generates these programmatically:

```python
class AICharacterController(ICharacterController):
    def think(self, delta_time: float) -> None:
        """Generate input actions based on AI decisions."""
        decision = self.behavior_tree.evaluate(self.game_state)

        for action in decision.actions:
            self.handle_input(action.type, action.state)
```

---

## Combat System Updates

### 5.1 Combat Participant Abstraction

The existing `ICombatParticipant` interface supports both players and AI:

```python
# No changes needed - interface already abstracts participant type
class ICombatParticipant(ABC):
    @abstractmethod
    def get_available_actions(self) -> List[str]:
        """Works for both human and AI."""
        pass
```

### 5.2 Turn Management for AI

Modify `TurnManager` to handle AI turns:

```python
class TurnManager:
    def process_turn(self, combat_id: str) -> None:
        current = self.get_current_participant()

        if isinstance(current.controller, AICharacterController):
            # AI makes decision
            action = current.controller.decide_action(self.combat_info)
            self.submit_action(combat_id, action)
        else:
            # Wait for player input
            pass
```

### 5.3 AI Combat Decision Making

| Factor            | Weight | Description                       |
| ----------------- | ------ | --------------------------------- |
| Target Health     | 0.3    | Prioritize low-health enemies     |
| Distance          | 0.2    | Optimal range for character type  |
| Ability Cooldowns | 0.2    | Use powerful abilities when ready |
| Own Health        | 0.2    | Defensive actions when low        |
| Environmental     | 0.1    | Use terrain advantages            |

---

## UI/UX Modifications

### 6.1 New UI Components

| Component                   | Description                                   |
| --------------------------- | --------------------------------------------- |
| `ai_difficulty_selector.py` | Difficulty selection widget                   |
| `opponent_selection.py`     | Choose AI opponents                           |
| `ai_indicator.py`           | Visual indicator for AI-controlled characters |
| `match_summary.py`          | Post-match stats (wins, damage dealt, etc.)   |

### 6.2 In-Game UI Changes

- **AI Health Bars**: Different color/style for AI opponents
- **AI Action Preview**: Optional hints showing AI's next move (Easy mode)
- **Combat Feedback**: Clear indicators when AI attacks
- **Difficulty Indicator**: Show current difficulty in HUD

### 6.3 Menu Flow Updates

```
Current:
Main Menu → Single Player → Story Mode

New:
Main Menu → Play
         ├── Story Mode
         ├── VS Computer
         │   └── [Character Select] → [Opponent Select] → [Difficulty] → Battle
         └── Practice
```

---

## Multiplayer System Deprecation

### 7.1 Components to Deprecate/Archive

The following multiplayer components can be deprecated for single-player mode:

| Component                            | Action                 |
| ------------------------------------ | ---------------------- |
| `multiplayer/session_manager.py`     | Archive (not needed)   |
| `multiplayer/lobby_manager.py`       | Archive (not needed)   |
| `multiplayer/network_transport.py`   | Archive (not needed)   |
| `multiplayer/state_synchronizer.py`  | Repurpose for AI state |
| `multiplayer/multiplayer_manager.py` | Archive (not needed)   |

### 7.2 Recommended Approach

1. **Create feature flag**: `ENABLE_MULTIPLAYER = False`
2. **Conditional imports**: Only load multiplayer when enabled
3. **Keep code intact**: For potential future online vs. AI mode

```python
# In game initialization
if settings.ENABLE_MULTIPLAYER:
    from kaiju_guardians.multiplayer import MultiplayerManager
else:
    from kaiju_guardians.ai import AIManager
```

---

## New Systems Required

### 8.1 AI Manager

Central coordinator for AI systems:

```python
class AIManager:
    """Manages all AI opponents in the game."""

    def __init__(self):
        self.ai_controllers: Dict[str, AICharacterController] = {}
        self.difficulty_manager = DifficultyManager()

    def spawn_opponent(self, character_type: CharacterType,
                       difficulty: DifficultyLevel) -> AICharacterController:
        """Create and register AI opponent."""
        pass

    def update(self, delta_time: float) -> None:
        """Update all AI controllers."""
        for controller in self.ai_controllers.values():
            controller.think(delta_time)
```

### 8.2 Match System

New match management for VS Computer mode:

```python
class MatchManager:
    """Manages single-player matches against AI."""

    def start_match(self, config: MatchConfig) -> Match:
        pass

    def end_match(self) -> MatchResult:
        pass

    def get_statistics(self) -> MatchStatistics:
        pass
```

### 8.3 AI Difficulty Scaling

```python
@dataclass
class DifficultyProfile:
    reaction_time: float      # Seconds before AI reacts
    accuracy: float           # Hit chance modifier (0.0 - 1.0)
    aggression: float         # How often AI attacks vs defends
    prediction: bool          # Whether AI predicts player moves
    combo_complexity: int     # Maximum combo length AI uses
    rubber_banding: bool      # Dynamic difficulty adjustment
```

---

## Testing Strategy

### 9.1 Unit Tests

| Test Area           | Coverage                          |
| ------------------- | --------------------------------- |
| AI Controller       | Input generation, decision making |
| Behavior Trees      | Node execution, tree traversal    |
| Difficulty Profiles | Parameter validation              |
| Combat Integration  | AI in combat scenarios            |

### 9.2 Integration Tests

| Test Scenario          | Description                         |
| ---------------------- | ----------------------------------- |
| Full Match             | Complete match from start to finish |
| AI vs AI               | Two AI opponents (balance testing)  |
| All Difficulties       | Test each difficulty level          |
| Character Combinations | All player vs AI character pairings |

### 9.3 Playtest Metrics

- **Win Rate**: Should be ~50% on Normal difficulty
- **Match Duration**: 3-5 minutes for 1v1
- **Player Engagement**: AI should feel challenging but fair
- **AI Variety**: AI shouldn't repeat same patterns

---

## Implementation Phases

### Phase 1: Foundation (2-3 weeks)

- [ ] Create AI package structure
- [ ] Implement `IAIController` interface
- [ ] Create `AICharacterController` base class
- [ ] Basic behavior tree framework
- [ ] Simple decision-making (random actions)

### Phase 2: Core AI (3-4 weeks)

- [ ] Implement behavior trees for each character
- [ ] Combat strategy implementation
- [ ] Movement and pathfinding
- [ ] Ability usage logic
- [ ] Difficulty profiles (Easy, Normal, Hard)

### Phase 3: Game Mode (2-3 weeks)

- [ ] VS Computer game mode
- [ ] Character selection screen
- [ ] Opponent selection
- [ ] Match flow (start, play, end)
- [ ] Results screen

### Phase 4: UI/UX (1-2 weeks)

- [ ] AI indicator overlays
- [ ] Difficulty selector
- [ ] Match statistics display
- [ ] Menu integration

### Phase 5: Polish & Balance (2-3 weeks)

- [ ] AI behavior tuning
- [ ] Difficulty balancing
- [ ] Playtesting and iteration
- [ ] Performance optimization
- [ ] Bug fixes

### Phase 6: Testing & Documentation (1-2 weeks)

- [ ] Comprehensive testing
- [ ] Documentation updates
- [ ] API documentation for AI system

---

## Estimated Effort

| Phase               | Duration  | Developer Effort |
| ------------------- | --------- | ---------------- |
| Phase 1: Foundation | 2-3 weeks | 1 developer      |
| Phase 2: Core AI    | 3-4 weeks | 1-2 developers   |
| Phase 3: Game Mode  | 2-3 weeks | 1 developer      |
| Phase 4: UI/UX      | 1-2 weeks | 1 developer      |
| Phase 5: Polish     | 2-3 weeks | 1-2 developers   |
| Phase 6: Testing    | 1-2 weeks | 1 developer      |

**Total Estimated Time**: 11-17 weeks (single developer)
**Reduced with 2 developers**: 8-12 weeks

---

## Dependencies

### External Libraries (Optional Additions)

| Library    | Purpose                      |
| ---------- | ---------------------------- |
| `py-trees` | Behavior tree implementation |
| `networkx` | Pathfinding graphs           |
| `numpy`    | AI calculations              |

### Internal Dependencies

- Existing `combat/` system
- Existing `characters/` system
- Existing `gameplay/` framework
- Event system for AI events

---

## Risks and Mitigations

| Risk                   | Impact | Mitigation                                |
| ---------------------- | ------ | ----------------------------------------- |
| AI too predictable     | High   | Multiple behavior profiles, randomization |
| AI too difficult/easy  | High   | Extensive playtesting, dynamic difficulty |
| Performance issues     | Medium | Profile AI, optimize decision cycles      |
| Integration complexity | Medium | Incremental implementation, feature flags |
| Scope creep            | Medium | Strict phase definitions, MVP focus       |

---

## Success Criteria

1. **AI Competence**: AI provides meaningful challenge at all difficulty levels
2. **Performance**: AI updates complete within 2ms per frame
3. **Variety**: No repetitive AI patterns during normal play
4. **Balance**: 40-60% win rate for players on Normal difficulty
5. **Polish**: Smooth integration with existing systems

---

## References

- [Combat System Architecture](../systems/combat/api_reference.md)
- [Character Controller API](technical/character_system/api_specification.md)
- [Game Design Document](../../assets/00%20Kaiju%20Guardians%20Earths%20Protectors%20–%20Game%20Design%20Document.md)
- [Multiplayer Architecture](../features/multiplayer/architecture.md)

---

_Document Version: 1.0_
_Created: December 21, 2025_
_Author: Kaiju Guardians Development Team_

<!--
Sync Impact Report
Version change: N/A → 1.0.0
Modified principles: New foundation (established v1.0.0)
Added sections: Non-Negotiable Engineering Constraints; Workflow & Quality Gates
Removed sections: None
Templates requiring updates:
	✅ .specify/templates/plan-template.md
	✅ .specify/templates/spec-template.md
	✅ .specify/templates/tasks-template.md
Follow-up TODOs: None
-->

# Kaiju Guardians Constitution

## Core Principles

### I. Cooperative Experience Integrity (NON-NEGOTIABLE)

- Every feature, spec, and plan MUST document how drop-in/out cooperative play functions for one to three players, including character role coverage and fail-safe solo fallbacks.
- Implementation MUST provide automated or manual acceptance tests that exercise cooperative flows (e.g., paired fixtures or QA checklist items) before a feature is considered complete.
- Changes that reduce cooperative parity require explicit sign-off from narrative, gameplay, and QA leads with a mitigation timeline captured in project docs.

### II. Deterministic Systems & QA Baselines

- Game systems MUST expose deterministic seeds or configuration toggles so unit, integration, performance, and telemetry tests can be repeated with identical results.
- New or modified features MUST land baseline data under `tests/` or `reports/` (e.g., performance snapshots, telemetry JSON) that the CI suite validates against drift.
- Any non-deterministic behavior MUST include instrumentation that records variance, plus guidance in the spec on how to interpret the results during reviews.

### III. Architecture Integration Contracts

- All code contributions MUST register services through the dependency injection container and publish/consume events via the core event dispatcher unless a documented exemption is approved.
- Contributors MUST document service lifetimes, threading expectations, and event payload contracts inside the related spec or module README before merge.
- Contract or API changes MUST ship with regression coverage (unit + integration) and update shared fixtures to keep downstream teams unblocked.

### IV. Performance & Accessibility Budget

- Features MUST preserve the 60 FPS frame target with ≤ 16.7 ms average frame time and ≤ 18 ms P95 in performance fixtures unless a signed waiver is attached to the plan.
- Input handling MUST remain ≤ 200 ms P95 end-to-end latency and comply with accessibility requirements (rebindable controls, color-safe UI cues) documented in `docs/`.
- Each spec MUST identify instrumentation hooks (logging, metrics, capture scripts) and tests MUST assert budget adherence or capture the variance and remediation plan.

### V. Documentation & Traceability Discipline

- Specs, plans, tasks, and relevant technical docs MUST be updated in the same change set that modifies code, ensuring every decision has a traceable reference.
- Feature work MUST cite the governing roadmap section or ticket and link to updated telemetry/performance reports inside the plan and follow-up docs.
- All approvals MUST confirm that documentation, changelog entries, and QA records reflect the shipped behavior before a release is tagged.

## Non-Negotiable Engineering Constraints

- Primary language is Python 3.10+ with pygame and the existing DI/event architecture; alternate runtimes require architecture lead approval recorded in the plan.
- Tests MUST execute via `pytest` with the standardized `tests/<type>/<priority>/<component>` hierarchy; new suites MUST keep this layout.
- Telemetry artifacts MUST live under `reports/` with dated directories and be referenced in specs and plans for traceability.
- Configuration MUST be loaded through the configuration provider and validated against existing schemas before runtime use.

## Workflow & Quality Gates

1. `/speckit.spec` defines user stories that map to independent cooperative scenarios and lists deterministic seeds and performance expectations.
2. `/speckit.plan` captures architecture integration points (DI registrations, event contracts), cooperative acceptance gates, and instrumentation tasks prior to implementation.
3. `/speckit.tasks` organizes work by user story, including baseline data capture, documentation updates, and cooperative QA checkpoints.
4. Reviews MUST verify principles, constraints, and documentation alignment before merge; blockers MUST be tracked with remediation owners and dates.
5. Releases MUST rerun the full test matrix (`make test`, `Run Tests`, `Validate Structure`, `Run Game`) and attach updated reports referenced by the roadmap.

## Governance

- This constitution supersedes conflicting process guidance. Amendments require consensus from Core Platform, Gameplay, QA Automation, and Production leads, plus documentation of the rationale in the roadmap.
- Semantic versioning governs constitution updates: MAJOR for incompatible process shifts, MINOR for new principles or sections, PATCH for clarifications.
- Ratification and amendments MUST be recorded with ISO dates. The `plan`, `spec`, and `tasks` templates MUST be reviewed for alignment each time the constitution changes.
- Compliance checks occur during code review and at release readiness reviews; unresolved violations block merges and release tagging.

**Version**: 1.1.0 | **Ratified**: 2026-09-14 | **Last Amended**: 2026-09-14

---

## Appendix: Merged SpecKit Constitution

The following section preserves the full SpecKit constitution content from [.speckit/constitution.md](../../../.speckit/constitution.md) for canonical governance reference and downstream requirements traceability.

# SpecKit Constitution: Kaiju Guardians - Earth's Protectors

> **Project Constitution**: Defines the standards, specifications, and architectural principles for Kaiju Guardians
> **Version**: 1.1.0
> **Last Updated**: 2025-12-25
> **Status**: Active

---

## 📋 Table of Contents

1. [Project Identity](#project-identity)
2. [Architectural Principles](#architectural-principles)
3. [Code Standards](#code-standards)
4. [Testing Requirements](#testing-requirements)
5. [Documentation Standards](#documentation-standards)
6. [Asset Specifications](#asset-specifications)
7. [Performance Requirements](#performance-requirements)
8. [Quality Gates](#quality-gates)
9. [Development Workflow](#development-workflow)
10. [Design Patterns](#design-patterns)
11. [User Account System](#user-account-system)
12. [Role-Based Access Control](#role-based-access-control)
13. [Achievement System](#achievement-system)
14. [Developer & Admin Tools](#developer--admin-tools)
15. [Testing & Sandbox Requirements](#testing--sandbox-requirements)

---

## 🎮 Project Identity

### Core Definition

**Project Name**: Kaiju Guardians: Earth's Protectors
**Type**: Family-friendly cooperative action-adventure game
**Target Platform**: Desktop (Windows, macOS, Linux), Web Browser (future)
**Engine**: Python 3.10+ with Pygame CE
**Target Audience**: Primary (Ages 8-12), Secondary (Ages 13-15)
**Genre**: 2.5D Cooperative Action-Adventure with Puzzle Elements

### Mission Statement

Create an accessible, family-friendly cooperative gaming experience that reimagines iconic kaiju as Earth's heroic protectors, emphasizing teamwork, environmental awareness, and positive values through engaging puzzle-solving and combat mechanics.

### Core Values

1. **Family-Friendly**: All content suitable for ages 8+
2. **Accessibility First**: Inclusive design for diverse abilities
3. **Quality Over Speed**: Maintainable, well-tested code
4. **Cooperative Spirit**: Encouraging teamwork and collaboration
5. **Environmental Awareness**: Positive themes of planet protection

---

## 🏗️ Architectural Principles

### 1. Modular System Design

**Principle**: Every game system shall be self-contained and loosely coupled.

**Requirements**:

- Each system must operate independently with well-defined interfaces
- Dependencies must be explicitly declared and minimized
- Systems communicate through event-driven patterns
- No circular dependencies between modules

**Structure**:

```
src/kaiju_guardians/
├── core/              # Core engine systems (game loop, state management)
├── characters/        # Character system (stats, abilities, progression)
├── gameplay/          # Gameplay mechanics (puzzles, combat, zones)
├── ui/                # User interface (menus, HUD, screens)
├── rendering/         # Graphics rendering (sprites, animations, effects)
├── audio/             # Audio system (music, SFX, voice)
├── multiplayer/       # Networking and co-op functionality
├── save_system/       # Save/load and persistence
├── performance/       # Performance monitoring and optimization
└── qa/                # Quality assurance utilities
```

### 2. Data-Driven Configuration

**Principle**: Game content shall be defined in configuration files, not hardcoded.

**Requirements**:

- All character stats, abilities, and progressions in YAML/JSON
- Zone layouts, enemy placements, and puzzle configurations in data files
- UI layouts and text in localization-ready formats
- Asset paths and loading specifications in manifests

**Configuration Locations**:

- `config/characters/` - Character definitions
- `config/zones/` - Zone specifications
- `config/gameplay/` - Gameplay mechanics tuning
- `config/ui/` - UI layouts and themes
- `assets/data/` - Game data and localization

### 3. Event-Driven Communication

**Principle**: Systems communicate through events, not direct coupling.

**Requirements**:

- Implement centralized event bus/manager
- All inter-system communication via events
- Type-safe event definitions
- Event logging for debugging

**Event Categories**:

- **Input Events**: Player actions, controller input
- **Gameplay Events**: Damage dealt, puzzles solved, objectives completed
- **System Events**: State changes, loading progress, errors
- **UI Events**: Menu navigation, button clicks, dialogs

### 4. Test-Driven Architecture

**Principle**: All systems must be designed for testability.

**Requirements**:

- Dependency injection for all system dependencies
- Mock-friendly interfaces
- Deterministic behavior (no hidden randomness)
- Isolated test environments

---

## 💻 Code Standards

### Python Version

**Required**: Python 3.10 or higher
**Rationale**: Modern type hints, match statements, improved error messages

### Code Formatting

**Tool**: Black (v25.0.0+)
**Configuration**:

```toml
[tool.black]
line-length = 88
target-version = ['py310', 'py311', 'py312', 'py313']
```

**Enforcement**: Pre-commit hook + CI/CD pipeline

### Import Organization

**Tool**: isort (v6.0.0+)
**Configuration**:

```toml
[tool.isort]
profile = "black"
multi_line_output = 3
line_length = 88
known_first_party = ["kaiju_guardians"]
```

**Import Order**:

1. Standard library
2. Third-party packages
3. Local application/library

### Type Hints

**Requirement**: MANDATORY for all function signatures and class attributes

**Standards**:

```python
from typing import Protocol, TypeVar, Generic, Optional, Union
from collections.abc import Sequence, Mapping

def calculate_damage(
    base_damage: float,
    multiplier: float = 1.0,
    target_defense: Optional[float] = None
) -> float:
    """Calculate final damage after modifiers.

    Args:
        base_damage: Base damage value before modifiers
        multiplier: Damage multiplier (default: 1.0)
        target_defense: Target's defense stat (optional)

    Returns:
        Final calculated damage value
    """
    pass
```

**Type Checking**:

- Tool: mypy (v1.17.0+)
- Strictness: High (disallow_untyped_defs = true)
- CI enforcement

### Naming Conventions

**Classes**: PascalCase

```python
class CharacterController:
    pass
```

**Functions/Methods**: snake_case

```python
def update_character_position(delta_time: float) -> None:
    pass
```

**Constants**: UPPER_SNAKE_CASE

```python
MAX_HEALTH = 100
DEFAULT_SPEED = 5.0
```

**Private Members**: Prefix with underscore

```python
class GameState:
    def __init__(self) -> None:
        self._internal_counter: int = 0
```

**Protected Members**: Single underscore (for inheritance)

```python
class BaseCharacter:
    def __init__(self) -> None:
        self._health: float = 100.0
```

### Docstring Standards

**Format**: Google Style
**Requirement**: ALL public APIs must have docstrings

**Template**:

```python
def process_puzzle_solution(
    puzzle_id: str,
    player_solution: list[int],
    time_taken: float
) -> tuple[bool, int]:
    """Process and validate a puzzle solution attempt.

    This function validates the player's puzzle solution against the
    expected answer, calculates score based on time taken, and updates
    the player's progress.

    Args:
        puzzle_id: Unique identifier for the puzzle instance
        player_solution: List of player inputs representing the solution
        time_taken: Time in seconds taken to solve the puzzle

    Returns:
        A tuple containing:
            - Boolean indicating if solution was correct
            - Integer score earned (0 if incorrect)

    Raises:
        ValueError: If puzzle_id is invalid or not found
        TypeError: If player_solution contains invalid types

    Example:
        >>> success, score = process_puzzle_solution(
        ...     "crystal_01",
        ...     [1, 3, 2, 4],
        ...     45.5
        ... )
        >>> print(f"Success: {success}, Score: {score}")
        Success: True, Score: 850
    """
    pass
```

### Error Handling

**Principle**: Explicit is better than implicit. Fail fast and clearly.

**Standards**:

```python
# Custom exceptions for domain errors
class GameError(Exception):
    """Base exception for all game-related errors."""
    pass

class CharacterError(GameError):
    """Errors related to character operations."""
    pass

class PuzzleError(GameError):
    """Errors related to puzzle mechanics."""
    pass

# Proper error handling with context
def load_character(character_id: str) -> Character:
    """Load a character by ID."""
    try:
        return character_registry.get(character_id)
    except KeyError as e:
        raise CharacterError(
            f"Character '{character_id}' not found in registry"
        ) from e
```

**Requirements**:

- Never use bare `except:` clauses
- Always chain exceptions with `from e`
- Log errors before re-raising
- Provide actionable error messages

---

## 🧪 Testing Requirements

### Test Coverage

**Minimum Coverage**: 90% overall, 95% for core systems
**Tool**: pytest with pytest-cov
**CI Enforcement**: Builds fail below threshold

### Test Organization

```
tests/
├── unit/              # Unit tests (fast, isolated)
│   ├── p0/            # Priority 0: Critical path tests
│   ├── p1/            # Priority 1: Important feature tests
│   └── p2/            # Priority 2: Standard tests
├── integration/       # Integration tests (system interactions)
├── e2e/               # End-to-end tests (full workflows)
└── performance/       # Performance benchmarks
```

### Test Priorities

**P0 (Critical)**: Core game loop, character movement, save/load
**P1 (Important)**: Puzzle mechanics, combat system, multiplayer
**P2 (Standard)**: UI components, audio system, visual effects

### Test Standards

**Unit Test Template**:

```python
import pytest
from kaiju_guardians.characters import Character, CharacterStats

class TestCharacter:
    """Test suite for Character class."""

    @pytest.fixture
    def base_character(self) -> Character:
        """Provide a basic character for testing."""
        stats = CharacterStats(health=100, attack=10, defense=5)
        return Character(name="TestChar", stats=stats)

    def test_character_initialization(self, base_character: Character) -> None:
        """Test that characters initialize with correct values."""
        assert base_character.name == "TestChar"
        assert base_character.stats.health == 100
        assert base_character.is_alive()

    def test_character_takes_damage(self, base_character: Character) -> None:
        """Test damage calculation and health reduction."""
        initial_health = base_character.stats.health
        base_character.take_damage(30)

        assert base_character.stats.health == initial_health - 30
        assert base_character.is_alive()

    @pytest.mark.parametrize("damage,expected_alive", [
        (50, True),
        (100, False),
        (150, False),
    ])
    def test_character_death(
        self,
        base_character: Character,
        damage: float,
        expected_alive: bool
    ) -> None:
        """Test character death at various damage levels."""
        base_character.take_damage(damage)
        assert base_character.is_alive() == expected_alive
```

### Test Naming

**Convention**: `test_<system>_<component>_<scenario>`
**Examples**:

- `test_character_controller_movement_basic`
- `test_puzzle_factory_creation_invalid_type`
- `test_save_system_load_corrupted_file`

### Mock Standards

**Principle**: Mock external dependencies, not your own code.

```python
from unittest.mock import Mock, patch, MagicMock

def test_audio_manager_plays_sound() -> None:
    """Test audio manager sound playback."""
    # Mock pygame mixer
    with patch('pygame.mixer.Sound') as mock_sound:
        mock_sound_instance = Mock()
        mock_sound.return_value = mock_sound_instance

        audio_manager = AudioManager()
        audio_manager.play_sound("test.wav")

        mock_sound.assert_called_once_with("test.wav")
        mock_sound_instance.play.assert_called_once()
```

---

## 📚 Documentation Standards

### Code Documentation

**Requirement**: All public APIs documented with docstrings
**Format**: Google Style with type hints
**Minimum Content**:

- Brief description (one line)
- Detailed explanation (if complex)
- Args/Parameters with types
- Returns with type
- Raises (exceptions)
- Example usage (for complex functions)

### Architecture Documentation

**Location**: `docs/technical/architecture/`
**Required Documents**:

- System architecture overview
- Module dependency diagram
- State management documentation
- Event system specification
- Asset loading pipeline

### Design Documentation

**Location**: `docs/design/`
**Maintained Documents**:

- Game design document (GDD)
- Character specifications
- Zone design documents
- Puzzle mechanics documentation
- Progression system specs

### API Documentation

**Generation**: Auto-generated from docstrings
**Tool**: Sphinx with autodoc
**Format**: HTML + Markdown
**Publishing**: GitHub Pages

### Change Documentation

**Changelog**: `CHANGELOG.md` following Keep a Changelog format
**Version**: Semantic Versioning (SemVer)
**Release Notes**: For each version release

---

## 🎨 Asset Specifications

### Visual Assets

#### Sprites

**Format**: PNG with transparency
**Resolution**: Base 64x64 pixels (scaled 2x-4x for display)
**Color Depth**: 32-bit RGBA
**Naming**: `<category>_<name>_<variant>_<frame>.png`
**Example**: `character_godzilla_idle_01.png`

**Sprite Sheets**:

- Max size: 2048x2048 pixels
- Power-of-two dimensions preferred
- Include JSON metadata for frame definitions

#### Backgrounds

**Format**: PNG or JPEG
**Resolution**: 1920x1080 (native), scalable to 3840x2160
**Layers**: Separate layers for parallax scrolling
**Naming**: `bg_<zone>_<layer>_<variant>.png`

#### UI Elements

**Format**: PNG with transparency
**Resolution**: Vector-based when possible, rasterized at 2x for retina
**Style**: Consistent with game art direction
**States**: Normal, hover, pressed, disabled

### Audio Assets

#### Music

**Format**: OGG Vorbis (primary), MP3 (fallback)
**Sample Rate**: 44.1 kHz
**Bitrate**: 192 kbps minimum
**Channels**: Stereo
**Length**: Seamless loops for background music
**Naming**: `music_<zone>_<mood>.ogg`

#### Sound Effects

**Format**: WAV (source), OGG (runtime)
**Sample Rate**: 44.1 kHz
**Bitrate**: 128 kbps
**Channels**: Mono or Stereo as appropriate
**Length**: < 5 seconds for most SFX
**Naming**: `sfx_<category>_<action>.ogg`

#### Voice Acting

**Format**: OGG Vorbis
**Sample Rate**: 44.1 kHz
**Bitrate**: 128 kbps
**Channels**: Mono
**Processing**: Normalized, noise-reduced
**Naming**: `voice_<character>_<line_id>.ogg`

### Font Assets

**Formats**: TTF, OTF
**Licenses**: Open source or licensed for commercial use
**Sizes**: Multiple sizes pre-rendered or dynamically scaled
**Fallbacks**: Include fallback fonts for special characters

### Configuration Data

**Format**: YAML (preferred) or JSON
**Validation**: JSON Schema definitions
**Comments**: Inline documentation for complex configs
**Versioning**: Include version field in all config files

---

## ⚡ Performance Requirements

### Frame Rate

**Target**: 60 FPS constant
**Minimum**: 30 FPS on minimum spec hardware
**Measurement**: Rolling average over 1 second

**Minimum Spec**:

- CPU: Dual-core 2.0 GHz
- RAM: 4 GB
- GPU: Integrated graphics (Intel HD 4000 equivalent)
- Storage: 2 GB available space

**Recommended Spec**:

- CPU: Quad-core 2.5 GHz
- RAM: 8 GB
- GPU: Dedicated graphics (GTX 660 equivalent)
- Storage: 4 GB available space (SSD preferred)

### Memory Usage

**Maximum RAM**: 512 MB total allocation
**Asset Memory**: 256 MB maximum for loaded assets
**Texture Memory**: 128 MB maximum
**Audio Memory**: 64 MB maximum

**Memory Management**:

- Lazy loading for assets not immediately needed
- Aggressive unloading of unused assets
- Memory pools for frequently allocated objects
- Profiling to detect leaks

### Load Times

**Initial Launch**: < 5 seconds to main menu
**Zone Loading**: < 3 seconds between zones
**Save/Load**: < 2 seconds for save/load operations
**Asset Streaming**: Seamless background loading

### Network Performance

**Latency Tolerance**: Playable up to 150ms ping
**Bandwidth**: < 50 KB/s per player
**Packet Loss**: Graceful degradation up to 5% loss
**Reconnection**: Automatic reconnect within 10 seconds

---

## ✅ Quality Gates

### Pre-Commit Gates

**Automated Checks** (via pre-commit hooks):

- [ ] Black formatting
- [ ] isort import sorting
- [ ] Trailing whitespace removal
- [ ] File size limits (< 1 MB for code files)
- [ ] No merge conflict markers

### Pull Request Gates

**Required Checks**:

- [ ] All unit tests passing
- [ ] Code coverage ≥ 90%
- [ ] Type checking (mypy) passing
- [ ] Linting (pylint) score ≥ 8.5/10
- [ ] No security vulnerabilities (Bandit scan)
- [ ] Documentation updated
- [ ] Changelog entry added (if applicable)

**Manual Review**:

- [ ] Code reviewed by at least one maintainer
- [ ] Architecture review for significant changes
- [ ] Design consistency checked
- [ ] Performance impact assessed

### Release Gates

**Pre-Release Checklist**:

- [ ] All P0 and P1 tests passing
- [ ] Integration tests passing
- [ ] E2E tests passing on all platforms
- [ ] Performance benchmarks within targets
- [ ] No critical or high severity bugs
- [ ] Documentation complete and accurate
- [ ] Release notes prepared
- [ ] Migration guide (if breaking changes)

**Post-Release Verification**:

- [ ] Smoke tests on production build
- [ ] Installation verification on clean systems
- [ ] User acceptance testing completed
- [ ] Rollback plan prepared

---

## 🔄 Development Workflow

### Branch Strategy

**Model**: Git Flow with modifications

**Branches**:

- `main`: Production-ready code, tagged releases
- `develop`: Integration branch for features
- `feature/*`: Individual feature development
- `bugfix/*`: Bug fixes for develop
- `hotfix/*`: Critical fixes for production
- `release/*`: Release preparation

**Naming Convention**:

```
feature/123-add-godzilla-atomic-breath
bugfix/456-fix-puzzle-reset-crash
hotfix/789-critical-save-corruption
release/v0.2.0
```

### Commit Messages

**Format**: Conventional Commits

```
<type>(<scope>): <subject>

[optional body]

[optional footer]
```

**Types**:

- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style (formatting, no logic change)
- `refactor`: Code refactoring
- `perf`: Performance improvements
- `test`: Adding/updating tests
- `chore`: Build process, dependencies, tooling

**Examples**:

```
feat(characters): add Godzilla atomic breath ability

Implement the signature atomic breath attack for Godzilla with
damage scaling, cooldown mechanics, and visual effects.

Closes #123
```

```
fix(puzzles): prevent crash on puzzle reset

The puzzle state wasn't properly cleared when resetting, causing
a null reference exception. Added proper cleanup and validation.

Fixes #456
```

### Code Review Process

**Review Checklist**:

1. Code follows style guide and conventions
2. Tests are comprehensive and passing
3. Documentation is complete and accurate
4. No obvious performance issues
5. Security considerations addressed
6. Error handling is appropriate
7. API changes are backwards compatible (or documented)

**Review Turnaround**: 48 hours maximum for initial review

**Approval Requirements**:

- P2 changes: 1 approval
- P1 changes: 2 approvals
- P0 changes: 2 approvals + architecture review

---

## 🎯 Design Patterns

### Required Patterns

#### 1. Factory Pattern

**Usage**: Creating game objects (characters, enemies, puzzles)

```python
from abc import ABC, abstractmethod
from typing import Protocol

class Character(Protocol):
    """Protocol defining character interface."""
    def update(self, delta_time: float) -> None: ...
    def render(self, screen: Surface) -> None: ...

class CharacterFactory(ABC):
    """Abstract factory for character creation."""

    @abstractmethod
    def create_character(self, character_id: str) -> Character:
        """Create a character instance by ID."""
        pass

class ConfigurableCharacterFactory(CharacterFactory):
    """Factory that creates characters from config files."""

    def __init__(self, config_path: str) -> None:
        self.config = self._load_config(config_path)

    def create_character(self, character_id: str) -> Character:
        """Create character from configuration."""
        if character_id not in self.config:
            raise ValueError(f"Unknown character: {character_id}")

        char_config = self.config[character_id]
        # Implementation details...
```

#### 2. Observer Pattern

**Usage**: Event system, state changes, UI updates

```python
from typing import Protocol, Callable
from collections import defaultdict

class Observer(Protocol):
    """Protocol for observer objects."""
    def update(self, event: Event) -> None: ...

class EventBus:
    """Centralized event bus for game events."""

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)

    def subscribe(self, event_type: str, callback: Callable) -> None:
        """Subscribe to an event type."""
        self._subscribers[event_type].append(callback)

    def publish(self, event: Event) -> None:
        """Publish an event to all subscribers."""
        for callback in self._subscribers[event.type]:
            callback(event)
```

#### 3. State Pattern

**Usage**: Game states, character states, UI screens

```python
from abc import ABC, abstractmethod
from typing import Optional

class GameState(ABC):
    """Abstract base class for game states."""

    def __init__(self, state_machine: 'StateMachine') -> None:
        self.state_machine = state_machine

    @abstractmethod
    def enter(self) -> None:
        """Called when entering this state."""
        pass

    @abstractmethod
    def exit(self) -> None:
        """Called when exiting this state."""
        pass

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update state logic."""
        pass

    @abstractmethod
    def render(self, screen: Surface) -> None:
        """Render state visuals."""
        pass

class StateMachine:
    """Manages state transitions."""

    def __init__(self, initial_state: GameState) -> None:
        self._current_state: Optional[GameState] = None
        self.change_state(initial_state)

    def change_state(self, new_state: GameState) -> None:
        """Transition to a new state."""
        if self._current_state:
            self._current_state.exit()

        self._current_state = new_state
        self._current_state.enter()

    def update(self, delta_time: float) -> None:
        """Update current state."""
        if self._current_state:
            self._current_state.update(delta_time)

    def render(self, screen: Surface) -> None:
        """Render current state."""
        if self._current_state:
            self._current_state.render(screen)
```

#### 4. Component Pattern

**Usage**: Entity-Component-System (ECS) for game objects

```python
from abc import ABC, abstractmethod
from typing import Optional, TypeVar, Type

T = TypeVar('T', bound='Component')

class Component(ABC):
    """Base class for entity components."""

    def __init__(self, entity: 'Entity') -> None:
        self.entity = entity
        self.enabled = True

    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update component logic."""
        pass

class Entity:
    """Entity that can have multiple components."""

    def __init__(self, entity_id: str) -> None:
        self.entity_id = entity_id
        self._components: dict[Type[Component], Component] = {}

    def add_component(self, component: Component) -> None:
        """Add a component to this entity."""
        component_type = type(component)
        self._components[component_type] = component

    def get_component(self, component_type: Type[T]) -> Optional[T]:
        """Get a component by type."""
        return self._components.get(component_type)  # type: ignore

    def update(self, delta_time: float) -> None:
        """Update all components."""
        for component in self._components.values():
            if component.enabled:
                component.update(delta_time)
```

#### 5. Command Pattern

**Usage**: Input handling, undo/redo, action queue

```python
from abc import ABC, abstractmethod
from typing import Deque
from collections import deque

class Command(ABC):
    """Abstract base class for commands."""

    @abstractmethod
    def execute(self) -> None:
        """Execute the command."""
        pass

    @abstractmethod
    def undo(self) -> None:
        """Undo the command."""
        pass

class CommandHistory:
    """Manages command execution and history."""

    def __init__(self, max_history: int = 100) -> None:
        self._history: Deque[Command] = deque(maxlen=max_history)
        self._redo_stack: Deque[Command] = deque()

    def execute(self, command: Command) -> None:
        """Execute a command and add to history."""
        command.execute()
        self._history.append(command)
        self._redo_stack.clear()

    def undo(self) -> bool:
        """Undo the last command."""
        if not self._history:
            return False

        command = self._history.pop()
        command.undo()
        self._redo_stack.append(command)
        return True

    def redo(self) -> bool:
        """Redo the last undone command."""
        if not self._redo_stack:
            return False

        command = self._redo_stack.pop()
        command.execute()
        self._history.append(command)
        return True
```

### Anti-Patterns to Avoid

**Forbidden**:

- **God Objects**: No single class should handle too many responsibilities
- **Spaghetti Code**: No tangled, hard-to-follow control flow
- **Magic Numbers**: No hardcoded values without named constants
- **Premature Optimization**: Profile before optimizing
- **Copy-Paste Programming**: Extract common code into functions/classes
- **Global State**: Minimize global variables, use dependency injection

---

## 🔐 Security Considerations

### Input Validation

**Principle**: Never trust user input

**Requirements**:

- Validate all player inputs (movement, actions, chat)
- Sanitize file paths for save/load operations
- Validate configuration file contents
- Bounds check all array/list accesses

### Save File Security

**Standards**:

- Use JSON Schema validation for save files
- Checksum/hash verification to detect tampering
- Graceful handling of corrupted saves
- Backup saves before overwriting

### Network Security

**Requirements** (for multiplayer):

- TLS/SSL for all network communication
- Authentication and authorization
- Rate limiting to prevent DoS
- Input validation on server side
- Anti-cheat measures for competitive modes

---

## 👤 User Account System

### System Overview

This section defines requirements for user database, role-based access (Player, Admin, Developer), achievement and level tracking, developer-only access paths, admin testing controls, and scalable architecture across three implementation levels (Basic → Intermediate → Advanced).

### System Roles

| Role          | Description                              | Permissions                                         |
| ------------- | ---------------------------------------- | --------------------------------------------------- |
| **Player**    | Standard user                            | Play game, view achievements, progress levels       |
| **Admin**     | Elevated user for testing and management | Manage users, assign roles, toggle restrictions     |
| **Developer** | Permanent system-level role              | Full access to all features, debug tools, overrides |

### User Accounts

#### Basic Level

- Users can create an account by entering a username
- No authentication or password required
- User data stored in a simple JSON file
- If username exists, load existing profile

#### Intermediate Level

- User database split into multiple JSON files (e.g., `users.json`, `roles.json`)
- Track:
  - Username
  - Level
  - Achievements
  - Roles
  - Last login timestamp
- UI screen for account creation and loading

#### Advanced Level

- Add:
  - Profile creation date
  - Achievement timestamps
  - Session statistics
  - Schema versioning for migrations
- Optional guest mode
- Optional PIN (non-secure, for household use)

---

## 🔑 Role-Based Access Control

### Player Role

**Default role for all new accounts**

**Permissions**:

- Play the game
- View achievements
- Progress levels

### Admin Role

#### Basic Level

- Hard-coded admin account
- Can toggle its own restrictions for testing

#### Intermediate Level

- Admin role stored in database
- Admin can:
  - View all users
  - Assign/remove roles (except developer)
  - Toggle feature restrictions

#### Advanced Level

- Admin can:
  - Manage global feature flags
  - Run audit logs
  - Simulate restricted roles
  - Access an in-game admin panel

### Developer Role

#### Basic Level

- Hard-coded developer account
- Always has full access

#### Intermediate Level

- Developer role stored in database but cannot be removed
- Developer can:
  - Access debug menus
  - Override admin restrictions
  - View/edit raw database

#### Advanced Level

- Developer access is permanent and non-removable
- Developer can:
  - Open a hidden console (e.g., F12)
  - Run debug commands
  - Toggle test modes (god mode, skip levels, unlock all)
  - Override all restrictions and feature flags
  - Access debug overlays (FPS, collisions, event logs)

---

## 🗄️ User Database Requirements

### Basic Level

Single JSON file storing:

- Username
- Level
- Achievements

### Intermediate Level

Modular JSON structure:

- `users.json`
- `roles.json`

Store:

- Roles list
- Last login
- Achievement list

### Advanced Level

Modular JSON structure:

- `users`
- `roles`
- `achievements`
- `user_roles` (join table)

Support:

- Timestamps
- Metadata
- Versioning
- Migration paths

---

## 🏆 Achievement System

### Basic Level

- Achievements stored as strings in user profile

### Intermediate Level

- Achievements stored with:
  - ID
  - Description
  - Unlock conditions

### Advanced Level

- Achievements stored in database with:
  - Timestamp
  - Metadata (e.g., score at unlock)
  - Category (progression, skill, hidden)

---

## 🖥️ UI Requirements for User System

### Basic Level

Simple text-based menu for:

- Create account
- Load account
- Play game

### Intermediate Level

Role-based menu visibility:

- Player menu
- Admin menu
- Developer menu

### Advanced Level

- Developer console (toggle key)
- Debug overlays
- Admin management panel
- Guest mode selection screen

---

## 🛠️ Developer & Admin Tools

### Developer Tools

#### Basic Level

- Developer account bypasses all restrictions

#### Intermediate Level

Developer menu includes:

- Database viewer
- Achievement unlocker
- Level editor
- Test mode toggles

#### Advanced Level

Hidden console with commands:

```
/setlevel <user> <level>
/unlockall <user>
/forcerole <user> <role>
/dumpdb
/godmode on
```

Debug overlays:

- FPS
- Collision boxes
- Event logs

### Admin Tools

#### Basic Level

- Admin can toggle its own restrictions

#### Intermediate Level

Admin can:

- Assign/remove roles
- Restrict features
- View user list

#### Advanced Level

Admin can:

- Enable/disable global features
- Run audit logs
- Simulate restricted roles
- Manage user accounts via UI

---

## 🧪 Testing & Sandbox Requirements

### Intermediate Level

- Developer can create temporary test users

### Advanced Level

Sandbox mode:

- Temporary user data
- Resettable environment
- No impact on real database

---

## 📋 Non-Functional Requirements (User System)

### Performance

- Must run smoothly on standard hardware
- Developer overlays must not significantly degrade performance

### Maintainability

- Code must be modular and documented
- Database schema must support future migrations

### Scalability

- System must support:
  - Additional roles
  - Additional achievements
  - Additional game modes

### Governance

- All role changes must be traceable (Advanced level)
- Developer role must remain immutable

---

## 🔮 Future Extensions (User System)

- Cloud sync for user profiles
- Online leaderboards
- Multi-user local profiles
- Plugin system for achievements or levels

---

## 📊 Metrics and Monitoring

### Development Metrics

**Tracked Metrics**:

- Code coverage percentage
- Build success rate
- Average PR review time
- Bug density (bugs per 1000 LOC)
- Technical debt ratio

### Performance Metrics

**Runtime Monitoring**:

- Frame rate (FPS) distribution
- Memory usage over time
- Asset loading times
- Network latency (multiplayer)
- Crash rate and error frequency

### Quality Metrics

**Quality Indicators**:

- Test pass rate
- Cyclomatic complexity
- Code duplication percentage
- Documentation coverage
- Security vulnerability count

---

## 📝 Amendments

### Amendment Process

This constitution can be amended through:

1. **Proposal**: Any team member can propose amendments
2. **Discussion**: Minimum 1 week discussion period
3. **Review**: Architecture team reviews for consistency
4. **Approval**: Majority approval from core team
5. **Documentation**: Update this document with version bump
6. **Communication**: Announce changes to all contributors

### Version History

| Version | Date       | Changes                                                                                                        | Author           |
| ------- | ---------- | -------------------------------------------------------------------------------------------------------------- | ---------------- |
| 1.0.0   | 2025-10-22 | Initial constitution                                                                                           | Development Team |
| 1.1.0   | 2026-09-14 | Merged governance and SpecKit constitution content                                                             | Kaiju Guardians Development Team |

---

## 🎓 Resources

### Learning Resources

**Python Best Practices**:

- [PEP 8](https://pep8.org/) - Style Guide for Python Code
- [Google Python Style Guide](https://google.github.io/styleguide/pyguide.html)
- [Effective Python](https://effectivepython.com/) - Best practices book

**Game Development**:

- [Pygame Documentation](https://www.pygame.org/docs/)
- [Game Programming Patterns](https://gameprogrammingpatterns.com/)
- [Red Blob Games](https://www.redblobgames.com/) - Interactive tutorials

**Testing**:

- [Pytest Documentation](https://docs.pytest.org/)
- [Test Driven Development](https://testdriven.io/)

### Tools

**Development**:

- Black - Code formatting
- isort - Import sorting
- mypy - Static type checking
- pylint - Code linting
- pytest - Testing framework

**Documentation**:

- Sphinx - Documentation generation
- MkDocs - Documentation site
- PlantUML - Diagrams

**Performance**:

- cProfile - Python profiler
- memory_profiler - Memory usage
- py-spy - Sampling profiler

---

## ✅ Compliance Checklist

Use this checklist for each major contribution:

### Code Quality

- [ ] Code follows Black formatting
- [ ] Imports organized with isort
- [ ] Type hints on all function signatures
- [ ] Docstrings on all public APIs
- [ ] No pylint errors (score ≥ 8.5)
- [ ] No mypy type errors

### Testing

- [ ] Unit tests written for new code
- [ ] Test coverage ≥ 90%
- [ ] Integration tests for system interactions
- [ ] Edge cases covered
- [ ] Performance tests for critical paths

### Documentation

- [ ] Code comments for complex logic
- [ ] API documentation updated
- [ ] Architecture docs updated (if applicable)
- [ ] CHANGELOG.md entry added
- [ ] README updated (if needed)

### Performance

- [ ] No obvious performance regressions
- [ ] Memory usage profiled
- [ ] Frame rate maintained ≥ 60 FPS
- [ ] Load times within targets

### Security

- [ ] Input validation implemented
- [ ] No security vulnerabilities (Bandit scan)
- [ ] Sensitive data handled properly
- [ ] Error messages don't leak information

---

## 🎯 Conclusion

This constitution serves as the foundational document for all development on **Kaiju Guardians: Earth's Protectors**. By adhering to these standards and principles, we ensure:

- **Quality**: Maintainable, well-tested, professional code
- **Consistency**: Unified approach across all systems
- **Scalability**: Architecture that grows with the project
- **Accessibility**: Code that new contributors can understand
- **Reliability**: Systems that work correctly and performantly

All contributors are expected to familiarize themselves with this document and follow its guidelines. When in doubt, refer back to the core principles: **modularity, testability, clarity, and quality**.

**Together, we build Earth's protectors! 🦖🦍🔥**

---

_Document Version: 1.1.0_
_Last Updated: 2025-12-25_
_Status: Active_
_Maintained by: Kaiju Guardians Development Team_

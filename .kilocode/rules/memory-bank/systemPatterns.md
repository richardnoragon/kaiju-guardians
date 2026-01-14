# System Patterns & Conventions

## Code Style Guidelines

### Python Code Style
- **Formatter**: Black with line length 100
- **Linter**: Ruff for fast linting
- **Type Hints**: Full type annotations required
- **Imports**: Sorted alphabetically (isort)

### Naming Conventions
- **Python Files**: `snake_case.py`
- **Classes**: `PascalCase`
- **Functions/Variables**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private Members**: `_leading_underscore`

### Documentation Standards
- **Docstrings**: Google-style for all public APIs
- **Module Docs**: Required for all modules
- **Type Hints**: Required for function signatures
- **Examples**: Include usage examples in docstrings

---

## Architecture Patterns

### Event-Driven Architecture
```python
# Define events using dataclasses
@dataclass
class CharacterDamagedEvent(IEvent):
    character_id: str
    damage: int
    source: str

# Create handlers extending EventHandlerBase
class CombatEventHandler(EventHandlerBase):
    def handle_event(self, event: IEvent) -> None:
        if isinstance(event, CharacterDamagedEvent):
            # Handle event
            pass
```

### Dependency Injection
```python
# Define interfaces
class ICharacterFactory(Protocol):
    def create_character(self, character_type: str) -> ICharacter:
        ...

# Implement and register
container.register(ICharacterFactory, CharacterFactory)
```

### Factory Pattern
```python
class CharacterFactory:
    def create(self, character_id: str) -> Character:
        # Creation logic
        pass
```

---

## Project Structure Patterns

### Source Code Organization
```
src/kaiju_guardians/
├── domain/          # Domain models and interfaces
├── core/            # Core game systems
├── applications/    # Use cases and services
├── interfaces/      # External system interfaces
└── utils/           # Utility functions
```

### Test Organization
```
tests/
├── unit/            # Unit tests
├── integration/     # Integration tests
├── fixtures/        # Test data and fixtures
└── conftest.py      # Pytest configuration
```

---

## Git Workflow

### Branch Naming
- `feature/` - New features
- `bugfix/` - Bug fixes
- `hotfix/` - Emergency fixes
- `release/` - Release preparation

### Commit Messages
- `feat:` - New features
- `fix:` - Bug fixes
- `docs:` - Documentation
- `refactor:` - Code restructuring
- `test:` - Test additions
- `chore:` - Maintenance

### Pull Requests
- Require at least 1 review
- All CI checks must pass
- Include updated documentation
- Link related issues

---

## Testing Standards

### Test Coverage
- Minimum 80% for new code
- Critical paths: 100%
- Integration tests for system boundaries

### Test Structure
```python
class TestFeatureName:
    def test_should_do_something(self):
        # Arrange
        # Act
        # Assert
```

### Mocking Strategy
- Use `unittest.mock` for external dependencies
- Mock at interface level
- Avoid over-mocking

---

## Error Handling

### Exception Hierarchy
```python
class KaijuGuardiansError(Exception):
    """Base exception for all game errors."""

class GameStateError(KaijuGuardiansError):
    """Raised when game state is invalid."""

class ConfigurationError(KaijuGuardiansError):
    """Raised when configuration is invalid."""
```

### Error Handling Pattern
```python
try:
    result = operation()
except SpecificError as e:
    logger.error(f"Operation failed: {e}")
    raise GameStateError("Message") from e
```

---

## Logging Standards

### Log Levels
- `DEBUG`: Detailed debugging information
- `INFO`: General operational info
- `WARNING`: Unexpected but non-critical issues
- `ERROR`: Failures that need attention
- `CRITICAL`: Severe errors causing shutdown

### Log Format
```python
logger.info(
    "Character created",
    extra={"character_id": char_id, "character_type": char_type}
)
```

---

## Performance Guidelines

### Latency Targets
- Event dispatch: < 10μs
- Queue operations: < 1μs
- Frame updates: < 16ms (60 FPS)

### Memory Targets
- Event queue (10k events): < 100MB
- Memory leak detection: < 10MB

### Async Guidelines
- Use async for I/O operations
- Keep handlers lightweight (< 1ms)
- Avoid blocking in event handlers

---

## Configuration Management

### Environment Variables
- `KAIJU_ENV`: Environment (development/staging/production)
- `KAIJU_DEBUG`: Enable debug mode
- `KAIJU_LOG_LEVEL`: Logging level

### Configuration Files
- `config/default.toml`: Default settings
- `config/development.toml`: Development overrides
- `config/production.toml`: Production settings

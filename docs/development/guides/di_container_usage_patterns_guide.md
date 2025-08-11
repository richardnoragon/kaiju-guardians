# 🏗️ DIContainer Usage Patterns and Best Practices Guide
## Kaiju Guardians: Earth's Protectors - Dependency Injection Best Practices

> **Document Version**: 1.0  
> **Creation Date**: 2025-08-11  
> **Status**: Complete Implementation Guide  
> **Audience**: Game Developers, System Architects

---

## 📋 Table of Contents

1. [Quick Start Guide](#-quick-start-guide)
2. [Core Usage Patterns](#-core-usage-patterns)
3. [Advanced Patterns](#-advanced-patterns)
4. [Game System Integration](#-game-system-integration)
5. [Performance Best Practices](#-performance-best-practices)
6. [Common Pitfalls and Solutions](#-common-pitfalls-and-solutions)
7. [Testing Patterns](#-testing-patterns)
8. [Migration Guide](#-migration-guide)

---

## 🚀 Quick Start Guide

### Basic Setup

```python
from kaiju_guardians.core.di_container import DIContainer, ContainerFactory
from kaiju_guardians.core.di_container.decorators import injectable, singleton

# Create a container
container = DIContainer()

# Register services
container.register_singleton(IGameState, GameState)
container.register_transient(IPuzzle, GravityCollapsePuzzle)
container.register(IKaijuFactory, KaijuFactory)

# Resolve services
game_state = container.resolve(IGameState)
kaiju_factory = container.resolve(IKaijuFactory)
```

### Decorator-Based Registration

```python
@singleton
@injectable
class GameStateManager:
    def __init__(self, config: IConfiguration, event_dispatcher: IEventDispatcher):
        self.config = config
        self.event_dispatcher = event_dispatcher

# Auto-registration with container scanning
container.scan_and_register("kaiju_guardians.core")
```

---

## 🎯 Core Usage Patterns

### 1. Service Registration Patterns

#### Simple Registration
```python
# Interface-based registration (recommended)
container.register(ICharacterFactory, CharacterFactory)

# Type-based registration
container.register(CharacterFactory)

# Named registration for multiple implementations
container.register(IPuzzle, GravityCollapsePuzzle, name="gravity_collapse")
container.register(IPuzzle, TemporalDistortionPuzzle, name="temporal_distortion")
```

#### Lifetime Management
```python
# Singleton - single instance across application
container.register_singleton(IGameState, GameState)

# Transient - new instance every time
container.register_transient(IPuzzleElement, PuzzleElement)

# Scoped - single instance per scope
container.register_scoped(IPlayerSession, PlayerSession)
```

#### Factory Registration
```python
# Factory method registration
container.register_factory(
    IKaiju,
    lambda container: KaijuFactory(container.resolve(IAbilitySystem)).create_godzilla()
)

# Conditional factory
container.register_factory(
    IRenderer,
    lambda container: (
        OpenGLRenderer() if container.resolve(IConfiguration).get("graphics.use_opengl")
        else SoftwareRenderer()
    )
)
```

### 2. Service Resolution Patterns

#### Basic Resolution
```python
# Type-based resolution
character_factory = container.resolve(ICharacterFactory)

# Named resolution
gravity_puzzle = container.resolve(IPuzzle, name="gravity_collapse")

# Optional resolution (returns None if not found)
optional_service = container.try_resolve(IOptionalService)
```

#### Lazy Resolution
```python
# Lazy resolution for expensive services
lazy_ai_system = container.resolve_lazy(IAISystem)

# Use when needed
ai_system = lazy_ai_system.value  # Only created when accessed
```

#### Collection Resolution
```python
# Resolve all implementations
all_puzzles = container.resolve_all(IPuzzle)

# Resolve with filtering
combat_abilities = container.resolve_all(
    IAbility,
    filter_func=lambda ability: ability.category == AbilityCategory.COMBAT
)
```

### 3. Fluent Registration API

```python
# Chainable configuration
container.register(ICharacterFactory, CharacterFactory)\
    .as_singleton()\
    .with_interceptor(LoggingInterceptor)\
    .when_injected_into(CharacterSystem)\
    .with_metadata({"priority": "high", "system": "character"})

# Conditional registration
container.register(IDebugRenderer, DebugRenderer)\
    .when(lambda: container.resolve(IConfiguration).get("debug.enabled"))\
    .as_transient()
```

---

## 🔧 Advanced Patterns

### 1. Container Hierarchy

```python
# Parent container with shared services
parent_container = DIContainer()
parent_container.register_singleton(IConfiguration, Configuration)
parent_container.register_singleton(IEventDispatcher, EventDispatcher)

# Child containers for specific systems
character_container = ContainerFactory.create_character_container(parent_container)
puzzle_container = ContainerFactory.create_puzzle_container(parent_container)
combat_container = ContainerFactory.create_combat_container(parent_container)

# Child containers inherit parent services
config = character_container.resolve(IConfiguration)  # Resolved from parent
```

### 2. Scope Management

```python
# Manual scope creation
with container.create_scope() as scope:
    # Services registered as scoped will be shared within this scope
    player_session = scope.resolve(IPlayerSession)
    game_instance = scope.resolve(IGameInstance)
    
    # Both services share the same scoped dependencies
    assert player_session.database_context is game_instance.database_context
    
# Automatic cleanup when scope exits

# Nested scopes
with container.create_scope() as outer_scope:
    outer_service = outer_scope.resolve(IScopedService)
    
    with outer_scope.create_child_scope() as inner_scope:
        inner_service = inner_scope.resolve(IScopedService)
        # inner_service is different from outer_service
```

### 3. Interceptors and Decorators

```python
class PerformanceInterceptor:
    def intercept(self, invocation):
        start_time = time.time()
        try:
            result = invocation.proceed()
            return result
        finally:
            duration = time.time() - start_time
            logger.info(f"Service {invocation.target_type.__name__} resolved in {duration:.3f}s")

# Apply interceptor to specific services
container.register(IExpensiveService, ExpensiveService)\
    .with_interceptor(PerformanceInterceptor)

# Apply interceptor to all services matching criteria
container.add_global_interceptor(
    PerformanceInterceptor,
    filter_func=lambda service_type: service_type.__name__.endswith("Factory")
)
```

### 4. Configuration-Driven Registration

```python
# YAML configuration
services_config = """
services:
  - interface: ICharacterFactory
    implementation: CharacterFactory
    lifetime: singleton
    metadata:
      priority: high
  - interface: IPuzzle
    implementation: GravityCollapsePuzzle
    name: gravity_collapse
    lifetime: transient
"""

# Load from configuration
container.configure_from_yaml(services_config)

# Environment-specific configuration
if container.resolve(IConfiguration).get("environment") == "development":
    container.register(ILogger, DebugLogger)
else:
    container.register(ILogger, ProductionLogger)
```

---

## 🎮 Game System Integration

### 1. Character System Integration

```python
# Character system container setup
def setup_character_system(container: DIContainer):
    # Core character services
    container.register_singleton(ICharacterFactory, CharacterFactory)
    container.register_singleton(IAbilitySystem, AbilitySystem)
    container.register_singleton(IProgressionSystem, ProgressionSystem)
    
    # Character implementations
    container.register(IKaiju, Godzilla, name="godzilla")
    container.register(IKaiju, Kong, name="kong")
    container.register(IKaiju, Suko, name="suko")
    
    # Ability factories
    container.register_transient(IAbility, AtomicBreath, name="atomic_breath")
    container.register_transient(IAbility, ThunderSlam, name="thunder_slam")
    container.register_transient(IAbility, HeatDash, name="heat_dash")
    
    # Character controller
    container.register_scoped(ICharacterController, CharacterController)

# Usage in game
character_container = ContainerFactory.create_character_container()
setup_character_system(character_container)

# Create characters
character_factory = character_container.resolve(ICharacterFactory)
godzilla = character_factory.create_character("godzilla", level=5)
```

### 2. Puzzle System Integration

```python
# Puzzle system with TypeScript bridge
def setup_puzzle_system(container: DIContainer):
    # Core puzzle services
    container.register_singleton(IPuzzleFactory, PuzzleFactory)
    container.register_singleton(IElementFactory, ElementFactory)
    container.register_singleton(IDifficultyScaler, DifficultyScaler)
    
    # Puzzle implementations
    puzzle_types = [
        ("gravity_collapse", GravityCollapsePuzzle),
        ("temporal_distortion", TemporalDistortionPuzzle),
        ("light_singularity", LightSingularityPuzzle),
        ("void_unleashed", VoidUnleashedPuzzle),
        ("celestial_harmony", CelestialHarmonyPuzzle)
    ]
    
    for name, puzzle_type in puzzle_types:
        container.register(IPuzzle, puzzle_type, name=name)
    
    # Bridge to TypeScript system
    container.register_singleton(IPuzzleBridge, TypeScriptPuzzleBridge)

# Integration with event system
puzzle_container = ContainerFactory.create_puzzle_container()
setup_puzzle_system(puzzle_container)

# Event-driven puzzle creation
@event_handler(PuzzleRequestedEvent)
class PuzzleCreationHandler:
    def __init__(self, puzzle_factory: IPuzzleFactory):
        self.puzzle_factory = puzzle_factory
    
    def handle(self, event: PuzzleRequestedEvent):
        puzzle = self.puzzle_factory.create_puzzle(
            puzzle_type=event.puzzle_type,
            difficulty=event.difficulty
        )
        return puzzle
```

### 3. Combat System Integration

```python
# Combat system with AI integration
def setup_combat_system(container: DIContainer):
    # Core combat services
    container.register_singleton(ICombatEngine, CombatEngine)
    container.register_singleton(IEnemyFactory, EnemyFactory)
    container.register_singleton(IAISystem, AISystem)
    
    # Enemy types with AI behaviors
    enemy_configs = [
        ("crystal_beast", CrystalBeast, AggressiveAI),
        ("tunnel_crawler", TunnelCrawler, StealthAI),
        ("signal_phantom", SignalPhantom, TacticalAI),
        ("ash_stalker", AshStalker, HuntingAI),
        ("rift_sovereign", RiftSovereign, BossAI)
    ]
    
    for name, enemy_type, ai_type in enemy_configs:
        container.register(IEnemy, enemy_type, name=name)
        container.register(IAI, ai_type, name=f"{name}_ai")
    
    # Combat effects and weapons
    container.register_transient(ICombatEffect, DamageEffect)
    container.register_transient(ICombatEffect, StatusEffect)
    container.register_factory(IWeapon, lambda c: WeaponFactory(c).create_random_weapon())

# Combat encounter creation
combat_container = ContainerFactory.create_combat_container()
setup_combat_system(combat_container)

# Dynamic enemy spawning
class EnemySpawner:
    def __init__(self, enemy_factory: IEnemyFactory, ai_system: IAISystem):
        self.enemy_factory = enemy_factory
        self.ai_system = ai_system
    
    def spawn_enemy(self, enemy_type: str, position: Vector2) -> IEnemy:
        enemy = self.enemy_factory.create_enemy(enemy_type)
        ai = self.ai_system.create_ai(f"{enemy_type}_ai")
        enemy.set_ai(ai)
        enemy.position = position
        return enemy
```

---

## ⚡ Performance Best Practices

### 1. Registration Optimization

```python
# Pre-compile registrations for better performance
container.compile_registrations()

# Batch registration for better startup performance
registrations = [
    (IService1, Service1, Lifetime.SINGLETON),
    (IService2, Service2, Lifetime.TRANSIENT),
    (IService3, Service3, Lifetime.SCOPED)
]
container.register_batch(registrations)

# Lazy registration for optional services
container.register_lazy(IOptionalService, OptionalService)
```

### 2. Resolution Optimization

```python
# Cache frequently used services
class ServiceCache:
    def __init__(self, container: DIContainer):
        self.container = container
        self._cache = {}
    
    def get_character_factory(self) -> ICharacterFactory:
        if 'character_factory' not in self._cache:
            self._cache['character_factory'] = self.container.resolve(ICharacterFactory)
        return self._cache['character_factory']

# Use typed resolution for better performance
character_factory: ICharacterFactory = container.resolve(ICharacterFactory)

# Avoid repeated resolution in loops
puzzle_factory = container.resolve(IPuzzleFactory)
puzzles = [puzzle_factory.create_puzzle(f"type_{i}") for i in range(100)]
```

### 3. Memory Management

```python
# Proper scope disposal
class GameSession:
    def __init__(self, container: DIContainer):
        self.container = container
        self.scope = None
    
    def start_session(self):
        self.scope = self.container.create_scope()
        # Use scoped services
    
    def end_session(self):
        if self.scope:
            self.scope.dispose()  # Cleanup scoped services
            self.scope = None

# Weak references for circular dependencies
container.register(IParent, Parent)
container.register(IChild, Child)
# Use weak references in Parent to avoid circular references
```

### 4. Monitoring and Diagnostics

```python
# Performance monitoring
performance_monitor = container.resolve(IPerformanceMonitor)

# Track resolution times
with performance_monitor.track_resolution("character_creation"):
    character = container.resolve(ICharacterFactory).create_character("godzilla")

# Memory usage tracking
memory_stats = container.get_memory_statistics()
print(f"Container memory usage: {memory_stats.total_memory_mb:.2f} MB")
print(f"Active instances: {memory_stats.active_instances}")

# Resolution statistics
resolution_stats = container.get_resolution_statistics()
print(f"Total resolutions: {resolution_stats.total_resolutions}")
print(f"Average resolution time: {resolution_stats.average_resolution_time_ms:.3f} ms")
```

---

## 🚨 Common Pitfalls and Solutions

### 1. Circular Dependencies

**Problem**: Services depend on each other creating circular references.

```python
# ❌ Problematic code
class ServiceA:
    def __init__(self, service_b: IServiceB):
        self.service_b = service_b

class ServiceB:
    def __init__(self, service_a: IServiceA):
        self.service_a = service_a
```

**Solution**: Use lazy injection or event-driven communication.

```python
# ✅ Solution 1: Lazy injection
class ServiceA:
    def __init__(self, service_b_factory: Callable[[], IServiceB]):
        self._service_b_factory = service_b_factory
        self._service_b = None
    
    @property
    def service_b(self) -> IServiceB:
        if self._service_b is None:
            self._service_b = self._service_b_factory()
        return self._service_b

# ✅ Solution 2: Event-driven communication
class ServiceA:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
    
    def notify_service_b(self, data):
        self.event_dispatcher.dispatch(ServiceBNotificationEvent(data))
```

### 2. Lifetime Mismatches

**Problem**: Singleton service depends on transient service.

```python
# ❌ Problematic code
@singleton
class SingletonService:
    def __init__(self, transient_service: ITransientService):
        self.transient_service = transient_service  # Will always be the same instance!
```

**Solution**: Use factory or scope-aware injection.

```python
# ✅ Solution: Factory injection
@singleton
class SingletonService:
    def __init__(self, transient_factory: Callable[[], ITransientService]):
        self.transient_factory = transient_factory
    
    def do_work(self):
        transient_service = self.transient_factory()  # New instance each time
        return transient_service.process()
```

### 3. Container Leakage

**Problem**: Container references leak outside their intended scope.

```python
# ❌ Problematic code
class GameSystem:
    def __init__(self, container: DIContainer):
        self.container = container  # Exposes container to game logic
    
    def create_enemy(self):
        return self.container.resolve(IEnemyFactory).create_enemy()
```

**Solution**: Inject specific services, not the container.

```python
# ✅ Solution: Inject specific dependencies
class GameSystem:
    def __init__(self, enemy_factory: IEnemyFactory, puzzle_factory: IPuzzleFactory):
        self.enemy_factory = enemy_factory
        self.puzzle_factory = puzzle_factory
    
    def create_enemy(self):
        return self.enemy_factory.create_enemy()
```

### 4. Registration Order Issues

**Problem**: Services registered in wrong order causing resolution failures.

```python
# ❌ Problematic code
container.register(IServiceA, ServiceA)  # Depends on IServiceB
container.register(IServiceB, ServiceB)  # Registered after ServiceA
```

**Solution**: Use dependency-aware registration or explicit ordering.

```python
# ✅ Solution: Dependency-aware registration
container.register_with_dependencies([
    (IServiceB, ServiceB, []),  # No dependencies
    (IServiceA, ServiceA, [IServiceB])  # Depends on IServiceB
])

# ✅ Alternative: Lazy resolution
container.register_all([
    (IServiceA, ServiceA),
    (IServiceB, ServiceB)
])
container.validate_dependencies()  # Validates all dependencies can be resolved
```

---

## 🧪 Testing Patterns

### 1. Unit Testing with Mocks

```python
import unittest
from unittest.mock import Mock
from kaiju_guardians.core.di_container import DIContainer

class TestCharacterFactory(unittest.TestCase):
    def setUp(self):
        self.container = DIContainer()
        
        # Mock dependencies
        self.mock_ability_system = Mock(spec=IAbilitySystem)
        self.mock_progression_system = Mock(spec=IProgressionSystem)
        
        # Register mocks
        self.container.register_instance(IAbilitySystem, self.mock_ability_system)
        self.container.register_instance(IProgressionSystem, self.mock_progression_system)
        
        # Register service under test
        self.container.register(ICharacterFactory, CharacterFactory)
    
    def test_create_godzilla(self):
        # Arrange
        factory = self.container.resolve(ICharacterFactory)
        
        # Act
        godzilla = factory.create_character("godzilla", level=5)
        
        # Assert
        self.assertIsInstance(godzilla, Godzilla)
        self.assertEqual(godzilla.level, 5)
        self.mock_ability_system.initialize_abilities.assert_called_once()
```

### 2. Integration Testing

```python
class TestGameSystemIntegration(unittest.TestCase):
    def setUp(self):
        # Create real container with real services
        self.container = DIContainer()
        
        # Register all real services
        self.container.register_singleton(IConfiguration, TestConfiguration)
        self.container.register_singleton(IEventDispatcher, EventDispatcher)
        self.container.register(ICharacterFactory, CharacterFactory)
        self.container.register(IPuzzleFactory, PuzzleFactory)
    
    def test_character_puzzle_interaction(self):
        # Test real interaction between character and puzzle systems
        character_factory = self.container.resolve(ICharacterFactory)
        puzzle_factory = self.container.resolve(IPuzzleFactory)
        
        character = character_factory.create_character("godzilla")
        puzzle = puzzle_factory.create_puzzle("gravity_collapse")
        
        # Test interaction
        result = character.solve_puzzle(puzzle)
        self.assertTrue(result.success)
```

### 3. Performance Testing

```python
import time
import pytest

class TestContainerPerformance:
    def test_resolution_performance(self):
        container = DIContainer()
        container.register_singleton(ITestService, TestService)
        
        # Warm up
        for _ in range(100):
            container.resolve(ITestService)
        
        # Measure performance
        start_time = time.perf_counter()
        for _ in range(10000):
            service = container.resolve(ITestService)
        end_time = time.perf_counter()
        
        avg_time_ns = (end_time - start_time) * 1_000_000_000 / 10000
        assert avg_time_ns < 1000, f"Resolution too slow: {avg_time_ns:.2f}ns"
    
    def test_memory_usage(self):
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        container = DIContainer()
        for i in range(1000):
            container.register(f"IService{i}", type(f"Service{i}", (), {}))
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Should not use more than 10MB for 1000 registrations
        assert memory_increase < 10 * 1024 * 1024
```

---

## 🔄 Migration Guide

### From Manual Dependency Management

**Before**: Manual dependency creation and management
```python
# ❌ Old approach
class GameEngine:
    def __init__(self):
        config = Configuration()
        event_dispatcher = EventDispatcher(config)
        character_factory = CharacterFactory(event_dispatcher, config)
        puzzle_factory = PuzzleFactory(event_dispatcher, config)
        self.game_system = GameSystem(character_factory, puzzle_factory)
```

**After**: Container-managed dependencies
```python
# ✅ New approach
class GameEngine:
    def __init__(self):
        container = self._setup_container()
        self.game_system = container.resolve(IGameSystem)
    
    def _setup_container(self) -> DIContainer:
        container = DIContainer()
        container.register_singleton(IConfiguration, Configuration)
        container.register_singleton(IEventDispatcher, EventDispatcher)
        container.register(ICharacterFactory, CharacterFactory)
        container.register(IPuzzleFactory, PuzzleFactory)
        container.register(IGameSystem, GameSystem)
        return container
```

### From Other DI Frameworks

**From dependency_injector**:
```python
# ❌ Old dependency_injector approach
from dependency_injector import containers, providers

class Container(containers.DeclarativeContainer):
    config = providers.Configuration()
    character_factory = providers.Factory(CharacterFactory, config=config)

# ✅ New DIContainer approach
container = DIContainer()
container.register_singleton(IConfiguration, Configuration)
container.register(ICharacterFactory, CharacterFactory)
```

**From inject**:
```python
# ❌ Old inject approach
import inject

def config(binder):
    binder.bind(ICharacterFactory, CharacterFactory)

inject.configure(config)

# ✅ New DIContainer approach
container = DIContainer()
container.register(ICharacterFactory, CharacterFactory)
```

---

## 📚 Additional Resources

### Related Documentation
- [DIContainer API Reference](../../technical/api/di_container_api_reference.md)
- [DIContainer Architecture](../../technical/architecture/di_container_wrapper_architecture.md)
- [Implementation Specification](../../technical/architecture/di_container_implementation_specification.md)
- [Complete Implementation](../../technical/architecture/di_container_complete_implementation.md)

### Example Projects
- [Character System Integration Example](../../examples/character_system_di_integration.py)
- [Puzzle System Integration Example](../../examples/puzzle_system_di_integration.py)
- [Combat System Integration Example](../../examples/combat_system_di_integration.py)

### Performance Benchmarks
- [Container Performance Tests](../../../tests/performance/test_di_container_performance.py)
- [Memory Usage Analysis](../../../tests/performance/test_di_container_memory.py)
- [Resolution Speed Benchmarks](../../../tests/performance/test_di_container_resolution.py)

---

## 🎯 Summary

The DIContainer wrapper provides a powerful, type-safe, and high-performance dependency injection system optimized for game development. Key takeaways:

**Best Practices**:
1. **Use interfaces** for all service registrations
2. **Choose appropriate lifetimes** (singleton for stateful, transient for stateless)
3. **Avoid container leakage** by injecting specific services
4. **Use scopes** for request-specific services
5. **Monitor performance** in production environments

**Performance Tips**:
1. **Pre-compile registrations** for faster startup
2. **Cache frequently resolved services**
3. **Use lazy resolution** for expensive services
4. **Batch registrations** when possible
5. **Monitor memory usage** and dispose scopes properly

**Testing Guidelines**:
1. **Mock dependencies** in unit tests
2. **Use real services** in integration tests
3. **Test performance** with realistic loads
4. **Validate container configuration** in CI/CD

The DIContainer wrapper enables rapid game development while maintaining enterprise-grade dependency management capabilities, providing the foundation for scalable and maintainable game architecture.

---

*Usage guide created on 2025-08-11 | For questions or improvements, contact the development team*
# 📚 Dependency Injection Usage Guide
## Kaiju Guardians: Complete Implementation Guide

> **Document Version**: 1.0  
> **Usage Guide Date**: 2025-08-10  
> **Status**: Complete Usage Documentation  
> **Target Audience**: Developers implementing the DI system

---

## 📋 Table of Contents

1. [Quick Start Guide](#-quick-start-guide)
2. [Core Concepts](#-core-concepts)
3. [Registration Patterns](#-registration-patterns)
4. [Injection Techniques](#-injection-techniques)
5. [Game System Integration](#-game-system-integration)
6. [Advanced Features](#-advanced-features)
7. [Performance Optimization](#-performance-optimization)
8. [Testing Strategies](#-testing-strategies)
9. [Troubleshooting](#-troubleshooting)
10. [Migration Guide](#-migration-guide)

---

## 🚀 Quick Start Guide

### 1. Basic Setup

```python
from kaiju_guardians.core.dependency_injection import MasterContainer, Lifetime

# Create container
container = MasterContainer()

# Register services
container.register(ILogger, ConsoleLogger, lifetime=Lifetime.SINGLETON)
container.register(IEventDispatcher, EventDispatcher, lifetime=Lifetime.SINGLETON)

# Resolve and use
logger = container.resolve(ILogger)
logger.info("DI system initialized!")
```

### 2. Game System Setup

```python
def initialize_game_systems():
    # Create master container
    container = MasterContainer("kaiju_guardians")
    
    # Setup core services
    setup_core_services(container)
    
    # Setup game systems
    setup_character_system(container)
    setup_puzzle_system(container)
    setup_combat_system(container)
    
    return container

def setup_core_services(container: MasterContainer):
    """Register core game services."""
    container.register(ILogger, GameLogger, lifetime=Lifetime.SINGLETON)
    container.register(IEventDispatcher, EventDispatcher, lifetime=Lifetime.SINGLETON)
    container.register(IGameStateManager, GameStateManager, lifetime=Lifetime.SINGLETON)
    container.register(IConfigurationProvider, ConfigurationProvider, lifetime=Lifetime.SINGLETON)
```

### 3. Character Creation Example

```python
# Get character factory
character_factory = container.resolve(IKaijuFactory)

# Create characters
godzilla = character_factory.create_godzilla()
kong = character_factory.create_kong()
suko = character_factory.create_suko()

# Characters have all dependencies injected automatically
godzilla.use_atomic_breath()  # Uses injected IAbilityFactory
kong.thunder_slam()           # Uses injected IAbilityFactory
```

---

## 🧠 Core Concepts

### 1. Service Lifetimes

#### Singleton Lifetime
- **Use Case**: Expensive services, shared state, managers
- **Behavior**: One instance for entire application
- **Example**: Logger, Event Dispatcher, Game State Manager

```python
# Registration
container.register(ILogger, GameLogger, lifetime=Lifetime.SINGLETON)

# All resolutions return the same instance
logger1 = container.resolve(ILogger)
logger2 = container.resolve(ILogger)
assert logger1 is logger2  # True
```

#### Transient Lifetime
- **Use Case**: Lightweight objects, stateless services
- **Behavior**: New instance every time
- **Example**: Characters, Puzzles, Bullets

```python
# Registration
container.register(IBullet, Bullet, lifetime=Lifetime.TRANSIENT)

# Each resolution creates new instance
bullet1 = container.resolve(IBullet)
bullet2 = container.resolve(IBullet)
assert bullet1 is not bullet2  # True
```

#### Scoped Lifetime
- **Use Case**: Per-level services, per-session objects
- **Behavior**: One instance per scope
- **Example**: Level Manager, Zone Controller

```python
# Registration
container.register(ILevelManager, LevelManager, lifetime=Lifetime.SCOPED)

# Create scope for level
with container.create_scope("level_1"):
    manager1 = container.resolve(ILevelManager)
    manager2 = container.resolve(ILevelManager)
    assert manager1 is manager2  # True within scope

# New scope creates new instance
with container.create_scope("level_2"):
    manager3 = container.resolve(ILevelManager)
    assert manager1 is not manager3  # True
```

### 2. Injection Types

#### Constructor Injection (Recommended)
```python
@injectable
class KaijuFactory:
    def __init__(self, 
                 ability_factory: IAbilityFactory,
                 progression_factory: IProgressionFactory,
                 event_dispatcher: IEventDispatcher):
        self._ability_factory = ability_factory
        self._progression_factory = progression_factory
        self._event_dispatcher = event_dispatcher
```

#### Property Injection
```python
@injectable
class PuzzleManager:
    @inject_property
    def puzzle_factory(self) -> IPuzzleFactory:
        pass
    
    @inject_property
    def difficulty_scaler(self) -> IDifficultyScaler:
        pass
    
    def create_puzzle(self, puzzle_type: str):
        return self.puzzle_factory.create(puzzle_type)
```

#### Method Injection
```python
@injectable
class CombatSystem:
    def __init__(self):
        self._enemy_factory = None
        self._ai_factory = None
    
    @inject_method
    def initialize(self, 
                   enemy_factory: IEnemyFactory,
                   ai_factory: IAIFactory):
        self._enemy_factory = enemy_factory
        self._ai_factory = ai_factory
```

---

## 🔧 Registration Patterns

### 1. Interface to Implementation

```python
# Basic registration
container.register(ILogger, ConsoleLogger)

# With lifetime
container.register(IEventDispatcher, EventDispatcher, lifetime=Lifetime.SINGLETON)

# Multiple implementations
container.register(IRenderer, DebugRenderer, name="debug")
container.register(IRenderer, ProductionRenderer, name="production")
```

### 2. Factory Registration

```python
# Lambda factory
container.register(IGameConfig).using_factory(
    lambda: GameConfig.load_from_file("config.json")
)

# Method factory
def create_ai_system():
    config = container.resolve(IGameConfig)
    if config.difficulty == "hard":
        return AdvancedAISystem()
    return BasicAISystem()

container.register(IAISystem).using_factory(create_ai_system)

# Class factory
class DatabaseFactory:
    def create(self) -> IDatabase:
        env = os.getenv("ENVIRONMENT", "development")
        if env == "production":
            return PostgresDatabase()
        return SqliteDatabase()

container.register(IDatabase).using_factory(DatabaseFactory().create)
```

### 3. Conditional Registration

```python
# Environment-based
container.register(ILogger, DebugLogger)\
         .when(lambda ctx: ctx.environment == "development")

container.register(ILogger, ProductionLogger)\
         .when(lambda ctx: ctx.environment == "production")

# Feature flag-based
container.register(IAISystem, AdvancedAISystem)\
         .when(lambda ctx: ctx.has_feature("advanced_ai"))

# Dependency-based
container.register(INetworkManager, OnlineNetworkManager)\
         .when(lambda ctx: ctx.has_service(IInternetConnection))
```

### 4. Fluent Registration API

```python
# Chained configuration
container.register(IKaijuFactory, KaijuFactory)\
         .as_singleton()\
         .with_interceptor(LoggingInterceptor)\
         .with_interceptor(PerformanceInterceptor)\
         .when_injected_into(CharacterSystem)\
         .with_metadata("priority", "high")

# Named registration with conditions
container.register(IDatabase, SqliteDatabase)\
         .named("local")\
         .as_singleton()\
         .when(lambda ctx: ctx.environment == "development")
```

---

## 💉 Injection Techniques

### 1. Constructor Injection Best Practices

```python
# ✅ Good: Clear dependencies, immutable after construction
@injectable
class CharacterController:
    def __init__(self, 
                 input_manager: IInputManager,
                 animation_system: IAnimationSystem,
                 physics_engine: IPhysicsEngine):
        self._input_manager = input_manager
        self._animation_system = animation_system
        self._physics_engine = physics_engine
    
    def update(self, delta_time: float):
        input_state = self._input_manager.get_current_state()
        self._physics_engine.apply_forces(input_state)
        self._animation_system.update(delta_time)

# ❌ Avoid: Too many dependencies (consider facade pattern)
class OverloadedService:
    def __init__(self, dep1, dep2, dep3, dep4, dep5, dep6, dep7, dep8):
        # Too many dependencies - refactor needed
        pass
```

### 2. Optional Dependencies

```python
@injectable
class GameManager:
    def __init__(self, 
                 core_systems: ICoreSystem,
                 optional_ai: Optional[IAISystem] = None,
                 optional_analytics: Optional[IAnalytics] = None):
        self._core_systems = core_systems
        self._ai_system = optional_ai
        self._analytics = optional_analytics
    
    def process_turn(self):
        # Use AI if available
        if self._ai_system:
            ai_decision = self._ai_system.calculate_move()
            self._core_systems.apply_decision(ai_decision)
        
        # Track analytics if available
        if self._analytics:
            self._analytics.track_event("turn_processed")
```

### 3. Lazy Dependencies

```python
@injectable
class ExpensiveGameSystem:
    def __init__(self, 
                 required_service: IRequiredService,
                 expensive_service: Lazy[IExpensiveService]):
        self._required_service = required_service
        self._expensive_service = expensive_service
    
    def perform_expensive_operation(self):
        # Service only created when actually needed
        result = self._expensive_service.value.process()
        return result
    
    def check_if_expensive_loaded(self) -> bool:
        return self._expensive_service.is_created
```

---

## 🎮 Game System Integration

### 1. Character System Integration

```python
class CharacterContainer(GameSystemContainer):
    """Specialized container for character system."""
    
    def configure_services(self):
        # Character factories
        self.register(IKaijuFactory, KaijuFactory, lifetime=Lifetime.SINGLETON)
        self.register(IAbilityFactory, AbilityFactory, lifetime=Lifetime.SINGLETON)
        
        # Character implementations
        self.register(IGodzilla, Godzilla, name="godzilla")
        self.register(IKong, Kong, name="kong")
        self.register(ISuko, Suko, name="suko")
        
        # Abilities
        self._register_godzilla_abilities()
        self._register_kong_abilities()
        self._register_suko_abilities()
    
    def _register_godzilla_abilities(self):
        self.register(IAbility, AtomicBreath, name="godzilla_atomic_breath")
        self.register(IAbility, TectonicRoar, name="godzilla_tectonic_roar")
        self.register(IAbility, VoidBreaker, name="godzilla_void_breaker")

# Usage in game
def create_character_system(master_container: MasterContainer):
    char_container = CharacterContainer("characters", master_container)
    char_container.configure_services()
    char_container.register_with_master()
    return char_container
```

### 2. Puzzle System Integration

```python
class PuzzleContainer(GameSystemContainer):
    """Specialized container for puzzle system."""
    
    def configure_services(self):
        # Puzzle factories
        self.register(IPuzzleFactory, PuzzleFactory, lifetime=Lifetime.SINGLETON)
        self.register(IElementFactory, ElementFactory, lifetime=Lifetime.SINGLETON)
        
        # Puzzle implementations
        self.register(IPuzzle, GravityCollapsePuzzle, name="gravity_collapse")
        self.register(IPuzzle, TemporalDistortionPuzzle, name="temporal_distortion")
        self.register(IPuzzle, LightSingularityPuzzle, name="light_singularity")
        
        # Puzzle elements
        self.register(IPuzzleElement, GravityStabilizer, name="gravity_stabilizer")
        self.register(IPuzzleElement, TimeGate, name="time_gate")
        self.register(IPuzzleElement, LightPrism, name="light_prism")

# Factory implementation with DI
@injectable
class PuzzleFactory(IPuzzleFactory):
    def __init__(self, 
                 container: IContainer,
                 difficulty_scaler: IDifficultyScaler):
        self._container = container
        self._difficulty_scaler = difficulty_scaler
    
    def create_puzzle(self, puzzle_type: str, difficulty: int) -> IPuzzle:
        puzzle = self._container.resolve(IPuzzle, name=puzzle_type)
        scaled_difficulty = self._difficulty_scaler.scale(difficulty)
        puzzle.set_difficulty(scaled_difficulty)
        return puzzle
```

### 3. Cross-System Dependencies

```python
# Character system depends on puzzle system for interactions
@injectable
class CharacterPuzzleInteractionSystem:
    def __init__(self,
                 character_factory: IKaijuFactory,
                 puzzle_factory: IPuzzleFactory,
                 event_dispatcher: IEventDispatcher):
        self._character_factory = character_factory
        self._puzzle_factory = puzzle_factory
        self._event_dispatcher = event_dispatcher
    
    def handle_character_puzzle_interaction(self, 
                                            character_id: str, 
                                            puzzle_id: str):
        character = self._character_factory.get_character(character_id)
        puzzle = self._puzzle_factory.get_puzzle(puzzle_id)
        
        result = character.interact_with_puzzle(puzzle)
        
        self._event_dispatcher.dispatch(
            PuzzleInteractionEvent(character_id, puzzle_id, result)
        )
```

---

## 🚀 Advanced Features

### 1. Interceptors and Aspect-Oriented Programming

```python
class LoggingInterceptor:
    """Logs service creation and method calls."""
    
    def __init__(self, logger: ILogger):
        self._logger = logger
    
    def intercept(self, invocation):
        service_name = invocation.service_type.__name__
        self._logger.debug(f"Creating {service_name}")
        
        start_time = time.time()
        try:
            result = invocation.proceed()
            duration = time.time() - start_time
            self._logger.debug(f"Created {service_name} in {duration:.3f}s")
            return result
        except Exception as e:
            self._logger.error(f"Failed to create {service_name}: {e}")
            raise

class PerformanceInterceptor:
    """Monitors service creation performance."""
    
    def __init__(self, performance_monitor: IPerformanceMonitor):
        self._monitor = performance_monitor
    
    def intercept(self, invocation):
        start_time = time.perf_counter()
        try:
            result = invocation.proceed()
            duration = time.perf_counter() - start_time
            self._monitor.record_creation_time(
                invocation.service_type, 
                duration * 1000  # Convert to milliseconds
            )
            return result
        except Exception:
            raise

# Registration with interceptors
container.register(IKaijuFactory, KaijuFactory)\
         .with_interceptor(LoggingInterceptor)\
         .with_interceptor(PerformanceInterceptor)\
         .as_singleton()
```

### 2. Decorators and Attributes

```python
# Service registration decorator
@service(ILogger, lifetime=Lifetime.SINGLETON)
class GameLogger(ILogger):
    def __init__(self, config: IGameConfig):
        self._config = config
    
    def info(self, message: str):
        if self._config.log_level <= LogLevel.INFO:
            print(f"[INFO] {message}")

# Auto-discovery decorator
@auto_register
class CharacterAnimationSystem:
    """Automatically discovered and registered."""
    pass

# Named service decorator
@named_service("debug")
class DebugRenderer(IRenderer):
    pass

@named_service("production")
class ProductionRenderer(IRenderer):
    pass
```

### 3. Generic Services

```python
# Generic repository pattern
class IRepository(Generic[T]):
    def get(self, id: str) -> Optional[T]:
        pass
    
    def save(self, entity: T) -> None:
        pass

@injectable
class DatabaseRepository(IRepository[T]):
    def __init__(self, database: IDatabase):
        self._database = database
    
    def get(self, id: str) -> Optional[T]:
        return self._database.query(T, id)

# Registration of generic services
container.register(IRepository[Character], DatabaseRepository[Character])
container.register(IRepository[Puzzle], DatabaseRepository[Puzzle])

# Usage
character_repo = container.resolve(IRepository[Character])
puzzle_repo = container.resolve(IRepository[Puzzle])
```

### 4. Configuration-Driven Registration

```python
# YAML configuration
services_config = """
services:
  - interface: ILogger
    implementation: GameLogger
    lifetime: singleton
    
  - interface: IKaijuFactory
    implementation: KaijuFactory
    lifetime: singleton
    dependencies:
      - IAbilityFactory
      - IProgressionFactory
    
  - interface: IRenderer
    implementations:
      - type: DebugRenderer
        name: debug
        condition: environment == 'development'
      - type: ProductionRenderer
        name: production
        condition: environment == 'production'

assemblies:
  - kaiju_guardians.characters
  - kaiju_guardians.puzzles
  - kaiju_guardians.combat
"""

# Load configuration
config_loader = ConfigurationLoader()
config_loader.load_from_yaml(container, services_config)
```

---

## ⚡ Performance Optimization

### 1. Expression Compilation

```python
# Enable expression compilation for frequently created objects
container.register(IBullet, Bullet)\
         .with_compiled_expression()\
         .as_transient()

container.register(IParticle, Particle)\
         .with_compiled_expression()\
         .as_transient()

# Compilation happens once, then fast instantiation
for _ in range(1000):
    bullet = container.resolve(IBullet)  # Very fast after compilation
```

### 2. Caching Strategies

```python
# Singleton caching (automatic)
container.register(IGameStateManager, GameStateManager, lifetime=Lifetime.SINGLETON)

# Custom caching for expensive operations
@injectable
class ExpensiveCalculationService:
    def __init__(self):
        self._cache = {}
    
    @cached_result(ttl=300)  # Cache for 5 minutes
    def expensive_calculation(self, input_data: str) -> str:
        # Expensive operation
        time.sleep(1)
        return f"processed_{input_data}"

# Memory-efficient weak reference caching
container.register(ILargeResource, LargeResource)\
         .with_weak_reference_caching()\
         .as_singleton()
```

### 3. Lazy Loading Patterns

```python
# Lazy service resolution
@injectable
class GameManager:
    def __init__(self, 
                 core_services: ICoreServices,
                 lazy_ai: Lazy[IAISystem],
                 lazy_graphics: Lazy[IGraphicsEngine]):
        self._core = core_services
        self._ai = lazy_ai
        self._graphics = lazy_graphics
    
    def start_game(self):
        # Core services used immediately
        self._core.initialize()
    
    def start_ai_opponent(self):
        # AI system loaded only when needed
        ai_system = self._ai.value
        ai_system.start()
    
    def enable_advanced_graphics(self):
        # Graphics engine loaded only when needed
        graphics = self._graphics.value
        graphics.enable_advanced_features()

# Lazy collection loading
@injectable
class AssetManager:
    def __init__(self, lazy_textures: Lazy[List[ITexture]]):
        self._lazy_textures = lazy_textures
    
    def get_texture(self, name: str) -> ITexture:
        textures = self._lazy_textures.value  # Load all textures on first access
        return next(t for t in textures if t.name == name)
```

### 4. Performance Monitoring

```python
# Enable performance monitoring
monitor = PerformanceMonitor()
container.set_performance_monitor(monitor)

# Custom performance tracking
@injectable
class MonitoredService:
    def __init__(self, monitor: IPerformanceMonitor):
        self._monitor = monitor
    
    def expensive_operation(self):
        with self._monitor.track_operation("expensive_operation"):
            # Perform operation
            time.sleep(0.1)

# Performance reporting
def generate_performance_report(monitor: IPerformanceMonitor):
    report = monitor.get_performance_report()
    
    print(f"Total service resolutions: {report['total_resolutions']}")
    print(f"Average resolution time: {report['average_resolution_time']:.3f}ms")
    
    print("\nSlowest services:")
    for service, time_ms in report['slowest_services'][:5]:
        print(f"  {service}: {time_ms:.3f}ms")
    
    print("\nFastest services:")
    for service, time_ms in report['fastest_services'][:5]:
        print(f"  {service}: {time_ms:.3f}ms")
```

---

## 🧪 Testing Strategies

### 1. Unit Testing with Mocks

```python
class KaijuFactoryTest(DITestBase):
    def configure_test_services(self):
        # Create mocks for dependencies
        self.mock_ability_factory = self.create_mock(IAbilityFactory)
        self.mock_progression_factory = self.create_mock(IProgressionFactory)
        self.mock_event_dispatcher = self.create_mock(IEventDispatcher)
        
        # Register service under test
        self.container.register(IKaijuFactory, KaijuFactory)
    
    def test_create_godzilla_success(self):
        # Arrange
        self.mock_ability_factory.create_atomic_breath.return_value = Mock()
        factory = self.container.resolve(IKaijuFactory)
        
        # Act
        godzilla = factory.create_godzilla()
        
        # Assert
        self.assertIsInstance(godzilla, IGodzilla)
        self.mock_ability_factory.create_atomic_breath.assert_called_once()
        self.mock_event_dispatcher.dispatch.assert_called_with(
            CharacterCreatedEvent("godzilla")
        )
    
    def test_create_godzilla_with_invalid_config(self):
        # Arrange
        self.mock_ability_factory.create_atomic_breath.side_effect = Exception("Invalid config")
        factory = self.container.resolve(IKaijuFactory)
        
        # Act & Assert
        with self.assertRaises(CharacterCreationException):
            factory.create_godzilla()
```

### 2. Integration Testing

```python
class GameSystemIntegrationTest(DITestBase):
    def configure_test_services(self):
        # Setup real services for integration testing
        self.container.register(ILogger, TestLogger, lifetime=Lifetime.SINGLETON)
        self.container.register(IEventDispatcher, EventDispatcher, lifetime=Lifetime.SINGLETON)
        
        # Setup game systems
        setup_character_system(self.container)
        setup_puzzle_system(self.container)
    
    def test_character_puzzle_interaction_flow(self):
        # Create character
        kaiju_factory = self.container.resolve(IKaijuFactory)
        godzilla = kaiju_factory.create_godzilla()
        
        # Create puzzle
        puzzle_factory = self.container.resolve(IPuzzleFactory)
        gravity_puzzle = puzzle_factory.create_puzzle("gravity_collapse", difficulty=1)
        
        # Test interaction
        interaction_system = self.container.resolve(ICharacterPuzzleInteractionSystem)
        result = interaction_system.handle_interaction(godzilla, gravity_puzzle)
        
        # Verify result
        self.assertTrue(result.success)
        self.assertEqual(result.score, 100)
        
        # Verify events were dispatched
        event_dispatcher = self.container.resolve(IEventDispatcher)
        events = event_dispatcher.get_dispatched_events()
        self.assertEqual(len(events), 2)  # CharacterCreated + PuzzleInteraction
```

### 3. Performance Testing

```python
class DIPerformanceTest(unittest.TestCase):
    def setUp(self):
        self.container = MasterContainer()
        self.setup_services()
    
    def setup_services(self):
        # Register many services for performance testing
        for i in range(100):
            self.container.register(
                f"IService{i}", 
                f"Service{i}", 
                lifetime=Lifetime.TRANSIENT
            )
    
    def test_resolution_performance(self):
        # Warm up
        for _ in range(10):
            self.container.resolve("IService0")
        
        # Measure performance
        start_time = time.perf_counter()
        for _ in range(1000):
            service = self.container.resolve("IService0")
        end_time = time.perf_counter()
        
        avg_time_ms = (end_time - start_time) * 1000 / 1000
        self.assertLess(avg_time_ms, 0.1, "Service resolution too slow")
    
    def test_memory_usage(self):
        import psutil
        import gc
        
        process = psutil.Process()
        initial_memory = process.memory_info().rss
        
        # Create many services
        services = []
        for _ in range(1000):
            service = self.container.resolve("IService0")
            services.append(service)
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Clean up
        del services
        gc.collect()
        
        # Memory increase should be reasonable
        self.assertLess(memory_increase, 50 * 1024 * 1024, "Memory usage too high")
```

---

## 🔍 Troubleshooting

### 1. Common Issues and Solutions

#### Service Not Found Exception
```python
# Problem: Service not registered
try:
    service = container.resolve(IUnregisteredService)
except ServiceNotFoundException as e:
    print(f"Service not found: {e}")
    
    # Solution: Check registration
    if not container.is_registered(IUnregisteredService):
        container.register(IUnregisteredService, UnregisteredService)

# Problem: Wrong service name
try:
    service = container.resolve(IService, name="wrong_name")
except ServiceNotFoundException as e:
    # Solution: List available services
    available_services = container.get_registered_services(IService)
    print(f"Available services: {[s.name for s in available_services]}")
```

#### Circular Dependency Detection
```python
# Problem: Circular dependencies
try:
    service = container.resolve(IServiceA)
except CircularDependencyException as e:
    print(f"Circular dependency detected: {e}")
    
    # Solution: Use dependency injection patterns
    # 1. Use interfaces to break cycles
    # 2. Use lazy loading
    # 3. Refactor to remove circular dependencies
    
    # Example: Break cycle with lazy loading
    @injectable
    class ServiceA:
        def __init__(self, service_b: Lazy[IServiceB]):
            self._service_b = service_b
```

#### Performance Issues
```python
# Problem: Slow service resolution
monitor = PerformanceMonitor()
container.set_performance_monitor(monitor)

# Check performance
report = monitor.get_performance_report()
slow_services = report['slowest_services']

for service_name, avg_time in slow_services:
    if avg_time > 10:  # More than 10ms
        print(f"Slow service: {service_name} ({avg_time:.3f}ms)")
        
        # Solutions:
        # 1. Use singleton lifetime for expensive services
        # 2. Enable expression compilation
        # 3. Use lazy loading for optional dependencies
```

### 2. Debugging Tools

#### Container Diagnostics
```python
# Get service dependency graph
diagnostics = ContainerDiagnostics(container)
dependency_graph = diagnostics.get_service_graph()

for service, dependencies in dependency_graph.items():
    print(f"{service} depends on: {dependencies}")

# Detect circular dependencies
cycles = diagnostics.detect_circular_dependencies()
if cycles:
    print("Circular dependencies found:")
    for cycle in cycles:
        print(f"  {' -> '.join(cycle)}")
```

#### Service Tree Visualization
```python
# Generate dependency tree
visualizer = ServiceTreeVisualizer(container)
tree = visualizer.generate_dependency_tree(IKaijuFactory)
print(tree)

# Output:
# └── IKaijuFactory
#     ├── IAbilityFactory
#     │   └── IEventDispatcher
#     ├── IProgressionFactory
#     │   └── IConfigurationProvider
#     └── IEventDispatcher

# Generate Mermaid diagram
mermaid_diagram = visualizer.generate_mermaid_diagram()
print(mermaid_diagram)
```

#### Runtime Inspection
```python
# Inspect service instances
inspector = ServiceInspector(container)

# Get all singleton instances
singletons = inspector.get_singleton_instances()
for service_type, instance in singletons.items():
    print(f"{service_type.__name__}: {type(instance).__name__}")

# Get service creation history
history = inspector.get_creation_history()
for entry in history[-10:]:  # Last 10 creations
    print(f"{entry.timestamp}: {entry.service_type.__name__}")
```

---

## 🔄 Migration Guide

### 1. Migrating from Manual Factory Pattern

#### Before (Manual Factory)
```python
class ManualKaijuFactory:
    def __init__(self):
        self._ability_factory = AbilityFactory()
        self._progression_factory = ProgressionFactory()
        self._event_dispatcher = EventDispatcher()
    
    def create_godzilla(self):
        abilities = self._ability_factory.create_godzilla_abilities()
        progression = self._progression_factory.create_godzilla_progression()
        return Godzilla(abilities, progression, self._event_dispatcher)
```

#### After (DI Container)
```python
@injectable
class KaijuFactory:
    def __init__(self, 
                 ability_factory: IAbilityFactory,
                 progression_factory: IProgressionFactory,
                 event_dispatcher: IEventDispatcher):
        self._ability_factory = ability_factory
        self._progression_factory = progression_factory
        self._event_dispatcher = event_dispatcher
    
    def create_godzilla(self):
        abilities = self._ability_factory.create_godzilla_
abilities()
        progression = self._progression_factory.create_godzilla_progression()
        return Godzilla(abilities, progression, self._event_dispatcher)

# Registration
container.register(IKaijuFactory, KaijuFactory, lifetime=Lifetime.SINGLETON)
```

### 2. Migrating Singleton Pattern

#### Before (Singleton)
```python
class GameStateManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._config = ConfigurationProvider()
        self._event_dispatcher = EventDispatcher()
        self._initialized = True
```

#### After (DI Singleton)
```python
@injectable
class GameStateManager:
    def __init__(self, 
                 config: IConfigurationProvider,
                 event_dispatcher: IEventDispatcher):
        self._config = config
        self._event_dispatcher = event_dispatcher

# Registration
container.register(IGameStateManager, GameStateManager, lifetime=Lifetime.SINGLETON)
```

### 3. Migration Steps

1. **Identify Dependencies**: List all manual dependencies in existing code
2. **Create Interfaces**: Define interfaces for all services
3. **Add Decorators**: Mark classes with `@injectable`
4. **Register Services**: Configure container with all services
5. **Update Entry Points**: Modify main application to use container
6. **Test Incrementally**: Migrate one system at a time

#### Migration Checklist
```python
# ✅ Step 1: Setup container
container = MasterContainer()

# ✅ Step 2: Register core services
container.register(ILogger, GameLogger, lifetime=Lifetime.SINGLETON)
container.register(IEventDispatcher, EventDispatcher, lifetime=Lifetime.SINGLETON)

# ✅ Step 3: Migrate character system
setup_character_system(container)

# ✅ Step 4: Migrate puzzle system
setup_puzzle_system(container)

# ✅ Step 5: Update main game loop
def main():
    container = initialize_game_systems()
    game_manager = container.resolve(IGameManager)
    game_manager.run()
```

---

## 📊 Best Practices Summary

### 1. Design Principles

- **Single Responsibility**: Each service has one clear purpose
- **Dependency Inversion**: Depend on abstractions, not concretions
- **Interface Segregation**: Keep interfaces focused and minimal
- **Composition over Inheritance**: Use composition for flexibility

### 2. Registration Guidelines

- Use **Singleton** for expensive, stateless services
- Use **Transient** for lightweight, stateful objects
- Use **Scoped** for per-operation or per-level services
- Prefer **Constructor Injection** over property/method injection

### 3. Performance Tips

- Enable expression compilation for frequently created objects
- Use lazy loading for expensive optional dependencies
- Monitor performance with built-in tools
- Cache expensive operations appropriately

### 4. Testing Recommendations

- Use test containers with mocks for unit tests
- Create integration tests for cross-system interactions
- Include performance tests for critical paths
- Test error conditions and edge cases

### 5. Maintenance Guidelines

- Keep dependency graphs shallow and clear
- Document service purposes and lifetimes
- Use descriptive names for services and interfaces
- Regularly review and refactor service boundaries

---

## 🎯 Quick Reference

### Common Registration Patterns
```python
# Basic service
container.register(IService, Service)

# Singleton service
container.register(IService, Service, lifetime=Lifetime.SINGLETON)

# Named service
container.register(IService, Service, name="specific")

# Factory service
container.register(IService).using_factory(lambda: create_service())

# Conditional service
container.register(IService, Service).when(lambda ctx: ctx.environment == "dev")

# Fluent configuration
container.register(IService, Service)\
         .as_singleton()\
         .with_interceptor(LoggingInterceptor)\
         .when_injected_into(SpecificClass)
```

### Common Resolution Patterns
```python
# Basic resolution
service = container.resolve(IService)

# Named resolution
service = container.resolve(IService, name="specific")

# Optional resolution
service = container.try_resolve(IService)

# All implementations
services = container.resolve_all(IService)

# With parameters
service = container.resolve(IService, parameters={"config": config})
```

### Injection Decorators
```python
# Service registration
@injectable
@service(IService, lifetime=Lifetime.SINGLETON)
@named_service("debug")
@auto_register

# Property injection
@inject_property
def dependency(self) -> IDependency:
    pass

# Method injection
@inject_method
def initialize(self, dep: IDependency):
    pass
```

---

*Usage guide completed on 2025-08-10 | Ready for implementation | Comprehensive developer reference*
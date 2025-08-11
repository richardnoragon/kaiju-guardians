# 📚 DIContainer API Reference
## Kaiju Guardians: Earth's Protectors - Complete API Documentation

> **Document Version**: 1.0  
> **API Version**: 1.0.0  
> **Date**: 2025-08-11  
> **Status**: Complete API Specification

---

## 📋 Overview

The DIContainer API provides a comprehensive, type-safe dependency injection system optimized for game development. This reference covers all public interfaces, classes, methods, and usage patterns.

### 🎯 Quick Start

```python
from kaiju_guardians.core import DIContainer, ContainerFactory, Lifetime

# Create a container
container = ContainerFactory.create_game_container()

# Register services
container.register_singleton(IAudioManager, AudioManager)
container.register_transient(IPuzzleElement, GravityStabilizer)

# Resolve services
audio_manager = container.resolve(IAudioManager)
puzzle_element = container.resolve(IPuzzleElement)
```

---

## 🔧 Core Interfaces

### IDIContainer

Primary dependency injection container interface providing service registration and resolution.

#### Registration Methods

##### `register(service_type, implementation_type=None, lifetime=Lifetime.TRANSIENT, name=None)`

Register a service with fluent configuration.

**Parameters:**
- `service_type: Type[T]` - The interface or base type being registered
- `implementation_type: Optional[Type[T]]` - The concrete implementation class
- `lifetime: Lifetime` - Service lifetime management strategy
- `name: Optional[str]` - Optional string identifier for named registration

**Returns:** `IRegistrationBuilder[T]` - Registration builder for fluent configuration

**Example:**
```python
# Basic registration
container.register(IAudioManager, AudioManager)

# With lifetime
container.register(IGameState, GameStateManager, Lifetime.SINGLETON)

# Named registration
container.register(ILogger, FileLogger, name="file_logger")

# Fluent configuration
container.register(IKaijuFactory, KaijuFactory)\
    .as_singleton()\
    .named("primary_factory")\
    .with_parameter("config_path", "/config/kaiju.json")
```

##### `register_singleton(service_type, implementation_type=None, name=None)`

Register a singleton service (shorthand for `register` with `Lifetime.SINGLETON`).

**Parameters:**
- `service_type: Type[T]` - The interface or base type being registered
- `implementation_type: Optional[Type[T]]` - The concrete implementation class
- `name: Optional[str]` - Optional string identifier

**Returns:** `IRegistrationBuilder[T]`

**Example:**
```python
# Singleton registration
container.register_singleton(IAudioManager, AudioManager)

# Self-registration (implementation_type defaults to service_type)
container.register_singleton(GameStateManager)

# Named singleton
container.register_singleton(IEventDispatcher, EventDispatcher, "main_dispatcher")
```

##### `register_transient(service_type, implementation_type=None, name=None)`

Register a transient service (new instance per resolution).

**Parameters:**
- `service_type: Type[T]` - The interface or base type being registered
- `implementation_type: Optional[Type[T]]` - The concrete implementation class
- `name: Optional[str]` - Optional string identifier

**Returns:** `IRegistrationBuilder[T]`

**Example:**
```python
# Transient registration
container.register_transient(IPuzzleElement, GravityStabilizer)

# Multiple implementations
container.register_transient(ICommand, MoveCommand, "move")
container.register_transient(ICommand, AttackCommand, "attack")
```

##### `register_scoped(service_type, implementation_type=None, name=None)`

Register a scoped service (one instance per scope).

**Parameters:**
- `service_type: Type[T]` - The interface or base type being registered
- `implementation_type: Optional[Type[T]]` - The concrete implementation class
- `name: Optional[str]` - Optional string identifier

**Returns:** `IRegistrationBuilder[T]`

**Example:**
```python
# Scoped registration
container.register_scoped(IGameSession, GameSession)

# Usage with scope
with container.create_scope() as scope:
    session1 = scope.resolve(IGameSession)
    session2 = scope.resolve(IGameSession)
    assert session1 is session2  # Same instance within scope
```

##### `register_factory(service_type, factory, lifetime=Lifetime.TRANSIENT, name=None)`

Register a service using a factory function.

**Parameters:**
- `service_type: Type[T]` - The interface or base type being registered
- `factory: Callable[[], T]` - Factory function to create service instances
- `lifetime: Lifetime` - Service lifetime management strategy
- `name: Optional[str]` - Optional string identifier

**Returns:** `IRegistrationBuilder[T]`

**Example:**
```python
# Factory registration
def create_audio_manager():
    config = load_audio_config()
    return AudioManager(config)

container.register_factory(IAudioManager, create_audio_manager, Lifetime.SINGLETON)

# Lambda factory
container.register_factory(
    IRandomGenerator,
    lambda: RandomGenerator(seed=time.time()),
    Lifetime.TRANSIENT
)

# Complex factory with dependencies
def create_character_factory():
    ability_factory = container.resolve(IAbilityFactory)
    progression_factory = container.resolve(IProgressionFactory)
    return KaijuFactory(ability_factory, progression_factory)

container.register_factory(IKaijuFactory, create_character_factory, Lifetime.SINGLETON)
```

##### `register_instance(service_type, instance, name=None)`

Register a pre-created instance.

**Parameters:**
- `service_type: Type[T]` - The interface or base type being registered
- `instance: T` - Pre-created instance to register
- `name: Optional[str]` - Optional string identifier

**Returns:** `IRegistrationBuilder[T]`

**Example:**
```python
# Instance registration
config = Configuration.load_from_file("game.config")
container.register_instance(IConfiguration, config)

# Named instance
logger = create_logger("game.log")
container.register_instance(ILogger, logger, "game_logger")
```

#### Resolution Methods

##### `resolve(service_type, name=None, parameters=None)`

Resolve a service instance.

**Parameters:**
- `service_type: Type[T]` - The type of service to resolve
- `name: Optional[str]` - Optional service name for named resolution
- `parameters: Optional[Dict[str, Any]]` - Optional parameters for service creation

**Returns:** `T` - An instance of the requested service type

**Raises:**
- `ServiceNotFoundException` - If service is not registered
- `CircularDependencyException` - If circular dependencies detected

**Example:**
```python
# Basic resolution
audio_manager = container.resolve(IAudioManager)

# Named resolution
file_logger = container.resolve(ILogger, "file_logger")

# Resolution with parameters
custom_service = container.resolve(ICustomService, parameters={
    "config_path": "/custom/path",
    "debug_mode": True
})
```

##### `try_resolve(service_type, name=None)`

Try to resolve a service, return None if not found.

**Parameters:**
- `service_type: Type[T]` - The type of service to resolve
- `name: Optional[str]` - Optional service name for named resolution

**Returns:** `Optional[T]` - Service instance or None if not found

**Example:**
```python
# Safe resolution
optional_service = container.try_resolve(IOptionalService)
if optional_service is not None:
    optional_service.do_something()

# Fallback pattern
logger = container.try_resolve(ILogger, "custom_logger")
if logger is None:
    logger = container.resolve(ILogger, "default_logger")
```

##### `resolve_all(service_type)`

Resolve all registered implementations of a service.

**Parameters:**
- `service_type: Type[T]` - The type of service to resolve

**Returns:** `List[T]` - List of all registered implementations

**Example:**
```python
# Register multiple implementations
container.register_transient(IEventHandler, AudioEventHandler, "audio")
container.register_transient(IEventHandler, UIEventHandler, "ui")
container.register_transient(IEventHandler, GameEventHandler, "game")

# Resolve all implementations
handlers = container.resolve_all(IEventHandler)
for handler in handlers:
    handler.handle(event)
```

##### `resolve_by_name(service_name)`

Resolve a service by string name.

**Parameters:**
- `service_name: str` - The string identifier of the service

**Returns:** `Any` - An instance of the named service

**Raises:**
- `ServiceNotFoundException` - If named service is not registered

**Example:**
```python
# Named resolution
main_dispatcher = container.resolve_by_name("main_dispatcher")
file_logger = container.resolve_by_name("file_logger")

# Dynamic resolution
service_name = get_service_name_from_config()
service = container.resolve_by_name(service_name)
```

#### Validation and Introspection

##### `is_registered(service_type, name=None)`

Check if a service is registered.

**Parameters:**
- `service_type: Type[T]` - The type of service to check
- `name: Optional[str]` - Optional service name

**Returns:** `bool` - True if service is registered, False otherwise

**Example:**
```python
# Check registration
if container.is_registered(IAudioManager):
    audio = container.resolve(IAudioManager)

# Check named registration
if container.is_registered(ILogger, "debug_logger"):
    debug_logger = container.resolve(ILogger, "debug_logger")
```

##### `validate_dependencies()`

Validate all registered dependencies.

**Returns:** `List[str]` - List of validation errors (empty if valid)

**Example:**
```python
# Validate container
errors = container.validate_dependencies()
if errors:
    print("Validation errors found:")
    for error in errors:
        print(f"  - {error}")
else:
    print("All dependencies are valid")
```

##### `get_registration_info(service_type, name=None)`

Get detailed registration information.

**Parameters:**
- `service_type: Type[T]` - The type of service to inspect
- `name: Optional[str]` - Optional service name

**Returns:** `Dict[str, Any]` - Dictionary containing registration details

**Example:**
```python
# Get registration info
info = container.get_registration_info(IAudioManager)
print(f"Service: {info['service_type']}")
print(f"Lifetime: {info['lifetime']}")
print(f"Registration time: {info['registration_time']}")
```

#### Scope Management

##### `create_scope(scope_id=None)`

Create a new service scope.

**Parameters:**
- `scope_id: Optional[str]` - Optional scope identifier

**Returns:** `IContainerScope` - A new container scope

**Example:**
```python
# Create and use scope
with container.create_scope() as scope:
    scoped_service = scope.resolve(IScopedService)
    # Scoped services automatically disposed at scope exit

# Named scope
game_scope = container.create_scope("game_session")
try:
    game_state = game_scope.resolve(IGameState)
    # ... use game state ...
finally:
    container.dispose_scope(game_scope)
```

##### `dispose_scope(scope)`

Dispose of a service scope.

**Parameters:**
- `scope: IContainerScope` - The scope to dispose

**Example:**
```python
# Manual scope management
scope = container.create_scope()
try:
    service = scope.resolve(IScopedService)
    # ... use service ...
finally:
    container.dispose_scope(scope)
```

#### Container Hierarchy

##### `create_child_container(name)`

Create a child container.

**Parameters:**
- `name: str` - Name for the child container

**Returns:** `IDIContainer` - New child container instance

**Example:**
```python
# Create child container
child = container.create_child_container("subsystem")

# Register services in child
child.register_singleton(ISubsystemService, SubsystemService)

# Child can resolve parent services
parent_service = child.resolve(IParentService)  # Resolves from parent
child_service = child.resolve(ISubsystemService)  # Resolves from child
```

##### `get_parent_container()`

Get the parent container.

**Returns:** `Optional[IDIContainer]` - Parent container or None if this is root

**Example:**
```python
# Check for parent
parent = child_container.get_parent_container()
if parent is not None:
    parent_service = parent.resolve(IParentService)
```

#### Performance and Diagnostics

##### `get_performance_stats()`

Get performance statistics.

**Returns:** `Dict[str, Any]` - Dictionary containing performance metrics

**Example:**
```python
# Get performance stats
stats = container.get_performance_stats()
print(f"Resolution count: {stats['resolution_count']}")
print(f"Average time: {stats['average_resolution_time_ns']}ns")
print(f"Active scopes: {stats['active_scopes']}")
```

##### `get_registered_services()`

Get list of all registered services.

**Returns:** `List[str]` - List of registered service type names

**Example:**
```python
# List all services
services = container.get_registered_services()
print("Registered services:")
for service in services:
    print(f"  - {service}")
```

##### `clear_cache()`

Clear internal caches.

**Example:**
```python
# Clear caches (useful for testing)
container.clear_cache()
```

---

## 🔧 Registration Builder API

### IRegistrationBuilder[T]

Fluent API for configuring service registrations with chainable methods.

#### Lifetime Configuration

##### `as_singleton()`

Configure service as singleton.

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `as_transient()`

Configure service as transient.

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `as_scoped()`

Configure service as scoped.

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

**Example:**
```python
# Lifetime configuration
container.register(IService, Service).as_singleton()
container.register(ITransientService, TransientService).as_transient()
container.register(IScopedService, ScopedService).as_scoped()
```

#### Naming and Identification

##### `named(name)`

Assign a name to the service.

**Parameters:**
- `name: str` - Service name for named resolution

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `tagged(*tags)`

Add tags for filtering.

**Parameters:**
- `*tags: str` - Tags to associate with the service

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

**Example:**
```python
# Naming and tagging
container.register(IService, Service)\
    .named("primary_service")\
    .tagged("core", "essential", "game")
```

#### Factory and Parameters

##### `using_factory(factory)`

Use a factory function.

**Parameters:**
- `factory: Callable[[], T]` - Factory function to create service instances

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `with_parameter(name, value)`

Add a parameter.

**Parameters:**
- `name: str` - Parameter name
- `value: Any` - Parameter value

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `with_parameters(**parameters)`

Add multiple parameters.

**Parameters:**
- `**parameters: Any` - Parameter name-value pairs

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

**Example:**
```python
# Factory and parameters
container.register(IService, Service)\
    .using_factory(lambda: Service(config="custom"))\
    .with_parameter("debug", True)\
    .with_parameters(timeout=30, retries=3)
```

#### Conditional Registration

##### `when(condition)`

Conditional registration.

**Parameters:**
- `condition: Callable[[], bool]` - Function that returns True if service should be used

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `when_injected_into(target_type)`

Register only for specific injection targets.

**Parameters:**
- `target_type: Type` - Type that this service should be injected into

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `unless(condition)`

Negative conditional registration.

**Parameters:**
- `condition: Callable[[], bool]` - Function that returns True if service should NOT be used

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

**Example:**
```python
# Conditional registration
container.register(IDebugService, DebugService)\
    .when(lambda: os.getenv("DEBUG") == "true")\
    .as_singleton()

container.register(IProductionService, ProductionService)\
    .unless(lambda: os.getenv("DEBUG") == "true")\
    .as_singleton()

container.register(ISpecialLogger, SpecialLogger)\
    .when_injected_into(CriticalSystem)
```

#### Advanced Features

##### `with_interceptor(interceptor_type)`

Add an interceptor.

**Parameters:**
- `interceptor_type: Type` - Interceptor type to apply

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `with_interceptors(*interceptor_types)`

Add multiple interceptors.

**Parameters:**
- `*interceptor_types: Type` - Interceptor types to apply

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `as_lazy()`

Enable lazy initialization.

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `with_lazy_proxy(proxy_type=None)`

Use lazy proxy.

**Parameters:**
- `proxy_type: Optional[Type]` - Optional proxy type to use

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

**Example:**
```python
# Advanced features
container.register(IExpensiveService, ExpensiveService)\
    .as_singleton()\
    .as_lazy()\
    .with_interceptor(LoggingInterceptor)\
    .with_interceptor(CachingInterceptor)
```

#### Validation

##### `with_constraint(constraint)`

Add type constraint.

**Parameters:**
- `constraint: Callable[[Type], bool]` - Function to validate type constraints

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

##### `validate_on_registration(validator)`

Add registration-time validation.

**Parameters:**
- `validator: Callable[[T], bool]` - Function to validate service instances

**Returns:** `IRegistrationBuilder[T]` - Self for method chaining

**Example:**
```python
# Validation
container.register(IValidatedService, ValidatedService)\
    .with_constraint(lambda t: issubclass(t, BaseService))\
    .validate_on_registration(lambda s: s.is_valid())
```

#### Finalization

##### `build()`

Build and register the service.

**Example:**
```python
# Explicit build
container.register(IService, Service)\
    .as_singleton()\
    .named("primary")\
    .build()

# Auto-build (build() called automatically if not chained)
container.register(IAutoService, AutoService).as_singleton()
```

---

## 🔧 Container Scope API

### IContainerScope

Service scope for scoped lifetime management with automatic cleanup.

#### Properties

##### `scope_id: str`

Get the unique scope identifier.

##### `is_disposed: bool`

Check if the scope is disposed.

#### Methods

##### `resolve(service_type, name=None)`

Resolve a service within this scope.

**Parameters:**
- `service_type: Type[T]` - The type of service to resolve
- `name: Optional[str]` - Optional service name for named resolution

**Returns:** `T` - Service instance within this scope

##### `dispose()`

Dispose the scope and all scoped services.

##### `get_scoped_services()`

Get list of services in this scope.

**Returns:** `List[str]` - List of service type names in this scope

**Example:**
```python
# Scope usage
with container.create_scope() as scope:
    print(f"Scope ID: {scope.scope_id}")
    
    # Resolve scoped services
    service1 = scope.resolve(IScopedService)
    service2 = scope.resolve(IScopedService)
    assert service1 is service2  # Same instance within scope
    
    # Check scope status
    assert not scope.is_disposed
    
    # List scoped services
    services = scope.get_scoped_services()
    print(f"Scoped services: {services}")

# Scope automatically disposed here
assert scope.is_disposed
```

---

## 🏭 Container Factory API

### ContainerFactory

Factory for creating specialized container instances with optimized configurations.

#### Static Methods

##### `create_default_container(name="default", configuration=None)`

Create a default container with standard configuration.

**Parameters:**
- `name: str` - Container name for identification
- `configuration: Optional[ContainerConfiguration]` - Optional container configuration

**Returns:** `IDIContainer` - New DIContainer instance with default configuration

##### `create_game_container(name="game", optimize_for_performance=True)`

Create a container optimized for game development.

**Parameters:**
- `name: str` - Container name for identification
- `optimize_for_performance: bool` - Enable performance optimizations

**Returns:** `IDIContainer` - New DIContainer instance optimized for game development

##### `create_test_container(name="test", enable_validation=True)`

Create a container optimized for testing.

**Parameters:**
- `name: str` - Container name for identification
- `enable_validation: bool` - Enable comprehensive validation

**Returns:** `IDIContainer` - New DIContainer instance optimized for testing

##### `create_character_container(parent=None)`

Create a specialized container for character system.

**Parameters:**
- `parent: Optional[IDIContainer]` - Optional parent container

**Returns:** `IDIContainer` - New DIContainer instance specialized for character system

##### `create_puzzle_container(parent=None)`

Create a specialized container for puzzle system.

**Parameters:**
- `parent: Optional[IDIContainer]` - Optional parent container

**Returns:** `IDIContainer` - New DIContainer instance specialized for puzzle system

**Example:**
```python
# Create different container types
default_container = ContainerFactory.create_default_container()
game_container = ContainerFactory.create_game_container("main_game")
test_container = ContainerFactory.create_test_container("unit_tests")

# Create specialized containers
character_container = ContainerFactory.create_character_container(game_container)
puzzle_container = ContainerFactory.create_puzzle_container(game_container)
```

---

## ⚙️ Configuration API

### ContainerConfiguration

Configuration options for DIContainer behavior and optimization.

#### Class Methods

##### `create_default()`

Create default configuration for general use.

**Returns:** `ContainerConfiguration`

##### `create_game_optimized()`

Create configuration optimized for game development.

**Returns:** `ContainerConfiguration`

##### `create_test_optimized()`

Create configuration optimized for testing.

**Returns:** `ContainerConfiguration`

**Example:**
```python
# Use predefined configurations
default_config = ContainerConfiguration.create_default()
game_config = ContainerConfiguration.create_game_optimized()
test_config = ContainerConfiguration.create_test_optimized()

# Create container with custom configuration
container = DIContainer("custom", configuration=game_config)

# Modify configuration
custom_config = ContainerConfiguration.create_game_optimized()
custom_config.cache_size_limit = 50000
custom_config.enable_debug_logging = True

container = DIContainer("custom", configuration=custom_config)
```

---

## 🚨 Exception Handling

### Exception Hierarchy

All DIContainer exceptions inherit from `DIContainerException`.

#### ServiceNotFoundException

Raised when a requested service is not registered.

**Attributes:**
- `service_type: Type` - The service type that was not found
- `container_name: str` - Name of the container

#### CircularDependencyException

Raised when circular dependencies are detected.

**Attributes:**
- `dependency_chain: List[Type]` - The circular dependency chain

#### ServiceRegistrationException

Raised when service registration fails.

#### ServiceResolutionException

Raised when service resolution fails.

#### ContainerDisposedException

Raised when attempting to use a disposed container.

**Attributes:**
- `container_name: str` - Name of the disposed container

#### ScopeDisposedException

Raised when attempting to use a disposed scope.

**Attributes:**
- `scope_id: str` - ID of the disposed scope

**Example:**
```python
try:
    service = container.resolve(IUnregisteredService)
except ServiceNotFoundException as e:
    print(f"Service {e.service_type.__name__} not found in {e.container_name}")

try:
    # This would create a circular dependency
    container.register(IServiceA, ServiceA)  # ServiceA depends on IServiceB
    container.register(IServiceB, ServiceB)  # ServiceB depends on IServiceA
    service = container.resolve(IServiceA)
except CircularDependencyException as e:
    print(f"Circular dependency: {' -> '.join(t.__name__ for t in e.dependency_chain)}")
```

---

## 📊 Performance Monitoring API

### PerformanceMonitor

Performance monitoring and diagnostics for the DI container.

#### Methods

##### `record_resolution(service_type, resolution_time_ns, success=True, error=None)`

Record a service resolution operation.

##### `get_service_metrics(service_type)`

Get metrics for a specific service type.

**Returns:** `Optional[ResolutionMetrics]`

##### `get_all_metrics()`

Get metrics for all service types.

**Returns:** `Dict[Type, ResolutionMetrics]`

##### `get_statistics()`

Get comprehensive performance statistics.

**Returns:** `Dict[str, Any]`

##### `get_top_services_by_usage(limit=10)`

Get the most frequently resolved services.

**Returns:** `List[ResolutionMetrics]`

##### `get_slowest_services(limit=10)`

Get the slowest services by average resolution time.

**Returns:** `List[ResolutionMetrics]`

**Example:**
```python
# Get performance statistics
stats = container.get_performance_stats()
monitor_stats = stats.get('performance_monitor', {})

print(f"Total resolutions: {monitor_stats.get('total_resolutions', 0)}")
print(f"Success rate: {monitor_stats.get('success_rate', 0):.2%}")
print(f"Average time: {monitor_stats.get('average_resolution_time_ns', 0):.1f}ns")

# Get top services
if 'performance_monitor' in stats:
    monitor = container._performance_monitor
    top_services = monitor.get_top_services_by_usage(5)
    print("Top 5 most used services:")
    for metrics in top_services:
        print(f"  {metrics.service_type.__name__}: {metrics.resolution_count} resolutions")
```

---

## 🎮 Game Development Patterns

### Character System Integration

```python
# Setup character system
def setup_character_system(container: IDIContainer) -> None:
    # Register character factories
    container.register_singleton(IKaijuFactory, KaijuFactory)
    container.register_singleton(IAbilityFactory, AbilityFactory)
    
    # Register character implementations
    container.register_transient(IGodzilla, Godzilla)
    container.register_transient(IKong, Kong)
    container.register_transient(ISuko, Suko)
    
    # Register with dependencies
    container.register_scoped(ICharacterController, CharacterController)

# Usage
setup_character_system(container)
kaiju_factory = container.resolve(IKaijuFactory)
godzilla = kaiju_factory.create_godzilla(level=5)
```

### Puzzle System Integration

```python
# Setup puzzle system (integrates with TypeScript implementation)
def setup_puzzle_system(container: IDIContainer) -> None:
    # Register bridge to TypeScript puzzle factory
    container.register_singleton(IPuzzleFactory, PuzzleFactoryBridge)
    container.register_singleton(IElementFactory, ElementFactoryBridge)
    
    # Register puzzle implementations
    container.register_transient(IGravityCollapsePuzzle, GravityCollapsePuzzle)
    container.register_transient(ITemporalDistortionPuzzle, TemporalDistortionPuzzle)

# Usage
setup_puzzle_system(container)
puzzle_factory = container.resolve(IPuzzleFactory)
gravity_puzzle = puzzle_factory.create_gravity_collapse_puzzle(difficulty=DifficultyLevel.MEDIUM)
```

### Event System Integration

```python
# Setup event system
def setup_event_system(container: IDIContainer) -> None:
    # Register event dispatcher (hybrid Python/TypeScript)
    container.register_singleton(IEventDispatcher, EventDispatcher)
    container.register_singleton(IEventBus, EventBus)
    
    # Register event handlers
    container.register_transient(IEventHandler, CharacterEventHandler, "character")
    container.register_transient(IEventHandler, PuzzleEventHandler, "puzzle")

# Usage
setup_event_system(container)
event_dispatcher = container.resolve(IEventDispatcher)
event_dispatcher.dispatch(CharacterMovedEvent(character_id="godzilla", position=(10, 5)))
```

---

## 🔗 Integration Examples

### Complete Application Setup

```python
def setup_application() -> IDIContainer:
    """Setup the main application container."""
    
    # Create main container
    container = ContainerFactory.create_game_container("main")
    
    # Setup core systems
    setup_character_system(container)
    setup_puzzle_system(container)
    setup_event_system(container)
    
    # Register game state management
    container.register_scoped(IGameStateManager, GameStateManager)
    
    # Register audio system
    container.register_singleton(IAudioManager, AudioManager)
    
    # Validate all dependencies
    errors = container.validate_dependencies()
    if errors:
        raise ContainerException(f"Dependency validation failed: {errors}")
    
    return container

# Application startup
def main():
    container = setup_application()
    
    # Create game session scope
    with container.create_scope("game_session") as scope:
        # Resolve main game components
        game_state = scope.resolve(IGameStateManager)
        character_controller = scope.resolve(ICharacterController)
        puzzle_manager = scope.resolve(IPuzzleManager)
        
        # Start game loop
        game_loop = GameLoop(game_state, character_controller, puzzle_manager)
        game_loop.run()

if __name__ == "__main__":
    main()
```

---

*API Reference completed on 2025-08-11 | Version 1.0.0 | Ready for implementation*
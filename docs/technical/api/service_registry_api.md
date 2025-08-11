# ServiceRegistry API Documentation
## Kaiju Guardians: Earth's Protectors - Dependency Injection System

> **API Version**: 1.0.0  
> **Last Updated**: 2025-08-10  
> **Module**: `src.kaiju_guardians.core.dependency_injection`

---

## 📋 Overview

The ServiceRegistry provides a comprehensive dependency injection system optimized for game development. It supports multiple service lifecycles, thread-safe operations, and high-performance service resolution.

### Key Features

- **Multiple Lifecycles**: Singleton, Transient, and Scoped service management
- **Thread Safety**: Lock-free operations with atomic updates
- **Type Safety**: Full type hint support with generic type parameters
- **Performance**: Sub-10ns service resolution for cached singletons
- **Factory Support**: Complex service creation with factory methods
- **Monitoring**: Comprehensive performance and diagnostic statistics

---

## 🏗️ Core Classes

### ServiceRegistry

The main dependency injection container providing service registration and resolution.

```python
class ServiceRegistry:
    """High-performance dependency injection service registry."""
```

#### Constructor

```python
def __init__(self) -> None
```

**Description**: Initialize a new ServiceRegistry instance with empty service containers and performance monitoring.

**Parameters**: None

**Example**:
```python
registry = ServiceRegistry()
```

---

#### Registration Methods

##### register_singleton

```python
def register_singleton(
    self, 
    service_type: Type[T], 
    implementation_type: Type[T],
    service_name: Optional[str] = None
) -> None
```

**Description**: Register a service with singleton lifecycle. Creates one shared instance across all resolution requests.

**Parameters**:
- `service_type` (Type[T]): The interface or base type being registered
- `implementation_type` (Type[T]): The concrete implementation class
- `service_name` (Optional[str]): Optional string identifier for named registration

**Raises**:
- `ServiceRegistrationError`: If registration parameters are invalid

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1) registration time

**Example**:
```python
from typing import Protocol

class IAudioManager(Protocol):
    def play_sound(self, sound_name: str) -> None: ...

class AudioManager:
    def play_sound(self, sound_name: str) -> None:
        print(f"Playing: {sound_name}")

registry.register_singleton(IAudioManager, AudioManager)
registry.register_singleton(IAudioManager, AudioManager, "main_audio")
```

##### register_transient

```python
def register_transient(
    self, 
    service_type: Type[T], 
    implementation_type: Type[T],
    service_name: Optional[str] = None
) -> None
```

**Description**: Register a service with transient lifecycle. Creates a new instance for each resolution request.

**Parameters**:
- `service_type` (Type[T]): The interface or base type being registered
- `implementation_type` (Type[T]): The concrete implementation class
- `service_name` (Optional[str]): Optional string identifier for named registration

**Raises**:
- `ServiceRegistrationError`: If registration parameters are invalid

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1) registration time

**Example**:
```python
class IPuzzleElement(Protocol):
    def interact(self) -> bool: ...

class GravityStabilizer:
    def interact(self) -> bool:
        return True

registry.register_transient(IPuzzleElement, GravityStabilizer)
```

##### register_scoped

```python
def register_scoped(
    self, 
    service_type: Type[T], 
    implementation_type: Type[T],
    service_name: Optional[str] = None
) -> None
```

**Description**: Register a service with scoped lifecycle. Creates one instance per scope, shared within that scope.

**Parameters**:
- `service_type` (Type[T]): The interface or base type being registered
- `implementation_type` (Type[T]): The concrete implementation class
- `service_name` (Optional[str]): Optional string identifier for named registration

**Raises**:
- `ServiceRegistrationError`: If registration parameters are invalid

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1) registration time

**Example**:
```python
class IGameState(Protocol):
    def save(self) -> bool: ...

class GameStateManager:
    def save(self) -> bool:
        return True

registry.register_scoped(IGameState, GameStateManager)

# Usage with scope
with registry.create_scope() as scope:
    state1 = registry.resolve(IGameState)
    state2 = registry.resolve(IGameState)
    assert state1 is state2  # Same instance within scope
```

##### register_factory

```python
def register_factory(
    self, 
    service_type: Type[T],
    factory_func: Callable[[], T],
    lifetime: ServiceLifetime = ServiceLifetime.TRANSIENT,
    service_name: Optional[str] = None
) -> None
```

**Description**: Register a service using a factory function for complex initialization logic.

**Parameters**:
- `service_type` (Type[T]): The interface or base type being registered
- `factory_func` (Callable[[], T]): Function that creates and returns service instances
- `lifetime` (ServiceLifetime): Service lifecycle management strategy
- `service_name` (Optional[str]): Optional string identifier for named registration

**Raises**:
- `ServiceRegistrationError`: If registration parameters are invalid

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1) registration time

**Example**:
```python
def create_audio_manager():
    config = load_audio_config()
    return AudioManager(config)

registry.register_factory(
    IAudioManager, 
    create_audio_manager,
    ServiceLifetime.SINGLETON
)
```

---

#### Resolution Methods

##### resolve

```python
def resolve(self, service_type: Type[T]) -> T
```

**Description**: Resolve a service instance by type with automatic dependency injection.

**Parameters**:
- `service_type` (Type[T]): The type of service to resolve

**Returns**:
- `T`: An instance of the requested service type

**Raises**:
- `ServiceResolutionError`: If service is not registered
- `CircularDependencyError`: If circular dependencies detected

**Thread Safety**: ✅ Thread-safe with lock-free reads

**Performance**: 
- Singleton (cached): < 10ns
- Singleton (first): < 100ns  
- Transient: < 50ns
- Scoped: < 20ns

**Example**:
```python
audio_manager = registry.resolve(IAudioManager)
puzzle_factory = registry.resolve(IPuzzleFactory)
```

##### resolve_by_name

```python
def resolve_by_name(self, service_name: str) -> Any
```

**Description**: Resolve a service instance by string name identifier.

**Parameters**:
- `service_name` (str): The string identifier of the service

**Returns**:
- `Any`: An instance of the named service

**Raises**:
- `ServiceResolutionError`: If named service is not registered

**Thread Safety**: ✅ Thread-safe

**Performance**: Similar to type-based resolution

**Example**:
```python
dispatcher = registry.resolve_by_name("main_dispatcher")
command = registry.resolve_by_name("move_command")
```

---

#### Scope Management

##### create_scope

```python
def create_scope(self, scope_id: Optional[str] = None) -> ServiceScope
```

**Description**: Create a new service scope for scoped lifecycle management.

**Parameters**:
- `scope_id` (Optional[str]): Optional identifier for the scope

**Returns**:
- `ServiceScope`: A new ServiceScope instance

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1) scope creation

**Example**:
```python
with registry.create_scope("game_session") as scope:
    game_state = registry.resolve(IGameState)
    # Scoped services automatically disposed at scope exit
```

##### dispose_scope

```python
def dispose_scope(self, scope: ServiceScope) -> None
```

**Description**: Dispose of a service scope and clean up resources.

**Parameters**:
- `scope` (ServiceScope): The scope to dispose

**Thread Safety**: ✅ Thread-safe

**Performance**: O(n) where n is number of scoped services

---

#### Monitoring and Diagnostics

##### get_service_statistics

```python
def get_service_statistics(self) -> ServiceStats
```

**Description**: Get comprehensive performance and diagnostic statistics.

**Returns**:
- `ServiceStats`: Object with detailed metrics

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1) for most metrics

**Example**:
```python
stats = registry.get_service_statistics()
print(f"Resolution count: {stats.resolution_count}")
print(f"Average time: {stats.average_resolution_time_ns}ns")
print(f"Cache hit rate: {stats.cache_hit_rate:.1%}")
```

---

### ServiceDescriptor

Metadata container for registered services.

```python
@dataclass
class ServiceDescriptor:
    """Comprehensive metadata for registered services."""
```

#### Attributes

- `service_type` (Type[Any]): The interface or base type being registered
- `implementation_type` (Optional[Type[Any]]): The concrete implementation class
- `lifetime` (ServiceLifetime): Service lifecycle management strategy
- `factory_func` (Optional[Callable[[], Any]]): Optional factory function
- `service_name` (Optional[str]): Optional string identifier
- `dependencies` (List[Type[Any]]): List of dependency types for automatic resolution
- `singleton_instance` (Optional[Any]): Cached singleton instance (internal)
- `creation_count` (int): Number of times service has been instantiated
- `last_accessed` (float): Timestamp of last service resolution

#### Constructor

```python
def __init__(
    self,
    service_type: Type[Any],
    implementation_type: Optional[Type[Any]] = None,
    lifetime: ServiceLifetime = ServiceLifetime.TRANSIENT,
    factory_func: Optional[Callable[[], Any]] = None,
    service_name: Optional[str] = None,
    dependencies: List[Type[Any]] = None
)
```

**Validation Rules**:
- Must have either `implementation_type` or `factory_func`, but not both
- Dependencies are automatically extracted from constructor type hints
- Invalid configurations raise `ServiceRegistrationError`

---

### ServiceLifetime

Enumeration defining service lifecycle strategies.

```python
class ServiceLifetime(Enum):
    """Service lifecycle management strategies."""
    SINGLETON = auto()  # Single instance shared across application
    TRANSIENT = auto()  # New instance for each resolution
    SCOPED = auto()     # Single instance per scope
```

---

### ServiceScope

Manages scoped service instances with automatic cleanup.

```python
class ServiceScope:
    """Manages scoped service instances with automatic cleanup."""
```

#### Methods

##### get_service

```python
def get_service(self, service_type: Type[T], factory: Callable[[], T]) -> T
```

**Description**: Get or create a scoped service instance.

**Parameters**:
- `service_type` (Type[T]): The type of service to retrieve
- `factory` (Callable[[], T]): Factory function to create service if not cached

**Returns**:
- `T`: The scoped service instance

**Raises**:
- `RuntimeError`: If the scope has been disposed

##### dispose

```python
def dispose(self) -> None
```

**Description**: Dispose of all scoped services and clean up resources.

**Behavior**:
- Calls `dispose()` method on services that implement it
- Marks scope as disposed to prevent further use
- Services disposed in reverse creation order

#### Properties

- `scope_id` (str): Unique identifier for this scope
- `is_disposed` (bool): Whether this scope has been disposed

#### Context Manager Support

```python
with registry.create_scope() as scope:
    # Use scoped services
    pass  # Automatic disposal on exit
```

---

### ServiceStats

Performance and diagnostic statistics container.

```python
@dataclass
class ServiceStats:
    """Performance and diagnostic statistics for ServiceRegistry."""
```

#### Attributes

- `total_services` (int): Total number of registered services
- `singleton_count` (int): Number of singleton services
- `transient_count` (int): Number of transient services  
- `scoped_count` (int): Number of scoped services
- `resolution_count` (int): Total service resolutions performed
- `average_resolution_time_ns` (float): Average resolution time in nanoseconds
- `memory_usage_bytes` (int): Estimated memory usage in bytes
- `active_scopes` (int): Number of currently active scopes
- `circular_dependency_errors` (int): Number of circular dependency errors
- `cache_hit_rate` (float): Cache hit rate for singleton services (0.0-1.0)

#### Methods

##### __str__

```python
def __str__(self) -> str
```

**Returns**: Human-readable statistics summary

**Example Output**:
```
ServiceRegistry Stats:
  Services: 15 (S:5, T:8, Sc:2)
  Resolutions: 1247 (avg: 8.3ns)
  Memory: 12.4KB
  Active Scopes: 2
  Cache Hit Rate: 94.2%
  Errors: 0 circular deps
```

---

### ConcurrentServiceContainer

High-performance concurrent container for service storage.

```python
class ConcurrentServiceContainer:
    """High-performance concurrent container with lock-free reads."""
```

#### Key Features

- **Lock-free reads**: Maximum performance for service resolution
- **Copy-on-write**: Thread-safe modifications
- **Atomic operations**: Consistent state across threads
- **Performance monitoring**: Read/write operation statistics

#### Methods

##### get

```python
def get(self, key: Any, default: Any = None) -> Any
```

**Description**: Thread-safe get operation with lock-free reads.

**Performance**: O(1) average case, lock-free

##### set

```python
def set(self, key: Any, value: Any) -> None
```

**Description**: Thread-safe set operation with copy-on-write semantics.

**Performance**: O(n) where n is container size (due to copy)

##### contains

```python
def contains(self, key: Any) -> bool
```

**Description**: Thread-safe containment check.

**Performance**: O(1) average case, lock-free

---

## 🚨 Exception Classes

### ServiceRegistrationError

```python
class ServiceRegistrationError(Exception):
    """Raised when service registration fails due to invalid configuration."""
```

**Common Causes**:
- Missing both implementation_type and factory_func
- Providing both implementation_type and factory_func
- Invalid type parameters

### ServiceResolutionError

```python
class ServiceResolutionError(Exception):
    """Raised when service resolution fails."""
```

**Common Causes**:
- Service not registered
- Scoped service without active scope
- Factory function errors
- Constructor dependency errors

### CircularDependencyError

```python
class CircularDependencyError(ServiceResolutionError):
    """Raised when circular dependencies are detected."""
```

**Detection**: Automatic during service resolution using per-thread resolution stacks

---

## 🔧 Utility Functions

### get_current_scope

```python
def get_current_scope() -> Optional[ServiceScope]
```

**Description**: Get the current service scope for this thread.

**Returns**: Current ServiceScope or None if no active scope

**Thread Safety**: ✅ Thread-local storage

### set_current_scope

```python
def set_current_scope(scope: Optional[ServiceScope]) -> None
```

**Description**: Set the current service scope for this thread.

**Parameters**:
- `scope` (Optional[ServiceScope]): Scope to set as current, or None to clear

**Thread Safety**: ✅ Thread-local storage

---

## 📊 Performance Characteristics

### Resolution Performance Targets

| Operation | Target Time | Concurrency |
|-----------|-------------|-------------|
| Singleton (cached) | < 10ns | 1000+ threads |
| Singleton (first) | < 100ns | Thread-safe |
| Transient | < 50ns | Lock-free |
| Scoped | < 20ns | Per-thread |
| Factory | < 200ns | Depends on factory |

### Memory Management

- **Weak References**: Prevent circular dependencies
- **Automatic Cleanup**: Scoped services auto-dispose
- **Copy-on-Write**: Minimal memory overhead for concurrent access
- **Object Pooling**: Planned for future versions

### Scalability

- **Horizontal**: Multiple registry instances
- **Vertical**: Optimized for high-frequency resolution
- **Concurrent**: Lock-free reads, minimal write contention

---

## 🎯 Usage Patterns

### Basic Registration and Resolution

```python
# Create registry
registry = ServiceRegistry()

# Register services
registry.register_singleton(IAudioManager, AudioManager)
registry.register_transient(IPuzzleElement, GravityStabilizer)

# Resolve services
audio = registry.resolve(IAudioManager)
puzzle = registry.resolve(IPuzzleElement)
```

### Dependency Injection

```python
class CharacterFactory:
    def __init__(self, audio_manager: IAudioManager, event_dispatcher: IEventDispatcher):
        self.audio_manager = audio_manager
        self.event_dispatcher = event_dispatcher

# Register dependencies first
registry.register_singleton(IAudioManager, AudioManager)
registry.register_singleton(IEventDispatcher, EventDispatcher)
registry.register_transient(ICharacterFactory, CharacterFactory)

# Dependencies automatically injected
factory = registry.resolve(ICharacterFactory)
```

### Scoped Services

```python
# Register scoped service
registry.register_scoped(IGameSession, GameSession)

# Use within scope
with registry.create_scope("level_1") as scope:
    session1 = registry.resolve(IGameSession)
    session2 = registry.resolve(IGameSession)
    assert session1 is session2  # Same instance within scope
# Automatic cleanup on scope exit
```

### Factory Methods

```python
def create_complex_service():
    config = load_configuration()
    dependencies = [registry.resolve(dep) for dep in get_dependencies()]
    return ComplexService(config, *dependencies)

registry.register_factory(
    IComplexService,
    create_complex_service,
    ServiceLifetime.SINGLETON
)
```

### Performance Monitoring

```python
# Get statistics
stats = registry.get_service_statistics()

# Monitor performance
if stats.average_resolution_time_ns > 100:
    print("Performance degradation detected")

# Check cache efficiency
if stats.cache_hit_rate < 0.8:
    print("Low cache hit rate - consider singleton services")
```

---

## 🔍 Debugging and Troubleshooting

### Common Issues

1. **CircularDependencyError**
   - **Cause**: Service A depends on Service B which depends on Service A
   - **Solution**: Refactor dependencies or use factory methods

2. **ServiceResolutionError: Service not registered**
   - **Cause**: Attempting to resolve unregistered service
   - **Solution**: Ensure service is registered before resolution

3. **Scoped service without active scope**
   - **Cause**: Resolving scoped service outside of scope
   - **Solution**: Create scope before resolving scoped services

### Performance Debugging

```python
# Enable detailed logging
import logging
logging.getLogger('src.kaiju_guardians.core.dependency_injection').setLevel(logging.DEBUG)

# Monitor statistics
stats = registry.get_service_statistics()
print(stats)  # Detailed performance metrics
```

### Memory Debugging

```python
# Check for memory leaks
initial_memory = stats.memory_usage_bytes

# Perform operations
for _ in range(1000):
    service = registry.resolve(ITransientService)

final_memory = registry.get_service_statistics().memory_usage_bytes
if final_memory > initial_memory * 2:
    print("Potential memory leak detected")
```

---

*API Documentation generated on 2025-08-10 | ServiceRegistry v1.0.0*
# 🔧 DIContainer Troubleshooting Guide
## Kaiju Guardians: Earth's Protectors - Dependency Injection Problem Solving

> **Document Version**: 1.0  
> **Creation Date**: 2025-08-11  
> **Status**: Complete Troubleshooting Reference  
> **Audience**: Game Developers, System Administrators, QA Engineers

---

## 📋 Table of Contents

1. [Quick Diagnostic Checklist](#-quick-diagnostic-checklist)
2. [Common Error Messages](#-common-error-messages)
3. [Registration Issues](#-registration-issues)
4. [Resolution Problems](#-resolution-problems)
5. [Performance Issues](#-performance-issues)
6. [Memory and Resource Problems](#-memory-and-resource-problems)
7. [Threading and Concurrency Issues](#-threading-and-concurrency-issues)
8. [Integration Problems](#-integration-problems)
9. [Debugging Tools and Techniques](#-debugging-tools-and-techniques)
10. [Emergency Recovery Procedures](#-emergency-recovery-procedures)

---

## 🚨 Quick Diagnostic Checklist

When encountering DIContainer issues, run through this checklist first:

### ✅ Basic Health Check
```python
# 1. Container health check
container = DIContainer()
health_status = container.get_health_status()
print(f"Container healthy: {health_status.is_healthy}")
print(f"Error count: {health_status.error_count}")

# 2. Registration validation
validation_result = container.validate_registrations()
if not validation_result.is_valid:
    print("Registration issues found:")
    for error in validation_result.errors:
        print(f"  - {error}")

# 3. Dependency graph check
dependency_issues = container.analyze_dependency_graph()
if dependency_issues:
    print("Dependency issues:")
    for issue in dependency_issues:
        print(f"  - {issue}")
```

### 🔍 Quick Resolution Test
```python
# Test basic resolution
try:
    # Test singleton resolution
    config = container.resolve(IConfiguration)
    print("✅ Configuration resolution: OK")
    
    # Test transient resolution
    puzzle = container.resolve(IPuzzle)
    print("✅ Puzzle resolution: OK")
    
    # Test factory resolution
    character_factory = container.resolve(ICharacterFactory)
    print("✅ Character factory resolution: OK")
    
except Exception as e:
    print(f"❌ Resolution failed: {e}")
```

---

## 🚫 Common Error Messages

### 1. ServiceNotRegisteredException

**Error Message**: `ServiceNotRegisteredException: Service 'ICharacterFactory' is not registered in the container.`

**Cause**: The requested service interface has not been registered with the container.

**Solutions**:
```python
# ❌ Problem: Service not registered
character_factory = container.resolve(ICharacterFactory)  # Throws exception

# ✅ Solution 1: Register the service
container.register(ICharacterFactory, CharacterFactory)
character_factory = container.resolve(ICharacterFactory)

# ✅ Solution 2: Use optional resolution
character_factory = container.try_resolve(ICharacterFactory)
if character_factory is None:
    print("Character factory not available, using fallback")
    character_factory = DefaultCharacterFactory()

# ✅ Solution 3: Check registration before resolving
if container.is_registered(ICharacterFactory):
    character_factory = container.resolve(ICharacterFactory)
else:
    print("Character factory not registered")
```

### 2. CircularDependencyException

**Error Message**: `CircularDependencyException: Circular dependency detected: ServiceA -> ServiceB -> ServiceA`

**Cause**: Two or more services depend on each other, creating a circular reference.

**Solutions**:
```python
# ❌ Problem: Circular dependency
class ServiceA:
    def __init__(self, service_b: IServiceB):
        self.service_b = service_b

class ServiceB:
    def __init__(self, service_a: IServiceA):
        self.service_a = service_a

# ✅ Solution 1: Use lazy injection
class ServiceA:
    def __init__(self, service_b_factory: Callable[[], IServiceB]):
        self._service_b_factory = service_b_factory
        self._service_b = None
    
    @property
    def service_b(self) -> IServiceB:
        if self._service_b is None:
            self._service_b = self._service_b_factory()
        return self._service_b

# Register with factory
container.register_factory(
    IServiceB,
    lambda: container.resolve(IServiceB)
)

# ✅ Solution 2: Use event-driven communication
class ServiceA:
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
    
    def notify_service_b(self, data):
        self.event_dispatcher.dispatch(ServiceBEvent(data))

# ✅ Solution 3: Refactor to remove circular dependency
class SharedService:
    def __init__(self):
        self.shared_data = {}

class ServiceA:
    def __init__(self, shared_service: ISharedService):
        self.shared_service = shared_service

class ServiceB:
    def __init__(self, shared_service: ISharedService):
        self.shared_service = shared_service
```

### 3. LifetimeMismatchException

**Error Message**: `LifetimeMismatchException: Singleton service 'GameState' cannot depend on transient service 'TemporaryData'`

**Cause**: A longer-lived service (singleton) depends on a shorter-lived service (transient).

**Solutions**:
```python
# ❌ Problem: Lifetime mismatch
@singleton
class GameState:
    def __init__(self, temp_data: ITemporaryData):  # Transient service
        self.temp_data = temp_data  # Will always be the same instance!

# ✅ Solution 1: Use factory injection
@singleton
class GameState:
    def __init__(self, temp_data_factory: Callable[[], ITemporaryData]):
        self.temp_data_factory = temp_data_factory
    
    def get_temp_data(self) -> ITemporaryData:
        return self.temp_data_factory()  # New instance each time

# ✅ Solution 2: Change lifetime to match
@singleton
class GameState:
    def __init__(self, temp_data: ITemporaryData):  # Now also singleton
        self.temp_data = temp_data

container.register_singleton(ITemporaryData, TemporaryData)

# ✅ Solution 3: Use scoped lifetime
@scoped
class GameState:
    def __init__(self, temp_data: ITemporaryData):  # Both scoped
        self.temp_data = temp_data
```

### 4. ContainerDisposedException

**Error Message**: `ContainerDisposedException: Cannot resolve services from a disposed container.`

**Cause**: Attempting to use a container or scope that has been disposed.

**Solutions**:
```python
# ❌ Problem: Using disposed container
with container.create_scope() as scope:
    service = scope.resolve(IService)

# Scope is disposed here
service.do_something()  # May fail if service references disposed scope

# ✅ Solution 1: Proper scope management
class GameSession:
    def __init__(self, container: DIContainer):
        self.container = container
        self.scope = None
        self.services = {}
    
    def start_session(self):
        self.scope = self.container.create_scope()
        self.services['player'] = self.scope.resolve(IPlayerService)
        self.services['game_state'] = self.scope.resolve(IGameState)
    
    def end_session(self):
        self.services.clear()
        if self.scope:
            self.scope.dispose()
            self.scope = None

# ✅ Solution 2: Check disposal status
if not container.is_disposed:
    service = container.resolve(IService)
else:
    print("Container is disposed, cannot resolve services")
```

### 5. TypeResolutionException

**Error Message**: `TypeResolutionException: Cannot resolve type 'List[IPuzzle]' - collection types require explicit registration.`

**Cause**: Attempting to resolve collection types without proper registration.

**Solutions**:
```python
# ❌ Problem: Unregistered collection type
puzzles = container.resolve(List[IPuzzle])  # Fails

# ✅ Solution 1: Register collection explicitly
container.register_collection(IPuzzle, [
    GravityCollapsePuzzle,
    TemporalDistortionPuzzle,
    LightSingularityPuzzle
])
puzzles = container.resolve(List[IPuzzle])

# ✅ Solution 2: Use resolve_all
container.register(IPuzzle, GravityCollapsePuzzle, name="gravity")
container.register(IPuzzle, TemporalDistortionPuzzle, name="temporal")
puzzles = container.resolve_all(IPuzzle)

# ✅ Solution 3: Register factory for collection
container.register_factory(
    List[IPuzzle],
    lambda c: [
        c.resolve(IPuzzle, name="gravity"),
        c.resolve(IPuzzle, name="temporal"),
        c.resolve(IPuzzle, name="light")
    ]
)
```

---

## 📝 Registration Issues

### Problem: Duplicate Registration

**Symptoms**: Services being overwritten or unexpected implementations being resolved.

**Diagnosis**:
```python
# Check for duplicate registrations
registrations = container.get_registrations(IService)
if len(registrations) > 1:
    print(f"Multiple registrations found for {IService.__name__}:")
    for reg in registrations:
        print(f"  - {reg.implementation_type.__name__} (lifetime: {reg.lifetime})")
```

**Solutions**:
```python
# ✅ Solution 1: Use named registrations
container.register(IPuzzle, GravityCollapsePuzzle, name="gravity_collapse")
container.register(IPuzzle, TemporalDistortionPuzzle, name="temporal_distortion")

# ✅ Solution 2: Check before registering
if not container.is_registered(IService):
    container.register(IService, ServiceImplementation)

# ✅ Solution 3: Use replace registration
container.replace_registration(IService, NewServiceImplementation)
```

### Problem: Generic Type Registration

**Symptoms**: Generic types not resolving correctly or type safety issues.

**Solutions**:
```python
# ❌ Problem: Generic type registration
container.register(IRepository, Repository)  # Loses generic type info

# ✅ Solution 1: Explicit generic registration
container.register(IRepository[Character], CharacterRepository)
container.register(IRepository[Puzzle], PuzzleRepository)

# ✅ Solution 2: Factory-based generic registration
def create_repository(entity_type: Type[T]) -> IRepository[T]:
    if entity_type == Character:
        return CharacterRepository()
    elif entity_type == Puzzle:
        return PuzzleRepository()
    else:
        return GenericRepository(entity_type)

container.register_factory(IRepository, create_repository)
```

### Problem: Interface vs Implementation Registration

**Symptoms**: Type resolution errors or inability to mock services in tests.

**Solutions**:
```python
# ❌ Problem: Registering implementation directly
container.register(CharacterFactory)  # No interface

# ✅ Solution: Always use interfaces
container.register(ICharacterFactory, CharacterFactory)

# ✅ For classes without interfaces, create them
from abc import ABC, abstractmethod

class ICharacterFactory(ABC):
    @abstractmethod
    def create_character(self, character_type: str) -> ICharacter:
        pass

class CharacterFactory(ICharacterFactory):
    def create_character(self, character_type: str) -> ICharacter:
        # Implementation
        pass
```

---

## 🔍 Resolution Problems

### Problem: Slow Resolution Performance

**Symptoms**: Container resolution taking longer than expected (> 1ms for cached services).

**Diagnosis**:
```python
# Performance monitoring
import time

start_time = time.perf_counter()
service = container.resolve(IService)
end_time = time.perf_counter()

resolution_time_ms = (end_time - start_time) * 1000
if resolution_time_ms > 1.0:
    print(f"⚠️ Slow resolution: {resolution_time_ms:.3f}ms")

# Check resolution statistics
stats = container.get_resolution_statistics()
print(f"Average resolution time: {stats.average_resolution_time_ms:.3f}ms")
print(f"Slowest service: {stats.slowest_service} ({stats.slowest_time_ms:.3f}ms)")
```

**Solutions**:
```python
# ✅ Solution 1: Pre-compile registrations
container.compile_registrations()

# ✅ Solution 2: Use singleton for expensive services
container.register_singleton(IExpensiveService, ExpensiveService)

# ✅ Solution 3: Cache frequently used services
class ServiceCache:
    def __init__(self, container: DIContainer):
        self.container = container
        self._cache = {}
    
    def get_character_factory(self) -> ICharacterFactory:
        if 'character_factory' not in self._cache:
            self._cache['character_factory'] = self.container.resolve(ICharacterFactory)
        return self._cache['character_factory']

# ✅ Solution 4: Use lazy resolution for optional services
lazy_service = container.resolve_lazy(IOptionalService)
# Service only created when accessed
actual_service = lazy_service.value
```

### Problem: Null or Unexpected Service Instances

**Symptoms**: Resolved services are None or not the expected type.

**Diagnosis**:
```python
# Check service registration
if container.is_registered(IService):
    registration = container.get_registration(IService)
    print(f"Service registered: {registration.implementation_type.__name__}")
    print(f"Lifetime: {registration.lifetime}")
else:
    print("Service not registered")

# Check service instance
service = container.try_resolve(IService)
if service is None:
    print("Service resolution returned None")
elif not isinstance(service, expected_type):
    print(f"Unexpected service type: {type(service).__name__}")
```

**Solutions**:
```python
# ✅ Solution 1: Validate registration
def validate_service_registration(container: DIContainer, interface: Type, expected_impl: Type):
    if not container.is_registered(interface):
        raise ValueError(f"Service {interface.__name__} not registered")
    
    service = container.resolve(interface)
    if not isinstance(service, expected_impl):
        raise ValueError(f"Expected {expected_impl.__name__}, got {type(service).__name__}")

# ✅ Solution 2: Use type hints for validation
def resolve_with_validation(container: DIContainer, service_type: Type[T]) -> T:
    service = container.resolve(service_type)
    if not isinstance(service, service_type):
        raise TypeError(f"Service does not implement {service_type.__name__}")
    return service

# ✅ Solution 3: Add runtime type checking
container.enable_runtime_type_checking(True)
```

---

## ⚡ Performance Issues

### Problem: High Memory Usage

**Symptoms**: Container consuming excessive memory or memory leaks.

**Diagnosis**:
```python
import psutil
import gc

# Memory usage monitoring
def check_memory_usage():
    process = psutil.Process()
    memory_info = process.memory_info()
    print(f"RSS: {memory_info.rss / 1024 / 1024:.2f} MB")
    print(f"VMS: {memory_info.vms / 1024 / 1024:.2f} MB")

# Container memory statistics
container_stats = container.get_memory_statistics()
print(f"Container memory: {container_stats.total_memory_mb:.2f} MB")
print(f"Active instances: {container_stats.active_instances}")
print(f"Cached instances: {container_stats.cached_instances}")

# Check for memory leaks
gc.collect()
objects_before = len(gc.get_objects())
# Perform operations
gc.collect()
objects_after = len(gc.get_objects())
if objects_after > objects_before * 1.1:
    print("⚠️ Potential memory leak detected")
```

**Solutions**:
```python
# ✅ Solution 1: Proper scope disposal
class GameSession:
    def __init__(self, container: DIContainer):
        self.container = container
        self.scope = None
    
    def __enter__(self):
        self.scope = self.container.create_scope()
        return self.scope
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.scope:
            self.scope.dispose()

# ✅ Solution 2: Limit singleton instances
# Use transient for stateless services
container.register_transient(IStatelessService, StatelessService)

# ✅ Solution 3: Implement weak references for caches
import weakref

class WeakServiceCache:
    def __init__(self):
        self._cache = weakref.WeakValueDictionary()
    
    def get_or_create(self, key: str, factory: Callable):
        if key not in self._cache:
            self._cache[key] = factory()
        return self._cache[key]

# ✅ Solution 4: Regular cache cleanup
container.cleanup_expired_instances()
container.compact_memory()
```

### Problem: Slow Container Startup

**Symptoms**: Container initialization taking too long (> 10 seconds).

**Solutions**:
```python
# ✅ Solution 1: Lazy registration
container.register_lazy(IExpensiveService, ExpensiveService)

# ✅ Solution 2: Parallel registration
import concurrent.futures

def register_services_parallel(container: DIContainer):
    registrations = [
        (IService1, Service1),
        (IService2, Service2),
        (IService3, Service3)
    ]
    
    with concurrent.futures.ThreadPoolExecutor() as executor:
        futures = []
        for interface, implementation in registrations:
            future = executor.submit(container.register, interface, implementation)
            futures.append(future)
        
        # Wait for all registrations to complete
        concurrent.futures.wait(futures)

# ✅ Solution 3: Batch registration
registrations = [
    (IService1, Service1, Lifetime.SINGLETON),
    (IService2, Service2, Lifetime.TRANSIENT),
    (IService3, Service3, Lifetime.SCOPED)
]
container.register_batch(registrations)

# ✅ Solution 4: Pre-compiled container
# Save compiled container to disk
container.save_compiled_state("container_cache.bin")

# Load pre-compiled container
container = DIContainer.load_compiled_state("container_cache.bin")
```

---

## 🧵 Threading and Concurrency Issues

### Problem: Thread Safety Violations

**Symptoms**: Intermittent failures, corrupted state, or deadlocks in multi-threaded scenarios.

**Diagnosis**:
```python
import threading
import time

# Test thread safety
def test_concurrent_resolution():
    results = []
    errors = []
    
    def resolve_service():
        try:
            service = container.resolve(IService)
            results.append(service)
        except Exception as e:
            errors.append(e)
    
    threads = []
    for _ in range(100):
        thread = threading.Thread(target=resolve_service)
        threads.append(thread)
        thread.start()
    
    for thread in threads:
        thread.join()
    
    print(f"Successful resolutions: {len(results)}")
    print(f"Errors: {len(errors)}")
    
    if errors:
        print("Thread safety issues detected!")
        for error in errors[:5]:  # Show first 5 errors
            print(f"  - {error}")
```

**Solutions**:
```python
# ✅ Solution 1: Use thread-safe container
container = DIContainer(thread_safe=True)

# ✅ Solution 2: Thread-local containers
import threading

thread_local_data = threading.local()

def get_thread_container() -> DIContainer:
    if not hasattr(thread_local_data, 'container'):
        thread_local_data.container = create_container()
    return thread_local_data.container

# ✅ Solution 3: Immutable service registration
# Register all services before starting threads
container.register_all_services()
container.lock_registrations()  # Prevent further modifications

# ✅ Solution 4: Proper synchronization for shared state
class ThreadSafeService:
    def __init__(self):
        self._lock = threading.RLock()
        self._data = {}
    
    def get_data(self, key: str):
        with self._lock:
            return self._data.get(key)
    
    def set_data(self, key: str, value):
        with self._lock:
            self._data[key] = value
```

### Problem: Deadlocks

**Symptoms**: Application hanging or becoming unresponsive.

**Solutions**:
```python
# ✅ Solution 1: Avoid nested container operations
# Don't resolve services within service constructors
class BadService:
    def __init__(self, container: DIContainer):  # ❌ Don't inject container
        self.other_service = container.resolve(IOtherService)  # ❌ Nested resolution

class GoodService:
    def __init__(self, other_service: IOtherService):  # ✅ Inject specific service
        self.other_service = other_service

# ✅ Solution 2: Use timeout for resolution
try:
    service = container.resolve_with_timeout(IService, timeout_seconds=5)
except TimeoutError:
    print("Service resolution timed out - possible deadlock")

# ✅ Solution 3: Deadlock detection
container.enable_deadlock_detection(True)
```

---

## 🔧 Debugging Tools and Techniques

### Container Inspection

```python
# Comprehensive container inspection
def inspect_container(container: DIContainer):
    print("=== Container Inspection ===")
    
    # Basic statistics
    stats = container.get_statistics()
    print(f"Total registrations: {stats.total_registrations}")
    print(f"Singleton instances: {stats.singleton_instances}")
    print(f"Total resolutions: {stats.total_resolutions}")
    
    # Registration details
    print("\n=== Registrations ===")
    for registration in container.get_all_registrations():
        print(f"{registration.service_type.__name__} -> {registration.implementation_type.__name__}")
        print(f"  Lifetime: {registration.lifetime}")
        print(f"  Metadata: {registration.metadata}")
    
    # Dependency graph
    print("\n=== Dependency Graph ===")
    dependency_graph = container.get_dependency_graph()
    for service, dependencies in dependency_graph.items():
        print(f"{service.__name__}:")
        for dep in dependencies:
            print(f"  -> {dep.__name__}")
    
    # Performance metrics
    print("\n=== Performance Metrics ===")
    perf_stats = container.get_performance_statistics()
    print(f"Average resolution time: {perf_stats.average_resolution_time_ms:.3f}ms")
    print(f"Slowest service: {perf_stats.slowest_service}")
    print(f"Cache hit rate: {perf_stats.cache_hit_rate:.2%}")
```

### Logging and Diagnostics

```python
import logging

# Enable container logging
logging.basicConfig(level=logging.DEBUG)
container_logger = logging.getLogger('kaiju_guardians.di_container')

# Custom diagnostic interceptor
class DiagnosticInterceptor:
    def __init__(self, logger: logging.Logger):
        self.logger = logger
    
    def intercept(self, invocation):
        service_name = invocation.target_type.__name__
        self.logger.debug(f"Resolving {service_name}")
        
        start_time = time.perf_counter()
        try:
            result = invocation.proceed()
            end_time = time.perf_counter()
            duration_ms = (end_time - start_time) * 1000
            self.logger.debug(f"Resolved {service_name} in {duration_ms:.3f}ms")
            return result
        except Exception as e:
            self.logger.error(f"Failed to resolve {service_name}: {e}")
            raise

# Apply diagnostic interceptor
container.add_global_interceptor(DiagnosticInterceptor(container_logger))
```

### Visual Dependency Graph

```python
# Generate dependency graph visualization
def generate_dependency_graph_dot(container: DIContainer) -> str:
    """Generate DOT format for dependency graph visualization."""
    dot_content = ["digraph Dependencies {"]
    dot_content.append("  rankdir=LR;")
    dot_content.append("  node [shape=box];")
    
    dependency_graph = container.get_dependency_graph()
    for service, dependencies in dependency_graph.items():
        service_name = service.__name__
        for dep in dependencies:
            dep_name = dep.__name__
            dot_content.append(f'  "{service_name}" -> "{dep_name}";')
    
    dot_content.append("}")
    return "\n".join(dot_content)

# Save to file for visualization with Graphviz
dot_content = generate_dependency_graph_dot(container)
with open("dependency_graph.dot", "w") as f:
    f.write(dot_content)

# Convert to image: dot -Tpng dependency_graph.dot -o dependency_graph.png
```

---

## 🚑 Emergency Recovery Procedures

### Container Corruption Recovery

```python
# Emergency container reset
def emergency_container_reset(container: DIContainer):
    """Reset container to known good state."""
    try:
        # 1. Save current registrations
        backup_registrations = container.export_registrations()
        
        # 2. Clear all registrations
        container.clear_all_registrations()
        
        # 3. Re-register core services
        register_core_services(container)
        
        # 4. Validate core functionality
        test_core_functionality(container)
        
        print("✅ Container reset successful")
        return True
        
    except Exception as e:
        print(f"❌ Container reset failed: {e}")
        # Restore from backup if possible
        try:
            container.import_registrations(backup_registrations)
            print("✅ Restored from backup")
        except:
            print("❌ Backup restoration failed")
        return False

def register_core_services(container: DIContainer):
    """Register minimal set of core services."""
    container.register_singleton(IConfiguration, Configuration)
    container.register_singleton(IEventDispatcher, EventDispatcher)
    container.register(ILogger, Logger)

def test_core_functionality(container: DIContainer):
    """Test that core services work correctly."""
    config = container.resolve(IConfiguration)
    event_dispatcher = container.resolve(IEventDispatcher)
    logger = container.resolve(ILogger)
    
    # Basic functionality test
    logger.info("Container reset test")
    event_dispatcher.dispatch(TestEvent())
```

### Service Recovery

```python
# Service-specific recovery
def recover_service(container: DIContainer, service_type: Type):
    """Attempt to recover a specific service."""
    try:
        # 1. Check if service is registered
        if not container.is_registered(service_type):
            print(f"Service {service_type.__name__} not registered")
            return False
        
        # 2. Try to resolve service
        service = container.try_resolve(service_type)
        if service is None:
            print(f"Service {service_type.__name__} resolution failed")
            
            # 3. Re-register service
            registration = container.get_registration(service_type)
            container.unregister(service_type)
            container.register(
                service_type,
                registration.implementation_type,
                lifetime=registration.lifetime
            )
            
            # 4. Test resolution again
            service = container.try_resolve(service_type)
            if service is None:
                print(f"Service {service_type.__name__} recovery failed")
                return False
        
        print(f"✅ Service {service_type.__name__} recovered")
        return True
        
    except Exception as e:
        print(f"❌ Service {service_type.__name__} recovery error: {e}")
        return False
```

### Fallback Service Registration

```python
# Fallback service implementations
class FallbackCharacterFactory(ICharacterFactory):
    """Minimal character factory for emergency situations."""
    def create_character(self, character_type: str) -> ICharacter:
        return BasicCharacter(character_type)

class FallbackPuzzleFactory(IPuzzleFactory):
    """Minimal puzzle factory for emergency situations."""
    def create_puzzle(self, puzzle_type: str) -> IPuzzle:
        return BasicPuzzle(puzzle_type)

def register_fallback_services(container: DIContainer):
    """Register fallback implementations for critical services."""
    fallback_services = [
        (ICharacterFactory, FallbackCharacterFactory),
        (IPuzzleFactory, FallbackPuzzleFactory),
        (ILogger, ConsoleLogger),
        (IEventDispatcher, NullEventDispatcher)
    ]
    
    for interface, implementation in fallback_services:
        if not container.is_registered(interface):
            container.register(interface, implementation)
            print(f"Registered fallback service: {interface.__name__}")
```

---

## 📞 Getting Help

### Support Channels

1. **Internal Documentation**:
   - [DIContainer API Reference](../../technical/api/di_container_api_reference.md)
   - [Usage Patterns Guide](di_container_usage_patterns_guide.md)
   - [Architecture Documentation](../../technical/architecture/di_container_wrapper_architecture.md)

2. **Development Team**:
   - Create issue in project repository
   - Contact system architects
   - Schedule debugging session

3. **Community Resources**:
   - Internal developer forums
   - Code review sessions
   - Architecture review meetings

### Reporting Issues

When reporting DIContainer issues, include:

```python
# Issue report template
def generate_issue_report(container: DIContainer) -> dict:
    return {
        "timestamp": datetime.now().isoformat(),
        "container_version": container.get_version(),
        "health_status": container.get_health_status(),
        "statistics": container.get_statistics(),
        "registrations": [
            {
                "service": reg.service_type.__name__,
                "implementation": reg.implementation_type.__name__,
                "lifetime": reg.lifetime.name
            }
            for reg in container.get_all_registrations()
        ],
        "recent_errors": container.get_recent_errors(limit=10),
        "performance_metrics": container.get_performance_statistics(),
        "system_info": {
            "python_version": sys.version,
            "platform": platform.platform(),
            "memory_usage": psutil.Process().memory_info().rss
        }
    }

# Generate and save report
report = generate_issue_report(container)
with open(f"di_container_issue_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json", "w") as f:
    json.dump(report, f, indent=2)
```

---

## 📚 Additional Resources

### Related Documentation
- [DIContainer API Reference](../../technical/api/di_container_api_reference.md)
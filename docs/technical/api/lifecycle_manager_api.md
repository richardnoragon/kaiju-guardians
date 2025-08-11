# LifecycleManager API Documentation
## Kaiju Guardians: Earth's Protectors - Comprehensive Lifecycle Management

> **API Version**: 1.0.0  
> **Last Updated**: 2025-08-10  
> **Module**: `src.kaiju_guardians.core.lifecycle_manager`

---

## 📋 Overview

The LifecycleManager provides comprehensive application and service lifecycle coordination with dependency-aware startup, graceful shutdown, health monitoring, and robust error handling. It integrates seamlessly with the ServiceRegistry to provide enterprise-grade lifecycle management for game applications.

### Key Features

- **Dependency-Aware Startup**: Services start in correct dependency order with parallel execution
- **Graceful Shutdown**: Proper cleanup in reverse dependency order
- **Health Monitoring**: Automatic service health checks with restart capabilities
- **Error Recovery**: Robust error handling with configurable retry logic
- **Performance Monitoring**: Comprehensive metrics and diagnostics
- **Event-Driven Architecture**: Extensible lifecycle event system

---

## 🏗️ Core Classes

### LifecycleManager

The main lifecycle coordinator providing comprehensive application and service management.

```python
class LifecycleManager:
    """Comprehensive application and service lifecycle manager."""
```

#### Constructor

```python
def __init__(self, service_registry: ServiceRegistry) -> None
```

**Description**: Initialize a new LifecycleManager instance with ServiceRegistry integration.

**Parameters**:
- `service_registry` (ServiceRegistry): The ServiceRegistry instance to integrate with

**Example**:
```python
registry = ServiceRegistry()
lifecycle_manager = LifecycleManager(registry)
```

---

#### Application Lifecycle Methods

##### start_application

```python
def start_application(self, timeout: float = 60.0) -> bool
```

**Description**: Start the application with all registered services in dependency order.

**Parameters**:
- `timeout` (float): Maximum time to wait for startup completion (default: 60.0 seconds)

**Returns**:
- `bool`: True if startup successful, False otherwise

**Raises**:
- `ServiceStartupError`: If critical service startup fails
- `CircularDependencyError`: If circular dependencies detected
- `LifecyclePhaseError`: If called in invalid phase

**Thread Safety**: ✅ Thread-safe

**Performance**: Depends on service count and complexity

**Example**:
```python
if lifecycle_manager.start_application(timeout=120.0):
    print("Application started successfully!")
else:
    print("Startup failed:", lifecycle_manager.get_last_error())
```

##### shutdown_application

```python
def shutdown_application(self, timeout: float = 30.0) -> bool
```

**Description**: Shutdown the application gracefully with proper cleanup sequence.

**Parameters**:
- `timeout` (float): Maximum time to wait for shutdown completion (default: 30.0 seconds)

**Returns**:
- `bool`: True if shutdown successful, False otherwise

**Raises**:
- `ServiceShutdownError`: If critical service shutdown fails

**Thread Safety**: ✅ Thread-safe

**Performance**: O(n) where n is number of services

**Example**:
```python
if lifecycle_manager.shutdown_application():
    print("Application shutdown completed")
else:
    print("Shutdown had issues:", lifecycle_manager.get_last_error())
```

##### restart_application

```python
def restart_application(self, timeout: float = 90.0) -> bool
```

**Description**: Restart the application (shutdown + start) with configurable timeout.

**Parameters**:
- `timeout` (float): Maximum time for complete restart (default: 90.0 seconds)

**Returns**:
- `bool`: True if restart successful, False otherwise

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
if lifecycle_manager.restart_application():
    print("Application restarted successfully")
```

---

#### Service Registration Methods

##### register_startup_service

```python
def register_startup_service(
    self, 
    service_type: Type[Any], 
    priority: ServiceStartupPriority = ServiceStartupPriority.NORMAL,
    dependencies: Optional[List[Type[Any]]] = None,
    required: bool = True,
    startup_timeout: float = 30.0,
    shutdown_timeout: float = 10.0
) -> None
```

**Description**: Register a service for managed startup with comprehensive configuration.

**Parameters**:
- `service_type` (Type[Any]): The service type to manage
- `priority` (ServiceStartupPriority): Startup priority level (CRITICAL, HIGH, NORMAL, LOW)
- `dependencies` (Optional[List[Type[Any]]]): List of service dependencies
- `required` (bool): Whether this service is required for startup (default: True)
- `startup_timeout` (float): Maximum time for service startup (default: 30.0 seconds)
- `shutdown_timeout` (float): Maximum time for service shutdown (default: 10.0 seconds)

**Raises**:
- `ValueError`: If service_type is invalid
- `CircularDependencyError`: If registration creates circular dependency

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
# Register critical infrastructure service
lifecycle_manager.register_startup_service(
    IEventDispatcher,
    priority=ServiceStartupPriority.CRITICAL,
    required=True,
    startup_timeout=10.0
)

# Register game service with dependencies
lifecycle_manager.register_startup_service(
    ICharacterFactory,
    priority=ServiceStartupPriority.NORMAL,
    dependencies=[IAudioManager, IEventDispatcher],
    required=True,
    startup_timeout=30.0
)

# Register optional analytics service
lifecycle_manager.register_startup_service(
    IAnalyticsService,
    priority=ServiceStartupPriority.LOW,
    required=False,  # Optional service
    startup_timeout=15.0
)
```

##### register_shutdown_hook

```python
def register_shutdown_hook(self, hook: Callable[[], None], priority: int = 0) -> None
```

**Description**: Register a cleanup hook for shutdown with priority ordering.

**Parameters**:
- `hook` (Callable[[], None]): Cleanup function to call during shutdown
- `priority` (int): Higher priority hooks are called first (default: 0)

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
def save_game_state():
    print("Saving game state...")

def cleanup_temp_files():
    print("Cleaning temporary files...")

# High priority - save important data first
lifecycle_manager.register_shutdown_hook(save_game_state, priority=10)

# Lower priority - cleanup after saving
lifecycle_manager.register_shutdown_hook(cleanup_temp_files, priority=5)
```

---

#### Lifecycle Monitoring Methods

##### get_current_phase

```python
def get_current_phase(self) -> LifecyclePhase
```

**Description**: Get the current application lifecycle phase.

**Returns**:
- `LifecyclePhase`: Current phase (INITIALIZING, STARTING, RUNNING, STOPPING, STOPPED, ERROR)

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1)

**Example**:
```python
phase = lifecycle_manager.get_current_phase()
if phase == LifecyclePhase.RUNNING:
    print("Application is running normally")
elif phase == LifecyclePhase.ERROR:
    print("Application is in error state")
```

##### is_running

```python
def is_running(self) -> bool
```

**Description**: Check if application is in running state.

**Returns**:
- `bool`: True if application is running, False otherwise

**Thread Safety**: ✅ Thread-safe

**Performance**: O(1)

**Example**:
```python
while lifecycle_manager.is_running():
    # Game loop
    update_game()
    render_frame()
    time.sleep(0.016)  # 60 FPS
```

##### get_startup_time

```python
def get_startup_time(self) -> Optional[float]
```

**Description**: Get total startup time in seconds.

**Returns**:
- `Optional[float]`: Startup time in seconds, or None if not started

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
startup_time = lifecycle_manager.get_startup_time()
if startup_time:
    print(f"Application started in {startup_time:.2f} seconds")
```

##### get_service_status

```python
def get_service_status(self) -> Dict[Type[Any], str]
```

**Description**: Get status of all managed services.

**Returns**:
- `Dict[Type[Any], str]`: Mapping of service types to status names

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
status_map = lifecycle_manager.get_service_status()
for service_type, status in status_map.items():
    print(f"{service_type.__name__}: {status}")
```

##### get_statistics

```python
def get_statistics(self) -> LifecycleStatistics
```

**Description**: Get comprehensive lifecycle performance statistics.

**Returns**:
- `LifecycleStatistics`: Detailed performance and diagnostic metrics

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
stats = lifecycle_manager.get_statistics()
print(f"Uptime: {stats.uptime_seconds:.1f}s")
print(f"Services started: {stats.services_started}")
print(f"Services restarted: {stats.services_restarted}")
print(f"Error count: {stats.error_count}")
print(f"Memory usage: {stats.memory_usage_bytes / 1024:.1f}KB")
```

---

#### Event Management Methods

##### add_lifecycle_listener

```python
def add_lifecycle_listener(self, listener: ILifecycleListener) -> None
```

**Description**: Add a lifecycle event listener for notifications.

**Parameters**:
- `listener` (ILifecycleListener): Event listener implementing the interface

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
class GameLifecycleListener(ILifecycleListener):
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        print(f"Lifecycle event: {event.phase.name}")
        if event.data:
            print(f"  Data: {event.data}")

listener = GameLifecycleListener()
lifecycle_manager.add_lifecycle_listener(listener)
```

##### remove_lifecycle_listener

```python
def remove_lifecycle_listener(self, listener: ILifecycleListener) -> None
```

**Description**: Remove a lifecycle event listener.

**Parameters**:
- `listener` (ILifecycleListener): Event listener to remove

**Thread Safety**: ✅ Thread-safe

---

#### Error Handling Methods

##### handle_service_error

```python
def handle_service_error(self, service_type: Type[Any], error: Exception) -> bool
```

**Description**: Handle service errors during lifecycle operations with configurable recovery.

**Parameters**:
- `service_type` (Type[Any]): The service type that encountered an error
- `error` (Exception): The exception that occurred

**Returns**:
- `bool`: True if error was handled and operation should continue, False otherwise

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
try:
    # Service operation
    pass
except Exception as e:
    should_continue = lifecycle_manager.handle_service_error(MyService, e)
    if not should_continue:
        print("Critical error, stopping application")
```

##### get_last_error

```python
def get_last_error(self) -> Optional[Exception]
```

**Description**: Get the last error that occurred during lifecycle operations.

**Returns**:
- `Optional[Exception]`: Last exception, or None if no errors

**Thread Safety**: ✅ Thread-safe

**Example**:
```python
if not lifecycle_manager.start_application():
    error = lifecycle_manager.get_last_error()
    print(f"Startup failed: {error}")
```

---

## 🔧 Supporting Classes

### LifecyclePhase

```python
class LifecyclePhase(Enum):
    """Application lifecycle phases."""
    INITIALIZING = auto()  # Setting up dependencies and configuration
    STARTING = auto()      # Starting services in dependency order
    RUNNING = auto()       # Normal operation phase
    STOPPING = auto()      # Graceful shutdown in progress
    STOPPED = auto()       # All services stopped and cleaned up
    ERROR = auto()         # Error state requiring intervention
```

### ServiceStartupPriority

```python
class ServiceStartupPriority(Enum):
    """Service startup priority levels."""
    CRITICAL = 1      # Core infrastructure (DI, Events, Config)
    HIGH = 2          # Essential systems (Audio, Graphics, Input)
    NORMAL = 3        # Game systems (Characters, Puzzles, Combat)
    LOW = 4           # Optional systems (Analytics, Telemetry)
```

### ServiceStatus

```python
class ServiceStatus(Enum):
    """Individual service status tracking."""
    PENDING = auto()      # Waiting to start
    INITIALIZING = auto() # Currently initializing
    STARTING = auto()     # Currently starting
    RUNNING = auto()      # Successfully running
    STOPPING = auto()     # Currently stopping
    STOPPED = auto()      # Successfully stopped
    FAILED = auto()       # Failed to start/stop
    TIMEOUT = auto()      # Operation timed out
```

### LifecycleEvent

```python
@dataclass
class LifecycleEvent:
    """Lifecycle event data."""
    phase: LifecyclePhase
    timestamp: float = field(default_factory=time.time)
    data: Dict[str, Any] = field(default_factory=dict)
    source: Optional[str] = None
    event_id: str = field(default_factory=lambda: f"event_{int(time.time() * 1000000)}")
```

### LifecycleStatistics

```python
@dataclass
class LifecycleStatistics:
    """Comprehensive lifecycle performance statistics."""
    total_startup_time: float = 0.0
    total_shutdown_time: float = 0.0
    services_started: int = 0
    services_failed: int = 0
    services_restarted: int = 0
    dependency_resolution_time: float = 0.0
    average_service_startup_time: float = 0.0
    memory_usage_bytes: int = 0
    current_phase: LifecyclePhase = LifecyclePhase.STOPPED
    uptime_seconds: float = 0.0
    error_count: int = 0
    last_error: Optional[str] = None
```

---

## 🔌 Interface Protocols

### ILifecycleAware

```python
class ILifecycleAware(Protocol):
    """Interface for services that need lifecycle notifications."""
    
    def on_startup(self) -> None:
        """Called during application startup after service creation."""
        ...
    
    def on_shutdown(self) -> None:
        """Called during application shutdown before service disposal."""
        ...
    
    def on_phase_changed(self, old_phase: LifecyclePhase, new_phase: LifecyclePhase) -> None:
        """Called when application phase changes."""
        ...
```

### IStartupService

```python
class IStartupService(Protocol):
    """Interface for services that need special startup handling."""
    
    def initialize(self) -> bool:
        """Initialize the service. Returns True if successful."""
        ...
    
    def start(self) -> bool:
        """Start the service. Returns True if successful."""
        ...
    
    def is_healthy(self) -> bool:
        """Check if service is healthy and operational."""
        ...
```

### IShutdownService

```python
class IShutdownService(Protocol):
    """Interface for services that need special shutdown handling."""
    
    def stop(self) -> bool:
        """Stop the service gracefully. Returns True if successful."""
        ...
    
    def cleanup(self) -> None:
        """Clean up resources. Should not fail."""
        ...
```

### ILifecycleListener

```python
class ILifecycleListener(Protocol):
    """Interface for lifecycle event listeners."""
    
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        """Handle lifecycle events."""
        ...
```

---

## 🚨 Exception Classes

### LifecycleError

```python
class LifecycleError(Exception):
    """Base exception for lifecycle management errors."""
```

### ServiceStartupError

```python
class ServiceStartupError(LifecycleError):
    """Raised when service startup fails."""
```

**Common Causes**:
- Service initialization timeout
- Required dependency unavailable
- Service-specific startup failure

### ServiceShutdownError

```python
class ServiceShutdownError(LifecycleError):
    """Raised when service shutdown fails."""
```

**Common Causes**:
- Service shutdown timeout
- Resource cleanup failure
- Service-specific shutdown error

### CircularDependencyError

```python
class CircularDependencyError(LifecycleError):
    """Raised when circular dependencies are detected."""
```

**Detection**: Automatic during dependency validation

### LifecyclePhaseError

```python
class LifecyclePhaseError(LifecycleError):
    """Raised when invalid lifecycle phase transition is attempted."""
```

**Common Causes**:
- Starting application that's already running
- Invalid phase transition sequence

---

## 📊 Performance Characteristics

### Operation Performance Targets

| Operation | Target Performance | Concurrency | Notes |
|-----------|-------------------|-------------|-------|
| **Application Startup** | < 5 seconds | Single-threaded | For 20-30 services |
| **Service Registration** | < 1ms | Thread-safe | O(1) operation |
| **Dependency Resolution** | < 100ms | Single-threaded | Complex graphs |
| **Health Check Cycle** | < 50ms | Background thread | All services |
| **Phase Transition** | < 10ms | Thread-safe | Event notification |
| **Statistics Retrieval** | < 1ms | Thread-safe | Cached metrics |
| **Graceful Shutdown** | < 3 seconds | Single-threaded | Proper cleanup |

### Memory Usage

- **Base Overhead**: ~500KB for LifecycleManager instance
- **Per Service**: ~1KB overhead per managed service
- **Event Queue**: ~100 bytes per queued event
- **Statistics**: ~200 bytes for performance metrics

### Scalability Limits

- **Maximum Services**: 1000+ services supported
- **Dependency Depth**: 20+ levels supported
- **Concurrent Listeners**: 100+ event listeners
- **Health Check Frequency**: Configurable (default: 30s)

---

## 🎯 Usage Patterns

### Basic Application Lifecycle

```python
# Setup
registry = ServiceRegistry()
lifecycle_manager = LifecycleManager(registry)

# Register core services
registry.register_singleton(IEventDispatcher, EventDispatcher)
registry.register_singleton(IAudioManager, AudioManager)

# Register for lifecycle management
lifecycle_manager.register_startup_service(
    IEventDispatcher, 
    priority=ServiceStartupPriority.CRITICAL
)
lifecycle_manager.register_startup_service(
    IAudioManager, 
    priority=ServiceStartupPriority.HIGH,
    dependencies=[IEventDispatcher]
)

# Application lifecycle
if lifecycle_manager.start_application():
    # Main game loop
    while lifecycle_manager.is_running():
        update_game()
        time.sleep(0.016)
    
    lifecycle_manager.shutdown_application()
```

### Advanced Service Configuration

```python
# Service with full lifecycle support
class GameEngine(ILifecycleAware, IStartupService, IShutdownService):
    def __init__(self, audio: IAudioManager, events: IEventDispatcher):
        self.audio = audio
        self.events = events
        self.running = False
    
    def initialize(self) -> bool:
        print("Initializing game engine...")
        return True
    
    def start(self) -> bool:
        print("Starting game engine...")
        self.running = True
        return True
    
    def is_healthy(self) -> bool:
        return self.running
    
    def on_startup(self) -> None:
        print("Game engine startup complete")
        self.events.dispatch("engine_ready", {})
    
    def on_shutdown(self) -> None:
        print("Game engine shutting down")
    
    def stop(self) -> bool:
        self.running = False
        return True
    
    def cleanup(self) -> None:
        print("Game engine cleanup complete")

# Register with comprehensive configuration
registry.register_singleton(IGameEngine, GameEngine)
lifecycle_manager.register_startup_service(
    IGameEngine,
    priority=ServiceStartupPriority.HIGH,
    dependencies=[IAudioManager, IEventDispatcher],
    required=True,
    startup_timeout=45.0,
    shutdown_timeout=15.0
)
```

### Error Handling and Monitoring

```python
# Custom error handling
def handle_audio_errors(error: Exception) -> bool:
    if isinstance(error, AudioInitializationError):
        print("Audio failed, continuing without sound")
        return True  # Continue startup
    return False  # Stop startup

lifecycle_manager.register_error_handler(AudioInitializationError, handle_audio_errors)

# Performance monitoring
def monitor_performance():
    stats = lifecycle_manager.get_statistics()
    
    if stats.average_service_startup_time > 5.0:
        print("Warning: Slow service startup detected")
    
    if stats.error_count > 10:
        print("Warning: High error count detected")
    
    if stats.services_restarted > 5:
        print("Warning: Multiple service restarts detected")

# Schedule monitoring
import threading
monitor_timer = threading.Timer(60.0, monitor_performance)
monitor_timer.start()
```

### Event-Driven Integration

```python
# Lifecycle event listener
class ApplicationMonitor(ILifecycleListener):
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        if event.phase == LifecyclePhase.RUNNING:
            print("🚀 Application is now running!")
            self.log_startup_metrics(event.data)
        
        elif event.phase == LifecyclePhase.ERROR:
            print("❌ Application error detected!")
            self.alert_administrators(event.data)
        
        elif event.phase == LifecyclePhase.STOPPED:
            print("🛑 Application has stopped")
            self.cleanup_monitoring()
    
    def log_startup_metrics(self, data: Dict[str, Any]) -> None:
        startup_time = data.get('startup_time', 0)
        service_count = data.get('services_count', 0)
        print(f"Startup completed: {startup_time:.2f}s, {service_count} services")
    
    def alert_administrators(self, data: Dict[str, Any]) -> None:
        # Send alerts to monitoring system
        pass
    
    def cleanup_monitoring(self) -> None:
        # Clean up monitoring resources
        pass

# Register monitor
monitor = ApplicationMonitor()
lifecycle_manager.add_lifecycle_listener(monitor)
```

---

## 🔍 Debugging and Troubleshooting

### Common Issues

1. **CircularDependencyError**
   - **Cause**: Service A depends on Service B which depends on Service A
   - **Solution**: Refactor dependencies or use factory methods
   - **Debug**: Check dependency graph with validation methods

2. **ServiceStartupError: Timeout**
   - **Cause**: Service taking too long to initialize
   - **Solution**: Increase timeout or optimize service startup
   - **Debug**: Check service-specific logs and performance metrics

3. **Required service startup failed**
   - **Cause**: Critical service failed to start
   - **Solution**: Fix service implementation or mark as optional
   - **Debug**: Check service error logs and dependencies

### Debugging Tools

```python
# Enable detailed logging
import logging
logging.getLogger('src.kaiju_guardians.core.lifecycle_manager').setLevel(logging.DEBUG)

# Validate dependencies before startup
def validate_service_dependencies():
    descriptors = [info.descriptor for info in lifecycle_manager._managed_services.values()]
    issues = lifecycle_manager._startup_orchestrator.validate_dependencies(descriptors)
    
    if issues:
        print("Dependency validation issues:")
        for issue in issues:
            print(f"  - {issue}")
        return False
    
    print("All dependencies validated successfully")
    return True

# Check startup order
def print_startup_order():
    descriptors = [info.descriptor for info in lifecycle_manager._managed_services.values()]
    startup_phases = lifecycle_manager._startup_orchestrator.get_startup_order(descriptors)
    
    print("Service startup order:")
    for i, phase in enumerate(startup_phases):
        print(f"  Phase {i + 1}: {[s.__name__ for s in phase]}")

# Monitor service health
def check_service_health():
    status_map = lifecycle_manager.get_service_status()
    
    healthy_services = [s for s, status in status_map.items() if status == 'RUNNING']
    failed_services = [s for s, status in status_map.items() if status == 'FAILED']
    
    print(f"Healthy services: {len(healthy_services)}")
    print(f"Failed services: {len(failed_services)}")
    
    if failed_services:
        print("Failed services:")
        for service in failed_services:
            print(f"  - {service.__name__}")
```

---

*API Documentation completed on 2025-08-10 | LifecycleManager v1.0.0*
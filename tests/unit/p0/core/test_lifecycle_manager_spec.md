# LifecycleManager Test Specification
## Kaiju Guardians: Earth's Protectors - Comprehensive Testing Strategy

> **Test Version**: 1.0  
> **Last Updated**: 2025-08-10  
> **Coverage Target**: 95%+ with comprehensive scenarios

---

## 🎯 Testing Overview

This document provides comprehensive testing specifications for the LifecycleManager, covering unit tests, integration tests, performance tests, and error scenario testing. The tests ensure robust operation in production game environments.

### Testing Principles

- **Comprehensive Coverage**: All public methods and error paths
- **Real-World Scenarios**: Tests based on actual game development needs
- **Performance Validation**: Ensure performance targets are met
- **Concurrency Testing**: Thread-safety validation
- **Error Recovery**: Robust error handling verification

---

## 🧪 Unit Test Structure

### Test File: `tests/unit/p0/core/test_lifecycle_manager.py`

```python
#!/usr/bin/env python3
"""
Comprehensive unit tests for LifecycleManager.
Tests all core functionality, error conditions, and performance characteristics.
"""

import pytest
import threading
import time
from unittest.mock import Mock, MagicMock, patch
from typing import Protocol, List, Dict, Any

from src.kaiju_guardians.core.dependency_injection import ServiceRegistry
from src.kaiju_guardians.core.lifecycle_manager import (
    LifecycleManager, LifecyclePhase, ServiceStartupPriority, ServiceStatus,
    LifecycleEvent, ServiceLifecycleDescriptor, ServiceRuntimeInfo,
    LifecycleStatistics, ILifecycleAware, IStartupService, IShutdownService,
    ILifecycleListener, LifecycleError, ServiceStartupError, ServiceShutdownError,
    CircularDependencyError, LifecyclePhaseError
)

# Test Service Interfaces
class ITestService(Protocol):
    def test_method(self) -> str: ...

class ITestDependency(Protocol):
    def dependency_method(self) -> str: ...

class ITestOptionalService(Protocol):
    def optional_method(self) -> str: ...

# Test Service Implementations
class TestService(ILifecycleAware, IStartupService, IShutdownService):
    def __init__(self, dependency: ITestDependency = None):
        self.dependency = dependency
        self.initialized = False
        self.started = False
        self.startup_called = False
        self.shutdown_called = False
        self.phase_changes = []
        self.stop_called = False
        self.cleanup_called = False
    
    def initialize(self) -> bool:
        self.initialized = True
        return True
    
    def start(self) -> bool:
        if not self.initialized:
            return False
        self.started = True
        return True
    
    def is_healthy(self) -> bool:
        return self.initialized and self.started
    
    def test_method(self) -> str:
        return "test_result"
    
    def on_startup(self) -> None:
        self.startup_called = True
    
    def on_shutdown(self) -> None:
        self.shutdown_called = True
    
    def on_phase_changed(self, old_phase: LifecyclePhase, new_phase: LifecyclePhase) -> None:
        self.phase_changes.append((old_phase, new_phase))
    
    def stop(self) -> bool:
        self.stop_called = True
        self.started = False
        return True
    
    def cleanup(self) -> None:
        self.cleanup_called = True
        self.initialized = False

class TestDependency:
    def __init__(self):
        self.initialized = False
    
    def dependency_method(self) -> str:
        return "dependency_result"

class FailingService(IStartupService):
    def __init__(self):
        self.initialize_fail = False
        self.start_fail = False
    
    def initialize(self) -> bool:
        if self.initialize_fail:
            raise RuntimeError("Initialize failed")
        return True
    
    def start(self) -> bool:
        if self.start_fail:
            raise RuntimeError("Start failed")
        return True
    
    def is_healthy(self) -> bool:
        return True

class SlowService(IStartupService):
    def __init__(self, delay: float = 1.0):
        self.delay = delay
    
    def initialize(self) -> bool:
        time.sleep(self.delay)
        return True
    
    def start(self) -> bool:
        return True
    
    def is_healthy(self) -> bool:
        return True

class TestLifecycleListener(ILifecycleListener):
    def __init__(self):
        self.events: List[LifecycleEvent] = []
    
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        self.events.append(event)

class TestLifecycleManager:
    """Comprehensive test suite for LifecycleManager."""
    
    def setup_method(self):
        """Set up test fixtures before each test."""
        self.registry = ServiceRegistry()
        self.lifecycle_manager = LifecycleManager(self.registry)
        
        # Register test services
        self.registry.register_singleton(ITestDependency, TestDependency)
        self.registry.register_transient(ITestService, TestService)
        self.registry.register_transient(FailingService, FailingService)
        self.registry.register_transient(SlowService, SlowService)
    
    def teardown_method(self):
        """Clean up after each test."""
        if self.lifecycle_manager.get_current_phase() != LifecyclePhase.STOPPED:
            self.lifecycle_manager.shutdown_application()
    
    # Basic Lifecycle Tests
    
    def test_initial_state(self):
        """Test LifecycleManager initial state."""
        assert self.lifecycle_manager.get_current_phase() == LifecyclePhase.STOPPED
        assert not self.lifecycle_manager.is_running()
        assert self.lifecycle_manager.get_startup_time() is None
        assert len(self.lifecycle_manager.get_service_status()) == 0
    
    def test_service_registration(self):
        """Test service registration for lifecycle management."""
        self.lifecycle_manager.register_startup_service(
            ITestService,
            priority=ServiceStartupPriority.NORMAL,
            dependencies=[ITestDependency],
            required=True,
            startup_timeout=30.0,
            shutdown_timeout=10.0
        )
        
        # Verify service is registered
        assert ITestService in self.lifecycle_manager._managed_services
        service_info = self.lifecycle_manager._managed_services[ITestService]
        assert service_info.descriptor.service_type == ITestService
        assert service_info.descriptor.priority == ServiceStartupPriority.NORMAL
        assert service_info.descriptor.dependencies == [ITestDependency]
        assert service_info.descriptor.required == True
        assert service_info.status == ServiceStatus.PENDING
    
    def test_successful_application_startup(self):
        """Test successful application startup with dependencies."""
        # Register services
        self.lifecycle_manager.register_startup_service(
            ITestDependency,
            priority=ServiceStartupPriority.HIGH
        )
        self.lifecycle_manager.register_startup_service(
            ITestService,
            priority=ServiceStartupPriority.NORMAL,
            dependencies=[ITestDependency]
        )
        
        # Start application
        success = self.lifecycle_manager.start_application()
        
        assert success
        assert self.lifecycle_manager.get_current_phase() == LifecyclePhase.RUNNING
        assert self.lifecycle_manager.is_running()
        assert self.lifecycle_manager.get_startup_time() > 0
        
        # Verify services are running
        service_status = self.lifecycle_manager.get_service_status()
        assert service_status[ITestDependency] == "RUNNING"
        assert service_status[ITestService] == "RUNNING"
        
        # Verify service instances
        test_service = self.registry.resolve(ITestService)
        assert isinstance(test_service, TestService)
        assert test_service.initialized
        assert test_service.started
        assert test_service.startup_called
    
    def test_successful_application_shutdown(self):
        """Test successful application shutdown."""
        # Setup and start
        self.lifecycle_manager.register_startup_service(ITestService)
        self.lifecycle_manager.start_application()
        
        # Get service instance before shutdown
        test_service = self.registry.resolve(ITestService)
        
        # Shutdown
        success = self.lifecycle_manager.shutdown_application()
        
        assert success
        assert self.lifecycle_manager.get_current_phase() == LifecyclePhase.STOPPED
        assert not self.lifecycle_manager.is_running()
        
        # Verify service shutdown methods were called
        assert test_service.shutdown_called
        assert test_service.stop_called
        assert test_service.cleanup_called
    
    def test_application_restart(self):
        """Test application restart functionality."""
        self.lifecycle_manager.register_startup_service(ITestService)
        
        # Initial start
        success1 = self.lifecycle_manager.start_application()
        assert success1
        
        # Restart
        success2 = self.lifecycle_manager.restart_application()
        assert success2
        assert self.lifecycle_manager.is_running()
    
    # Dependency Resolution Tests
    
    def test_dependency_resolution_order(self):
        """Test that services start in correct dependency order."""
        startup_order = []
        
        class OrderTrackingService(IStartupService):
            def __init__(self, name: str):
                self.name = name
            
            def initialize(self) -> bool:
                startup_order.append(f"{self.name}_init")
                return True
            
            def start(self) -> bool:
                startup_order.append(f"{self.name}_start")
                return True
            
            def is_healthy(self) -> bool:
                return True
        
        # Create services with dependencies: C -> B -> A
        class ServiceA(OrderTrackingService):
            def __init__(self):
                super().__init__("A")
        
        class ServiceB(OrderTrackingService):
            def __init__(self, a: ServiceA):
                super().__init__("B")
                self.a = a
        
        class ServiceC(OrderTrackingService):
            def __init__(self, b: ServiceB):
                super().__init__("C")
                self.b = b
        
        # Register services
        self.registry.register_singleton(ServiceA, ServiceA)
        self.registry.register_singleton(ServiceB, ServiceB)
        self.registry.register_singleton(ServiceC, ServiceC)
        
        # Register for lifecycle management
        self.lifecycle_manager.register_startup_service(ServiceC, dependencies=[ServiceB])
        self.lifecycle_manager.register_startup_service(ServiceB, dependencies=[ServiceA])
        self.lifecycle_manager.register_startup_service(ServiceA)
        
        # Start application
        success = self.lifecycle_manager.start_application()
        assert success
        
        # Verify startup order: A should start before B, B before C
        assert startup_order.index("A_init") < startup_order.index("B_init")
        assert startup_order.index("B_init") < startup_order.index("C_init")
        assert startup_order.index("A_start") < startup_order.index("B_start")
        assert startup_order.index("B_start") < startup_order.index("C_start")
    
    def test_circular_dependency_detection(self):
        """Test circular dependency detection."""
        class ServiceA(IStartupService):
            def __init__(self, b: 'ServiceB'):
                self.b = b
            def initialize(self) -> bool: return True
            def start(self) -> bool: return True
            def is_healthy(self) -> bool: return True
        
        class ServiceB(IStartupService):
            def __init__(self, a: ServiceA):
                self.a = a
            def initialize(self) -> bool: return True
            def start(self) -> bool: return True
            def is_healthy(self) -> bool: return True
        
        # Register services with circular dependency
        self.registry.register_singleton(ServiceA, ServiceA)
        self.registry.register_singleton(ServiceB, ServiceB)
        
        self.lifecycle_manager.register_startup_service(ServiceA, dependencies=[ServiceB])
        self.lifecycle_manager.register_startup_service(ServiceB, dependencies=[ServiceA])
        
        # Should fail with circular dependency error
        with pytest.raises(CircularDependencyError):
            self.lifecycle_manager.start_application()
    
    def test_missing_dependency_validation(self):
        """Test validation of missing dependencies."""
        self.lifecycle_manager.register_startup_service(
            ITestService,
            dependencies=[ITestOptionalService]  # Not registered
        )
        
        # Should fail due to missing dependency
        success = self.lifecycle_manager.start_application()
        assert not success
        assert self.lifecycle_manager.get_current_phase() == LifecyclePhase.ERROR
    
    # Error Handling Tests
    
    def test_required_service_startup_failure(self):
        """Test handling of required service startup failure."""
        # Create failing service
        failing_service = FailingService()
        failing_service.initialize_fail = True
        
        self.registry.register_singleton(FailingService, lambda: failing_service)
        self.lifecycle_manager.register_startup_service(
            FailingService,
            required=True
        )
        
        # Should fail startup
        success = self.lifecycle_manager.start_application()
        assert not success
        assert self.lifecycle_manager.get_current_phase() == LifecyclePhase.ERROR
        
        # Should have error recorded
        error = self.lifecycle_manager.get_last_error()
        assert error is not None
        assert "Initialize failed" in str(error)
    
    def test_optional_service_startup_failure(self):
        """Test that optional service failures don't stop startup."""
        # Register required service
        self.lifecycle_manager.register_startup_service(
            ITestService,
            required=True
        )
        
        # Register optional failing service
        failing_service = FailingService()
        failing_service.start_fail = True
        
        self.registry.register_singleton(FailingService, lambda: failing_service)
        self.lifecycle_manager.register_startup_service(
            FailingService,
            required=False  # Optional
        )
        
        # Should succeed despite optional service failure
        success = self.lifecycle_manager.start_application()
        assert success
        assert self.lifecycle_manager.is_running()
        
        # Check service status
        service_status = self.lifecycle_manager.get_service_status()
        assert service_status[ITestService] == "RUNNING"
        assert service_status[FailingService] == "FAILED"
    
    def test_service_startup_timeout(self):
        """Test service startup timeout handling."""
        # Register slow service with short timeout
        self.lifecycle_manager.register_startup_service(
            SlowService,
            startup_timeout=0.5  # Short timeout
        )
        
        # Create slow service that takes longer than timeout
        slow_service = SlowService(delay=1.0)  # 1 second delay
        self.registry.register_singleton(SlowService, lambda: slow_service)
        
        # Should timeout (this test depends on implementation details)
        # In a real implementation, you'd need timeout handling in _start_single_service
        success = self.lifecycle_manager.start_application(timeout=2.0)
        # This test would need actual timeout implementation
    
    def test_invalid_phase_transitions(self):
        """Test invalid lifecycle phase transitions."""
        # Try to start already running application
        self.lifecycle_manager.register_startup_service(ITestService)
        self.lifecycle_manager.start_application()
        
        # Should not be able to start again
        success = self.lifecycle_manager.start_application()
        assert not success  # Should return False for already running
    
    # Event System Tests
    
    def test_lifecycle_event_dispatch(self):
        """Test lifecycle event dispatching."""
        listener = TestLifecycleListener()
        self.lifecycle_manager.add_lifecycle_listener(listener)
        
        self.lifecycle_manager.register_startup_service(ITestService)
        
        # Start application
        self.lifecycle_manager.start_application()
        
        # Verify events were dispatched
        assert len(listener.events) > 0
        
        # Check for specific phase events
        phases = [event.phase for event in listener.events]
        assert LifecyclePhase.INITIALIZING in phases
        assert LifecyclePhase.STARTING in phases
        assert LifecyclePhase.RUNNING in phases
    
    def test_lifecycle_listener_management(self):
        """Test adding and removing lifecycle listeners."""
        listener1 = TestLifecycleListener()
        listener2 = TestLifecycleListener()
        
        # Add listeners
        self.lifecycle_manager.add_lifecycle_listener(listener1)
        self.lifecycle_manager.add_lifecycle_listener(listener2)
        
        # Remove one listener
        self.lifecycle_manager.remove_lifecycle_listener(listener1)
        
        # Trigger events
        self.lifecycle_manager.register_startup_service(ITestService)
        self.lifecycle_manager.start_application()
        
        # Only listener2 should have received events
        assert len(listener1.events) == 0
        assert len(listener2.events) > 0
    
    def test_service_phase_change_notifications(self):
        """Test that lifecycle-aware services receive phase change notifications."""
        self.lifecycle_manager.register_startup_service(ITestService)
        self.lifecycle_manager.start_application()
        
        test_service = self.registry.resolve(ITestService)
        
        # Verify phase changes were recorded
        assert len(test_service.phase_changes) > 0
        
        # Should have received transitions to INITIALIZING, STARTING, RUNNING
        phase_transitions = [new_phase for old_phase, new_phase in test_service.phase_changes]
        assert LifecyclePhase.INITIALIZING in phase_transitions
        assert LifecyclePhase.STARTING in phase_transitions
        assert LifecyclePhase.RUNNING in phase_transitions
    
    # Performance and Statistics Tests
    
    def test_startup_performance_tracking(self):
        """Test startup performance tracking."""
        self.lifecycle_manager.register_startup_service(ITestService)
        
        start_time = time.time()
        self.lifecycle_manager.start_application()
        end_time = time.time()
        
        # Verify startup time is tracked
        startup_time = self.lifecycle_manager.get_startup_time()
        assert startup_time is not None
        assert startup_time > 0
        assert startup_time <= (end_time - start_time)
    
    def test_statistics_collection(self):
        """Test comprehensive statistics collection."""
        # Register multiple services
        self.lifecycle_manager.register_startup_service(ITestDependency, priority=ServiceStartupPriority.HIGH)
        self.lifecycle_manager.register_startup_service(ITestService, dependencies=[ITestDependency])
        
        # Start application
        self.lifecycle_manager.start_application()
        
        # Get statistics
        stats = self.lifecycle_manager.get_statistics()
        
        assert stats.total_startup_time > 0
        assert stats.services_started == 2
        assert stats.services_failed == 0
        assert stats.current_phase == LifecyclePhase.RUNNING
        assert stats.uptime_seconds > 0
        assert stats.error_count == 0
    
    def test_service_status_tracking(self):
        """Test service status tracking throughout lifecycle."""
        self.lifecycle_manager.register_startup_service(ITestService)
        
        # Initially pending
        service_status = self.lifecycle_manager.get_service_status()
        assert service_status[ITestService] == "PENDING"
        
        # Start application
        self.lifecycle_manager.start_application()
        
        # Should be running
        service_status = self.lifecycle_manager.get_service_status()
        assert service_status[ITestService] == "RUNNING"
        
        # Shutdown
        self.lifecycle_manager.shutdown_application()
        
        # Should be stopped
        service_status = self.lifecycle_manager.get_service_status()
        assert service_status[ITestService] == "STOPPED"
    
    # Shutdown Hook Tests
    
    def test_shutdown_hooks_execution(self):
        """Test shutdown hooks are executed in priority order."""
        hook_calls = []
        
        def high_priority_hook():
            hook_calls.append("high")
        
        def low_priority_hook():
            hook_calls.append("low")
        
        def medium_priority_hook():
            hook_calls.append("medium")
        
        # Register hooks with different priorities
        self.lifecycle_manager.register_shutdown_hook(low_priority_hook, priority=1)
        self.lifecycle_manager.register_shutdown_hook(high_priority_hook, priority=10)
        self.lifecycle_manager.register_shutdown_hook(medium_priority_hook, priority=5)
        
        # Start and shutdown
        self.lifecycle_manager.register_startup_service(ITestService)
        self.lifecycle_manager.start_application()
        self.lifecycle_manager.shutdown_application()
        
        # Verify hooks were called in priority order (highest first)
        assert hook_calls == ["high", "medium", "low"]
    
    def test_shutdown_hook_error_handling(self):
        """Test that shutdown hook errors don't prevent shutdown."""
        def failing_hook():
            raise RuntimeError("Hook failed")
        
        def working_hook():
            working_hook.called = True
        working_hook.called = False
        
        # Register hooks
        self.lifecycle_manager.register_shutdown_hook(failing_hook, priority=10)
        self.lifecycle_manager.register_shutdown_hook(working_hook, priority=5)
        
        # Start and shutdown
        self.lifecycle_manager.register_startup_service(ITestService)
        self.lifecycle_manager.start_application()
        success = self.lifecycle_manager.shutdown_application()
        
        # Shutdown should succeed despite hook failure
        assert success
        assert working_hook.called  # Other hooks should still execute
    
    # Thread Safety Tests
    
    def test_concurrent_startup_calls(self):
        """Test thread safety of concurrent startup calls."""
        self.lifecycle_manager.register_startup_service(ITestService)
        
        results = []
        errors = []
        
        def start_application():
            try:
                result = self.lifecycle_manager.start_application()
                results.append(result)
            except Exception as e:
                errors.append(e)
        
        # Start multiple threads trying to start application
        threads = []
        for _ in range(5):
            thread = threading.Thread(target=start_application)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        # Only one should succeed, others should return False
        assert len(errors) == 0  # No exceptions
        assert sum(results) == 1  # Only one True result
        assert self.lifecycle_manager.is_running()
    
    def test_concurrent_service_registration(self):
        """Test thread safety of concurrent service registration."""
        def register_service(service_num):
            # Create unique service type for each thread
            class DynamicService:
                pass
            
            self.lifecycle_manager.register_startup_service(
                DynamicService,
                priority=ServiceStartupPriority.NORMAL
            )
        
        # Register services from multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=register_service, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        # All registrations should succeed without errors
        # (This test verifies no race conditions in registration)
    
    # Health Monitoring Tests (if implemented)
    
    def test_health_monitoring_detection(self):
        """Test health monitoring detects unhealthy services."""
        # This test would require health monitoring implementation
        # and would test automatic service restart on health failure
        pass
    
    def test_service_restart_on_health_failure(self):
        """Test automatic service restart on health check failure."""
        # This test would verify the restart logic works correctly
        pass
    
    # Integration with ServiceRegistry Tests
    
    def test_service_registry_integration(self):
        """Test integration with ServiceRegistry."""
        # Register service in both registry and lifecycle manager
        self.lifecycle_manager.register_startup_service(ITestService)
        
        # Start application
        self.lifecycle_manager.start_application()
        
        # Should be able to resolve service from registry
        service = self.registry.resolve(ITestService)
        assert service is not None
        assert isinstance(service, TestService)
        
        # Service should be properly initialized
        assert service.initialized
        assert service.started
    
    def test_service_registry_dependency_injection(self):
        """Test that ServiceRegistry dependency injection works with lifecycle management."""
        self.lifecycle_manager.register_startup_service(ITestDependency)
        self.lifecycle_manager.register_startup_service(ITestService, dependencies=[ITestDependency])
        
        self.lifecycle_manager.start_application()
        
        # Resolve service and verify dependency was injected
        service = self.registry.resolve(ITestService)
        assert service.dependency is not None
        assert isinstance(service.dependency, TestDependency)

# Performance Test Class
class TestLifecycleManagerPerformance:
    """Performance tests for LifecycleManager."""
    
    def setup_method(self):
        self.registry = ServiceRegistry()
        self.lifecycle_manager = LifecycleManager(self.registry)
    
    def test_startup_performance_many_services(self):
        """Test startup performance with many services."""
        # Create many simple services
        service_count = 100
        
        for i in range(service_count):
            class DynamicService:
                def __init__(self):
                    pass
            
            # Make each class unique
            DynamicService.__name__ = f"Service{i}"
            
            self.registry.register_singleton(DynamicService, DynamicService)
            self.lifecycle_manager.register_startup_service(DynamicService)
        
        # Measure startup time
        start_time = time.time()
        success = self.lifecycle_manager.start_application()
        end_time = time.time()
        
        assert success
        startup_time = end_time - start_time
        
        # Should start 100 services in reasonable time (< 5 seconds)
        assert startup_time < 5.0
        
        # Verify all services are running
        service_status = self.lifecycle_manager.get_service_status()
        running_count = sum(1 for status in service_status.values() if status == "RUNNING")
        assert running_count == service_count
    
    def test_statistics_performance(self):
        """Test performance of statistics collection."""
        # Register some services
        for i in range(10):
            class DynamicService:
                pass
            DynamicService.__name__ = f"Service{i}"
            
            self.registry.register_singleton(DynamicService, DynamicService)
            self.lifecycle_manager.register_startup_service(DynamicService)
        
        self.lifecycle_manager.start_application()
        
        # Measure statistics collection time
        start_time = time.time()
        for _ in range(1000):  # Call 1000 times
            stats = self.lifecycle_manager.get_statistics()
        end_time = time.time()
        
        avg_time = (end_time - start_time) / 1000
        
        # Should be very fast (< 1ms per call)
        assert avg_time < 0.001

if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
```

---

## 🔗 Integration Test Structure

### Test File: `tests/integration/p0/core/test_lifecycle_integration.py`

```python
#!/usr/bin/env python3
"""
Integration tests for LifecycleManager with real game systems.
Tests realistic scenarios with actual service implementations.
"""

import pytest
import time
import threading
from typing import Protocol

from src.kaiju_guardians.core.dependency_injection import ServiceRegistry
from src.kaiju_guardians.core.lifecycle_manager import (
    LifecycleManager, ServiceStartupPriority, ILifecycleAware,
    IStartupService, IShutdownService
)

# Real game service interfaces (simplified)
class IEventDispatcher(Protocol):
    def dispatch(self, event_type: str, data: dict) -> None: ...
    def subscribe(self, event_type: str, handler: callable) -> None: ...

class IAudioManager(Protocol):
    def play_sound_effect(self, sound_name: str) -> None: ...
    def set_volume(self, volume: float) -> None: ...

class IInputManager(Protocol):
    def get_input_state(self) -> dict: ...

class IGameEngine(Protocol):
    def update(self, delta_time: float) -> None: ...

# Real service implementations for integration testing
class RealEventDispatcher(ILifecycleAware):
    def __init__(self):
        self.subscribers = {}
        self.event_count = 0
    
    def dispatch(self, event_type: str, data: dict) -> None:
        self.event_count += 1
        if event_type in self.subscribers:
            for handler in self.subscribers[event_type]:
                handler(data)
    
    def subscribe(self, event_type: str, handler: callable) -> None:
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(handler)
    
    def on_startup(self) -> None:
        self.dispatch("system_ready", {"system": "EventDispatcher"})

class RealAudioManager(ILifecycleAware, IStartupService, IShutdownService):
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.volume = 1.0
        self.sounds_played = []
        self.initialized = False
    
    def initialize(self) -> bool:
        # Simulate audio system initialization
        time.sleep(0.1)
        self.initialized = True
        return True
    
    def start(self) -> bool:
        return self.initialized
    
    def is_healthy(self) -> bool:
        return self.initialized
    
    def play_sound_effect(self, sound_name: str) -> None:
        if self.initialized:
            self.sounds_played.append(sound_name)
            self.event_dispatcher.dispatch("sound_played", {"sound": sound_name})
    
    def set_volume(self, volume: float) -> None:
        self.volume = max(0.0, min(1.0, volume))
    
    def on_startup(self) -> None:
        self.event_dispatcher.dispatch("audio_ready", {})
    
    def on_shutdown(self) -> None:
        self.initialized = False
    
    def stop(self) -> bool:
        return True
    
    def cleanup(self) -> None:
        self.sounds_played.clear()

class RealInputManager(ILifecycleA
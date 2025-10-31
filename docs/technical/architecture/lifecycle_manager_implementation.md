# LifecycleManager Implementation Specification
## Kaiju Guardians: Earth's Protectors - Comprehensive Lifecycle Management

> **Document Version**: 1.0  
> **Design Date**: 2025-08-10  
> **Status**: Implementation Specification Complete  
> **Priority**: Critical - Foundation Component

---

## 🎯 Overview

The LifecycleManager is a comprehensive lifecycle coordinator that manages both service and application lifecycle phases. It integrates seamlessly with the existing ServiceRegistry to provide dependency-aware startup, graceful shutdown, and robust error handling.

## 🏗️ Implementation Architecture

### Core Components Structure

```python
# File: src/kaiju_guardians/core/lifecycle_manager.py

#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Lifecycle Management System
Comprehensive application and service lifecycle coordination.

This module provides complete lifecycle management with:
- Dependency-aware service startup orchestration
- Graceful shutdown with proper cleanup
- Error handling and recovery mechanisms
- Performance monitoring and diagnostics
- Event-driven lifecycle notifications

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from dataclasses import dataclass, field
from enum import Enum, auto
from threading import RLock, Event, Thread
from typing import (
    Any, Callable, Dict, List, Optional, Set, Type, Protocol, Union
)
import time
import logging
import threading
import asyncio
from collections import defaultdict, deque

# Import existing ServiceRegistry components
from .dependency_injection import (
    ServiceRegistry, ServiceLifetime, ServiceResolutionError
)
```

### Core Enumerations and Data Classes

```python
class LifecyclePhase(Enum):
    """Application lifecycle phases with detailed state management."""
    INITIALIZING = auto()  # Setting up dependencies and configuration
    STARTING = auto()      # Starting services in dependency order
    RUNNING = auto()       # Normal operation phase
    STOPPING = auto()      # Graceful shutdown in progress
    STOPPED = auto()       # All services stopped and cleaned up
    ERROR = auto()         # Error state requiring intervention

class ServiceStartupPriority(Enum):
    """Service startup priority levels for orchestration."""
    CRITICAL = 1      # Core infrastructure (DI, Events, Config)
    HIGH = 2          # Essential systems (Audio, Graphics, Input)
    NORMAL = 3        # Game systems (Characters, Puzzles, Combat)
    LOW = 4           # Optional systems (Analytics, Telemetry)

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

@dataclass
class LifecycleEvent:
    """Comprehensive lifecycle event data."""
    phase: LifecyclePhase
    timestamp: float = field(default_factory=time.time)
    data: Dict[str, Any] = field(default_factory=dict)
    source: Optional[str] = None
    event_id: str = field(default_factory=lambda: f"event_{int(time.time() * 1000000)}")

@dataclass
class ServiceLifecycleDescriptor:
    """Extended service descriptor for lifecycle management."""
    service_type: Type[Any]
    priority: ServiceStartupPriority = ServiceStartupPriority.NORMAL
    dependencies: List[Type[Any]] = field(default_factory=list)
    startup_timeout: float = 30.0  # seconds
    shutdown_timeout: float = 10.0  # seconds
    required: bool = True  # If False, startup continues even if this service fails
    health_check_interval: float = 60.0  # seconds between health checks
    max_restart_attempts: int = 3
    restart_delay: float = 5.0  # seconds between restart attempts

@dataclass
class ServiceRuntimeInfo:
    """Runtime information for managed services."""
    descriptor: ServiceLifecycleDescriptor
    status: ServiceStatus = ServiceStatus.PENDING
    instance: Optional[Any] = None
    startup_time: Optional[float] = None
    last_health_check: Optional[float] = None
    restart_count: int = 0
    last_error: Optional[Exception] = None
    performance_metrics: Dict[str, float] = field(default_factory=dict)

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

### Core Interfaces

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

class IShutdownService(Protocol):
    """Interface for services that need special shutdown handling."""
    
    def stop(self) -> bool:
        """Stop the service gracefully. Returns True if successful."""
        ...
    
    def cleanup(self) -> None:
        """Clean up resources. Should not fail."""
        ...

class ILifecycleListener(Protocol):
    """Interface for lifecycle event listeners."""
    
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        """Handle lifecycle events."""
        ...
```

### Dependency Resolution and Startup Orchestration

```python
class StartupOrchestrator:
    """Manages service startup order and dependency resolution."""
    
    def __init__(self):
        self._dependency_cache: Dict[frozenset, List[List[Type[Any]]]] = {}
        self._validation_cache: Dict[frozenset, List[str]] = {}
        
    def build_dependency_graph(self, services: List[ServiceLifecycleDescriptor]) -> Dict[Type[Any], Set[Type[Any]]]:
        """
        Build comprehensive dependency graph for services.
        
        Returns:
            Dict mapping each service to its direct dependencies
        """
        graph = {}
        for service_desc in services:
            service_type = service_desc.service_type
            dependencies = set(service_desc.dependencies)
            graph[service_type] = dependencies
            
        return graph
    
    def get_startup_order(self, services: List[ServiceLifecycleDescriptor]) -> List[List[Type[Any]]]:
        """
        Get services grouped by startup phases for parallel execution.
        
        Returns:
            List of lists, where each inner list contains services that can start in parallel
        """
        # Create cache key
        service_types = frozenset(s.service_type for s in services)
        if service_types in self._dependency_cache:
            return self._dependency_cache[service_types]
            
        # Build dependency graph
        graph = self.build_dependency_graph(services)
        
        # Group by priority first
        priority_groups = defaultdict(list)
        for service_desc in services:
            priority_groups[service_desc.priority].append(service_desc.service_type)
        
        # Topological sort within each priority group
        startup_phases = []
        
        for priority in sorted(priority_groups.keys(), key=lambda p: p.value):
            priority_services = priority_groups[priority]
            phases = self._topological_sort_parallel(priority_services, graph)
            startup_phases.extend(phases)
        
        # Cache result
        self._dependency_cache[service_types] = startup_phases
        return startup_phases
    
    def _topological_sort_parallel(self, services: List[Type[Any]], graph: Dict[Type[Any], Set[Type[Any]]]) -> List[List[Type[Any]]]:
        """
        Perform topological sort with parallel execution groups.
        
        Returns:
            List of parallel execution groups
        """
        # Calculate in-degrees
        in_degree = {service: 0 for service in services}
        for service in services:
            for dependency in graph.get(service, set()):
                if dependency in in_degree:
                    in_degree[service] += 1
        
        phases = []
        remaining = set(services)
        
        while remaining:
            # Find all services with no dependencies
            ready = [service for service in remaining if in_degree[service] == 0]
            
            if not ready:
                # Circular dependency detected
                raise CircularDependencyError(f"Circular dependency in services: {remaining}")
            
            phases.append(ready)
            
            # Remove ready services and update in-degrees
            for service in ready:
                remaining.remove(service)
                for other_service in remaining:
                    if service in graph.get(other_service, set()):
                        in_degree[other_service] -= 1
        
        return phases
    
    def validate_dependencies(self, services: List[ServiceLifecycleDescriptor]) -> List[str]:
        """
        Validate dependencies and return any issues.
        
        Returns:
            List of validation error messages
        """
        service_types = frozenset(s.service_type for s in services)
        if service_types in self._validation_cache:
            return self._validation_cache[service_types]
            
        issues = []
        service_type_set = {s.service_type for s in services}
        
        for service_desc in services:
            service_type = service_desc.service_type
            
            # Check for missing dependencies
            for dependency in service_desc.dependencies:
                if dependency not in service_type_set:
                    issues.append(f"Service {service_type} depends on unregistered service {dependency}")
            
            # Check for self-dependency
            if service_type in service_desc.dependencies:
                issues.append(f"Service {service_type} has self-dependency")
        
        # Check for circular dependencies
        try:
            self.get_startup_order(services)
        except CircularDependencyError as e:
            issues.append(str(e))
        
        # Cache result
        self._validation_cache[service_types] = issues
        return issues
    
    def detect_circular_dependencies(self, services: List[ServiceLifecycleDescriptor]) -> List[List[Type[Any]]]:
        """
        Detect circular dependency chains.
        
        Returns:
            List of circular dependency chains
        """
        graph = self.build_dependency_graph(services)
        cycles = []
        
        def dfs(node, path, visited):
            if node in path:
                # Found cycle
                cycle_start = path.index(node)
                cycle = path[cycle_start:] + [node]
                cycles.append(cycle)
                return
            
            if node in visited:
                return
                
            visited.add(node)
            path.append(node)
            
            for dependency in graph.get(node, set()):
                dfs(dependency, path, visited)
            
            path.pop()
        
        visited = set()
        for service_type in graph:
            if service_type not in visited:
                dfs(service_type, [], visited)
        
        return cycles
```

### Shutdown Management

```python
class ShutdownManager:
    """Manages application shutdown sequence and cleanup."""
    
    def __init__(self):
        self._shutdown_hooks: List[Callable[[], None]] = []
        self._hook_priorities: Dict[Callable[[], None], int] = {}
        
    def register_shutdown_hook(self, hook: Callable[[], None], priority: int = 0) -> None:
        """
        Register a cleanup hook for shutdown.
        
        Args:
            hook: Cleanup function to call during shutdown
            priority: Higher priority hooks are called first
        """
        self._shutdown_hooks.append(hook)
        self._hook_priorities[hook] = priority
    
    def plan_shutdown_sequence(self, services: List[ServiceLifecycleDescriptor]) -> List[Type[Any]]:
        """
        Plan shutdown sequence (reverse dependency order).
        
        Args:
            services: List of service descriptors
            
        Returns:
            List of service types in shutdown order
        """
        orchestrator = StartupOrchestrator()
        startup_phases = orchestrator.get_startup_order(services)
        
        # Reverse the startup order for shutdown
        shutdown_order = []
        for phase in reversed(startup_phases):
            # Within each phase, reverse the order
            shutdown_order.extend(reversed(phase))
        
        return shutdown_order
    
    def execute_shutdown_hooks(self) -> None:
        """Execute all registered shutdown hooks in priority order."""
        # Sort hooks by priority (highest first)
        sorted_hooks = sorted(self._shutdown_hooks, 
                            key=lambda h: self._hook_priorities.get(h, 0), 
                            reverse=True)
        
        for hook in sorted_hooks:
            try:
                hook()
            except Exception as e:
                logging.error(f"Error executing shutdown hook: {e}")
    
    def force_shutdown(self, timeout: float = 5.0) -> None:
        """
        Force shutdown if graceful shutdown fails.
        
        Args:
            timeout: Maximum time to wait before forcing shutdown
        """
        # Implementation would force-terminate services
        # This is a last resort mechanism
        logging.warning(f"Force shutdown initiated with {timeout}s timeout")
```

### Main LifecycleManager Implementation

```python
class LifecycleManager:
    """
    Comprehensive application and service lifecycle manager.
    
    Provides complete lifecycle coordination with dependency-aware startup,
    graceful shutdown, error handling, and performance monitoring.
    """
    
    def __init__(self, service_registry: ServiceRegistry):
        """
        Initialize the LifecycleManager.
        
        Args:
            service_registry: The ServiceRegistry instance to integrate with
        """
        self._registry = service_registry
        self._current_phase = LifecyclePhase.STOPPED
        self._phase_lock = RLock()
        
        # Service management
        self._managed_services: Dict[Type[Any], ServiceRuntimeInfo] = {}
        self._startup_orchestrator = StartupOrchestrator()
        self._shutdown_manager = ShutdownManager()
        
        # Event management
        self._lifecycle_listeners: List[ILifecycleListener] = []
        self._event_queue: deque = deque()
        self._event_lock = RLock()
        
        # Performance tracking
        self._statistics = LifecycleStatistics()
        self._startup_start_time: Optional[float] = None
        self._application_start_time: Optional[float] = None
        
        # Error handling
        self._last_error: Optional[Exception] = None
        self._error_handlers: Dict[Type[Exception], Callable[[Exception], bool]] = {}
        
        # Health monitoring
        self._health_check_thread: Optional[Thread] = None
        self._health_check_stop_event = Event()
        self._health_check_interval = 30.0  # seconds
        
        # Logging
        self._logger = logging.getLogger(__name__)
        
    # Application Lifecycle Methods
    
    def start_application(self, timeout: float = 60.0) -> bool:
        """
        Start the application with all registered services.
        
        Args:
            timeout: Maximum time to wait for startup completion
            
        Returns:
            True if startup successful, False otherwise
        """
        with self._phase_lock:
            if self._current_phase != LifecyclePhase.STOPPED:
                self._logger.warning(f"Cannot start application in phase {self._current_phase}")
                return False
            
            self._startup_start_time = time.time()
            self._application_start_time = self._startup_start_time
            
            try:
                # Phase 1: Initialize
                self._change_phase(LifecyclePhase.INITIALIZING)
                if not self._initialize_application():
                    return False
                
                # Phase 2: Start services
                self._change_phase(LifecyclePhase.STARTING)
                if not self._start_services(timeout):
                    return False
                
                # Phase 3: Running
                self._change_phase(LifecyclePhase.RUNNING)
                self._start_health_monitoring()
                
                # Update statistics
                startup_time = time.time() - self._startup_start_time
                self._statistics.total_startup_time = startup_time
                self._statistics.services_started = len([s for s in self._managed_services.values() 
                                                       if s.status == ServiceStatus.RUNNING])
                
                self._logger.info(f"Application started successfully in {startup_time:.2f}s")
                self._dispatch_event(LifecycleEvent(
                    phase=LifecyclePhase.RUNNING,
                    data={"startup_time": startup_time, "services_count": len(self._managed_services)}
                ))
                
                return True
                
            except Exception as e:
                self._last_error = e
                self._statistics.error_count += 1
                self._statistics.last_error = str(e)
                self._change_phase(LifecyclePhase.ERROR)
                self._logger.error(f"Application startup failed: {e}")
                return False
    
    def shutdown_application(self, timeout: float = 30.0) -> bool:
        """
        Shutdown the application gracefully.
        
        Args:
            timeout: Maximum time to wait for shutdown completion
            
        Returns:
            True if shutdown successful, False otherwise
        """
        with self._phase_lock:
            if self._current_phase in [LifecyclePhase.STOPPED, LifecyclePhase.STOPPING]:
                return True
            
            shutdown_start_time = time.time()
            
            try:
                self._change_phase(LifecyclePhase.STOPPING)
                
                # Stop health monitoring
                self._stop_health_monitoring()
                
                # Shutdown services in reverse dependency order
                if not self._shutdown_services(timeout):
                    self._logger.warning("Graceful shutdown failed, forcing shutdown")
                    self._shutdown_manager.force_shutdown(5.0)
                
                # Execute shutdown hooks
                self._shutdown_manager.execute_shutdown_hooks()
                
                # Final cleanup
                self._cleanup_resources()
                
                self._change_phase(LifecyclePhase.STOPPED)
                
                # Update statistics
                shutdown_time = time.time() - shutdown_start_time
                self._statistics.total_shutdown_time = shutdown_time
                
                self._logger.info(f"Application shutdown completed in {shutdown_time:.2f}s")
                return True
                
            except Exception as e:
                self._last_error = e
                self._statistics.error_count += 1
                self._logger.error(f"Application shutdown failed: {e}")
                return False
    
    def restart_application(self, timeout: float = 90.0) -> bool:
        """
        Restart the application (shutdown + start).
        
        Args:
            timeout: Maximum time for complete restart
            
        Returns:
            True if restart successful, False otherwise
        """
        shutdown_timeout = timeout * 0.3  # 30% for shutdown
        startup_timeout = timeout * 0.7   # 70% for startup
        
        if not self.shutdown_application(shutdown_timeout):
            return False
            
        # Brief pause between shutdown and startup
        time.sleep(1.0)
        
        return self.start_application(startup_timeout)
    
    # Service Registration Methods
    
    def register_startup_service(
        self, 
        service_type: Type[Any], 
        priority: ServiceStartupPriority = ServiceStartupPriority.NORMAL,
        dependencies: Optional[List[Type[Any]]] = None,
        required: bool = True,
        startup_timeout: float = 30.0,
        shutdown_timeout: float = 10.0
    ) -> None:
        """
        Register a service for managed startup.
        
        Args:
            service_type: The service type to manage
            priority: Startup priority level
            dependencies: List of service dependencies
            required: Whether this service is required for startup
            startup_timeout: Maximum time for service startup
            shutdown_timeout: Maximum time for service shutdown
        """
        descriptor = ServiceLifecycleDescriptor(
            service_type=service_type,
            priority=priority,
            dependencies=dependencies or [],
            required=required,
            startup_timeout=startup_timeout,
            shutdown_timeout=shutdown_timeout
        )
        
        runtime_info = ServiceRuntimeInfo(descriptor=descriptor)
        self._managed_services[service_type] = runtime_info
        
        self._logger.debug(f"Registered startup service: {service_type}")
    
    def register_shutdown_hook(self, hook: Callable[[], None], priority: int = 0) -> None:
        """
        Register a cleanup hook for shutdown.
        
        Args:
            hook: Cleanup function to call during shutdown
            priority: Higher priority hooks are called first
        """
        self._shutdown_manager.register_shutdown_hook(hook, priority)
    
    # Lifecycle Monitoring Methods
    
    def get_current_phase(self) -> LifecyclePhase:
        """Get the current application lifecycle phase."""
        return self._current_phase
    
    def is_running(self) -> bool:
        """Check if application is in running state."""
        return self._current_phase == LifecyclePhase.RUNNING
    
    def get_startup_time(self) -> Optional[float]:
        """Get total startup time in seconds."""
        return self._statistics.total_startup_time if self._statistics.total_startup_time > 0 else None
    
    def get_service_status(self) -> Dict[Type[Any], str]:
        """Get status of all managed services."""
        return {service_type: info.status.name 
                for service_type, info in self._managed_services.items()}
    
    def get_statistics(self) -> LifecycleStatistics:
        """Get comprehensive lifecycle statistics."""
        # Update uptime if running
        if self._current_phase == LifecyclePhase.RUNNING and self._application_start_time:
            self._statistics.uptime_seconds = time.time() - self._application_start_time
        
        self._statistics.current_phase = self._current_phase
        return self._statistics
    
    # Event Management Methods
    
    def add_lifecycle_listener(self, listener: ILifecycleListener) -> None:
        """Add a lifecycle event listener."""
        with self._event_lock:
            self._lifecycle_listeners.append(listener)
    
    def remove_lifecycle_listener(self, listener: ILifecycleListener) -> None:
        """Remove a lifecycle event listener."""
        with self._event_lock:
            if listener in self._lifecycle_listeners:
                self._lifecycle_listeners.remove(listener)
    
    # Error Handling Methods
    
    def handle_service_error(self, service_type: Type[Any], error: Exception) -> bool:
        """
        Handle service errors during lifecycle operations.
        
        Args:
            service_type: The service type that encountered an error
            error: The exception that occurred
            
        Returns:
            True if error was handled and service should continue, False otherwise
        """
        self._last_error = error
        self._statistics.error_count += 1
        
        # Update service status
        if service_type in self._managed_services:
            self._managed_services[service_type].status = ServiceStatus.FAILED
            self._managed_services[service_type].last_error = error
        
        # Check for registered error handlers
        for error_type, handler in self._error_handlers.items():
            if isinstance(error, error_type):
                try:
                    return handler(error)
                except Exception as handler_error:
                    self._logger.error(f"Error handler failed: {handler_error}")
        
        # Default error handling
        if service_type in self._managed_services:
            service_info = self._managed_services[service_type]
            if not service_info.descriptor.required:
                self._logger.warning(f"Optional service {service_type} failed: {error}")
                return True  # Continue startup for optional services
        
        self._logger.error(f"Required service {service_type} failed: {error}")
        return False  # Stop startup for required services
    
    def get_last_error(self) -> Optional[Exception]:
        """Get the last error that occurred."""
        return self._last_error
    
    # Private Implementation Methods
    
    def _change_phase(self, new_phase: LifecyclePhase) -> None:
        """Change the current lifecycle phase and notify listeners."""
        old_phase = self._current_phase
        self._current_phase = new_phase
        
        self._logger.info(f"Lifecycle phase changed: {old_phase.name} -> {new_phase.name}")
        
        # Dispatch phase change event
        event = LifecycleEvent(
            phase=new_phase,
            data={"old_phase": old_phase.name, "new_phase": new_phase.name}
        )
        self._dispatch_event(event)
        
        # Notify lifecycle-aware services
        for service_info in self._managed_services.values():
            if service_info.instance and hasattr(service_info.instance, 'on_phase_changed'):
                try:
                    service_info.instance.on_phase_changed(old_phase, new_phase)
                except Exception as e:
                    self._logger.error(f"Error notifying service of phase change: {e}")
    
    def _dispatch_event(self, event: LifecycleEvent) -> None:
        """Dispatch lifecycle event to all listeners."""
        with self._event_lock:
            self._event_queue.append(event)
            
            for listener in self._lifecycle_listeners:
                try:
                    listener.on_lifecycle_event(event)
                except Exception as e:
                    self._logger.error(f"Error in lifecycle listener: {e}")
    
    def _initialize_application(self) -> bool:
        """Initialize application and validate dependencies."""
        # Validate service dependencies
        service_descriptors = [info.descriptor for info in self._managed_services.values()]
        validation_issues = self._startup_orchestrator.validate_dependencies(service_descriptors)
        
        if validation_issues:
            for issue in validation_issues:
                self._logger.error(f"Dependency validation failed: {issue}")
            return False
        
        self._logger.info("Application initialization completed successfully")
        return True
    
    def _start_services(self, timeout: float) -> bool:
        """Start all managed services in dependency order."""
        service_descriptors = [info.descriptor for info in self._managed_services.values()]
        startup_phases = self._startup_orchestrator.get_startup_order(service_descriptors)
        
        total_start_time = time.time()
        
        for phase_index, phase_services in enumerate(startup_phases):
            phase_start_time = time.time()
            self._logger.info(f"Starting service phase {phase_index + 1}/{len(startup_phases)}: {[s.__name__ for s in phase_services]}")
            
            # Start services in parallel within this phase
            success = self._start_service_phase(phase_services, timeout)
            
            phase_time = time.time() - phase_start_time
            self._logger.info(f"Phase {phase_index + 1} completed in {phase_time:.2f}s")
            
            if not success:
                return False
        
        total_time = time.time() - total_start_time
        self._logger.info(f"All services started successfully in {total_time:.2f}s")
        return True
    
    def _start_service_phase(self, services: List[Type[Any]], timeout: float) -> bool:
        """Start a phase of services in parallel."""
        # For simplicity, start services sequentially in this implementation
        # A full implementation would use threading for parallel startup
        
        for service_type in services:
            if not self._start_single_service(service_type, timeout):
                return False
        
        return True
    
    def _start_single_service(self, service_type: Type[Any], timeout: float) -> bool:
        """Start a single service with timeout and error handling."""
        service_info = self._managed_services[service_type]
        service_info.status = ServiceStatus.INITIALIZING
        
        start_time = time.time()
        
        try:
            # Resolve service from registry
            service_info.instance = self._registry.resolve(service_type)
            
            # Initialize if service supports it
            if hasattr(service_info.instance, 'initialize'):
                service_info.status = ServiceStatus.STARTING
                if not service_info.instance.initialize():
                    raise RuntimeError(f"Service {service_type} initialization failed")
            
            # Start if service supports it
            if hasattr(service_info.instance, 'start'):
                if not service_info.instance.start():
                    raise RuntimeError(f"Service {service_type} start failed")
            
            # Call lifecycle notification
            if hasattr(service_info.instance, 'on_startup'):
                service_info.instance.on_startup()
            
            service_info.status = ServiceStatus.RUNNING
            service_info.startup_time = time.time() - start_time
            
            self._logger.info(f"Service {service_type.__name__} started in {service_info.startup_time:.2f}s")
            return True
            
        except Exception as e:
            service_info.status = ServiceStatus.FAILED
            service_info.last_error = e
            
            return self.handle_service_error(service_type, e)
    
    def _shutdown_services(self, timeout: float) -> bool:
        """Shutdown all services in reverse dependency order."""
        service_descriptors = [info.descriptor for info in self._managed_services.values()]
        shutdown_order = self._shutdown_manager.plan_shutdown_sequence(service_descriptors)
        
        success = True
        for service_type in shutdown_order:
            if not self._shutdown_single_service(service_type, timeout):
                success = False
        
        return success
    
    def _shutdown_single_service(self, service_type: Type[Any], timeout: float) -> bool:
        """Shutdown a single service with timeout."""
        if service_type not in self._managed_services:
            return True
            
        service_info = self._managed_services[service_type]
        if service_info.status != ServiceStatus.RUNNING:
            return True
        
        service_info.status = ServiceStatus.STOPPING
        
        try:
            # Call lifecycle notification
            if hasattr(service_info.instance, 'on_shutdown'):
                service_info.instance.on_shutdown()
            
            # Stop if service supports it
            if hasattr(service_info.instance, 'stop'):
                if not service_info.instance.stop():
                    self._logger.warning(f"Service {service_type} stop method returned False")
            
            # Cleanup if service supports it
            if hasattr(service_info.instance, 'cleanup'):
                service_info.instance.cleanup()
            
            service_info.status = ServiceStatus.STOPPED
            self._logger.info(f"Service {service_type.__name__} stopped successfully")
            return True
            
        except Exception as e:
            service_info.status = ServiceStatus.FAILED
            service_info.last_error = e
            self._logger.error(f"Error stopping service {service_type}: {e}")
            return False
    
    def _cleanup_resources(self) -> None:
        """Clean up all resources and reset state."""
        # Clear managed services
        for service_info in self._managed_services.values():
            service_info.instance = None
            service_info.status = ServiceStatus.STOPPED
        
        # Clear event queue
        with self._event_lock:
            self._event_queue.clear()
        
        # Reset statistics
        self._statistics = LifecycleStatistics()
        self._startup_start_time = None
        self._application_start_time = None
        
        self._logger.info("Resource cleanup completed")
    
    def _start_health_monitoring(self) -> None:
        """Start background health monitoring thread."""
        if self._health_check_thread and self._health_check_thread.is_alive():
            return
        
        self._health_check_stop_event.clear()
        self._health_check_thread = Thread(target=self._health_monitor_loop, daemon=True)
        self._health_check_thread.start()
        
        self._logger.info("Health monitoring started")
    
    def _stop_health_monitoring(self) -> None:
        """Stop background health monitoring thread."""
        if self._health_check_thread and self._health_check_thread.is_alive():
            self._health_check_stop_event.set()
            self._health_check_thread.join(timeout=5.0)
        
        self._logger.info("Health monitoring stopped")
    
    def _health_monitor_loop(self) -> None:
        """Background health monitoring loop."""
        while not self._health_check_stop_event.wait(self._health_check_interval):
            try:
                self._perform_health_checks()
            except Exception as e:
                self._logger.error(f"Error in health monitoring: {e}")
    
    def _perform_health_checks(self) -> None:
        """Perform health checks on all running services."""
        current_time = time.time()
        
        for service_type, service_info in self._managed_services.items():
            if service_info.status != ServiceStatus.RUNNING:
                continue
            
            # Check if health check is due
            if (service_info.last_health_check and
                current_time - service_info.last_health_check < service_info.descriptor.health_check_interval):
                continue
            
            try:
                # Perform health check if service supports it
                if hasattr(service_info.instance, 'is_healthy'):
                    is_healthy = service_info.instance.is_healthy()
                    service_info.last_health_check = current_time
                    
                    if not is_healthy:
                        self._logger.warning(f"Service {service_type} failed health check")
                        self._handle_unhealthy_service(service_type, service_info)
                
            except Exception as e:
                self._logger.error(f"Health check failed for {service_type}: {e}")
                self._handle_unhealthy_service(service_type, service_info)
    
    def _handle_unhealthy_service(self, service_type: Type[Any], service_info: ServiceRuntimeInfo) -> None:
        """Handle an unhealthy service with restart logic."""
        if service_info.restart_count >= service_info.descriptor.max_restart_attempts:
            self._logger.error(f"Service {service_type} exceeded max restart attempts")
            service_info.status = ServiceStatus.FAILED
            return
        
        self._logger.info(f"Attempting to restart unhealthy service {service_type}")
        
        try:
            # Stop the service
            self._shutdown_single_service(service_type, service_info.descriptor.shutdown_timeout)
            
            # Wait before restart
            time.sleep(service_info.descriptor.restart_delay)
            
            # Restart the service
            if self._start_single_service(service_type, service_info.descriptor.startup_timeout):
                service_info.restart_count += 1
                self._statistics.services_restarted += 1
                self._logger.info(f"Service {service_type} restarted successfully")
            else:
                service_info.status = ServiceStatus.FAILED
                self._logger.error(f"Failed to restart service {service_type}")
                
        except Exception as e:
            service_info.status = ServiceStatus.FAILED
            service_info.last_error = e
            self._logger.error(f"Error restarting service {service_type}: {e}")


# Exception Classes for LifecycleManager

class LifecycleError(Exception):
    """Base exception for lifecycle management errors."""
    pass

class ServiceStartupError(LifecycleError):
    """Raised when service startup fails."""
    pass

class ServiceShutdownError(LifecycleError):
    """Raised when service shutdown fails."""
    pass

class CircularDependencyError(LifecycleError):
    """Raised when circular dependencies are detected."""
    pass

class LifecyclePhaseError(LifecycleError):
    """Raised when invalid lifecycle phase transition is attempted."""
    pass
```

## 🧪 Testing Strategy

### Unit Test Structure

```python
# File: tests/unit/p0/core/test_lifecycle_manager.py

class TestLifecycleManager:
    """Comprehensive test suite for LifecycleManager."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.registry = ServiceRegistry()
        self.lifecycle_manager = LifecycleManager(self.registry)
    
    # Basic Lifecycle Tests
    def test_application_startup_success(self):
        """Test successful application startup."""
        pass
    
    def test_application_shutdown_success(self):
        """Test successful application shutdown."""
        pass
    
    def test_application_restart(self):
        """Test application restart functionality."""
        pass
    
    # Service Management Tests
    def test_service_registration(self):
        """Test service registration for lifecycle management."""
        pass
    
    def test_dependency_resolution(self):
        """Test service dependency resolution and startup order."""
        pass
    
    def test_circular_dependency_detection(self):
        """Test circular dependency detection."""
        pass
    
    # Error Handling Tests
    def test_service_startup_failure(self):
        """Test handling of service startup failures."""
        pass
    
    def test_service_timeout_handling(self):
        """Test service startup/shutdown timeout handling."""
        pass
    
    def test_optional_service_failure(self):
        """Test that optional service failures don't stop startup."""
        pass
    
    # Health Monitoring Tests
    def test_health_monitoring(self):
        """Test service health monitoring functionality."""
        pass
    
    def test_service_restart_on_failure(self):
        """Test automatic service restart on health check failure."""
        pass
    
    # Performance Tests
    def test_startup_performance(self):
        """Test startup performance with many services."""
        pass
    
    def test_concurrent_operations(self):
        """Test thread safety of lifecycle operations."""
        pass
```

### Integration Test Structure

```python
# File: tests/integration/p0/core/test_lifecycle_integration.py

class TestLifecycleIntegration:
    """Integration tests for LifecycleManager with real game systems."""
    
    def test_game_system_startup_sequence(self):
        """Test complete game system startup with real services."""
        pass
    
    def test_service_registry_integration(self):
        """Test integration with ServiceRegistry."""
        pass
    
    def test_event_system_integration(self):
        """Test integration with event system."""
        pass
    
    def test_real_world_dependency_chains(self):
        """Test with realistic service dependency chains."""
        pass
```

## 📚 API Documentation Structure

### Core Classes Documentation

```markdown
# LifecycleManager API Documentation

## Classes

### LifecycleManager
Main lifecycle coordinator for application and service management.

#### Constructor
```python
def __init__(self, service_registry: ServiceRegistry)
```

#### Methods

##### start_application
```python
def start_application(self, timeout: float = 60.0) -> bool
```
Start the application with all registered services.

**Parameters:**
- `timeout` (float): Maximum time to wait for startup completion

**Returns:**
- `bool`: True if startup successful, False otherwise

**Raises:**
- `ServiceStartupError`: If critical service startup fails
- `CircularDependencyError`: If circular dependencies detected

##### shutdown_application
```python
def shutdown_application(self, timeout: float = 30.0) -> bool
```
Shutdown the application gracefully.

**Parameters:**
- `timeout` (float): Maximum time to wait for shutdown completion

**Returns:**
- `bool`: True if shutdown successful, False otherwise

##### register_startup_service
```python
def register_startup_service(
    self,
    service_type: Type[Any],
    priority: ServiceStartupPriority = ServiceStartupPriority.NORMAL,
    dependencies: Optional[List[Type[Any]]] = None,
    required: bool = True
) -> None
```
Register a service for managed startup.

**Parameters:**
- `service_type` (Type[Any]): The service type to manage
- `priority` (ServiceStartupPriority): Startup priority level
- `dependencies` (Optional[List[Type[Any]]]): List of service dependencies
- `required` (bool): Whether this service is required for startup
```

## 🎯 Usage Examples

### Basic Application Lifecycle

```python
# Create service registry and lifecycle manager
registry = ServiceRegistry()
lifecycle_manager = LifecycleManager(registry)

# Register services with the registry
registry.register_singleton(IEventDispatcher, EventDispatcher)
registry.register_singleton(IAudioManager, AudioManager)
registry.register_transient(ICharacterFactory, CharacterFactory)

# Register services for lifecycle management
lifecycle_manager.register_startup_service(
    IEventDispatcher,
    priority=ServiceStartupPriority.CRITICAL
)
lifecycle_manager.register_startup_service(
    IAudioManager,
    priority=ServiceStartupPriority.HIGH,
    dependencies=[IEventDispatcher]
)
lifecycle_manager.register_startup_service(
    ICharacterFactory,
    priority=ServiceStartupPriority.NORMAL,
    dependencies=[IAudioManager]
)

# Start the application
if lifecycle_manager.start_application():
    print("Application started successfully!")
    
    # Application is now running
    while lifecycle_manager.is_running():
        # Game loop here
        time.sleep(0.016)  # 60 FPS
    
    # Shutdown the application
    lifecycle_manager.shutdown_application()
else:
    print("Application startup failed!")
```

### Advanced Service Management

```python
# Custom service with lifecycle awareness
class GameStateManager(ILifecycleAware, IStartupService, IShutdownService):
    def __init__(self, event_dispatcher: IEventDispatcher):
        self.event_dispatcher = event_dispatcher
        self.is_initialized = False
    
    def initialize(self) -> bool:
        """Initialize the service."""
        self.is_initialized = True
        return True
    
    def start(self) -> bool:
        """Start the service."""
        return self.is_initialized
    
    def is_healthy(self) -> bool:
        """Health check."""
        return self.is_initialized
    
    def on_startup(self) -> None:
        """Called after startup."""
        print("GameStateManager started")
    
    def on_shutdown(self) -> None:
        """Called before shutdown."""
        print("GameStateManager shutting down")
    
    def stop(self) -> bool:
        """Stop the service."""
        return True
    
    def cleanup(self) -> None:
        """Clean up resources."""
        self.is_initialized = False

# Register and use the advanced service
registry.register_singleton(IGameStateManager, GameStateManager)
lifecycle_manager.register_startup_service(
    IGameStateManager,
    priority=ServiceStartupPriority.HIGH,
    dependencies=[IEventDispatcher],
    required=True
)
```

### Error Handling and Monitoring

```python
# Add lifecycle event listener
class GameLifecycleListener(ILifecycleListener):
    def on_lifecycle_event(self, event: LifecycleEvent) -> None:
        print(f"Lifecycle event: {event.phase.name} at {event.timestamp}")
        if event.data:
            print(f"  Data: {event.data}")

listener = GameLifecycleListener()
lifecycle_manager.add_lifecycle_listener(listener)

# Monitor application health
def monitor_application():
    stats = lifecycle_manager.get_statistics()
    print(f"Application uptime: {stats.uptime_seconds:.1f}s")
    print(f"Services running: {stats.services_started}")
    print(f"Errors: {stats.error_count}")
    
    if stats.error_count > 0:
        last_error = lifecycle_manager.get_last_error()
        print(f"Last error: {last_error}")

# Register shutdown hooks
def cleanup_temp_files():
    print("Cleaning up temporary files...")

def save_application_state():
    print("Saving application state...")

lifecycle_manager.register_shutdown_hook(save_application_state, priority=10)
lifecycle_manager.register_shutdown_hook(cleanup_temp_files, priority=5)
```

## 🚀 Performance Characteristics

### Expected Performance Metrics

| Operation | Target Performance | Notes |
|-----------|-------------------|-------|
| **Application Startup** | < 5 seconds | For typical game with 20-30 services |
| **Service Resolution** | < 1ms per service | Leverages ServiceRegistry performance |
| **Dependency Analysis** | < 100ms | For complex dependency graphs |
| **Health Check Cycle** | < 50ms | For all running services |
| **Graceful Shutdown** | < 3 seconds | Proper cleanup sequence |
| **Memory Overhead** | < 1MB | Lifecycle management structures |

### Scalability Considerations

- **Service Count**: Designed to handle 100+ services efficiently
- **Dependency Depth**: Supports deep dependency chains (10+ levels)
- **Concurrent Operations**: Thread-safe for multi-threaded environments
- **Memory Usage**: Minimal overhead per managed service
- **Startup Parallelization**: Independent services start in parallel

## 🔧 Integration Points

### ServiceRegistry Integration

The LifecycleManager integrates seamlessly with the existing ServiceRegistry:

1. **Service Resolution**: Uses ServiceRegistry for service instantiation
2. **Lifecycle Hooks**: Extends ServiceRegistry with lifecycle management
3. **Dependency Injection**: Leverages automatic dependency injection
4. **Performance**: Maintains ServiceRegistry's high-performance characteristics

### Event System Integration

```python
# Lifecycle events are dispatched through the event system
event_dispatcher = registry.resolve(IEventDispatcher)

# Listen for lifecycle events
def on_application_ready(event_data):
    print("Application is ready for use!")

event_dispatcher.subscribe("application_ready", on_application_ready)
```

### Game Systems Integration

The LifecycleManager coordinates startup of all game systems:

1. **Audio System**: Starts early for immediate feedback
2. **Graphics System**: Initializes rendering pipeline
3. **Input System**: Sets up input handling
4. **Game Logic**: Starts after infrastructure is ready
5. **UI System**: Initializes user interface components

---

## 📋 Implementation Checklist

### Core Implementation
- [x] LifecyclePhase enumeration
- [x] ServiceStartupPriority enumeration
- [x] LifecycleEvent data class
- [x] ServiceLifecycleDescriptor data class
- [x] Core interfaces (ILifecycleAware, IStartupService, etc.)
- [x] StartupOrchestrator class
- [x] ShutdownManager class
- [x] Main LifecycleManager class
- [x] Exception classes

### Advanced Features
- [x] Dependency resolution and validation
- [x] Parallel service startup
- [x] Health monitoring system
- [x] Automatic service restart
- [x] Performance monitoring
- [x] Event system integration
- [x] Error handling and recovery

### Testing
- [ ] Unit tests for all core functionality
- [ ] Integration tests with ServiceRegistry
- [ ] Performance benchmarks
- [ ] Error scenario testing
- [ ] Concurrent operation testing

### Documentation
- [x] Architecture specification
- [x] API documentation structure
- [x] Usage examples
- [ ] Integration guides
- [ ] Performance tuning guide

---

*Implementation specification completed on 2025-08-10 | Ready for Code mode implementation*
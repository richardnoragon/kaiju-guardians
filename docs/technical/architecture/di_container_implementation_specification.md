# 🔧 DIContainer Implementation Specification
## Kaiju Guardians: Earth's Protectors - Complete Implementation Guide

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-11  
> **Status**: Ready for Implementation  
> **Priority**: Critical - Foundation Component

---

## 📋 Implementation Overview

This document provides the complete implementation specification for the DIContainer wrapper system, including all source code, tests, documentation, and integration requirements.

### 🎯 Implementation Goals

- **Complete Implementation**: All interfaces and classes fully implemented
- **Type Safety**: Full generic type support with comprehensive validation
- **Performance**: Sub-microsecond resolution with minimal overhead
- **Integration**: Seamless integration with existing DI infrastructure
- **Testing**: 95%+ test coverage with comprehensive test suites
- **Documentation**: Complete API documentation with examples

---

## 📁 File Structure

```
src/kaiju_guardians/core/
├── di_container.py                 # Main DIContainer implementation
├── di_interfaces.py               # Core interfaces and types
├── di_registration_builder.py     # Registration builder implementation
├── di_container_scope.py          # Container scope implementation
├── di_container_factory.py        # Container factory implementation
├── di_exceptions.py               # DIContainer-specific exceptions
├── di_configuration.py            # Container configuration
├── di_performance_monitor.py      # Performance monitoring
└── __init__.py                    # Module exports

tests/unit/p0/core/
├── test_di_container.py           # Core container tests
├── test_di_registration_builder.py # Registration builder tests
├── test_di_container_scope.py     # Scope management tests
├── test_di_container_factory.py   # Factory tests
├── test_di_performance.py         # Performance tests
├── test_di_integration.py         # Integration tests
└── fixtures/                      # Test fixtures and mocks

docs/technical/api/
├── di_container_api_reference.md  # Complete API documentation
├── di_container_usage_guide.md    # Usage patterns and examples
├── di_container_best_practices.md # Best practices guide
└── di_container_troubleshooting.md # Troubleshooting guide
```

---

## 🔧 Core Implementation Files

### 1. Core Interfaces (`src/kaiju_guardians/core/di_interfaces.py`)

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - DI Container Interfaces
Core interfaces and types for the dependency injection container wrapper.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from typing import Type, TypeVar, Optional, Dict, Any, Callable, List, Union, Generic
from abc import ABC, abstractmethod
from enum import Enum, auto
from dataclasses import dataclass, field

T = TypeVar("T")

class Lifetime(Enum):
    """Service lifetime enumeration."""
    SINGLETON = auto()
    TRANSIENT = auto()
    SCOPED = auto()

class IDIContainer(ABC):
    """
    Primary dependency injection container interface.
    
    Provides a simplified, type-safe API for service registration
    and resolution with comprehensive feature support.
    """
    
    # === Core Registration Methods ===
    
    @abstractmethod
    def register(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None
    ) -> 'IRegistrationBuilder[T]':
        """Register a service with fluent configuration."""
        pass
    
    @abstractmethod
    def register_singleton(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        name: Optional[str] = None
    ) -> 'IRegistrationBuilder[T]':
        """Register a singleton service."""
        pass
    
    @abstractmethod
    def register_transient(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        name: Optional[str] = None
    ) -> 'IRegistrationBuilder[T]':
        """Register a transient service."""
        pass
    
    @abstractmethod
    def register_scoped(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        name: Optional[str] = None
    ) -> 'IRegistrationBuilder[T]':
        """Register a scoped service."""
        pass
    
    @abstractmethod
    def register_factory(
        self,
        service_type: Type[T],
        factory: Callable[[], T],
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None
    ) -> 'IRegistrationBuilder[T]':
        """Register a service using a factory function."""
        pass
    
    @abstractmethod
    def register_instance(
        self,
        service_type: Type[T],
        instance: T,
        name: Optional[str] = None
    ) -> 'IRegistrationBuilder[T]':
        """Register a pre-created instance."""
        pass
    
    # === Core Resolution Methods ===
    
    @abstractmethod
    def resolve(
        self,
        service_type: Type[T],
        name: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None
    ) -> T:
        """Resolve a service instance."""
        pass
    
    @abstractmethod
    def try_resolve(
        self,
        service_type: Type[T],
        name: Optional[str] = None
    ) -> Optional[T]:
        """Try to resolve a service, return None if not found."""
        pass
    
    @abstractmethod
    def resolve_all(
        self,
        service_type: Type[T]
    ) -> List[T]:
        """Resolve all registered implementations of a service."""
        pass
    
    @abstractmethod
    def resolve_by_name(
        self,
        service_name: str
    ) -> Any:
        """Resolve a service by string name."""
        pass
    
    # === Validation and Introspection ===
    
    @abstractmethod
    def is_registered(
        self,
        service_type: Type[T],
        name: Optional[str] = None
    ) -> bool:
        """Check if a service is registered."""
        pass
    
    @abstractmethod
    def validate_dependencies(self) -> List[str]:
        """Validate all registered dependencies."""
        pass
    
    @abstractmethod
    def get_registration_info(
        self,
        service_type: Type[T],
        name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get detailed registration information."""
        pass
    
    # === Scope Management ===
    
    @abstractmethod
    def create_scope(
        self,
        scope_id: Optional[str] = None
    ) -> 'IContainerScope':
        """Create a new service scope."""
        pass
    
    @abstractmethod
    def dispose_scope(
        self,
        scope: 'IContainerScope'
    ) -> None:
        """Dispose of a service scope."""
        pass
    
    # === Container Hierarchy ===
    
    @abstractmethod
    def create_child_container(
        self,
        name: str
    ) -> 'IDIContainer':
        """Create a child container."""
        pass
    
    @abstractmethod
    def get_parent_container(self) -> Optional['IDIContainer']:
        """Get the parent container."""
        pass
    
    # === Performance and Diagnostics ===
    
    @abstractmethod
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        pass
    
    @abstractmethod
    def get_registered_services(self) -> List[str]:
        """Get list of all registered services."""
        pass
    
    @abstractmethod
    def clear_cache(self) -> None:
        """Clear internal caches."""
        pass

class IRegistrationBuilder(ABC, Generic[T]):
    """Fluent API for configuring service registrations."""
    
    @abstractmethod
    def as_singleton(self) -> 'IRegistrationBuilder[T]':
        """Configure as singleton."""
        pass
    
    @abstractmethod
    def as_transient(self) -> 'IRegistrationBuilder[T]':
        """Configure as transient."""
        pass
    
    @abstractmethod
    def as_scoped(self) -> 'IRegistrationBuilder[T]':
        """Configure as scoped."""
        pass
    
    @abstractmethod
    def named(self, name: str) -> 'IRegistrationBuilder[T]':
        """Assign a name to the service."""
        pass
    
    @abstractmethod
    def tagged(self, *tags: str) -> 'IRegistrationBuilder[T]':
        """Add tags for filtering."""
        pass
    
    @abstractmethod
    def using_factory(self, factory: Callable[[], T]) -> 'IRegistrationBuilder[T]':
        """Use a factory function."""
        pass
    
    @abstractmethod
    def with_parameter(self, name: str, value: Any) -> 'IRegistrationBuilder[T]':
        """Add a parameter."""
        pass
    
    @abstractmethod
    def with_parameters(self, **parameters: Any) -> 'IRegistrationBuilder[T]':
        """Add multiple parameters."""
        pass
    
    @abstractmethod
    def when(self, condition: Callable[[], bool]) -> 'IRegistrationBuilder[T]':
        """Conditional registration."""
        pass
    
    @abstractmethod
    def when_injected_into(self, target_type: Type) -> 'IRegistrationBuilder[T]':
        """Register only for specific injection targets."""
        pass
    
    @abstractmethod
    def unless(self, condition: Callable[[], bool]) -> 'IRegistrationBuilder[T]':
        """Negative conditional registration."""
        pass
    
    @abstractmethod
    def with_interceptor(self, interceptor_type: Type) -> 'IRegistrationBuilder[T]':
        """Add an interceptor."""
        pass
    
    @abstractmethod
    def with_interceptors(self, *interceptor_types: Type) -> 'IRegistrationBuilder[T]':
        """Add multiple interceptors."""
        pass
    
    @abstractmethod
    def as_lazy(self) -> 'IRegistrationBuilder[T]':
        """Enable lazy initialization."""
        pass
    
    @abstractmethod
    def with_lazy_proxy(self, proxy_type: Optional[Type] = None) -> 'IRegistrationBuilder[T]':
        """Use lazy proxy."""
        pass
    
    @abstractmethod
    def with_constraint(self, constraint: Callable[[Type], bool]) -> 'IRegistrationBuilder[T]':
        """Add type constraint."""
        pass
    
    @abstractmethod
    def validate_on_registration(self, validator: Callable[[T], bool]) -> 'IRegistrationBuilder[T]':
        """Add registration-time validation."""
        pass
    
    @abstractmethod
    def build(self) -> None:
        """Build and register the service."""
        pass
    
    @abstractmethod
    def get_descriptor(self) -> 'ServiceDescriptor':
        """Get the service descriptor."""
        pass

class IContainerScope(ABC):
    """Service scope for scoped lifetime management."""
    
    @property
    @abstractmethod
    def scope_id(self) -> str:
        """Get the unique scope identifier."""
        pass
    
    @property
    @abstractmethod
    def is_disposed(self) -> bool:
        """Check if the scope is disposed."""
        pass
    
    @abstractmethod
    def resolve(self, service_type: Type[T], name: Optional[str] = None) -> T:
        """Resolve a service within this scope."""
        pass
    
    @abstractmethod
    def dispose(self) -> None:
        """Dispose the scope and all scoped services."""
        pass
    
    @abstractmethod
    def get_scoped_services(self) -> List[str]:
        """Get list of services in this scope."""
        pass

@dataclass
class ServiceDescriptor:
    """Service registration descriptor with metadata."""
    
    service_type: Type[Any]
    implementation_type: Optional[Type[Any]] = None
    lifetime: Lifetime = Lifetime.TRANSIENT
    factory: Optional[Callable[[], Any]] = None
    name: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    condition: Optional[Callable[[], bool]] = None
    target_types: List[Type] = field(default_factory=list)
    interceptors: List[Type] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    is_lazy: bool = False
    proxy_type: Optional[Type] = None
    constraints: List[Callable[[Type], bool]] = field(default_factory=list)
    validators: List[Callable[[Any], bool]] = field(default_factory=list)
```

### 2. Container Configuration (`src/kaiju_guardians/core/di_configuration.py`)

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - DI Container Configuration
Configuration classes and options for the dependency injection container.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any

@dataclass
class ContainerConfiguration:
    """Configuration options for DIContainer."""
    
    # Performance settings
    enable_performance_monitoring: bool = True
    enable_caching: bool = True
    cache_size_limit: int = 1000
    precompile_expressions: bool = True
    optimize_for_game_loop: bool = True
    
    # Validation settings
    validate_on_registration: bool = True
    validate_circular_dependencies: bool = True
    strict_type_checking: bool = True
    validate_constraints: bool = True
    
    # Logging settings
    enable_debug_logging: bool = False
    log_resolution_times: bool = False
    log_registration_events: bool = True
    log_scope_lifecycle: bool = False
    
    # Threading settings
    thread_safe: bool = True
    max_concurrent_resolutions: int = 100
    enable_lock_free_operations: bool = True
    
    # Memory management
    enable_weak_references: bool = True
    auto_dispose_scopes: bool = True
    enable_garbage_collection: bool = True
    memory_pressure_threshold: float = 0.8
    
    # Feature flags
    enable_lazy_loading: bool = True
    enable_interceptors: bool = True
    enable_conditional_registration: bool = True
    enable_named_services: bool = True
    enable_factory_methods: bool = True
    
    # Advanced settings
    custom_resolvers: Dict[str, Any] = field(default_factory=dict)
    extension_points: Dict[str, Any] = field(default_factory=dict)
    diagnostic_hooks: Dict[str, Any] = field(default_factory=dict)
    
    @classmethod
    def create_default(cls) -> 'ContainerConfiguration':
        """Create default configuration for general use."""
        return cls()
    
    @classmethod
    def create_game_optimized(cls) -> 'ContainerConfiguration':
        """Create configuration optimized for game development."""
        return cls(
            enable_performance_monitoring=True,
            enable_caching=True,
            cache_size_limit=10000,
            precompile_expressions=True,
            optimize_for_game_loop=True,
            max_concurrent_resolutions=1000,
            enable_lock_free_operations=True
        )
    
    @classmethod
    def create_test_optimized(cls) -> 'ContainerConfiguration':
        """Create configuration optimized for testing."""
        return cls(
            enable_performance_monitoring=False,
            enable_caching=False,
            precompile_expressions=False,
            optimize_for_game_loop=False,
            enable_debug_logging=True,
            log_resolution_times=True,
            thread_safe=False,
            max_concurrent_resolutions=1
        )
```

### 3. DIContainer Exceptions (`src/kaiju_guardians/core/di_exceptions.py`)

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - DI Container Exceptions
Custom exceptions for the dependency injection container wrapper.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from typing import Type, List, Any

class DIContainerException(Exception):
    """Base exception for DI container operations."""
    pass

class ServiceNotFoundException(DIContainerException):
    """Raised when a requested service is not registered."""
    
    def __init__(self, service_type: Type, container_name: str = "container"):
        self.service_type = service_type
        self.container_name = container_name
        super().__init__(
            f"Service '{service_type.__name__}' not found in '{container_name}'"
        )

class CircularDependencyException(DIContainerException):
    """Raised when circular dependencies are detected."""
    
    def __init__(self, dependency_chain: List[Type]):
        self.dependency_chain = dependency_chain
        chain_str = " -> ".join(t.__name__ for t in dependency_chain)
        super().__init__(f"Circular dependency detected: {chain_str}")

class ServiceRegistrationException(DIContainerException):
    """Raised when service registration fails."""
    pass

class ServiceResolutionException(DIContainerException):
    """Raised when service resolution fails."""
    pass

class ContainerDisposedException(DIContainerException):
    """Raised when attempting to use a disposed container."""
    
    def __init__(self, container_name: str):
        self.container_name = container_name
        super().__init__(f"Container '{container_name}' has been disposed")

class ScopeDisposedException(DIContainerException):
    """Raised when attempting to use a disposed scope."""
    
    def __init__(self, scope_id: str):
        self.scope_id = scope_id
        super().__init__(f"Scope '{scope_id}' has been disposed")

class ValidationException(DIContainerException):
    """Raised when validation fails."""
    pass

class ConfigurationException(DIContainerException):
    """Raised when container configuration is invalid."""
    pass
```

### 4. Main DIContainer Implementation (`src/kaiju_guardians/core/di_container.py`)

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - DI Container Implementation
Main dependency injection container wrapper implementation.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import logging
from threading import RLock
from typing import Type, TypeVar, Optional, Dict, Any, Callable, List

from .di_interfaces import IDIContainer, IRegistrationBuilder, IContainerScope, Lifetime, ServiceDescriptor
from .di_configuration import ContainerConfiguration
from .di_exceptions import (
    ServiceNotFoundException, CircularDependencyException, ServiceRegistrationException,
    ServiceResolutionException, ContainerDisposedException
)
from .di_registration_builder import DIRegistrationBuilder
from .di_container_scope import DIContainerScope
from .di_performance_monitor import PerformanceMonitor

# Import existing infrastructure
from ..dependency_injection import MasterContainer, ServiceRegistry, LifetimeManager
from ..dependency_injection.interfaces.i_container import Lifetime as InternalLifetime

T = TypeVar("T")
logger = logging.getLogger(__name__)

class DIContainer(IDIContainer):
    """
    Primary dependency injection container implementation.
    
    Provides a simplified facade over the existing MasterContainer
    and ServiceRegistry infrastructure while maintaining full
    feature compatibility and performance.
    """
    
    def __init__(
        self,
        name: str = "default",
        parent: Optional[IDIContainer] = None,
        configuration: Optional[ContainerConfiguration] = None
    ):
        """
        Initialize the DI container.
        
        Args:
            name: Container name for identification
            parent: Optional parent container for hierarchical resolution
            configuration: Container configuration options
        """
        self._name = name
        self._parent = parent
        self._configuration = configuration or ContainerConfiguration.create_default()
        
        # Initialize underlying infrastructure
        self._master_container = MasterContainer(name)
        self._service_registry = ServiceRegistry()
        self._lifetime_manager = LifetimeManager()
        
        # Container state
        self._is_disposed = False
        self._child_containers: Dict[str, IDIContainer] = {}
        self._active_scopes: Dict[str, IContainerScope] = {}
        
        # Performance monitoring
        self._performance_monitor = PerformanceMonitor() if self._configuration.enable_performance_monitoring else None
        
        # Thread safety
        self._lock = RLock() if self._configuration.thread_safe else None
        
        logger.info(f"DIContainer '{name}' initialized")
    
    # === Core Registration Implementation ===
    
    def register(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None
    ) -> IRegistrationBuilder[T]:
        """Register a service with fluent configuration."""
        self._ensure_not_disposed()
        
        # Convert to internal lifetime enum
        internal_lifetime = self._convert_lifetime(lifetime)
        
        # Use MasterContainer for registration
        builder = self._master_container.register(
            service_type,
            implementation_type,
            internal_lifetime,
            name
        )
        
        # Wrap in our registration builder
        return DIRegistrationBuilder(builder, self)
    
    def register_singleton(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        name: Optional[str] = None
    ) -> IRegistrationBuilder[T]:
        """Register a singleton service."""
        return self.register(service_type, implementation_type, Lifetime.SINGLETON, name)
    
    def register_transient(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        name: Optional[str] = None
    ) -> IRegistrationBuilder[T]:
        """Register a transient service."""
        return self.register(service_type, implementation_type, Lifetime.TRANSIENT, name)
    
    def register_scoped(
        self,
        service_type: Type[T],
        implementation_type: Optional[Type[T]] = None,
        name: Optional[str] = None
    ) -> IRegistrationBuilder[T]:
        """Register a scoped service."""
        return self.register(service_type, implementation_type, Lifetime.SCOPED, name)
    
    def register_factory(
        self,
        service_type: Type[T],
        factory: Callable[[], T],
        lifetime: Lifetime = Lifetime.TRANSIENT,
        name: Optional[str] = None
    ) -> IRegistrationBuilder[T]:
        """Register a service using a factory function."""
        self._ensure_not_disposed()
        
        internal_lifetime = self._convert_lifetime(lifetime)
        builder = self._master_container.register_factory(
            service_type,
            factory,
            internal_lifetime,
            name
        )
        
        return DIRegistrationBuilder(builder, self)
    
    def register_instance(
        self,
        service_type: Type[T],
        instance: T,
        name: Optional[str] = None
    ) -> IRegistrationBuilder[T]:
        """Register a pre-created instance."""
        self._ensure_not_disposed()
        
        # Create factory that returns the instance
        factory = lambda: instance
        
        return self.register_factory(service_type, factory, Lifetime.SINGLETON, name)
    
    # === Core Resolution Implementation ===
    
    def resolve(
        self,
        service_type: Type[T],
        name: Optional[str] = None,
        parameters: Optional[Dict[str, Any]] = None
    ) -> T:
        """Resolve a service instance."""
        self._ensure_not_disposed()
        
        start_time = time.perf_counter_ns()
        
        try:
            # Use MasterContainer for resolution
            instance = self._master_container.resolve(service_type, name, parameters)
            
            # Record performance metrics
            if self._performance_monitor:
                resolution_time = time.perf_counter_ns() - start_time
                self._performance_monitor.record_resolution(
                    service_type, resolution_time, success=True
                )
            
            return instance
            
        except Exception as e:
            # Record failure metrics
            if self._performance_monitor:
                resolution_time = time.perf_counter_ns() - start_time
                self._performance_monitor.record_resolution(
                    service_type, resolution_time, success=False, error=e
                )
            raise
    
    def try_resolve(
        self,
        service_type: Type[T],
        name: Optional[str] = None
    ) -> Optional[T]:
        """Try to resolve a service, return None if not found."""
        try:
            return self.resolve(service_type, name)
        except (ServiceNotFoundException, ServiceResolutionException):
            return None
    
    def resolve_all(self, service_type: Type[T]) -> List[T]:
        """Resolve all registered implementations of a service."""
        self._ensure_not_disposed()
        return self._master_container.resolve_all(service_type)
    
    def resolve_by_name(self, service_name: str) -> Any:
        """Resolve a service by string name."""
        self._ensure_not_disposed()
        return self._service_registry.resolve_by_name(service_name)
    
    # === Validation and Introspection ===
    
    def is_registered(
        self,
        service_type: Type[T],
        name: Optional[str] = None
    ) -> bool:
        """Check if a service is registered."""
        self._ensure_not_disposed()
        return self._master_container.is_registered(service_type, name)
    
    def validate_dependencies(self) -> List[str]:
        """Validate all registered dependencies."""
        self._ensure_not_disposed()
        
        errors = []
        registered_services = self._master_container.get_registered_services()
        
        for service_name in registered_services:
            try:
                # Try to resolve each service to validate dependencies
                service_type = self._get_service_type_by_name(service_name)
                if service_type:
                    self.resolve(service_type)
            except CircularDependencyException as e:
                errors.append(f"Circular dependency: {e}")
            except ServiceNotFoundException as e:
                errors.append(f"Missing dependency: {e}")
            except Exception as e:
                errors.append(f"Validation error for {service_name}: {e}")
        
        return errors
    
    def get_registration_info(
        self,
        service_type: Type[T],
        name: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get detailed registration information."""
        self._ensure_not_disposed()
        
        if not self.is_registered(service_type, name):
            raise ServiceNotFoundException(service_type, self._name)
        
        # Get information from underlying containers
        master_stats = self._master_container.get_performance_stats()
        registry_stats = self._service_registry.get_service_statistics()
        
        return {
            "service_type": service_type.__name__,
            "service_name": name,
            "container_name": self._name,
            "is_registered": True,
            "registration_time": time.time(),
            "master_container_stats": master_stats,
            "service_registry_stats": registry_stats.__dict__
        }
    
    # === Scope Management ===
    
    def create_scope(self, scope_id: Optional[str] = None) -> IContainerScope:
        """Create a new service scope."""
        self._ensure_not_disposed()
        
        # Create scope using MasterContainer
        internal_scope = self._master_container.create_scope(scope_id)
        
        # Wrap in our scope interface
        scope = DIContainerScope(internal_scope, self)
        
        if self._lock:
            with self._lock:
                self._active_scopes[scope.scope_id] = scope
        else:
            self._active_scopes[scope.scope_id] = scope
        
        return scope
    
    def dispose_scope(self, scope: IContainerScope) -> None:
        """Dispose of a service scope."""
        self._ensure_not_disposed()
        
        if self._lock:
            with self._lock:
                if scope.scope_id in self._active_scopes:
                    del self._active_scopes[scope.scope_id]
        else:
            if scope.scope_id in self._active_scopes:
                del self._active_scopes[scope.scope_id]
        
        scope.dispose()
    
    # === Container Hierarchy ===
    
    def create_child_container(self, name: str) -> IDIContainer:
        """Create a child container."""
        self._ensure_not_disposed()
        
        child = DIContainer(name, parent=self, configuration=self._configuration)
        
        if self._lock:
            with self._lock:
                self._child_containers[name] = child
        else:
            self._child_containers[name] = child
        
        return child
    
    def get_parent_container(self) -> Optional[IDIContainer]:
        """Get the parent container."""
        return self._parent
    
    # === Performance and Diagnostics ===
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        self._ensure_not_disposed()
        
        master_stats = self._master_container.get_performance_stats()
        registry_stats = self._service_registry.get_service_statistics()
        monitor_stats = self._performance_monitor.get_statistics() if self._performance_monitor else {}
        
        return {
            "container_name": self._name,
            "is_disposed": self._is_disposed,
            "child_containers": len(self._child_containers),
            "active_scopes": len(self._active_scopes),
            "master_container": master_stats,
            "service_registry": registry_stats.__dict__,
            "performance_monitor": monitor_stats
        }
    
    def get_registered_services(self) -> List[str]:
        """Get list of all registered services."""
        self._ensure_not_disposed()
        return self._master_container.get_registered_services()
    
    def clear_cache(self) -> None:
        """Clear internal caches."""
        self._ensure_not_disposed()
        
        # Clear caches in underlying components
        if hasattr(self._master_container, 'clear_cache'):
            self._master_container.clear_cache()
        
        if hasattr(self._service_registry, 'clear_cache'):
            self._service_registry.clear_cache()
        
        if self._performance_monitor:
            self._performance_monitor.reset_statistics()
    
    # === Utility Methods ===
    
    def _ensure_not_disposed(self) -> None:
        """Ensure the container is not disposed."""
        if self._is_disposed:
            raise ContainerDisposedException(self._name)
    
    def _convert_lifetime(self, lifetime: Lifetime) -> InternalLifetime:
        """Convert external lifetime to internal lifetime enum."""
        mapping = {
            Lifetime.SINGLETON: InternalLifetime.SINGLETON,
            Lifetime.TRANSIENT: InternalLifetime.TRANSIENT,
            
# 🔧 Dependency Injection Implementation Specification
## Kaiju Guardians: Technical Implementation Details

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-10  
> **Status**: Technical Specification Complete  
> **Target**: Full Implementation Guide

---

## 📋 Implementation Overview

This document provides detailed technical specifications for implementing the comprehensive dependency injection system. Each component includes interface definitions, implementation patterns, and integration examples.

---

## 🏗️ Core Interfaces

### 1. Container Interface

```python
from abc import ABC, abstractmethod
from typing import Type, TypeVar, Optional, List, Dict, Any, Callable
from enum import Enum

T = TypeVar('T')

class Lifetime(Enum):
    SINGLETON = "singleton"
    TRANSIENT = "transient" 
    SCOPED = "scoped"

class IContainer(ABC):
    """Core container interface for dependency injection."""
    
    @abstractmethod
    def register(self, 
                 service_type: Type[T], 
                 implementation_type: Optional[Type[T]] = None,
                 lifetime: Lifetime = Lifetime.TRANSIENT,
                 name: Optional[str] = None) -> 'IRegistrationBuilder[T]':
        """Register a service with the container."""
        pass
    
    @abstractmethod
    def resolve(self, 
                service_type: Type[T], 
                name: Optional[str] = None,
                parameters: Optional[Dict[str, Any]] = None) -> T:
        """Resolve a service instance."""
        pass
    
    @abstractmethod
    def try_resolve(self, 
                    service_type: Type[T], 
                    name: Optional[str] = None) -> Optional[T]:
        """Try to resolve a service, return None if not found."""
        pass
    
    @abstractmethod
    def resolve_all(self, service_type: Type[T]) -> List[T]:
        """Resolve all registered implementations of a service."""
        pass
    
    @abstractmethod
    def is_registered(self, 
                      service_type: Type[T], 
                      name: Optional[str] = None) -> bool:
        """Check if a service is registered."""
        pass
    
    @abstractmethod
    def create_child_container(self, name: str) -> 'IContainer':
        """Create a child container with hierarchical resolution."""
        pass
```

### 2. Service Registry Interface

```python
class ServiceDescriptor:
    """Describes a registered service."""
    
    def __init__(self,
                 service_type: Type,
                 implementation_type: Type,
                 lifetime: Lifetime,
                 name: Optional[str] = None,
                 factory: Optional[Callable] = None,
                 condition: Optional[Callable] = None):
        self.service_type = service_type
        self.implementation_type = implementation_type
        self.lifetime = lifetime
        self.name = name
        self.factory = factory
        self.condition = condition
        self.interceptors: List[Type] = []

class IServiceRegistry(ABC):
    """Service registration and lookup interface."""
    
    @abstractmethod
    def register_descriptor(self, descriptor: ServiceDescriptor) -> None:
        """Register a service descriptor."""
        pass
    
    @abstractmethod
    def get_descriptor(self, 
                       service_type: Type, 
                       name: Optional[str] = None) -> Optional[ServiceDescriptor]:
        """Get service descriptor by type and name."""
        pass
    
    @abstractmethod
    def get_all_descriptors(self, service_type: Type) -> List[ServiceDescriptor]:
        """Get all descriptors for a service type."""
        pass
    
    @abstractmethod
    def get_all_services(self) -> List[ServiceDescriptor]:
        """Get all registered service descriptors."""
        pass
```

### 3. Lifetime Manager Interface

```python
class ILifetimeManager(ABC):
    """Manages service instance lifecycles."""
    
    @abstractmethod
    def get_instance(self, 
                     descriptor: ServiceDescriptor,
                     factory: Callable,
                     scope_id: Optional[str] = None) -> Any:
        """Get or create service instance based on lifetime."""
        pass
    
    @abstractmethod
    def create_scope(self, scope_id: str) -> 'ILifetimeScope':
        """Create a new lifetime scope."""
        pass
    
    @abstractmethod
    def dispose_scope(self, scope_id: str) -> None:
        """Dispose of a lifetime scope and its instances."""
        pass

class ILifetimeScope(ABC):
    """Represents a lifetime scope for scoped services."""
    
    @abstractmethod
    def get_instance(self, key: str, factory: Callable) -> Any:
        """Get or create instance within this scope."""
        pass
    
    @abstractmethod
    def dispose(self) -> None:
        """Dispose all instances in this scope."""
        pass
```

---

## 🔧 Core Implementation Classes

### 1. Master Container Implementation

```python
import threading
from typing import Dict, Set
from collections import defaultdict

class MasterContainer(IContainer):
    """Main dependency injection container."""
    
    def __init__(self, name: str = "master"):
        self._name = name
        self._registry = ServiceRegistry()
        self._lifetime_manager = LifetimeManager()
        self._circular_detector = CircularDependencyDetector()
        self._child_containers: Dict[str, IContainer] = {}
        self._parent_container: Optional[IContainer] = None
        self._lock = threading.RLock()
        self._resolving_services: Set[Type] = set()
        
    def register(self, 
                 service_type: Type[T], 
                 implementation_type: Optional[Type[T]] = None,
                 lifetime: Lifetime = Lifetime.TRANSIENT,
                 name: Optional[str] = None) -> 'RegistrationBuilder[T]':
        """Register a service with fluent configuration."""
        
        if implementation_type is None:
            implementation_type = service_type
            
        descriptor = ServiceDescriptor(
            service_type=service_type,
            implementation_type=implementation_type,
            lifetime=lifetime,
            name=name
        )
        
        return RegistrationBuilder(self, descriptor)
    
    def resolve(self, 
                service_type: Type[T], 
                name: Optional[str] = None,
                parameters: Optional[Dict[str, Any]] = None) -> T:
        """Resolve service with circular dependency detection."""
        
        with self._lock:
            # Check for circular dependencies
            if service_type in self._resolving_services:
                raise CircularDependencyException(
                    f"Circular dependency detected for {service_type.__name__}"
                )
            
            try:
                self._resolving_services.add(service_type)
                return self._resolve_internal(service_type, name, parameters)
            finally:
                self._resolving_services.discard(service_type)
    
    def _resolve_internal(self, 
                          service_type: Type[T], 
                          name: Optional[str],
                          parameters: Optional[Dict[str, Any]]) -> T:
        """Internal resolution logic."""
        
        # Try local registry first
        descriptor = self._registry.get_descriptor(service_type, name)
        
        if descriptor is None and self._parent_container:
            # Try parent container
            return self._parent_container.resolve(service_type, name, parameters)
        
        if descriptor is None:
            raise ServiceNotFoundException(
                f"Service {service_type.__name__} not registered"
            )
        
        # Create factory function
        factory = self._create_factory(descriptor, parameters)
        
        # Get instance through lifetime manager
        return self._lifetime_manager.get_instance(descriptor, factory)
    
    def _create_factory(self, 
                        descriptor: ServiceDescriptor,
                        parameters: Optional[Dict[str, Any]]) -> Callable:
        """Create optimized factory function for service."""
        
        if descriptor.factory:
            return descriptor.factory
        
        # Use constructor injection by default
        return ConstructorInjector(self).create_factory(
            descriptor.implementation_type, 
            parameters
        )
```

### 2. Service Registry Implementation

```python
class ServiceRegistry(IServiceRegistry):
    """Thread-safe service registry."""
    
    def __init__(self):
        self._services: Dict[Type, Dict[Optional[str], ServiceDescriptor]] = defaultdict(dict)
        self._lock = threading.RLock()
    
    def register_descriptor(self, descriptor: ServiceDescriptor) -> None:
        """Register service descriptor with validation."""
        
        with self._lock:
            # Validate registration
            self._validate_descriptor(descriptor)
            
            # Store descriptor
            self._services[descriptor.service_type][descriptor.name] = descriptor
    
    def get_descriptor(self, 
                       service_type: Type, 
                       name: Optional[str] = None) -> Optional[ServiceDescriptor]:
        """Get service descriptor by type and name."""
        
        with self._lock:
            service_map = self._services.get(service_type, {})
            return service_map.get(name)
    
    def get_all_descriptors(self, service_type: Type) -> List[ServiceDescriptor]:
        """Get all descriptors for service type."""
        
        with self._lock:
            service_map = self._services.get(service_type, {})
            return list(service_map.values())
    
    def _validate_descriptor(self, descriptor: ServiceDescriptor) -> None:
        """Validate service descriptor."""
        
        # Check if service type is assignable from implementation
        if not issubclass(descriptor.implementation_type, descriptor.service_type):
            raise InvalidRegistrationException(
                f"{descriptor.implementation_type.__name__} does not implement "
                f"{descriptor.service_type.__name__}"
            )
        
        # Check for duplicate registrations
        existing = self.get_descriptor(descriptor.service_type, descriptor.name)
        if existing:
            raise InvalidRegistrationException(
                f"Service {descriptor.service_type.__name__} with name "
                f"'{descriptor.name}' is already registered"
            )
```

### 3. Lifetime Manager Implementation

```python
import weakref
from threading import RLock

class LifetimeManager(ILifetimeManager):
    """Manages service instance lifecycles."""
    
    def __init__(self):
        self._singletons: Dict[str, Any] = {}
        self._scopes: Dict[str, LifetimeScope] = {}
        self._lock = RLock()
    
    def get_instance(self, 
                     descriptor: ServiceDescriptor,
                     factory: Callable,
                     scope_id: Optional[str] = None) -> Any:
        """Get instance based on lifetime policy."""
        
        if descriptor.lifetime == Lifetime.SINGLETON:
            return self._get_singleton(descriptor, factory)
        elif descriptor.lifetime == Lifetime.SCOPED:
            return self._get_scoped(descriptor, factory, scope_id)
        else:  # TRANSIENT
            return factory()
    
    def _get_singleton(self, descriptor: ServiceDescriptor, factory: Callable) -> Any:
        """Get or create singleton instance."""
        
        key = f"{descriptor.service_type.__name__}_{descriptor.name or 'default'}"
        
        with self._lock:
            if key not in self._singletons:
                self._singletons[key] = factory()
            return self._singletons[key]
    
    def _get_scoped(self, 
                    descriptor: ServiceDescriptor, 
                    factory: Callable,
                    scope_id: Optional[str]) -> Any:
        """Get or create scoped instance."""
        
        if scope_id is None:
            scope_id = "default"
        
        with self._lock:
            if scope_id not in self._scopes:
                self._scopes[scope_id] = LifetimeScope(scope_id)
            
            scope = self._scopes[scope_id]
            key = f"{descriptor.service_type.__name__}_{descriptor.name or 'default'}"
            return scope.get_instance(key, factory)

class LifetimeScope(ILifetimeScope):
    """Represents a lifetime scope."""
    
    def __init__(self, scope_id: str):
        self.scope_id = scope_id
        self._instances: Dict[str, Any] = {}
        self._lock = RLock()
    
    def get_instance(self, key: str, factory: Callable) -> Any:
        """Get or create instance in this scope."""
        
        with self._lock:
            if key not in self._instances:
                self._instances[key] = factory()
            return self._instances[key]
    
    def dispose(self) -> None:
        """Dispose all instances in scope."""
        
        with self._lock:
            for instance in self._instances.values():
                if hasattr(instance, 'dispose'):
                    instance.dispose()
            self._instances.clear()
```

---

## 💉 Injection System Implementation

### 1. Constructor Injector

```python
import inspect
from typing import get_type_hints

class ConstructorInjector:
    """Handles constructor parameter injection."""
    
    def __init__(self, container: IContainer):
        self._container = container
        self._compiled_factories: Dict[Type, Callable] = {}
    
    def create_factory(self, 
                       implementation_type: Type,
                       parameters: Optional[Dict[str, Any]] = None) -> Callable:
        """Create optimized factory for constructor injection."""
        
        # Check cache first
        if implementation_type in self._compiled_factories:
            return self._compiled_factories[implementation_type]
        
        # Analyze constructor
        constructor = implementation_type.__init__
        signature = inspect.signature(constructor)
        type_hints = get_type_hints(constructor)
        
        # Build dependency list
        dependencies = []
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
                
            param_type = type_hints.get(param_name, param.annotation)
            if param_type == inspect.Parameter.empty:
                raise InvalidRegistrationException(
                    f"Parameter '{param_name}' in {implementation_type.__name__} "
                    f"has no type annotation"
                )
            
            dependencies.append((param_name, param_type, param.default))
        
        # Create and cache factory
        factory = self._compile_factory(implementation_type, dependencies, parameters)
        self._compiled_factories[implementation_type] = factory
        return factory
    
    def _compile_factory(self, 
                         implementation_type: Type,
                         dependencies: List[tuple],
                         override_parameters: Optional[Dict[str, Any]]) -> Callable:
        """Compile optimized factory function."""
        
        def factory():
            kwargs = {}
            
            for param_name, param_type, default_value in dependencies:
                # Check for parameter override
                if override_parameters and param_name in override_parameters:
                    kwargs[param_name] = override_parameters[param_name]
                    continue
                
                # Try to resolve dependency
                try:
                    dependency = self._container.resolve(param_type)
                    kwargs[param_name] = dependency
                except ServiceNotFoundException:
                    if default_value != inspect.Parameter.empty:
                        kwargs[param_name] = default_value
                    else:
                        raise ServiceNotFoundException(
                            f"Cannot resolve dependency '{param_name}' of type "
                            f"'{param_type.__name__}' for {implementation_type.__name__}"
                        )
            
            return implementation_type(**kwargs)
        
        return factory
```

### 2. Property Injector

```python
class PropertyInjector:
    """Handles property-based injection."""
    
    def __init__(self, container: IContainer):
        self._container = container
    
    def inject_properties(self, instance: Any) -> None:
        """Inject dependencies into marked properties."""
        
        for attr_name in dir(instance):
            attr = getattr(type(instance), attr_name, None)
            
            if hasattr(attr, '_inject_property'):
                property_type = attr._inject_property_type
                property_name = attr._inject_property_name
                
                try:
                    dependency = self._container.resolve(property_type, property_name)
                    setattr(instance, f"_{attr_name}", dependency)
                except ServiceNotFoundException as e:
                    if not attr._inject_property_optional:
                        raise e

def inject_property(property_type: Type, 
                    name: Optional[str] = None, 
                    optional: bool = False):
    """Decorator for property injection."""
    
    def decorator(func):
        def getter(self):
            attr_name = f"_{func.__name__}"
            if not hasattr(self, attr_name):
                raise AttributeError(f"Property {func.__name__} not injected")
            return getattr(self, attr_name)
        
        getter._inject_property = True
        getter._inject_property_type = property_type
        getter._inject_property_name = name
        getter._inject_property_optional = optional
        
        return property(getter)
    
    return decorator
```

### 3. Method Injector

```python
class MethodInjector:
    """Handles method parameter injection."""
    
    def __init__(self, container: IContainer):
        self._container = container
    
    def inject_method(self, instance: Any, method_name: str) -> None:
        """Inject dependencies into marked method."""
        
        method = getattr(instance, method_name)
        if not hasattr(method, '_inject_method'):
            return
        
        # Analyze method signature
        signature = inspect.signature(method)
        type_hints = get_type_hints(method)
        
        kwargs = {}
        for param_name, param in signature.parameters.items():
            if param_name == 'self':
                continue
                
            param_type = type_hints.get(param_name, param.annotation)
            dependency = self._container.resolve(param_type)
            kwargs[param_name] = dependency
        
        # Call method with injected dependencies
        method(**kwargs)

def inject_method(func):
    """Decorator for method injection."""
    func._inject_method = True
    return func
```

---

## 🚀 Performance Optimization Implementation

### 1. Expression Compiler

```python
import ast
import types
from typing import Dict, Any

class ExpressionCompiler:
    """Compiles optimized expressions for fast instantiation."""
    
    def __init__(self):
        self._compiled_expressions: Dict[str, Callable] = {}
    
    def compile_constructor_expression(self, 
                                       implementation_type: Type,
                                       dependencies: List[tuple]) -> Callable:
        """Compile optimized constructor expression."""
        
        # Generate unique key
        key = f"{implementation_type.__name__}_{hash(tuple(dependencies))}"
        
        if key in self._compiled_expressions:
            return self._compiled_expressions[key]
        
        # Build expression AST
        expression_ast = self._build_constructor_ast(implementation_type, dependencies)
        
        # Compile to bytecode
        compiled_code = compile(expression_ast, '<generated>', 'eval')
        
        # Create callable
        def compiled_factory(container: IContainer, parameters: Dict[str, Any] = None):
            namespace = {
                'implementation_type': implementation_type,
                'container': container,
                'parameters': parameters or {}
            }
            return eval(compiled_code, namespace)
        
        self._compiled_expressions[key] = compiled_factory
        return compiled_factory
    
    def _build_constructor_ast(self, 
                               implementation_type: Type,
                               dependencies: List[tuple]) -> ast.Expression:
        """Build AST for constructor call."""
        
        # Create constructor call arguments
        args = []
        keywords = []
        
        for param_name, param_type, default_value in dependencies:
            # Create resolve call for each dependency
            resolve_call = ast.Call(
                func=ast.Attribute(
                    value=ast.Name(id='container', ctx=ast.Load()),
                    attr='resolve',
                    ctx=ast.Load()
                ),
                args=[ast.Name(id=param_type.__name__, ctx=ast.Load())],
                keywords=[]
            )
            
            keywords.append(ast.keyword(arg=param_name, value=resolve_call))
        
        # Create constructor call
        constructor_call = ast.Call(
            func=ast.Name(id='implementation_type', ctx=ast.Load()),
            args=args,
            keywords=keywords
        )
        
        return ast.Expression(body=constructor_call)
```

### 2. Lazy Proxy Implementation

```python
class LazyProxy:
    """Lazy loading proxy for expensive dependencies."""
    
    def __init__(self, factory: Callable[[], T], service_type: Type[T]):
        self._factory = factory
        self._service_type = service_type
        self._instance: Optional[T] = None
        self._created = False
        self._lock = threading.Lock()
    
    @property
    def value(self) -> T:
        """Get the actual instance, creating it if necessary."""
        if not self._created:
            with self._lock:
                if not self._created:
                    self._instance = self._factory()
                    self._created = True
        return self._instance
    
    def __getattr__(self, name: str) -> Any:
        """Proxy attribute access to the actual instance."""
        return getattr(self.value, name)
    
    def __call__(self, *args, **kwargs) -> Any:
        """Proxy method calls to the actual instance."""
        return self.value(*args, **kwargs)

class Lazy(Generic[T]):
    """Generic lazy wrapper."""
    
    def __init__(self, proxy: LazyProxy[T]):
        self._proxy = proxy
    
    @property
    def value(self) -> T:
        return self._proxy.value
    
    @property
    def is_created(self) -> bool:
        return self._proxy._created
```

---

## 🎮 Game System Integration

### 1. Game System Container Base

```python
class GameSystemContainer(IContainer):
    """Base class for game system containers."""
    
    def __init__(self, name: str, master_container: IContainer):
        self._name = name
        self._master_container = master_container
        self._local_registry = ServiceRegistry()
        self._lifetime_manager = LifetimeManager()
    
    @abstractmethod
    def configure_services(self) -> None:
        """Configure services specific to this game system."""
        pass
    
    def register_with_master(self) -> None:
        """Register this container with the master container."""
        self._master_container.register(
            IContainer, 
            lambda: self, 
            name=self._name,
            lifetime=Lifetime.SINGLETON
        )
    
    def resolve(self, 
                service_type: Type[T], 
                name: Optional[str] = None,
                parameters: Optional[Dict[str, Any]] = None) -> T:
        """Resolve with fallback to master container."""
        
        # Try local resolution first
        try:
            descriptor = self._local_registry.get_descriptor(service_type, name)
            if descriptor:
                factory = self._create_factory(descriptor, parameters)
                return self._lifetime_manager.get_instance(descriptor, factory)
        except ServiceNotFoundException:
            pass
        
        # Fallback to master container
        return self._master_container.resolve(service_type, name, parameters)
```

### 2. Character System Container

```python
class CharacterContainer(GameSystemContainer):
    """Container for character system services."""
    
    def configure_services(self) -> None:
        """Configure character system services."""
        
        # Register character factories
        self.register(IKaijuFactory, KaijuFactory, lifetime=Lifetime.SINGLETON)
        self.register(IAbilityFactory, AbilityFactory, lifetime=Lifetime.SINGLETON)
        self.register(IProgressionFactory, ProgressionFactory, lifetime=Lifetime.SINGLETON)
        self.register(ISynergyFactory, SynergyFactory, lifetime=Lifetime.SINGLETON)
        
        # Register character implementations
        self.register(IGodzilla, Godzilla, name="godzilla", lifetime=Lifetime.TRANSIENT)
        self.register(IKong, Kong, name="kong", lifetime=Lifetime.TRANSIENT)
        self.register(ISuko, Suko, name="suko", lifetime=Lifetime.TRANSIENT)
        
        # Register character controllers
        self.register(ICharacterController, CharacterController, lifetime=Lifetime.SCOPED)
        
        # Register ability implementations
        self._register_abilities()
    
    def _register_abilities(self) -> None:
        """Register all character abilities."""
        
        # Godzilla abilities
        self.register(IAbility, AtomicBreath, name="godzilla_atomic_breath")
        self.register(IAbility, TectonicRoar, name="godzilla_tectonic_roar")
        self.register(IAbility, VoidBreaker, name="godzilla_void_breaker")
        
        # Kong abilities
        self.register(IAbility, ThunderSlam, name="kong_thunder_slam")
        self.register(IAbility, TitanGrapple, name="kong_titan_grapple")
        self.register(IAbility, EchoSurge, name="kong_echo_surge")
        
        # Suko abilities
        self.register(IAbility, HeatDash, name="suko_heat_dash")
        self.register(IAbility, CrystalTrap, name="suko_crystal_trap")
        self.register(IAbility, VolcanicBloom, name="suko_volcanic_bloom")
```

---

## 🧪 Testing Implementation

### 1. Test Container

```python
class TestContainer(MasterContainer):
    """Specialized container for testing."""
    
    def __init__(self):
        super().__init__("test")
        self._mocks: Dict[Type, Any] = {}
    
    def register_mock(self, service_type: Type[T], mock_instance: T) -> None:
        """Register a mock instance for testing."""
        self._mocks[service_type] = mock_instance
        self.register(service_type, lambda: mock_instance, lifetime=Lifetime.SINGLETON)
    
    def get_mock(self, service_type: Type[T]) -> T:
        """Get registered mock instance."""
        return self._mocks.get(service_type)
    
    def reset_mocks(self) -> None:
        """Reset all mocks."""
        self._mocks.clear()
        self._registry = ServiceRegistry()
```

### 2. DI Test Base

```python
import unittest
from unittest.mock import Mock, MagicMock

class DITestBase(unittest.TestCase):
    """Base class for DI system tests."""
    
    def setUp(self):
        self.container = TestContainer()
        self.configure_test_services()
    
    def configure_test_services(self):
        """Override to configure test-specific services."""
        pass
    
    def create_mock(self, service_type: Type[T]) -> T:
        """Create and register a mock for service type."""
        mock_instance = Mock(spec=service_type)
        self.container.register_mock(service_type, mock_instance)
        return mock_instance
    
    def assert_service_registered(self, service_type: Type, name: Optional[str] = None):
        """Assert that service is registered."""
        self.assertTrue(
            self.container.is_registered(service_type, name),
            f"Service {service_type.__name__} not registered"
        )
    
    def assert_dependency_injected(self, instance: Any, dependency_name: str):
        """Assert that dependency was injected."""
        self.assertTrue(
            hasattr(instance, dependency_name),
            f"Dependency {dependency_name} not injected"
        )
        self.assertIsNotNone(
            getattr(instance, dependency_name),
            f"Dependency {dependency_name} is None"
        )
```

---

## 📊 Performance Monitoring

### 1. Performance Metrics

```python
import time
from dataclasses import dataclass
from typing import List

@dataclass
class PerformanceMetric:
    operation: str
    duration_ms: float
    service_type: str
    timestamp: float

class PerformanceMonitor:
    """Monitors DI system performance."""
    
    def __init__(self):
        self._metrics: List[PerformanceMetric] = []
        self._enabled = False
    
    def enable(self):
        """Enable performance monitoring."""
        self._enabled = True
    
    def disable(self):
        """Disable performance monitoring."""
        self._enabled = False
    
    def record_resolution(self, service_type: Type, duration_ms: float):
        """Record service resolution time."""
        if self._enabled:
            metric = PerformanceMetric(
                operation="resolve",
                duration_ms=duration_ms,
                service_type=service_type.__name__,
                timestamp=time.time()
            )
            self._metrics.append(metric)
    
    def get_average_resolution_time(self, service_type: Optional[Type] = None) -> float:
        """Get average resolution time."""
        relevant_metrics = [
            m for m in self._metrics 
            if m.operation == "resolve" and 
            (service_type is None or m.service_type == service_type.__name__)
        ]
        
        if not relevant_metrics:
            return 0.0
        
        return sum(m.duration_ms for m in relevant_metrics) / len(relevant_metrics)
    
    def get_performance_report(self) -> Dict[str, Any]:
        """Generate performance report."""
        return {
            "total_resolutions": len([m for m in self._metrics if m.operation == "resolve"]),
            "average_resolution_time": self.get_average_resolution_time(),
            "slowest_services": self._get_slowest_services(),
            "fastest_services": self._get_fastest_services()
        }
```

---

## 🔧 Debugging Tools

### 1. Container Diagnostics

```python
class ContainerDiagnostics:
    """Provides debugging information for containers."""
    
    def __init__(self, container: IContainer):
        self._container = container
    
    def get_service_graph(self) -> Dict[str, List[str]]:
        """Get dependency graph for all services."""
        graph = {}
        
        for descriptor in self._container._registry.get_all_services():
            service_name = descriptor.service_type.__name__
            dependencies = self._get_service_dependencies(descriptor)
            graph[service_name] = [dep.__name__ for dep in dependencies]
        
        return graph
    
    def detect_circular_dependencies(self) -> List[List[str]]:
        """Detect circular dependency chains."""
        graph = self.get_service_graph()
        cycles = []
        
        def dfs(node, path, visited):
            if node in path:
                cycle_start = path.index(node)
                cycles.append(path[cycle_start:] + [node])
                return
            
            if node in visited:
                return
            
            visited.add(node)
            path.append(node)
            
            for neighbor in graph.get(node, []):
                dfs(neighbor, path, visited)
            
            path.pop()
        
        for service in graph:
            dfs(service, [], set())
        
        return cycles
    
    def get_resolution_path(self, service_type: Type) -> List[str]:

        """Get the resolution path for a service type."""
        path = []
        
        def trace_dependencies(current_type, visited):
            if current_type in visited:
                return
            
            visited.add(current_type)
            path.append(current_type.__name__)
            
            descriptor = self._container._registry.get_descriptor(current_type)
            if descriptor:
                dependencies = self._get_service_dependencies(descriptor)
                for dep in dependencies:
                    trace_dependencies(dep, visited)
        
        trace_dependencies(service_type, set())
        return path
    
    def _get_service_dependencies(self, descriptor: ServiceDescriptor) -> List[Type]:
        """Extract dependencies from service descriptor."""
        if descriptor.implementation_type:
            constructor = descriptor.implementation_type.__init__
            signature = inspect.signature(constructor)
            type_hints = get_type_hints(constructor)
            
            dependencies = []
            for param_name, param in signature.parameters.items():
                if param_name == 'self':
                    continue
                param_type = type_hints.get(param_name, param.annotation)
                if param_type != inspect.Parameter.empty:
                    dependencies.append(param_type)
            
            return dependencies
        
        return []

class ServiceTreeVisualizer:
    """Visualizes service dependency trees."""
    
    def __init__(self, container: IContainer):
        self._container = container
        self._diagnostics = ContainerDiagnostics(container)
    
    def generate_dependency_tree(self, service_type: Type) -> str:
        """Generate ASCII dependency tree."""
        tree_lines = []
        
        def build_tree(current_type, prefix="", is_last=True):
            connector = "└── " if is_last else "├── "
            tree_lines.append(f"{prefix}{connector}{current_type.__name__}")
            
            descriptor = self._container._registry.get_descriptor(current_type)
            if descriptor:
                dependencies = self._diagnostics._get_service_dependencies(descriptor)
                for i, dep in enumerate(dependencies):
                    is_last_dep = i == len(dependencies) - 1
                    extension = "    " if is_last else "│   "
                    build_tree(dep, prefix + extension, is_last_dep)
        
        build_tree(service_type)
        return "\n".join(tree_lines)
    
    def generate_mermaid_diagram(self) -> str:
        """Generate Mermaid diagram for all services."""
        lines = ["graph TD"]
        
        graph = self._diagnostics.get_service_graph()
        for service, dependencies in graph.items():
            service_id = service.replace(" ", "_")
            for dep in dependencies:
                dep_id = dep.replace(" ", "_")
                lines.append(f"    {service_id} --> {dep_id}")
        
        return "\n".join(lines)
```

---

## 📚 Usage Examples

### 1. Basic Container Setup

```python
# Initialize master container
container = MasterContainer()

# Register basic services
container.register(ILogger, ConsoleLogger, lifetime=Lifetime.SINGLETON)
container.register(IEventDispatcher, EventDispatcher, lifetime=Lifetime.SINGLETON)

# Register with factory
container.register(IGameConfig).using_factory(
    lambda: GameConfig.load_from_file("config.json")
).as_singleton()

# Resolve services
logger = container.resolve(ILogger)
event_dispatcher = container.resolve(IEventDispatcher)
```

### 2. Game System Integration

```python
# Setup game systems
def setup_game_systems(master_container: MasterContainer):
    # Create character system
    character_container = CharacterContainer("characters", master_container)
    character_container.configure_services()
    character_container.register_with_master()
    
    # Create puzzle system
    puzzle_container = PuzzleContainer("puzzles", master_container)
    puzzle_container.configure_services()
    puzzle_container.register_with_master()
    
    # Create combat system
    combat_container = CombatContainer("combat", master_container)
    combat_container.configure_services()
    combat_container.register_with_master()

# Usage in game
def create_character(container: IContainer, character_type: str) -> ICharacter:
    kaiju_factory = container.resolve(IKaijuFactory)
    
    if character_type == "godzilla":
        return kaiju_factory.create_godzilla()
    elif character_type == "kong":
        return kaiju_factory.create_kong()
    elif character_type == "suko":
        return kaiju_factory.create_suko()
```

### 3. Advanced Features

```python
# Conditional registration
container.register(IRenderer, DebugRenderer)\
         .when(lambda ctx: ctx.has_tag("debug"))

container.register(IRenderer, ProductionRenderer)\
         .when(lambda ctx: not ctx.has_tag("debug"))

# Named registrations
container.register(IDatabase, SqliteDatabase, name="local")
container.register(IDatabase, PostgresDatabase, name="production")

# Lazy loading
@injectable
class ExpensiveGameSystem:
    def __init__(self, lazy_ai: Lazy[IAISystem]):
        self._lazy_ai = lazy_ai
    
    def process_turn(self):
        # AI system only created when needed
        ai_system = self._lazy_ai.value
        return ai_system.calculate_move()

# Interceptors
class LoggingInterceptor:
    def intercept(self, invocation):
        print(f"Creating {invocation.service_type.__name__}")
        result = invocation.proceed()
        print(f"Created {type(result).__name__}")
        return result

container.register(IKaijuFactory, KaijuFactory)\
         .with_interceptor(LoggingInterceptor)
```

---

## 🔧 Configuration System

### 1. JSON Configuration

```json
{
  "services": [
    {
      "serviceType": "ILogger",
      "implementationType": "ConsoleLogger",
      "lifetime": "singleton"
    },
    {
      "serviceType": "IKaijuFactory",
      "implementationType": "KaijuFactory",
      "lifetime": "singleton",
      "dependencies": ["IAbilityFactory", "IProgressionFactory"]
    }
  ],
  "assemblies": [
    "kaiju_guardians.characters",
    "kaiju_guardians.puzzles",
    "kaiju_guardians.combat"
  ]
}
```

### 2. Configuration Loader

```python
class ConfigurationLoader:
    """Loads container configuration from files."""
    
    def load_from_json(self, container: IContainer, config_path: str):
        """Load configuration from JSON file."""
        with open(config_path, 'r') as f:
            config = json.load(f)
        
        # Register services
        for service_config in config.get('services', []):
            self._register_from_config(container, service_config)
        
        # Scan assemblies
        for assembly in config.get('assemblies', []):
            container.scan(assembly).register_interfaces()
    
    def _register_from_config(self, container: IContainer, config: dict):
        """Register service from configuration."""
        service_type = self._resolve_type(config['serviceType'])
        impl_type = self._resolve_type(config['implementationType'])
        lifetime = Lifetime(config.get('lifetime', 'transient'))
        
        container.register(service_type, impl_type, lifetime=lifetime)
```

---

## 📈 Performance Optimization Guide

### 1. Best Practices

```python
# Use singletons for expensive services
container.register(IAISystem, ComplexAISystem, lifetime=Lifetime.SINGLETON)

# Use lazy loading for optional dependencies
@injectable
class GameManager:
    def __init__(self, 
                 core_systems: ICoreSystem,
                 optional_ai: Lazy[IAISystem]):
        self._core = core_systems
        self._ai = optional_ai

# Compile expressions for frequently created objects
container.register(IBullet, Bullet)\
         .with_compiled_expression()\
         .as_transient()

# Use scoped lifetime for per-level services
container.register(ILevelManager, LevelManager, lifetime=Lifetime.SCOPED)
```

### 2. Performance Monitoring

```python
# Enable performance monitoring
monitor = PerformanceMonitor()
monitor.enable()

container.set_performance_monitor(monitor)

# Check performance after gameplay
report = monitor.get_performance_report()
print(f"Average resolution time: {report['average_resolution_time']}ms")
```

---

## 🧪 Testing Examples

### 1. Unit Testing

```python
class KaijuFactoryTest(DITestBase):
    def configure_test_services(self):
        # Mock dependencies
        self.mock_ability_factory = self.create_mock(IAbilityFactory)
        self.mock_progression_factory = self.create_mock(IProgressionFactory)
        
        # Register service under test
        self.container.register(IKaijuFactory, KaijuFactory)
    
    def test_create_godzilla(self):
        # Arrange
        factory = self.container.resolve(IKaijuFactory)
        
        # Act
        godzilla = factory.create_godzilla()
        
        # Assert
        self.assertIsInstance(godzilla, IGodzilla)
        self.mock_ability_factory.create_atomic_breath.assert_called_once()
```

### 2. Integration Testing

```python
class GameSystemIntegrationTest(DITestBase):
    def configure_test_services(self):
        # Setup full game system
        setup_game_systems(self.container)
    
    def test_character_puzzle_interaction(self):
        # Create character
        kaiju_factory = self.container.resolve(IKaijuFactory)
        godzilla = kaiju_factory.create_godzilla()
        
        # Create puzzle
        puzzle_factory = self.container.resolve(IPuzzleFactory)
        puzzle = puzzle_factory.create_gravity_puzzle(difficulty=1)
        
        # Test interaction
        result = godzilla.interact_with_puzzle(puzzle)
        self.assertTrue(result.success)
```

---

## 🚀 Deployment Considerations

### 1. Production Configuration

```python
# Production container setup
def create_production_container() -> MasterContainer:
    container = MasterContainer("production")
    
    # Disable debug features
    container.configure(debug=False)
    
    # Enable performance optimizations
    container.enable_expression_compilation()
    container.enable_instance_caching()
    
    # Load production configuration
    config_loader = ConfigurationLoader()
    config_loader.load_from_json(container, "config/production.json")
    
    return container
```

### 2. Memory Management

```python
# Proper disposal
class GameSession:
    def __init__(self, container: IContainer):
        self._container = container
        self._scope_id = str(uuid.uuid4())
    
    def start_level(self):
        # Create scoped services for level
        self._container.create_scope(self._scope_id)
    
    def end_level(self):
        # Dispose scoped services
        self._container.dispose_scope(self._scope_id)
    
    def dispose(self):
        # Clean up session
        if hasattr(self._container, 'dispose'):
            self._container.dispose()
```

---

*Implementation specification completed on 2025-08-10 | Ready for development | Total estimated effort: 15 days*
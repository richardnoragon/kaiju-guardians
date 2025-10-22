# 🏗️ Dependency Injection System Architecture Design

## Kaiju Guardians: Earth's Protectors - Comprehensive DI Framework

> **Document Version**: 1.0  
> **Design Date**: 2025-08-10  
> **Status**: Architectural Design Complete  
> **Implementation Priority**: Critical - Foundation Component

---

## 📋 Executive Summary

This document outlines the comprehensive dependency injection system architecture for the Kaiju Guardians project. The system implements a hybrid approach combining proven patterns from existing frameworks with custom game-specific features, supporting all injection types, lifetime scopes, and performance optimizations.

### 🎯 Key Design Goals

| Goal                      | Description                                | Implementation Strategy                 |
| ------------------------- | ------------------------------------------ | --------------------------------------- |
| **Modular Architecture**  | Each game system has its own container     | Hierarchical container system           |
| **Full Feature Set**      | All injection types and lifetime scopes    | Comprehensive implementation from start |
| **Performance Optimized** | Fast object instantiation                  | Compiled expression trees               |
| **Game-Specific**         | Tailored for Pygame and game development   | Custom factory patterns and hooks       |
| **Developer Friendly**    | Intuitive API and excellent error messages | Fluent API with descriptive diagnostics |

---

## 🏛️ System Architecture Overview

### 📊 Architecture Diagram

```mermaid
graph TB
    subgraph "Master Container"
        MC[MasterContainer]
        SR[ServiceRegistry]
        LM[LifetimeManager]
        CD[CircularDependencyDetector]
    end

    subgraph "Game System Containers"
        CC[CharacterContainer]
        PC[PuzzleContainer]
        CBC[CombatContainer]
        AC[AudioContainer]
        UC[UIContainer]
        NC[NetworkContainer]
    end

    subgraph "Core Services"
        IF[InjectionFactory]
        EH[ErrorHandler]
        PO[PerformanceOptimizer]
        AS[AssemblyScanner]
    end

    subgraph "Game Factories"
        KF[KaijuFactory]
        AF[AbilityFactory]
        PF[PuzzleFactory]
        EF[EnemyFactory]
    end

    MC --> CC
    MC --> PC
    MC --> CBC
    MC --> AC
    MC --> UC
    MC --> NC

    MC --> SR
    MC --> LM
    MC --> CD

    SR --> IF
    SR --> EH
    SR --> PO
    SR --> AS

    CC --> KF
    CC --> AF
    PC --> PF
    CBC --> EF
```

### 🔧 Core Components

#### 1. Master Container System

- **[`MasterContainer`](src/kaiju_guardians/core/dependency_injection/master_container.py)**: Central orchestrator
- **[`ServiceRegistry`](src/kaiju_guardians/core/dependency_injection/service_registry.py)**: Service registration and resolution
- **[`LifetimeManager`](src/kaiju_guardians/core/dependency_injection/lifetime_manager.py)**: Instance lifecycle management
- **[`CircularDependencyDetector`](src/kaiju_guardians/core/dependency_injection/circular_dependency_detector.py)**: Dependency cycle prevention

#### 2. Injection System

- **[`ConstructorInjector`](src/kaiju_guardians/core/dependency_injection/injectors/constructor_injector.py)**: Constructor parameter injection
- **[`PropertyInjector`](src/kaiju_guardians/core/dependency_injection/injectors/property_injector.py)**: Property-based injection
- **[`MethodInjector`](src/kaiju_guardians/core/dependency_injection/injectors/method_injector.py)**: Method parameter injection

#### 3. Performance Optimization

- **[`ExpressionCompiler`](src/kaiju_guardians/core/dependency_injection/performance/expression_compiler.py)**: Fast object instantiation
- **[`LazyProxy`](src/kaiju_guardians/core/dependency_injection/performance/lazy_proxy.py)**: Lazy loading implementation
- **[`InstanceCache`](src/kaiju_guardians/core/dependency_injection/performance/instance_cache.py)**: Optimized caching

---

## 🎮 Game System Integration

### 🏗️ Modular Container Architecture

Each game system has its own specialized container that registers with the master container:

```python
# Character System Container
class CharacterContainer(GameSystemContainer):
    def configure_services(self):
        self.register(IKaijuFactory, KaijuFactory, lifetime=Lifetime.SINGLETON)
        self.register(IAbilityFactory, AbilityFactory, lifetime=Lifetime.SINGLETON)
        self.register(IProgressionFactory, ProgressionFactory, lifetime=Lifetime.SINGLETON)
        self.register(ISynergyFactory, SynergyFactory, lifetime=Lifetime.SINGLETON)

# Puzzle System Container
class PuzzleContainer(GameSystemContainer):
    def configure_services(self):
        self.register(IPuzzleFactory, PuzzleFactory, lifetime=Lifetime.SINGLETON)
        self.register(IElementFactory, ElementFactory, lifetime=Lifetime.SINGLETON)
        self.register(IDifficultyScaler, DifficultyScaler, lifetime=Lifetime.SINGLETON)
```

### 🔗 Hierarchical Service Resolution

```mermaid
graph TD
    A[Service Request] --> B{Local Container?}
    B -->|Yes| C[Resolve Locally]
    B -->|No| D[Check Parent Container]
    D --> E{Found in Parent?}
    E -->|Yes| F[Resolve from Parent]
    E -->|No| G[Check Master Container]
    G --> H{Found in Master?}
    H -->|Yes| I[Resolve from Master]
    H -->|No| J[Throw ServiceNotFound]
```

---

## 🔧 Core Features Implementation

### 1. Injection Types

#### Constructor Injection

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
```

#### Method Injection

```python
@injectable
class CombatSystem:
    @inject_method
    def initialize(self,
                   enemy_factory: IEnemyFactory,
                   ai_factory: IAIFactory):
        self._enemy_factory = enemy_factory
        self._ai_factory = ai_factory
```

## ♻️ Legacy Adapter Compatibility (Remediation 2025-10-21)

To support the Critical Failure Remediation Plan, the dependency injection stack
introduces a compatibility adapter that defaults legacy fixtures to the
`LegacyServiceRegistryAdapter` while preserving the existing `MasterContainer`
path behind an explicit toggle.

- **Container mode resolver**: `resolve_container_mode()` inspects
  `dependency_injection.container_mode` and the `KJ_DI_CONTAINER_MODE`
  environment variable. The adapter-backed path is the default; setting the
  toggle to `master` restores the MasterContainer-only workflow for audits or
  regression analysis.
- **Diagnostics toggle**: `ConfigurationProvider.get_legacy_adapter_diagnostics_enabled()`
  resolves the `KJ_DIAG_ENABLE` switch. When disabled, diagnostics remain
  functional but skip artifact emission and annotate diagnostics entries with a
  `diagnostics_disabled_via_toggle` warning.
- **Structured telemetry**: `LegacyAdapterDiagnostics` captures the adapter ID,
  formatted registration ID, resolved binding, toggle state, warnings, and
  optional artifact metadata. Entries are accessible through
  `LegacyServiceRegistryAdapter.iter_legacy_diagnostics()`.
- **Artifact emission**: Diagnostics write to
  `reports/di/service_graph_<timestamp>.json` via `ArtifactHelper`, providing
  deterministic naming and checksums for governance reviews.
- **Automation tooling**: `scripts/diagnostics/export_legacy_adapter_diagnostics.py`
  emits the local artifact and can optionally invoke the internal diagnostics
  REST endpoint. The supporting `DiagnosticsClient` handles bearer token
  resolution, exponential backoff, and JSON parsing for
  `/diagnostics/service-registry/adapter`.

These additions ensure the remediation workflow exports auditable artifacts
without breaking legacy fixtures, while still allowing engineers to opt into
the modern container path when validation requires it.

### 2. Lifetime Scopes

#### Singleton Lifetime

```python
# Single instance shared across entire application
container.register(IGameStateManager, GameStateManager, lifetime=Lifetime.SINGLETON)
```

#### Transient Lifetime

```python
# New instance created for each request
container.register(IPuzzleElement, GravityStabilizer, lifetime=Lifetime.TRANSIENT)
```

#### Scoped Lifetime

```python
# Single instance per scope (e.g., per game session, per zone)
container.register(IZoneManager, ZoneManager, lifetime=Lifetime.SCOPED)
```

### 3. Circular Dependency Detection

```mermaid
graph LR
    A[Service A] --> B[Service B]
    B --> C[Service C]
    C --> A

    D[Detector] --> E[Build Dependency Graph]
    E --> F[Detect Cycles]
    F --> G{Cycle Found?}
    G -->|Yes| H[Throw CircularDependencyException]
    G -->|No| I[Allow Registration]
```

### 4. Lazy Loading

```python
@injectable
class ExpensiveService:
    def __init__(self, lazy_dependency: Lazy[IExpensiveDependency]):
        self._lazy_dependency = lazy_dependency

    def use_dependency(self):
        # Dependency is created only when accessed
        return self._lazy_dependency.value.do_something()
```

---

## 🚀 Performance Optimizations

### 1. Compiled Expression Trees

```python
class ExpressionCompiler:
    def compile_constructor(self, service_type: Type) -> Callable:
        """Compile optimized constructor expression for fast instantiation."""
        # Generate optimized lambda expression
        # Cache compiled expressions
        # Return fast instantiation function
```

### 2. Instance Caching Strategy

| Lifetime      | Caching Strategy                  | Performance Impact   |
| ------------- | --------------------------------- | -------------------- |
| **Singleton** | Global cache with weak references | Highest performance  |
| **Scoped**    | Scope-specific cache              | High performance     |
| **Transient** | No caching                        | Standard performance |

### 3. Lazy Proxy Implementation

```python
class LazyProxy:
    def __init__(self, factory: Callable):
        self._factory = factory
        self._instance = None
        self._created = False

    @property
    def value(self):
        if not self._created:
            self._instance = self._factory()
            self._created = True
        return self._instance
```

---

## 🎯 Fluent API Design

### Service Registration API

```python
# Basic registration
container.register(IService, ConcreteService)

# With lifetime
container.register(IService, ConcreteService).as_singleton()

# With name
container.register(IService, ConcreteService).named("primary")

# With factory
container.register(IService).using_factory(lambda: ConcreteService())

# With condition
container.register(IService, ConcreteService).when(lambda ctx: ctx.has_tag("debug"))

# Fluent chaining
container.register(IKaijuFactory, KaijuFactory)\
         .as_singleton()\
         .with_interceptor(LoggingInterceptor)\
         .when_injected_into(CharacterSystem)
```

### Service Resolution API

```python
# Basic resolution
service = container.resolve(IService)

# Named resolution
service = container.resolve(IService, name="primary")

# Optional resolution
service = container.try_resolve(IService)

# All implementations
services = container.resolve_all(IService)

# With parameters
service = container.resolve(IService, parameters={"config": config})
```

---

## 🔍 Assembly Scanning

### Automatic Service Discovery

```python
class AssemblyScanner:
    def scan_assembly(self, module_path: str) -> List[ServiceDescriptor]:
        """Automatically discover services with @injectable decorator."""

    def scan_interfaces(self, module_path: str) -> List[Type]:
        """Discover interface types for automatic registration."""

    def scan_factories(self, module_path: str) -> List[Type]:
        """Discover factory classes for game systems."""
```

### Convention-Based Registration

```python
# Scan and register all services in characters module
container.scan("kaiju_guardians.characters")\
         .register_interfaces()\
         .register_factories()\
         .apply_conventions()
```

---

## 🏭 Factory Patterns Support

### Abstract Factory Integration

```python
@injectable
class KaijuFactory(IKaijuFactory):
    def __init__(self, container: IContainer):
        self._container = container

    def create_godzilla(self) -> IGodzilla:
        return self._container.resolve(IGodzilla, name="godzilla")

    def create_kong(self) -> IKong:
        return self._container.resolve(IKong, name="kong")

    def create_suko(self) -> ISuko:
        return self._container.resolve(ISuko, name="suko")
```

### Factory Method Pattern

```python
class PuzzleFactory:
    @factory_method
    def create_gravity_puzzle(self, difficulty: int) -> IGravityPuzzle:
        return GravityCollapsePuzzle(difficulty=difficulty)

    @factory_method
    def create_temporal_puzzle(self, time_limit: float) -> ITemporalPuzzle:
        return TemporalDistortionPuzzle(time_limit=time_limit)
```

---

## 🛡️ Error Handling System

### Comprehensive Error Types

```python
class DIException(Exception):
    """Base exception for DI system."""

class ServiceNotFoundException(DIException):
    """Service not registered in container."""

class CircularDependencyException(DIException):
    """Circular dependency detected."""

class InvalidRegistrationException(DIException):
    """Invalid service registration."""

class LifetimeException(DIException):
    """Lifetime management error."""
```

### Descriptive Error Messages

```python
class ErrorMessageBuilder:
    def build_service_not_found_message(self, service_type: Type, container_name: str) -> str:
        return f"""
        Service '{service_type.__name__}' not found in container '{container_name}'.

        Suggestions:
        1. Register the service: container.register({service_type.__name__}, Implementation)
        2. Check if service is registered in parent container
        3. Verify interface spelling and imports

        Available services:
        {self._list_available_services()}
        """
```

---

## 🔗 Framework Integration Hooks

### Pygame Integration

```python
class PygameIntegration:
    def __init__(self, container: IContainer):
        self._container = container

    def integrate_event_system(self):
        """Integrate DI with Pygame event handling."""

    def integrate_sprite_system(self):
        """Integrate DI with Pygame sprite management."""

    def integrate_sound_system(self):
        """Integrate DI with Pygame sound system."""
```

### Game Loop Integration

```python
class GameLoopIntegration:
    def setup_game_services(self, container: IContainer):
        """Configure services for game loop."""

    def handle_scene_transitions(self, from_scene: str, to_scene: str):
        """Manage service scopes during scene changes."""
```

---

## 🧪 Testing Strategy

### Unit Testing Framework

```python
class DITestBase:
    def setUp(self):
        self.container = TestContainer()
        self.configure_test_services()

    def configure_test_services(self):
        """Override to configure test-specific services."""
        pass

    def assert_service_registered(self, service_type: Type):
        """Assert that service is properly registered."""

    def assert_dependency_injected(self, instance, dependency_name: str):
        """Assert that dependency was properly injected."""
```

### Integration Testing

```python
class GameSystemIntegrationTest(DITestBase):
    def test_character_system_integration(self):
        """Test complete character system with DI."""

    def test_puzzle_system_integration(self):
        """Test complete puzzle system with DI."""

    def test_cross_system_dependencies(self):
        """Test dependencies between different game systems."""
```

---

## 📊 Performance Benchmarks

### Target Performance Metrics

| Operation                 | Target Time | Measurement       |
| ------------------------- | ----------- | ----------------- |
| **Service Resolution**    | < 1μs       | Cached singleton  |
| **First-time Resolution** | < 100μs     | With compilation  |
| **Container Startup**     | < 10ms      | Full system scan  |
| **Memory Overhead**       | < 5MB       | For 1000 services |

### Benchmark Implementation

```python
class PerformanceBenchmark:
    def benchmark_service_resolution(self):
        """Measure service resolution performance."""

    def benchmark_container_startup(self):
        """Measure container initialization time."""

    def benchmark_memory_usage(self):
        """Measure memory overhead."""
```

---

## 📁 File Structure

```
src/kaiju_guardians/core/dependency_injection/
├── __init__.py
├── master_container.py
├── service_registry.py
├── lifetime_manager.py
├── circular_dependency_detector.py
├── decorators.py
├── exceptions.py
├── interfaces/
│   ├── __init__.py
│   ├── i_container.py
│   ├── i_service_registry.py
│   ├── i_lifetime_manager.py
│   └── i_injector.py
├── injectors/
│   ├── __init__.py
│   ├── constructor_injector.py
│   ├── property_injector.py
│   └── method_injector.py
├── performance/
│   ├── __init__.py
│   ├── expression_compiler.py
│   ├── lazy_proxy.py
│   └── instance_cache.py
├── scanning/
│   ├── __init__.py
│   ├── assembly_scanner.py
│   └── convention_registry.py
├── game_systems/
│   ├── __init__.py
│   ├── character_container.py
│   ├── puzzle_container.py
│   ├── combat_container.py
│   ├── audio_container.py
│   ├── ui_container.py
│   └── network_container.py
└── integration/
    ├── __init__.py
    ├── pygame_integration.py
    └── game_loop_integration.py
```

---

## 🎯 Implementation Phases

### Phase 1: Core Foundation (Days 1-3)

- [ ] Core interfaces and base classes
- [ ] Master container implementation
- [ ] Basic service registry
- [ ] Constructor injection

### Phase 2: Advanced Features (Days 4-6)

- [ ] All injection types
- [ ] Lifetime management
- [ ] Circular dependency detection
- [ ] Error handling system

### Phase 3: Performance & Optimization (Days 7-9)

- [ ] Expression compilation
- [ ] Lazy loading
- [ ] Instance caching
- [ ] Performance benchmarks

### Phase 4: Game Integration (Days 10-12)

- [ ] Modular containers
- [ ] Assembly scanning
- [ ] Pygame integration
- [ ] Factory patterns

### Phase 5: Testing & Documentation (Days 13-15)

- [ ] Comprehensive test suite
- [ ] Integration tests
- [ ] Documentation
- [ ] Usage examples

---

## 🏆 Success Criteria

### Functional Requirements

- ✅ All injection types working (constructor, property, method)
- ✅ All lifetime scopes implemented (singleton, transient, scoped)
- ✅ Circular dependency detection and prevention
- ✅ Lazy loading capabilities
- ✅ Modular container architecture
- ✅ Performance optimizations active

### Performance Requirements

- ✅ Service resolution < 1μs for cached services
- ✅ Container startup < 10ms
- ✅ Memory overhead < 5MB for typical game
- ✅ Zero performance impact on game loop

### Integration Requirements

- ✅ Seamless Pygame integration
- ✅ All game factories using DI
- ✅ Cross-system dependencies working
- ✅ Easy migration from existing code

---

## 📚 Related Documents

- [`Missing Components Roadmap`](../../development/analysis/missing_components_roadmap.md)
- [`Project Overview`](../../design/core/project_overview.md)
- [`Game Design Document`](../../design/core/game_design_document.md)

---

_Architecture design completed on 2025-08-10 | Ready for implementation | Estimated effort: 15 days_

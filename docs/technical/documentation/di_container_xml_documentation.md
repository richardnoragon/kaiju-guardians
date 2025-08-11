# 📝 DIContainer XML Documentation Reference
## Kaiju Guardians: Earth's Protectors - Inline Documentation Specification

> **Document Version**: 1.0  
> **Creation Date**: 2025-08-11  
> **Status**: Complete XML Documentation Specification  
> **Purpose**: Inline XML documentation for all public members

---

## 📋 Table of Contents

- [📝 DIContainer XML Documentation Reference](#-dicontainer-xml-documentation-reference)
  - [Kaiju Guardians: Earth's Protectors - Inline Documentation Specification](#kaiju-guardians-earths-protectors---inline-documentation-specification)
  - [📋 Table of Contents](#-table-of-contents)
  - [🔧 Core Interfaces](#-core-interfaces)
    - [IDIContainer Interface](#idicontainer-interface)
    - [IRegistrationBuilder Interface](#iregistrationbuilder-interface)
    - [IContainerScope Interface](#icontainerscope-interface)
  - [🏗️ DIContainer Class](#️-dicontainer-class)
  - [🔧 Registration Builder](#-registration-builder)
  - [📦 Container Factory](#-container-factory)
  - [⚙️ Configuration Classes](#️-configuration-classes)
  - [🚨 Exception Classes](#-exception-classes)

---

## 🔧 Core Interfaces

### IDIContainer Interface

```python
from abc import ABC, abstractmethod
from typing import Type, TypeVar, Optional, List, Callable, Any, Dict

T = TypeVar('T')

class IDIContainer(ABC):
    """
    <summary>
    Primary interface for dependency injection container operations.
    Provides type-safe service registration and resolution with support for
    multiple lifetime scopes and advanced dependency injection patterns.
    </summary>
    <remarks>
    This interface abstracts the complexity of the underlying MasterContainer
    infrastructure while providing a simplified, developer-friendly API for
    game development scenarios.
    </remarks>
    <example>
    <code>
    container = DIContainer()
    container.register_singleton(IGameState, GameState)
    game_state = container.resolve(IGameState)
    </code>
    </example>
    """
    
    @abstractmethod
    def register(self, service_type: Type[T], implementation_type: Type[T], 
                name: Optional[str] = None) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Registers a service implementation for the specified service type.
        </summary>
        <param name="service_type">The interface or abstract base class type to register.</param>
        <param name="implementation_type">The concrete implementation class.</param>
        <param name="name">Optional name for named service registration.</param>
        <returns>A registration builder for fluent configuration.</returns>
        <exception cref="TypeError">Thrown when service_type is not a valid type.</exception>
        <exception cref="ValueError">Thrown when implementation_type does not implement service_type.</exception>
        <example>
        <code>
        container.register(ICharacterFactory, CharacterFactory)
        container.register(IPuzzle, GravityCollapsePuzzle, name="gravity_collapse")
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def register_singleton(self, service_type: Type[T], implementation_type: Type[T],
                          name: Optional[str] = None) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Registers a service as a singleton, ensuring only one instance exists throughout
        the application lifetime.
        </summary>
        <param name="service_type">The interface or abstract base class type to register.</param>
        <param name="implementation_type">The concrete implementation class.</param>
        <param name="name">Optional name for named service registration.</param>
        <returns>A registration builder for additional configuration.</returns>
        <remarks>
        Singleton services are created once and reused for all subsequent resolutions.
        Use for stateful services that need to maintain state across the application.
        </remarks>
        <example>
        <code>
        container.register_singleton(IGameState, GameState)
        container.register_singleton(IConfiguration, Configuration)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def register_transient(self, service_type: Type[T], implementation_type: Type[T],
                          name: Optional[str] = None) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Registers a service as transient, creating a new instance for each resolution.
        </summary>
        <param name="service_type">The interface or abstract base class type to register.</param>
        <param name="implementation_type">The concrete implementation class.</param>
        <param name="name">Optional name for named service registration.</param>
        <returns>A registration builder for additional configuration.</returns>
        <remarks>
        Transient services are created fresh for each resolution request.
        Use for stateless services or when you need independent instances.
        </remarks>
        <example>
        <code>
        container.register_transient(IPuzzleElement, PuzzleElement)
        container.register_transient(ITemporaryData, TemporaryData)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def register_scoped(self, service_type: Type[T], implementation_type: Type[T],
                       name: Optional[str] = None) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Registers a service as scoped, creating one instance per scope lifetime.
        </summary>
        <param name="service_type">The interface or abstract base class type to register.</param>
        <param name="implementation_type">The concrete implementation class.</param>
        <param name="name">Optional name for named service registration.</param>
        <returns>A registration builder for additional configuration.</returns>
        <remarks>
        Scoped services are created once per scope and shared within that scope.
        Use for services that need to maintain state within a specific context
        (e.g., game session, level, or user request).
        </remarks>
        <example>
        <code>
        container.register_scoped(IPlayerSession, PlayerSession)
        container.register_scoped(IGameInstance, GameInstance)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def register_factory(self, service_type: Type[T], factory: Callable[[], T],
                        name: Optional[str] = None) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Registers a factory function for creating service instances.
        </summary>
        <param name="service_type">The interface or abstract base class type to register.</param>
        <param name="factory">A factory function that creates instances of the service.</param>
        <param name="name">Optional name for named service registration.</param>
        <returns>A registration builder for additional configuration.</returns>
        <remarks>
        Factory registration allows for complex service creation logic,
        conditional instantiation, or integration with external systems.
        </remarks>
        <example>
        <code>
        container.register_factory(
            IKaiju,
            lambda: KaijuFactory().create_godzilla(level=5)
        )
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def resolve(self, service_type: Type[T], name: Optional[str] = None) -> T:
        """
        <summary>
        Resolves and returns an instance of the specified service type.
        </summary>
        <param name="service_type">The interface or abstract base class type to resolve.</param>
        <param name="name">Optional name for named service resolution.</param>
        <returns>An instance of the requested service type.</returns>
        <exception cref="ServiceNotRegisteredException">Thrown when the service type is not registered.</exception>
        <exception cref="CircularDependencyException">Thrown when a circular dependency is detected.</exception>
        <exception cref="ServiceResolutionException">Thrown when service resolution fails.</exception>
        <example>
        <code>
        character_factory = container.resolve(ICharacterFactory)
        gravity_puzzle = container.resolve(IPuzzle, name="gravity_collapse")
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def try_resolve(self, service_type: Type[T], name: Optional[str] = None) -> Optional[T]:
        """
        <summary>
        Attempts to resolve a service instance, returning None if resolution fails.
        </summary>
        <param name="service_type">The interface or abstract base class type to resolve.</param>
        <param name="name">Optional name for named service resolution.</param>
        <returns>An instance of the requested service type, or None if resolution fails.</returns>
        <remarks>
        This method provides safe resolution without throwing exceptions.
        Use when service availability is optional or uncertain.
        </remarks>
        <example>
        <code>
        optional_service = container.try_resolve(IOptionalService)
        if optional_service is not None:
            optional_service.do_something()
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def resolve_all(self, service_type: Type[T]) -> List[T]:
        """
        <summary>
        Resolves all registered implementations of the specified service type.
        </summary>
        <param name="service_type">The interface or abstract base class type to resolve.</param>
        <returns>A list of all registered implementations of the service type.</returns>
        <remarks>
        Useful for plugin architectures or when multiple implementations
        of the same interface need to be processed together.
        </remarks>
        <example>
        <code>
        all_puzzles = container.resolve_all(IPuzzle)
        for puzzle in all_puzzles:
            puzzle.initialize()
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def create_scope(self) -> 'IContainerScope':
        """
        <summary>
        Creates a new dependency injection scope for scoped service lifetime management.
        </summary>
        <returns>A new container scope instance.</returns>
        <remarks>
        Scopes provide isolated service instances and automatic cleanup.
        Use with context managers for proper resource disposal.
        </remarks>
        <example>
        <code>
        with container.create_scope() as scope:
            scoped_service = scope.resolve(IScopedService)
            # Automatic cleanup when scope exits
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def is_registered(self, service_type: Type, name: Optional[str] = None) -> bool:
        """
        <summary>
        Checks whether a service type is registered in the container.
        </summary>
        <param name="service_type">The interface or abstract base class type to check.</param>
        <param name="name">Optional name for named service registration check.</param>
        <returns>True if the service type is registered, False otherwise.</returns>
        <example>
        <code>
        if container.is_registered(ICharacterFactory):
            factory = container.resolve(ICharacterFactory)
        </code>
        </example>
        """
        pass
```

### IRegistrationBuilder Interface

```python
class IRegistrationBuilder(ABC, Generic[T]):
    """
    <summary>
    Provides a fluent API for configuring service registrations with advanced options.
    </summary>
    <typeparam name="T">The service type being registered.</typeparam>
    <remarks>
    The registration builder enables method chaining for complex service configuration
    including interceptors, conditional registration, and metadata attachment.
    </remarks>
    """
    
    @abstractmethod
    def as_singleton(self) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Configures the service registration to use singleton lifetime.
        </summary>
        <returns>The registration builder for method chaining.</returns>
        <example>
        <code>
        container.register(IGameState, GameState).as_singleton()
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def as_transient(self) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Configures the service registration to use transient lifetime.
        </summary>
        <returns>The registration builder for method chaining.</returns>
        <example>
        <code>
        container.register(IPuzzleElement, PuzzleElement).as_transient()
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def as_scoped(self) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Configures the service registration to use scoped lifetime.
        </summary>
        <returns>The registration builder for method chaining.</returns>
        <example>
        <code>
        container.register(IPlayerSession, PlayerSession).as_scoped()
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def with_interceptor(self, interceptor: 'IInterceptor') -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Adds an interceptor to the service registration for cross-cutting concerns.
        </summary>
        <param name="interceptor">The interceptor to apply to service resolution.</param>
        <returns>The registration builder for method chaining.</returns>
        <remarks>
        Interceptors enable aspect-oriented programming patterns such as logging,
        performance monitoring, security, and caching.
        </remarks>
        <example>
        <code>
        container.register(IExpensiveService, ExpensiveService)
                .with_interceptor(PerformanceInterceptor())
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def when_injected_into(self, target_type: Type) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Configures conditional registration based on the target injection type.
        </summary>
        <param name="target_type">The type that must be requesting the service for this registration to apply.</param>
        <returns>The registration builder for method chaining.</returns>
        <remarks>
        Enables context-sensitive service resolution where different implementations
        can be provided based on the requesting service type.
        </remarks>
        <example>
        <code>
        container.register(ILogger, DebugLogger)
                .when_injected_into(DevelopmentService)
        container.register(ILogger, ProductionLogger)
                .when_injected_into(ProductionService)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def with_metadata(self, metadata: Dict[str, Any]) -> 'IRegistrationBuilder[T]':
        """
        <summary>
        Attaches metadata to the service registration for runtime inspection.
        </summary>
        <param name="metadata">A dictionary of metadata key-value pairs.</param>
        <returns>The registration builder for method chaining.</returns>
        <remarks>
        Metadata can be used for service discovery, configuration, or runtime behavior modification.
        </remarks>
        <example>
        <code>
        container.register(ICharacterFactory, CharacterFactory)
                .with_metadata({"priority": "high", "system": "character"})
        </code>
        </example>
        """
        pass
```

### IContainerScope Interface

```python
class IContainerScope(ABC):
    """
    <summary>
    Represents a dependency injection scope for managing scoped service lifetimes.
    </summary>
    <remarks>
    Scopes provide isolated service instances and automatic resource cleanup.
    All scoped services created within a scope share the same instances and
    are automatically disposed when the scope is disposed.
    </remarks>
    """
    
    @abstractmethod
    def resolve(self, service_type: Type[T], name: Optional[str] = None) -> T:
        """
        <summary>
        Resolves a service instance within the current scope.
        </summary>
        <param name="service_type">The interface or abstract base class type to resolve.</param>
        <param name="name">Optional name for named service resolution.</param>
        <returns>An instance of the requested service type.</returns>
        <exception cref="ContainerDisposedException">Thrown when the scope has been disposed.</exception>
        <example>
        <code>
        with container.create_scope() as scope:
            scoped_service = scope.resolve(IScopedService)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def try_resolve(self, service_type: Type[T], name: Optional[str] = None) -> Optional[T]:
        """
        <summary>
        Attempts to resolve a service instance within the current scope.
        </summary>
        <param name="service_type">The interface or abstract base class type to resolve.</param>
        <param name="name">Optional name for named service resolution.</param>
        <returns>An instance of the requested service type, or None if resolution fails.</returns>
        <example>
        <code>
        with container.create_scope() as scope:
            optional_service = scope.try_resolve(IOptionalService)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def create_child_scope(self) -> 'IContainerScope':
        """
        <summary>
        Creates a child scope that inherits from the current scope.
        </summary>
        <returns>A new child scope instance.</returns>
        <remarks>
        Child scopes inherit parent scope services but maintain their own
        scoped service instances. Disposing a parent scope disposes all child scopes.
        </remarks>
        <example>
        <code>
        with container.create_scope() as parent_scope:
            with parent_scope.create_child_scope() as child_scope:
                child_service = child_scope.resolve(IScopedService)
        </code>
        </example>
        """
        pass
    
    @abstractmethod
    def dispose(self) -> None:
        """
        <summary>
        Disposes the scope and all scoped service instances.
        </summary>
        <remarks>
        Automatically called when using the scope as a context manager.
        Manually calling dispose is only necessary when not using context managers.
        </remarks>
        <example>
        <code>
        scope = container.create_scope()
        try:
            service = scope.resolve(IScopedService)
        finally:
            scope.dispose()
        </code>
        </example>
        """
        pass
    
    @property
    @abstractmethod
    def is_disposed(self) -> bool:
        """
        <summary>
        Gets a value indicating whether the scope has been disposed.
        </summary>
        <value>True if the scope has been disposed, False otherwise.</value>
        """
        pass
```

---

## 🏗️ DIContainer Class

```python
class DIContainer(IDIContainer):
    """
    <summary>
    Primary implementation of the dependency injection container providing simplified
    access to the underlying MasterContainer infrastructure.
    </summary>
    <remarks>
    The DIContainer class serves as a facade over the complex MasterContainer system,
    providing a developer-friendly API optimized for game development scenarios.
    It supports all major dependency injection patterns while maintaining high performance
    and type safety.
    </remarks>
    <example>
    <code>
    # Basic usage
    container = DIContainer()
    container.register_singleton(IGameState, GameState)
    container.register(ICharacterFactory, CharacterFactory)
    
    # Service resolution
    game_state = container.resolve(IGameState)
    character_factory = container.resolve(ICharacterFactory)
    </code>
    </example>
    """
    
    def __init__(self, configuration: Optional['ContainerConfiguration'] = None,
                 parent_container: Optional['MasterContainer'] = None):
        """
        <summary>
        Initializes a new instance of the DIContainer class.
        </summary>
        <param name="configuration">Optional container configuration for customizing behavior.</param>
        <param name="parent_container">Optional parent MasterContainer for hierarchical scenarios.</param>
        <remarks>
        If no configuration is provided, default game-optimized settings are used.
        Parent container enables hierarchical dependency injection for modular game systems.
        </remarks>
        <example>
        <code>
        # Default configuration
        container = DIContainer()
        
        # Custom configuration
        config = ContainerConfiguration(enable_performance_monitoring=True)
        container = DIContainer(configuration=config)
        
        # Hierarchical container
        child_container = DIContainer(parent_container=master_container)
        </code>
        </example>
        """
        pass
    
    def get_performance_statistics(self) -> 'PerformanceStatistics':
        """
        <summary>
        Retrieves performance statistics for container operations.
        </summary>
        <returns>A PerformanceStatistics object containing performance metrics.</returns>
        <remarks>
        Performance statistics include resolution times, cache hit rates,
        memory usage, and throughput metrics. Useful for optimization and monitoring.
        </remarks>
        <example>
        <code>
        stats = container.get_performance_statistics()
        print(f"Average resolution time: {stats.average_resolution_time_ms:.3f}ms")
        print(f"Cache hit rate: {stats.cache_hit_rate:.2%}")
        </code>
        </example>
        """
        pass
    
    def validate_registrations(self) -> 'ValidationResult':
        """
        <summary>
        Validates all service registrations for consistency and resolvability.
        </summary>
        <returns>A ValidationResult indicating whether all registrations are valid.</returns>
        <remarks>
        Validation checks for circular dependencies, missing dependencies,
        lifetime mismatches, and other configuration issues.
        </remarks>
        <example>
        <code>
        result = container.validate_registrations()
        if not result.is_valid:
            for error in result.errors:
                print(f"Validation error: {error}")
        </code>
        </example>
        """
        pass
    
    def get_dependency_graph(self) -> Dict[Type, List[Type]]:
        """
        <summary>
        Generates a dependency graph showing service dependencies.
        </summary>
        <returns>A dictionary mapping service types to their dependencies.</returns>
        <remarks>
        The dependency graph is useful for understanding service relationships,
        identifying potential issues, and generating documentation.
        </remarks>
        <example>
        <code>
        graph = container.get_dependency_graph()
        for service, dependencies in graph.items():
            print(f"{service.__name__} depends on:")
            for dep in dependencies:
                print(f"  - {dep.__name__}")
        </code>
        </example>
        """
        pass
    
    def compile_registrations(self) -> None:
        """
        <summary>
        Pre-compiles service registrations for improved resolution performance.
        </summary>
        <remarks>
        Compilation analyzes dependency graphs and generates optimized resolution paths.
        Call this method after all services are registered and before high-frequency resolution.
        </remarks>
        <example>
        <code>
        # Register all services
        container.register_singleton(IGameState, GameState)
        container.register(ICharacterFactory, CharacterFactory)
        
        # Compile for performance
        container.compile_registrations()
        
        # Now resolution is optimized
        character_factory = container.resolve(ICharacterFactory)
        </code>
        </example>
        """
        pass
```

---

## 🔧 Registration Builder

```python
class RegistrationBuilder(IRegistrationBuilder[T]):
    """
    <summary>
    Concrete implementation of the registration builder providing fluent configuration API.
    </summary>
    <typeparam name="T">The service type being configured.</typeparam>
    <remarks>
    The registration builder enables method chaining for complex service configuration.
    All configuration methods return the builder instance for continued chaining.
    </remarks>
    """
    
    def __init__(self, container: DIContainer, service_type: Type[T], 
                 implementation_type: Type[T], name: Optional[str] = None):
        """
        <summary>
        Initializes a new instance of the RegistrationBuilder class.
        </summary>
        <param name="container">The container instance being configured.</param>
        <param name="service_type">The interface or abstract base class type.</param>
        <param name="implementation_type">The concrete implementation class.</param>
        <param name="name">Optional name for named service registration.</param>
        """
        pass
    
    def when(self, condition: Callable[[], bool]) -> 'RegistrationBuilder[T]':
        """
        <summary>
        Adds a condition that must be met for this registration to be used.
        </summary>
        <param name="condition">A function that returns True if the registration should be used.</param>
        <returns>The registration builder for method chaining.</returns>
        <remarks>
        Conditional registration enables dynamic service selection based on runtime conditions
        such as configuration settings, environment variables, or application state.
        </remarks>
        <example>
        <code>
        container.register(ILogger, DebugLogger)
                .when(lambda: os.getenv("DEBUG") == "true")
        container.register(ILogger, ProductionLogger)
                .when(lambda: os.getenv("DEBUG") != "true")
        </code>
        </example>
        """
        pass
    
    def with_priority(self, priority: int) -> 'RegistrationBuilder[T]':
        """
        <summary>
        Sets the priority for this registration when multiple implementations exist.
        </summary>
        <param name="priority">The priority value (higher values have higher priority).</param>
        <returns>The registration builder for method chaining.</returns>
        <remarks>
        Priority is used when resolving collections or when multiple conditional
        registrations could apply. Higher priority registrations are preferred.
        </remarks>
        <example>
        <code>
        container.register(IRenderer, OpenGLRenderer).with_priority(10)
        container.register(IRenderer, SoftwareRenderer).with_priority(1)
        </code>
        </example>
        """
        pass
```

---

## 📦 Container Factory

```python
class ContainerFactory:
    """
    <summary>
    Factory class for creating specialized container instances for different game systems.
    </summary>
    <remarks>
    The ContainerFactory provides pre-configured container instances optimized for
    specific game systems such as characters, puzzles, combat, and audio.
    </remarks>
    """
    
    @staticmethod
    def create_character_container(parent_container: Optional[DIContainer] = None) -> DIContainer:
        """
        <summary>
        Creates a container instance pre-configured for the character system.
        </summary>
        <param name="parent_container">Optional parent container for hierarchical configuration.</param>
        <returns>A DIContainer instance configured for character system services.</returns>
        <remarks>
        The character container includes registrations for character factories,
        ability systems, progression managers, and related services.
        </remarks>
        <example>
        <code>
        character_container = ContainerFactory.create_character_container()
        character_factory = character_container.resolve(ICharacterFactory)
        godzilla = character_factory.create_character("godzilla", level=5)
        </code>
        </example>
        """
        pass
    
    @staticmethod
    def create_puzzle_container(parent_container: Optional[DIContainer] = None) -> DIContainer:
        """
        <summary>
        Creates a container instance pre-configured for the puzzle system.
        </summary>
        <param name="parent_container">Optional parent container for hierarchical configuration.</param>
        <returns>A DIContainer instance configured for puzzle system services.</returns>
        <remarks>
        The puzzle container includes registrations for puzzle factories,
        element factories, difficulty scalers, and validation services.
        </remarks>
        <example>
        <code>
        puzzle_container = ContainerFactory.create_puzzle_container()
        puzzle_factory = puzzle_container.resolve(IPuzzleFactory)
        gravity_puzzle = puzzle_factory.create_puzzle("gravity_collapse")
        </code>
        </example>
        """
        pass
    
    @staticmethod
    def create_combat_container(parent_container: Optional[DIContainer] = None) -> DIContainer:
        """
        <summary>
        Creates a container instance pre-configured for the combat system.
        </summary>
        <param name="parent_container">Optional parent container for hierarchical configuration.</param>
        <returns>A DIContainer instance configured for combat system services.</returns>
        <remarks>
        The combat container includes registrations for enemy factories,
        AI systems, weapon factories, and combat effect managers.
        </remarks>
        <example>
        <code>
        combat_container = ContainerFactory.create_combat_container()
        enemy_factory = combat_container.resolve(IEnemyFactory)
        crystal_beast = enemy_factory.create_enemy("crystal_beast")
        </code>
        </example>
        """
        pass
    
    @staticmethod
    def create_game_container() -> DIContainer:
        """
        <summary>
        Creates a master container instance with all game systems pre-configured.
        </summary>
        <returns>A DIContainer instance configured for the complete game.</returns>
        <remarks>
        The game container includes all system containers as child containers,
        providing a unified dependency injection setup for the entire game.
        </remarks>
        <example>
        <code>
        game_container = ContainerFactory.create_game_container()
        
        # Access any game system service
        character_factory = game_container.resolve(ICharacterFactory)
        puzzle_factory = game_container.resolve(IPuzzleFactory)
        combat_engine = game_container.resolve(ICombatEngine)
        </code>
        </example>
        """
        pass
```

---

## ⚙️ Configuration Classes

```python
@dataclass
class ContainerConfiguration:
    """
    <summary>
    Configuration class for customizing DIContainer behavior and performance characteristics.
    </summary>
    <remarks>
    Container configuration allows fine-tuning of performance, monitoring, and behavior
    settings to optimize the container for specific game requirements.
    </remarks>
    """
    
    enable_performance_monitoring: bool = True
    """
    <summary>
    Gets or sets whether performance monitoring is enabled.
    </summary>
    <value>True to enable performance monitoring, False to disable.</value>
    <remarks>
    Performance monitoring tracks resolution times, cache hit rates, and memory usage.
    Disable in production for maximum performance if monitoring is not needed.
    </remarks>
    """
    
    enable_circular_dependency_detection: bool = True
    """
    <summary>
    Gets or sets whether circular dependency detection is enabled.
    </summary>
    <value>True to enable circular dependency detection, False to disable.</value>
    <remarks>
    Circular dependency detection prevents infinite loops during service resolution.
    Disabling can improve performance but may cause stack overflow errors.
    </remarks>
    """
    
    cache_compiled_expressions: bool = True
    """
    <summary>
    Gets or sets whether compiled expressions are cached for performance.
    </summary>
    <value>True to cache compiled expressions, False to compile on each use.</value>
    <remarks>
    Expression caching significantly improves resolution performance at the cost
    of increased memory usage. Recommended for production environments.
    </remarks>
    """
    
    max_resolution_depth: int = 50
    """
    <summary>
    Gets or sets the maximum allowed depth for dependency resolution.
    </summary>
    <value>The maximum number of nested dependencies allowed.</value>
    <remarks>
    Prevents stack overflow errors from deeply nested or circular dependencies.
    Increase for complex dependency graphs, decrease for memory-constrained environments.
    </remarks>
    """
    
    enable_lazy_initialization: bool = True
    """
    <summary>
    Gets or sets whether lazy initialization is enabled for expensive services.
    </summary>
    <value>True to enable lazy initialization, False to initialize immediately.</value>
    <remarks>
    Lazy initialization defers service creation until first access, improving
    startup performance for applications with many expensive services.
    </remarks>
    """
```

---

## 🚨 Exception Classes

```python
class DIContainerException(Exception):
    """
    <summary>
    Base exception class for all DIContainer-related errors.
    </summary>
    <remarks>
    All DIContainer exceptions inherit from this base class, enabling
    comprehensive error handling with a single catch block.
    </remarks>
    """
    
    def __init__(self, message: str, inner_exception: Optional[Exception] = None):
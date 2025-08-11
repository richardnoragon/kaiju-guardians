# 🧪 DIContainer Character Factory Integration Validation
## Kaiju Guardians: Earth's Protectors - System Integration Verification

> **Document Version**: 1.0  
> **Creation Date**: 2025-08-11  
> **Status**: Complete Integration Validation  
> **Purpose**: Validate DIContainer integration with Character Factory system

---

## 📋 Table of Contents

1. [Validation Overview](#-validation-overview)
2. [Integration Architecture Validation](#-integration-architecture-validation)
3. [Service Registration Validation](#-service-registration-validation)
4. [Character Creation Validation](#-character-creation-validation)
5. [Dependency Injection Validation](#-dependency-injection-validation)
6. [Performance Validation](#-performance-validation)
7. [Error Handling Validation](#-error-handling-validation)
8. [Scope Management Validation](#-scope-management-validation)
9. [Integration Test Suite](#-integration-test-suite)
10. [Validation Results](#-validation-results)

---

## 🎯 Validation Overview

### Validation Objectives

The DIContainer Character Factory integration validation ensures:

1. **Seamless Integration**: DIContainer works flawlessly with Character Factory system
2. **Type Safety**: All character-related services maintain compile-time type safety
3. **Performance**: Character creation meets sub-10ms performance targets
4. **Dependency Resolution**: Complex character dependencies resolve correctly
5. **Error Handling**: Graceful handling of character creation failures
6. **Resource Management**: Proper cleanup of character-related resources

### Validation Scope

**In Scope**:
- Character Factory service registration and resolution
- Character implementation dependency injection
- Ability system integration through DI
- Progression system dependency management
- Character controller integration
- Event system integration for character events

**Out of Scope**:
- Character AI behavior validation
- Character animation system integration
- Character physics integration
- Character audio integration

### Success Criteria

| Criterion | Target | Validation Method |
|-----------|--------|-------------------|
| **Character Creation Performance** | < 10ms | Performance benchmarks |
| **Type Safety** | 100% compile-time validation | Static analysis |
| **Dependency Resolution** | 100% success rate | Integration tests |
| **Memory Usage** | < 5MB per character | Memory profiling |
| **Error Recovery** | Graceful degradation | Error injection tests |

---

## 🏗️ Integration Architecture Validation

### Character System Container Setup

```python
# Character system container configuration validation
def validate_character_container_setup():
    """
    Validates that the character container is properly configured
    with all required services and dependencies.
    """
    
    # Create character container
    character_container = ContainerFactory.create_character_container()
    
    # Validate core character services are registered
    required_services = [
        ICharacterFactory,
        IAbilitySystem,
        IProgressionSystem,
        ISynergyCalculator,
        ICharacterController,
        IAbilityFactory,
        IStatCalculator,
        IEquipmentManager
    ]
    
    validation_results = []
    
    for service_type in required_services:
        is_registered = character_container.is_registered(service_type)
        validation_results.append({
            'service': service_type.__name__,
            'registered': is_registered,
            'status': '✅ PASS' if is_registered else '❌ FAIL'
        })
    
    return validation_results

# Expected Result: All services registered successfully
```

### Hierarchical Container Validation

```python
def validate_hierarchical_container_structure():
    """
    Validates that character container properly inherits from parent container
    and maintains proper service resolution hierarchy.
    """
    
    # Create parent container with shared services
    parent_container = DIContainer()
    parent_container.register_singleton(IConfiguration, Configuration)
    parent_container.register_singleton(IEventDispatcher, EventDispatcher)
    parent_container.register_singleton(ILogger, Logger)
    
    # Create character container as child
    character_container = ContainerFactory.create_character_container(parent_container)
    
    # Validate inheritance
    validation_tests = [
        {
            'test': 'Parent service resolution',
            'action': lambda: character_container.resolve(IConfiguration),
            'expected': 'Configuration instance from parent'
        },
        {
            'test': 'Child service resolution',
            'action': lambda: character_container.resolve(ICharacterFactory),
            'expected': 'CharacterFactory instance from child'
        },
        {
            'test': 'Service isolation',
            'action': lambda: parent_container.try_resolve(ICharacterFactory),
            'expected': 'None (service not in parent)'
        }
    ]
    
    results = []
    for test in validation_tests:
        try:
            result = test['action']()
            status = '✅ PASS' if result is not None else '❌ FAIL'
            results.append({
                'test': test['test'],
                'result': str(type(result).__name__ if result else 'None'),
                'status': status
            })
        except Exception as e:
            results.append({
                'test': test['test'],
                'result': f'Exception: {e}',
                'status': '❌ FAIL'
            })
    
    return results
```

---

## 📝 Service Registration Validation

### Character Factory Registration

```python
def validate_character_factory_registration():
    """
    Validates that character factory services are properly registered
    with correct lifetimes and dependencies.
    """
    
    container = DIContainer()
    
    # Register character system services
    container.register_singleton(ICharacterFactory, CharacterFactory)
    container.register_singleton(IAbilitySystem, AbilitySystem)
    container.register_singleton(IProgressionSystem, ProgressionSystem)
    container.register_transient(IAbility, AtomicBreath, name="atomic_breath")
    container.register_transient(IAbility, ThunderSlam, name="thunder_slam")
    container.register_transient(IAbility, HeatDash, name="heat_dash")
    
    # Validate registrations
    validation_checks = [
        {
            'service': ICharacterFactory,
            'expected_lifetime': 'Singleton',
            'expected_implementation': CharacterFactory
        },
        {
            'service': IAbilitySystem,
            'expected_lifetime': 'Singleton',
            'expected_implementation': AbilitySystem
        },
        {
            'service': IProgressionSystem,
            'expected_lifetime': 'Singleton',
            'expected_implementation': ProgressionSystem
        }
    ]
    
    results = []
    for check in validation_checks:
        registration = container.get_registration(check['service'])
        
        lifetime_match = registration.lifetime.name == check['expected_lifetime']
        impl_match = registration.implementation_type == check['expected_implementation']
        
        results.append({
            'service': check['service'].__name__,
            'lifetime_correct': lifetime_match,
            'implementation_correct': impl_match,
            'status': '✅ PASS' if lifetime_match and impl_match else '❌ FAIL'
        })
    
    return results

# Expected Result: All registrations validated successfully
```

### Named Service Registration Validation

```python
def validate_named_character_services():
    """
    Validates that character-specific services are properly registered
    with names for multi-implementation scenarios.
    """
    
    container = DIContainer()
    
    # Register character implementations with names
    container.register(IKaiju, Godzilla, name="godzilla")
    container.register(IKaiju, Kong, name="kong")
    container.register(IKaiju, Suko, name="suko")
    
    # Register abilities with names
    container.register(IAbility, AtomicBreath, name="atomic_breath")
    container.register(IAbility, TectonicRoar, name="tectonic_roar")
    container.register(IAbility, ThunderSlam, name="thunder_slam")
    container.register(IAbility, TitanGrapple, name="titan_grapple")
    container.register(IAbility, HeatDash, name="heat_dash")
    container.register(IAbility, CrystalTrap, name="crystal_trap")
    
    # Validate named resolutions
    named_services = [
        ("godzilla", Godzilla),
        ("kong", Kong),
        ("suko", Suko),
        ("atomic_breath", AtomicBreath),
        ("thunder_slam", ThunderSlam),
        ("heat_dash", HeatDash)
    ]
    
    results = []
    for name, expected_type in named_services:
        try:
            if name in ["godzilla", "kong", "suko"]:
                service = container.resolve(IKaiju, name=name)
            else:
                service = container.resolve(IAbility, name=name)
            
            type_match = isinstance(service, expected_type)
            results.append({
                'name': name,
                'expected_type': expected_type.__name__,
                'actual_type': type(service).__name__,
                'status': '✅ PASS' if type_match else '❌ FAIL'
            })
        except Exception as e:
            results.append({
                'name': name,
                'expected_type': expected_type.__name__,
                'actual_type': f'Exception: {e}',
                'status': '❌ FAIL'
            })
    
    return results
```

---

## 🦖 Character Creation Validation

### Basic Character Creation

```python
def validate_basic_character_creation():
    """
    Validates that characters can be created successfully through
    the dependency injection system.
    """
    
    # Setup container with character system
    container = setup_character_container()
    
    # Test character creation scenarios
    creation_tests = [
        {
            'character_type': 'godzilla',
            'level': 1,
            'abilities': ['atomic_breath'],
            'expected_type': Godzilla
        },
        {
            'character_type': 'kong',
            'level': 5,
            'abilities': ['thunder_slam', 'titan_grapple'],
            'expected_type': Kong
        },
        {
            'character_type': 'suko',
            'level': 10,
            'abilities': ['heat_dash', 'crystal_trap'],
            'expected_type': Suko
        }
    ]
    
    results = []
    character_factory = container.resolve(ICharacterFactory)
    
    for test in creation_tests:
        try:
            character = character_factory.create_character(
                character_type=test['character_type'],
                level=test['level'],
                abilities=test['abilities']
            )
            
            # Validate character properties
            type_correct = isinstance(character, test['expected_type'])
            level_correct = character.level == test['level']
            abilities_correct = len(character.abilities) == len(test['abilities'])
            
            all_correct = type_correct and level_correct and abilities_correct
            
            results.append({
                'character_type': test['character_type'],
                'type_correct': type_correct,
                'level_correct': level_correct,
                'abilities_correct': abilities_correct,
                'status': '✅ PASS' if all_correct else '❌ FAIL'
            })
            
        except Exception as e:
            results.append({
                'character_type': test['character_type'],
                'type_correct': False,
                'level_correct': False,
                'abilities_correct': False,
                'status': f'❌ FAIL - Exception: {e}'
            })
    
    return results

def setup_character_container() -> DIContainer:
    """Helper function to setup character container for testing."""
    container = DIContainer()
    
    # Register core services
    container.register_singleton(ICharacterFactory, CharacterFactory)
    container.register_singleton(IAbilitySystem, AbilitySystem)
    container.register_singleton(IProgressionSystem, ProgressionSystem)
    container.register_singleton(ISynergyCalculator, SynergyCalculator)
    
    # Register character implementations
    container.register(IKaiju, Godzilla, name="godzilla")
    container.register(IKaiju, Kong, name="kong")
    container.register(IKaiju, Suko, name="suko")
    
    # Register abilities
    container.register(IAbility, AtomicBreath, name="atomic_breath")
    container.register(IAbility, TectonicRoar, name="tectonic_roar")
    container.register(IAbility, ThunderSlam, name="thunder_slam")
    container.register(IAbility, TitanGrapple, name="titan_grapple")
    container.register(IAbility, HeatDash, name="heat_dash")
    container.register(IAbility, CrystalTrap, name="crystal_trap")
    
    return container
```

### Complex Character Creation with Dependencies

```python
def validate_complex_character_creation():
    """
    Validates character creation with complex dependency injection scenarios.
    """
    
    container = setup_character_container()
    
    # Test complex scenarios
    complex_tests = [
        {
            'name': 'Character with progression system',
            'test': lambda: create_character_with_progression(container),
            'validation': lambda char: char.progression_system is not None
        },
        {
            'name': 'Character with ability system',
            'test': lambda: create_character_with_abilities(container),
            'validation': lambda char: len(char.abilities) > 0
        },
        {
            'name': 'Character with synergy calculator',
            'test': lambda: create_character_with_synergy(container),
            'validation': lambda char: char.synergy_calculator is not None
        },
        {
            'name': 'Character with equipment manager',
            'test': lambda: create_character_with_equipment(container),
            'validation': lambda char: char.equipment_manager is not None
        }
    ]
    
    results = []
    for test in complex_tests:
        try:
            character = test['test']()
            is_valid = test['validation'](character)
            
            results.append({
                'test_name': test['name'],
                'character_created': character is not None,
                'validation_passed': is_valid,
                'status': '✅ PASS' if character and is_valid else '❌ FAIL'
            })
            
        except Exception as e:
            results.append({
                'test_name': test['name'],
                'character_created': False,
                'validation_passed': False,
                'status': f'❌ FAIL - Exception: {e}'
            })
    
    return results

def create_character_with_progression(container: DIContainer) -> ICharacter:
    """Create character with progression system dependency."""
    character_factory = container.resolve(ICharacterFactory)
    return character_factory.create_character_with_progression("godzilla", level=5)

def create_character_with_abilities(container: DIContainer) -> ICharacter:
    """Create character with ability system dependency."""
    character_factory = container.resolve(ICharacterFactory)
    return character_factory.create_character("kong", level=3, abilities=["thunder_slam", "titan_grapple"])

def create_character_with_synergy(container: DIContainer) -> ICharacter:
    """Create character with synergy calculator dependency."""
    character_factory = container.resolve(ICharacterFactory)
    return character_factory.create_character_with_synergy("suko", level=7)

def create_character_with_equipment(container: DIContainer) -> ICharacter:
    """Create character with equipment manager dependency."""
    character_factory = container.resolve(ICharacterFactory)
    return character_factory.create_character_with_equipment("godzilla", level=10)
```

---

## 🔗 Dependency Injection Validation

### Constructor Injection Validation

```python
def validate_constructor_injection():
    """
    Validates that character classes properly receive dependencies
    through constructor injection.
    """
    
    container = setup_character_container()
    
    # Test constructor injection scenarios
    injection_tests = [
        {
            'service': ICharacterFactory,
            'expected_dependencies': [IAbilitySystem, IProgressionSystem, ISynergyCalculator],
            'test_name': 'CharacterFactory constructor injection'
        },
        {
            'service': IAbilitySystem,
            'expected_dependencies': [IEventDispatcher, IConfiguration],
            'test_name': 'AbilitySystem constructor injection'
        },
        {
            'service': IProgressionSystem,
            'expected_dependencies': [IEventDispatcher, IStatCalculator],
            'test_name': 'ProgressionSystem constructor injection'
        }
    ]
    
    results = []
    for test in injection_tests:
        try:
            service = container.resolve(test['service'])
            
            # Validate dependencies are injected
            dependencies_injected = []
            for dep_type in test['expected_dependencies']:
                dep_attr_name = dep_type.__name__.lower().replace('i', '', 1)
                has_dependency = hasattr(service, dep_attr_name)
                dependencies_injected.append(has_dependency)
            
            all_injected = all(dependencies_injected)
            
            results.append({
                'test_name': test['test_name'],
                'service_resolved': service is not None,
                'dependencies_injected': dependencies_injected,
                'all_dependencies_present': all_injected,
                'status': '✅ PASS' if service and all_injected else '❌ FAIL'
            })
            
        except Exception as e:
            results.append({
                'test_name': test['test_name'],
                'service_resolved': False,
                'dependencies_injected': [],
                'all_dependencies_present': False,
                'status': f'❌ FAIL - Exception: {e}'
            })
    
    return results
```

### Circular Dependency Detection

```python
def validate_circular_dependency_detection():
    """
    Validates that circular dependencies in character system are properly detected.
    """
    
    container = DIContainer()
    
    # Create intentional circular dependency scenario
    try:
        # This should trigger circular dependency detection
        container.register(ICharacterA, CharacterA)  # Depends on ICharacterB
        container.register(ICharacterB, CharacterB)  # Depends on ICharacterA
        
        # Attempt resolution - should fail with CircularDependencyException
        character_a = container.resolve(ICharacterA)
        
        return {
            'test_name': 'Circular dependency detection',
            'exception_thrown': False,
            'resolution_succeeded': True,
            'status': '❌ FAIL - Circular dependency not detected'
        }
        
    except CircularDependencyException as e:
        return {
            'test_name': 'Circular dependency detection',
            'exception_thrown': True,
            'exception_type': 'CircularDependencyException',
            'resolution_succeeded': False,
            'status': '✅ PASS - Circular dependency properly detected'
        }
        
    except Exception as e:
        return {
            'test_name': 'Circular dependency detection',
            'exception_thrown': True,
            'exception_type': type(e).__name__,
            'resolution_succeeded': False,
            'status': f'❌ FAIL - Unexpected exception: {e}'
        }

# Mock classes for circular dependency test
class CharacterA:
    def __init__(self, character_b: 'ICharacterB'):
        self.character_b = character_b

class CharacterB:
    def __init__(self, character_a: 'ICharacterA'):
        self.character_a = character_a
```

---

## ⚡ Performance Validation

### Character Creation Performance

```python
import time
import statistics

def validate_character_creation_performance():
    """
    Validates that character creation meets performance targets.
    """
    
    container = setup_character_container()
    character_factory = container.resolve(ICharacterFactory)
    
    # Performance test scenarios
    performance_tests = [
        {
            'name': 'Basic character creation',
            'target_ms': 10,
            'iterations': 1000,
            'test_func': lambda: character_factory.create_character("godzilla", level=1)
        },
        {
            'name': 'Character with abilities',
            'target_ms': 15,
            'iterations': 500,
            'test_func': lambda: character_factory.create_character("kong", level=5, abilities=["thunder_slam", "titan_grapple"])
        },
        {
            'name': 'Complex character creation',
            'target_ms': 25,
            'iterations': 100,
            'test_func': lambda: character_factory.create_character_with_full_setup("suko", level=10)
        }
    ]
    
    results = []
    for test in performance_tests:
        # Warm up
        for _ in range(10):
            test['test_func']()
        
        # Measure performance
        times = []
        for _ in range(test['iterations']):
            start_time = time.perf_counter()
            test['test_func']()
            end_time = time.perf_counter()
            times.append((end_time - start_time) * 1000)  # Convert to milliseconds
        
        # Calculate statistics
        avg_time = statistics.mean(times)
        median_time = statistics.median(times)
        p95_time = statistics.quantiles(times, n=20)[18]  # 95th percentile
        
        meets_target = avg_time <= test['target_ms']
        
        results.append({
            'test_name': test['name'],
            'target_ms': test['target_ms'],
            'avg_time_ms': round(avg_time, 3),
            'median_time_ms': round(median_time, 3),
            'p95_time_ms': round(p95_time, 3),
            'meets_target': meets_target,
            'status': '✅ PASS' if meets_target else '❌ FAIL'
        })
    
    return results
```

### Memory Usage Validation

```python
import psutil
import gc

def validate_character_memory_usage():
    """
    Validates that character creation doesn't cause memory leaks
    and stays within memory targets.
    """
    
    container = setup_character_container()
    character_factory = container.resolve(ICharacterFactory)
    
    # Memory test scenarios
    memory_tests = [
        {
            'name': 'Single character memory usage',
            'target_mb': 5,
            'test_func': lambda: create_single_character(character_factory)
        },
        {
            'name': 'Multiple characters memory usage',
            'target_mb': 50,
            'test_func': lambda: create_multiple_characters(character_factory, count=10)
        },
        {
            'name': 'Character creation/disposal cycle',
            'target_mb': 10,
            'test_func': lambda: character_creation_disposal_cycle(character_factory, cycles=100)
        }
    ]
    
    results = []
    process = psutil.Process()
    
    for test in memory_tests:
        # Measure baseline memory
        gc.collect()
        baseline_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Run test
        test['test_func']()
        
        # Measure memory after test
        gc.collect()
        after_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        memory_increase = after_memory - baseline_memory
        meets_target = memory_increase <= test['target_mb']
        
        results.append({
            'test_name': test['name'],
            'target_mb': test['target_mb'],
            'baseline_mb': round(baseline_memory, 2),
            'after_mb': round(after_memory, 2),
            'increase_mb': round(memory_increase, 2),
            'meets_target': meets_target,
            'status': '✅ PASS' if meets_target else '❌ FAIL'
        })
    
    return results

def create_single_character(factory: ICharacterFactory) -> ICharacter:
    """Create a single character for memory testing."""
    return factory.create_character("godzilla", level=5, abilities=["atomic_breath"])

def create_multiple_characters(factory: ICharacterFactory, count: int) -> List[ICharacter]:
    """Create multiple characters for memory testing."""
    characters = []
    for i in range(count):
        character_type = ["godzilla", "kong", "suko"][i % 3]
        character = factory.create_character(character_type, level=i+1)
        characters.append(character)
    return characters

def character_creation_disposal_cycle(factory: ICharacterFactory, cycles: int):
    """Test character creation and disposal cycles."""
    for i in range(cycles):
        character = factory.create_character("godzilla", level=1)
        # Simulate character disposal
        del character
        if i % 10 == 0:
            gc.collect()
```

---

## 🚨 Error Handling Validation

### Service Resolution Error Handling

```python
def validate_service_resolution_error_handling():
    """
    Validates that service resolution errors are handled gracefully
    in character system scenarios.
    """
    
    container = DIContainer()
    
    # Error handling test scenarios
    error_tests = [
        {
            'name': 'Unregistered service resolution',
            'test_func': lambda: container.resolve(IUnregisteredService),
            'expected_exception': ServiceNotRegisteredException,
            'should_fail': True
        },
        {
            'name': 'Optional service resolution',
            'test_func': lambda: container.try_resolve(IUnregisteredService),
            'expected_result': None,
            'should_fail': False
        },
        {
            'name': 'Named service not found',
            'test_func': lambda: container.resolve(ICharacter, name="nonexistent"),
            'expected_exception': ServiceNotRegisteredException,
            'should_fail': True
        },
        {
            'name': 'Invalid character type creation',
            'test_func': lambda: create_invalid_character(container),
            'expected_exception': ValueError,
            'should_fail': True
        }
    ]
    
    results = []
    for test in error_tests:
        try:
            result = test['test_func']()
            
            if test['should_fail']:
                results.append({
                    'test_name': test['name'],
                    'expected_to_fail': True,
                    'actually_failed': False,
                    'result': str(result),
                    'status': '❌ FAIL - Should have thrown exception'
                })
            else:
                expected_result = test.get('expected_result')
                result_correct = result == expected_result
                results.append({
                    'test_name': test['name'],
                    'expected_to_fail': False,
                    'actually_failed': False,
                    'result_correct': result_correct,
                    'status': '✅ PASS' if result_correct else '❌ FAIL'
                })
                
        except Exception as e:
            if test['should_fail']:
                expected_exception = test.get('expected_exception')
                correct_exception = isinstance(e, expected_exception) if expected_exception else True
                results.append({
                    'test_name': test['name'],
                    'expected_to_fail': True,
                    'actually_failed': True,
                    'exception_type': type(e).__name__,
                    'correct_exception': correct_exception,
                    'status': '✅ PASS' if correct_exception else '❌ FAIL'
                })
            else:
                results.append({
                    'test_name': test['name'],
                    'expected_to_fail': False,
                    'actually_failed': True,
                    'exception_type': type(e).__name__,
                    'status': f'❌ FAIL - Unexpected exception: {e}'
                })
    
    return results

def create_invalid_character(container: DIContainer) -> ICharacter:
    """Attempt to create character with invalid parameters."""
    character_factory = container.resolve(ICharacterFactory)
    return character_factory.create_character("invalid_type", level=-1)
```

---

## 🔄 Scope Management Validation

### Character Scope Lifecycle

```python
def validate_character_scope_lifecycle():
    """
    Validates that character-related scoped services are properly managed
    throughout their lifecycle.
    """
    
    container = setup_character_container()
    
    # Register scoped services
    container.register_scoped(IPlayerSession, PlayerSession)
    container.register_scoped(IGameInstance, GameInstance)
    
    scope_tests = [
        {
            'name': 'Scope creation and disposal',
            'test_func': lambda: test_scope_creation_disposal(container)
        },
        {
            'name': 'Scoped service sharing within scope',
            'test_func': lambda: test_scoped_service_sharing(container)
        },
        {
            'name': 'Scope isolation between scopes',
            'test_func': lambda: test_scope_isolation(container)
        },
        {
            'name': 'Nested scope management',
            'test_func': lambda: test_nested_scopes(container)
        }
    ]
    
    results = []
    for test in scope_tests:
        try:
            test_result = test['test_func']()
            results.append({
                'test_name': test['name'],
                'passed': test_result,
                'status': '✅ PASS' if test_result else '❌ FAIL'
            })
        except Exception as e:
            results.append({
                'test_name': test['name'],
                'passed': False,
                'exception': str(e),
                'status': f'❌ FAIL - Exception: {e}'
            })
    
    return results

def test_scope_creation_disposal(container: DIContainer) -> bool:
    """Test basic scope creation and disposal."""
    with container.create_scope() as scope:
        session = scope.resolve(IPlayerSession)
        assert session is not None
        assert not scope.is_disposed
    
    # Scope should be disposed after context exit
    assert scope.is_disposed
    return True

def test_scoped_service_sharing(container: DIContainer) -> bool:
    """Test that scoped services are shared within the same scope."""
    with container.create_scope() as scope:
        session1 = scope.resolve(IPlayerSession)
        session2 = scope.resolve(IPlayerSession)
        
        # Should be the same instance
        assert session1 is session2
    
    return True

def test_scope_isolation(container: DIContainer) -> bool:
    """Test that different scopes have different service instances."""
    with container.create_scope() as scope1:
        session1 = scope1.resolve(IPlayerSession)
    
    with container.create_scope() as scope2:
        session2 = scope2.resolve(IPlayerSession)
    
    # Should be different instances
    assert session1 is not session2
    return True

def test_nested_scopes(container: DIContainer) -> bool:
    """Test nested scope behavior."""
    with container.create_scope() as parent_scope:
        parent_session = parent_scope.resolve(IPlayerSession)
        
        with parent_scope.create_child_scope() as child_scope:
            child_session =
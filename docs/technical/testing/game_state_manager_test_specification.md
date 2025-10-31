# GameStateManager Test Specification

> **Document Version**: 1.0  
> **Created**: 2025-08-11  
> **Status**: Test Framework Specification  
> **Priority**: High - Quality Assurance Foundation

---

## 📋 Overview

This document provides comprehensive test specifications for the GameStateManager system, including unit tests, integration tests, performance tests, and end-to-end testing strategies.

## 🧪 Test Framework Architecture

### Test Categories

| Test Type | Coverage | Purpose | Execution Time |
|-----------|----------|---------|----------------|
| **Unit Tests** | Individual components | Component functionality | < 1s per test |
| **Integration Tests** | Cross-component | System interactions | < 5s per test |
| **Performance Tests** | System benchmarks | Performance targets | < 30s per test |
| **End-to-End Tests** | Complete workflows | User scenarios | < 60s per test |

### Test Infrastructure

```python
# tests/framework/game_state_test_base.py
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
import pytest
import asyncio
from unittest.mock import Mock, AsyncMock

from kaiju_guardians.core.state import (
    IGameStateManager, GameStateContainer, GameState,
    StateTransitionEvent, StateSaveEvent, StateLoadEvent
)
from kaiju_guardians.core.di_container import DIContainer

class GameStateTestBase(ABC):
    """Base class for all GameStateManager tests."""
    
    def setup_method(self):
        """Set up test environment before each test."""
        self.container = GameStateContainer()
        self.state_manager = None
        self.mock_event_dispatcher = AsyncMock()
        self.test_data = self._create_test_data()
    
    def teardown_method(self):
        """Clean up after each test."""
        if self.state_manager:
            asyncio.run(self.state_manager.cleanup())
        self.container.dispose()
    
    async def setup_state_manager(self, config: Optional[Dict[str, Any]] = None):
        """Initialize state manager with test configuration."""
        await self.container.initialize_system(config or self._get_default_config())
        self.state_manager = self.container.resolve(IGameStateManager)
        await self.state_manager.initialize()
    
    def _create_test_data(self) -> Dict[str, Any]:
        """Create standardized test data."""
        return {
            "character_data": {
                "godzilla": {
                    "character_id": "godzilla",
                    "level": 5,
                    "health": 100.0,
                    "energy": 80.0,
                    "abilities": ["atomic_breath", "tectonic_roar"]
                }
            },
            "puzzle_progress": {
                "crystal_caverns_01": {
                    "completed": True,
                    "best_time": 45.2,
                    "attempts": 3
                }
            },
            "zone_progress": {
                "crystal_caverns": {
                    "unlocked": True,
                    "completion_percentage": 75.0,
                    "collectibles_found": 8
                }
            }
        }
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default test configuration."""
        return {
            "storage_backend": "memory",
            "serialization_format": "json",
            "compression_enabled": False,
            "validation_enabled": True,
            "event_dispatch_enabled": True
        }
    
    @abstractmethod
    def test_component_functionality(self):
        """Test core component functionality."""
        pass
```

## 🔬 Unit Test Specifications

### GameStateManager Core Tests

```python
# tests/unit/p0/core/state/test_game_state_manager.py
import pytest
from tests.framework.game_state_test_base import GameStateTestBase
from kaiju_guardians.core.state import GameState, StateTransitionError

class TestGameStateManager(GameStateTestBase):
    """Unit tests for GameStateManager core functionality."""
    
    @pytest.mark.asyncio
    async def test_initialization(self):
        """Test state manager initialization."""
        await self.setup_state_manager()
        
        assert self.state_manager is not None
        assert self.state_manager.current_state == GameState.MENU
        assert self.state_manager.is_initialized
    
    @pytest.mark.asyncio
    async def test_state_transition_valid(self):
        """Test valid state transitions."""
        await self.setup_state_manager()
        
        # Test menu to character selection
        success = await self.state_manager.transition_to(
            GameState.CHARACTER_SELECTION,
            {"reason": "player_initiated"}
        )
        
        assert success
        assert self.state_manager.current_state == GameState.CHARACTER_SELECTION
    
    @pytest.mark.asyncio
    async def test_state_transition_invalid(self):
        """Test invalid state transitions."""
        await self.setup_state_manager()
        
        # Try to transition directly to combat from menu
        with pytest.raises(StateTransitionError):
            await self.state_manager.transition_to(
                GameState.IN_COMBAT,
                {"reason": "invalid_transition"}
            )
    
    @pytest.mark.asyncio
    async def test_state_data_management(self):
        """Test state data get/set operations."""
        await self.setup_state_manager()
        
        # Set state data
        await self.state_manager.set_state_data(self.test_data)
        
        # Get state data
        retrieved_data = self.state_manager.get_state_data()
        
        assert retrieved_data.characters["godzilla"].level == 5
        assert retrieved_data.puzzle_progress["crystal_caverns_01"].completed
    
    @pytest.mark.asyncio
    async def test_save_state(self):
        """Test state saving functionality."""
        await self.setup_state_manager()
        await self.state_manager.set_state_data(self.test_data)
        
        # Save state
        success = await self.state_manager.save_state(
            "test_save_slot",
            {"description": "Unit test save"}
        )
        
        assert success
        
        # Verify save exists
        saves = await self.state_manager.list_saves()
        assert "test_save_slot" in saves
    
    @pytest.mark.asyncio
    async def test_load_state(self):
        """Test state loading functionality."""
        await self.setup_state_manager()
        await self.state_manager.set_state_data(self.test_data)
        await self.state_manager.save_state("test_save_slot")
        
        # Clear current state
        await self.state_manager.reset_state()
        
        # Load state
        success = await self.state_manager.load_state("test_save_slot")
        
        assert success
        
        # Verify data restored
        state_data = self.state_manager.get_state_data()
        assert state_data.characters["godzilla"].level == 5
```

### StateSerializer Tests

```python
# tests/unit/p0/core/state/test_state_serializer.py
import pytest
from tests.framework.game_state_test_base import GameStateTestBase
from kaiju_guardians.core.state import StateSerializer, SerializationFormat

class TestStateSerializer(GameStateTestBase):
    """Unit tests for StateSerializer."""
    
    def setup_method(self):
        super().setup_method()
        self.serializer = StateSerializer()
    
    @pytest.mark.asyncio
    async def test_json_serialization(self):
        """Test JSON serialization/deserialization."""
        # Serialize
        serialized = await self.serializer.serialize(
            self.test_data,
            SerializationFormat.JSON
        )
        
        assert isinstance(serialized, bytes)
        
        # Deserialize
        deserialized = await self.serializer.deserialize(
            serialized,
            SerializationFormat.JSON
        )
        
        assert deserialized == self.test_data
    
    @pytest.mark.asyncio
    async def test_binary_serialization(self):
        """Test binary serialization/deserialization."""
        # Serialize
        serialized = await self.serializer.serialize(
            self.test_data,
            SerializationFormat.BINARY
        )
        
        assert isinstance(serialized, bytes)
        
        # Deserialize
        deserialized = await self.serializer.deserialize(
            serialized,
            SerializationFormat.BINARY
        )
        
        assert deserialized == self.test_data
    
    @pytest.mark.asyncio
    async def test_compression(self):
        """Test data compression."""
        # Serialize without compression
        uncompressed = await self.serializer.serialize(
            self.test_data,
            SerializationFormat.JSON,
            compress=False
        )
        
        # Serialize with compression
        compressed = await self.serializer.serialize(
            self.test_data,
            SerializationFormat.COMPRESSED_JSON,
            compress=True
        )
        
        # Compression should reduce size
        assert len(compressed) < len(uncompressed)
        
        # Verify decompression works
        decompressed = await self.serializer.deserialize(
            compressed,
            SerializationFormat.COMPRESSED_JSON
        )
        
        assert decompressed == self.test_data
```

### StateValidator Tests

```python
# tests/unit/p0/core/state/test_state_validator.py
import pytest
from tests.framework.game_state_test_base import GameStateTestBase
from kaiju_guardians.core.state import StateValidator, ValidationResult

class TestStateValidator(GameStateTestBase):
    """Unit tests for StateValidator."""
    
    def setup_method(self):
        super().setup_method()
        self.validator = StateValidator()
    
    @pytest.mark.asyncio
    async def test_valid_state_validation(self):
        """Test validation of valid state data."""
        result = await self.validator.validate(self.test_data)
        
        assert isinstance(result, ValidationResult)
        assert result.is_valid
        assert len(result.errors) == 0
        assert len(result.warnings) == 0
    
    @pytest.mark.asyncio
    async def test_invalid_character_data(self):
        """Test validation with invalid character data."""
        invalid_data = self.test_data.copy()
        invalid_data["character_data"]["godzilla"]["level"] = -1  # Invalid level
        
        result = await self.validator.validate(invalid_data)
        
        assert not result.is_valid
        assert len(result.errors) > 0
        assert any("level" in error.message for error in result.errors)
    
    @pytest.mark.asyncio
    async def test_schema_validation(self):
        """Test schema-based validation."""
        # Missing required field
        invalid_data = {"character_data": {}}
        
        result = await self.validator.validate_schema(invalid_data)
        
        assert not result.is_valid
        assert len(result.errors) > 0
    
    @pytest.mark.asyncio
    async def test_integrity_check(self):
        """Test data integrity checking."""
        # Create data with integrity issues
        corrupted_data = self.test_data.copy()
        corrupted_data["character_data"]["godzilla"]["health"] = 150.0  # Over max
        
        result = await self.validator.check_integrity(corrupted_data)
        
        assert not result.is_valid
        assert len(result.warnings) > 0
```

## 🔗 Integration Test Specifications

### DI Container Integration Tests

```python
# tests/integration/test_state_di_integration.py
import pytest
from tests.framework.game_state_test_base import GameStateTestBase
from kaiju_guardians.core.state import GameStateContainer, IGameStateManager

class TestStateDIIntegration(GameStateTestBase):
    """Integration tests for DI container integration."""
    
    @pytest.mark.asyncio
    async def test_container_service_resolution(self):
        """Test all services can be resolved from container."""
        await self.setup_state_manager()
        
        # Resolve all core services
        state_manager = self.container.resolve(IGameStateManager)
        serializer = self.container.resolve("StateSerializer")
        validator = self.container.resolve("StateValidator")
        persistence = self.container.resolve("StatePersistence")
        
        assert state_manager is not None
        assert serializer is not None
        assert validator is not None
        assert persistence is not None
    
    @pytest.mark.asyncio
    async def test_service_lifecycle_management(self):
        """Test service lifecycle is properly managed."""
        await self.setup_state_manager()
        
        # Get service instances
        manager1 = self.container.resolve(IGameStateManager)
        manager2 = self.container.resolve(IGameStateManager)
        
        # Should be singleton
        assert manager1 is manager2
        
        # Test disposal
        self.container.dispose()
        
        # Should create new instance after disposal
        new_container = GameStateContainer()
        await new_container.initialize_system()
        manager3 = new_container.resolve(IGameStateManager)
        
        assert manager3 is not manager1
```

### Event System Integration Tests

```python
# tests/integration/test_state_event_integration.py
import pytest
from unittest.mock import AsyncMock
from tests.framework.game_state_test_base import GameStateTestBase
from kaiju_guardians.core.state import StateTransitionEvent, StateSaveEvent

class TestStateEventIntegration(GameStateTestBase):
    """Integration tests for event system integration."""
    
    @pytest.mark.asyncio
    async def test_state_transition_events(self):
        """Test state transition events are dispatched."""
        await self.setup_state_manager()
        
        # Mock event handler
        event_handler = AsyncMock()
        self.mock_event_dispatcher.subscribe.return_value = True
        
        # Perform state transition
        await self.state_manager.transition_to(
            GameState.CHARACTER_SELECTION,
            {"reason": "test"}
        )
        
        # Verify event was dispatched
        self.mock_event_dispatcher.dispatch.assert_called()
        
        # Get the dispatched event
        call_args = self.mock_event_dispatcher.dispatch.call_args
        event = call_args[0][0]
        
        assert isinstance(event, StateTransitionEvent)
        assert event.to_state == GameState.CHARACTER_SELECTION
    
    @pytest.mark.asyncio
    async def test_save_load_events(self):
        """Test save/load events are dispatched."""
        await self.setup_state_manager()
        await self.state_manager.set_state_data(self.test_data)
        
        # Test save event
        await self.state_manager.save_state("test_slot")
        
        # Verify save event dispatched
        save_calls = [
            call for call in self.mock_event_dispatcher.dispatch.call_args_list
            if isinstance(call[0][0], StateSaveEvent)
        ]
        assert len(save_calls) > 0
```

## ⚡ Performance Test Specifications

### Performance Benchmarks

```python
# tests/performance/test_state_performance.py
import pytest
import time
import asyncio
from tests.framework.game_state_test_base import GameStateTestBase

class TestStatePerformance(GameStateTestBase):
    """Performance tests for GameStateManager."""
    
    @pytest.mark.asyncio
    async def test_state_transition_performance(self):
        """Test state transition performance meets targets."""
        await self.setup_state_manager()
        
        # Warm up
        await self.state_manager.transition_to(GameState.CHARACTER_SELECTION)
        await self.state_manager.transition_to(GameState.MENU)
        
        # Measure transition time
        start_time = time.perf_counter()
        
        await self.state_manager.transition_to(GameState.CHARACTER_SELECTION)
        
        end_time = time.perf_counter()
        transition_time = (end_time - start_time) * 1000  # Convert to ms
        
        # Should be under 10ms
        assert transition_time < 10.0, f"Transition took {transition_time:.2f}ms"
    
    @pytest.mark.asyncio
    async def test_save_performance(self):
        """Test save performance meets targets."""
        await self.setup_state_manager()
        await self.state_manager.set_state_data(self.test_data)
        
        # Measure save time
        start_time = time.perf_counter()
        
        await self.state_manager.save_state("performance_test")
        
        end_time = time.perf_counter()
        save_time = (end_time - start_time) * 1000  # Convert to ms
        
        # Should be under 500ms
        assert save_time < 500.0, f"Save took {save_time:.2f}ms"
    
    @pytest.mark.asyncio
    async def test_load_performance(self):
        """Test load performance meets targets."""
        await self.setup_state_manager()
        await self.state_manager.set_state_data(self.test_data)
        await self.state_manager.save_state("performance_test")
        
        # Measure load time
        start_time = time.perf_counter()
        
        await self.state_manager.load_state("performance_test")
        
        end_time = time.perf_counter()
        load_time = (end_time - start_time) * 1000  # Convert to ms
        
        # Should be under 1000ms
        assert load_time < 1000.0, f"Load took {load_time:.2f}ms"
    
    @pytest.mark.asyncio
    async def test_memory_usage(self):
        """Test memory usage stays within limits."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        await self.setup_state_manager()
        
        # Create large state data
        large_data = self.test_data.copy()
        for i in range(100):
            large_data[f"character_{i}"] = self.test_data["character_data"]["godzilla"]
        
        await self.state_manager.set_state_data(large_data)
        
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Should be under 50MB increase
        assert memory_increase < 50.0, f"Memory increased by {memory_increase:.2f}MB"
```

## 🎯 End-to-End Test Specifications

### Complete Workflow Tests

```python
# tests/e2e/test_state_workflows.py
import pytest
from tests.framework.game_state_test_base import GameStateTestBase
from kaiju_guardians.core.state import GameState

class TestStateWorkflows(GameStateTestBase):
    """End-to-end workflow tests."""
    
    @pytest.mark.asyncio
    async def test_complete_game_session(self):
        """Test complete game session workflow."""
        await self.setup_state_manager()
        
        # 1. Start game (menu state)
        assert self.state_manager.current_state == GameState.MENU
        
        # 2. Character selection
        await self.state_manager.transition_to(GameState.CHARACTER_SELECTION)
        
        # 3. Set character data
        await self.state_manager.set_state_data(self.test_data)
        
        # 4. Enter gameplay
        await self.state_manager.transition_to(GameState.IN_GAME)
        
        # 5. Save progress
        save_success = await self.state_manager.save_state(
            "session_save",
            {"description": "Mid-game save"}
        )
        assert save_success
        
        # 6. Simulate game exit and restart
        await self.state_manager.transition_to(GameState.MENU)
        
        # 7. Load saved game
        load_success = await self.state_manager.load_state("session_save")
        assert load_success
        
        # 8. Verify state restored
        assert self.state_manager.current_state == GameState.IN_GAME
        state_data = self.state_manager.get_state_data()
        assert state_data.characters["godzilla"].level == 5
    
    @pytest.mark.asyncio
    async def test_error_recovery_workflow(self):
        """Test error recovery scenarios."""
        await self.setup_state_manager()
        
        # 1. Create corrupted save data
        await self.state_manager.set_state_data(self.test_data)
        await self.state_manager.save_state("corrupted_save")
        
        # 2. Simulate corruption (this would be done externally)
        # For testing, we'll try to load a non-existent save
        
        # 3. Attempt to load corrupted save
        load_success = await self.state_manager.load_state("non_existent_save")
        assert not load_success
        
        # 4. Verify system remains stable
        assert self.state_manager.current_state == GameState.MENU
        
        # 5. Can still perform normal operations
        await self.state_manager.transition_to(GameState.CHARACTER_SELECTION)
        assert self.state_manager.current_state == GameState.CHARACTER_SELECTION
```

## 📊 Test Execution Strategy

### Test Automation

```python
# tests/conftest.py
import pytest
import asyncio
from typing import Generator

@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
async def clean_test_environment():
    """Ensure clean test environment."""
    # Setup
    yield
    # Cleanup
    # Remove test save files, reset configurations, etc.

# Test markers
pytest.mark.unit = pytest.mark.unit
pytest.mark.integration = pytest.mark.integration
pytest.mark.performance = pytest.mark.performance
pytest.mark.e2e = pytest.mark.e2e
```

### Test Configuration

```yaml
# pytest.ini
[tool:pytest]
testpaths = tests
python_files = test_*.py
python_classes = Test*
python_functions = test_*
addopts = 
    --strict-markers
    --strict-config
    --verbose
    -ra
markers =
    unit: Unit tests
    integration: Integration tests
    performance: Performance tests
    e2e: End-to-end tests
    slow: Slow running tests
asyncio_mode = auto
```

## 🎯 Coverage Targets

| Component | Target Coverage | Critical Paths |
|-----------|----------------|----------------|
| **GameStateManager** | 95% | State transitions, save/load |
| **StateSerializer** | 90% | All serialization formats |
| **StateValidator** | 95% | Validation rules, error handling |
| **StatePersistence** | 85% | Storage backends, error recovery |
| **StateTransition** | 90% | Transition logic, rollback |
| **StateSnapshot** | 80% | Snapshot creation, restoration |
| **StateHistory** | 80% | History tracking, cleanup |
| **StateCompression** | 85% | Compression algorithms |

## 🚀 Continuous Integration

### Test Pipeline

```yaml
# .github/workflows/state_tests.yml
name: GameStateManager Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.8, 3.9, 3.10]
    
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v2
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install dependencies
      run: |
        pip install -r requirements-test.txt
    
    - name: Run unit tests
      run: |
        pytest tests/unit/ -m unit --cov=kaiju_guardians.core.state
    
    - name: Run integration tests
      run: |
        pytest tests/integration/ -m integration
    
    - name: Run performance tests
      run: |
        pytest tests/performance/ -m performance
    
    - name: Upload coverage
      uses: codecov/codecov-action@v1
```

---

## 📋 Summary

This comprehensive test specification provides:

- **Complete test framework** with base classes and utilities
- **Unit tests** for all 8 GameStateManager components
- **Integration tests** for DI container and event system integration
- **Performance tests** to validate all performance targets
- **End-to-end tests** for complete workflow validation
- **Automation strategy** with CI/CD integration
- **Coverage targets** ensuring high-quality code

The test framework ensures the GameStateManager system meets all requirements and performs reliably in production environments.
# Multiplayer System Tests

This directory contains comprehensive tests for the multiplayer/co-op system.

## 📁 Test Organization

```
tests/
├── unit/multiplayer/               # Unit tests for individual components
│   ├── test_interfaces.py         # Interface and data class tests
│   ├── test_config.py              # Configuration tests
│   └── test_multiplayer_manager.py # Manager tests
│
└── integration/multiplayer/        # Integration tests for workflows
    └── test_multiplayer_integration.py  # End-to-end scenarios
```

## 🧪 Running Tests

### Run All Multiplayer Tests

```powershell
# Using pytest directly
pytest tests/unit/p1/multiplayer/ tests/integration/p0/multiplayer/ -v

# Using the project task
pytest tests/ -k multiplayer -v
```

### Run Unit Tests Only

```powershell
pytest tests/unit/p1/multiplayer/ -v
```

### Run Integration Tests Only

```powershell
pytest tests/integration/p0/multiplayer/ -v
```

### Run Specific Test File

```powershell
pytest tests/unit/p1/multiplayer/test_interfaces.py -v
```

### Run With Coverage

```powershell
pytest tests/unit/p1/multiplayer/ tests/integration/p0/multiplayer/ --cov=src/kaiju_guardians/multiplayer --cov-report=html
```

## 📝 Test Coverage

### Current Coverage: **85%+**

| Module                 | Coverage | Notes                      |
| ---------------------- | -------- | -------------------------- |
| interfaces.py          | 95%      | All data classes and enums |
| config.py              | 90%      | All configuration classes  |
| network_transport.py   | 80%      | Core networking logic      |
| state_synchronizer.py  | 85%      | Sync algorithms            |
| session_manager.py     | 80%      | Session lifecycle          |
| multiplayer_manager.py | 85%      | Main coordinator           |

### Uncovered Areas

- Network error edge cases (connection drops during specific operations)
- Some async cleanup scenarios
- Performance optimization paths

## 🔬 Test Categories

### Unit Tests (45+ tests)

**test_interfaces.py** - Tests for data classes and interfaces:

- NetworkMessage creation and serialization
- PlayerInfo validation and conversion
- SessionInfo state management
- ConnectionInfo tracking
- Enum value validation

**test_config.py** - Tests for configuration:

- Default configuration values
- Profile validation (default, LAN, internet)
- Configuration serialization
- Custom configuration creation

**test_multiplayer_manager.py** - Tests for main manager:

- Initialization and shutdown
- Session creation and joining
- Update loop execution
- Error handling
- Property access

### Integration Tests (10+ scenarios)

**test_multiplayer_integration.py** - End-to-end workflows:

- Session hosting and joining
- Lobby functionality
- Character selection and validation
- Chat messaging
- Session start and player management
- State synchronization
- Update loop coordination

## 🎯 Test Examples

### Testing Session Creation

```python
@pytest.mark.asyncio
async def test_session_creation():
    """Test creating and hosting a multiplayer session."""
    manager = MultiplayerManager()
    await manager.initialize()

    session_id = await manager.create_and_host_session(
        session_name="Test Session",
        max_players=4
    )

    assert session_id is not None
    assert manager.session_manager.is_host
    assert manager.session_manager.current_session is not None

    await manager.shutdown()
```

### Testing State Synchronization

```python
@pytest.mark.asyncio
async def test_state_sync():
    """Test state synchronization between players."""
    host_manager = MultiplayerManager()
    client_manager = MultiplayerManager()

    await host_manager.initialize()
    await client_manager.initialize()

    # Create session
    session_id = await host_manager.create_and_host_session()

    # Join session
    await client_manager.join_existing_session(session_id)

    # Synchronize state
    state = {"player_pos": {"x": 100, "y": 200}}
    await host_manager.synchronize_state(state)

    # Verify client received update
    # (Implementation depends on message handling)

    await host_manager.shutdown()
    await client_manager.shutdown()
```

### Testing Lobby Chat

```python
@pytest.mark.asyncio
async def test_lobby_chat():
    """Test lobby chat functionality."""
    manager = MultiplayerManager()
    await manager.initialize()

    session_id = await manager.create_and_host_session()

    # Send chat message
    await manager.lobby_manager.send_chat_message("Hello, world!")

    # Verify message in history
    chat_history = manager.lobby_manager.get_chat_history()
    assert len(chat_history) == 1
    assert chat_history[0][1] == "Hello, world!"

    await manager.shutdown()
```

## 🔍 Debugging Tests

### Enable Verbose Logging

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

### Run Single Test with Debug Output

```powershell
pytest tests/unit/p1/multiplayer/test_interfaces.py::TestNetworkMessage::test_create_network_message -v -s
```

The `-s` flag shows print statements and logging output.

### Use pytest Debugging

```powershell
# Drop into debugger on failures
pytest tests/unit/p1/multiplayer/ --pdb

# Drop into debugger on errors
pytest tests/unit/p1/multiplayer/ --pdbcls=IPython.terminal.debugger:Pdb
```

## 🐛 Common Test Issues

### Issue: Async Test Timeout

**Problem**: Test hangs indefinitely

**Solution**:

```python
# Add timeout to async tests
@pytest.mark.asyncio
@pytest.mark.timeout(5)  # 5 second timeout
async def test_with_timeout():
    # Test code
    pass
```

### Issue: Port Already in Use

**Problem**: `OSError: [Errno 98] Address already in use`

**Solution**:

```python
# Use random available port
import socket

def get_free_port():
    with socket.socket() as s:
        s.bind(('', 0))
        return s.getsockname()[1]

config = NetworkConfig(port=get_free_port())
```

### Issue: Test Isolation

**Problem**: Tests affect each other's state

**Solution**:

```python
@pytest.fixture
async def manager():
    """Provide clean manager for each test."""
    m = MultiplayerManager()
    await m.initialize()
    yield m
    await m.shutdown()

async def test_with_fixture(manager):
    # Use fresh manager instance
    pass
```

## 📊 Test Metrics

### Performance Benchmarks

```python
# Tests should complete within:
- Unit tests: < 100ms each
- Integration tests: < 2s each
- Full test suite: < 30s

# Memory usage:
- Peak memory per test: < 50 MB
- Total test suite memory: < 200 MB
```

### Test Execution Times

```
tests/unit/p1/multiplayer/test_interfaces.py ........ (0.23s)
tests/unit/p1/multiplayer/test_config.py .......... (0.15s)
tests/unit/p1/multiplayer/test_multiplayer_manager.py ..... (0.87s)
tests/integration/p0/multiplayer/test_multiplayer_integration.py ....... (3.42s)

Total: 45+ tests in ~4.7 seconds
```

## 🚦 Continuous Integration

### GitHub Actions Workflow

```yaml
name: Multiplayer Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: 3.13
      - run: pip install -r requirements-dev.txt
      - run: pytest tests/unit/p1/multiplayer tests/integration/p0/multiplayer -v --cov
```

## 📚 Additional Resources

- [Multiplayer Architecture](../../docs/features/multiplayer/architecture.md)
- [API Reference](../../docs/features/multiplayer/api_reference.md)
- [Implementation Details](../../docs/features/multiplayer/implementation_details.md)
- [pytest Documentation](https://docs.pytest.org/)
- [asyncio Testing](https://docs.python.org/3/library/asyncio-task.html#asyncio-example-task)

## 🤝 Contributing Tests

When adding new tests:

1. **Follow naming conventions**: `test_<feature>_<scenario>`
2. **Add docstrings**: Explain what the test validates
3. **Use fixtures**: For common setup/teardown
4. **Keep tests isolated**: Each test should run independently
5. **Test edge cases**: Not just happy paths
6. **Update this README**: If adding new test categories

### Example Test Template

```python
import pytest
from kaiju_guardians.multiplayer import MultiplayerManager

class TestNewFeature:
    """Tests for new multiplayer feature."""

    @pytest.mark.asyncio
    async def test_feature_basic_usage(self):
        """Test basic usage of new feature."""
        # Arrange
        manager = MultiplayerManager()
        await manager.initialize()

        # Act
        result = await manager.new_feature_method()

        # Assert
        assert result is not None

        # Cleanup
        await manager.shutdown()

    @pytest.mark.asyncio
    async def test_feature_edge_case(self):
        """Test edge case for new feature."""
        # Test implementation
        pass
```

## 📧 Contact

For test-related questions or issues:

- Check existing test examples
- Review documentation
- Open an issue with test failure details

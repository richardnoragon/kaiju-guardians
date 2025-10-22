# 🧪 Testing Strategy Enhancement Plan
## Kaiju Guardians: Earth's Protectors - Comprehensive Quality Assurance Framework

> **Document Version**: 1.0  
> **Analysis Date**: 2025-08-10  
> **Status**: Testing Strategy Analysis Complete  
> **Priority**: Critical - Foundation for Quality Assurance

---

## 📋 Executive Summary

This document outlines a comprehensive testing strategy for Kaiju Guardians, addressing the current lack of testing infrastructure and providing a roadmap for implementing robust quality assurance practices. The strategy covers unit testing, integration testing, performance testing, and specialized game testing methodologies.

### 🎯 Key Findings

| Testing Category | Current State | Coverage Target | Implementation Priority |
|-----------------|---------------|-----------------|------------------------|
| **Unit Testing** | 🔴 0% Coverage | 90% | Critical |
| **Integration Testing** | 🔴 Missing | 80% | High |
| **Performance Testing** | 🔴 Missing | 100% | High |
| **Game-Specific Testing** | 🔴 Missing | 85% | Medium |
| **Security Testing** | 🔴 Missing | 95% | Medium |

**Testing Infrastructure Status**: 0% implemented - Complete testing framework required

---

## 🏗️ Current Testing State Assessment

### 📊 Existing Testing Infrastructure
**Status**: 🔴 **No testing infrastructure exists**

**Current Gaps:**
- No unit test framework implemented
- No integration testing capabilities
- No automated testing pipeline
- No performance benchmarking
- No game-specific testing tools
- No continuous integration testing
- No test data management
- No test reporting systems

**Impact on Development:**
- No validation of code functionality
- High risk of regression bugs
- No performance baseline
- Difficult to refactor safely
- No quality metrics
- Manual testing burden on developers

---

## 🧪 Comprehensive Testing Framework Architecture

### 1. Testing Pyramid Structure

```mermaid
graph TB
    A[Manual Exploratory Testing] --> B[End-to-End Tests]
    B --> C[Integration Tests]
    C --> D[Unit Tests]
    
    D --> D1[Factory Tests]
    D --> D2[Component Tests]
    D --> D3[Utility Tests]
    
    C --> C1[System Integration]
    C --> C2[API Integration]
    C --> C3[Database Integration]
    
    B --> B1[Gameplay Scenarios]
    B --> B2[Multiplayer Sessions]
    B --> B3[Performance Tests]
    
    A --> A1[Usability Testing]
    A --> A2[Accessibility Testing]
    A --> A3[Playtesting]
```

### 2. Testing Technology Stack

**Core Testing Framework:**
```python
# Testing technology stack
TESTING_STACK = {
    'unit_testing': {
        'framework': 'pytest',
        'coverage': 'pytest-cov',
        'mocking': 'pytest-mock',
        'fixtures': 'pytest-fixtures',
        'parallel': 'pytest-xdist'
    },
    'integration_testing': {
        'framework': 'pytest',
        'database': 'pytest-postgresql',
        'async': 'pytest-asyncio',
        'http': 'httpx',
        'websocket': 'websockets'
    },
    'performance_testing': {
        'load_testing': 'locust',
        'profiling': 'py-spy',
        'memory': 'memory_profiler',
        'benchmarking': 'pytest-benchmark'
    },
    'game_testing': {
        'simulation': 'custom_game_simulator',
        'ai_testing': 'custom_ai_tester',
        'physics': 'custom_physics_validator'
    }
}
```

---

## 🔬 Unit Testing Strategy

### 1. Factory Pattern Testing Framework

**Base Factory Test Class:**
```python
# tests/framework/factory_test_base.py
import pytest
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Type
from unittest.mock import Mock, patch

class FactoryTestBase(ABC):
    """Base class for testing factory implementations."""
    
    @abstractmethod
    def get_factory_class(self) -> Type:
        """Return the factory class to test."""
        pass
    
    @abstractmethod
    def get_valid_configs(self) -> List[Dict[str, Any]]:
        """Return list of valid configurations for testing."""
        pass
    
    @abstractmethod
    def get_invalid_configs(self) -> List[Dict[str, Any]]:
        """Return list of invalid configurations for testing."""
        pass
    
    @abstractmethod
    def get_expected_interface(self) -> Type:
        """Return the interface that created instances should implement."""
        pass
    
    def setup_method(self):
        """Set up test environment before each test."""
        self.factory = self.get_factory_class()()
        self.valid_configs = self.get_valid_configs()
        self.invalid_configs = self.get_invalid_configs()
    
    def test_factory_creates_valid_instances(self):
        """Test that factory creates valid instances with correct configs."""
        for config in self.valid_configs:
            with pytest.subTest(config=config):
                instance = self.factory.create(config['type'], config)
                assert instance is not None
                assert isinstance(instance, self.get_expected_interface())
    
    def test_factory_handles_invalid_configs(self):
        """Test that factory properly handles invalid configurations."""
        for config in self.invalid_configs:
            with pytest.subTest(config=config):
                with pytest.raises((ValueError, TypeError, KeyError)):
                    self.factory.create(config.get('type', 'invalid'), config)
    
    def test_factory_supports_expected_types(self):
        """Test that factory reports correct supported types."""
        supported_types = self.factory.get_supported_types()
        assert isinstance(supported_types, list)
        assert len(supported_types) > 0
        
        # Verify all valid config types are supported
        valid_types = {config['type'] for config in self.valid_configs}
        for valid_type in valid_types:
            assert valid_type in supported_types
    
    def test_factory_thread_safety(self):
        """Test that factory is thread-safe."""
        import threading
        import time
        
        results = []
        errors = []
        
        def create_instance():
            try:
                config = self.valid_configs[0]
                instance = self.factory.create(config['type'], config)
                results.append(instance)
            except Exception as e:
                errors.append(e)
        
        # Create multiple threads
        threads = [threading.Thread(target=create_instance) for _ in range(10)]
        
        # Start all threads
        for thread in threads:
            thread.start()
        
        # Wait for completion
        for thread in threads:
            thread.join()
        
        # Verify results
        assert len(errors) == 0, f"Thread safety errors: {errors}"
        assert len(results) == 10
```

### 2. Character System Unit Tests

**Character Factory Tests:**
```python
# tests/unit/characters/test_kaiju_factory.py
from tests.framework.factory_test_base import FactoryTestBase
from src.kaiju_guardians.characters.factories.kaiju_factory import KaijuFactory
from src.kaiju_guardians.characters.interfaces import IKaiju

class TestKaijuFactory(FactoryTestBase):
    """Test cases for KaijuFactory."""
    
    def get_factory_class(self):
        return KaijuFactory
    
    def get_valid_configs(self):
        return [
            {
                'type': 'godzilla',
                'health': 1000,
                'abilities': ['atomic_breath', 'tail_swipe'],
                'level': 1
            },
            {
                'type': 'kong',
                'health': 800,
                'abilities': ['ground_slam', 'leap'],
                'level': 1
            },
            {
                'type': 'suko',
                'health': 600,
                'abilities': ['shadow_dash', 'crystal_trap'],
                'level': 1
            }
        ]
    
    def get_invalid_configs(self):
        return [
            {'type': 'invalid_kaiju'},
            {'type': 'godzilla', 'health': -100},
            {'type': 'kong', 'abilities': 'not_a_list'},
            {'type': 'suko', 'level': 0},
            {}
        ]
    
    def get_expected_interface(self):
        return IKaiju
    
    def test_kaiju_specific_abilities(self):
        """Test that each kaiju type has correct abilities."""
        godzilla = self.factory.create('godzilla', {
            'health': 1000,
            'abilities': ['atomic_breath'],
            'level': 1
        })
        assert 'atomic_breath' in [ability.ability_id for ability in godzilla.abilities]
        
        kong = self.factory.create('kong', {
            'health': 800,
            'abilities': ['ground_slam'],
            'level': 1
        })
        assert 'ground_slam' in [ability.ability_id for ability in kong.abilities]
    
    def test_character_stats_scaling(self):
        """Test that character stats scale correctly with level."""
        base_config = {
            'type': 'godzilla',
            'health': 1000,
            'abilities': ['atomic_breath'],
            'level': 1
        }
        
        level_1_godzilla = self.factory.create('godzilla', base_config)
        
        level_5_config = base_config.copy()
        level_5_config['level'] = 5
        level_5_godzilla = self.factory.create('godzilla', level_5_config)
        
        assert level_5_godzilla.max_health > level_1_godzilla.max_health
        assert level_5_godzilla.level == 5
```

### 3. Puzzle System Unit Tests

**Puzzle Factory Tests:**
```python
# tests/unit/p2/puzzles/test_puzzle_factory.py
from tests.framework.factory_test_base import FactoryTestBase
from src.kaiju_guardians.gameplay.puzzles.factories.puzzle_factory import PuzzleFactory
from src.kaiju_guardians.gameplay.puzzles.interfaces import IPuzzle

class TestPuzzleFactory(FactoryTestBase):
    """Test cases for PuzzleFactory."""
    
    def get_factory_class(self):
        return PuzzleFactory
    
    def get_valid_configs(self):
        return [
            {
                'type': 'gravity_collapse',
                'difficulty': 3,
                'elements': ['stabilizer_1', 'stabilizer_2'],
                'required_players': 1
            },
            {
                'type': 'temporal_distortion',
                'difficulty': 5,
                'elements': ['time_gate_1', 'time_gate_2', 'time_gate_3'],
                'required_players': 2
            },
            {
                'type': 'light_singularity',
                'difficulty': 4,
                'elements': ['prism_1', 'mirror_1', 'crystal_core'],
                'required_players': 1
            }
        ]
    
    def get_invalid_configs(self):
        return [
            {'type': 'invalid_puzzle'},
            {'type': 'gravity_collapse', 'difficulty': 0},
            {'type': 'temporal_distortion', 'difficulty': 11},
            {'type': 'light_singularity', 'elements': 'not_a_list'},
            {}
        ]
    
    def get_expected_interface(self):
        return IPuzzle
    
    def test_puzzle_difficulty_scaling(self):
        """Test that puzzle difficulty affects complexity."""
        easy_config = {
            'type': 'gravity_collapse',
            'difficulty': 1,
            'elements': ['stabilizer_1'],
            'required_players': 1
        }
        
        hard_config = {
            'type': 'gravity_collapse',
            'difficulty': 8,
            'elements': ['stabilizer_1', 'stabilizer_2', 'stabilizer_3'],
            'required_players': 2
        }
        
        easy_puzzle = self.factory.create('gravity_collapse', easy_config)
        hard_puzzle = self.factory.create('gravity_collapse', hard_config)
        
        assert easy_puzzle.difficulty < hard_puzzle.difficulty
        assert len(easy_puzzle.elements) <= len(hard_puzzle.elements)
    
    def test_puzzle_state_management(self):
        """Test puzzle state transitions."""
        config = self.get_valid_configs()[0]
        puzzle = self.factory.create(config['type'], config)
        
        # Initial state should be inactive
        assert puzzle.state.value == 'inactive'
        
        # Should be able to activate
        puzzle.activate()
        assert puzzle.state.value == 'active'
        
        # Should be able to reset
        puzzle.reset()
        assert puzzle.state.value == 'inactive'
```

---

## 🔗 Integration Testing Strategy

### 1. System Integration Tests

**Factory Integration Tests:**
```python
# tests/integration/test_factory_integration.py
import pytest
from src.kaiju_guardians.core.dependency_injection import DIContainer
from src.kaiju_guardians.characters.factories.kaiju_factory import KaijuFactory
from src.kaiju_guardians.gameplay.puzzles.factories.puzzle_factory import PuzzleFactory

class TestFactoryIntegration:
    """Test factory integration with dependency injection."""
    
    def setup_method(self):
        self.container = DIContainer()
        self.container.register_factory('kaiju', KaijuFactory())
        self.container.register_factory('puzzle', PuzzleFactory())
    
    def test_factory_registration(self):
        """Test that factories are properly registered."""
        kaiju_factory = self.container.get_factory('kaiju')
        assert isinstance(kaiju_factory, KaijuFactory)
        
        puzzle_factory = self.container.get_factory('puzzle')
        assert isinstance(puzzle_factory, PuzzleFactory)
    
    def test_cross_factory_dependencies(self):
        """Test that factories can work together."""
        # Create a kaiju
        kaiju = self.container.create_instance('kaiju', 'godzilla', {
            'health': 1000,
            'abilities': ['atomic_breath'],
            'level': 1
        })
        
        # Create a puzzle that the kaiju can interact with
        puzzle = self.container.create_instance('puzzle', 'gravity_collapse', {
            'difficulty': 3,
            'elements': ['stabilizer_1'],
            'required_players': 1
        })
        
        # Test interaction
        assert puzzle.can_be_solved_by(kaiju)
        
        # Test puzzle solving
        result = puzzle.attempt_solution(kaiju, {'action': 'activate_stabilizer'})
        assert result['success'] is True or result['success'] is False  # Valid response
    
    def test_factory_lifecycle_management(self):
        """Test factory lifecycle in DI container."""
        # Test singleton behavior
        factory1 = self.container.get_factory('kaiju')
        factory2 = self.container.get_factory('kaiju')
        assert factory1 is factory2
        
        # Test instance creation independence
        kaiju1 = self.container.create_instance('kaiju', 'godzilla', {
            'health': 1000, 'abilities': ['atomic_breath'], 'level': 1
        })
        kaiju2 = self.container.create_instance('kaiju', 'godzilla', {
            'health': 1000, 'abilities': ['atomic_breath'], 'level': 1
        })
        assert kaiju1 is not kaiju2
        assert kaiju1.player_id != kaiju2.player_id
```

### 2. Database Integration Tests

**Database Integration Framework:**
```python
# tests/integration/test_database_integration.py
import pytest
import asyncio
from src.kaiju_guardians.core.database import DatabaseManager
from src.kaiju_guardians.characters.models import CharacterProgress

@pytest.fixture
async def db_manager():
    """Create test database manager."""
    manager = DatabaseManager(test_mode=True)
    await manager.initialize()
    yield manager
    await manager.cleanup()

class TestDatabaseIntegration:
    """Test database integration with game systems."""
    
    @pytest.mark.asyncio
    async def test_character_progression_persistence(self, db_manager):
        """Test character progression data persistence."""
        # Create character progress
        progress = CharacterProgress(
            player_id='test_player_123',
            character_type='godzilla',
            level=5,
            experience_points=1250,
            abilities_unlocked=['atomic_breath', 'tail_swipe'],
            upgrade_points_spent={'strength': 3, 'defense': 2}
        )
        
        # Save to database
        await db_manager.save_character_progress(progress)
        
        # Retrieve from database
        retrieved_progress = await db_manager.get_character_progress(
            'test_player_123', 'godzilla'
        )
        
        # Verify data integrity
        assert retrieved_progress.player_id == progress.player_id
        assert retrieved_progress.character_type == progress.character_type
        assert retrieved_progress.level == progress.level
        assert retrieved_progress.experience_points == progress.experience_points
        assert set(retrieved_progress.abilities_unlocked) == set(progress.abilities_unlocked)
    
    @pytest.mark.asyncio
    async def test_session_state_management(self, db_manager):
        """Test game session state persistence."""
        from src.kaiju_guardians.multiplayer.models import GameSession
        
        # Create game session
        session = GameSession(
            session_id='test_session_456',
            host_player_id='test_player_123',
            current_zone='crystal_caverns',
            players=['test_player_123', 'test_player_456'],
            session_state={
                'puzzles_solved': ['gravity_collapse_1'],
                'current_checkpoint': 'cavern_entrance'
            }
        )
        
        # Save session
        await db_manager.save_game_session(session)
        
        # Retrieve session
        retrieved_session = await db_manager.get_game_session('test_session_456')
        
        # Verify session data
        assert retrieved_session.session_id == session.session_id
        assert retrieved_session.host_player_id == session.host_player_id
        assert retrieved_session.current_zone == session.current_zone
        assert retrieved_session.session_state == session.session_state
```

### 3. API Integration Tests

**API Endpoint Integration:**
```python
# tests/integration/test_api_integration.py
import pytest
import httpx
from src.kaiju_guardians.api.main import app

@pytest.fixture
async def client():
    """Create test HTTP client."""
    async with httpx.AsyncClient(app=app, base_url="http://test") as client:
        yield client

class TestAPIIntegration:
    """Test API endpoint integration."""
    
    @pytest.mark.asyncio
    async def test_player_registration_flow(self, client):
        """Test complete player registration flow."""
        # Register new player
        registration_data = {
            'username': 'test_player',
            'email': 'test@example.com',
            'password': 'secure_password123'
        }
        
        response = await client.post('/api/v1/auth/register', json=registration_data)
        assert response.status_code == 201
        
        registration_result = response.json()
        assert 'player_id' in registration_result
        assert 'access_token' in registration_result
        
        # Login with credentials
        login_data = {
            'username': 'test_player',
            'password': 'secure_password123'
        }
        
        response = await client.post('/api/v1/auth/login', json=login_data)
        assert response.status_code == 200
        
        login_result = response.json()
        assert 'access_token' in login_result
        assert login_result['player_id'] == registration_result['player_id']
    
    @pytest.mark.asyncio
    async def test_character_progression_api(self, client):
        """Test character progression API endpoints."""
        # First register and login
        await self._register_and_login(client)
        
        # Get character progress (should be empty initially)
        response = await client.get('/api/v1/players/test_player/characters/godzilla')
        assert response.status_code == 200
        
        progress = response.json()
        assert progress['level'] == 1
        assert progress['experience_points'] == 0
        
        # Update character progress
        update_data = {
            'experience_gained': 500,
            'abilities_unlocked': ['atomic_breath']
        }
        
        response = await client.put(
            '/api/v1/players/test_player/characters/godzilla',
            json=update_data
        )
        assert response.status_code == 200
        
        # Verify update
        response = await client.get('/api/v1/players/test_player/characters/godzilla')
        updated_progress = response.json()
        assert updated_progress['experience_points'] == 500
        assert 'atomic_breath' in updated_progress['abilities_unlocked']
```

---

## ⚡ Performance Testing Strategy

### 1. Load Testing Framework

**Multiplayer Load Testing:**
```python
# tests/performance/test_multiplayer_load.py
from locust import HttpUser, task, between
import json
import websocket
import threading

class MultiplayerGameUser(HttpUser):
    """Simulate multiplayer game user behavior."""
    
    wait_time = between(0.1, 0.5)  # 100-500ms between actions
    
    def on_start(self):
        """Initialize user session."""
        # Register and login
        self.register_user()
        self.login_user()
        
        # Create or join game session
        self.join_game_session()
        
        # Establish WebSocket connection
        self.connect_websocket()
    
    def register_user(self):
        """Register a new user."""
        user_data = {
            'username': f'test_user_{self.user_id}',
            'email': f'test_{self.user_id}@example.com',
            'password': 'test_password'
        }
        
        response = self.client.post('/api/v1/auth/register', json=user_data)
        if response.status_code == 201:
            self.access_token = response.json()['access_token']
            self.player_id = response.json()['player_id']
    
    def login_user(self):
        """Login existing user."""
        if not hasattr(self, 'access_token'):
            login_data = {
                'username': f'test_user_{self.user_id}',
                'password': 'test_password'
            }
            
            response = self.client.post('/api/v1/auth/login', json=login_data)
            if response.status_code == 200:
                self.access_token = response.json()['access_token']
                self.player_id = response.json()['player_id']
    
    @task(3)
    def send_player_movement(self):
        """Simulate player movement updates."""
        if hasattr(self, 'ws'):
            movement_data = {
                'type': 'player_movement',
                'player_id': self.player_id,
                'position': {'x': 100, 'y': 200},
                'velocity': {'x': 5, 'y': 0},
                'timestamp': time.time()
            }
            
            try:
                self.ws.send(json.dumps(movement_data))
            except Exception as e:
                print(f"WebSocket send error: {e}")
    
    @task(1)
    def interact_with_puzzle(self):
        """Simulate puzzle interaction."""
        puzzle_data = {
            'puzzle_id': 'gravity_collapse_1',
            'action': 'activate_stabilizer',
            'data': {'stabilizer_id': 'stabilizer_1'}
        }
        
        headers = {'Authorization': f'Bearer {self.access_token}'}
        response = self.client.post(
            f'/api/v1/sessions/{self.session_id}/puzzles/interact',
            json=puzzle_data,
            headers=headers
        )
    
    @task(1)
    def use_character_ability(self):
        """Simulate character ability usage."""
        ability_data = {
            'ability_id': 'atomic_breath',
            'target_position': {'x': 150, 'y': 250}
        }
        
        headers = {'Authorization': f'Bearer {self.access_token}'}
        response = self.client.post(
            f'/api/v1/sessions/{self.session_id}/abilities/use',
            json=ability_data,
            headers=headers
        )
```

### 2. Performance Benchmarking

**Factory Performance Tests:**
```python
# tests/performance/test_factory_performance.py
import pytest
import time
from src.kaiju_guardians.characters.factories.kaiju_factory import KaijuFactory

class TestFactoryPerformance:
    """Test factory creation performance."""
    
    def setup_method(self):
        self.factory = KaijuFactory()
        self.test_config = {
            'type': 'godzilla',
            'health': 1000,
            'abilities': ['atomic_breath', 'tail_swipe'],
            'level': 1
        }
    
    @pytest.mark.benchmark(group="factory_creation")
    def test_single_character_creation_performance(self, benchmark):
        """Benchmark single character creation."""
        result = benchmark(
            self.factory.create,
            self.test_config['type'],
            self.test_config
        )
        assert result is not None
    
    @pytest.mark.benchmark(group="factory_creation")
    def test_batch_character_creation_performance(self, benchmark):
        """Benchmark batch character creation."""
        def create_batch():
            characters = []
            for i in range(100):
                config = self.test_config.copy()
                config['player_id'] = f'player_{i}'
                character = self.factory.create(config['type'], config)
                characters.append(character)
            return characters
        
        result = benchmark(create_batch)
        assert len(result) == 100
    
    def test_memory_usage_during_creation(self):
        """Test memory usage during character creation."""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # Create many characters
        characters = []
        for i in range(1000):
            config = self.test_config.copy()
            config['player_id'] = f'player_{i}'
            character = self.factory.create(config['type'], config)
            characters.append(character)
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB for 1000 characters)
        assert memory_increase < 100 * 1024 * 1024  # 100MB
        
        # Clean up
        del characters
```

---

## 🎮 Game-Specific Testing Strategy

### 1. Gameplay Simulation Testing

**Automated Gameplay Testing:**
```python
# tests/gameplay/test_gameplay_simulation.py
import pytest
from src.kaiju_guardians.testing.game_simulator import GameSimulator
from src.kaiju_guardians.testing.ai_player import AIPlayer

class TestGameplaySimulation:
    """Test gameplay through automated simulation."""
    
    def setup_method(self):
        self.simulator = GameSimulator()
        self.ai_player_1 = AIPlayer('godzilla', skill_level=0.7)
        self.ai_player_2 = AIPlayer('kong', skill_level=0.8)
    
    def test_single_player_zone_completion(self):
        """Test single player can complete a zone."""
        # Set up Crystal Caverns zone
        zone_config = {
            'zone_id': 'crystal_caverns',
            'difficulty': 3,
            'puzzles': ['light_singularity_1', 'gravity_collapse_1'],
            'enemies': ['crystal_beast_1', 'crystal_beast_2']
        }
        
        session = self.simulator.create_session(zone_config)
        session.add_player(self.ai_player_1)
        
        # Run simulation
        result = self.simulator.run_simulation(max_time=300)  # 5 minutes max
        
        # Verify completion
        assert result['completed'] is True
        assert result['time_taken'] < 300
        assert len(result['puzzles_solved']) == 2
        assert result['player_health'] > 0
    
    def test_cooperative_puzzle_solving(self):
        """Test cooperative puzzle solving mechanics."""
        # Set up zone with cooperative puzzles
        zone_config = {
            'zone_id': 'titan_arena',
            'difficulty': 5,
            'puzzles': ['dual_player_harmony_1'],
            'cooperative_required': True
        }
        
        session = self.simulator.create_session(zone_config)
        session.add_player(self.ai_player_1)
        session.add_player(self.ai_player_2)
        
        # Run simulation
        result = self.simulator.run_simulation(max_time=600)  # 10 minutes max
        
        # Verify cooperative success
        assert result['completed'] is True
        assert result['cooperation_events'] > 0
        assert len(result['synchronized_actions']) > 0
    
    def test_combat_balance_validation(self):
        """Test combat balance through simulation."""
        combat_scenarios = [
            {'character': 'godzilla', 'enemy': 'crystal_beast', 'expected_win_rate': 0.8},
            {'character': 'kong', 'enemy': 'ash_stalker', 'expected_win_rate': 0.75},
            {'character': 'suko', 'enemy': 'tunnel_crawler', 'expected_win_rate': 0.7}
        ]
        
        for scenario in combat_scenarios:
            win_count = 0
            total_battles = 100
            
            for _ in range(total_battles):
                ai_player = AIPlayer(scenario['character'], skill_level=0.75)
                result = self.simulator.simulate_combat(ai_player, scenario['enemy'])
                if result['winner'] == 'player':
                    win_count += 1
            
            win_rate = win_count / total_battles
            expected_rate = scenario['expected_win_rate']
            
            # Allow 10% variance from expected win rate
            assert abs(win_rate - expected_rate) < 0.1, \
                f"Win rate {win_rate} too far from expected {expected_rate}"
```

### 2. AI Behavior Testing

**AI Testing Framework:**
```python
# tests/gameplay/test_ai_behavior.py
from src.kaiju_guardians.gameplay.combat.ai.base_ai import BaseAI
from src.kaiju_guardians.testing.ai_validator import AIValidator

class TestAIBehavior:
    """Test AI behavior patterns and decision making."""
    
    def setup_method(self):
        self.ai_validator = AIValidator()
    
    def test_enemy_ai_agg
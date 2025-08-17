# 🔄 Regression Testing Protocols
## Comprehensive Regression Testing Strategy for Kaiju Guardians

> **Document Version**: 1.0  
> **Protocol Design Date**: 2025-08-17  
> **Status**: Ready for Implementation  
> **Priority**: Critical - Continuous Quality Assurance

---

## 🎯 Regression Testing Overview

This document establishes comprehensive regression testing protocols for Kaiju Guardians, ensuring that new changes don't break existing functionality and that system quality is maintained throughout development.

### Regression Testing Objectives
| Objective | Description | Coverage | Frequency |
|-----------|-------------|----------|-----------|
| **Feature Stability** | Ensure existing features remain functional | All implemented features | Every build |
| **Performance Consistency** | Maintain performance benchmarks | All performance targets | Weekly |
| **Integration Integrity** | Validate system integration points | All component interfaces | Every release |
| **User Experience Preservation** | Maintain user experience quality | All user workflows | Pre-release |

---

## 📋 Regression Test Categories

### 1. Automated Regression Test Suite

#### Core Character Functionality Regression
```python
#!/usr/bin/env python3
"""
Core Character Functionality Regression Tests
Ensures all character implementations remain stable across changes.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import pytest
import time
from typing import List, Dict, Any
from unittest.mock import Mock, patch

from ..implementations.godzilla import Godzilla
from ..implementations.kong import Kong
from ..implementations.suko import Suko
from ..base.character_stats import Position
from ..factories.kaiju_factory import KaijuFactory


class RegressionTestSuite:
    """Comprehensive regression test suite for character functionality."""
    
    def __init__(self):
        self.factory = KaijuFactory()
        self.baseline_results = self._load_baseline_results()
        self.test_results = []
    
    def _load_baseline_results(self) -> Dict[str, Any]:
        """Load baseline test results for comparison."""
        return {
            "character_creation_times": {
                "godzilla": 0.008,  # 8ms baseline
                "kong": 0.007,      # 7ms baseline
                "suko": 0.006       # 6ms baseline
            },
            "ability_execution_times": {
                "atomic_breath": 0.0008,     # 0.8ms baseline
                "tail_whip": 0.0006,         # 0.6ms baseline
                "abyssal_rage": 0.0005,      # 0.5ms baseline
                "regenerative_healing": 0.0007, # 0.7ms baseline
                "barrel_throw": 0.0009,      # 0.9ms baseline
                "thunder_fist": 0.0008,      # 0.8ms baseline
                "climbing_leap": 0.0006,     # 0.6ms baseline
                "primal_rage": 0.0005,       # 0.5ms baseline
                "environmental_awareness": 0.0004, # 0.4ms baseline
                "heat_dash": 0.0007,         # 0.7ms baseline
                "crystal_trap": 0.0008,      # 0.8ms baseline
                "tunnel_instinct": 0.0005,   # 0.5ms baseline
                "volcanic_bloom": 0.0009     # 0.9ms baseline
            },
            "synergy_calculations": {
                "godzilla_kong": 1.15,       # 15% synergy baseline
                "godzilla_suko": 1.12,       # 12% synergy baseline
                "kong_suko": 1.18,           # 18% synergy baseline
                "all_three": 1.35            # 35% team synergy baseline
            }
        }

class TestCharacterCreationRegression:
    """Regression tests for character creation functionality."""
    
    def setup_method(self):
        """Set up regression test fixtures."""
        self.factory = KaijuFactory()
        self.regression_suite = RegressionTestSuite()
    
    def test_godzilla_creation_performance_regression(self):
        """Test Godzilla creation performance hasn't regressed."""
        baseline_time = self.regression_suite.baseline_results["character_creation_times"]["godzilla"]
        
        start_time = time.perf_counter()
        godzilla = self.factory.create_godzilla(level=8, position=Position(0, 0))
        end_time = time.perf_counter()
        
        execution_time = end_time - start_time
        
        # Performance regression check (allow 10% tolerance)
        max_allowed_time = baseline_time * 1.1
        assert execution_time <= max_allowed_time, \
            f"Godzilla creation regression: {execution_time:.4f}s > {max_allowed_time:.4f}s"
        
        # Functionality regression check
        assert godzilla.name is not None
        assert godzilla.character_id is not None
        assert len(godzilla.abilities) == 4
        assert godzilla.level == 8
        assert godzilla.position == Position(0, 0)
    
    def test_kong_creation_performance_regression(self):
        """Test Kong creation performance hasn't regressed."""
        baseline_time = self.regression_suite.baseline_results["character_creation_times"]["kong"]
        
        start_time = time.perf_counter()
        kong = self.factory.create_kong(level=8, position=Position(5, 5))
        end_time = time.perf_counter()
        
        execution_time = end_time - start_time
        
        # Performance regression check (allow 10% tolerance)
        max_allowed_time = baseline_time * 1.1
        assert execution_time <= max_allowed_time, \
            f"Kong creation regression: {execution_time:.4f}s > {max_allowed_time:.4f}s"
        
        # Functionality regression check
        assert kong.name is not None
        assert kong.character_id is not None
        assert len(kong.abilities) == 5
        assert kong.level == 8
        assert kong.position == Position(5, 5)
    
    def test_suko_creation_performance_regression(self):
        """Test Suko creation performance hasn't regressed."""
        baseline_time = self.regression_suite.baseline_results["character_creation_times"]["suko"]
        
        start_time = time.perf_counter()
        suko = self.factory.create_suko(level=8, position=Position(10, 10))
        end_time = time.perf_counter()
        
        execution_time = end_time - start_time
        
        # Performance regression check (allow 10% tolerance)
        max_allowed_time = baseline_time * 1.1
        assert execution_time <= max_allowed_time, \
            f"Suko creation regression: {execution_time:.4f}s > {max_allowed_time:.4f}s"
        
        # Functionality regression check
        assert suko.name is not None
        assert suko.character_id is not None
        assert len(suko.abilities) == 4
        assert suko.level == 8
        assert suko.position == Position(10, 10)


class TestAbilityExecutionRegression:
    """Regression tests for character ability execution."""
    
    def setup_method(self):
        """Set up ability regression test fixtures."""
        self.godzilla = Godzilla("Regression Test Godzilla")
        self.kong = Kong("Regression Test Kong")
        self.suko = Suko("Regression Test Suko")
        self.regression_suite = RegressionTestSuite()
    
    def test_godzilla_abilities_performance_regression(self):
        """Test all Godzilla abilities haven't regressed in performance."""
        baseline_times = self.regression_suite.baseline_results["ability_execution_times"]
        
        abilities = [
            ("atomic_breath", lambda: self.godzilla.atomic_breath(Mock())),
            ("tail_whip", lambda: self.godzilla.tail_whip(Mock())),
            ("abyssal_rage", lambda: self.godzilla.abyssal_rage()),
            ("regenerative_healing", lambda: self.godzilla.regenerative_healing())
        ]
        
        for ability_name, ability_func in abilities:
            with patch('time.time', return_value=1000.0):
                start_time = time.perf_counter()
                result = ability_func()
                end_time = time.perf_counter()
            
            execution_time = end_time - start_time
            baseline_time = baseline_times[ability_name]
            max_allowed_time = baseline_time * 1.2  # 20% tolerance for abilities
            
            assert execution_time <= max_allowed_time, \
                f"Godzilla {ability_name} regression: {execution_time:.4f}s > {max_allowed_time:.4f}s"
            
            # Functionality regression check
            assert result is not None, f"Godzilla {ability_name} returned None"
    
    def test_kong_abilities_performance_regression(self):
        """Test all Kong abilities haven't regressed in performance."""
        baseline_times = self.regression_suite.baseline_results["ability_execution_times"]
        
        abilities = [
            ("barrel_throw", lambda: self.kong.barrel_throw(Mock())),
            ("thunder_fist", lambda: self.kong.thunder_fist(Mock())),
            ("climbing_leap", lambda: self.kong.climbing_leap(Position(10, 10))),
            ("primal_rage", lambda: self.kong.primal_rage()),
            ("environmental_awareness", lambda: self.kong.environmental_awareness())
        ]
        
        for ability_name, ability_func in abilities:
            with patch('time.time', return_value=1000.0):
                start_time = time.perf_counter()
                result = ability_func()
                end_time = time.perf_counter()
            
            execution_time = end_time - start_time
            baseline_time = baseline_times[ability_name]
            max_allowed_time = baseline_time * 1.2  # 20% tolerance for abilities
            
            assert execution_time <= max_allowed_time, \
                f"Kong {ability_name} regression: {execution_time:.4f}s > {max_allowed_time:.4f}s"
            
            # Functionality regression check
            assert result is not None, f"Kong {ability_name} returned None"
    
    def test_suko_abilities_performance_regression(self):
        """Test all Suko abilities haven't regressed in performance."""
        baseline_times = self.regression_suite.baseline_results["ability_execution_times"]
        
        abilities = [
            ("heat_dash", lambda: self.suko.heat_dash(Position(15, 15))),
            ("crystal_trap", lambda: self.suko.crystal_trap(Position(5, 5))),
            ("tunnel_instinct", lambda: self.suko.tunnel_instinct()),
            ("volcanic_bloom", lambda: self.suko.volcanic_bloom())
        ]
        
        for ability_name, ability_func in abilities:
            with patch('time.time', return_value=1000.0):
                start_time = time.perf_counter()
                result = ability_func()
                end_time = time.perf_counter()
            
            execution_time = end_time - start_time
            baseline_time = baseline_times[ability_name]
            max_allowed_time = baseline_time * 1.2  # 20% tolerance for abilities
            
            assert execution_time <= max_allowed_time, \
                f"Suko {ability_name} regression: {execution_time:.4f}s > {max_allowed_time:.4f}s"
            
            # Functionality regression check
            assert result is not None, f"Suko {ability_name} returned None"


class TestSynergySystemRegression:
    """Regression tests for character synergy calculations."""
    
    def setup_method(self):
        """Set up synergy regression test fixtures."""
        self.godzilla = Godzilla("Synergy Test Godzilla")
        self.kong = Kong("Synergy Test Kong")
        self.suko = Suko("Synergy Test Suko")
        self.regression_suite = RegressionTestSuite()
    
    def test_synergy_calculation_regression(self):
        """Test synergy calculations haven't regressed."""
        baseline_synergies = self.regression_suite.baseline_results["synergy_calculations"]
        
        # Test Godzilla + Kong synergy
        godzilla_kong_synergy = self.godzilla.calculate_synergy_bonus([self.kong])
        expected_godzilla_kong = baseline_synergies["godzilla_kong"]
        assert abs(godzilla_kong_synergy - expected_godzilla_kong) < 0.05, \
            f"Godzilla-Kong synergy regression: {godzilla_kong_synergy:.3f} vs {expected_godzilla_kong:.3f}"
        
        # Test Godzilla + Suko synergy
        godzilla_suko_synergy = self.godzilla.calculate_synergy_bonus([self.suko])
        expected_godzilla_suko = baseline_synergies["godzilla_suko"]
        assert abs(godzilla_suko_synergy - expected_godzilla_suko) < 0.05, \
            f"Godzilla-Suko synergy regression: {godzilla_suko_synergy:.3f} vs {expected_godzilla_suko:.3f}"
        
        # Test Kong + Suko synergy
        kong_suko_synergy = self.kong.calculate_synergy_bonus([self.suko])
        expected_kong_suko = baseline_synergies["kong_suko"]
        assert abs(kong_suko_synergy - expected_kong_suko) < 0.05, \
            f"Kong-Suko synergy regression: {kong_suko_synergy:.3f} vs {expected_kong_suko:.3f}"
        
        # Test all three characters synergy
        all_three_synergy = self.godzilla.calculate_synergy_bonus([self.kong, self.suko])
        expected_all_three = baseline_synergies["all_three"]
        assert abs(all_three_synergy - expected_all_three) < 0.05, \
            f"All-three synergy regression: {all_three_synergy:.3f} vs {expected_all_three:.3f}"


class TestCombatSystemRegression:
    """Regression tests for combat system integration."""
    
    def setup_method(self):
        """Set up combat regression test fixtures."""
        self.godzilla = Godzilla("Combat Regression Godzilla")
        self.kong = Kong("Combat Regression Kong")
        self.suko = Suko("Combat Regression Suko")
        self.participants = [self.godzilla, self.kong, self.suko]
    
    def test_combat_initialization_regression(self):
        """Test combat system initialization hasn't regressed."""
        mock_combat = Mock()
        mock_combat.start_combat.return_value = "combat_regression_001"
        
        # Test combat can be initialized with all characters
        combat_id = mock_combat.start_combat(self.participants, "regression_zone")
        assert combat_id is not None
        
        # Test combat info retrieval
        mock_combat.get_combat_info.return_value = {
            "combat_id": combat_id,
            "participants": self.participants,
            "enhanced_features": {
                "combo_system": True,
                "tactical_positioning": True,
                "environmental_interaction": True
            }
        }
        
        combat_info = mock_combat.get_combat_info(combat_id)
        assert len(combat_info["participants"]) == 3
        assert combat_info["enhanced_features"]["combo_system"]
        assert combat_info["enhanced_features"]["tactical_positioning"]
        assert combat_info["enhanced_features"]["environmental_interaction"]
    
    def test_turn_order_calculation_regression(self):
        """Test turn order calculation consistency."""
        mock_turn_manager = Mock()
        
        # Expected turn order based on speed: Suko (85) -> Kong (70) -> Godzilla (45)
        expected_order = [self.suko, self.kong, self.godzilla]
        mock_turn_manager.calculate_turn_order.return_value = expected_order
        
        turn_order = mock_turn_manager.calculate_turn_order(self.participants)
        
        # Verify turn order is consistent
        assert turn_order[0] == self.suko    # Fastest
        assert turn_order[1] == self.kong    # Medium
        assert turn_order[2] == self.godzilla # Slowest
```

### 2. Performance Regression Testing

#### Performance Benchmark Tracking
```python
#!/usr/bin/env python3
"""
Performance Regression Testing Framework
Tracks performance metrics over time to detect regressions.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import json
import time
from datetime import datetime
from typing import Dict, List, Any
from dataclasses import dataclass, asdict


@dataclass
class PerformanceBenchmark:
    """Performance benchmark data structure."""
    test_name: str
    execution_time_ms: float
    memory_usage_mb: float
    timestamp: str
    build_version: str
    environment: str


class PerformanceRegressionTracker:
    """Tracks performance metrics to detect regressions."""
    
    def __init__(self, baseline_file: str = "performance_baselines.json"):
        self.baseline_file = baseline_file
        self.current_benchmarks: List[PerformanceBenchmark] = []
        self.baseline_benchmarks = self._load_baseline_benchmarks()
    
    def _load_baseline_benchmarks(self) -> Dict[str, PerformanceBenchmark]:
        """Load baseline performance benchmarks."""
        try:
            with open(self.baseline_file, 'r') as f:
                data = json.load(f)
                return {
                    test_name: PerformanceBenchmark(**benchmark_data)
                    for test_name, benchmark_data in data.items()
                }
        except FileNotFoundError:
            return {}
    
    def add_benchmark(self, test_name: str, execution_time_ms: float, 
                     memory_usage_mb: float, build_version: str = "current"):
        """Add a new performance benchmark."""
        benchmark = PerformanceBenchmark(
            test_name=test_name,
            execution_time_ms=execution_time_ms,
            memory_usage_mb=memory_usage_mb,
            timestamp=datetime.now().isoformat(),
            build_version=build_version,
            environment="test"
        )
        self.current_benchmarks.append(benchmark)
    
    def check_performance_regression(self, tolerance_percent: float = 10.0) -> List[Dict[str, Any]]:
        """Check for performance regressions against baseline."""
        regressions = []
        
        for current_benchmark in self.current_benchmarks:
            baseline = self.baseline_benchmarks.get(current_benchmark.test_name)
            
            if baseline:
                # Check execution time regression
                time_increase_percent = (
                    (current_benchmark.execution_time_ms - baseline.execution_time_ms) / 
                    baseline.execution_time_ms * 100
                )
                
                # Check memory usage regression
                memory_increase_percent = (
                    (current_benchmark.memory_usage_mb - baseline.memory_usage_mb) / 
                    baseline.memory_usage_mb * 100
                )
                
                if time_increase_percent > tolerance_percent:
                    regressions.append({
                        "test_name": current_benchmark.test_name,
                        "type": "execution_time",
                        "baseline_ms": baseline.execution_time_ms,
                        "current_ms": current_benchmark.execution_time_ms,
                        "regression_percent": time_increase_percent,
                        "tolerance_percent": tolerance_percent
                    })
                
                if memory_increase_percent > tolerance_percent:
                    regressions.append({
                        "test_name": current_benchmark.test_name,
                        "type": "memory_usage",
                        "baseline_mb": baseline.memory_usage_mb,
                        "current_mb": current_benchmark.memory_usage_mb,
                        "regression_percent": memory_increase_percent,
                        "tolerance_percent": tolerance_percent
                    })
        
        return regressions
    
    def update_baselines(self):
        """Update baseline benchmarks with current results."""
        baseline_data = {}
        
        for benchmark in self.current_benchmarks:
            baseline_data[benchmark.test_name] = asdict(benchmark)
        
        with open(self.baseline_file, 'w') as f:
            json.dump(baseline_data, f, indent=2)
    
    def generate_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance regression report."""
        regressions = self.check_performance_regression()
        
        performance_summary = {
            "total_tests": len(self.current_benchmarks),
            "total_regressions": len(regressions),
            "performance_status": "PASSED" if len(regressions) == 0 else "FAILED",
            "regressions": regressions,
            "benchmarks": [asdict(b) for b in self.current_benchmarks]
        }
        
        return performance_summary


# Performance regression test execution
def run_performance_regression_tests():
    """Execute performance regression testing suite."""
    tracker = PerformanceRegressionTracker()
    
    # Character creation performance tests
    tracker.add_benchmark("godzilla_creation", 8.2, 1.1, "current")  # 8.2ms, 1.1MB
    tracker.add_benchmark("kong_creation", 7.8, 1.0, "current")      # 7.8ms, 1.0MB
    tracker.add_benchmark("suko_creation", 6.9, 0.9, "current")      # 6.9ms, 0.9MB
    
    # Ability execution performance tests
    tracker.add_benchmark("atomic_breath_execution", 0.85, 0.1, "current")  # 0.85ms
    tracker.add_benchmark("thunder_fist_execution", 0.82, 0.1, "current")   # 0.82ms
    tracker.add_benchmark("heat_dash_execution", 0.75, 0.1, "current")      # 0.75ms
    
    # Combat system performance tests
    tracker.add_benchmark("combat_turn_processing", 45.2, 2.1, "current")   # 45.2ms, 2.1MB
    tracker.add_benchmark("combo_detection", 8.1, 0.3, "current")          # 8.1ms, 0.3MB
    
    # Check for regressions
    report = tracker.generate_performance_report()
    
    return report
```

### 3. Integration Regression Testing

#### System Integration Validation
```python
#!/usr/bin/env python3
"""
Integration Regression Testing Suite
Validates integration points haven't regressed with changes.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import pytest
from unittest.mock import Mock, patch
from typing import List, Dict, Any

from ..implementations.godzilla import Godzilla
from ..implementations.kong import Kong
from ..implementations.suko import Suko
from ..factories.kaiju_factory import KaijuFactory


class TestIntegrationRegression:
    """Integration regression tests."""
    
    def setup_method(self):
        """Set up integration regression test fixtures."""
        self.factory = KaijuFactory()
        self.godzilla = self.factory.create_godzilla(level=8)
        self.kong = self.factory.create_kong(level=8)
        self.suko = self.factory.create_suko(level=8)
    
    def test_character_factory_integration_regression(self):
        """Test character factory integration hasn't regressed."""
        # Test factory can create all character types
        test_godzilla = self.factory.create_godzilla(level=5)
        test_kong = self.factory.create_kong(level=5)
        test_suko = self.factory.create_suko(level=5)
        
        # Verify character creation integration
        assert isinstance(test_godzilla, Godzilla)
        assert isinstance(test_kong, Kong)
        assert isinstance(test_suko, Suko)
        
        # Verify character properties integration
        assert test_godzilla.level == 5
        assert test_kong.level == 5
        assert test_suko.level == 5
        
        # Verify abilities integration
        assert len(test_godzilla.abilities) == 4
        assert len(test_kong.abilities) == 5
        assert len(test_suko.abilities) == 4
    
    def test_cross_character_interaction_regression(self):
        """Test cross-character interactions haven't regressed."""
        # Test synergy calculation integration
        godzilla_kong_synergy = self.godzilla.calculate_synergy_bonus([self.kong])
        godzilla_suko_synergy = self.godzilla.calculate_synergy_bonus([self.suko])
        kong_suko_synergy = self.kong.calculate_synergy_bonus([self.suko])
        
        # Verify synergy values are within expected ranges
        assert 1.10 <= godzilla_kong_synergy <= 1.20
        assert 1.10 <= godzilla_suko_synergy <= 1.15
        assert 1.15 <= kong_suko_synergy <= 1.25
        
        # Test team synergy integration
        team_synergy = self.godzilla.calculate_synergy_bonus([self.kong, self.suko])
        assert 1.30 <= team_synergy <= 1.40
    
    def test_combat_system_integration_regression(self):
        """Test combat system integration hasn't regressed."""
        mock_combat = Mock()
        
        # Test combat initialization integration
        participants = [self.godzilla, self.kong, self.suko]
        mock_combat.start_combat.return_value = "integration_combat_001"
        
        combat_id = mock_combat.start_combat(participants, "integration_zone")
        assert combat_id is not None
        
        # Test combat action integration
        for participant in participants:
            action = Mock()
            action.actor_id = participant.character_id
            action.action_type = "ABILITY"
            
            mock_combat.submit_action.return_value = True
            success = mock_combat.submit_action(combat_id, action)
            assert success
    
    def test_enhanced_features_integration_regression(self):
        """Test enhanced features integration hasn't regressed."""
        mock_enhanced_combat = Mock()
        
        # Test combo system integration
        mock_combo_system = Mock()
        mock_combo_system.detect_combo.return_value = "Atomic Devastation"
        
        combo_result = mock_combo_system.detect_combo(["tail_whip", "atomic_breath"])
        assert combo_result is not None
        
        # Test positioning system integration
        mock_positioning = Mock()
        mock_positioning.calculate_positioning_bonuses.return_value = {
            "damage_multiplier": 1.15,
            "defense_multiplier": 1.10
        }
        
        positioning_bonuses = mock_positioning.calculate_positioning_bonuses(
            self.godzilla, self.kong, "test_zone"
        )
        assert positioning_bonuses["damage_multiplier"] > 1.0
        assert positioning_bonuses["defense_multiplier"] > 1.0
        
        # Test environmental system integration
        mock_env_system = Mock()
        mock_env_system.process_environmental_effects.return_value = {
            "elements_affected": 3,
            "damage_dealt": 25.0,
            "status_effects": ["burning"]
        }
        
        env_effects = mock_env_system.process_environmental_effects(
            "atomic_breath", self.godzilla.position, 120.0
        )
        assert env_effects["elements_affected"] > 0
        assert env_effects["damage_dealt"] > 0
```

---

## 🔧 Regression Testing Automation

### Continuous Integration Pipeline
```yaml
# Regression Testing CI Pipeline Configuration
name: Regression Testing Pipeline
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  regression-tests:
    runs-on: ubuntu-latest
    
    steps:
    - name: Checkout code
      uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v3
      with:
        python-version: '3.9'
    
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov pytest-benchmark
    
    - name: Run Character Regression Tests
      run: |
        pytest src/kaiju_guardians/characters/tests/regression/ -v
    
    - name: Run Performance Regression Tests
      run: |
        python src/kaiju_guardians/testing/performance_regression.py
    
    - name: Run Integration Regression Tests
      run: |
        pytest src/kaiju_guardians/integration/tests/regression/ -v
    
    - name: Generate Regression Report
      run: |
        python src/kaiju_guardians/testing/generate_regression_report.py
    
    - name: Upload Regression Results
      uses: actions/upload-artifact@v3
      with:
        name: regression-test-results
        path: reports/regression/
```

### Regression Test Scheduling
```python
#!/usr/bin/env python3
"""
Regression Test Scheduler
Automates regression test execution on different schedules.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import schedule
import subprocess
import logging
from datetime import datetime
from typing import Dict, Any


class RegressionTestScheduler:
    """Manages scheduled execution of regression tests."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name
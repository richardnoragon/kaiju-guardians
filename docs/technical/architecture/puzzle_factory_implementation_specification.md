# 🔧 Puzzle Factory System Implementation Specification
## Kaiju Guardians: Detailed Technical Implementation Guide

> **Document Version**: 1.0  
> **Implementation Date**: 2025-08-10  
> **Status**: Technical Specification Complete  
> **Target**: Full Implementation Guide

---

## 📋 Implementation Overview

This document provides detailed technical specifications for implementing the comprehensive Puzzle Factory System. Each component includes complete interface definitions, implementation patterns, integration examples, and performance optimizations.

---

## 🏗️ Core Interfaces and Base Classes

### 1. Base Puzzle Interface

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Puzzle Base Interface
Core puzzle interface and base implementations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Tuple, Union
from enum import Enum
from dataclasses import dataclass
import time
import uuid

class PuzzleType(Enum):
    """Enumeration of available puzzle types."""
    GRAVITY_COLLAPSE = "gravity_collapse"
    TEMPORAL_DISTORTION = "temporal_distortion"
    LIGHT_SINGULARITY = "light_singularity"
    VOID_UNLEASHED = "void_unleashed"
    CELESTIAL_HARMONY = "celestial_harmony"

class PuzzleState(Enum):
    """Enumeration of puzzle states."""
    INACTIVE = "inactive"
    ACTIVE = "active"
    SOLVING = "solving"
    SOLVED = "solved"
    FAILED = "failed"
    PAUSED = "paused"

class ElementType(Enum):
    """Enumeration of puzzle element types."""
    INTERACTIVE = "interactive"
    OBSTACLE = "obstacle"
    POWER_UP = "power_up"
    HAZARD = "hazard"
    TARGET = "target"
    TRIGGER = "trigger"

@dataclass
class PuzzleMetrics:
    """Metrics for puzzle performance and difficulty assessment."""
    estimated_solve_time: float
    complexity_score: int
    element_count: int
    interaction_count: int
    solution_path_length: int
    alternative_solutions: int

@dataclass
class PuzzleResult:
    """Result of puzzle completion attempt."""
    puzzle_id: str
    player_id: str
    success: bool
    solve_time: float
    hints_used: int
    attempts: int
    completion_percentage: float
    timestamp: float

class IPuzzle(ABC):
    """Base interface for all puzzle types."""
    
    @property
    @abstractmethod
    def puzzle_id(self) -> str:
        """Unique identifier for this puzzle instance."""
        pass
    
    @property
    @abstractmethod
    def puzzle_type(self) -> PuzzleType:
        """Type of this puzzle."""
        pass
    
    @property
    @abstractmethod
    def difficulty(self) -> int:
        """Difficulty level (1-10)."""
        pass
    
    @property
    @abstractmethod
    def state(self) -> PuzzleState:
        """Current puzzle state."""
        pass
    
    @abstractmethod
    def initialize(self) -> None:
        """Initialize puzzle for gameplay."""
        pass
    
    @abstractmethod
    def interact(self, interaction_type: str, data: Dict[str, Any]) -> bool:
        """Process player interaction with puzzle."""
        pass
    
    @abstractmethod
    def check_win_condition(self) -> bool:
        """Check if puzzle is solved."""
        pass
    
    @abstractmethod
    def get_hint(self, hint_level: int = 1) -> Optional[str]:
        """Get hint for solving puzzle."""
        pass
    
    @abstractmethod
    def reset(self) -> None:
        """Reset puzzle to initial state."""
        pass
    
    @abstractmethod
    def get_elements(self) -> List['IPuzzleElement']:
        """Get all puzzle elements."""
        pass
    
    @abstractmethod
    def get_metrics(self) -> PuzzleMetrics:
        """Get puzzle complexity metrics."""
        pass
    
    @abstractmethod
    def serialize(self) -> Dict[str, Any]:
        """Serialize puzzle state for saving."""
        pass
    
    @abstractmethod
    def deserialize(self, data: Dict[str, Any]) -> None:
        """Restore puzzle state from saved data."""
        pass

class IPuzzleElement(ABC):
    """Base interface for puzzle elements."""
    
    @property
    @abstractmethod
    def element_id(self) -> str:
        """Unique identifier for this element."""
        pass
    
    @property
    @abstractmethod
    def element_type(self) -> ElementType:
        """Type of this element."""
        pass
    
    @property
    @abstractmethod
    def position(self) -> Tuple[float, float]:
        """Position in puzzle space."""
        pass
    
    @abstractmethod
    def interact(self, interaction_type: str, data: Dict[str, Any]) -> bool:
        """Handle interaction with this element."""
        pass
    
    @abstractmethod
    def update(self, delta_time: float) -> None:
        """Update element state."""
        pass
    
    @abstractmethod
    def get_state(self) -> Dict[str, Any]:
        """Get current element state."""
        pass
    
    @abstractmethod
    def set_state(self, state: Dict[str, Any]) -> None:
        """Set element state."""
        pass
```

### 2. Factory Interfaces

```python
class IPuzzleFactory(ABC):
    """Main interface for puzzle creation and management."""
    
    @abstractmethod
    def create_puzzle(self, 
                     puzzle_type: PuzzleType, 
                     difficulty: int,
                     config: Optional[Dict[str, Any]] = None) -> IPuzzle:
        """Create a puzzle of specified type and difficulty."""
        pass
    
    @abstractmethod
    def create_random_puzzle(self, 
                           difficulty_range: Tuple[int, int],
                           allowed_types: Optional[List[PuzzleType]] = None) -> IPuzzle:
        """Create a random puzzle within difficulty range."""
        pass
    
    @abstractmethod
    def get_puzzle_template(self, puzzle_type: PuzzleType) -> Dict[str, Any]:
        """Get configuration template for puzzle type."""
        pass
    
    @abstractmethod
    def validate_puzzle_config(self, 
                              puzzle_type: PuzzleType, 
                              config: Dict[str, Any]) -> bool:
        """Validate puzzle configuration parameters."""
        pass

class IElementFactory(ABC):
    """Interface for creating puzzle elements."""
    
    @abstractmethod
    def create_element(self, 
                      element_type: str, 
                      properties: Dict[str, Any]) -> IPuzzleElement:
        """Create a puzzle element with specified properties."""
        pass
    
    @abstractmethod
    def create_element_set(self, 
                          puzzle_type: PuzzleType, 
                          difficulty: int) -> List[IPuzzleElement]:
        """Create a complete set of elements for puzzle type."""
        pass
    
    @abstractmethod
    def get_element_types(self, puzzle_type: PuzzleType) -> List[str]:
        """Get available element types for puzzle."""
        pass

class IDifficultyScaler(ABC):
    """Interface for adaptive difficulty scaling."""
    
    @abstractmethod
    def calculate_difficulty(self, 
                           player_performance: Dict[str, float],
                           puzzle_type: PuzzleType,
                           base_difficulty: int) -> int:
        """Calculate adjusted difficulty based on player performance."""
        pass
    
    @abstractmethod
    def update_player_metrics(self, 
                            puzzle_result: PuzzleResult) -> None:
        """Update player performance metrics."""
        pass
    
    @abstractmethod
    def get_difficulty_curve(self, puzzle_type: PuzzleType) -> Dict[int, Dict[str, Any]]:
        """Get difficulty curve parameters for puzzle type."""
        pass

class IPuzzleValidator(ABC):
    """Interface for puzzle validation and quality assurance."""
    
    @abstractmethod
    def validate_solvability(self, puzzle: IPuzzle) -> bool:
        """Validate that puzzle has at least one solution."""
        pass
    
    @abstractmethod
    def validate_difficulty(self, 
                          puzzle: IPuzzle, 
                          expected_difficulty: int) -> bool:
        """Validate puzzle matches expected difficulty."""
        pass
    
    @abstractmethod
    def find_solution_path(self, puzzle: IPuzzle) -> Optional[List[Dict[str, Any]]]:
        """Find a solution path for the puzzle."""
        pass
    
    @abstractmethod
    def estimate_solve_time(self, puzzle: IPuzzle) -> float:
        """Estimate time required to solve puzzle."""
        pass
```

---

## 🧩 Difficulty Scaler Implementation

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Difficulty Scaler
Implements adaptive difficulty algorithms based on player performance metrics.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
import math
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field
from collections import defaultdict, deque

@dataclass
class PlayerProfile:
    """Player performance profile for difficulty adaptation."""
    player_id: str
    total_puzzles_attempted: int = 0
    total_puzzles_solved: int = 0
    average_solve_time: float = 60.0
    hint_usage_rate: float = 0.3
    preferred_puzzle_types: Dict[PuzzleType, float] = field(default_factory=dict)
    skill_progression: Dict[PuzzleType, float] = field(default_factory=dict)
    recent_performance: deque = field(default_factory=lambda: deque(maxlen=10))
    last_updated: float = 0.0

@dataclass
class DifficultyAdjustment:
    """Represents a difficulty adjustment calculation."""
    base_difficulty: int
    performance_adjustment: float
    learning_curve_adjustment: float
    engagement_adjustment: float
    final_difficulty: int
    confidence: float

class DifficultyScaler(IDifficultyScaler):
    """Implements adaptive difficulty algorithms based on player performance metrics."""
    
    def __init__(self, analytics_service: 'AnalyticsService'):
        self._analytics = analytics_service
        self._player_profiles: Dict[str, PlayerProfile] = {}
        self._difficulty_curves = self._load_difficulty_curves()
        self._adaptation_algorithms = self._initialize_algorithms()
        self._logger = logging.getLogger(__name__)
        
        # Configuration
        self._config = {
            'adaptation_sensitivity': 0.7,  # How quickly to adapt (0.0-1.0)
            'performance_weight': 0.4,      # Weight for performance-based adjustment
            'learning_weight': 0.3,         # Weight for learning curve adjustment
            'engagement_weight': 0.3,       # Weight for engagement adjustment
            'min_samples': 3,               # Minimum samples before adaptation
            'confidence_threshold': 0.6     # Minimum confidence for adjustment
        }
    
    def calculate_difficulty(self, 
                           player_performance: Dict[str, float],
                           puzzle_type: PuzzleType,
                           base_difficulty: int) -> int:
        """Calculate adjusted difficulty using multiple algorithms."""
        
        player_id = player_performance.get('player_id', 'default')
        profile = self._get_or_create_player_profile(player_id)
        
        # Calculate individual adjustments
        performance_adj = self._calculate_performance_adjustment(
            player_performance, puzzle_type, profile
        )
        
        learning_adj = self._calculate_learning_curve_adjustment(
            puzzle_type, profile
        )
        
        engagement_adj = self._calculate_engagement_adjustment(
            player_performance, profile
        )
        
        # Combine adjustments with weighted average
        total_adjustment = (
            performance_adj * self._config['performance_weight'] +
            learning_adj * self._config['learning_weight'] +
            engagement_adj * self._config['engagement_weight']
        )
        
        # Apply sensitivity scaling
        scaled_adjustment = total_adjustment * self._config['adaptation_sensitivity']
        
        # Calculate final difficulty
        adjusted_difficulty = base_difficulty + scaled_adjustment
        final_difficulty = max(1, min(10, round(adjusted_difficulty)))
        
        # Calculate confidence in adjustment
        confidence = self._calculate_adjustment_confidence(profile, puzzle_type)
        
        # Create adjustment record
        adjustment = DifficultyAdjustment(
            base_difficulty=base_difficulty,
            performance_adjustment=performance_adj,
            learning_curve_adjustment=learning_adj,
            engagement_adjustment=engagement_adj,
            final_difficulty=final_difficulty,
            confidence=confidence
        )
        
        # Log adjustment if significant
        if abs(final_difficulty - base_difficulty) >= 1:
            self._logger.info(f"Difficulty adjusted from {base_difficulty} to "
                            f"{final_difficulty} for {puzzle_type.value} "
                            f"(confidence: {confidence:.2f})")
        
        return final_difficulty
    
    def update_player_metrics(self, puzzle_result: PuzzleResult) -> None:
        """Update player performance metrics with new puzzle result."""
        
        profile = self._get_or_create_player_profile(puzzle_result.player_id)
        
        # Update basic statistics
        profile.total_puzzles_attempted += 1
        if puzzle_result.success:
            profile.total_puzzles_solved += 1
        
        # Update average solve time (exponential moving average)
        if puzzle_result.success:
            alpha = 0.2  # Smoothing factor
            profile.average_solve_time = (
                alpha * puzzle_result.solve_time + 
                (1 - alpha) * profile.average_solve_time
            )
        
        # Update hint usage rate
        hint_rate = puzzle_result.hints_used / max(1, puzzle_result.attempts)
        profile.hint_usage_rate = (
            alpha * hint_rate + 
            (1 - alpha) * profile.hint_usage_rate
        )
        
        # Update recent performance
        performance_score = self._calculate_performance_score(puzzle_result)
        profile.recent_performance.append({
            'puzzle_type': puzzle_result.puzzle_id.split('_')[0],  # Extract type from ID
            'score': performance_score,
            'timestamp': puzzle_result.timestamp
        })
        
        # Update skill progression
        puzzle_type_str = puzzle_result.puzzle_id.split('_')[0]
        if puzzle_type_str in [pt.value for pt in PuzzleType]:
            puzzle_type = PuzzleType(puzzle_type_str)
            current_skill = profile.skill_progression.get(puzzle_type, 0.5)
            skill_delta = (performance_score - 0.5) * 0.1  # Small incremental changes
            profile.skill_progression[puzzle_type] = max(0.0, min(1.0, current_skill + skill_delta))
        
        profile.last_updated = time.time()
        
        # Store updated profile
        self._player_profiles[puzzle_result.player_id] = profile
        
        # Send analytics
        self._analytics.track_player_performance(puzzle_result, profile)
    
    def get_difficulty_curve(self, puzzle_type: PuzzleType) -> Dict[int, Dict[str, Any]]:
        """Get difficulty curve parameters for puzzle type."""
        return self._difficulty_curves.get(puzzle_type, {})
    
    def _calculate_performance_adjustment(self, 
                                        performance: Dict[str, float],
                                        puzzle_type: PuzzleType,
                                        profile: PlayerProfile) -> float:
        """Calculate adjustment based on recent performance."""
        
        # Get recent performance for this puzzle type
        recent_scores = [
            p['score'] for p in profile.recent_performance
            if p['puzzle_type'] == puzzle_type.value
        ]
        
        if len(recent_scores) < self._config['min_samples']:
            return 0.0  # Not enough data
        
        # Calculate average recent performance
        avg_performance = sum(recent_scores) / len(recent_scores)
        
        # Get target performance (should be around 0.7 for good engagement)
        target_performance = 0.7
        
        # Calculate adjustment based on deviation from target
        performance_delta = avg_performance - target_performance
        
        # Convert to difficulty adjustment (-2 to +2)
        if performance_delta > 0.2:
            return min(2.0, performance_delta * 5)  # Increase difficulty
        elif performance_delta < -0.2:
            return max(-2.0, performance_delta * 5)  # Decrease difficulty
        else:
            return 0.0  # No adjustment needed
    
    def _calculate_learning_curve_adjustment(self, 
                                           puzzle_type: PuzzleType,
                                           profile: PlayerProfile) -> float:
        """Calculate adjustment based on learning curve progression."""
        
        # Get skill progression for this puzzle type
        current_skill = profile.skill_progression.get(puzzle_type, 0.5)
        
        # Calculate expected skill based on experience
        type_attempts = sum(
            1 for p in profile.recent_performance
            if p['puzzle_type'] == puzzle_type.value
        )
        
        # Learning curve: skill increases with experience but plateaus
        expected_skill = 0.3 + 0.4 * (1 - math.exp(-type_attempts / 10))
        
        # Adjust difficulty based on skill vs expected skill
        skill_delta = current_skill - expected_skill
        
        # Convert to difficulty adjustment
        if skill_delta > 0.1:
            return min(1.5, skill_delta * 3)  # Player learning faster, increase difficulty
        elif skill_delta < -0.1:
            return max(-1.5, skill_delta * 3)  # Player struggling, decrease difficulty
        else:
            return 0.0
    
    def _calculate_engagement_adjustment(self, 
                                       performance: Dict[str, float],
                                       profile: PlayerProfile) -> float:
        """Calculate adjustment based on player engagement indicators."""
        
        # Factors that indicate engagement level
        hint_usage = profile.hint_usage_rate
        solve_time_variance = self._calculate_solve_time_variance(profile)
        completion_rate = profile.total_puzzles_solved / max(1, profile.total_puzzles_attempted)
        
        # Calculate engagement score (0.0 to 1.0)
        engagement_score = (
            (1.0 - min(1.0, hint_usage * 2)) * 0.3 +  # Lower hint usage = higher engagement
            (1.0 - min(1.0, solve_time_variance)) * 0.3 +  # Consistent times = engagement
            completion_rate * 0.4  # Higher completion = engagement
        )
        
        # Adjust difficulty to maintain engagement
        target_engagement = 0.7
        engagement_delta = engagement_score - target_engagement
        
        # Convert to difficulty adjustment
        if engagement_delta < -0.2:
            return -1.0  # Low engagement, make easier
        elif engagement_delta > 0.2:
            return 0.5   # High engagement, slight increase
        else:
            return 0.0
    
    def _calculate_performance_score(self, result: PuzzleResult) -> float:
        """Calculate normalized performance score (0.0 to 1.0)."""
        
        # Base score from success
        base_score = 1.0 if result.success else 0.0
        
        # Adjust for solve time (faster = better, up to a point)
        if result.success and result.solve_time > 0:
            # Assume target solve time is 60 seconds
            time_factor = min(1.0, 60.0 / result.solve_time)
            base_score *= (0.7 + 0.3 * time_factor)
        
        # Adjust for hint usage (fewer hints = better)
        hint_penalty = min(0.3, result.hints_used * 0.1)
        base_score *= (1.0 - hint_penalty)
        
        # Adjust for attempts (fewer attempts = better)
        attempt_penalty = min(0.2, (result.attempts - 1) * 0.05)
        base_score *= (1.0 - attempt_penalty)
        
        return max(0.0, min(1.0, base_score))
    
    def _get_or_create_player_profile(self, player_id: str) -> PlayerProfile:
        """Get existing player profile or create new one."""
        
        if player_id not in self._player_profiles:
            self._player_profiles[player_id] = PlayerProfile(player_id=player_id)
        
        return self._player_profiles[player_id]
    
    def _load_difficulty_curves(self) -> Dict[PuzzleType, Dict[int, Dict[str, Any]]]:
        """Load difficulty curve configurations."""
        
        # Default difficulty curves - would be loaded from config files
        return {
            PuzzleType.GRAVITY_COLLAPSE: {
                1: {'elements': 3, 'complexity': 0.2, 'time_limit': 120},
                5: {'elements': 6, 'complexity': 0.5, 'time_limit': 90},
                10: {'elements': 12, 'complexity': 1.0, 'time_limit': 60}
            },
            PuzzleType.TEMPORAL_DISTORTION: {
                1: {'gates': 3, 'sequence_length': 4, 'timing_window': 3.0},
                5: {'gates': 6, 'sequence_length': 8, 'timing_window': 2.0},
                10: {'gates': 10, 'sequence_length': 15, 'timing_window': 1.0}
            },
            # ... other puzzle types
        }
```

---

## 🔍 Puzzle Validator Implementation

```python
#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Puzzle Validator
Ensures puzzle solvability, validates win conditions, and maintains quality standards.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import logging
import time
from typing import Dict, List, Optional, Any, Set, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod

@dataclass
class ValidationResult:
    """Result of puzzle validation."""
    is_valid: bool
    validation_time: float
    issues: List[str]
    solution_count: int
    estimated_difficulty: int
    quality_score: float

class IPuzzleSolver(ABC):
    """Interface for puzzle-specific solvers."""
    
    @abstractmethod
    def solve(self, puzzle: IPuzzle) -> Optional[List[Dict[str, Any]]]:
        """Attempt to solve the puzzle and return solution path."""
        pass
    
    @abstractmethod
    def estimate_difficulty(self, puzzle: IPuzzle) -> int:
        """Estimate puzzle difficulty based on solution complexity."""
        pass

class PuzzleValidator(IPuzzleValidator):
    """Ensures puzzle solvability, validates win conditions, and maintains quality standards."""
    
    def __init__(self, solver_registry: Dict[PuzzleType, IPuzzleSolver]):
        self._solvers = solver_registry
        self._validation_cache: Dict[str, ValidationResult] = {}
        self._logger = logging.getLogger(__name__)
        
        # Validation configuration
        self._config = {
            'max_validation_time': 5.0,  # Maximum time to spend validating
            'min_solution_count': 1,     # Minimum number of solutions required
            'max_solution_count': 10,    # Maximum solutions to find
            'quality_threshold': 0.7,    # Minimum quality score
            'difficulty_tolerance': 1    # Allowed difficulty deviation
        }
    
    def validate_solvability(self, puzzle: IPuzzle) -> bool:
        """Validate that puzzle has at least one solution using multiple approaches."""
        
        validation_result = self._perform_full_validation(puzzle)
        return validation_result.is_valid and validation_result.solution_count > 0
    
    def validate_difficulty(self, 
                          puzzle: IPuzzle, 
                          expected_difficulty: int) -> bool:
        """Validate puzzle matches expected difficulty."""
        
        validation_result = self._perform_full_validation(puzzle)
        
        if not validation_result.is_valid:
            return False
        
        difficulty_diff = abs(validation_result.estimated_difficulty - expected_difficulty)
        return difficulty_diff <= self._config['difficulty_tolerance']
    
    def find_solution_path(self, puzzle: IPuzzle) -> Optional[List[Dict[str, Any]]]:
        """Find a solution path using appropriate algorithm for puzzle type."""
        
        solver = self._solvers.get(puzzle.puzzle_type)
        if not solver:
            self._logger.error(f"No solver available for puzzle type {puzzle.puzzle_type}")
            return None
        
        try:
            return solver.solve(puzzle)
        except Exception as e:
            self._logger.error(f"Solver failed for puzzle {puzzle.puzzle_id}: {e}")
            return None
    
    def estimate_solve_time(self, puzzle: IPuzzle) -> float:
        """Estimate time required to solve puzzle."""
        
        # Base time estimation based on puzzle type and difficulty
        base_times = {
            PuzzleType.GRAVITY_COLLAPSE: 45.0,
            PuzzleType.TEMPORAL_DISTORTION: 60.0,
            PuzzleType.LIGHT_SINGULARITY: 50.0,
            PuzzleType.VOID_UNLEASHED: 70.0,
            PuzzleType.CELESTIAL_HARMONY: 90.0
        }
        
        base_time = base_times.get(puzzle.puzzle_type, 60.0)
        difficulty_multiplier = 1.0 + (puzzle.difficulty - 1) * 0.2
        
        # Adjust based on puzzle complexity
        metrics = puzzle.get_metrics()
        complexity_factor = 1.0 + (metrics.complexity_score / 100.0)
        
        return base_time * difficulty_multiplier * complexity_factor
    
    def _perform_full_validation(self, puzzle: IPuzzle) -> ValidationResult:
        """Perform comprehensive puzzle validation."""
        
        puzzle_hash = self._calculate_puzzle_hash(puzzle)
        
        # Check cache first
        if puzzle_hash in self._validation_cache:
            return self._validation_cache[puzzle_hash]
        
        start_time = time.perf_counter()
        issues = []
        solution_count = 0
        estimated_difficulty = puzzle.difficulty
        quality_score = 0.0
        
        try:
            # 1. Basic structure validation
            structure_issues = self._validate_puzzle_structure(puzzle)
            issues.extend(structure_issues)
            
            # 2. Solvability validation
            solutions = self.find_solution_path(puzzle)
            if solutions:
                solution_count = len(solutions) if isinstance(solutions, list) else 1
            else:
                issues.append("No solution found")
            
            # 3. Difficulty estimation
            solver = self._solvers.get(puzzle.puzzle_type)
            if solver:
                estimated_difficulty = solver.estimate_difficulty(puzzle)
            
            # 4. Quality assessment
            quality_score = self._calculate_quality_score(puzzle, solutions, issues)
            
            # 5. Performance validation
            validation_time = time.perf_counter() - start_time
            if validation_time > self._config['max_validation_time']:
                issues.append(f"Validation took too long: {validation_time:.2f}s")
            
            # Determine overall validity
            is_valid = (
                len(issues) == 0 and
                solution_count >= self._config['min_solution_count'] and
                quality_score >= self._config['quality_threshold']
            )
            
            result = ValidationResult(
                is_valid=is_valid,
                validation_time=validation_time,
                issues=issues,
                solution_count=solution_count,
                estimated_difficulty=estimated_difficulty,
                quality_score=quality_score
            )
            
            # Cache result
            self._validation_cache[puzzle_hash] = result
            
            return result
            
        except Exception as e:
            self._logger.error(f"Validation failed for puzzle {puzzle.puzzle_id}: {e}")
            return ValidationResult(
                is_valid=False,
                validation_time=time.perf_counter() - start_time,
                issues=[f"Validation error: {e}"],
                solution_count=0,
                estimated_difficulty=puzzle.difficulty,
                quality_score=0.0
            )
    
    def _validate_puzzle_structure(self, puzzle: IPuzzle) -> List[str]:
        """Validate basic puzzle structure and constraints."""
        
        issues = []
        
        # Check element count
        elements = puzzle.get_elements()
        if len(elements) == 0:
            issues.append("Puzzle has no elements")
        elif len(elements) > 50:  # Arbitrary upper limit
            issues.append(f"Too many elements: {len(elements)}")
        
        # Check for required element types
        element_types = {element.element_type for element in elements}
        required_types = self._get_required_element_types(puzzle.puzzle_type)
        
        for required_type in required_types:
            if required_type not in element_types:
                issues.append(f"Missing required element type: {required_type}")
        
        # Check element positions (no overlaps, within bounds)
        positions = [element.position for element in elements]
        if len(set(positions)) != len(positions):
            issues.append("Elements have overlapping positions")
        
        # Puzzle-specific structure validation
        type_issues = self._validate_type_specific_structure(puzzle)
        issues.extend(type_issues)
        
        return issues
    
    def _calculate_quality_score(self, 
                                puzzle: IPuzzle, 
                                solutions: Optional[List[Dict[str, Any]]], 
                                issues: List[str]) -> float:
        """Calculate overall puzzle quality score (0.0 to 1.0)."""
        
        score = 1.0
        
        # Penalty for issues
        score -= len(issues) * 0.1
        
        # Bonus for having solutions
        if solutions:
            score += 0.2
        else:
            score -= 0.5
        
        # Assess solution quality
        if solutions:
            # Prefer puzzles with multiple solution paths but not too many
            solution_count = len(solutions) if isinstance(solutions, list) else 1
            if 2 <= solution_count <= 5:
                score += 0.1
            elif solution_count > 10:
                score -= 0.1
        
        # Assess puzzle metrics
        metrics = puzzle.get_metrics()
        
        # Prefer reasonable complexity
        if 20 <= metrics.complexity_score <= 80:
            score += 0.1
        
        # Prefer reasonable element count
        if 3 <= metrics.element_count <= 15:
            score += 0.1
        
        return max(0.0, min(1.0, score))
    
    def _calculate_puzzle_hash(self, puzzle: IPuzzle) -> str:
        """Calculate hash for puzzle caching."""
        
        # Create hash based on puzzle structure
        elements_data = []
        for element in puzzle.get_
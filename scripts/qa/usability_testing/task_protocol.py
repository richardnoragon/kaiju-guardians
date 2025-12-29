#!/usr/bin/env python3
"""Task-based usability testing protocol.

Implements structured task testing with:
- 15 common player tasks for comprehensive coverage
- Think-aloud protocol support
- Timed task measurement
- Success/failure tracking
- Assistance level recording
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID, uuid4


class TaskCategory(Enum):
    """Categories of usability tasks."""

    NAVIGATION = "navigation"
    TUTORIAL = "tutorial"
    COMBAT = "combat"
    SETTINGS = "settings"
    ACCESSIBILITY = "accessibility"
    MULTIPLAYER = "multiplayer"
    PROGRESSION = "progression"


class TaskDifficulty(Enum):
    """Expected difficulty level of tasks."""

    BASIC = "basic"  # Should complete without help
    INTERMEDIATE = "intermediate"  # May need minor guidance
    ADVANCED = "advanced"  # Complex multi-step tasks


class TaskOutcome(Enum):
    """Outcome of a task attempt."""

    SUCCESS = auto()  # Completed without assistance
    SUCCESS_WITH_HELP = auto()  # Completed with minor hints
    SUCCESS_MAJOR_HELP = auto()  # Required significant assistance
    FAILURE = auto()  # Could not complete
    SKIPPED = auto()  # Participant chose to skip
    TIMEOUT = auto()  # Exceeded time limit


class AssistanceLevel(Enum):
    """Level of assistance provided during task."""

    NONE = (0, "No assistance needed")
    HINT = (1, "Single verbal hint provided")
    GUIDANCE = (2, "Step-by-step guidance needed")
    DEMONSTRATION = (3, "Full demonstration required")

    @property
    def level(self) -> int:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[1]


@dataclass(frozen=True)
class TaskDefinition:
    """Definition of a usability test task."""

    task_id: str
    name: str
    description: str
    category: TaskCategory
    difficulty: TaskDifficulty
    success_criteria: str
    expected_time_seconds: float
    max_time_seconds: float
    prerequisites: Tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "name": self.name,
            "description": self.description,
            "category": self.category.value,
            "difficulty": self.difficulty.value,
            "success_criteria": self.success_criteria,
            "expected_time_seconds": self.expected_time_seconds,
            "max_time_seconds": self.max_time_seconds,
            "prerequisites": list(self.prerequisites),
        }


# Standard 15-task protocol for comprehensive usability testing
STANDARD_TASK_PROTOCOL: Tuple[TaskDefinition, ...] = (
    # Navigation Tasks (3)
    TaskDefinition(
        task_id="NAV_01",
        name="Start New Game",
        description="From the main menu, start a new story mode game",
        category=TaskCategory.NAVIGATION,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Player reaches character selection or first story scene",
        expected_time_seconds=10.0,
        max_time_seconds=30.0,
    ),
    TaskDefinition(
        task_id="NAV_02",
        name="Access Settings Menu",
        description="Open the settings menu and locate audio controls",
        category=TaskCategory.NAVIGATION,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Player opens settings and identifies volume sliders",
        expected_time_seconds=15.0,
        max_time_seconds=45.0,
    ),
    TaskDefinition(
        task_id="NAV_03",
        name="Return to Main Menu",
        description="From gameplay, navigate back to the main menu",
        category=TaskCategory.NAVIGATION,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Player successfully returns to main menu",
        expected_time_seconds=10.0,
        max_time_seconds=30.0,
        prerequisites=("NAV_01",),
    ),
    # Tutorial Tasks (3)
    TaskDefinition(
        task_id="TUT_01",
        name="Complete Movement Tutorial",
        description="Complete the movement tutorial section",
        category=TaskCategory.TUTORIAL,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="All movement objectives marked complete",
        expected_time_seconds=60.0,
        max_time_seconds=180.0,
    ),
    TaskDefinition(
        task_id="TUT_02",
        name="Learn Basic Attack",
        description="Learn and successfully execute a basic attack in tutorial",
        category=TaskCategory.TUTORIAL,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Basic attack executed and tutorial progresses",
        expected_time_seconds=30.0,
        max_time_seconds=90.0,
        prerequisites=("TUT_01",),
    ),
    TaskDefinition(
        task_id="TUT_03",
        name="Skip Tutorial Section",
        description="Find and use the skip option for tutorial",
        category=TaskCategory.TUTORIAL,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Successfully skips ahead in tutorial",
        expected_time_seconds=15.0,
        max_time_seconds=45.0,
    ),
    # Combat Tasks (3)
    TaskDefinition(
        task_id="CMB_01",
        name="Execute Special Ability",
        description="Use a special ability during combat",
        category=TaskCategory.COMBAT,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Special ability successfully activated",
        expected_time_seconds=20.0,
        max_time_seconds=60.0,
        prerequisites=("TUT_02",),
    ),
    TaskDefinition(
        task_id="CMB_02",
        name="Use Healing Item",
        description="Access and use a healing item during combat",
        category=TaskCategory.COMBAT,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Health restored using item",
        expected_time_seconds=15.0,
        max_time_seconds=45.0,
    ),
    TaskDefinition(
        task_id="CMB_03",
        name="Check Enemy Health",
        description="Identify current enemy health status during combat",
        category=TaskCategory.COMBAT,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Player correctly identifies enemy health level",
        expected_time_seconds=10.0,
        max_time_seconds=30.0,
    ),
    # Settings Tasks (2)
    TaskDefinition(
        task_id="SET_01",
        name="Change Graphics Quality",
        description="Modify graphics quality setting and confirm change",
        category=TaskCategory.SETTINGS,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Graphics setting changed and saved",
        expected_time_seconds=20.0,
        max_time_seconds=60.0,
    ),
    TaskDefinition(
        task_id="SET_02",
        name="Remap Control",
        description="Remap a control key/button to a different input",
        category=TaskCategory.SETTINGS,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Control successfully remapped and tested",
        expected_time_seconds=45.0,
        max_time_seconds=120.0,
    ),
    # Accessibility Tasks (2)
    TaskDefinition(
        task_id="ACC_01",
        name="Enable Colorblind Mode",
        description="Find and enable a colorblind accessibility mode",
        category=TaskCategory.ACCESSIBILITY,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Colorblind mode active with visual confirmation",
        expected_time_seconds=30.0,
        max_time_seconds=90.0,
    ),
    TaskDefinition(
        task_id="ACC_02",
        name="Adjust Text Size",
        description="Find and adjust text scaling options",
        category=TaskCategory.ACCESSIBILITY,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Text size visibly changed in game UI",
        expected_time_seconds=30.0,
        max_time_seconds=90.0,
    ),
    # Progression Tasks (2)
    TaskDefinition(
        task_id="PRG_01",
        name="Check Current Objective",
        description="Find and read the current active objective",
        category=TaskCategory.PROGRESSION,
        difficulty=TaskDifficulty.BASIC,
        success_criteria="Player correctly states current objective",
        expected_time_seconds=10.0,
        max_time_seconds=30.0,
    ),
    TaskDefinition(
        task_id="PRG_02",
        name="View Character Stats",
        description="Access and view character statistics/abilities",
        category=TaskCategory.PROGRESSION,
        difficulty=TaskDifficulty.INTERMEDIATE,
        success_criteria="Character stats screen opened and understood",
        expected_time_seconds=20.0,
        max_time_seconds=60.0,
    ),
)


@dataclass
class TaskResult:
    """Result of a single task attempt."""

    task_id: str
    participant_id: UUID
    session_id: UUID
    outcome: TaskOutcome
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    assistance_level: AssistanceLevel
    error_count: int = 0
    observations: str = ""
    think_aloud_notes: str = ""

    @property
    def efficiency_ratio(self) -> float:
        """Ratio of expected time to actual time (higher is better)."""
        task = get_task_by_id(self.task_id)
        if task and self.duration_seconds > 0:
            return task.expected_time_seconds / self.duration_seconds
        return 0.0

    @property
    def success(self) -> bool:
        return self.outcome in (
            TaskOutcome.SUCCESS,
            TaskOutcome.SUCCESS_WITH_HELP,
            TaskOutcome.SUCCESS_MAJOR_HELP,
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "participant_id": str(self.participant_id),
            "session_id": str(self.session_id),
            "outcome": self.outcome.name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "duration_seconds": self.duration_seconds,
            "assistance_level": self.assistance_level.name,
            "error_count": self.error_count,
            "efficiency_ratio": self.efficiency_ratio,
            "observations": self.observations,
            "think_aloud_notes": self.think_aloud_notes,
        }


def get_task_by_id(task_id: str) -> Optional[TaskDefinition]:
    """Get task definition by ID."""
    for task in STANDARD_TASK_PROTOCOL:
        if task.task_id == task_id:
            return task
    return None


@dataclass
class TaskSession:
    """A complete usability testing session for one participant."""

    session_id: UUID = field(default_factory=uuid4)
    participant_id: UUID = field(default_factory=uuid4)
    participant_info: Dict[str, Any] = field(default_factory=dict)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    ended_at: Optional[datetime] = None
    results: List[TaskResult] = field(default_factory=list)
    overall_observations: str = ""
    facilitator_notes: str = ""

    def add_result(self, result: TaskResult) -> None:
        """Add a task result to the session."""
        self.results.append(result)

    def end_session(self, observations: str = "", facilitator_notes: str = "") -> None:
        """Mark the session as complete."""
        self.ended_at = datetime.now(timezone.utc)
        self.overall_observations = observations
        self.facilitator_notes = facilitator_notes

    @property
    def success_rate(self) -> float:
        """Percentage of tasks completed successfully."""
        if not self.results:
            return 0.0
        successful = sum(1 for r in self.results if r.success)
        return (successful / len(self.results)) * 100

    @property
    def unassisted_rate(self) -> float:
        """Percentage of tasks completed without any assistance."""
        if not self.results:
            return 0.0
        unassisted = sum(
            1
            for r in self.results
            if r.outcome == TaskOutcome.SUCCESS
            and r.assistance_level == AssistanceLevel.NONE
        )
        return (unassisted / len(self.results)) * 100

    @property
    def mean_efficiency(self) -> float:
        """Average efficiency ratio across all tasks."""
        if not self.results:
            return 0.0
        return sum(r.efficiency_ratio for r in self.results) / len(self.results)

    @property
    def total_errors(self) -> int:
        """Total error count across all tasks."""
        return sum(r.error_count for r in self.results)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": str(self.session_id),
            "participant_id": str(self.participant_id),
            "participant_info": self.participant_info,
            "started_at": self.started_at.isoformat(),
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "metrics": {
                "success_rate": self.success_rate,
                "unassisted_rate": self.unassisted_rate,
                "mean_efficiency": self.mean_efficiency,
                "total_errors": self.total_errors,
                "tasks_completed": len(self.results),
            },
            "results": [r.to_dict() for r in self.results],
            "overall_observations": self.overall_observations,
            "facilitator_notes": self.facilitator_notes,
        }


class TaskProtocol:
    """Manager for task-based usability testing protocol."""

    def __init__(
        self,
        tasks: Optional[Tuple[TaskDefinition, ...]] = None,
        on_task_start: Optional[Callable[[TaskDefinition], None]] = None,
        on_task_complete: Optional[Callable[[TaskResult], None]] = None,
    ):
        self.tasks = tasks or STANDARD_TASK_PROTOCOL
        self._on_task_start = on_task_start
        self._on_task_complete = on_task_complete
        self._current_task: Optional[TaskDefinition] = None
        self._task_start_time: Optional[datetime] = None

    def get_task_sequence(self) -> List[TaskDefinition]:
        """Get ordered list of tasks for testing."""
        return list(self.tasks)

    def get_tasks_by_category(self, category: TaskCategory) -> List[TaskDefinition]:
        """Get all tasks in a specific category."""
        return [t for t in self.tasks if t.category == category]

    def start_task(self, task_id: str) -> Optional[TaskDefinition]:
        """Begin a task and start timing."""
        task = get_task_by_id(task_id)
        if task:
            self._current_task = task
            self._task_start_time = datetime.now(timezone.utc)
            if self._on_task_start:
                self._on_task_start(task)
        return task

    def complete_task(
        self,
        participant_id: UUID,
        session_id: UUID,
        outcome: TaskOutcome,
        assistance_level: AssistanceLevel,
        error_count: int = 0,
        observations: str = "",
        think_aloud_notes: str = "",
    ) -> Optional[TaskResult]:
        """Complete the current task and record result."""
        if not self._current_task or not self._task_start_time:
            return None

        end_time = datetime.now(timezone.utc)
        duration = (end_time - self._task_start_time).total_seconds()

        result = TaskResult(
            task_id=self._current_task.task_id,
            participant_id=participant_id,
            session_id=session_id,
            outcome=outcome,
            start_time=self._task_start_time,
            end_time=end_time,
            duration_seconds=duration,
            assistance_level=assistance_level,
            error_count=error_count,
            observations=observations,
            think_aloud_notes=think_aloud_notes,
        )

        if self._on_task_complete:
            self._on_task_complete(result)

        self._current_task = None
        self._task_start_time = None

        return result

    def analyze_results(self, sessions: List[TaskSession]) -> Dict[str, Any]:
        """Analyze results across multiple sessions."""
        if not sessions:
            return {"error": "No sessions to analyze"}

        # Per-task analysis
        task_stats: Dict[str, Dict[str, Any]] = {}
        for task in self.tasks:
            task_results = [
                r
                for session in sessions
                for r in session.results
                if r.task_id == task.task_id
            ]

            if task_results:
                task_stats[task.task_id] = {
                    "name": task.name,
                    "category": task.category.value,
                    "attempts": len(task_results),
                    "success_rate": (
                        sum(1 for r in task_results if r.success) / len(task_results)
                    )
                    * 100,
                    "unassisted_rate": (
                        sum(1 for r in task_results if r.outcome == TaskOutcome.SUCCESS)
                        / len(task_results)
                    )
                    * 100,
                    "mean_duration": sum(r.duration_seconds for r in task_results)
                    / len(task_results),
                    "expected_duration": task.expected_time_seconds,
                    "mean_efficiency": sum(r.efficiency_ratio for r in task_results)
                    / len(task_results),
                    "total_errors": sum(r.error_count for r in task_results),
                    "needs_improvement": any(
                        r.outcome in (TaskOutcome.FAILURE, TaskOutcome.TIMEOUT)
                        for r in task_results
                    ),
                }

        # Category analysis
        category_stats: Dict[str, Dict[str, Any]] = {}
        for category in TaskCategory:
            cat_results = [
                r
                for session in sessions
                for r in session.results
                if get_task_by_id(r.task_id)
                and get_task_by_id(r.task_id).category == category
            ]

            if cat_results:
                category_stats[category.value] = {
                    "tasks": len([t for t in self.tasks if t.category == category]),
                    "total_attempts": len(cat_results),
                    "success_rate": (
                        sum(1 for r in cat_results if r.success) / len(cat_results)
                    )
                    * 100,
                    "mean_errors": sum(r.error_count for r in cat_results)
                    / len(cat_results),
                }

        # Overall metrics
        all_results = [r for session in sessions for r in session.results]

        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "sessions_analyzed": len(sessions),
            "total_task_attempts": len(all_results),
            "overall_metrics": {
                "mean_success_rate": sum(s.success_rate for s in sessions)
                / len(sessions),
                "mean_unassisted_rate": sum(s.unassisted_rate for s in sessions)
                / len(sessions),
                "mean_efficiency": sum(s.mean_efficiency for s in sessions)
                / len(sessions),
                "total_errors": sum(s.total_errors for s in sessions),
            },
            "task_analysis": task_stats,
            "category_analysis": category_stats,
            "problem_tasks": [
                task_id
                for task_id, stats in task_stats.items()
                if stats["success_rate"] < 80 or stats["mean_efficiency"] < 0.5
            ],
        }

    def generate_report(
        self,
        sessions: List[TaskSession],
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate comprehensive task-based testing report."""
        analysis = self.analyze_results(sessions)

        recommendations = []

        # Generate recommendations for problem tasks
        for task_id in analysis.get("problem_tasks", []):
            task = get_task_by_id(task_id)
            stats = analysis["task_analysis"].get(task_id, {})

            if task:
                rec = {
                    "priority": "P1" if stats.get("success_rate", 100) < 60 else "P2",
                    "task_id": task_id,
                    "task_name": task.name,
                    "category": task.category.value,
                    "success_rate": stats.get("success_rate", 0),
                    "mean_efficiency": stats.get("mean_efficiency", 0),
                    "total_errors": stats.get("total_errors", 0),
                    "recommendation": self._get_task_recommendation(task, stats),
                }
                recommendations.append(rec)

        report = {
            **analysis,
            "recommendations": sorted(recommendations, key=lambda x: x["priority"]),
            "sessions": [s.to_dict() for s in sessions],
        }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, default=str),
                encoding="utf-8",
            )

        return report

    def _get_task_recommendation(
        self,
        task: TaskDefinition,
        stats: Dict[str, Any],
    ) -> str:
        """Generate specific recommendation for a problem task."""
        category = task.category
        success_rate = stats.get("success_rate", 100)
        efficiency = stats.get("mean_efficiency", 1.0)

        if success_rate < 50:
            if category == TaskCategory.NAVIGATION:
                return "Critical: Menu structure needs major simplification"
            elif category == TaskCategory.TUTORIAL:
                return "Critical: Tutorial guidance is unclear or missing"
            elif category == TaskCategory.COMBAT:
                return "Critical: Combat controls or feedback are confusing"
            elif category == TaskCategory.SETTINGS:
                return "Critical: Settings organization needs restructuring"
            elif category == TaskCategory.ACCESSIBILITY:
                return "Critical: Accessibility options are hard to find"
            return "Critical: Major usability redesign required"

        if efficiency < 0.5:
            return f"Task takes too long ({task.expected_time_seconds}s expected, users taking 2x+ longer)"

        if stats.get("total_errors", 0) > len(stats.get("attempts", [1])) * 2:
            return "High error rate suggests unclear affordances or feedback"

        return "Review task flow and consider reducing steps"


def get_protocol_summary() -> Dict[str, Any]:
    """Get summary of the standard task protocol."""
    categories: Dict[str, int] = {}
    difficulties: Dict[str, int] = {}

    for task in STANDARD_TASK_PROTOCOL:
        cat = task.category.value
        diff = task.difficulty.value
        categories[cat] = categories.get(cat, 0) + 1
        difficulties[diff] = difficulties.get(diff, 0) + 1

    total_time = sum(t.expected_time_seconds for t in STANDARD_TASK_PROTOCOL)
    max_time = sum(t.max_time_seconds for t in STANDARD_TASK_PROTOCOL)

    return {
        "total_tasks": len(STANDARD_TASK_PROTOCOL),
        "tasks_by_category": categories,
        "tasks_by_difficulty": difficulties,
        "expected_duration_minutes": total_time / 60,
        "max_duration_minutes": max_time / 60,
        "tasks": [t.to_dict() for t in STANDARD_TASK_PROTOCOL],
    }

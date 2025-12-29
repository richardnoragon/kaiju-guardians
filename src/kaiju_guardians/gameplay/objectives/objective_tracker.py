"""
Objective Tracking System - Cognitive Accessibility (Phase 3.3)

Enhanced objective system providing clear guidance for players,
particularly targeting the 8-15 age group with cognitive accessibility
considerations.

Features:
- Clear, concise objective text with age-appropriate language
- Directional waypoints/indicators with customizable styles
- Objective hierarchy (main vs. optional)
- Progress tracking (visual progress bars)
- Screen reader and accessibility support
- Event-driven architecture for UI integration
- Persistence support for save/load

Target: Zero "I don't know what to do" reports in testing

WCAG Compliance:
- 1.3.1 Info and Relationships (Level A)
- 1.4.1 Use of Color (Level A) - Progress not conveyed by color alone
- 2.4.6 Headings and Labels (Level AA)
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)


# =============================================================================
# Enums and Constants
# =============================================================================


class ObjectiveState(Enum):
    """State of an objective."""

    HIDDEN = auto()  # Not yet discovered
    AVAILABLE = auto()  # Discovered but not started
    ACTIVE = auto()  # Currently being pursued
    IN_PROGRESS = auto()  # Partially completed
    COMPLETED = auto()  # Successfully finished
    FAILED = auto()  # Failed (e.g., time ran out)
    ABANDONED = auto()  # Player chose to abandon


class ObjectiveType(Enum):
    """Type of objective."""

    MAIN = "main"  # Main story/quest objective
    SIDE = "side"  # Optional side objective
    BONUS = "bonus"  # Hidden/bonus objective
    TUTORIAL = "tutorial"  # Tutorial objective
    CHALLENGE = "challenge"  # Timed/skill challenge
    EXPLORATION = "exploration"  # Discovery-based


class ObjectivePriority(Enum):
    """Display priority for objectives."""

    CRITICAL = 1  # Must complete, blocking progression
    HIGH = 2  # Important, should complete
    NORMAL = 3  # Standard priority
    LOW = 4  # Optional, can skip
    HIDDEN = 5  # Not shown in normal list


class ObjectiveCategory(Enum):
    """Categories for organizing objectives."""

    COMBAT = "combat"  # Combat-related objectives
    PUZZLE = "puzzle"  # Puzzle-solving
    EXPLORATION = "exploration"  # Finding/discovering
    COLLECTION = "collection"  # Collecting items
    PROTECTION = "protection"  # Protecting something
    ESCORT = "escort"  # Escorting NPCs
    BOSS = "boss"  # Boss encounters
    STORY = "story"  # Narrative progression


class WaypointStyle(Enum):
    """Visual style for waypoint indicators."""

    ARROW = "arrow"  # Simple directional arrow
    DIAMOND = "diamond"  # Diamond marker
    CIRCLE = "circle"  # Circle marker
    STAR = "star"  # Star marker
    EXCLAMATION = "exclamation"  # Exclamation mark
    QUESTION = "question"  # Question mark (for exploration)
    CUSTOM = "custom"  # Custom icon


class ProgressDisplayMode(Enum):
    """How to display progress to the player."""

    PERCENTAGE = "percentage"  # "75%"
    FRACTION = "fraction"  # "3/4"
    COUNT = "count"  # "3 remaining"
    BAR = "bar"  # Visual progress bar
    CHECKMARKS = "checkmarks"  # List of checkboxes
    HIDDEN = "hidden"  # Don't show progress


class ObjectiveHierarchy(Enum):
    """Hierarchy level in objective tree."""

    ROOT = auto()  # Top-level objective
    CHAPTER = auto()  # Chapter/zone level
    MISSION = auto()  # Mission within chapter
    TASK = auto()  # Task within mission
    SUBTASK = auto()  # Subtask within task


# =============================================================================
# Data Classes
# =============================================================================


@dataclass
class ObjectiveWaypoint:
    """A waypoint indicating objective location or direction."""

    waypoint_id: str
    objective_id: str

    # Position (world coordinates)
    x: float
    y: float
    z: float = 0  # For 3D games

    # Display settings
    style: WaypointStyle = WaypointStyle.DIAMOND
    color: Tuple[int, int, int] = (255, 215, 0)  # Gold
    size: float = 1.0  # Scale multiplier
    pulse: bool = True  # Animated pulse effect

    # Visibility
    is_visible: bool = True
    min_distance: float = 5.0  # Hide when closer than this
    max_distance: float = 1000.0  # Hide when further than this
    fade_start: float = 800.0  # Start fading at this distance

    # Dynamic behavior
    is_dynamic: bool = False  # Follows a moving target
    target_entity_id: Optional[str] = None

    # Accessibility
    screen_reader_direction: str = ""  # e.g., "North-west, 50 meters"

    def get_distance_from(self, px: float, py: float, pz: float = 0) -> float:
        """Calculate distance from a point."""
        dx = self.x - px
        dy = self.y - py
        dz = self.z - pz
        return math.sqrt(dx * dx + dy * dy + dz * dz)

    def get_direction_from(self, px: float, py: float) -> Tuple[str, float]:
        """Get cardinal direction and angle from a point."""
        dx = self.x - px
        dy = self.y - py
        angle = math.degrees(math.atan2(dy, dx))

        # Normalize to 0-360
        if angle < 0:
            angle += 360

        # Convert to cardinal direction
        directions = [
            (337.5, 22.5, "East"),
            (22.5, 67.5, "North-East"),
            (67.5, 112.5, "North"),
            (112.5, 157.5, "North-West"),
            (157.5, 202.5, "West"),
            (202.5, 247.5, "South-West"),
            (247.5, 292.5, "South"),
            (292.5, 337.5, "South-East"),
        ]

        for min_angle, max_angle, direction in directions:
            if min_angle <= angle < max_angle or (
                direction == "East" and (angle >= 337.5 or angle < 22.5)
            ):
                return direction, angle

        return "Unknown", angle

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "waypoint_id": self.waypoint_id,
            "objective_id": self.objective_id,
            "x": self.x,
            "y": self.y,
            "z": self.z,
            "style": self.style.value,
            "color": list(self.color),
            "size": self.size,
            "pulse": self.pulse,
            "is_visible": self.is_visible,
        }


@dataclass
class ObjectiveTask:
    """A sub-task within an objective."""

    task_id: str
    description: str
    is_completed: bool = False
    is_optional: bool = False

    # Progress for multi-step tasks
    current_count: int = 0
    target_count: int = 1

    # Display
    show_count: bool = False  # Show "2/5" style counter

    @property
    def progress(self) -> float:
        """Get completion progress (0.0 to 1.0)."""
        if self.target_count <= 0:
            return 1.0 if self.is_completed else 0.0
        return min(1.0, self.current_count / self.target_count)

    def increment(self, amount: int = 1) -> bool:
        """Increment progress, return True if newly completed."""
        if self.is_completed:
            return False
        self.current_count = min(self.current_count + amount, self.target_count)
        if self.current_count >= self.target_count:
            self.is_completed = True
            return True
        return False


@dataclass
class Objective:
    """Represents a single objective in the game."""

    objective_id: str
    title: str
    description: str

    # Classification
    objective_type: ObjectiveType = ObjectiveType.MAIN
    priority: ObjectivePriority = ObjectivePriority.NORMAL
    category: ObjectiveCategory = ObjectiveCategory.STORY
    hierarchy: ObjectiveHierarchy = ObjectiveHierarchy.MISSION

    # State
    state: ObjectiveState = ObjectiveState.HIDDEN
    started_at: float = 0
    completed_at: float = 0

    # Progress tracking
    tasks: List[ObjectiveTask] = field(default_factory=list)
    current_progress: float = 0  # 0.0 to 1.0
    target_progress: float = 1.0
    progress_display: ProgressDisplayMode = ProgressDisplayMode.BAR

    # Hierarchy
    parent_id: Optional[str] = None
    child_ids: List[str] = field(default_factory=list)

    # Waypoints
    waypoint_ids: List[str] = field(default_factory=list)

    # Display
    short_description: str = ""  # Brief version for HUD
    simplified_text: str = ""  # For younger players
    screen_reader_text: str = ""  # Accessibility
    icon: Optional[str] = None
    color: Tuple[int, int, int] = (255, 255, 255)

    # Rewards preview
    reward_preview: str = ""  # e.g., "50 XP, New Ability"

    # Timing
    time_limit_seconds: float = 0  # 0 = no time limit
    time_remaining: float = 0

    # Flags
    is_tracked: bool = True  # Show in tracked objectives
    is_pinned: bool = False  # Always show at top
    is_secret: bool = False  # Hide until discovered
    show_waypoints: bool = True
    auto_track: bool = True  # Auto-track when active

    # Metrics
    times_viewed: int = 0
    times_hinted: int = 0
    retry_count: int = 0

    def __post_init__(self) -> None:
        """Initialize computed fields."""
        if not self.short_description:
            self.short_description = (
                self.description[:50] + "..."
                if len(self.description) > 50
                else self.description
            )
        if not self.simplified_text:
            self.simplified_text = self.short_description
        if not self.screen_reader_text:
            self.screen_reader_text = f"{self.title}. {self.description}"

    @property
    def is_active(self) -> bool:
        """Check if objective is currently active."""
        return self.state in (ObjectiveState.ACTIVE, ObjectiveState.IN_PROGRESS)

    @property
    def is_completed(self) -> bool:
        """Check if objective is completed."""
        return self.state == ObjectiveState.COMPLETED

    @property
    def is_visible(self) -> bool:
        """Check if objective should be shown to player."""
        return self.state not in (ObjectiveState.HIDDEN, ObjectiveState.ABANDONED)

    @property
    def progress_percentage(self) -> float:
        """Get progress as percentage."""
        if self.target_progress <= 0:
            return 100.0 if self.is_completed else 0.0
        return (self.current_progress / self.target_progress) * 100

    @property
    def has_time_limit(self) -> bool:
        """Check if objective has a time limit."""
        return self.time_limit_seconds > 0

    def get_progress_text(self) -> str:
        """Get formatted progress text based on display mode."""
        if self.progress_display == ProgressDisplayMode.HIDDEN:
            return ""
        elif self.progress_display == ProgressDisplayMode.PERCENTAGE:
            return f"{self.progress_percentage:.0f}%"
        elif self.progress_display == ProgressDisplayMode.FRACTION:
            return f"{int(self.current_progress)}/{int(self.target_progress)}"
        elif self.progress_display == ProgressDisplayMode.COUNT:
            remaining = int(self.target_progress - self.current_progress)
            return f"{remaining} remaining"
        elif self.progress_display == ProgressDisplayMode.BAR:
            filled = int(self.progress_percentage / 10)
            return "█" * filled + "░" * (10 - filled)
        else:
            return ""

    def get_task_progress(self) -> Tuple[int, int]:
        """Get completed tasks count and total tasks count."""
        if not self.tasks:
            return (0, 0)
        completed = sum(1 for t in self.tasks if t.is_completed)
        return (completed, len(self.tasks))

    def update_progress_from_tasks(self) -> None:
        """Update objective progress based on task completion."""
        if not self.tasks:
            return

        # Calculate progress from required (non-optional) tasks
        required_tasks = [t for t in self.tasks if not t.is_optional]
        if not required_tasks:
            required_tasks = self.tasks  # All are optional, use all

        total_progress = sum(t.progress for t in required_tasks)
        self.current_progress = total_progress
        self.target_progress = float(len(required_tasks))

        # Check if all required tasks complete
        if all(t.is_completed for t in required_tasks):
            self.state = ObjectiveState.COMPLETED
            if self.completed_at == 0:
                self.completed_at = time.time()

    def get_duration(self) -> float:
        """Get time spent on this objective."""
        if self.started_at == 0:
            return 0
        end_time = self.completed_at if self.completed_at > 0 else time.time()
        return end_time - self.started_at

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for persistence."""
        return {
            "objective_id": self.objective_id,
            "title": self.title,
            "description": self.description,
            "objective_type": self.objective_type.value,
            "priority": self.priority.value,
            "category": self.category.value,
            "state": self.state.name,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "current_progress": self.current_progress,
            "target_progress": self.target_progress,
            "tasks": [
                {
                    "task_id": t.task_id,
                    "description": t.description,
                    "is_completed": t.is_completed,
                    "current_count": t.current_count,
                    "target_count": t.target_count,
                }
                for t in self.tasks
            ],
            "parent_id": self.parent_id,
            "child_ids": self.child_ids,
            "is_tracked": self.is_tracked,
            "is_pinned": self.is_pinned,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Objective":
        """Deserialize from dictionary."""
        obj = cls(
            objective_id=data["objective_id"],
            title=data["title"],
            description=data["description"],
            objective_type=ObjectiveType(data.get("objective_type", "main")),
            priority=ObjectivePriority(data.get("priority", 3)),
            category=ObjectiveCategory(data.get("category", "story")),
            state=ObjectiveState[data.get("state", "HIDDEN")],
            started_at=data.get("started_at", 0),
            completed_at=data.get("completed_at", 0),
            current_progress=data.get("current_progress", 0),
            target_progress=data.get("target_progress", 1.0),
            parent_id=data.get("parent_id"),
            child_ids=data.get("child_ids", []),
            is_tracked=data.get("is_tracked", True),
            is_pinned=data.get("is_pinned", False),
        )

        # Reconstruct tasks
        for task_data in data.get("tasks", []):
            obj.tasks.append(
                ObjectiveTask(
                    task_id=task_data["task_id"],
                    description=task_data["description"],
                    is_completed=task_data.get("is_completed", False),
                    current_count=task_data.get("current_count", 0),
                    target_count=task_data.get("target_count", 1),
                )
            )

        return obj


@dataclass
class ObjectiveEvent:
    """Event emitted by the objective system."""

    event_type: str
    objective_id: str
    timestamp: float
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize event."""
        return {
            "event_type": self.event_type,
            "objective_id": self.objective_id,
            "timestamp": self.timestamp,
            "details": self.details,
        }


# =============================================================================
# Objective Tracker
# =============================================================================


class ObjectiveTracker:
    """
    Central manager for the objective tracking system.

    Provides:
    - Objective registration and lifecycle management
    - Progress tracking with visual feedback
    - Waypoint management for directional guidance
    - Hierarchical objective organization
    - Event-driven UI integration
    - Accessibility support (screen reader, simplified text)
    - Persistence for save/load functionality

    Target Audience: Ages 8-15
    Success Criteria: Zero "I don't know what to do" reports
    """

    # HUD display limits
    MAX_TRACKED_OBJECTIVES = 3
    MAX_WAYPOINTS_VISIBLE = 5

    def __init__(
        self,
        player_id: str = "default",
        on_event: Optional[Callable[[ObjectiveEvent], None]] = None,
        on_objective_complete: Optional[Callable[[Objective], None]] = None,
        on_waypoint_reached: Optional[Callable[[ObjectiveWaypoint], None]] = None,
    ):
        """Initialize the objective tracker."""
        self._player_id = player_id
        self._on_event = on_event
        self._on_objective_complete = on_objective_complete
        self._on_waypoint_reached = on_waypoint_reached

        # Objectives storage
        self._objectives: Dict[str, Objective] = {}

        # Waypoints storage
        self._waypoints: Dict[str, ObjectiveWaypoint] = {}

        # Tracking
        self._active_objective_id: Optional[str] = None
        self._tracked_objective_ids: List[str] = []

        # Player position for waypoint calculations
        self._player_x: float = 0
        self._player_y: float = 0
        self._player_z: float = 0

        # Settings
        self._waypoints_enabled = True
        self._auto_track_enabled = True
        self._simplified_mode = False  # Use simplified text
        self._show_optional = True

        # Event history
        self._events: List[ObjectiveEvent] = []

        # Statistics
        self._total_completed = 0
        self._total_failed = 0

        logger.info(f"ObjectiveTracker initialized for player: {player_id}")

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def active_objective(self) -> Optional[Objective]:
        """Get the currently active (primary) objective."""
        if self._active_objective_id:
            return self._objectives.get(self._active_objective_id)
        return None

    @property
    def tracked_objectives(self) -> List[Objective]:
        """Get list of currently tracked objectives."""
        return [
            self._objectives[oid]
            for oid in self._tracked_objective_ids
            if oid in self._objectives
        ]

    @property
    def visible_objectives(self) -> List[Objective]:
        """Get all visible objectives for the player."""
        return [o for o in self._objectives.values() if o.is_visible]

    @property
    def visible_waypoints(self) -> List[ObjectiveWaypoint]:
        """Get all visible waypoints."""
        if not self._waypoints_enabled:
            return []
        return [w for w in self._waypoints.values() if w.is_visible]

    @property
    def completed_count(self) -> int:
        """Get count of completed objectives."""
        return sum(1 for o in self._objectives.values() if o.is_completed)

    @property
    def simplified_mode(self) -> bool:
        """Check if simplified text mode is enabled."""
        return self._simplified_mode

    @simplified_mode.setter
    def simplified_mode(self, value: bool) -> None:
        """Set simplified text mode."""
        self._simplified_mode = value
        self._emit_event("settings_changed", "", {"simplified_mode": value})

    # =========================================================================
    # Objective Management
    # =========================================================================

    def register_objective(self, objective: Objective) -> bool:
        """
        Register a new objective.

        Args:
            objective: The objective to register

        Returns:
            True if registered successfully
        """
        if objective.objective_id in self._objectives:
            logger.warning(f"Objective already registered: {objective.objective_id}")
            return False

        self._objectives[objective.objective_id] = objective

        self._emit_event(
            "objective_registered",
            objective.objective_id,
            {"type": objective.objective_type.value},
        )

        logger.info(f"Registered objective: {objective.objective_id}")
        return True

    def unregister_objective(self, objective_id: str) -> bool:
        """Remove an objective from tracking."""
        if objective_id not in self._objectives:
            return False

        # Remove from tracking
        if objective_id in self._tracked_objective_ids:
            self._tracked_objective_ids.remove(objective_id)
        if self._active_objective_id == objective_id:
            self._active_objective_id = None

        # Remove associated waypoints
        for wp_id in list(self._waypoints.keys()):
            if self._waypoints[wp_id].objective_id == objective_id:
                del self._waypoints[wp_id]

        del self._objectives[objective_id]
        self._emit_event("objective_unregistered", objective_id)
        return True

    def get_objective(self, objective_id: str) -> Optional[Objective]:
        """Get an objective by ID."""
        return self._objectives.get(objective_id)

    def get_objectives_by_type(self, objective_type: ObjectiveType) -> List[Objective]:
        """Get all objectives of a specific type."""
        return [
            o for o in self._objectives.values() if o.objective_type == objective_type
        ]

    def get_objectives_by_category(
        self, category: ObjectiveCategory
    ) -> List[Objective]:
        """Get all objectives in a category."""
        return [o for o in self._objectives.values() if o.category == category]

    def get_objectives_by_state(self, state: ObjectiveState) -> List[Objective]:
        """Get all objectives in a specific state."""
        return [o for o in self._objectives.values() if o.state == state]

    def get_child_objectives(self, parent_id: str) -> List[Objective]:
        """Get all child objectives of a parent."""
        parent = self._objectives.get(parent_id)
        if not parent:
            return []
        return [
            self._objectives[cid] for cid in parent.child_ids if cid in self._objectives
        ]

    # =========================================================================
    # Objective Lifecycle
    # =========================================================================

    def discover_objective(self, objective_id: str) -> bool:
        """
        Make a hidden objective available.

        Args:
            objective_id: ID of objective to discover

        Returns:
            True if discovered successfully
        """
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        if objective.state != ObjectiveState.HIDDEN:
            return False

        objective.state = ObjectiveState.AVAILABLE

        self._emit_event(
            "objective_discovered",
            objective_id,
            {"title": objective.title, "type": objective.objective_type.value},
        )

        logger.info(f"Discovered objective: {objective_id}")
        return True

    def activate_objective(self, objective_id: str) -> bool:
        """
        Activate an objective and start tracking.

        Args:
            objective_id: ID of objective to activate

        Returns:
            True if activated successfully
        """
        objective = self._objectives.get(objective_id)
        if not objective:
            logger.error(f"Objective not found: {objective_id}")
            return False

        if objective.state not in (ObjectiveState.AVAILABLE, ObjectiveState.HIDDEN):
            # Already active or completed
            return False

        objective.state = ObjectiveState.ACTIVE
        objective.started_at = time.time()

        # Set as primary active objective if none set
        if self._active_objective_id is None:
            self._active_objective_id = objective_id

        # Auto-track if enabled
        if objective.auto_track and self._auto_track_enabled:
            self.track_objective(objective_id)

        # Initialize time remaining if timed
        if objective.has_time_limit:
            objective.time_remaining = objective.time_limit_seconds

        self._emit_event(
            "objective_activated",
            objective_id,
            {
                "title": objective.title,
                "is_timed": objective.has_time_limit,
            },
        )

        logger.info(f"Activated objective: {objective_id}")
        return True

    def update_progress(
        self,
        objective_id: str,
        progress: Optional[float] = None,
        increment: Optional[float] = None,
        task_id: Optional[str] = None,
    ) -> bool:
        """
        Update objective progress.

        Args:
            objective_id: ID of objective
            progress: Set absolute progress value
            increment: Increment progress by this amount
            task_id: If provided, update specific task

        Returns:
            True if updated successfully
        """
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        if not objective.is_active:
            return False

        old_progress = objective.current_progress

        if task_id:
            # Update specific task
            for task in objective.tasks:
                if task.task_id == task_id:
                    completed = task.increment(1)
                    if completed:
                        self._emit_event(
                            "task_completed",
                            objective_id,
                            {"task_id": task_id, "description": task.description},
                        )
                    objective.update_progress_from_tasks()
                    break
        elif progress is not None:
            objective.current_progress = min(progress, objective.target_progress)
            if objective.current_progress >= objective.target_progress:
                objective.state = ObjectiveState.IN_PROGRESS
        elif increment is not None:
            objective.current_progress = min(
                objective.current_progress + increment,
                objective.target_progress,
            )
            if objective.current_progress >= objective.target_progress:
                objective.state = ObjectiveState.IN_PROGRESS

        # Check for completion
        if objective.current_progress >= objective.target_progress:
            self.complete_objective(objective_id)
            return True

        # Emit progress event
        if objective.current_progress != old_progress:
            self._emit_event(
                "objective_progress",
                objective_id,
                {
                    "old_progress": old_progress,
                    "new_progress": objective.current_progress,
                    "percentage": objective.progress_percentage,
                },
            )

        return True

    def complete_objective(self, objective_id: str, success: bool = True) -> bool:
        """
        Complete an objective.

        Args:
            objective_id: ID of objective to complete
            success: True for completion, False for failure

        Returns:
            True if completed successfully
        """
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        if objective.state == ObjectiveState.COMPLETED:
            return False

        if success:
            objective.state = ObjectiveState.COMPLETED
            objective.completed_at = time.time()
            objective.current_progress = objective.target_progress
            self._total_completed += 1

            self._emit_event(
                "objective_completed",
                objective_id,
                {
                    "title": objective.title,
                    "duration_seconds": objective.get_duration(),
                    "reward_preview": objective.reward_preview,
                },
            )

            if self._on_objective_complete:
                self._on_objective_complete(objective)
        else:
            objective.state = ObjectiveState.FAILED
            objective.completed_at = time.time()
            self._total_failed += 1

            self._emit_event(
                "objective_failed",
                objective_id,
                {
                    "title": objective.title,
                    "duration_seconds": objective.get_duration(),
                },
            )

        # Remove from tracking
        if objective_id in self._tracked_objective_ids:
            self._tracked_objective_ids.remove(objective_id)
        if self._active_objective_id == objective_id:
            self._active_objective_id = None
            # Auto-select next tracked objective
            if self._tracked_objective_ids:
                self._active_objective_id = self._tracked_objective_ids[0]

        # Hide associated waypoints
        for wp_id in objective.waypoint_ids:
            if wp_id in self._waypoints:
                self._waypoints[wp_id].is_visible = False

        logger.info(f"Objective {'completed' if success else 'failed'}: {objective_id}")
        return True

    def abandon_objective(self, objective_id: str) -> bool:
        """Abandon an objective."""
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        if not objective.is_active:
            return False

        objective.state = ObjectiveState.ABANDONED
        objective.completed_at = time.time()

        if objective_id in self._tracked_objective_ids:
            self._tracked_objective_ids.remove(objective_id)
        if self._active_objective_id == objective_id:
            self._active_objective_id = None

        self._emit_event("objective_abandoned", objective_id)
        return True

    def retry_objective(self, objective_id: str) -> bool:
        """Retry a failed objective."""
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        if objective.state != ObjectiveState.FAILED:
            return False

        objective.state = ObjectiveState.AVAILABLE
        objective.current_progress = 0
        objective.completed_at = 0
        objective.retry_count += 1

        # Reset tasks
        for task in objective.tasks:
            task.is_completed = False
            task.current_count = 0

        self._emit_event(
            "objective_retried",
            objective_id,
            {"retry_count": objective.retry_count},
        )

        return self.activate_objective(objective_id)

    # =========================================================================
    # Tracking
    # =========================================================================

    def track_objective(self, objective_id: str) -> bool:
        """Add objective to tracked list."""
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        if objective_id in self._tracked_objective_ids:
            return True

        if len(self._tracked_objective_ids) >= self.MAX_TRACKED_OBJECTIVES:
            # Remove lowest priority
            self._tracked_objective_ids.sort(
                key=lambda oid: self._objectives[oid].priority.value
            )
            self._tracked_objective_ids.pop()

        self._tracked_objective_ids.append(objective_id)
        objective.is_tracked = True

        self._emit_event("objective_tracked", objective_id)
        return True

    def untrack_objective(self, objective_id: str) -> bool:
        """Remove objective from tracked list."""
        if objective_id not in self._tracked_objective_ids:
            return False

        self._tracked_objective_ids.remove(objective_id)
        objective = self._objectives.get(objective_id)
        if objective:
            objective.is_tracked = False

        self._emit_event("objective_untracked", objective_id)
        return True

    def set_primary_objective(self, objective_id: str) -> bool:
        """Set the primary active objective."""
        objective = self._objectives.get(objective_id)
        if not objective or not objective.is_active:
            return False

        self._active_objective_id = objective_id

        # Ensure it's tracked
        self.track_objective(objective_id)

        self._emit_event("primary_objective_set", objective_id)
        return True

    def pin_objective(self, objective_id: str) -> bool:
        """Pin an objective to always show at top."""
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        objective.is_pinned = True
        self._emit_event("objective_pinned", objective_id)
        return True

    def unpin_objective(self, objective_id: str) -> bool:
        """Unpin an objective."""
        objective = self._objectives.get(objective_id)
        if not objective:
            return False

        objective.is_pinned = False
        self._emit_event("objective_unpinned", objective_id)
        return True

    # =========================================================================
    # Waypoint Management
    # =========================================================================

    def add_waypoint(self, waypoint: ObjectiveWaypoint) -> bool:
        """Add a waypoint for an objective."""
        if waypoint.waypoint_id in self._waypoints:
            return False

        objective = self._objectives.get(waypoint.objective_id)
        if not objective:
            logger.error(f"Objective not found for waypoint: {waypoint.objective_id}")
            return False

        self._waypoints[waypoint.waypoint_id] = waypoint
        objective.waypoint_ids.append(waypoint.waypoint_id)

        self._emit_event(
            "waypoint_added",
            waypoint.objective_id,
            {"waypoint_id": waypoint.waypoint_id},
        )
        return True

    def remove_waypoint(self, waypoint_id: str) -> bool:
        """Remove a waypoint."""
        if waypoint_id not in self._waypoints:
            return False

        waypoint = self._waypoints[waypoint_id]
        objective = self._objectives.get(waypoint.objective_id)
        if objective and waypoint_id in objective.waypoint_ids:
            objective.waypoint_ids.remove(waypoint_id)

        del self._waypoints[waypoint_id]
        return True

    def update_waypoint_position(
        self, waypoint_id: str, x: float, y: float, z: float = 0
    ) -> bool:
        """Update waypoint position."""
        waypoint = self._waypoints.get(waypoint_id)
        if not waypoint:
            return False

        waypoint.x = x
        waypoint.y = y
        waypoint.z = z
        return True

    def set_waypoint_visibility(self, waypoint_id: str, visible: bool) -> bool:
        """Set waypoint visibility."""
        waypoint = self._waypoints.get(waypoint_id)
        if not waypoint:
            return False

        waypoint.is_visible = visible
        return True

    def get_waypoint(self, waypoint_id: str) -> Optional[ObjectiveWaypoint]:
        """Get waypoint by ID."""
        return self._waypoints.get(waypoint_id)

    def get_waypoints_for_objective(self, objective_id: str) -> List[ObjectiveWaypoint]:
        """Get all waypoints for an objective."""
        return [
            wp for wp in self._waypoints.values() if wp.objective_id == objective_id
        ]

    def get_nearest_waypoint(self) -> Optional[ObjectiveWaypoint]:
        """Get the nearest visible waypoint to the player."""
        visible = self.visible_waypoints
        if not visible:
            return None

        nearest = None
        nearest_dist = float("inf")

        for wp in visible:
            dist = wp.get_distance_from(self._player_x, self._player_y, self._player_z)
            if dist < nearest_dist:
                nearest = wp
                nearest_dist = dist

        return nearest

    # =========================================================================
    # Update Loop
    # =========================================================================

    def update(self, delta_time: float) -> None:
        """
        Update the objective system.

        Args:
            delta_time: Time since last update in seconds
        """
        # Update timed objectives
        for objective in self._objectives.values():
            if objective.is_active and objective.has_time_limit:
                objective.time_remaining -= delta_time
                if objective.time_remaining <= 0:
                    objective.time_remaining = 0
                    self.complete_objective(objective.objective_id, success=False)

    def update_player_position(self, x: float, y: float, z: float = 0) -> None:
        """Update player position for waypoint calculations."""
        self._player_x = x
        self._player_y = y
        self._player_z = z

        # Check for waypoint proximity
        for wp in self.visible_waypoints:
            dist = wp.get_distance_from(x, y, z)
            if dist <= wp.min_distance:
                wp.is_visible = False
                if self._on_waypoint_reached:
                    self._on_waypoint_reached(wp)
                self._emit_event(
                    "waypoint_reached",
                    wp.objective_id,
                    {"waypoint_id": wp.waypoint_id},
                )

    # =========================================================================
    # Display Helpers
    # =========================================================================

    def get_hud_objectives(self) -> List[Objective]:
        """Get objectives to display on HUD (pinned + tracked)."""
        objectives = []

        # Add pinned objectives first
        for obj in self._objectives.values():
            if obj.is_pinned and obj.is_visible and obj not in objectives:
                objectives.append(obj)

        # Add tracked objectives
        for oid in self._tracked_objective_ids:
            obj = self._objectives.get(oid)
            if obj and obj.is_visible and obj not in objectives:
                objectives.append(obj)

        # Sort by priority
        objectives.sort(key=lambda o: o.priority.value)

        return objectives[: self.MAX_TRACKED_OBJECTIVES]

    def get_objective_text(
        self, objective: Objective, simplified: Optional[bool] = None
    ) -> str:
        """Get appropriate objective text based on mode."""
        use_simplified = simplified if simplified is not None else self._simplified_mode
        if use_simplified and objective.simplified_text:
            return objective.simplified_text
        return objective.description

    def get_waypoint_indicator(self, waypoint: ObjectiveWaypoint) -> Dict[str, Any]:
        """Get waypoint indicator data for UI rendering."""
        distance = waypoint.get_distance_from(
            self._player_x, self._player_y, self._player_z
        )
        direction, angle = waypoint.get_direction_from(self._player_x, self._player_y)

        # Calculate opacity based on distance
        opacity = 1.0
        if distance > waypoint.fade_start:
            fade_range = waypoint.max_distance - waypoint.fade_start
            if fade_range > 0:
                opacity = 1.0 - (distance - waypoint.fade_start) / fade_range

        return {
            "waypoint_id": waypoint.waypoint_id,
            "x": waypoint.x,
            "y": waypoint.y,
            "z": waypoint.z,
            "style": waypoint.style.value,
            "color": waypoint.color,
            "size": waypoint.size,
            "pulse": waypoint.pulse,
            "distance": distance,
            "direction": direction,
            "angle": angle,
            "opacity": max(0, min(1, opacity)),
            "screen_reader_text": f"{direction}, {distance:.0f} meters",
        }

    # =========================================================================
    # Hints and Guidance
    # =========================================================================

    def request_hint(self, objective_id: Optional[str] = None) -> Optional[str]:
        """
        Get a hint for the specified or active objective.

        Args:
            objective_id: Objective to get hint for (or active if None)

        Returns:
            Hint text or None
        """
        obj_id = objective_id or self._active_objective_id
        if not obj_id:
            return None

        objective = self._objectives.get(obj_id)
        if not objective:
            return None

        objective.times_hinted += 1

        # Generate hint based on objective state
        if objective.tasks:
            incomplete_tasks = [t for t in objective.tasks if not t.is_completed]
            if incomplete_tasks:
                task = incomplete_tasks[0]
                self._emit_event(
                    "hint_requested",
                    obj_id,
                    {"task_id": task.task_id},
                )
                return f"Try this: {task.description}"

        # Generic hint with waypoint direction
        waypoints = self.get_waypoints_for_objective(obj_id)
        if waypoints:
            wp = waypoints[0]
            direction, _ = wp.get_direction_from(self._player_x, self._player_y)
            distance = wp.get_distance_from(
                self._player_x, self._player_y, self._player_z
            )
            self._emit_event("hint_requested", obj_id, {"type": "waypoint"})
            return f"Head {direction.lower()}, about {distance:.0f} meters."

        self._emit_event("hint_requested", obj_id, {"type": "generic"})
        return objective.short_description

    # =========================================================================
    # Persistence
    # =========================================================================

    def save_state(self) -> Dict[str, Any]:
        """Serialize tracker state for persistence."""
        return {
            "player_id": self._player_id,
            "objectives": {oid: obj.to_dict() for oid, obj in self._objectives.items()},
            "waypoints": {wid: wp.to_dict() for wid, wp in self._waypoints.items()},
            "active_objective_id": self._active_objective_id,
            "tracked_objective_ids": self._tracked_objective_ids,
            "total_completed": self._total_completed,
            "total_failed": self._total_failed,
            "settings": {
                "waypoints_enabled": self._waypoints_enabled,
                "auto_track_enabled": self._auto_track_enabled,
                "simplified_mode": self._simplified_mode,
                "show_optional": self._show_optional,
            },
        }

    def load_state(self, data: Dict[str, Any]) -> bool:
        """Load tracker state from serialized data."""
        try:
            # Load objectives
            for oid, obj_data in data.get("objectives", {}).items():
                objective = Objective.from_dict(obj_data)
                self._objectives[oid] = objective

            # Load waypoints
            for wid, wp_data in data.get("waypoints", {}).items():
                waypoint = ObjectiveWaypoint(
                    waypoint_id=wp_data["waypoint_id"],
                    objective_id=wp_data["objective_id"],
                    x=wp_data["x"],
                    y=wp_data["y"],
                    z=wp_data.get("z", 0),
                    style=WaypointStyle(wp_data.get("style", "diamond")),
                    is_visible=wp_data.get("is_visible", True),
                )
                self._waypoints[wid] = waypoint

            # Load state
            self._active_objective_id = data.get("active_objective_id")
            self._tracked_objective_ids = data.get("tracked_objective_ids", [])
            self._total_completed = data.get("total_completed", 0)
            self._total_failed = data.get("total_failed", 0)

            # Load settings
            settings = data.get("settings", {})
            self._waypoints_enabled = settings.get("waypoints_enabled", True)
            self._auto_track_enabled = settings.get("auto_track_enabled", True)
            self._simplified_mode = settings.get("simplified_mode", False)
            self._show_optional = settings.get("show_optional", True)

            logger.info(f"Loaded objective tracker state for: {self._player_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to load objective tracker state: {e}")
            return False

    def reset(self) -> None:
        """Reset all objectives and progress."""
        self._objectives.clear()
        self._waypoints.clear()
        self._active_objective_id = None
        self._tracked_objective_ids.clear()
        self._events.clear()
        self._total_completed = 0
        self._total_failed = 0
        self._emit_event("tracker_reset", "")

    # =========================================================================
    # Metrics
    # =========================================================================

    def get_metrics(self) -> Dict[str, Any]:
        """Get objective system metrics."""
        return {
            "player_id": self._player_id,
            "total_objectives": len(self._objectives),
            "completed": self._total_completed,
            "failed": self._total_failed,
            "active": sum(1 for o in self._objectives.values() if o.is_active),
            "tracked_count": len(self._tracked_objective_ids),
            "waypoints_count": len(self._waypoints),
            "visible_waypoints": len(self.visible_waypoints),
            "completion_rate": (
                (
                    self._total_completed
                    / max(1, self._total_completed + self._total_failed)
                )
                * 100
            ),
        }

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get history of objective events."""
        return [e.to_dict() for e in self._events]

    # =========================================================================
    # Private Methods
    # =========================================================================

    def _emit_event(
        self,
        event_type: str,
        objective_id: str,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Emit an objective event."""
        event = ObjectiveEvent(
            event_type=event_type,
            objective_id=objective_id,
            timestamp=time.time(),
            details=details or {},
        )

        self._events.append(event)

        if self._on_event:
            self._on_event(event)

        logger.debug(f"Objective event: {event_type} - {objective_id}")


# =============================================================================
# Factory Functions
# =============================================================================


def create_main_objective(
    objective_id: str,
    title: str,
    description: str,
    tasks: Optional[List[Dict[str, Any]]] = None,
    waypoint_position: Optional[Tuple[float, float, float]] = None,
) -> Tuple[Objective, Optional[ObjectiveWaypoint]]:
    """
    Factory function to create a main story objective with optional waypoint.

    Args:
        objective_id: Unique ID for the objective
        title: Objective title
        description: Full description
        tasks: List of task definitions
        waypoint_position: (x, y, z) tuple for waypoint

    Returns:
        Tuple of (Objective, optional ObjectiveWaypoint)
    """
    objective = Objective(
        objective_id=objective_id,
        title=title,
        description=description,
        objective_type=ObjectiveType.MAIN,
        priority=ObjectivePriority.HIGH,
        category=ObjectiveCategory.STORY,
    )

    if tasks:
        for task_def in tasks:
            objective.tasks.append(
                ObjectiveTask(
                    task_id=task_def.get(
                        "id", f"{objective_id}_task_{len(objective.tasks)}"
                    ),
                    description=task_def.get("description", ""),
                    target_count=task_def.get("target_count", 1),
                    is_optional=task_def.get("optional", False),
                )
            )
        objective.target_progress = float(
            len([t for t in objective.tasks if not t.is_optional])
        )

    waypoint = None
    if waypoint_position:
        waypoint = ObjectiveWaypoint(
            waypoint_id=f"{objective_id}_waypoint",
            objective_id=objective_id,
            x=waypoint_position[0],
            y=waypoint_position[1],
            z=waypoint_position[2] if len(waypoint_position) > 2 else 0,
        )

    return objective, waypoint


def create_tutorial_objective(
    objective_id: str,
    title: str,
    description: str,
    simplified_text: str = "",
) -> Objective:
    """Create a tutorial objective with accessibility focus."""
    return Objective(
        objective_id=objective_id,
        title=title,
        description=description,
        simplified_text=simplified_text or description,
        objective_type=ObjectiveType.TUTORIAL,
        priority=ObjectivePriority.CRITICAL,
        category=ObjectiveCategory.STORY,
        progress_display=ProgressDisplayMode.CHECKMARKS,
    )


def create_optional_objective(
    objective_id: str,
    title: str,
    description: str,
    reward_preview: str = "",
) -> Objective:
    """Create an optional side objective."""
    return Objective(
        objective_id=objective_id,
        title=title,
        description=description,
        objective_type=ObjectiveType.SIDE,
        priority=ObjectivePriority.LOW,
        reward_preview=reward_preview,
        progress_display=ProgressDisplayMode.FRACTION,
    )

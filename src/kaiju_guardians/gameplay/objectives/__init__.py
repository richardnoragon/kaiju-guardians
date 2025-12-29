"""
Objective Tracking System - Cognitive Accessibility (Phase 3.3)

Provides enhanced objective clarity with visual waypoints, progress tracking,
and hierarchical objective organization.

Features:
- Clear, concise objective text
- Directional waypoints/indicators
- Objective hierarchy (main vs. optional)
- Progress tracking (visual progress bars)
- Accessibility support for screen readers
"""

from kaiju_guardians.gameplay.objectives.objective_tracker import (
    Objective,
    ObjectiveCategory,
    ObjectiveEvent,
    ObjectiveHierarchy,
    ObjectivePriority,
    ObjectiveState,
    ObjectiveTracker,
    ObjectiveType,
    ObjectiveWaypoint,
    ProgressDisplayMode,
    WaypointStyle,
)

__all__ = [
    "Objective",
    "ObjectiveCategory",
    "ObjectiveEvent",
    "ObjectiveHierarchy",
    "ObjectivePriority",
    "ObjectiveState",
    "ObjectiveTracker",
    "ObjectiveType",
    "ObjectiveWaypoint",
    "ProgressDisplayMode",
    "WaypointStyle",
]

#!/usr/bin/env python3
"""UX Sprint Manager.

Manages UX iteration sprints for implementing improvements based on
alpha test feedback. Supports:
- Feedback triage by severity and feasibility
- Sprint planning and tracking
- Top 15 improvements implementation
- Regression testing coordination
- Progress reporting

Target: 2-week sprint (Week 19-20)
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import UUID, uuid4

logger = logging.getLogger(__name__)


class SprintPhase(Enum):
    """Phases of the UX iteration sprint."""

    TRIAGE = ("triage", "Feedback Triage", "Reviewing and prioritizing feedback")
    PLANNING = ("planning", "Sprint Planning", "Assigning improvements to developers")
    IMPLEMENTATION = ("implementation", "Implementation", "Active development")
    REVIEW = ("review", "Code Review", "Reviewing implemented changes")
    TESTING = (
        "testing",
        "Regression Testing",
        "Verifying changes don't break existing UX",
    )
    VALIDATION = ("validation", "User Validation", "Quick tests with alpha testers")
    COMPLETE = ("complete", "Complete", "Sprint completed")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]


class ImprovementPriority(Enum):
    """Priority levels for UX improvements."""

    CRITICAL = ("P0", 4, "Must fix - Blocks users")
    HIGH = ("P1", 3, "Should fix - Major impact")
    MEDIUM = ("P2", 2, "Nice to fix - Noticeable impact")
    LOW = ("P3", 1, "Could fix - Minor polish")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def weight(self) -> int:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]


class ImprovementStatus(Enum):
    """Status of a UX improvement."""

    PENDING = ("pending", "Pending Triage")
    TRIAGED = ("triaged", "Triaged")
    PLANNED = ("planned", "Planned for Sprint")
    IN_PROGRESS = ("in_progress", "In Progress")
    IN_REVIEW = ("in_review", "In Review")
    TESTING = ("testing", "Testing")
    VALIDATED = ("validated", "User Validated")
    COMPLETE = ("complete", "Complete")
    DEFERRED = ("deferred", "Deferred")
    WONT_FIX = ("wont_fix", "Won't Fix")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]


class EffortEstimate(Enum):
    """Effort estimates for improvements."""

    XS = ("XS", 0.25, "< 2 hours")
    S = ("S", 0.5, "2-4 hours")
    M = ("M", 1.0, "1 day")
    L = ("L", 2.0, "2-3 days")
    XL = ("XL", 5.0, "1 week")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def days(self) -> float:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]


class ImpactArea(Enum):
    """Areas impacted by improvements."""

    NAVIGATION = ("navigation", "Navigation & Menus")
    ACCESSIBILITY = ("accessibility", "Accessibility")
    PERFORMANCE = ("performance", "Performance")
    VISUAL = ("visual", "Visual Design")
    INTERACTION = ("interaction", "Interaction Design")
    FEEDBACK = ("feedback", "User Feedback/Messaging")
    TUTORIAL = ("tutorial", "Tutorial/Onboarding")
    CONTROLS = ("controls", "Controls/Input")
    AUDIO = ("audio", "Audio/Sound")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]


@dataclass
class UXImprovement:
    """Individual UX improvement item."""

    improvement_id: UUID = field(default_factory=uuid4)

    # From feedback
    source_feedback_ids: List[UUID] = field(default_factory=list)

    # Description
    title: str = ""
    description: str = ""
    rationale: str = ""  # Why this is important

    # Classification
    priority: ImprovementPriority = ImprovementPriority.MEDIUM
    status: ImprovementStatus = ImprovementStatus.PENDING
    impact_areas: Set[ImpactArea] = field(default_factory=set)

    # Scoring
    impact_score: float = 0.0  # From alpha analysis
    user_votes: int = 0  # Number of users who reported this

    # Effort
    effort_estimate: EffortEstimate = EffortEstimate.M

    # Assignment
    assigned_to: str = ""
    assigned_at: Optional[datetime] = None

    # Progress
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Implementation
    related_files: List[str] = field(default_factory=list)
    pr_number: str = ""

    # Testing
    regression_test_ids: List[str] = field(default_factory=list)
    validation_notes: str = ""
    validated_by: List[str] = field(default_factory=list)

    # Notes
    triage_notes: str = ""
    implementation_notes: str = ""

    # Timestamps
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def update_status(self, status: ImprovementStatus) -> None:
        """Update the status with timestamp."""
        self.status = status
        self.updated_at = datetime.now(timezone.utc)

        if status == ImprovementStatus.IN_PROGRESS and not self.started_at:
            self.started_at = datetime.now(timezone.utc)
        elif status == ImprovementStatus.COMPLETE:
            self.completed_at = datetime.now(timezone.utc)

    def assign(self, developer: str) -> None:
        """Assign improvement to a developer."""
        self.assigned_to = developer
        self.assigned_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)

    def add_impact_area(self, area: ImpactArea) -> None:
        """Add an impact area."""
        self.impact_areas.add(area)

    def calculate_priority_score(self) -> float:
        """Calculate overall priority score."""
        score = self.priority.weight * 25  # 0-100 from priority
        score += min(self.user_votes * 5, 25)  # Up to 25 from votes
        score += min(self.impact_score * 0.25, 25)  # Up to 25 from impact

        # Accessibility boost
        if ImpactArea.ACCESSIBILITY in self.impact_areas:
            score += 10

        return min(score, 100)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "improvement_id": str(self.improvement_id),
            "source_feedback_ids": [str(fid) for fid in self.source_feedback_ids],
            "title": self.title,
            "description": self.description,
            "rationale": self.rationale,
            "priority": self.priority.code,
            "priority_label": self.priority.description,
            "status": self.status.code,
            "status_label": self.status.label,
            "impact_areas": [a.code for a in self.impact_areas],
            "impact_score": self.impact_score,
            "user_votes": self.user_votes,
            "effort_estimate": self.effort_estimate.code,
            "effort_days": self.effort_estimate.days,
            "assigned_to": self.assigned_to,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": (
                self.completed_at.isoformat() if self.completed_at else None
            ),
            "related_files": self.related_files,
            "pr_number": self.pr_number,
            "regression_test_ids": self.regression_test_ids,
            "validation_notes": self.validation_notes,
            "validated_by": self.validated_by,
            "triage_notes": self.triage_notes,
            "implementation_notes": self.implementation_notes,
            "priority_score": self.calculate_priority_score(),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


@dataclass
class SprintConfig:
    """Configuration for a UX iteration sprint."""

    sprint_id: str = ""
    name: str = "UX Iteration Sprint"

    # Duration
    start_date: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    end_date: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc) + timedelta(days=14)
    )

    # Phase schedule (day numbers)
    triage_days: Tuple[int, int] = (1, 2)  # Days 1-2
    planning_days: Tuple[int, int] = (2, 3)  # Days 2-3
    implementation_days: Tuple[int, int] = (3, 10)  # Days 3-10
    review_days: Tuple[int, int] = (8, 11)  # Days 8-11
    testing_days: Tuple[int, int] = (10, 13)  # Days 10-13
    validation_days: Tuple[int, int] = (12, 14)  # Days 12-14

    # Capacity
    total_developer_days: float = 20.0  # 2 developers * 10 days
    target_improvements: int = 15

    # Team
    developers: List[str] = field(default_factory=list)
    testers: List[str] = field(default_factory=list)


class UXSprintManager:
    """Manager for UX iteration sprints."""

    def __init__(
        self,
        data_dir: Optional[Path] = None,
    ):
        self.data_dir = data_dir or Path("reports/ux/iteration_sprint")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._improvements: Dict[UUID, UXImprovement] = {}
        self._current_sprint: Optional[SprintConfig] = None
        self._current_phase: SprintPhase = SprintPhase.TRIAGE

        self._load_data()

    def _load_data(self) -> None:
        """Load sprint data."""
        improvements_file = self.data_dir / "improvements.json"
        if improvements_file.exists():
            try:
                data = json.loads(improvements_file.read_text(encoding="utf-8"))
                for imp_data in data.get("improvements", []):
                    improvement = self._dict_to_improvement(imp_data)
                    self._improvements[improvement.improvement_id] = improvement
                logger.info(f"Loaded {len(self._improvements)} improvements")
            except Exception as e:
                logger.error(f"Error loading improvements: {e}")

        sprint_file = self.data_dir / "current_sprint.json"
        if sprint_file.exists():
            try:
                data = json.loads(sprint_file.read_text(encoding="utf-8"))
                self._current_sprint = SprintConfig(
                    sprint_id=data.get("sprint_id", ""),
                    name=data.get("name", ""),
                    total_developer_days=data.get("total_developer_days", 20.0),
                    target_improvements=data.get("target_improvements", 15),
                    developers=data.get("developers", []),
                    testers=data.get("testers", []),
                )
                if data.get("start_date"):
                    self._current_sprint.start_date = datetime.fromisoformat(
                        data["start_date"]
                    )
                if data.get("end_date"):
                    self._current_sprint.end_date = datetime.fromisoformat(
                        data["end_date"]
                    )
            except Exception as e:
                logger.error(f"Error loading sprint config: {e}")

    def _dict_to_improvement(self, data: Dict[str, Any]) -> UXImprovement:
        """Convert dictionary to UXImprovement."""
        improvement = UXImprovement(
            improvement_id=UUID(data.get("improvement_id", str(uuid4()))),
            title=data.get("title", ""),
            description=data.get("description", ""),
            rationale=data.get("rationale", ""),
            impact_score=data.get("impact_score", 0.0),
            user_votes=data.get("user_votes", 0),
            assigned_to=data.get("assigned_to", ""),
            related_files=data.get("related_files", []),
            pr_number=data.get("pr_number", ""),
            regression_test_ids=data.get("regression_test_ids", []),
            validation_notes=data.get("validation_notes", ""),
            validated_by=data.get("validated_by", []),
            triage_notes=data.get("triage_notes", ""),
            implementation_notes=data.get("implementation_notes", ""),
        )

        # Parse enums
        for pri in ImprovementPriority:
            if pri.code == data.get("priority"):
                improvement.priority = pri
                break

        for status in ImprovementStatus:
            if status.code == data.get("status"):
                improvement.status = status
                break

        for effort in EffortEstimate:
            if effort.code == data.get("effort_estimate"):
                improvement.effort_estimate = effort
                break

        # Parse impact areas
        for area_code in data.get("impact_areas", []):
            for area in ImpactArea:
                if area.code == area_code:
                    improvement.impact_areas.add(area)
                    break

        # Parse source feedback IDs
        for fid in data.get("source_feedback_ids", []):
            improvement.source_feedback_ids.append(UUID(fid))

        return improvement

    def _save_data(self) -> None:
        """Save sprint data."""
        improvements_file = self.data_dir / "improvements.json"
        data = {
            "version": "1.0",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "improvements": [imp.to_dict() for imp in self._improvements.values()],
        }
        improvements_file.write_text(
            json.dumps(data, indent=2, default=str),
            encoding="utf-8",
        )

        if self._current_sprint:
            sprint_file = self.data_dir / "current_sprint.json"
            sprint_data = {
                "sprint_id": self._current_sprint.sprint_id,
                "name": self._current_sprint.name,
                "start_date": self._current_sprint.start_date.isoformat(),
                "end_date": self._current_sprint.end_date.isoformat(),
                "total_developer_days": self._current_sprint.total_developer_days,
                "target_improvements": self._current_sprint.target_improvements,
                "developers": self._current_sprint.developers,
                "testers": self._current_sprint.testers,
                "current_phase": self._current_phase.code,
            }
            sprint_file.write_text(
                json.dumps(sprint_data, indent=2),
                encoding="utf-8",
            )

    def create_sprint(
        self,
        name: str = "UX Iteration Sprint",
        start_date: Optional[datetime] = None,
        duration_days: int = 14,
        developers: Optional[List[str]] = None,
        testers: Optional[List[str]] = None,
    ) -> SprintConfig:
        """Create a new UX iteration sprint."""
        start = start_date or datetime.now(timezone.utc)

        self._current_sprint = SprintConfig(
            sprint_id=f"ux-sprint-{start.strftime('%Y%m%d')}",
            name=name,
            start_date=start,
            end_date=start + timedelta(days=duration_days),
            developers=developers or [],
            testers=testers or [],
        )

        self._current_phase = SprintPhase.TRIAGE
        self._save_data()

        logger.info(f"Created sprint: {self._current_sprint.sprint_id}")
        return self._current_sprint

    def import_from_alpha_analysis(
        self,
        top_improvements: List[Dict[str, Any]],
    ) -> List[UXImprovement]:
        """Import improvements from alpha analysis top 15 list."""
        imported = []

        for item in top_improvements:
            improvement = UXImprovement(
                title=item.get("title", ""),
                description=item.get("description", ""),
                impact_score=item.get("impact_score", 0.0),
                user_votes=item.get("upvotes", 0),
            )

            # Set priority from analysis
            priority_code = item.get("priority", "P2")
            for pri in ImprovementPriority:
                if pri.code == priority_code:
                    improvement.priority = pri
                    break

            # Set effort estimate
            effort_str = item.get("estimated_effort", "M")
            if "S" in effort_str:
                improvement.effort_estimate = EffortEstimate.S
            elif "L" in effort_str and "XL" not in effort_str:
                improvement.effort_estimate = EffortEstimate.L
            else:
                improvement.effort_estimate = EffortEstimate.M

            # Detect impact areas from category
            category = item.get("category", "").lower()
            if "accessibility" in category:
                improvement.add_impact_area(ImpactArea.ACCESSIBILITY)
            if "navigation" in category or "menu" in category:
                improvement.add_impact_area(ImpactArea.NAVIGATION)
            if "tutorial" in category:
                improvement.add_impact_area(ImpactArea.TUTORIAL)

            self._improvements[improvement.improvement_id] = improvement
            imported.append(improvement)

        self._save_data()
        logger.info(f"Imported {len(imported)} improvements from alpha analysis")

        return imported

    def triage_improvement(
        self,
        improvement_id: UUID,
        priority: ImprovementPriority,
        effort: EffortEstimate,
        impact_areas: List[ImpactArea],
        notes: str = "",
        status: ImprovementStatus = ImprovementStatus.TRIAGED,
    ) -> Optional[UXImprovement]:
        """Triage an improvement with priority and effort."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.priority = priority
        improvement.effort_estimate = effort
        improvement.impact_areas = set(impact_areas)
        improvement.triage_notes = notes
        improvement.update_status(status)

        self._save_data()
        return improvement

    def plan_improvement(
        self,
        improvement_id: UUID,
        assigned_to: str,
    ) -> Optional[UXImprovement]:
        """Plan an improvement for the sprint."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.assign(assigned_to)
        improvement.update_status(ImprovementStatus.PLANNED)

        self._save_data()
        return improvement

    def start_improvement(
        self,
        improvement_id: UUID,
    ) -> Optional[UXImprovement]:
        """Start working on an improvement."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.update_status(ImprovementStatus.IN_PROGRESS)

        self._save_data()
        return improvement

    def complete_implementation(
        self,
        improvement_id: UUID,
        related_files: List[str],
        pr_number: str = "",
        notes: str = "",
    ) -> Optional[UXImprovement]:
        """Mark implementation complete and ready for review."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.related_files = related_files
        improvement.pr_number = pr_number
        improvement.implementation_notes = notes
        improvement.update_status(ImprovementStatus.IN_REVIEW)

        self._save_data()
        return improvement

    def add_regression_tests(
        self,
        improvement_id: UUID,
        test_ids: List[str],
    ) -> Optional[UXImprovement]:
        """Add regression test IDs for an improvement."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.regression_test_ids.extend(test_ids)
        improvement.update_status(ImprovementStatus.TESTING)

        self._save_data()
        return improvement

    def validate_improvement(
        self,
        improvement_id: UUID,
        validated_by: List[str],
        notes: str = "",
    ) -> Optional[UXImprovement]:
        """Mark improvement as validated by users."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.validated_by = validated_by
        improvement.validation_notes = notes
        improvement.update_status(ImprovementStatus.VALIDATED)

        self._save_data()
        return improvement

    def complete_improvement(
        self,
        improvement_id: UUID,
    ) -> Optional[UXImprovement]:
        """Mark improvement as complete."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.update_status(ImprovementStatus.COMPLETE)

        self._save_data()
        return improvement

    def defer_improvement(
        self,
        improvement_id: UUID,
        reason: str = "",
    ) -> Optional[UXImprovement]:
        """Defer improvement to future sprint."""
        improvement = self._improvements.get(improvement_id)
        if not improvement:
            return None

        improvement.triage_notes = f"DEFERRED: {reason}"
        improvement.update_status(ImprovementStatus.DEFERRED)

        self._save_data()
        return improvement

    def get_prioritized_list(self) -> List[UXImprovement]:
        """Get improvements sorted by priority score."""
        improvements = list(self._improvements.values())
        improvements.sort(key=lambda x: x.calculate_priority_score(), reverse=True)
        return improvements

    def get_by_status(self, status: ImprovementStatus) -> List[UXImprovement]:
        """Get improvements by status."""
        return [imp for imp in self._improvements.values() if imp.status == status]

    def get_by_assignee(self, assignee: str) -> List[UXImprovement]:
        """Get improvements assigned to a developer."""
        return [
            imp for imp in self._improvements.values() if imp.assigned_to == assignee
        ]

    def get_sprint_capacity_usage(self) -> Dict[str, Any]:
        """Calculate sprint capacity usage."""
        if not self._current_sprint:
            return {"error": "No active sprint"}

        planned = [
            imp
            for imp in self._improvements.values()
            if imp.status
            not in [
                ImprovementStatus.PENDING,
                ImprovementStatus.DEFERRED,
                ImprovementStatus.WONT_FIX,
            ]
        ]

        total_days = sum(imp.effort_estimate.days for imp in planned)
        capacity = self._current_sprint.total_developer_days

        return {
            "total_capacity_days": capacity,
            "planned_days": total_days,
            "remaining_days": capacity - total_days,
            "utilization_percent": (total_days / capacity * 100) if capacity > 0 else 0,
            "planned_count": len(planned),
            "target_count": self._current_sprint.target_improvements,
        }

    def get_sprint_progress(self) -> Dict[str, Any]:
        """Get overall sprint progress."""
        all_improvements = list(self._improvements.values())

        # Count by status
        status_counts = {}
        for status in ImprovementStatus:
            status_counts[status.code] = len(
                [imp for imp in all_improvements if imp.status == status]
            )

        # Calculate completion
        complete = status_counts.get("complete", 0)
        validated = status_counts.get("validated", 0)
        in_progress = status_counts.get("in_progress", 0) + status_counts.get(
            "in_review", 0
        )
        total = len(
            [
                imp
                for imp in all_improvements
                if imp.status
                not in [ImprovementStatus.DEFERRED, ImprovementStatus.WONT_FIX]
            ]
        )

        completion_rate = ((complete + validated) / total * 100) if total > 0 else 0

        return {
            "total_improvements": len(all_improvements),
            "active_improvements": total,
            "status_breakdown": status_counts,
            "complete": complete,
            "validated": validated,
            "in_progress": in_progress,
            "completion_rate": completion_rate,
            "current_phase": self._current_phase.label,
        }

    def get_developer_workload(self) -> Dict[str, Dict[str, Any]]:
        """Get workload breakdown by developer."""
        workload: Dict[str, Dict[str, Any]] = {}

        for imp in self._improvements.values():
            if not imp.assigned_to:
                continue

            dev = imp.assigned_to
            if dev not in workload:
                workload[dev] = {
                    "assigned_count": 0,
                    "total_days": 0.0,
                    "complete": 0,
                    "in_progress": 0,
                    "improvements": [],
                }

            workload[dev]["assigned_count"] += 1
            workload[dev]["total_days"] += imp.effort_estimate.days
            workload[dev]["improvements"].append(imp.title)

            if imp.status == ImprovementStatus.COMPLETE:
                workload[dev]["complete"] += 1
            elif imp.status == ImprovementStatus.IN_PROGRESS:
                workload[dev]["in_progress"] += 1

        return workload

    def export_sprint_board(self, output_path: Optional[Path] = None) -> str:
        """Export sprint board as markdown."""
        lines = [
            "# UX Iteration Sprint Board",
            "",
            f"**Sprint**: {self._current_sprint.name if self._current_sprint else 'N/A'}",
            f"**Phase**: {self._current_phase.label}",
            f"**Updated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            "",
        ]

        # Progress summary
        progress = self.get_sprint_progress()
        lines.extend(
            [
                "## Progress Summary",
                "",
                f"- **Total Improvements**: {progress['active_improvements']}",
                f"- **Completed**: {progress['complete']} ({progress['completion_rate']:.1f}%)",
                f"- **In Progress**: {progress['in_progress']}",
                "",
            ]
        )

        # Capacity
        capacity = self.get_sprint_capacity_usage()
        if "error" not in capacity:
            lines.extend(
                [
                    "## Capacity",
                    "",
                    f"- **Capacity**: {capacity['total_capacity_days']:.1f} dev-days",
                    f"- **Planned**: {capacity['planned_days']:.1f} dev-days ({capacity['utilization_percent']:.1f}%)",
                    f"- **Remaining**: {capacity['remaining_days']:.1f} dev-days",
                    "",
                ]
            )

        # Board columns
        columns = [
            ("To Do", [ImprovementStatus.TRIAGED, ImprovementStatus.PLANNED]),
            ("In Progress", [ImprovementStatus.IN_PROGRESS]),
            ("Review", [ImprovementStatus.IN_REVIEW]),
            ("Testing", [ImprovementStatus.TESTING]),
            ("Validated", [ImprovementStatus.VALIDATED]),
            ("Done", [ImprovementStatus.COMPLETE]),
        ]

        for col_name, statuses in columns:
            items = [
                imp for imp in self._improvements.values() if imp.status in statuses
            ]

            if not items:
                continue

            lines.extend(
                [
                    f"## {col_name} ({len(items)})",
                    "",
                ]
            )

            for imp in sorted(
                items, key=lambda x: x.calculate_priority_score(), reverse=True
            ):
                assignee = f" @{imp.assigned_to}" if imp.assigned_to else ""
                lines.append(f"- **[{imp.priority.code}]** {imp.title}{assignee}")

            lines.append("")

        # Deferred
        deferred = self.get_by_status(ImprovementStatus.DEFERRED)
        if deferred:
            lines.extend(
                [
                    "## Deferred",
                    "",
                ]
            )
            for imp in deferred:
                lines.append(f"- {imp.title}: {imp.triage_notes}")
            lines.append("")

        markdown = "\n".join(lines)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(markdown, encoding="utf-8")

        return markdown

    def export_regression_test_list(self, output_path: Optional[Path] = None) -> str:
        """Export list of regression tests needed."""
        lines = [
            "# UX Regression Test Checklist",
            "",
            f"**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            "",
            "## Tests by Improvement",
            "",
        ]

        # Get improvements that need testing
        testable = [
            imp
            for imp in self._improvements.values()
            if imp.status
            in [
                ImprovementStatus.IN_REVIEW,
                ImprovementStatus.TESTING,
                ImprovementStatus.VALIDATED,
                ImprovementStatus.COMPLETE,
            ]
        ]

        for imp in testable:
            lines.extend(
                [
                    f"### {imp.title}",
                    "",
                    f"- **Priority**: {imp.priority.code}",
                    f"- **Impact Areas**: {', '.join(a.label for a in imp.impact_areas) or 'N/A'}",
                    f"- **Files Changed**: {', '.join(imp.related_files) or 'N/A'}",
                    "",
                    "**Regression Tests:**",
                    "",
                ]
            )

            if imp.regression_test_ids:
                for test_id in imp.regression_test_ids:
                    lines.append(f"- [ ] {test_id}")
            else:
                lines.append("- [ ] _No tests defined yet_")

            lines.append("")

        markdown = "\n".join(lines)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(markdown, encoding="utf-8")

        return markdown

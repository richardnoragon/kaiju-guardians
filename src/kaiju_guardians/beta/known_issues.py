"""
Known Issues Tracker - Reduce Duplicate Bug Reports

Tracks known issues to help testers identify if their bug
is already reported, reducing duplicate submissions.

Features:
- Issue categorization and severity
- Search and filtering
- Status tracking (open, in-progress, fixed, wont-fix)
- Workaround documentation
- Version-based filtering
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import UUID, uuid4

LOGGER = logging.getLogger(__name__)


class IssueStatus(str, Enum):
    """Status of a known issue."""

    OPEN = "open"  # Acknowledged but not fixed
    IN_PROGRESS = "in_progress"  # Being worked on
    FIXED = "fixed"  # Fixed in latest build
    WONT_FIX = "wont_fix"  # Not going to fix
    DUPLICATE = "duplicate"  # Duplicate of another issue
    CANNOT_REPRODUCE = "cannot_reproduce"  # Unable to reproduce


class IssueSeverity(str, Enum):
    """Severity of a known issue."""

    CRITICAL = "critical"  # Game-breaking
    MAJOR = "major"  # Significant impact
    MINOR = "minor"  # Minor inconvenience
    COSMETIC = "cosmetic"  # Visual only


class IssueCategory(str, Enum):
    """Category of a known issue."""

    CRASH = "crash"
    GAMEPLAY = "gameplay"
    UI_UX = "ui_ux"
    AUDIO = "audio"
    VISUAL = "visual"
    PERFORMANCE = "performance"
    CONTROLS = "controls"
    ACCESSIBILITY = "accessibility"
    LOCALIZATION = "localization"
    MULTIPLAYER = "multiplayer"
    SAVE_LOAD = "save_load"
    OTHER = "other"


@dataclass(slots=True)
class KnownIssue:
    """A known issue in the beta."""

    issue_id: UUID
    title: str
    description: str
    category: IssueCategory
    severity: IssueSeverity
    status: IssueStatus
    affected_versions: List[str]  # e.g., ["0.9.0", "0.9.1"]
    fixed_in_version: Optional[str] = None
    workaround: Optional[str] = None
    related_issues: List[UUID] = field(default_factory=list)
    keywords: Set[str] = field(default_factory=set)
    reported_count: int = 1  # Number of times this was reported
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    internal_ticket: Optional[str] = None  # e.g., "JIRA-1234"

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "issue_id": str(self.issue_id),
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "severity": self.severity.value,
            "status": self.status.value,
            "affected_versions": self.affected_versions,
            "fixed_in_version": self.fixed_in_version,
            "workaround": self.workaround,
            "related_issues": [str(i) for i in self.related_issues],
            "keywords": list(self.keywords),
            "reported_count": self.reported_count,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "internal_ticket": self.internal_ticket,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KnownIssue":
        """Create from dictionary."""
        return cls(
            issue_id=UUID(data["issue_id"]),
            title=data["title"],
            description=data["description"],
            category=IssueCategory(data["category"]),
            severity=IssueSeverity(data["severity"]),
            status=IssueStatus(data["status"]),
            affected_versions=data["affected_versions"],
            fixed_in_version=data.get("fixed_in_version"),
            workaround=data.get("workaround"),
            related_issues=[UUID(i) for i in data.get("related_issues", [])],
            keywords=set(data.get("keywords", [])),
            reported_count=data.get("reported_count", 1),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            internal_ticket=data.get("internal_ticket"),
        )

    def matches_query(self, query: str) -> bool:
        """Check if issue matches a search query."""
        query_lower = query.lower()

        if query_lower in self.title.lower():
            return True
        if query_lower in self.description.lower():
            return True
        for keyword in self.keywords:
            if query_lower in keyword.lower():
                return True

        return False

    def is_active(self) -> bool:
        """Check if issue is still active (not fixed)."""
        return self.status not in {IssueStatus.FIXED, IssueStatus.WONT_FIX}

    def affects_version(self, version: str) -> bool:
        """Check if issue affects a specific version."""
        if self.fixed_in_version and version >= self.fixed_in_version:
            return False
        return version in self.affected_versions or not self.affected_versions


@dataclass(slots=True)
class IssueSearchResult:
    """Result from searching known issues."""

    issue: KnownIssue
    relevance_score: float  # 0.0-1.0
    match_reason: str  # Why this matched


class KnownIssuesTracker:
    """
    Tracks known issues for the beta testing portal.

    Features:
    - Add/update/remove issues
    - Search by keywords, category, severity
    - Filter by version, status
    - Suggest similar issues to reduce duplicates
    - Import/export for portal sync
    """

    def __init__(
        self,
        storage_path: Optional[Path | str] = None,
        current_version: str = "0.0.0",
    ) -> None:
        self._storage_path = Path(storage_path) if storage_path else None
        self._current_version = current_version
        self._issues: Dict[UUID, KnownIssue] = {}
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []

        if self._storage_path:
            self._storage_path.mkdir(parents=True, exist_ok=True)
            self._load_from_storage()

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for tracker events."""
        self._event_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    # ------------------------------------------------------------------
    # Issue Management
    # ------------------------------------------------------------------

    def add_issue(self, issue: KnownIssue) -> None:
        """Add a new known issue."""
        self._issues[issue.issue_id] = issue
        self._save_to_storage()

        self._emit_event(
            "known_issue_added",
            {
                "issue_id": str(issue.issue_id),
                "title": issue.title,
                "severity": issue.severity.value,
            },
        )

    def update_issue(
        self,
        issue_id: UUID,
        **updates: Any,
    ) -> Optional[KnownIssue]:
        """Update an existing issue."""
        issue = self._issues.get(issue_id)
        if not issue:
            return None

        for key, value in updates.items():
            if hasattr(issue, key):
                setattr(issue, key, value)

        issue.updated_at = datetime.now(timezone.utc)
        self._save_to_storage()

        self._emit_event(
            "known_issue_updated",
            {
                "issue_id": str(issue_id),
                "updates": list(updates.keys()),
            },
        )

        return issue

    def remove_issue(self, issue_id: UUID) -> bool:
        """Remove an issue from tracking."""
        if issue_id in self._issues:
            del self._issues[issue_id]
            self._save_to_storage()

            self._emit_event(
                "known_issue_removed",
                {
                    "issue_id": str(issue_id),
                },
            )
            return True
        return False

    def get_issue(self, issue_id: UUID) -> Optional[KnownIssue]:
        """Get a specific issue by ID."""
        return self._issues.get(issue_id)

    def increment_report_count(self, issue_id: UUID) -> int:
        """Increment the report count for an issue."""
        issue = self._issues.get(issue_id)
        if issue:
            issue.reported_count += 1
            issue.updated_at = datetime.now(timezone.utc)
            self._save_to_storage()
            return issue.reported_count
        return 0

    # ------------------------------------------------------------------
    # Search and Filter
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        max_results: int = 10,
    ) -> List[IssueSearchResult]:
        """Search issues by query string."""
        results: List[IssueSearchResult] = []
        query_lower = query.lower()

        for issue in self._issues.values():
            score = 0.0
            reason = ""

            # Title match (highest weight)
            if query_lower in issue.title.lower():
                score = 0.9
                reason = "title match"
            # Keyword match
            elif any(query_lower in kw.lower() for kw in issue.keywords):
                score = 0.7
                reason = "keyword match"
            # Description match
            elif query_lower in issue.description.lower():
                score = 0.5
                reason = "description match"

            if score > 0:
                results.append(
                    IssueSearchResult(
                        issue=issue,
                        relevance_score=score,
                        match_reason=reason,
                    )
                )

        # Sort by relevance
        results.sort(key=lambda r: r.relevance_score, reverse=True)
        return results[:max_results]

    def get_all_issues(
        self,
        include_fixed: bool = False,
    ) -> List[KnownIssue]:
        """Get all tracked issues."""
        issues = list(self._issues.values())
        if not include_fixed:
            issues = [i for i in issues if i.is_active()]
        return sorted(issues, key=lambda i: i.created_at, reverse=True)

    def get_issues_by_status(
        self,
        status: IssueStatus,
    ) -> List[KnownIssue]:
        """Get issues with a specific status."""
        return [i for i in self._issues.values() if i.status == status]

    def get_issues_by_category(
        self,
        category: IssueCategory,
    ) -> List[KnownIssue]:
        """Get issues in a specific category."""
        return [i for i in self._issues.values() if i.category == category]

    def get_issues_by_severity(
        self,
        severity: IssueSeverity,
    ) -> List[KnownIssue]:
        """Get issues with a specific severity."""
        return [i for i in self._issues.values() if i.severity == severity]

    def get_issues_for_version(
        self,
        version: str,
    ) -> List[KnownIssue]:
        """Get issues affecting a specific version."""
        return [i for i in self._issues.values() if i.affects_version(version)]

    def get_critical_issues(self) -> List[KnownIssue]:
        """Get all critical open issues."""
        return [
            i
            for i in self._issues.values()
            if i.severity == IssueSeverity.CRITICAL and i.is_active()
        ]

    # ------------------------------------------------------------------
    # Duplicate Detection
    # ------------------------------------------------------------------

    def find_similar_issues(
        self,
        title: str,
        description: str,
        threshold: float = 0.5,
    ) -> List[IssueSearchResult]:
        """Find issues similar to the given title/description."""
        results: List[IssueSearchResult] = []

        # Simple word overlap comparison
        input_words = set(title.lower().split() + description.lower().split())
        input_words -= {"the", "a", "an", "is", "are", "was", "were", "i", "my"}

        for issue in self._issues.values():
            issue_words = set(
                issue.title.lower().split() + issue.description.lower().split()
            )
            issue_words -= {"the", "a", "an", "is", "are", "was", "were", "i", "my"}

            if not input_words or not issue_words:
                continue

            overlap = len(input_words & issue_words)
            union = len(input_words | issue_words)
            similarity = overlap / union if union > 0 else 0

            if similarity >= threshold:
                results.append(
                    IssueSearchResult(
                        issue=issue,
                        relevance_score=similarity,
                        match_reason=f"word similarity: {similarity:.0%}",
                    )
                )

        results.sort(key=lambda r: r.relevance_score, reverse=True)
        return results[:5]

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get issue tracking statistics."""
        issues = list(self._issues.values())

        by_status: Dict[str, int] = {}
        by_category: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}

        for issue in issues:
            by_status[issue.status.value] = by_status.get(issue.status.value, 0) + 1
            by_category[issue.category.value] = (
                by_category.get(issue.category.value, 0) + 1
            )
            by_severity[issue.severity.value] = (
                by_severity.get(issue.severity.value, 0) + 1
            )

        return {
            "total_issues": len(issues),
            "active_issues": sum(1 for i in issues if i.is_active()),
            "critical_open": sum(
                1
                for i in issues
                if i.severity == IssueSeverity.CRITICAL and i.is_active()
            ),
            "by_status": by_status,
            "by_category": by_category,
            "by_severity": by_severity,
            "most_reported": (
                max(issues, key=lambda i: i.reported_count).to_dict()
                if issues
                else None
            ),
        }

    # ------------------------------------------------------------------
    # Import/Export
    # ------------------------------------------------------------------

    def export_to_dict(self) -> Dict[str, Any]:
        """Export all issues to dictionary."""
        return {
            "version": "1.0",
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "current_version": self._current_version,
            "issues": [i.to_dict() for i in self._issues.values()],
        }

    def import_from_dict(
        self,
        data: Dict[str, Any],
        merge: bool = True,
    ) -> int:
        """Import issues from dictionary."""
        if not merge:
            self._issues.clear()

        count = 0
        for issue_data in data.get("issues", []):
            try:
                issue = KnownIssue.from_dict(issue_data)
                self._issues[issue.issue_id] = issue
                count += 1
            except (KeyError, ValueError) as e:
                LOGGER.warning("Failed to import issue: %s", e)

        self._save_to_storage()
        return count

    # ------------------------------------------------------------------
    # Storage
    # ------------------------------------------------------------------

    def _save_to_storage(self) -> None:
        """Save issues to storage."""
        if not self._storage_path:
            return

        file_path = self._storage_path / "known_issues.json"
        data = self.export_to_dict()
        file_path.write_text(json.dumps(data, indent=2))

    def _load_from_storage(self) -> None:
        """Load issues from storage."""
        if not self._storage_path:
            return

        file_path = self._storage_path / "known_issues.json"
        if not file_path.exists():
            return

        try:
            data = json.loads(file_path.read_text())
            self.import_from_dict(data, merge=False)
        except (json.JSONDecodeError, KeyError) as e:
            LOGGER.error("Failed to load known issues: %s", e)


__all__ = [
    "IssueStatus",
    "IssueSeverity",
    "IssueCategory",
    "KnownIssue",
    "IssueSearchResult",
    "KnownIssuesTracker",
]

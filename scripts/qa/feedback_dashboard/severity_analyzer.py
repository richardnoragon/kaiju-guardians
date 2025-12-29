"""
Severity Analyzer - Bug Severity Distribution Analysis

Analyzes the distribution of bug reports by severity,
category, and trends over time.

Features:
- Severity distribution charts
- Category breakdown
- Trend analysis (improving/worsening)
- Priority recommendations
- Critical issue alerts
"""

from __future__ import annotations

import logging
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

LOGGER = logging.getLogger(__name__)


class BugSeverity(str, Enum):
    """Bug severity levels."""

    CRITICAL = "critical"  # Game-breaking, data loss
    HIGH = "high"  # Major feature broken
    MEDIUM = "medium"  # Feature impaired but usable
    LOW = "low"  # Minor inconvenience
    COSMETIC = "cosmetic"  # Visual only


class BugCategory(str, Enum):
    """Bug categories."""

    CRASH = "crash"
    GAMEPLAY = "gameplay"
    UI_UX = "ui_ux"
    AUDIO = "audio"
    VISUAL = "visual"
    PERFORMANCE = "performance"
    CONTROLS = "controls"
    SAVE_LOAD = "save_load"
    MULTIPLAYER = "multiplayer"
    LOCALIZATION = "localization"
    ACCESSIBILITY = "accessibility"
    OTHER = "other"


class TrendDirection(str, Enum):
    """Trend direction."""

    IMPROVING = "improving"  # Fewer bugs
    STABLE = "stable"  # No significant change
    WORSENING = "worsening"  # More bugs


@dataclass(slots=True)
class BugReport:
    """A bug report for analysis."""

    report_id: str
    severity: BugSeverity
    category: BugCategory
    title: str
    description: str
    game_version: str
    platform: str
    reported_at: datetime
    status: str = "open"  # open, in_progress, fixed, closed, wont_fix
    fix_version: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "report_id": self.report_id,
            "severity": self.severity.value,
            "category": self.category.value,
            "title": self.title,
            "description": self.description,
            "game_version": self.game_version,
            "platform": self.platform,
            "reported_at": self.reported_at.isoformat(),
            "status": self.status,
            "fix_version": self.fix_version,
        }


@dataclass(slots=True)
class SeverityDistribution:
    """Distribution of bugs by severity."""

    total_bugs: int
    by_severity: Dict[str, int]
    by_category: Dict[str, int]
    by_status: Dict[str, int]
    by_version: Dict[str, int]
    critical_count: int
    open_critical_count: int
    calculated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def severity_percentages(self) -> Dict[str, float]:
        """Get severity as percentages."""
        if self.total_bugs == 0:
            return {}
        return {k: (v / self.total_bugs) * 100 for k, v in self.by_severity.items()}

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "total_bugs": self.total_bugs,
            "by_severity": self.by_severity,
            "by_category": self.by_category,
            "by_status": self.by_status,
            "by_version": self.by_version,
            "critical_count": self.critical_count,
            "open_critical_count": self.open_critical_count,
            "severity_percentages": self.severity_percentages,
            "calculated_at": self.calculated_at.isoformat(),
        }


@dataclass(slots=True)
class SeverityTrend:
    """Trend analysis for bug severity."""

    period_start: datetime
    period_end: datetime
    direction: TrendDirection
    change_percent: float
    critical_trend: TrendDirection
    most_affected_category: str
    improvement_areas: List[str]
    concern_areas: List[str]


@dataclass(slots=True)
class CategoryAnalysis:
    """Detailed analysis of a bug category."""

    category: BugCategory
    total_bugs: int
    by_severity: Dict[str, int]
    open_count: int
    fixed_count: int
    average_fix_time_days: Optional[float]
    trend: TrendDirection
    top_issues: List[str]


class SeverityAnalyzer:
    """
    Analyzes bug severity distribution and trends.

    Features:
    - Calculate severity distribution
    - Track trends over time
    - Identify problem areas
    - Generate priority recommendations
    - Alert on critical issues
    """

    def __init__(self) -> None:
        self._bugs: Dict[str, BugReport] = {}
        self._distribution_history: List[SeverityDistribution] = []

    def add_bug(self, bug: BugReport) -> None:
        """Add a bug report for analysis."""
        self._bugs[bug.report_id] = bug

    def add_bugs(self, bugs: List[BugReport]) -> None:
        """Add multiple bug reports."""
        for bug in bugs:
            self.add_bug(bug)

    def update_bug_status(
        self,
        report_id: str,
        new_status: str,
        fix_version: Optional[str] = None,
    ) -> bool:
        """Update bug status."""
        bug = self._bugs.get(report_id)
        if not bug:
            return False

        bug.status = new_status
        if fix_version:
            bug.fix_version = fix_version
        return True

    def clear_bugs(self) -> None:
        """Clear all bug data."""
        self._bugs.clear()

    # ------------------------------------------------------------------
    # Distribution Analysis
    # ------------------------------------------------------------------

    def calculate_distribution(
        self,
        version: Optional[str] = None,
        category: Optional[BugCategory] = None,
        include_closed: bool = True,
    ) -> SeverityDistribution:
        """Calculate current severity distribution."""
        # Filter bugs
        bugs = list(self._bugs.values())

        if version:
            bugs = [b for b in bugs if b.game_version == version]
        if category:
            bugs = [b for b in bugs if b.category == category]
        if not include_closed:
            bugs = [b for b in bugs if b.status not in {"closed", "wont_fix"}]

        # Calculate distributions
        by_severity: Dict[str, int] = {}
        by_category: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        by_version: Dict[str, int] = {}

        for sev in BugSeverity:
            by_severity[sev.value] = 0

        for cat in BugCategory:
            by_category[cat.value] = 0

        critical_count = 0
        open_critical_count = 0

        for bug in bugs:
            by_severity[bug.severity.value] += 1
            by_category[bug.category.value] += 1
            by_status[bug.status] = by_status.get(bug.status, 0) + 1
            by_version[bug.game_version] = by_version.get(bug.game_version, 0) + 1

            if bug.severity == BugSeverity.CRITICAL:
                critical_count += 1
                if bug.status in {"open", "in_progress"}:
                    open_critical_count += 1

        distribution = SeverityDistribution(
            total_bugs=len(bugs),
            by_severity=by_severity,
            by_category=by_category,
            by_status=by_status,
            by_version=by_version,
            critical_count=critical_count,
            open_critical_count=open_critical_count,
        )

        self._distribution_history.append(distribution)
        return distribution

    def get_distribution_summary(self) -> Dict[str, Any]:
        """Get a summary of current distribution."""
        dist = self.calculate_distribution()

        # Calculate fix rate
        total = dist.total_bugs
        fixed = dist.by_status.get("fixed", 0) + dist.by_status.get("closed", 0)
        fix_rate = (fixed / total * 100) if total > 0 else 0

        return {
            "total_bugs": total,
            "open_bugs": dist.by_status.get("open", 0),
            "in_progress_bugs": dist.by_status.get("in_progress", 0),
            "fixed_bugs": fixed,
            "fix_rate_percent": round(fix_rate, 1),
            "critical_open": dist.open_critical_count,
            "severity_breakdown": dist.severity_percentages,
            "top_category": (
                max(dist.by_category, key=dist.by_category.get)
                if dist.by_category
                else None
            ),
        }

    # ------------------------------------------------------------------
    # Trend Analysis
    # ------------------------------------------------------------------

    def analyze_trend(
        self,
        days: int = 7,
    ) -> SeverityTrend:
        """Analyze trend over a period."""
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(days=days)
        midpoint = now - timedelta(days=days // 2)

        # Split into two periods
        recent_bugs = [b for b in self._bugs.values() if b.reported_at >= midpoint]
        older_bugs = [
            b for b in self._bugs.values() if cutoff <= b.reported_at < midpoint
        ]

        # Calculate change
        recent_count = len(recent_bugs)
        older_count = len(older_bugs)

        if older_count == 0:
            change_percent = 100.0 if recent_count > 0 else 0.0
        else:
            change_percent = ((recent_count - older_count) / older_count) * 100

        # Determine direction
        if change_percent <= -10:
            direction = TrendDirection.IMPROVING
        elif change_percent >= 10:
            direction = TrendDirection.WORSENING
        else:
            direction = TrendDirection.STABLE

        # Critical trend
        recent_critical = sum(
            1 for b in recent_bugs if b.severity == BugSeverity.CRITICAL
        )
        older_critical = sum(
            1 for b in older_bugs if b.severity == BugSeverity.CRITICAL
        )

        if older_critical == 0:
            critical_change = 100.0 if recent_critical > 0 else 0.0
        else:
            critical_change = (
                (recent_critical - older_critical) / older_critical
            ) * 100

        if critical_change <= -10:
            critical_trend = TrendDirection.IMPROVING
        elif critical_change >= 10:
            critical_trend = TrendDirection.WORSENING
        else:
            critical_trend = TrendDirection.STABLE

        # Find most affected category
        category_counts: Counter[str] = Counter()
        for bug in recent_bugs:
            category_counts[bug.category.value] += 1

        most_affected = category_counts.most_common(1)
        most_affected_cat = most_affected[0][0] if most_affected else "none"

        # Find improvement and concern areas
        improvement_areas: List[str] = []
        concern_areas: List[str] = []

        for cat in BugCategory:
            recent_cat = sum(1 for b in recent_bugs if b.category == cat)
            older_cat = sum(1 for b in older_bugs if b.category == cat)

            if older_cat > 0:
                cat_change = ((recent_cat - older_cat) / older_cat) * 100
                if cat_change <= -20:
                    improvement_areas.append(cat.value)
                elif cat_change >= 20:
                    concern_areas.append(cat.value)

        return SeverityTrend(
            period_start=cutoff,
            period_end=now,
            direction=direction,
            change_percent=round(change_percent, 1),
            critical_trend=critical_trend,
            most_affected_category=most_affected_cat,
            improvement_areas=improvement_areas,
            concern_areas=concern_areas,
        )

    # ------------------------------------------------------------------
    # Category Analysis
    # ------------------------------------------------------------------

    def analyze_category(self, category: BugCategory) -> CategoryAnalysis:
        """Analyze a specific bug category in detail."""
        bugs = [b for b in self._bugs.values() if b.category == category]

        by_severity: Dict[str, int] = {sev.value: 0 for sev in BugSeverity}
        open_count = 0
        fixed_count = 0

        for bug in bugs:
            by_severity[bug.severity.value] += 1
            if bug.status in {"open", "in_progress"}:
                open_count += 1
            elif bug.status in {"fixed", "closed"}:
                fixed_count += 1

        # Find top issues (by title, simplified)
        issue_counts: Counter[str] = Counter()
        for bug in bugs:
            # Use first 50 chars of title as key
            key = bug.title[:50].lower()
            issue_counts[key] += 1

        top_issues = [issue for issue, _ in issue_counts.most_common(5)]

        # Trend for this category
        trend = self._calculate_category_trend(bugs)

        return CategoryAnalysis(
            category=category,
            total_bugs=len(bugs),
            by_severity=by_severity,
            open_count=open_count,
            fixed_count=fixed_count,
            average_fix_time_days=None,  # Would need fix timestamps
            trend=trend,
            top_issues=top_issues,
        )

    def _calculate_category_trend(self, bugs: List[BugReport]) -> TrendDirection:
        """Calculate trend for a category's bugs."""
        now = datetime.now(timezone.utc)
        week_ago = now - timedelta(days=7)
        two_weeks_ago = now - timedelta(days=14)

        recent = sum(1 for b in bugs if b.reported_at >= week_ago)
        older = sum(1 for b in bugs if two_weeks_ago <= b.reported_at < week_ago)

        if older == 0:
            return TrendDirection.STABLE

        change = ((recent - older) / older) * 100

        if change <= -15:
            return TrendDirection.IMPROVING
        elif change >= 15:
            return TrendDirection.WORSENING
        return TrendDirection.STABLE

    # ------------------------------------------------------------------
    # Priority Recommendations
    # ------------------------------------------------------------------

    def get_priority_recommendations(self) -> List[Dict[str, Any]]:
        """Get prioritized bug fix recommendations."""
        recommendations: List[Dict[str, Any]] = []

        # Priority 1: Critical open bugs
        critical_open = [
            b
            for b in self._bugs.values()
            if b.severity == BugSeverity.CRITICAL and b.status == "open"
        ]
        if critical_open:
            recommendations.append(
                {
                    "priority": 1,
                    "type": "critical_bugs",
                    "count": len(critical_open),
                    "message": f"Fix {len(critical_open)} critical open bugs immediately",
                    "bugs": [b.report_id for b in critical_open[:5]],
                }
            )

        # Priority 2: High severity in problem categories
        trend = self.analyze_trend()
        for concern_cat in trend.concern_areas:
            high_bugs = [
                b
                for b in self._bugs.values()
                if b.category.value == concern_cat
                and b.severity == BugSeverity.HIGH
                and b.status == "open"
            ]
            if high_bugs:
                recommendations.append(
                    {
                        "priority": 2,
                        "type": "trending_category",
                        "category": concern_cat,
                        "count": len(high_bugs),
                        "message": f"Address high-severity bugs in {concern_cat} (trending up)",
                        "bugs": [b.report_id for b in high_bugs[:3]],
                    }
                )

        # Priority 3: Old open bugs
        two_weeks_ago = datetime.now(timezone.utc) - timedelta(days=14)
        old_bugs = [
            b
            for b in self._bugs.values()
            if b.status == "open" and b.reported_at < two_weeks_ago
        ]
        if len(old_bugs) > 5:
            recommendations.append(
                {
                    "priority": 3,
                    "type": "stale_bugs",
                    "count": len(old_bugs),
                    "message": f"Review {len(old_bugs)} bugs open for 2+ weeks",
                }
            )

        return recommendations

    def get_critical_alerts(self) -> List[Dict[str, Any]]:
        """Get alerts for critical issues."""
        alerts: List[Dict[str, Any]] = []

        dist = self.calculate_distribution(include_closed=False)

        if dist.open_critical_count > 0:
            alerts.append(
                {
                    "level": "critical",
                    "message": f"{dist.open_critical_count} critical bugs still open",
                    "action": "Prioritize fixing immediately",
                }
            )

        # Alert if crash category is high
        crash_count = sum(
            1
            for b in self._bugs.values()
            if b.category == BugCategory.CRASH and b.status == "open"
        )
        if crash_count >= 5:
            alerts.append(
                {
                    "level": "high",
                    "message": f"{crash_count} crash bugs reported",
                    "action": "Investigate stability issues",
                }
            )

        # Alert if trending worse
        trend = self.analyze_trend()
        if trend.direction == TrendDirection.WORSENING and trend.change_percent > 25:
            alerts.append(
                {
                    "level": "warning",
                    "message": f"Bug reports up {trend.change_percent}% this week",
                    "action": "Review recent changes for regressions",
                }
            )

        return alerts

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_report(self) -> Dict[str, Any]:
        """Export full analysis report."""
        dist = self.calculate_distribution()
        trend = self.analyze_trend()

        category_analyses = {}
        for cat in BugCategory:
            analysis = self.analyze_category(cat)
            if analysis.total_bugs > 0:
                category_analyses[cat.value] = {
                    "total": analysis.total_bugs,
                    "open": analysis.open_count,
                    "fixed": analysis.fixed_count,
                    "trend": analysis.trend.value,
                }

        return {
            "report_date": datetime.now(timezone.utc).isoformat(),
            "summary": self.get_distribution_summary(),
            "distribution": dist.to_dict(),
            "trend": {
                "direction": trend.direction.value,
                "change_percent": trend.change_percent,
                "critical_trend": trend.critical_trend.value,
                "improvement_areas": trend.improvement_areas,
                "concern_areas": trend.concern_areas,
            },
            "category_breakdown": category_analyses,
            "recommendations": self.get_priority_recommendations(),
            "alerts": self.get_critical_alerts(),
        }


__all__ = [
    "BugSeverity",
    "BugCategory",
    "TrendDirection",
    "BugReport",
    "SeverityDistribution",
    "SeverityTrend",
    "CategoryAnalysis",
    "SeverityAnalyzer",
]

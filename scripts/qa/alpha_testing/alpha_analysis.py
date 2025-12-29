#!/usr/bin/env python3
"""Alpha Analysis Engine.

Comprehensive analysis of alpha test data including:
- Session completion patterns
- Feedback trend analysis
- Focus area performance
- Participant engagement metrics
- Actionable recommendations
- Report generation

Provides insights for the UX Iteration Sprint.
"""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import UUID

logger = logging.getLogger(__name__)


class InsightType(Enum):
    """Types of insights from analysis."""

    CRITICAL_ISSUE = ("critical", "Critical Issue", "🔴")
    IMPROVEMENT_NEEDED = ("improvement", "Improvement Needed", "🟠")
    POSITIVE_FINDING = ("positive", "Positive Finding", "🟢")
    TREND = ("trend", "Trend Observation", "📈")
    RECOMMENDATION = ("recommendation", "Recommendation", "💡")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]

    @property
    def icon(self) -> str:
        return self.value[2]


class MetricStatus(Enum):
    """Status for metrics against targets."""

    EXCEEDS = ("exceeds", "Exceeds Target", "✅")
    MEETS = ("meets", "Meets Target", "✓")
    BELOW = ("below", "Below Target", "⚠️")
    CRITICAL = ("critical", "Critical Gap", "❌")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]

    @property
    def icon(self) -> str:
        return self.value[2]


@dataclass
class AnalysisInsight:
    """Individual insight from analysis."""

    insight_type: InsightType
    title: str
    description: str
    evidence: List[str] = field(default_factory=list)
    affected_areas: List[str] = field(default_factory=list)
    recommended_actions: List[str] = field(default_factory=list)
    priority: int = 2  # 1=highest, 5=lowest

    def to_dict(self) -> Dict[str, Any]:
        return {
            "type": self.insight_type.code,
            "type_label": self.insight_type.label,
            "icon": self.insight_type.icon,
            "title": self.title,
            "description": self.description,
            "evidence": self.evidence,
            "affected_areas": self.affected_areas,
            "recommended_actions": self.recommended_actions,
            "priority": self.priority,
        }


@dataclass
class FocusAreaAnalysis:
    """Analysis results for a specific focus area."""

    focus_area_code: str
    focus_area_name: str

    # Session metrics
    total_sessions: int = 0
    completed_sessions: int = 0
    completion_rate: float = 0.0

    # Time metrics
    avg_duration_minutes: float = 0.0
    total_time_hours: float = 0.0

    # Feedback metrics
    feedback_count: int = 0
    bug_count: int = 0
    usability_issues: int = 0
    feature_requests: int = 0

    # Sentiment
    sentiment_score: float = 0.0
    sentiment_label: str = "Neutral"

    # Status
    status: MetricStatus = MetricStatus.MEETS

    insights: List[AnalysisInsight] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.focus_area_code,
            "name": self.focus_area_name,
            "sessions": {
                "total": self.total_sessions,
                "completed": self.completed_sessions,
                "completion_rate": self.completion_rate,
            },
            "time": {
                "avg_duration_minutes": self.avg_duration_minutes,
                "total_hours": self.total_time_hours,
            },
            "feedback": {
                "total": self.feedback_count,
                "bugs": self.bug_count,
                "usability": self.usability_issues,
                "feature_requests": self.feature_requests,
            },
            "sentiment": {
                "score": self.sentiment_score,
                "label": self.sentiment_label,
            },
            "status": self.status.code,
            "status_label": self.status.label,
            "status_icon": self.status.icon,
            "insights": [i.to_dict() for i in self.insights],
        }


@dataclass
class ParticipantAnalysis:
    """Analysis of a participant's engagement."""

    participant_id: UUID
    display_name: str

    # Engagement
    sessions_scheduled: int = 0
    sessions_completed: int = 0
    completion_rate: float = 0.0
    total_time_hours: float = 0.0

    # Feedback
    feedback_submitted: int = 0
    bugs_reported: int = 0

    # Quality
    engagement_score: float = 0.0  # 0-100
    feedback_quality_score: float = 0.0  # 0-100

    # Communication
    interviews_completed: int = 0
    response_rate: float = 0.0  # Survey response rate

    # Classification
    is_high_engager: bool = False
    is_low_engager: bool = False
    needs_attention: bool = False


@dataclass
class AlphaTestReport:
    """Comprehensive alpha test analysis report."""

    report_id: str = ""
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Test period
    test_start: Optional[datetime] = None
    test_end: Optional[datetime] = None
    test_duration_days: int = 0

    # Participation
    total_participants: int = 0
    active_participants: int = 0
    completion_rate: float = 0.0

    # Sessions
    total_sessions: int = 0
    completed_sessions: int = 0
    session_completion_rate: float = 0.0
    total_test_hours: float = 0.0

    # Feedback
    total_feedback: int = 0
    bugs_found: int = 0
    critical_bugs: int = 0
    usability_issues: int = 0
    feature_requests: int = 0

    # Sentiment
    overall_sentiment: float = 0.0
    sentiment_label: str = "Neutral"

    # Focus area results
    focus_area_analyses: List[FocusAreaAnalysis] = field(default_factory=list)

    # Top insights
    key_insights: List[AnalysisInsight] = field(default_factory=list)

    # Recommendations
    top_15_improvements: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "report_id": self.report_id,
            "generated_at": self.generated_at.isoformat(),
            "test_period": {
                "start": self.test_start.isoformat() if self.test_start else None,
                "end": self.test_end.isoformat() if self.test_end else None,
                "duration_days": self.test_duration_days,
            },
            "participation": {
                "total_participants": self.total_participants,
                "active_participants": self.active_participants,
                "completion_rate": self.completion_rate,
            },
            "sessions": {
                "total": self.total_sessions,
                "completed": self.completed_sessions,
                "completion_rate": self.session_completion_rate,
                "total_hours": self.total_test_hours,
            },
            "feedback": {
                "total": self.total_feedback,
                "bugs": self.bugs_found,
                "critical_bugs": self.critical_bugs,
                "usability_issues": self.usability_issues,
                "feature_requests": self.feature_requests,
            },
            "sentiment": {
                "score": self.overall_sentiment,
                "label": self.sentiment_label,
            },
            "focus_areas": [fa.to_dict() for fa in self.focus_area_analyses],
            "key_insights": [i.to_dict() for i in self.key_insights],
            "top_15_improvements": self.top_15_improvements,
        }


class AlphaAnalysisEngine:
    """Engine for analyzing alpha test data and generating insights."""

    # Target metrics
    TARGETS = {
        "completion_rate": 80.0,  # % of participants completing test
        "session_completion": 85.0,  # % of sessions completed
        "feedback_per_session": 2.0,  # Minimum feedback per session
        "sentiment_threshold": 0.5,  # Positive sentiment threshold
        "bug_response_rate": 90.0,  # % of bugs acknowledged
    }

    def __init__(
        self,
        test_manager: Optional[Any] = None,
        feedback_collector: Optional[Any] = None,
        data_dir: Optional[Path] = None,
    ):
        self.test_manager = test_manager
        self.feedback_collector = feedback_collector
        self.data_dir = data_dir or Path("reports/ux/alpha_testing/analysis")
        self.data_dir.mkdir(parents=True, exist_ok=True)

    def analyze_focus_area(
        self,
        focus_area_code: str,
        focus_area_name: str,
        sessions: List[Dict[str, Any]],
        feedback: List[Dict[str, Any]],
    ) -> FocusAreaAnalysis:
        """Analyze a specific focus area."""
        analysis = FocusAreaAnalysis(
            focus_area_code=focus_area_code,
            focus_area_name=focus_area_name,
        )

        # Session metrics
        analysis.total_sessions = len(sessions)
        analysis.completed_sessions = len(
            [s for s in sessions if s.get("status") == "completed"]
        )
        analysis.completion_rate = (
            (analysis.completed_sessions / analysis.total_sessions * 100)
            if analysis.total_sessions > 0
            else 0
        )

        # Time metrics
        total_minutes = sum(s.get("duration_minutes", 0) for s in sessions)
        analysis.total_time_hours = total_minutes / 60
        analysis.avg_duration_minutes = (
            total_minutes / analysis.total_sessions
            if analysis.total_sessions > 0
            else 0
        )

        # Feedback metrics
        area_feedback = [f for f in feedback if f.get("focus_area") == focus_area_code]
        analysis.feedback_count = len(area_feedback)
        analysis.bug_count = len(
            [f for f in area_feedback if f.get("category") == "bug"]
        )
        analysis.usability_issues = len(
            [f for f in area_feedback if f.get("category") == "usability"]
        )
        analysis.feature_requests = len(
            [f for f in area_feedback if f.get("category") == "feature"]
        )

        # Sentiment
        sentiment_scores = [f.get("sentiment_score", 0) for f in area_feedback]
        analysis.sentiment_score = (
            sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        )
        analysis.sentiment_label = self._sentiment_label(analysis.sentiment_score)

        # Determine status
        if analysis.completion_rate < 60:
            analysis.status = MetricStatus.CRITICAL
        elif analysis.completion_rate < 80:
            analysis.status = MetricStatus.BELOW
        elif analysis.completion_rate >= 90:
            analysis.status = MetricStatus.EXCEEDS
        else:
            analysis.status = MetricStatus.MEETS

        # Generate insights
        analysis.insights = self._generate_focus_area_insights(analysis)

        return analysis

    def _generate_focus_area_insights(
        self,
        analysis: FocusAreaAnalysis,
    ) -> List[AnalysisInsight]:
        """Generate insights for a focus area."""
        insights = []

        # Low completion rate
        if analysis.completion_rate < 70:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.CRITICAL_ISSUE,
                    title=f"Low Session Completion in {analysis.focus_area_name}",
                    description=f"Only {analysis.completion_rate:.1f}% of sessions completed",
                    evidence=[
                        f"{analysis.completed_sessions}/{analysis.total_sessions} sessions completed",
                        f"Average duration: {analysis.avg_duration_minutes:.0f} minutes",
                    ],
                    affected_areas=[analysis.focus_area_code],
                    recommended_actions=[
                        "Investigate session abandonment points",
                        "Review task complexity and time estimates",
                        "Gather participant feedback on blockers",
                    ],
                    priority=1,
                )
            )

        # High bug count
        if analysis.bug_count > 5:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.IMPROVEMENT_NEEDED,
                    title=f"Multiple Bugs in {analysis.focus_area_name}",
                    description=f"{analysis.bug_count} bugs reported in this area",
                    evidence=[
                        f"{analysis.bug_count} bug reports from {analysis.total_sessions} sessions"
                    ],
                    affected_areas=[analysis.focus_area_code],
                    recommended_actions=[
                        "Prioritize bug fixes before next test phase",
                        "Review related code for patterns",
                    ],
                    priority=2,
                )
            )

        # Positive feedback
        if analysis.sentiment_score > 1.0 and analysis.feedback_count >= 5:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.POSITIVE_FINDING,
                    title=f"Strong Positive Reception for {analysis.focus_area_name}",
                    description=f"Average sentiment score: {analysis.sentiment_score:.2f}",
                    evidence=[
                        f"{analysis.feedback_count} feedback entries analyzed",
                        f"Sentiment: {analysis.sentiment_label}",
                    ],
                    affected_areas=[analysis.focus_area_code],
                    recommended_actions=[
                        "Document successful patterns for other areas",
                        "Consider as model for future features",
                    ],
                    priority=4,
                )
            )

        # Negative feedback
        if analysis.sentiment_score < -0.5 and analysis.feedback_count >= 3:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.CRITICAL_ISSUE,
                    title=f"Negative Reception for {analysis.focus_area_name}",
                    description=f"Participants expressing frustration (score: {analysis.sentiment_score:.2f})",
                    evidence=[
                        f"{analysis.feedback_count} feedback entries analyzed",
                        f"Sentiment: {analysis.sentiment_label}",
                    ],
                    affected_areas=[analysis.focus_area_code],
                    recommended_actions=[
                        "Urgent UX review needed",
                        "Schedule focused user interviews",
                        "Prioritize improvements in iteration sprint",
                    ],
                    priority=1,
                )
            )

        return insights

    def _sentiment_label(self, score: float) -> str:
        """Get sentiment label from score."""
        if score >= 1.5:
            return "Very Positive"
        elif score >= 0.5:
            return "Positive"
        elif score <= -1.5:
            return "Very Negative"
        elif score <= -0.5:
            return "Negative"
        else:
            return "Neutral"

    def analyze_participant_engagement(
        self,
        participant_data: List[Dict[str, Any]],
        session_data: List[Dict[str, Any]],
        feedback_data: List[Dict[str, Any]],
    ) -> List[ParticipantAnalysis]:
        """Analyze engagement for all participants."""
        analyses = []

        for p in participant_data:
            pid = p.get("participant_id")

            # Get participant's sessions
            p_sessions = [s for s in session_data if s.get("participant_id") == pid]
            completed = [s for s in p_sessions if s.get("status") == "completed"]

            # Get participant's feedback
            p_feedback = [
                f for f in feedback_data if str(f.get("participant_id")) == str(pid)
            ]

            analysis = ParticipantAnalysis(
                participant_id=UUID(pid) if isinstance(pid, str) else pid,
                display_name=p.get("display_name", "Unknown"),
                sessions_scheduled=len(p_sessions),
                sessions_completed=len(completed),
                completion_rate=(
                    (len(completed) / len(p_sessions) * 100) if p_sessions else 0
                ),
                total_time_hours=sum(s.get("duration_minutes", 0) for s in completed)
                / 60,
                feedback_submitted=len(p_feedback),
                bugs_reported=len(
                    [f for f in p_feedback if f.get("category") == "bug"]
                ),
            )

            # Calculate engagement score (0-100)
            engagement_factors = [
                min(analysis.completion_rate, 100),  # Session completion
                min(analysis.feedback_submitted * 10, 100),  # Feedback count
                min(analysis.total_time_hours * 20, 100),  # Time invested
            ]
            analysis.engagement_score = sum(engagement_factors) / len(
                engagement_factors
            )

            # Classification
            analysis.is_high_engager = analysis.engagement_score >= 80
            analysis.is_low_engager = analysis.engagement_score < 30
            analysis.needs_attention = (
                analysis.sessions_scheduled >= 2 and analysis.completion_rate < 50
            )

            analyses.append(analysis)

        return analyses

    def generate_top_15_improvements(
        self,
        feedback_data: List[Dict[str, Any]],
        focus_area_analyses: List[FocusAreaAnalysis],
    ) -> List[Dict[str, Any]]:
        """Generate prioritized list of top 15 UX improvements."""
        improvements: List[Dict[str, Any]] = []

        # Score feedback by impact
        scored_feedback = []
        for f in feedback_data:
            if f.get("is_duplicate") or f.get("category") == "praise":
                continue

            # Base score from priority
            priority_scores = {"P0": 100, "P1": 75, "P2": 50, "P3": 25, "P4": 10}
            score = priority_scores.get(f.get("priority", "P2"), 50)

            # Boost for upvotes (duplicate confirmations)
            score += f.get("upvotes", 0) * 10

            # Boost for critical categories
            if f.get("category") == "bug":
                score += 20
            if f.get("category") == "accessibility":
                score += 30  # Accessibility always important
            if f.get("category") == "usability":
                score += 15

            # Boost for negative sentiment
            sentiment_score = f.get("sentiment_score", 0)
            if sentiment_score < 0:
                score += abs(sentiment_score) * 15

            scored_feedback.append(
                {
                    "feedback": f,
                    "score": score,
                }
            )

        # Sort by score
        scored_feedback.sort(key=lambda x: x["score"], reverse=True)

        # Take top 15
        for i, item in enumerate(scored_feedback[:15], 1):
            f = item["feedback"]
            improvements.append(
                {
                    "rank": i,
                    "title": f.get("title", "Untitled"),
                    "description": f.get("description", "")[:200],
                    "category": f.get("category_label", f.get("category", "Unknown")),
                    "priority": f.get("priority", "P2"),
                    "focus_area": f.get("focus_area", ""),
                    "impact_score": item["score"],
                    "upvotes": f.get("upvotes", 0),
                    "status": "pending",
                    "estimated_effort": self._estimate_effort(f),
                }
            )

        return improvements

    def _estimate_effort(self, feedback: Dict[str, Any]) -> str:
        """Estimate implementation effort for an improvement."""
        category = feedback.get("category", "")

        if category == "bug":
            return "S (1-2 days)"
        elif category == "usability":
            return "M (3-5 days)"
        elif category == "feature":
            return "L (1-2 weeks)"
        elif category == "accessibility":
            return "M (3-5 days)"
        else:
            return "M (3-5 days)"

    def generate_full_report(
        self,
        test_config: Dict[str, Any],
        participants: List[Dict[str, Any]],
        sessions: List[Dict[str, Any]],
        feedback: List[Dict[str, Any]],
    ) -> AlphaTestReport:
        """Generate comprehensive alpha test report."""
        report = AlphaTestReport(
            report_id=f"alpha-report-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
        )

        # Test period
        report.test_start = datetime.fromisoformat(
            test_config.get("start_date", datetime.now(timezone.utc).isoformat())
        )
        report.test_end = datetime.fromisoformat(
            test_config.get("end_date", datetime.now(timezone.utc).isoformat())
        )
        report.test_duration_days = (
            (report.test_end - report.test_start).days
            if report.test_start and report.test_end
            else 0
        )

        # Participation
        report.total_participants = len(participants)
        report.active_participants = len(
            [
                p
                for p in participants
                if any(
                    s.get("participant_id") == p.get("participant_id") for s in sessions
                )
            ]
        )
        report.completion_rate = (
            (report.active_participants / report.total_participants * 100)
            if report.total_participants > 0
            else 0
        )

        # Sessions
        report.total_sessions = len(sessions)
        report.completed_sessions = len(
            [s for s in sessions if s.get("status") == "completed"]
        )
        report.session_completion_rate = (
            (report.completed_sessions / report.total_sessions * 100)
            if report.total_sessions > 0
            else 0
        )
        report.total_test_hours = (
            sum(s.get("duration_minutes", 0) for s in sessions) / 60
        )

        # Feedback
        unique_feedback = [f for f in feedback if not f.get("is_duplicate")]
        report.total_feedback = len(unique_feedback)
        report.bugs_found = len(
            [f for f in unique_feedback if f.get("category") == "bug"]
        )
        report.critical_bugs = len(
            [
                f
                for f in unique_feedback
                if f.get("category") == "bug" and f.get("priority") == "P0"
            ]
        )
        report.usability_issues = len(
            [f for f in unique_feedback if f.get("category") == "usability"]
        )
        report.feature_requests = len(
            [f for f in unique_feedback if f.get("category") == "feature"]
        )

        # Sentiment
        sentiment_scores = [f.get("sentiment_score", 0) for f in unique_feedback]
        report.overall_sentiment = (
            sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        )
        report.sentiment_label = self._sentiment_label(report.overall_sentiment)

        # Focus area analyses
        focus_areas = [
            ("FTUE", "First-Time User Experience"),
            ("MENU", "Menu Navigation"),
            ("TUTORIAL", "Tutorial Flow"),
            ("ACCESSIBILITY", "Accessibility Features"),
            ("COOP", "Co-op Multiplayer"),
        ]

        for code, name in focus_areas:
            area_sessions = [s for s in sessions if s.get("focus_area") == code]
            area_feedback = [f for f in unique_feedback if f.get("focus_area") == code]

            analysis = self.analyze_focus_area(code, name, area_sessions, area_feedback)
            report.focus_area_analyses.append(analysis)

        # Key insights
        report.key_insights = self._generate_key_insights(report)

        # Top 15 improvements
        report.top_15_improvements = self.generate_top_15_improvements(
            feedback, report.focus_area_analyses
        )

        return report

    def _generate_key_insights(self, report: AlphaTestReport) -> List[AnalysisInsight]:
        """Generate key insights for the report."""
        insights = []

        # Participation insight
        if report.completion_rate >= 90:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.POSITIVE_FINDING,
                    title="Excellent Participant Engagement",
                    description=f"{report.completion_rate:.1f}% of enrolled participants actively tested",
                    priority=3,
                )
            )
        elif report.completion_rate < 70:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.IMPROVEMENT_NEEDED,
                    title="Participant Retention Challenge",
                    description=f"Only {report.completion_rate:.1f}% of enrolled participants actively tested",
                    recommended_actions=[
                        "Review onboarding communications",
                        "Consider additional incentives",
                        "Simplify participation requirements",
                    ],
                    priority=2,
                )
            )

        # Bug insight
        if report.critical_bugs > 0:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.CRITICAL_ISSUE,
                    title=f"{report.critical_bugs} Critical Bugs Found",
                    description="Critical bugs must be fixed before beta",
                    recommended_actions=[
                        "Immediate triage of critical bugs",
                        "Assign dedicated fix resources",
                        "Plan regression testing",
                    ],
                    priority=1,
                )
            )

        # Sentiment insight
        if report.overall_sentiment >= 1.0:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.POSITIVE_FINDING,
                    title="Strong Positive Reception",
                    description=f"Overall sentiment: {report.sentiment_label} ({report.overall_sentiment:.2f})",
                    priority=4,
                )
            )
        elif report.overall_sentiment < 0:
            insights.append(
                AnalysisInsight(
                    insight_type=InsightType.CRITICAL_ISSUE,
                    title="Negative Overall Reception",
                    description=f"Overall sentiment: {report.sentiment_label} ({report.overall_sentiment:.2f})",
                    recommended_actions=[
                        "Deep dive into negative feedback",
                        "Schedule follow-up interviews",
                        "Prioritize UX improvements",
                    ],
                    priority=1,
                )
            )

        # Collect focus area insights (top priority only)
        for fa in report.focus_area_analyses:
            for insight in fa.insights:
                if insight.priority <= 2:
                    insights.append(insight)

        # Sort by priority
        insights.sort(key=lambda x: x.priority)

        return insights[:10]  # Top 10 insights

    def export_report_markdown(
        self,
        report: AlphaTestReport,
        output_path: Optional[Path] = None,
    ) -> str:
        """Export report as markdown."""
        lines = [
            "# Alpha Test Analysis Report",
            "",
            f"**Report ID**: {report.report_id}",
            f"**Generated**: {report.generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
            "",
            "---",
            "",
            "## Executive Summary",
            "",
            f"- **Test Duration**: {report.test_duration_days} days",
            f"- **Participants**: {report.active_participants}/{report.total_participants} active ({report.completion_rate:.1f}%)",
            f"- **Sessions**: {report.completed_sessions}/{report.total_sessions} completed ({report.session_completion_rate:.1f}%)",
            f"- **Test Hours**: {report.total_test_hours:.1f} hours total",
            f"- **Overall Sentiment**: {report.sentiment_label} ({report.overall_sentiment:.2f})",
            "",
            "### Feedback Overview",
            "",
            f"| Metric | Count |",
            f"|--------|-------|",
            f"| Total Feedback | {report.total_feedback} |",
            f"| Bugs Found | {report.bugs_found} |",
            f"| Critical Bugs | {report.critical_bugs} |",
            f"| Usability Issues | {report.usability_issues} |",
            f"| Feature Requests | {report.feature_requests} |",
            "",
            "---",
            "",
            "## Key Insights",
            "",
        ]

        for insight in report.key_insights:
            lines.extend(
                [
                    f"### {insight.insight_type.icon} {insight.title}",
                    "",
                    insight.description,
                    "",
                ]
            )

            if insight.evidence:
                lines.append("**Evidence:**")
                for e in insight.evidence:
                    lines.append(f"- {e}")
                lines.append("")

            if insight.recommended_actions:
                lines.append("**Recommended Actions:**")
                for a in insight.recommended_actions:
                    lines.append(f"- {a}")
                lines.append("")

        lines.extend(
            [
                "---",
                "",
                "## Focus Area Analysis",
                "",
            ]
        )

        for fa in report.focus_area_analyses:
            lines.extend(
                [
                    f"### {fa.status.icon} {fa.focus_area_name}",
                    "",
                    f"| Metric | Value | Status |",
                    f"|--------|-------|--------|",
                    f"| Sessions Completed | {fa.completed_sessions}/{fa.total_sessions} | {fa.completion_rate:.1f}% |",
                    f"| Avg Duration | {fa.avg_duration_minutes:.0f} min | - |",
                    f"| Feedback Items | {fa.feedback_count} | - |",
                    f"| Bugs | {fa.bug_count} | - |",
                    f"| Sentiment | {fa.sentiment_label} | {fa.sentiment_score:.2f} |",
                    "",
                ]
            )

        lines.extend(
            [
                "---",
                "",
                "## Top 15 UX Improvements",
                "",
                "| Rank | Title | Category | Priority | Effort | Score |",
                "|------|-------|----------|----------|--------|-------|",
            ]
        )

        for imp in report.top_15_improvements:
            lines.append(
                f"| {imp['rank']} | {imp['title'][:40]} | {imp['category']} | "
                f"{imp['priority']} | {imp['estimated_effort']} | {imp['impact_score']:.0f} |"
            )

        lines.extend(
            [
                "",
                "---",
                "",
                "*Report generated by Alpha Analysis Engine*",
            ]
        )

        markdown = "\n".join(lines)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(markdown, encoding="utf-8")

        return markdown

    def export_report_json(
        self,
        report: AlphaTestReport,
        output_path: Optional[Path] = None,
    ) -> str:
        """Export report as JSON."""
        data = report.to_dict()
        json_str = json.dumps(data, indent=2, default=str)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(json_str, encoding="utf-8")

        return json_str

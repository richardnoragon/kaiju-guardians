#!/usr/bin/env python3
"""Demographics Analyzer for Beta Testing Panel.

Provides comprehensive demographic analysis and reporting for
beta tester panels with visualization support and quota tracking.

Features:
- Demographic distribution analysis
- Quota compliance checking
- Diversity metrics calculation
- Geographic coverage mapping
- Accessibility representation tracking
- Trend analysis over time
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .beta_tester_registry import (
    AccessibilityNeed,
    AgeGroup,
    BetaTester,
    BetaTesterRegistry,
    GeographicRegion,
    TesterStatus,
)

logger = logging.getLogger(__name__)


@dataclass
class DemographicQuota:
    """Quota definition for a demographic segment."""

    segment_name: str
    target_count: int
    target_percentage: float
    current_count: int = 0

    @property
    def current_percentage(self) -> float:
        """Current percentage (needs total context)."""
        return 0.0  # Calculated externally

    @property
    def achievement_pct(self) -> float:
        """Percentage of target achieved."""
        if self.target_count == 0:
            return 100.0
        return (self.current_count / self.target_count) * 100

    @property
    def is_met(self) -> bool:
        """Check if quota is met."""
        return self.current_count >= self.target_count

    @property
    def shortfall(self) -> int:
        """Number needed to meet quota."""
        return max(0, self.target_count - self.current_count)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "segment_name": self.segment_name,
            "target_count": self.target_count,
            "target_percentage": self.target_percentage,
            "current_count": self.current_count,
            "achievement_pct": self.achievement_pct,
            "is_met": self.is_met,
            "shortfall": self.shortfall,
        }


@dataclass
class DiversityMetrics:
    """Calculated diversity metrics for the panel."""

    # Simpson's Diversity Index (0-1, higher = more diverse)
    age_diversity_index: float = 0.0
    region_diversity_index: float = 0.0
    accessibility_diversity_index: float = 0.0

    # Coverage metrics (percentage of categories represented)
    age_coverage_pct: float = 0.0
    region_coverage_pct: float = 0.0
    accessibility_coverage_pct: float = 0.0

    # Balance metrics (how evenly distributed)
    age_balance_score: float = 0.0  # 0-100, 100 = perfectly balanced
    region_balance_score: float = 0.0

    # Overall diversity score
    overall_diversity_score: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "age_diversity_index": self.age_diversity_index,
            "region_diversity_index": self.region_diversity_index,
            "accessibility_diversity_index": self.accessibility_diversity_index,
            "age_coverage_pct": self.age_coverage_pct,
            "region_coverage_pct": self.region_coverage_pct,
            "accessibility_coverage_pct": self.accessibility_coverage_pct,
            "age_balance_score": self.age_balance_score,
            "region_balance_score": self.region_balance_score,
            "overall_diversity_score": self.overall_diversity_score,
        }


@dataclass
class DemographicsReport:
    """Complete demographics report for beta testing panel."""

    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # Panel summary
    total_registered: int = 0
    total_verified: int = 0
    total_eligible: int = 0
    total_active: int = 0

    # Age distribution
    age_distribution: Dict[str, int] = field(default_factory=dict)
    age_quotas: List[DemographicQuota] = field(default_factory=list)

    # Geographic distribution
    region_distribution: Dict[str, int] = field(default_factory=dict)
    country_distribution: Dict[str, int] = field(default_factory=dict)
    region_quotas: List[DemographicQuota] = field(default_factory=list)

    # Accessibility distribution
    accessibility_distribution: Dict[str, int] = field(default_factory=dict)
    accessibility_quota: Optional[DemographicQuota] = None

    # Gaming profile distribution
    experience_distribution: Dict[str, int] = field(default_factory=dict)
    platform_distribution: Dict[str, int] = field(default_factory=dict)
    input_distribution: Dict[str, int] = field(default_factory=dict)

    # Diversity metrics
    diversity_metrics: DiversityMetrics = field(default_factory=DiversityMetrics)

    # Recommendations
    recommendations: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "generated_at": self.generated_at.isoformat(),
            "summary": {
                "total_registered": self.total_registered,
                "total_verified": self.total_verified,
                "total_eligible": self.total_eligible,
                "total_active": self.total_active,
            },
            "age_distribution": self.age_distribution,
            "age_quotas": [q.to_dict() for q in self.age_quotas],
            "region_distribution": self.region_distribution,
            "country_distribution": self.country_distribution,
            "region_quotas": [q.to_dict() for q in self.region_quotas],
            "accessibility_distribution": self.accessibility_distribution,
            "accessibility_quota": (
                self.accessibility_quota.to_dict() if self.accessibility_quota else None
            ),
            "experience_distribution": self.experience_distribution,
            "platform_distribution": self.platform_distribution,
            "input_distribution": self.input_distribution,
            "diversity_metrics": self.diversity_metrics.to_dict(),
            "recommendations": self.recommendations,
        }


class DemographicsAnalyzer:
    """Analyzer for beta testing panel demographics."""

    # Target quotas (based on requirements)
    DEFAULT_TARGETS = {
        "total": 100,
        "age_8_12": {"count": 50, "pct": 50.0},
        "age_13_15": {"count": 30, "pct": 30.0},
        "adult": {"count": 20, "pct": 20.0},
        "accessibility": {"count": 25, "pct": 25.0},
        "north_america": {"pct": 40.0},
        "europe": {"pct": 30.0},
        "asia_pacific": {"pct": 20.0},
        "other": {"pct": 10.0},
    }

    def __init__(
        self,
        registry: BetaTesterRegistry,
        targets: Optional[Dict[str, Any]] = None,
    ):
        self.registry = registry
        self.targets = targets or self.DEFAULT_TARGETS

    def analyze(self) -> DemographicsReport:
        """Perform comprehensive demographic analysis."""
        testers = self.registry.get_all_testers()
        report = DemographicsReport()

        # Basic counts
        report.total_registered = len(testers)
        report.total_verified = len(
            [t for t in testers if t.status == TesterStatus.VERIFIED]
        )
        report.total_eligible = len([t for t in testers if t.is_eligible_for_testing])
        report.total_active = len([t for t in testers if t.last_active])

        # Age distribution
        report.age_distribution = self._analyze_age_distribution(testers)
        report.age_quotas = self._calculate_age_quotas(report.age_distribution)

        # Geographic distribution
        report.region_distribution, report.country_distribution = (
            self._analyze_geographic_distribution(testers)
        )
        report.region_quotas = self._calculate_region_quotas(report.region_distribution)

        # Accessibility distribution
        report.accessibility_distribution = self._analyze_accessibility_distribution(
            testers
        )
        report.accessibility_quota = self._calculate_accessibility_quota(testers)

        # Gaming profile distributions
        report.experience_distribution = self._count_by_attribute(
            testers, "gaming_experience"
        )
        report.platform_distribution = self._count_by_attribute(
            testers, "preferred_platform"
        )
        report.input_distribution = self._count_by_attribute(testers, "preferred_input")

        # Calculate diversity metrics
        report.diversity_metrics = self._calculate_diversity_metrics(testers, report)

        # Generate recommendations
        report.recommendations = self._generate_recommendations(report)

        return report

    def _analyze_age_distribution(self, testers: List[BetaTester]) -> Dict[str, int]:
        """Analyze age group distribution."""
        distribution: Dict[str, int] = {}
        for tester in testers:
            label = tester.age_group.label
            distribution[label] = distribution.get(label, 0) + 1
        return distribution

    def _calculate_age_quotas(
        self, distribution: Dict[str, int]
    ) -> List[DemographicQuota]:
        """Calculate age group quotas."""
        total_target = self.targets["total"]

        return [
            DemographicQuota(
                segment_name="Ages 8-12 (Primary)",
                target_count=self.targets["age_8_12"]["count"],
                target_percentage=self.targets["age_8_12"]["pct"],
                current_count=distribution.get("8-12", 0),
            ),
            DemographicQuota(
                segment_name="Ages 13-15 (Secondary)",
                target_count=self.targets["age_13_15"]["count"],
                target_percentage=self.targets["age_13_15"]["pct"],
                current_count=distribution.get("13-15", 0),
            ),
            DemographicQuota(
                segment_name="Adults 16+ (Parents/Guardians)",
                target_count=self.targets["adult"]["count"],
                target_percentage=self.targets["adult"]["pct"],
                current_count=distribution.get("16+", 0),
            ),
        ]

    def _analyze_geographic_distribution(
        self,
        testers: List[BetaTester],
    ) -> Tuple[Dict[str, int], Dict[str, int]]:
        """Analyze geographic distribution."""
        region_dist: Dict[str, int] = {}
        country_dist: Dict[str, int] = {}

        for tester in testers:
            region_code = tester.region.code
            region_dist[region_code] = region_dist.get(region_code, 0) + 1

            country = tester.country_code
            if country:
                country_dist[country] = country_dist.get(country, 0) + 1

        return region_dist, country_dist

    def _calculate_region_quotas(
        self, distribution: Dict[str, int]
    ) -> List[DemographicQuota]:
        """Calculate region quotas."""
        total = sum(distribution.values())
        total_target = self.targets["total"]

        return [
            DemographicQuota(
                segment_name="North America",
                target_count=int(
                    total_target * self.targets["north_america"]["pct"] / 100
                ),
                target_percentage=self.targets["north_america"]["pct"],
                current_count=distribution.get("NA", 0),
            ),
            DemographicQuota(
                segment_name="Europe",
                target_count=int(total_target * self.targets["europe"]["pct"] / 100),
                target_percentage=self.targets["europe"]["pct"],
                current_count=distribution.get("EU", 0),
            ),
            DemographicQuota(
                segment_name="Asia Pacific",
                target_count=int(
                    total_target * self.targets["asia_pacific"]["pct"] / 100
                ),
                target_percentage=self.targets["asia_pacific"]["pct"],
                current_count=distribution.get("APAC", 0),
            ),
            DemographicQuota(
                segment_name="Other Regions",
                target_count=int(total_target * self.targets["other"]["pct"] / 100),
                target_percentage=self.targets["other"]["pct"],
                current_count=distribution.get("OTHER", 0)
                + distribution.get("LATAM", 0),
            ),
        ]

    def _analyze_accessibility_distribution(
        self, testers: List[BetaTester]
    ) -> Dict[str, int]:
        """Analyze accessibility needs distribution."""
        distribution: Dict[str, int] = {}

        for tester in testers:
            if not tester.accessibility_needs:
                distribution["none"] = distribution.get("none", 0) + 1
            else:
                for need in tester.accessibility_needs:
                    distribution[need.code] = distribution.get(need.code, 0) + 1

        return distribution

    def _calculate_accessibility_quota(
        self, testers: List[BetaTester]
    ) -> DemographicQuota:
        """Calculate accessibility needs quota."""
        testers_with_needs = len(
            [
                t
                for t in testers
                if t.accessibility_needs
                and AccessibilityNeed.NONE not in t.accessibility_needs
            ]
        )

        return DemographicQuota(
            segment_name="Testers with Accessibility Needs",
            target_count=self.targets["accessibility"]["count"],
            target_percentage=self.targets["accessibility"]["pct"],
            current_count=testers_with_needs,
        )

    def _count_by_attribute(
        self, testers: List[BetaTester], attr: str
    ) -> Dict[str, int]:
        """Count testers by a string attribute."""
        distribution: Dict[str, int] = {}
        for tester in testers:
            value = getattr(tester, attr, "unknown")
            distribution[value] = distribution.get(value, 0) + 1
        return distribution

    def _calculate_diversity_metrics(
        self,
        testers: List[BetaTester],
        report: DemographicsReport,
    ) -> DiversityMetrics:
        """Calculate diversity metrics for the panel."""
        metrics = DiversityMetrics()
        total = len(testers)

        if total == 0:
            return metrics

        # Simpson's Diversity Index: 1 - sum(p_i^2)
        # Age diversity
        age_props = [count / total for count in report.age_distribution.values()]
        metrics.age_diversity_index = (
            1 - sum(p**2 for p in age_props) if age_props else 0
        )

        # Region diversity
        region_props = [count / total for count in report.region_distribution.values()]
        metrics.region_diversity_index = (
            1 - sum(p**2 for p in region_props) if region_props else 0
        )

        # Accessibility diversity
        access_props = [
            count / total for count in report.accessibility_distribution.values()
        ]
        metrics.accessibility_diversity_index = (
            1 - sum(p**2 for p in access_props) if access_props else 0
        )

        # Coverage metrics
        total_age_groups = len(AgeGroup)
        total_regions = len(GeographicRegion)
        total_accessibility = len(AccessibilityNeed)

        metrics.age_coverage_pct = (
            len(report.age_distribution) / total_age_groups
        ) * 100
        metrics.region_coverage_pct = (
            len(report.region_distribution) / total_regions
        ) * 100
        metrics.accessibility_coverage_pct = (
            len(report.accessibility_distribution) / total_accessibility
        ) * 100

        # Balance scores (using coefficient of variation, inverted)
        import statistics

        if len(report.age_distribution) > 1:
            age_counts = list(report.age_distribution.values())
            mean = statistics.mean(age_counts)
            if mean > 0:
                cv = statistics.stdev(age_counts) / mean
                metrics.age_balance_score = max(0, 100 * (1 - cv))

        if len(report.region_distribution) > 1:
            region_counts = list(report.region_distribution.values())
            mean = statistics.mean(region_counts)
            if mean > 0:
                cv = statistics.stdev(region_counts) / mean
                metrics.region_balance_score = max(0, 100 * (1 - cv))

        # Overall diversity score (weighted average)
        metrics.overall_diversity_score = (
            metrics.age_diversity_index * 30
            + metrics.region_diversity_index * 30
            + metrics.accessibility_diversity_index * 20
            + (metrics.age_coverage_pct / 100) * 10
            + (metrics.region_coverage_pct / 100) * 10
        )

        return metrics

    def _generate_recommendations(
        self, report: DemographicsReport
    ) -> List[Dict[str, Any]]:
        """Generate recommendations based on demographic analysis."""
        recommendations = []

        # Check age quotas
        for quota in report.age_quotas:
            if not quota.is_met:
                priority = "P0" if quota.achievement_pct < 50 else "P1"
                recommendations.append(
                    {
                        "priority": priority,
                        "category": "age_demographics",
                        "segment": quota.segment_name,
                        "finding": f"{quota.segment_name} at {quota.achievement_pct:.1f}% of target ({quota.current_count}/{quota.target_count})",
                        "recommendation": f"Need {quota.shortfall} more testers in {quota.segment_name}",
                        "severity": "critical" if priority == "P0" else "high",
                    }
                )

        # Check region quotas
        for quota in report.region_quotas:
            if not quota.is_met and quota.target_count > 0:
                priority = "P1" if quota.achievement_pct < 50 else "P2"
                recommendations.append(
                    {
                        "priority": priority,
                        "category": "geographic",
                        "segment": quota.segment_name,
                        "finding": f"{quota.segment_name} at {quota.achievement_pct:.1f}% of target",
                        "recommendation": f"Increase recruitment in {quota.segment_name} region",
                        "severity": "high" if priority == "P1" else "medium",
                    }
                )

        # Check accessibility quota
        if report.accessibility_quota and not report.accessibility_quota.is_met:
            quota = report.accessibility_quota
            recommendations.append(
                {
                    "priority": "P1",
                    "category": "accessibility",
                    "segment": "Accessibility Testers",
                    "finding": f"Accessibility testers at {quota.achievement_pct:.1f}% of target ({quota.current_count}/{quota.target_count})",
                    "recommendation": "Partner with accessibility organizations (AbleGamers, SpecialEffect) for recruitment",
                    "severity": "high",
                }
            )

        # Check diversity scores
        metrics = report.diversity_metrics
        if metrics.overall_diversity_score < 50:
            recommendations.append(
                {
                    "priority": "P1",
                    "category": "diversity",
                    "segment": "Overall Panel",
                    "finding": f"Panel diversity score is low ({metrics.overall_diversity_score:.1f}/100)",
                    "recommendation": "Focus recruitment on underrepresented demographics",
                    "severity": "high",
                }
            )

        # Gaming experience balance
        exp_dist = report.experience_distribution
        if exp_dist:
            total_exp = sum(exp_dist.values())
            casual_pct = (
                (exp_dist.get("casual", 0) + exp_dist.get("none", 0)) / total_exp * 100
            )
            if casual_pct < 30:
                recommendations.append(
                    {
                        "priority": "P2",
                        "category": "gaming_profile",
                        "segment": "Casual Gamers",
                        "finding": f"Casual/new gamers underrepresented ({casual_pct:.1f}%)",
                        "recommendation": "Target non-gaming channels to recruit casual players",
                        "severity": "medium",
                    }
                )

        return sorted(recommendations, key=lambda r: r["priority"])

    def generate_markdown_report(
        self,
        report: Optional[DemographicsReport] = None,
        output_path: Optional[Path] = None,
    ) -> str:
        """Generate a markdown-formatted demographics report."""
        if report is None:
            report = self.analyze()

        lines = [
            "# Beta Testing Panel Demographics Report",
            "",
            f"**Generated**: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "",
            "## Executive Summary",
            "",
            f"| Metric | Count |",
            f"|--------|-------|",
            f"| Total Registered | {report.total_registered} |",
            f"| Total Verified | {report.total_verified} |",
            f"| Eligible for Testing | {report.total_eligible} |",
            f"| Active Testers | {report.total_active} |",
            "",
            "## Age Distribution",
            "",
            "| Age Group | Current | Target | Progress |",
            "|-----------|---------|--------|----------|",
        ]

        for quota in report.age_quotas:
            status = "✅" if quota.is_met else "⚠️"
            lines.append(
                f"| {quota.segment_name} | {quota.current_count} | {quota.target_count} | {status} {quota.achievement_pct:.1f}% |"
            )

        lines.extend(
            [
                "",
                "## Geographic Distribution",
                "",
                "| Region | Current | Target | Progress |",
                "|--------|---------|--------|----------|",
            ]
        )

        for quota in report.region_quotas:
            status = "✅" if quota.is_met else "⚠️"
            lines.append(
                f"| {quota.segment_name} | {quota.current_count} | {quota.target_count} | {status} {quota.achievement_pct:.1f}% |"
            )

        lines.extend(
            [
                "",
                "### Country Breakdown",
                "",
            ]
        )

        for country, count in sorted(
            report.country_distribution.items(), key=lambda x: x[1], reverse=True
        )[:10]:
            lines.append(f"- **{country}**: {count} testers")

        lines.extend(
            [
                "",
                "## Accessibility Representation",
                "",
            ]
        )

        if report.accessibility_quota:
            quota = report.accessibility_quota
            status = "✅" if quota.is_met else "⚠️"
            lines.append(
                f"**Testers with Accessibility Needs**: {quota.current_count}/{quota.target_count} ({status} {quota.achievement_pct:.1f}%)"
            )
            lines.append("")

        lines.append("### Accessibility Needs Breakdown")
        lines.append("")

        for need, count in sorted(
            report.accessibility_distribution.items(), key=lambda x: x[1], reverse=True
        ):
            need_name = next(
                (n.description for n in AccessibilityNeed if n.code == need), need
            )
            lines.append(f"- **{need_name}**: {count} testers")

        lines.extend(
            [
                "",
                "## Diversity Metrics",
                "",
                "| Metric | Score |",
                "|--------|-------|",
                f"| Age Diversity Index | {report.diversity_metrics.age_diversity_index:.3f} |",
                f"| Region Diversity Index | {report.diversity_metrics.region_diversity_index:.3f} |",
                f"| Age Balance Score | {report.diversity_metrics.age_balance_score:.1f}/100 |",
                f"| Region Balance Score | {report.diversity_metrics.region_balance_score:.1f}/100 |",
                f"| **Overall Diversity Score** | **{report.diversity_metrics.overall_diversity_score:.1f}/100** |",
                "",
                "## Recommendations",
                "",
            ]
        )

        for i, rec in enumerate(report.recommendations, 1):
            severity_emoji = {
                "critical": "🔴",
                "high": "🟠",
                "medium": "🟡",
                "low": "🟢",
            }.get(rec.get("severity", "medium"), "⚪")
            lines.append(
                f"{i}. {severity_emoji} **[{rec['priority']}] {rec['category'].replace('_', ' ').title()}**"
            )
            lines.append(f"   - Finding: {rec['finding']}")
            lines.append(f"   - Recommendation: {rec['recommendation']}")
            lines.append("")

        markdown = "\n".join(lines)

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(markdown, encoding="utf-8")

        return markdown

    def save_report(
        self,
        report: Optional[DemographicsReport] = None,
        output_dir: Optional[Path] = None,
    ) -> Tuple[Path, Path]:
        """Save demographics report in both JSON and Markdown formats."""
        if report is None:
            report = self.analyze()

        output_dir = output_dir or Path("reports/ux/beta_testing")
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

        # Save JSON
        json_path = output_dir / f"demographics_report_{timestamp}.json"
        json_path.write_text(
            json.dumps(report.to_dict(), indent=2, default=str),
            encoding="utf-8",
        )

        # Save Markdown
        md_path = output_dir / f"demographics_report_{timestamp}.md"
        self.generate_markdown_report(report, md_path)

        logger.info(f"Saved demographics report to {output_dir}")
        return json_path, md_path

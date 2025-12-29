#!/usr/bin/env python3
"""Unified Compliance Report Generator.

Combines results from WCAG, CVAA, and Game Accessibility audits
into a comprehensive compliance report.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from .cvaa_checker import CVAAChecker, CVAAResult, CVAAStatus
from .game_accessibility_auditor import (
    AccessibilityDomain,
    AuditPriority,
    AuditResult,
    AuditStatus,
    GameAccessibilityAuditor,
)
from .wcag_checker import WCAGChecker, WCAGLevel, WCAGResult


class ComplianceStandard(Enum):
    """Compliance standards included in the report."""

    WCAG_21 = "wcag_2.1"
    CVAA = "cvaa"
    GAME_ACCESSIBILITY = "game_accessibility"


class OverallCompliance(Enum):
    """Overall compliance status."""

    FULLY_COMPLIANT = "fully_compliant"
    SUBSTANTIALLY_COMPLIANT = "substantially_compliant"
    PARTIALLY_COMPLIANT = "partially_compliant"
    NON_COMPLIANT = "non_compliant"


@dataclass
class ComplianceSection:
    """A section of the compliance report."""

    standard: ComplianceStandard
    total_criteria: int
    passed: int
    partial: int
    failed: int
    not_applicable: int
    score: float
    status: str
    critical_issues: List[Dict[str, Any]] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        denominator = self.total_criteria - self.not_applicable
        if denominator <= 0:
            return 100.0
        return ((self.passed + self.partial * 0.5) / denominator) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "standard": self.standard.value,
            "total_criteria": self.total_criteria,
            "passed": self.passed,
            "partial": self.partial,
            "failed": self.failed,
            "not_applicable": self.not_applicable,
            "score": self.score,
            "pass_rate": self.pass_rate,
            "status": self.status,
            "critical_issues": self.critical_issues,
            "recommendations": self.recommendations,
        }


@dataclass
class ComplianceReport:
    """Comprehensive compliance report combining all standards."""

    product_name: str
    version: str
    audit_date: datetime
    auditor: str
    sections: List[ComplianceSection]
    overall_status: OverallCompliance
    executive_summary: str
    action_items: List[Dict[str, Any]]
    next_audit_date: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "product_name": self.product_name,
            "version": self.version,
            "audit_date": self.audit_date.isoformat(),
            "auditor": self.auditor,
            "sections": [s.to_dict() for s in self.sections],
            "overall_status": self.overall_status.value,
            "executive_summary": self.executive_summary,
            "action_items": self.action_items,
            "next_audit_date": (
                self.next_audit_date.isoformat() if self.next_audit_date else None
            ),
            "report_generated": datetime.now(timezone.utc).isoformat(),
        }


class UnifiedComplianceReporter:
    """Generator for unified compliance reports."""

    def __init__(
        self,
        product_name: str,
        version: str,
        auditor: str = "QA Team",
        wcag_level: WCAGLevel = WCAGLevel.AA,
        game_accessibility_priority: AuditPriority = AuditPriority.INTERMEDIATE,
    ):
        self.product_name = product_name
        self.version = version
        self.auditor = auditor
        self.wcag_level = wcag_level
        self.game_priority = game_accessibility_priority

        # Initialize checkers
        self.wcag_checker = WCAGChecker(target_level=wcag_level)
        self.cvaa_checker = CVAAChecker()
        self.game_auditor = GameAccessibilityAuditor(
            target_priority=game_accessibility_priority
        )

        # Results storage
        self._wcag_results: List[WCAGResult] = []
        self._cvaa_results: List[CVAAResult] = []
        self._game_results: List[AuditResult] = []

    def add_wcag_result(self, result: WCAGResult) -> None:
        """Add a WCAG check result."""
        self._wcag_results.append(result)

    def add_cvaa_result(self, result: CVAAResult) -> None:
        """Add a CVAA check result."""
        self._cvaa_results.append(result)

    def add_game_result(self, result: AuditResult) -> None:
        """Add a game accessibility audit result."""
        self._game_results.append(result)
        self.game_auditor.record_result(result)

    def generate_wcag_section(self) -> ComplianceSection:
        """Generate WCAG compliance section."""
        from .wcag_checker import CheckStatus

        passed = len([r for r in self._wcag_results if r.status == CheckStatus.PASS])
        partial = len(
            [r for r in self._wcag_results if r.status == CheckStatus.PARTIAL]
        )
        failed = len([r for r in self._wcag_results if r.status == CheckStatus.FAIL])
        na = len(
            [r for r in self._wcag_results if r.status == CheckStatus.NOT_APPLICABLE]
        )

        total = len(self._wcag_results)
        score = (
            ((passed + partial * 0.5) / (total - na) * 100) if (total - na) > 0 else 0
        )

        # Determine status
        if failed == 0 and partial == 0:
            status = "Fully Compliant"
        elif failed <= 2:
            status = "Substantially Compliant"
        elif score >= 60:
            status = "Partially Compliant"
        else:
            status = "Non-Compliant"

        # Collect critical issues
        critical = [
            {
                "criterion": r.criterion.success_criterion,
                "name": r.criterion.name,
                "issue": r.issues[0] if r.issues else "Failed check",
                "impact": "high",
            }
            for r in self._wcag_results
            if r.status == CheckStatus.FAIL
        ]

        # Generate recommendations
        recommendations = []
        for r in self._wcag_results:
            if r.status in (CheckStatus.FAIL, CheckStatus.PARTIAL):
                recommendations.extend(r.recommendations[:2])

        return ComplianceSection(
            standard=ComplianceStandard.WCAG_21,
            total_criteria=total,
            passed=passed,
            partial=partial,
            failed=failed,
            not_applicable=na,
            score=score,
            status=status,
            critical_issues=critical[:10],
            recommendations=recommendations[:10],
        )

    def generate_cvaa_section(self) -> ComplianceSection:
        """Generate CVAA compliance section."""
        passed = len(
            [r for r in self._cvaa_results if r.status == CVAAStatus.COMPLIANT]
        )
        partial = len([r for r in self._cvaa_results if r.status == CVAAStatus.PARTIAL])
        failed = len(
            [r for r in self._cvaa_results if r.status == CVAAStatus.NON_COMPLIANT]
        )
        na = len(
            [r for r in self._cvaa_results if r.status == CVAAStatus.NOT_APPLICABLE]
        )

        total = len(self._cvaa_results)
        score = (
            ((passed + partial * 0.5) / (total - na) * 100) if (total - na) > 0 else 100
        )

        # Determine status
        if failed == 0 and partial == 0:
            status = "Fully Compliant"
        elif failed == 0:
            status = "Substantially Compliant"
        elif score >= 60:
            status = "Partially Compliant"
        else:
            status = "Non-Compliant"

        # Collect critical issues
        critical = [
            {
                "requirement": r.requirement.requirement_id,
                "name": r.requirement.name,
                "issue": r.findings,
                "impact": "high",
            }
            for r in self._cvaa_results
            if r.status == CVAAStatus.NON_COMPLIANT
        ]

        # Generate recommendations
        recommendations = []
        for r in self._cvaa_results:
            if r.status in (CVAAStatus.NON_COMPLIANT, CVAAStatus.PARTIAL):
                recommendations.extend(r.recommendations[:2])

        return ComplianceSection(
            standard=ComplianceStandard.CVAA,
            total_criteria=total,
            passed=passed,
            partial=partial,
            failed=failed,
            not_applicable=na,
            score=score,
            status=status,
            critical_issues=critical[:10],
            recommendations=recommendations[:10],
        )

    def generate_game_accessibility_section(self) -> ComplianceSection:
        """Generate game accessibility section."""
        passed = len(
            [r for r in self._game_results if r.status == AuditStatus.IMPLEMENTED]
        )
        partial = len(
            [r for r in self._game_results if r.status == AuditStatus.PARTIAL]
        )
        failed = len(
            [r for r in self._game_results if r.status == AuditStatus.NOT_IMPLEMENTED]
        )
        na = len(
            [r for r in self._game_results if r.status == AuditStatus.NOT_APPLICABLE]
        )

        total = len(self._game_results)
        score = (
            ((passed + partial * 0.5) / (total - na) * 100) if (total - na) > 0 else 0
        )

        # Determine status
        if failed == 0 and partial == 0:
            status = "Fully Compliant"
        elif score >= 80:
            status = "Substantially Compliant"
        elif score >= 60:
            status = "Partially Compliant"
        else:
            status = "Non-Compliant"

        # Collect critical issues (Basic priority failures)
        critical = [
            {
                "criterion": r.criterion.criterion_id,
                "name": r.criterion.name,
                "domain": r.criterion.domain.value,
                "issue": r.findings,
                "impact": r.player_impact,
            }
            for r in self._game_results
            if r.status == AuditStatus.NOT_IMPLEMENTED
            and r.criterion.priority == AuditPriority.BASIC
        ]

        # Add high impact failures
        critical.extend(
            [
                {
                    "criterion": r.criterion.criterion_id,
                    "name": r.criterion.name,
                    "domain": r.criterion.domain.value,
                    "issue": r.findings,
                    "impact": r.player_impact,
                }
                for r in self._game_results
                if r.status == AuditStatus.NOT_IMPLEMENTED
                and r.player_impact in ("high", "critical")
            ]
        )

        # Generate recommendations
        recommendations = []
        for r in self._game_results:
            if r.status in (AuditStatus.NOT_IMPLEMENTED, AuditStatus.PARTIAL):
                recommendations.extend(r.recommendations[:2])

        return ComplianceSection(
            standard=ComplianceStandard.GAME_ACCESSIBILITY,
            total_criteria=total,
            passed=passed,
            partial=partial,
            failed=failed,
            not_applicable=na,
            score=score,
            status=status,
            critical_issues=critical[:10],
            recommendations=recommendations[:10],
        )

    def _determine_overall_status(
        self,
        sections: List[ComplianceSection],
    ) -> OverallCompliance:
        """Determine overall compliance status."""
        scores = [s.score for s in sections]
        avg_score = sum(scores) / len(scores) if scores else 0

        # Check for any critical failures
        critical_count = sum(len(s.critical_issues) for s in sections)

        # Check for WCAG failures (legal requirement)
        wcag_sections = [
            s for s in sections if s.standard == ComplianceStandard.WCAG_21
        ]
        wcag_failed = sum(s.failed for s in wcag_sections)

        if avg_score >= 95 and critical_count == 0:
            return OverallCompliance.FULLY_COMPLIANT
        elif avg_score >= 80 and wcag_failed <= 2:
            return OverallCompliance.SUBSTANTIALLY_COMPLIANT
        elif avg_score >= 60:
            return OverallCompliance.PARTIALLY_COMPLIANT
        else:
            return OverallCompliance.NON_COMPLIANT

    def _generate_executive_summary(
        self,
        sections: List[ComplianceSection],
        overall: OverallCompliance,
    ) -> str:
        """Generate executive summary."""
        scores = {s.standard.value: s.score for s in sections}

        summary_parts = [
            f"Accessibility Compliance Audit for {self.product_name} v{self.version}",
            f"\nOverall Status: {overall.value.replace('_', ' ').title()}",
            "\nCompliance Scores by Standard:",
        ]

        for standard, score in scores.items():
            summary_parts.append(f"  - {standard}: {score:.1f}%")

        # Add critical findings
        total_critical = sum(len(s.critical_issues) for s in sections)
        if total_critical > 0:
            summary_parts.append(f"\nCritical Issues Identified: {total_critical}")
        else:
            summary_parts.append("\nNo critical issues identified.")

        # Add recommendation summary
        if overall == OverallCompliance.FULLY_COMPLIANT:
            summary_parts.append(
                "\nThe product meets accessibility requirements across all standards."
            )
        elif overall == OverallCompliance.SUBSTANTIALLY_COMPLIANT:
            summary_parts.append(
                "\nThe product is substantially compliant. Address remaining issues "
                "to achieve full compliance."
            )
        elif overall == OverallCompliance.PARTIALLY_COMPLIANT:
            summary_parts.append(
                "\nSignificant accessibility gaps exist. Prioritize critical issues "
                "before release."
            )
        else:
            summary_parts.append(
                "\nThe product does not meet minimum accessibility requirements. "
                "Major remediation required before release."
            )

        return "\n".join(summary_parts)

    def _generate_action_items(
        self,
        sections: List[ComplianceSection],
    ) -> List[Dict[str, Any]]:
        """Generate prioritized action items."""
        action_items: List[Dict[str, Any]] = []

        # P0: Critical issues from all sections
        for section in sections:
            for issue in section.critical_issues[:5]:
                action_items.append(
                    {
                        "priority": "P0",
                        "standard": section.standard.value,
                        "description": issue.get("issue", "Critical compliance issue"),
                        "impact": issue.get("impact", "high"),
                        "criterion": issue.get("criterion") or issue.get("requirement"),
                    }
                )

        # P1: WCAG failures (legal requirement)
        wcag_section = next(
            (s for s in sections if s.standard == ComplianceStandard.WCAG_21),
            None,
        )
        if wcag_section and wcag_section.failed > 0:
            for issue in wcag_section.critical_issues:
                if not any(
                    a["criterion"] == issue.get("criterion") for a in action_items
                ):
                    action_items.append(
                        {
                            "priority": "P1",
                            "standard": "wcag_2.1",
                            "description": f"WCAG failure: {issue.get('name', 'Unknown')}",
                            "impact": "high",
                            "criterion": issue.get("criterion"),
                        }
                    )

        # P2: Game accessibility basic requirements
        game_section = next(
            (
                s
                for s in sections
                if s.standard == ComplianceStandard.GAME_ACCESSIBILITY
            ),
            None,
        )
        if game_section:
            for rec in game_section.recommendations[:5]:
                action_items.append(
                    {
                        "priority": "P2",
                        "standard": "game_accessibility",
                        "description": rec,
                        "impact": "medium",
                    }
                )

        # Deduplicate and sort
        seen = set()
        unique_items = []
        for item in action_items:
            key = (item.get("criterion"), item.get("description"))
            if key not in seen:
                seen.add(key)
                unique_items.append(item)

        return sorted(unique_items, key=lambda x: (x["priority"], x["impact"]))

    def generate_report(
        self,
        output_path: Optional[Path] = None,
    ) -> ComplianceReport:
        """Generate comprehensive compliance report."""
        sections = []

        if self._wcag_results:
            sections.append(self.generate_wcag_section())

        if self._cvaa_results:
            sections.append(self.generate_cvaa_section())

        if self._game_results:
            sections.append(self.generate_game_accessibility_section())

        overall = self._determine_overall_status(sections)
        summary = self._generate_executive_summary(sections, overall)
        action_items = self._generate_action_items(sections)

        report = ComplianceReport(
            product_name=self.product_name,
            version=self.version,
            audit_date=datetime.now(timezone.utc),
            auditor=self.auditor,
            sections=sections,
            overall_status=overall,
            executive_summary=summary,
            action_items=action_items,
        )

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report.to_dict(), indent=2, default=str),
                encoding="utf-8",
            )

        return report

    def generate_vpat_template(
        self,
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate VPAT (Voluntary Product Accessibility Template) data."""
        wcag_section = self.generate_wcag_section() if self._wcag_results else None

        vpat = {
            "product_name": self.product_name,
            "product_version": self.version,
            "evaluation_date": datetime.now(timezone.utc).isoformat(),
            "evaluator": self.auditor,
            "wcag_version": "2.1",
            "target_level": self.wcag_level.value,
            "summary": {
                "supports": wcag_section.passed if wcag_section else 0,
                "partially_supports": wcag_section.partial if wcag_section else 0,
                "does_not_support": wcag_section.failed if wcag_section else 0,
                "not_applicable": wcag_section.not_applicable if wcag_section else 0,
            },
            "criteria_status": {},
            "remarks": [],
        }

        from .wcag_checker import CheckStatus

        # Map results to VPAT format
        for result in self._wcag_results:
            status_map = {
                CheckStatus.PASS: "Supports",
                CheckStatus.PARTIAL: "Partially Supports",
                CheckStatus.FAIL: "Does Not Support",
                CheckStatus.NOT_APPLICABLE: "Not Applicable",
            }

            vpat["criteria_status"][result.criterion.success_criterion] = {
                "name": result.criterion.name,
                "level": result.criterion.level.value,
                "conformance_level": status_map.get(result.status, "Not Evaluated"),
                "remarks": result.notes or "",
            }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(vpat, indent=2, default=str),
                encoding="utf-8",
            )

        return vpat


def create_quick_report(
    product_name: str,
    version: str,
    wcag_results: List[Dict[str, Any]],
    game_results: List[Dict[str, Any]],
    output_dir: Path,
) -> Dict[str, Any]:
    """Create a quick compliance report from result dictionaries."""
    report_data = {
        "product_name": product_name,
        "version": version,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "wcag_summary": {
            "total": len(wcag_results),
            "passed": len([r for r in wcag_results if r.get("passed", False)]),
            "failed": len([r for r in wcag_results if not r.get("passed", True)]),
        },
        "game_accessibility_summary": {
            "total": len(game_results),
            "implemented": len(
                [r for r in game_results if r.get("status") == "implemented"]
            ),
            "not_implemented": len(
                [r for r in game_results if r.get("status") == "not_implemented"]
            ),
        },
        "all_results": {
            "wcag": wcag_results,
            "game_accessibility": game_results,
        },
    }

    output_path = (
        output_dir
        / f"compliance_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report_data, indent=2, default=str),
        encoding="utf-8",
    )

    return report_data

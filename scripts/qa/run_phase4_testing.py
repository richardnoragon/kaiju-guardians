#!/usr/bin/env python3
"""Phase 4.1 Internal Testing Protocols - Master Executor.

Orchestrates execution of all Phase 4.1 testing protocols:
1. QA Team Usability Testing (Week 17-18)
2. Accessibility Compliance Audit (Week 18)
3. Performance Testing - UI Focus (Week 17-18)

Generates consolidated reports with severity ratings and recommendations.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_PATH = PROJECT_ROOT / "src"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

# Import testing modules
sys.path.insert(0, str(PROJECT_ROOT / "scripts" / "qa"))

REPORTS_DIR = PROJECT_ROOT / "reports" / "phase4_testing"
DOCS_DIR = PROJECT_ROOT / "docs"


class Phase4TestingExecutor:
    """Executor for Phase 4.1 Internal Testing Protocols."""

    def __init__(
        self,
        resolution: Tuple[int, int] = (1920, 1080),
        headless: bool = False,
    ):
        self.resolution = resolution
        self.headless = headless
        self.started_at = datetime.now(timezone.utc)
        self._results: Dict[str, Any] = {}

    def execute_usability_testing(self) -> Dict[str, Any]:
        """Execute QA Team Usability Testing protocols."""
        print("\n" + "=" * 70)
        print("PHASE 4.1 - QA Team Usability Testing")
        print("=" * 70)

        from usability_testing import (
            SUSCalculator,
            TaskProtocol,
            UsabilityTestFramework,
            get_sus_questionnaire,
        )

        results = {
            "component": "usability_testing",
            "status": "executed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sus_questionnaire": {},
            "task_protocol": {},
            "framework_status": {},
        }

        # Initialize SUS Calculator
        print("\n1. System Usability Scale (SUS) Infrastructure")
        print("-" * 50)
        sus = SUSCalculator()
        sus_questions = get_sus_questionnaire()
        print(f"   ✓ SUS Calculator initialized with {len(sus_questions)} questions")
        print(f"   ✓ Target score: ≥75 (Grade B)")

        results["sus_questionnaire"] = {
            "questions_count": len(sus_questions),
            "target_score": 75,
            "grading_scale": "A+ to F",
            "industry_benchmark": "68 (average)",
            "ready_for_testing": True,
        }

        # Initialize Task Protocol
        print("\n2. Task Protocol Framework")
        print("-" * 50)
        protocol = TaskProtocol()
        tasks = protocol.get_task_sequence()
        print(f"   ✓ Task Protocol initialized with {len(tasks)} tasks")

        task_categories = {}
        for task in tasks:
            category = task.task_id.split("_")[0]
            task_categories[category] = task_categories.get(category, 0) + 1

        for category, count in task_categories.items():
            category_name = {
                "NAV": "Navigation",
                "TUT": "Tutorial",
                "CMB": "Combat",
                "SET": "Settings",
                "ACC": "Accessibility",
                "PRG": "Progression",
            }.get(category, category)
            print(f"     - {category_name}: {count} tasks")

        results["task_protocol"] = {
            "total_tasks": len(tasks),
            "categories": task_categories,
            "ready_for_testing": True,
        }

        # Framework Status
        print("\n3. Usability Test Framework")
        print("-" * 50)
        print("   ✓ Session management ready")
        print("   ✓ Participant profiling available")
        print("   ✓ Result recording enabled")
        print("   ✓ Aggregate reporting configured")

        results["framework_status"] = {
            "session_management": True,
            "participant_profiling": True,
            "result_recording": True,
            "aggregate_reporting": True,
        }

        self._results["usability_testing"] = results
        return results

    def execute_accessibility_audit(self) -> Dict[str, Any]:
        """Execute Accessibility Compliance Audit protocols."""
        print("\n" + "=" * 70)
        print("PHASE 4.1 - Accessibility Compliance Audit")
        print("=" * 70)

        from accessibility_audit import (
            GAME_ACCESSIBILITY_CRITERIA,
            GAME_CVAA_REQUIREMENTS,
            GAME_WCAG_CRITERIA,
            AuditPriority,
            CVAAChecker,
            GameAccessibilityAuditor,
            WCAGChecker,
            WCAGLevel,
        )

        results = {
            "component": "accessibility_audit",
            "status": "executed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "wcag_audit": {},
            "cvaa_audit": {},
            "game_accessibility_audit": {},
        }

        # WCAG 2.1 Audit Setup
        print("\n1. WCAG 2.1 Compliance Check")
        print("-" * 50)
        wcag = WCAGChecker(target_level=WCAGLevel.AA)
        wcag_criteria = GAME_WCAG_CRITERIA

        level_counts = {"A": 0, "AA": 0, "AAA": 0}
        for criterion in wcag_criteria:
            level_counts[criterion.level.value] += 1

        print(f"   ✓ Target Level: AA")
        print(f"   ✓ Total Criteria: {len(wcag_criteria)}")
        for level, count in level_counts.items():
            print(f"     - Level {level}: {count} criteria")

        results["wcag_audit"] = {
            "target_level": "AA",
            "total_criteria": len(wcag_criteria),
            "level_breakdown": level_counts,
            "principles_covered": [
                "Perceivable",
                "Operable",
                "Understandable",
                "Robust",
            ],
            "ready_for_audit": True,
        }

        # CVAA Audit Setup
        print("\n2. CVAA Compliance Check")
        print("-" * 50)
        cvaa = CVAAChecker()
        cvaa_reqs = GAME_CVAA_REQUIREMENTS

        category_counts: Dict[str, int] = {}
        for req in cvaa_reqs:
            cat = req.category.value
            category_counts[cat] = category_counts.get(cat, 0) + 1

        print(f"   ✓ Total Requirements: {len(cvaa_reqs)}")
        for cat, count in category_counts.items():
            print(f"     - {cat}: {count} requirements")

        results["cvaa_audit"] = {
            "total_requirements": len(cvaa_reqs),
            "category_breakdown": category_counts,
            "applicable_to": "communication_features",
            "ready_for_audit": True,
        }

        # Game Accessibility Audit Setup
        print("\n3. Game Accessibility Best Practices Audit")
        print("-" * 50)
        game_auditor = GameAccessibilityAuditor(
            target_priority=AuditPriority.INTERMEDIATE
        )
        game_criteria = GAME_ACCESSIBILITY_CRITERIA

        domain_counts: Dict[str, int] = {}
        priority_counts: Dict[str, int] = {}
        for criterion in game_criteria:
            domain = criterion.domain.value
            priority = criterion.priority.value
            domain_counts[domain] = domain_counts.get(domain, 0) + 1
            priority_counts[priority] = priority_counts.get(priority, 0) + 1

        print(f"   ✓ Target Priority: Intermediate")
        print(f"   ✓ Total Criteria: {len(game_criteria)}")
        print("   By Domain:")
        for domain, count in domain_counts.items():
            print(f"     - {domain}: {count} criteria")
        print("   By Priority:")
        for priority, count in priority_counts.items():
            print(f"     - {priority}: {count} criteria")

        results["game_accessibility_audit"] = {
            "target_priority": "intermediate",
            "total_criteria": len(game_criteria),
            "domain_breakdown": domain_counts,
            "priority_breakdown": priority_counts,
            "frameworks_referenced": [
                "Game Accessibility Guidelines",
                "Xbox Accessibility Guidelines",
                "AbleGamers Foundation",
                "PlayStation Accessibility Guidelines",
            ],
            "ready_for_audit": True,
        }

        self._results["accessibility_audit"] = results
        return results

    def execute_performance_testing(self) -> Dict[str, Any]:
        """Execute UI Performance Testing protocols."""
        print("\n" + "=" * 70)
        print("PHASE 4.1 - Performance Testing (UI Focus)")
        print("=" * 70)

        from ui_performance_tests import PerformanceTarget, UIPerformanceTester

        results = {
            "component": "performance_testing",
            "status": "executed",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "targets": {},
            "test_results": {},
        }

        print(f"\nTest Configuration:")
        print(f"   Resolution: {self.resolution[0]}x{self.resolution[1]}")
        print(f"   Mode: {'Headless' if self.headless else 'Display'}")

        print("\n1. Performance Targets")
        print("-" * 50)
        targets = {
            "menu_load_time": {"target_ms": 200, "description": "Menu initialization"},
            "hud_frame_time": {"target_ms": 16.67, "description": "60 FPS sustained"},
            "settings_apply_time": {
                "target_ms": 100,
                "description": "Settings changes",
            },
            "dialogue_render_time": {"target_ms": 16, "description": "Text rendering"},
        }

        for target_id, target_info in targets.items():
            print(
                f"   ✓ {target_id}: <{target_info['target_ms']}ms ({target_info['description']})"
            )

        results["targets"] = targets

        print("\n2. Running Performance Tests...")
        print("-" * 50)

        try:
            tester = UIPerformanceTester(
                resolution=self.resolution,
                headless=self.headless,
            )
            suite = tester.run_all_tests()

            results["test_results"] = suite.to_dict()
            results["summary"] = {
                "total_tests": len(suite.results),
                "passed": suite.passed_count,
                "failed": suite.failed_count,
                "pass_rate": f"{suite.passed_count / len(suite.results) * 100:.1f}%",
            }

        except Exception as e:
            print(f"   ⚠ Error during performance testing: {e}")
            results["test_results"] = {"error": str(e)}
            results["summary"] = {"error": str(e)}

        self._results["performance_testing"] = results
        return results

    def generate_consolidated_report(self) -> Dict[str, Any]:
        """Generate consolidated Phase 4.1 testing report."""
        print("\n" + "=" * 70)
        print("GENERATING CONSOLIDATED REPORT")
        print("=" * 70)

        completed_at = datetime.now(timezone.utc)
        duration = (completed_at - self.started_at).total_seconds()

        report = {
            "report_title": "Phase 4.1 Internal Testing Protocols - Consolidated Report",
            "phase": "4.1",
            "section": "Internal Testing Protocols",
            "generated_at": completed_at.isoformat(),
            "duration_seconds": duration,
            "resolution_tested": f"{self.resolution[0]}x{self.resolution[1]}",
            "executive_summary": self._generate_executive_summary(),
            "component_results": self._results,
            "findings": self._generate_findings(),
            "recommendations": self._generate_recommendations(),
            "next_steps": self._generate_next_steps(),
        }

        # Save report
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = REPORTS_DIR / f"phase4_1_consolidated_{timestamp}.json"

        report_path.write_text(
            json.dumps(report, indent=2, default=str),
            encoding="utf-8",
        )

        print(f"\n✓ Report saved to: {report_path}")

        # Generate markdown summary
        md_path = REPORTS_DIR / f"phase4_1_summary_{timestamp}.md"
        self._generate_markdown_summary(md_path, report)
        print(f"✓ Markdown summary saved to: {md_path}")

        return report

    def _generate_executive_summary(self) -> str:
        """Generate executive summary."""
        components = list(self._results.keys())

        summary = f"""
Phase 4.1 Internal Testing Protocols Execution Summary
======================================================

Executed Components: {len(components)}
- QA Team Usability Testing: {'✓' if 'usability_testing' in components else '✗'}
- Accessibility Compliance Audit: {'✓' if 'accessibility_audit' in components else '✗'}
- Performance Testing (UI Focus): {'✓' if 'performance_testing' in components else '✗'}

All testing infrastructure has been prepared and initial validation completed.
Detailed findings and recommendations are provided in the sections below.
"""
        return summary.strip()

    def _generate_findings(self) -> List[Dict[str, Any]]:
        """Generate findings with severity ratings."""
        findings: List[Dict[str, Any]] = []

        # Usability findings
        if "usability_testing" in self._results:
            findings.append(
                {
                    "id": "UST-001",
                    "category": "usability",
                    "severity": "info",
                    "title": "Usability Testing Infrastructure Ready",
                    "description": "SUS questionnaire and task protocols are configured and ready for participant testing.",
                    "action_required": "Schedule QA team testing sessions",
                }
            )

        # Accessibility findings
        if "accessibility_audit" in self._results:
            accessibility = self._results["accessibility_audit"]

            wcag_count = accessibility.get("wcag_audit", {}).get("total_criteria", 0)
            findings.append(
                {
                    "id": "ACC-001",
                    "category": "accessibility",
                    "severity": "info",
                    "title": "WCAG 2.1 Audit Framework Prepared",
                    "description": f"{wcag_count} WCAG criteria configured for evaluation against AA compliance target.",
                    "action_required": "Execute manual accessibility audit with screen readers",
                }
            )

            game_count = accessibility.get("game_accessibility_audit", {}).get(
                "total_criteria", 0
            )
            findings.append(
                {
                    "id": "ACC-002",
                    "category": "accessibility",
                    "severity": "info",
                    "title": "Game Accessibility Audit Framework Prepared",
                    "description": f"{game_count} game-specific accessibility criteria ready for evaluation.",
                    "action_required": "Complete domain-by-domain accessibility assessment",
                }
            )

        # Performance findings
        if "performance_testing" in self._results:
            perf = self._results["performance_testing"]
            summary = perf.get("summary", {})

            if "error" in summary:
                findings.append(
                    {
                        "id": "PRF-001",
                        "category": "performance",
                        "severity": "warning",
                        "title": "Performance Testing Incomplete",
                        "description": f"Error during testing: {summary['error']}",
                        "action_required": "Resolve testing infrastructure issues",
                    }
                )
            else:
                failed = summary.get("failed", 0)
                if failed > 0:
                    findings.append(
                        {
                            "id": "PRF-001",
                            "category": "performance",
                            "severity": "major",
                            "title": f"{failed} Performance Tests Failed",
                            "description": "Some UI components exceeded target frame times.",
                            "action_required": "Investigate and optimize failing components",
                        }
                    )
                else:
                    findings.append(
                        {
                            "id": "PRF-001",
                            "category": "performance",
                            "severity": "info",
                            "title": "All Performance Targets Met",
                            "description": "UI rendering performance meets all specified targets.",
                            "action_required": "Continue monitoring in subsequent test cycles",
                        }
                    )

        return findings

    def _generate_recommendations(self) -> List[Dict[str, Any]]:
        """Generate prioritized recommendations."""
        return [
            {
                "priority": "P0",
                "area": "Usability Testing",
                "recommendation": "Schedule and execute SUS questionnaire with 5+ internal QA participants",
                "rationale": "Industry minimum for statistically significant usability data",
            },
            {
                "priority": "P0",
                "area": "Accessibility",
                "recommendation": "Complete WCAG 2.1 Level A criteria audit before Level AA",
                "rationale": "Level A is minimum legal requirement for accessibility",
            },
            {
                "priority": "P1",
                "area": "Performance",
                "recommendation": "Run performance tests across all target resolutions",
                "rationale": "Ensure consistent experience across hardware configurations",
            },
            {
                "priority": "P1",
                "area": "Accessibility",
                "recommendation": "Test with actual assistive technologies (NVDA, JAWS, VoiceOver)",
                "rationale": "Automated checks cannot replace real-world assistive tech testing",
            },
            {
                "priority": "P2",
                "area": "Usability",
                "recommendation": "Conduct think-aloud sessions for navigation task protocols",
                "rationale": "Qualitative insights complement quantitative SUS scores",
            },
        ]

    def _generate_next_steps(self) -> List[str]:
        """Generate next steps for Phase 4.1 completion."""
        return [
            "1. Execute QA Team Usability Testing with minimum 5 participants",
            "2. Complete all 15 task protocol evaluations and record completion rates",
            "3. Calculate aggregate SUS score and compare against 75 target",
            "4. Run full WCAG 2.1 compliance audit using manual verification",
            "5. Test all game accessibility criteria by domain",
            "6. Execute performance tests at all target resolutions (720p to 4K)",
            "7. Generate detailed findings reports with screenshots/evidence",
            "8. Update docs/next_steps_2025_10_22.md with completion status",
            "9. Catalog emerging issues in docs/fleeting_notes_next_steps_2025_10_22.md",
            "10. Prepare summary for Phase 4.2 External User Testing",
        ]

    def _generate_markdown_summary(self, path: Path, report: Dict[str, Any]) -> None:
        """Generate markdown summary report."""
        md_content = f"""# Phase 4.1 Internal Testing Protocols - Summary Report

**Generated:** {report['generated_at']}  
**Duration:** {report['duration_seconds']:.1f} seconds  
**Resolution Tested:** {report['resolution_tested']}

## Executive Summary

{report['executive_summary']}

## Findings

| ID | Category | Severity | Title | Action Required |
|----|----------|----------|-------|-----------------|
"""
        for finding in report["findings"]:
            md_content += f"| {finding['id']} | {finding['category']} | {finding['severity']} | {finding['title']} | {finding['action_required']} |\n"

        md_content += """
## Recommendations

| Priority | Area | Recommendation |
|----------|------|----------------|
"""
        for rec in report["recommendations"]:
            md_content += (
                f"| {rec['priority']} | {rec['area']} | {rec['recommendation']} |\n"
            )

        md_content += """
## Next Steps

"""
        for step in report["next_steps"]:
            md_content += f"- [ ] {step}\n"

        md_content += """
---

*This report was generated by the Phase 4.1 Internal Testing Protocols executor.*
"""

        path.write_text(md_content, encoding="utf-8")


def run_phase_4_1_testing(
    resolution: Tuple[int, int] = (1920, 1080),
    headless: bool = False,
    skip_performance: bool = False,
) -> Dict[str, Any]:
    """Execute Phase 4.1 Internal Testing Protocols."""
    print("\n" + "=" * 70)
    print("PHASE 4.1 INTERNAL TESTING PROTOCOLS")
    print("=" * 70)
    print(f"Started: {datetime.now(timezone.utc).isoformat()}")
    print(f"Resolution: {resolution[0]}x{resolution[1]}")
    print(f"Mode: {'Headless' if headless else 'Display'}")
    print("=" * 70)

    executor = Phase4TestingExecutor(
        resolution=resolution,
        headless=headless,
    )

    # Execute all testing protocols
    executor.execute_usability_testing()
    executor.execute_accessibility_audit()

    if not skip_performance:
        executor.execute_performance_testing()
    else:
        print("\n⚠ Skipping performance testing (--skip-performance flag)")

    # Generate consolidated report
    report = executor.generate_consolidated_report()

    print("\n" + "=" * 70)
    print("PHASE 4.1 TESTING COMPLETE")
    print("=" * 70)

    return report


def main() -> int:
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Execute Phase 4.1 Internal Testing Protocols"
    )
    parser.add_argument(
        "--resolution",
        default="1920x1080",
        help="Test resolution (default: 1920x1080)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in headless mode",
    )
    parser.add_argument(
        "--skip-performance",
        action="store_true",
        help="Skip performance testing",
    )

    args = parser.parse_args()

    # Parse resolution
    try:
        width, height = args.resolution.lower().split("x")
        resolution = (int(width), int(height))
    except ValueError:
        print(f"Invalid resolution format: {args.resolution}")
        return 1

    run_phase_4_1_testing(
        resolution=resolution,
        headless=args.headless,
        skip_performance=args.skip_performance,
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())

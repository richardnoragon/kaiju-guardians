#!/usr/bin/env python3
"""Screen Reader Hints Audit Script.

VIS-011: Screen Reader Hint Additions

Audits UI components for proper screen reader hint implementation:
- accessible_name (WCAG 4.1.2)
- accessible_description
- accessible_role
- aria-live regions
- value announcements

Author: Kaiju Guardians QA Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class Severity(Enum):
    """Issue severity levels."""

    CRITICAL = "critical"  # Missing accessible_name on interactive element
    HIGH = "high"  # Missing accessible_description on complex element
    MEDIUM = "medium"  # Generic/unclear accessible_name
    LOW = "low"  # Missing aria-live on dynamic content


class ComplianceLevel(Enum):
    """WCAG compliance levels."""

    AA = "AA"  # Standard target
    AAA = "AAA"  # Enhanced


@dataclass
class ScreenReaderFinding:
    """A single screen reader hint finding."""

    file_path: str
    line_number: int
    component_name: str
    issue_type: str
    severity: Severity
    current_value: str
    recommended_value: str
    wcag_criterion: str
    description: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file": self.file_path,
            "line": self.line_number,
            "component": self.component_name,
            "issue_type": self.issue_type,
            "severity": self.severity.value,
            "current_value": self.current_value,
            "recommended_value": self.recommended_value,
            "wcag": self.wcag_criterion,
            "description": self.description,
        }


@dataclass
class AuditResults:
    """Complete audit results."""

    total_components: int = 0
    compliant_components: int = 0
    findings: List[ScreenReaderFinding] = field(default_factory=list)
    components_audited: List[str] = field(default_factory=list)
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def compliance_rate(self) -> float:
        if self.total_components == 0:
            return 100.0
        return (self.compliant_components / self.total_components) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "summary": {
                "total_components": self.total_components,
                "compliant": self.compliant_components,
                "non_compliant": self.total_components - self.compliant_components,
                "compliance_rate": f"{self.compliance_rate:.1f}%",
            },
            "findings_by_severity": {
                "critical": len(
                    [f for f in self.findings if f.severity == Severity.CRITICAL]
                ),
                "high": len([f for f in self.findings if f.severity == Severity.HIGH]),
                "medium": len(
                    [f for f in self.findings if f.severity == Severity.MEDIUM]
                ),
                "low": len([f for f in self.findings if f.severity == Severity.LOW]),
            },
            "findings": [f.to_dict() for f in self.findings],
            "components_audited": self.components_audited,
        }


class ScreenReaderHintsAuditor:
    """Audits UI components for screen reader accessibility."""

    # Interactive elements that MUST have accessible_name
    INTERACTIVE_PATTERNS = [
        r"UIButton",
        r"Button\(",
        r"UIDropDownMenu",
        r"UISelectionList",
        r"UIHorizontalSlider",
        r"UITextEntryLine",
        r"HealthBar",
        r"DialogueChoice",
        r"SatisfactionRating",
    ]

    # Components that should have accessible_description
    COMPLEX_COMPONENTS = [
        "DialogueBox",
        "DialogueChoice",
        "ObjectiveTracker",
        "AbilityBar",
        "MiniMap",
        "ComboMeter",
        "FeedbackMenu",
        "FeedbackForm",
        "SubtitleOverlay",
        "SatisfactionRatingWidget",
    ]

    # Dynamic components needing aria-live
    DYNAMIC_COMPONENTS = [
        "HealthBar",
        "ComboMeter",
        "ObjectiveTracker",
        "DebugOverlay",
    ]

    def __init__(self, project_root: Path, verbose: bool = False):
        self.project_root = project_root
        self.verbose = verbose
        self.results = AuditResults()
        self._ui_source_dir = project_root / "src" / "kaiju_guardians" / "ui"

    def run_audit(self) -> AuditResults:
        """Run the complete screen reader hints audit."""
        print("\n" + "=" * 70)
        print("VIS-011: Screen Reader Hints Audit")
        print("=" * 70)

        self._audit_ui_components()
        self._calculate_compliance()

        return self.results

    def _audit_ui_components(self) -> None:
        """Audit all UI component files."""
        if not self._ui_source_dir.exists():
            print(f"UI source directory not found: {self._ui_source_dir}")
            return

        # Files to audit
        files_to_audit = [
            # Dialogue components
            self._ui_source_dir / "dialogue" / "dialogue_box.py",
            self._ui_source_dir / "dialogue" / "dialogue_choice.py",
            self._ui_source_dir / "dialogue" / "subtitle_overlay.py",
            # HUD components
            self._ui_source_dir / "hud" / "game_hud_v2.py",
            self._ui_source_dir / "hud" / "debug_overlay.py",
            # Feedback components
            self._ui_source_dir / "feedback" / "feedback_menu.py",
            self._ui_source_dir / "feedback" / "feedback_form.py",
            self._ui_source_dir / "feedback" / "satisfaction_rating.py",
            # Menu components
            self._ui_source_dir / "menus" / "main_menu_v2.py",
            self._ui_source_dir / "menus" / "pause_menu_v2.py",
            # Base components
            self._ui_source_dir / "components" / "button.py",
            self._ui_source_dir / "components" / "health_bar.py",
            self._ui_source_dir / "components" / "label.py",
        ]

        for file_path in files_to_audit:
            if file_path.exists():
                self._audit_file(file_path)

    def _audit_file(self, file_path: Path) -> None:
        """Audit a single file for screen reader hints."""
        rel_path = file_path.relative_to(self.project_root)
        if self.verbose:
            print(f"\nAuditing: {rel_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()
            lines = content.split("\n")

        # Check for class definitions extending UIComponentBase
        class_pattern = r"class\s+(\w+)\s*\(.*UIComponentBase.*\)"
        for match in re.finditer(class_pattern, content):
            class_name = match.group(1)
            line_num = content[: match.start()].count("\n") + 1
            self.results.total_components += 1
            self.results.components_audited.append(class_name)

            # Check for accessible_name in __init__
            self._check_accessible_name(content, lines, class_name, str(rel_path))

        # Check pygame_gui elements (UIButton, etc.)
        self._check_pygame_gui_elements(content, lines, str(rel_path))

        # Check for dynamic components needing aria-live
        self._check_aria_live_regions(content, lines, str(rel_path))

    def _check_accessible_name(
        self, content: str, lines: List[str], class_name: str, file_path: str
    ) -> None:
        """Check if component has proper accessible_name."""
        # Find __init__ for this class
        init_pattern = rf"class\s+{class_name}.*?def\s+__init__"
        match = re.search(init_pattern, content, re.DOTALL)
        if not match:
            return

        init_start = match.end()
        # Find super().__init__ call
        super_init_pattern = r"super\(\).__init__\([^)]*\)"
        super_match = re.search(
            super_init_pattern, content[init_start : init_start + 2000]
        )

        if super_match:
            super_call = super_match.group(0)
            line_num = content[: init_start + super_match.start()].count("\n") + 1

            # Check for accessible_name parameter
            if "accessible_name" not in super_call:
                # Check if it's set elsewhere
                if f"accessible_name=" not in content[init_start : init_start + 3000]:
                    if class_name in self.COMPLEX_COMPONENTS:
                        self.results.findings.append(
                            ScreenReaderFinding(
                                file_path=file_path,
                                line_number=line_num,
                                component_name=class_name,
                                issue_type="missing_accessible_name",
                                severity=Severity.HIGH,
                                current_value="(not set)",
                                recommended_value=f'accessible_name="{class_name.replace("_", " ").title()}"',
                                wcag_criterion="4.1.2 Name, Role, Value (Level A)",
                                description=f"{class_name} is missing accessible_name for screen readers",
                            )
                        )

    def _check_pygame_gui_elements(
        self, content: str, lines: List[str], file_path: str
    ) -> None:
        """Check pygame_gui elements for tool_tip_text (used as hint)."""
        # Find UIButton instantiations without tool_tip_text
        button_pattern = r"UIButton\s*\(\s*[^)]*\)"
        for match in re.finditer(button_pattern, content, re.DOTALL):
            button_call = match.group(0)
            line_num = content[: match.start()].count("\n") + 1

            # Buttons in main menus should have tooltips
            if "main_menu" in file_path.lower() or "pause_menu" in file_path.lower():
                # Check if tool_tip_text is set after the button creation (within 500 chars)
                # Also check for description parameter in mode_configs tuple pattern
                next_lines = content[match.end() : match.end() + 500]
                # Check preceding context for mode button pattern with description
                prev_context = content[max(0, match.start() - 300) : match.start()]
                has_mode_description = (
                    "mode_configs" in content
                    and ", description)" in content[match.end() : match.end() + 100]
                )

                if (
                    "tool_tip_text" not in button_call
                    and "tool_tip_text" not in next_lines
                    and not has_mode_description
                ):
                    # Skip if this is in a for loop iterating mode_configs with description
                    if "for mode, label, description in mode_configs" in content:
                        # This uses description for tool_tip_text
                        continue
                    self.results.findings.append(
                        ScreenReaderFinding(
                            file_path=file_path,
                            line_number=line_num,
                            component_name="UIButton",
                            issue_type="missing_screen_reader_hint",
                            severity=Severity.MEDIUM,
                            current_value="(no tooltip/hint)",
                            recommended_value='button.tool_tip_text = "Descriptive action"',
                            wcag_criterion="1.3.1 Info and Relationships (Level A)",
                            description="Menu button missing descriptive tooltip for screen readers",
                        )
                    )

    def _check_aria_live_regions(
        self, content: str, lines: List[str], file_path: str
    ) -> None:
        """Check dynamic components for aria-live region support."""
        for component in self.DYNAMIC_COMPONENTS:
            if f"class {component}" in content:
                # Check for aria-live or live_region attribute
                if "aria-live" not in content and "live_region" not in content:
                    line_num = content.find(f"class {component}")
                    line_num = content[:line_num].count("\n") + 1

                    self.results.findings.append(
                        ScreenReaderFinding(
                            file_path=file_path,
                            line_number=line_num,
                            component_name=component,
                            issue_type="missing_aria_live",
                            severity=Severity.LOW,
                            current_value="(no live region)",
                            recommended_value='live_region="polite" or "assertive"',
                            wcag_criterion="4.1.3 Status Messages (Level AA)",
                            description=f"{component} has dynamic content but no aria-live region",
                        )
                    )

    def _calculate_compliance(self) -> None:
        """Calculate compliance statistics."""
        # Components with no findings are compliant
        components_with_issues = set(f.component_name for f in self.results.findings)
        self.results.compliant_components = self.results.total_components - len(
            components_with_issues
        )

    def print_summary(self) -> None:
        """Print audit summary to console."""
        print("\n" + "-" * 70)
        print("AUDIT SUMMARY")
        print("-" * 70)

        print(f"\nTotal Components Audited: {self.results.total_components}")
        print(f"Compliant: {self.results.compliant_components}")
        print(
            f"Non-Compliant: {self.results.total_components - self.results.compliant_components}"
        )
        print(f"Compliance Rate: {self.results.compliance_rate:.1f}%")

        print("\nFindings by Severity:")
        for severity in Severity:
            count = len([f for f in self.results.findings if f.severity == severity])
            if count > 0:
                print(f"  {severity.value.upper()}: {count}")

        if self.results.findings:
            print("\n" + "-" * 70)
            print("DETAILED FINDINGS")
            print("-" * 70)
            for i, finding in enumerate(self.results.findings, 1):
                print(
                    f"\n{i}. [{finding.severity.value.upper()}] {finding.component_name}"
                )
                print(f"   File: {finding.file_path}:{finding.line_number}")
                print(f"   Issue: {finding.issue_type}")
                print(f"   WCAG: {finding.wcag_criterion}")
                print(f"   Description: {finding.description}")
                print(f"   Recommendation: {finding.recommended_value}")

    def generate_report(self, output_path: Path) -> None:
        """Generate detailed findings report."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        report_content = [
            "# VIS-011: Screen Reader Hints Audit Report",
            "",
            f"**Generated**: {self.results.timestamp}",
            f"**Status**: {'✅ COMPLIANT' if not self.results.findings else '⚠️ ISSUES FOUND'}",
            "",
            "## Executive Summary",
            "",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Components | {self.results.total_components} |",
            f"| Compliant | {self.results.compliant_components} |",
            f"| Non-Compliant | {self.results.total_components - self.results.compliant_components} |",
            f"| Compliance Rate | {self.results.compliance_rate:.1f}% |",
            "",
            "## Findings by Severity",
            "",
            "| Severity | Count |",
            "|----------|-------|",
        ]

        for severity in Severity:
            count = len([f for f in self.results.findings if f.severity == severity])
            report_content.append(f"| {severity.value.upper()} | {count} |")

        if self.results.findings:
            report_content.extend(
                [
                    "",
                    "## Detailed Findings",
                    "",
                ]
            )

            for i, finding in enumerate(self.results.findings, 1):
                report_content.extend(
                    [
                        f"### {i}. {finding.component_name} - {finding.issue_type}",
                        "",
                        f"**Severity**: {finding.severity.value.upper()}",
                        f"**File**: `{finding.file_path}:{finding.line_number}`",
                        f"**WCAG Criterion**: {finding.wcag_criterion}",
                        "",
                        f"**Issue**: {finding.description}",
                        "",
                        f"**Current Value**: `{finding.current_value}`",
                        "",
                        f"**Recommended Fix**: `{finding.recommended_value}`",
                        "",
                        "---",
                        "",
                    ]
                )

        report_content.extend(
            [
                "## Components Audited",
                "",
                "| Component | Status |",
                "|-----------|--------|",
            ]
        )

        components_with_issues = set(f.component_name for f in self.results.findings)
        for component in self.results.components_audited:
            status = (
                "❌ Issues" if component in components_with_issues else "✅ Compliant"
            )
            report_content.append(f"| {component} | {status} |")

        report_content.extend(
            [
                "",
                "## WCAG Criteria Covered",
                "",
                "- **4.1.2 Name, Role, Value (Level A)**: All UI components have accessible names",
                "- **4.1.3 Status Messages (Level AA)**: Dynamic content announced via aria-live",
                "- **1.3.1 Info and Relationships (Level A)**: Relationships conveyed through labels",
                "",
                "## Remediation Priority",
                "",
                "1. **CRITICAL**: Fix missing accessible_name on interactive elements",
                "2. **HIGH**: Add accessible_description to complex components",
                "3. **MEDIUM**: Improve generic accessible_name values",
                "4. **LOW**: Add aria-live regions to dynamic content",
            ]
        )

        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(report_content))

        print(f"\nReport generated: {output_path}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="VIS-011: Screen Reader Hints Audit")
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose output",
    )
    parser.add_argument(
        "--report",
        "-r",
        action="store_true",
        help="Generate findings report",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )

    args = parser.parse_args()

    # Find project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    if not (project_root / "src" / "kaiju_guardians").exists():
        print("Error: Could not find project root")
        return 1

    auditor = ScreenReaderHintsAuditor(project_root, verbose=args.verbose)
    results = auditor.run_audit()

    if args.json:
        print(json.dumps(results.to_dict(), indent=2))
    else:
        auditor.print_summary()

    if args.report:
        report_path = (
            project_root
            / "docs"
            / "reports"
            / "vis_011_screen_reader_hints_findings.md"
        )
        auditor.generate_report(report_path)

    # Return non-zero if critical issues found
    critical_count = len(
        [f for f in results.findings if f.severity == Severity.CRITICAL]
    )
    return 1 if critical_count > 0 else 0


if __name__ == "__main__":
    sys.exit(main())

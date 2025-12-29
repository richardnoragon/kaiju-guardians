#!/usr/bin/env python
"""
Border Radius Audit Script

Audits the codebase for border radius and border width compliance
with Design System v2.0 specifications.

Design System v2.0 Border Radius Tiers:
- 0px (none) - Sharp corners
- 2px (xs) - Fine elements
- 3px (sm) - Small elements, inputs, progress bars
- 6px (md) - Buttons, cards, list items
- 9px (lg) - Panels, modals, large containers
- 10px (xl) - Dialogs, popups, tooltips
- 12px (xxl) - Dialogue boxes, special containers

Border Width Standards:
- 1px - Subtle borders, dividers
- 2px - Default borders, inputs
- 3px - Emphasized borders, focused states
- 4-5px - High contrast/accessibility modes

Usage:
    python scripts/qa/border_audit.py [--verbose] [--fix] [--output-json]
"""

from __future__ import annotations

import argparse
import ast
import json
import logging
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Add src to path for imports
SRC_PATH = Path(__file__).resolve().parents[2] / "src"
sys.path.insert(0, str(SRC_PATH))

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)


# Valid design system values
VALID_RADII: Set[int] = {0, 2, 3, 6, 9, 10, 12}
VALID_WIDTHS: Set[int] = {0, 1, 2, 3, 4, 5}

# Severity levels
SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"

# Radius migration map
RADIUS_MIGRATION: Dict[int, int] = {
    1: 2,  # 1 -> 2 (xs)
    4: 3,  # 4 -> 3 (sm)
    5: 6,  # 5 -> 6 (md)
    7: 6,  # 7 -> 6 (md)
    8: 9,  # 8 -> 9 (lg)
    11: 12,  # 11 -> 12 (xxl)
}


@dataclass
class Finding:
    """Represents a single audit finding."""

    file_path: str
    line_number: int
    column: int
    finding_type: str  # 'radius' or 'width'
    current_value: int
    suggested_value: int
    context: str
    severity: str
    component: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file": self.file_path,
            "line": self.line_number,
            "column": self.column,
            "type": self.finding_type,
            "current": self.current_value,
            "suggested": self.suggested_value,
            "context": self.context,
            "severity": self.severity,
            "component": self.component,
        }


@dataclass
class AuditResult:
    """Aggregated audit results."""

    findings: List[Finding] = field(default_factory=list)
    files_scanned: int = 0
    total_radius_usages: int = 0
    total_width_usages: int = 0
    compliant_radii: int = 0
    non_compliant_radii: int = 0
    compliant_widths: int = 0
    non_compliant_widths: int = 0

    @property
    def radius_compliance_rate(self) -> float:
        if self.total_radius_usages == 0:
            return 100.0
        return (self.compliant_radii / self.total_radius_usages) * 100

    @property
    def width_compliance_rate(self) -> float:
        if self.total_width_usages == 0:
            return 100.0
        return (self.compliant_widths / self.total_width_usages) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "summary": {
                "files_scanned": self.files_scanned,
                "total_findings": len(self.findings),
                "radius_usages": self.total_radius_usages,
                "radius_compliant": self.compliant_radii,
                "radius_non_compliant": self.non_compliant_radii,
                "radius_compliance_rate": f"{self.radius_compliance_rate:.1f}%",
                "width_usages": self.total_width_usages,
                "width_compliant": self.compliant_widths,
                "width_non_compliant": self.non_compliant_widths,
                "width_compliance_rate": f"{self.width_compliance_rate:.1f}%",
            },
            "findings_by_severity": {
                SEVERITY_HIGH: len(
                    [f for f in self.findings if f.severity == SEVERITY_HIGH]
                ),
                SEVERITY_MEDIUM: len(
                    [f for f in self.findings if f.severity == SEVERITY_MEDIUM]
                ),
                SEVERITY_LOW: len(
                    [f for f in self.findings if f.severity == SEVERITY_LOW]
                ),
            },
            "findings": [f.to_dict() for f in self.findings],
        }


class BorderAuditor:
    """Audits Python files for border radius and width compliance."""

    # Regex patterns for finding border values
    RADIUS_PATTERNS = [
        # border_radius=8
        re.compile(r"border_radius\s*=\s*(\d+)"),
        # border_top_left_radius=8
        re.compile(r"border_\w+_radius\s*=\s*(\d+)"),
        # "border_radius": 8
        re.compile(r'"border_radius"\s*:\s*(\d+)'),
        # corner_radius=8
        re.compile(r"corner_radius\s*=\s*(\d+)"),
    ]

    WIDTH_PATTERNS = [
        # width=2 in draw.rect context
        re.compile(r"width\s*=\s*([1-5])(?:\s*,|\s*\))"),
        # border_width=2
        re.compile(r"border_width\s*=\s*(\d+)"),
        # "border_width": 2
        re.compile(r'"border_width"\s*:\s*(\d+)'),
    ]

    def __init__(self, root_path: Path, verbose: bool = False):
        self.root_path = root_path
        self.verbose = verbose
        self.result = AuditResult()

    def audit(self) -> AuditResult:
        """Run the full audit."""
        ui_path = self.root_path / "src" / "kaiju_guardians" / "ui"

        if not ui_path.exists():
            logger.error(f"UI path not found: {ui_path}")
            return self.result

        for py_file in ui_path.rglob("*.py"):
            self._audit_file(py_file)

        return self.result

    def _audit_file(self, file_path: Path) -> None:
        """Audit a single Python file."""
        try:
            content = file_path.read_text(encoding="utf-8")
            lines = content.split("\n")
            self.result.files_scanned += 1

            rel_path = str(file_path.relative_to(self.root_path))

            # Determine component name from file path
            component = file_path.stem

            for line_num, line in enumerate(lines, 1):
                self._check_line_for_radius(rel_path, line_num, line, component)
                self._check_line_for_width(rel_path, line_num, line, component)

        except Exception as e:
            logger.warning(f"Error reading {file_path}: {e}")

    def _check_line_for_radius(
        self,
        file_path: str,
        line_num: int,
        line: str,
        component: str,
    ) -> None:
        """Check a line for border radius values."""
        for pattern in self.RADIUS_PATTERNS:
            for match in pattern.finditer(line):
                value = int(match.group(1))
                self.result.total_radius_usages += 1

                if value in VALID_RADII:
                    self.result.compliant_radii += 1
                    if self.verbose:
                        logger.debug(
                            f"✓ Compliant radius {value}px in {file_path}:{line_num}"
                        )
                else:
                    self.result.non_compliant_radii += 1
                    suggested = RADIUS_MIGRATION.get(
                        value, self._nearest_valid_radius(value)
                    )
                    severity = self._get_radius_severity(value, suggested)

                    finding = Finding(
                        file_path=file_path,
                        line_number=line_num,
                        column=match.start(),
                        finding_type="radius",
                        current_value=value,
                        suggested_value=suggested,
                        context=line.strip()[:100],
                        severity=severity,
                        component=component,
                    )
                    self.result.findings.append(finding)

                    if self.verbose:
                        logger.info(
                            f"✗ Non-compliant radius {value}px -> {suggested}px "
                            f"in {file_path}:{line_num} [{severity}]"
                        )

    def _check_line_for_width(
        self,
        file_path: str,
        line_num: int,
        line: str,
        component: str,
    ) -> None:
        """Check a line for border width values."""
        # Skip lines that are clearly not border-related width
        if "border" not in line.lower() and "draw.rect" not in line.lower():
            return

        for pattern in self.WIDTH_PATTERNS:
            for match in pattern.finditer(line):
                value = int(match.group(1))
                self.result.total_width_usages += 1

                if value in VALID_WIDTHS:
                    self.result.compliant_widths += 1
                else:
                    self.result.non_compliant_widths += 1
                    suggested = min(VALID_WIDTHS, key=lambda x: abs(x - value))

                    finding = Finding(
                        file_path=file_path,
                        line_number=line_num,
                        column=match.start(),
                        finding_type="width",
                        current_value=value,
                        suggested_value=suggested,
                        context=line.strip()[:100],
                        severity=SEVERITY_MEDIUM,
                        component=component,
                    )
                    self.result.findings.append(finding)

    def _nearest_valid_radius(self, value: int) -> int:
        """Find the nearest valid radius value."""
        if value <= 0:
            return 0
        if value <= 2:
            return 2
        if value <= 4:
            return 3
        if value <= 7:
            return 6
        if value <= 9:
            return 9
        if value <= 11:
            return 10
        return 12

    def _get_radius_severity(self, current: int, suggested: int) -> str:
        """Determine severity based on deviation."""
        diff = abs(current - suggested)

        if diff == 0:
            return SEVERITY_LOW  # Just standardization
        elif diff <= 1:
            return SEVERITY_LOW  # Minor adjustment
        elif diff <= 2:
            return SEVERITY_MEDIUM  # Moderate change
        else:
            return SEVERITY_HIGH  # Significant deviation


def generate_report(result: AuditResult, output_path: Path) -> None:
    """Generate a detailed Markdown report."""
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d @ %H:%M UTC")

    report_lines = [
        "# VIS-006: Border Radius Alignment - Audit Report",
        "",
        f"**Generated**: {timestamp}",
        f"**Status**: {'PASS' if result.non_compliant_radii == 0 else 'FINDINGS PRESENT'}",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "| ------ | ----- |",
        f"| Files Scanned | {result.files_scanned} |",
        f"| Total Border Radius Usages | {result.total_radius_usages} |",
        f"| Compliant Values | {result.compliant_radii} |",
        f"| Non-Compliant Values | {result.non_compliant_radii} |",
        f"| Compliance Rate | {result.radius_compliance_rate:.1f}% |",
        "",
        "---",
        "",
        "## Design System v2.0 Border Radius Scale",
        "",
        "| Token | Value | Use Case |",
        "| ----- | ----- | -------- |",
        "| `NONE` | 0px | Sharp corners |",
        "| `XS` | 2px | Fine elements |",
        "| `SM` | 3px | Small elements, inputs, progress bars |",
        "| `MD` | 6px | Buttons, cards, list items |",
        "| `LG` | 9px | Panels, modals, large containers |",
        "| `XL` | 10px | Dialogs, popups, tooltips |",
        "| `XXL` | 12px | Dialogue boxes, special containers |",
        "",
        "---",
        "",
        "## Findings by Severity",
        "",
    ]

    # Group findings by severity
    high_findings = [f for f in result.findings if f.severity == SEVERITY_HIGH]
    medium_findings = [f for f in result.findings if f.severity == SEVERITY_MEDIUM]
    low_findings = [f for f in result.findings if f.severity == SEVERITY_LOW]

    if high_findings:
        report_lines.extend(
            [
                "### 🔴 HIGH Severity",
                "",
                "| File | Line | Current | Suggested | Context |",
                "| ---- | ---- | ------- | --------- | ------- |",
            ]
        )
        for f in high_findings:
            ctx = f.context[:50] + "..." if len(f.context) > 50 else f.context
            report_lines.append(
                f"| {f.file_path} | {f.line_number} | {f.current_value}px | {f.suggested_value}px | `{ctx}` |"
            )
        report_lines.append("")

    if medium_findings:
        report_lines.extend(
            [
                "### 🟡 MEDIUM Severity",
                "",
                "| File | Line | Current | Suggested | Context |",
                "| ---- | ---- | ------- | --------- | ------- |",
            ]
        )
        for f in medium_findings:
            ctx = f.context[:50] + "..." if len(f.context) > 50 else f.context
            report_lines.append(
                f"| {f.file_path} | {f.line_number} | {f.current_value}px | {f.suggested_value}px | `{ctx}` |"
            )
        report_lines.append("")

    if low_findings:
        report_lines.extend(
            [
                "### 🟢 LOW Severity",
                "",
                "| File | Line | Current | Suggested | Context |",
                "| ---- | ---- | ------- | --------- | ------- |",
            ]
        )
        for f in low_findings:
            ctx = f.context[:50] + "..." if len(f.context) > 50 else f.context
            report_lines.append(
                f"| {f.file_path} | {f.line_number} | {f.current_value}px | {f.suggested_value}px | `{ctx}` |"
            )
        report_lines.append("")

    # Findings by component
    report_lines.extend(
        [
            "---",
            "",
            "## Findings by Component",
            "",
        ]
    )

    components: Dict[str, List[Finding]] = {}
    for f in result.findings:
        comp = f.component or "unknown"
        if comp not in components:
            components[comp] = []
        components[comp].append(f)

    for comp, findings in sorted(components.items()):
        report_lines.append(f"### {comp}")
        report_lines.append("")
        report_lines.append(f"- Total findings: {len(findings)}")
        report_lines.append(
            f"- HIGH: {len([f for f in findings if f.severity == SEVERITY_HIGH])}"
        )
        report_lines.append(
            f"- MEDIUM: {len([f for f in findings if f.severity == SEVERITY_MEDIUM])}"
        )
        report_lines.append(
            f"- LOW: {len([f for f in findings if f.severity == SEVERITY_LOW])}"
        )
        report_lines.append("")

    # Recommendations
    report_lines.extend(
        [
            "---",
            "",
            "## Recommendations",
            "",
            "### Immediate Actions (HIGH Severity)",
            "",
        ]
    )

    if high_findings:
        for f in high_findings[:5]:  # Top 5
            report_lines.append(f"1. **{f.file_path}:{f.line_number}**")
            report_lines.append(
                f"   - Change `border_radius={f.current_value}` to `border_radius={f.suggested_value}`"
            )
            report_lines.append(f"   - Context: `{f.context[:60]}...`")
            report_lines.append("")
    else:
        report_lines.append("No HIGH severity findings.")
        report_lines.append("")

    report_lines.extend(
        [
            "### Migration Pattern",
            "",
            "```python",
            "# Before",
            "pygame.draw.rect(surface, color, rect, border_radius=8)",
            "",
            "# After (using constants)",
            "from kaiju_guardians.ui.core.borders import BorderRadius",
            "pygame.draw.rect(surface, color, rect, border_radius=BorderRadius.LG)  # 9px",
            "```",
            "",
            "### Theme Integration",
            "",
            "```python",
            "# Use theme.get_border_radius() for component-specific values",
            "radius = self._theme.get_border_radius('panel') if self._theme else BorderRadius.PANEL",
            "```",
            "",
        ]
    )

    # Write report
    output_path.write_text("\n".join(report_lines), encoding="utf-8")
    logger.info(f"Report written to: {output_path}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(description="Audit border radius compliance")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    parser.add_argument(
        "--output-json", action="store_true", help="Output JSON results"
    )
    parser.add_argument(
        "--report", "-r", action="store_true", help="Generate Markdown report"
    )
    args = parser.parse_args()

    root_path = Path(__file__).resolve().parents[2]

    logger.info("Starting Border Radius Audit...")
    logger.info(f"Root path: {root_path}")

    auditor = BorderAuditor(root_path, verbose=args.verbose)
    result = auditor.audit()

    # Print summary
    print("\n" + "=" * 60)
    print("BORDER RADIUS AUDIT RESULTS")
    print("=" * 60)
    print(f"\nFiles scanned: {result.files_scanned}")
    print(f"\nBorder Radius:")
    print(f"  - Total usages: {result.total_radius_usages}")
    print(f"  - Compliant: {result.compliant_radii}")
    print(f"  - Non-compliant: {result.non_compliant_radii}")
    print(f"  - Compliance rate: {result.radius_compliance_rate:.1f}%")
    print(f"\nBorder Width:")
    print(f"  - Total usages: {result.total_width_usages}")
    print(f"  - Compliant: {result.compliant_widths}")
    print(f"  - Non-compliant: {result.non_compliant_widths}")
    print(f"  - Compliance rate: {result.width_compliance_rate:.1f}%")
    print(f"\nFindings by Severity:")
    print(
        f"  - HIGH: {len([f for f in result.findings if f.severity == SEVERITY_HIGH])}"
    )
    print(
        f"  - MEDIUM: {len([f for f in result.findings if f.severity == SEVERITY_MEDIUM])}"
    )
    print(f"  - LOW: {len([f for f in result.findings if f.severity == SEVERITY_LOW])}")
    print("=" * 60 + "\n")

    if args.output_json:
        json_path = root_path / "reports" / "border_audit_results.json"
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(result.to_dict(), indent=2),
            encoding="utf-8",
        )
        logger.info(f"JSON output written to: {json_path}")

    if args.report:
        report_path = (
            root_path / "docs" / "reports" / "vis_006_border_radius_findings.md"
        )
        report_path.parent.mkdir(parents=True, exist_ok=True)
        generate_report(result, report_path)

    # Return non-zero if HIGH severity findings
    high_count = len([f for f in result.findings if f.severity == SEVERITY_HIGH])
    return 1 if high_count > 0 else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Touch Target Audit Script - VIS-009

Scans UI components for touch targets below the 48px minimum
(WCAG 2.5.5 Target Size Level AAA, and 44px for Level AA).

WCAG 2.5.5 Target Size (Enhanced) Level AAA:
- Touch targets should be at least 48x48px
- Exceptions: inline links, native controls, essential presentation

WCAG 2.5.8 Target Size (Minimum) Level AA:
- Touch targets should be at least 24x24px
- OR have 24px spacing between targets

Design System v2.0 Minimum Touch Targets:
- Primary interactive elements: 48x48px
- Secondary elements: 44x44px
- Compact elements (with adequate spacing): 36x36px

Usage:
    python scripts/qa/touch_target_audit.py [--verbose] [--report]
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))


class Severity(Enum):
    """Finding severity levels."""

    HIGH = auto()  # Below 44px (Level AA violation)
    MEDIUM = auto()  # Between 44-48px (Level AAA violation)
    LOW = auto()  # Minor spacing issues
    INFO = auto()  # Informational only


class FindingCategory(Enum):
    """Categories of touch target findings."""

    BELOW_MINIMUM = auto()  # Below 44px minimum
    BELOW_RECOMMENDED = auto()  # Below 48px recommended
    INSUFFICIENT_SPACING = auto()  # Not enough space between targets
    HARDCODED_SIZE = auto()  # Hardcoded size instead of constants


@dataclass
class TouchTargetFinding:
    """A single touch target audit finding."""

    file_path: str
    line_number: int
    category: FindingCategory
    severity: Severity
    element_type: str
    current_size: Tuple[int, int]  # (width, height)
    recommended_size: Tuple[int, int]
    context: str
    code_snippet: str
    description: str
    can_autofix: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "category": self.category.name,
            "severity": self.severity.name,
            "element_type": self.element_type,
            "current_size": list(self.current_size),
            "recommended_size": list(self.recommended_size),
            "context": self.context,
            "code_snippet": self.code_snippet,
            "description": self.description,
            "can_autofix": self.can_autofix,
        }


@dataclass
class TouchTargetAuditResults:
    """Complete audit results."""

    findings: List[TouchTargetFinding] = field(default_factory=list)
    files_scanned: int = 0
    files_with_issues: Set[str] = field(default_factory=set)
    total_touch_targets: int = 0
    compliant_targets: int = 0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def compliance_rate(self) -> float:
        """Calculate compliance rate as percentage."""
        if self.total_touch_targets == 0:
            return 100.0
        return (self.compliant_targets / self.total_touch_targets) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "timestamp": self.timestamp,
            "summary": {
                "files_scanned": self.files_scanned,
                "files_with_issues": len(self.files_with_issues),
                "total_touch_targets": self.total_touch_targets,
                "compliant_targets": self.compliant_targets,
                "compliance_rate": f"{self.compliance_rate:.1f}%",
                "total_findings": len(self.findings),
                "by_severity": self._count_by_severity(),
                "by_category": self._count_by_category(),
            },
            "findings": [f.to_dict() for f in self.findings],
            "files_with_issues": sorted(self.files_with_issues),
        }

    def _count_by_severity(self) -> Dict[str, int]:
        """Count findings by severity."""
        counts = {s.name: 0 for s in Severity}
        for finding in self.findings:
            counts[finding.severity.name] += 1
        return counts

    def _count_by_category(self) -> Dict[str, int]:
        """Count findings by category."""
        counts = {c.name: 0 for c in FindingCategory}
        for finding in self.findings:
            counts[finding.category.name] += 1
        return counts


class TouchTargetConstants:
    """Touch target size constants."""

    # WCAG 2.5.5 (Level AAA) - Recommended
    RECOMMENDED_SIZE: int = 48

    # WCAG 2.5.8 (Level AA) - Minimum
    MINIMUM_SIZE: int = 44

    # Compact mode (with adequate spacing)
    COMPACT_SIZE: int = 36

    # Absolute minimum (should not go below)
    ABSOLUTE_MINIMUM: int = 24

    # Valid sizes for the design system
    VALID_SIZES: Set[int] = {24, 32, 36, 40, 44, 48, 56, 64}


class TouchTargetAuditor:
    """Audits Python files for touch target compliance."""

    # Patterns to detect touch target sizes
    SIZE_PATTERNS = [
        # Button sizes
        r"button_size\s*[=:]\s*\(?\s*(\d+)\s*,\s*(\d+)\s*\)?",
        r"BUTTON_SIZE\s*[=:]\s*\(?\s*(\d+)\s*,\s*(\d+)\s*\)?",
        r"button_width\s*[=:]\s*(\d+)",
        r"button_height\s*[=:]\s*(\d+)",
        # Menu item heights
        r"item_height\s*[=:]\s*(\d+)",
        r"ITEM_HEIGHT\s*[=:]\s*(\d+)",
        r"MENU_ITEM_HEIGHT\s*[=:]\s*(\d+)",
        r"row_height\s*[=:]\s*(\d+)",
        # Touch target explicit
        r"touch_target\s*[=:]\s*\(?\s*(\d+)\s*,\s*(\d+)\s*\)?",
        r"hit_area\s*[=:]\s*\(?\s*(\d+)\s*,\s*(\d+)\s*\)?",
        # Tab sizes
        r"tab_height\s*[=:]\s*(\d+)",
        r"TAB_HEIGHT\s*[=:]\s*(\d+)",
        # Icon button sizes
        r"icon_size\s*[=:]\s*(\d+)",
        r"ICON_SIZE\s*[=:]\s*(\d+)",
        # Checkbox/toggle sizes
        r"checkbox_size\s*[=:]\s*(\d+)",
        r"toggle_size\s*[=:]\s*(\d+)",
        # Slider thumb
        r"thumb_size\s*[=:]\s*(\d+)",
        r"THUMB_SIZE\s*[=:]\s*(\d+)",
        # Rect definitions with small sizes
        r"pygame\.Rect\s*\(\s*\d+\s*,\s*\d+\s*,\s*(\d+)\s*,\s*(\d+)\s*\)",
    ]

    # Context patterns to identify element types
    CONTEXT_PATTERNS = {
        "button": [r"button|btn|action|submit|click"],
        "menu_item": [r"menu|item|option|nav|list"],
        "tab": [r"tab|panel|category"],
        "icon": [r"icon|symbol"],
        "checkbox": [r"checkbox|check|toggle|switch"],
        "slider": [r"slider|thumb|drag|scroll"],
        "dropdown": [r"dropdown|select|arrow|expand"],
        "close": [r"close|dismiss|x_button|exit"],
    }

    # Files/patterns to exclude
    EXCLUDE_PATTERNS = [
        r"MIN_TOUCH_TARGET",
        r"MINIMUM_SIZE",
        r"min_size",
        r"max_size",
        r"render\s*\(",  # Render calls not touch targets
        r"font\.size",  # Font sizes
        r"get_font",  # Font calls
        r"border_radius",  # Border radius
    ]

    # Files to skip
    EXCLUDE_FILES = [
        "text_scaling.py",
        "typography.py",
        "spacing.py",
        "borders.py",
        "animation_easing.py",
    ]

    def __init__(self, src_root: Path, verbose: bool = False):
        """Initialize auditor."""
        self.src_root = src_root
        self.verbose = verbose
        self.results = TouchTargetAuditResults()

    def audit_directory(self, directory: Path) -> TouchTargetAuditResults:
        """Audit all Python files in directory."""
        for py_file in directory.rglob("*.py"):
            # Skip test files and __pycache__
            if "__pycache__" in str(py_file) or "test_" in py_file.name:
                continue
            if py_file.name in self.EXCLUDE_FILES:
                if self.verbose:
                    print(f"Skipping excluded file: {py_file.name}")
                continue
            self.audit_file(py_file)

        return self.results

    def audit_file(self, file_path: Path) -> None:
        """Audit a single Python file."""
        try:
            content = file_path.read_text(encoding="utf-8")
            lines = content.split("\n")
            self.results.files_scanned += 1

            if self.verbose:
                print(f"Scanning: {file_path.relative_to(self.src_root)}")

            # Scan for size patterns
            for i, line in enumerate(lines, 1):
                # Skip excluded patterns
                if any(
                    re.search(p, line, re.IGNORECASE) for p in self.EXCLUDE_PATTERNS
                ):
                    continue

                self._check_line_for_targets(file_path, i, line, lines)

        except Exception as e:
            if self.verbose:
                print(f"Error scanning {file_path}: {e}")

    def _check_line_for_targets(
        self,
        file_path: Path,
        line_number: int,
        line: str,
        lines: List[str],
    ) -> None:
        """Check a line for touch target size definitions."""
        rel_path = str(file_path.relative_to(self.src_root))

        for pattern in self.SIZE_PATTERNS:
            matches = re.findall(pattern, line, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    if len(match) == 2:
                        try:
                            width = int(match[0])
                            height = int(match[1])
                            self._record_touch_target(
                                file_path,
                                line_number,
                                (width, height),
                                line.strip(),
                                lines,
                            )
                        except ValueError:
                            continue
                else:
                    # Single dimension (height or square size)
                    try:
                        size = int(match)
                        # Only flag if it looks like a touch target
                        if self._is_likely_touch_target(line):
                            self._record_touch_target(
                                file_path,
                                line_number,
                                (size, size),
                                line.strip(),
                                lines,
                            )
                    except ValueError:
                        continue

    def _is_likely_touch_target(self, line: str) -> bool:
        """Check if a line likely defines a touch target."""
        line_lower = line.lower()
        keywords = [
            "button",
            "menu",
            "item",
            "tab",
            "checkbox",
            "toggle",
            "slider",
            "thumb",
            "dropdown",
            "click",
            "touch",
            "hit",
            "select",
            "option",
        ]
        return any(kw in line_lower for kw in keywords)

    def _record_touch_target(
        self,
        file_path: Path,
        line_number: int,
        size: Tuple[int, int],
        code_snippet: str,
        lines: List[str],
    ) -> None:
        """Record a touch target and create finding if non-compliant."""
        self.results.total_touch_targets += 1
        rel_path = str(file_path.relative_to(self.src_root))

        width, height = size
        min_dim = min(width, height)

        # Infer element type
        element_type = self._infer_element_type(code_snippet)

        # Check compliance
        if min_dim >= TouchTargetConstants.RECOMMENDED_SIZE:
            self.results.compliant_targets += 1
            return

        # Determine severity and category
        if min_dim < TouchTargetConstants.ABSOLUTE_MINIMUM:
            severity = Severity.HIGH
            category = FindingCategory.BELOW_MINIMUM
            description = (
                f"Touch target {width}x{height}px is critically small. "
                f"WCAG 2.5.8 requires minimum 24px."
            )
        elif min_dim < TouchTargetConstants.MINIMUM_SIZE:
            severity = Severity.HIGH
            category = FindingCategory.BELOW_MINIMUM
            description = (
                f"Touch target {width}x{height}px is below WCAG 2.5.8 Level AA "
                f"minimum ({TouchTargetConstants.MINIMUM_SIZE}px)."
            )
        else:
            severity = Severity.MEDIUM
            category = FindingCategory.BELOW_RECOMMENDED
            description = (
                f"Touch target {width}x{height}px is below WCAG 2.5.5 Level AAA "
                f"recommended size ({TouchTargetConstants.RECOMMENDED_SIZE}px)."
            )

        # Calculate recommended size
        recommended = (
            max(width, TouchTargetConstants.RECOMMENDED_SIZE),
            max(height, TouchTargetConstants.RECOMMENDED_SIZE),
        )

        finding = TouchTargetFinding(
            file_path=rel_path,
            line_number=line_number,
            category=category,
            severity=severity,
            element_type=element_type,
            current_size=size,
            recommended_size=recommended,
            context=element_type,
            code_snippet=code_snippet,
            description=description,
            can_autofix=min_dim >= TouchTargetConstants.COMPACT_SIZE,
        )

        self.results.findings.append(finding)
        self.results.files_with_issues.add(rel_path)

        if self.verbose:
            print(
                f"  [{severity.name}] Line {line_number}: {width}x{height}px "
                f"-> {recommended[0]}x{recommended[1]}px ({element_type})"
            )

    def _infer_element_type(self, code_line: str) -> str:
        """Infer the element type from code."""
        code_lower = code_line.lower()

        for element_type, patterns in self.CONTEXT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, code_lower):
                    return element_type

        return "unknown"


def generate_report(results: TouchTargetAuditResults, output_path: Path) -> None:
    """Generate a Markdown findings report."""
    report_lines = [
        "# VIS-009: Touch Target Expansion - Findings Report",
        "",
        f"**Generated**: {results.timestamp}",
        f"**Status**: {'PASS' if results.compliance_rate >= 90 else 'NEEDS WORK'}",
        "",
        "## Executive Summary",
        "",
        "| Metric | Value |",
        "| ------ | ----- |",
        f"| Files Scanned | {results.files_scanned} |",
        f"| Files with Issues | {len(results.files_with_issues)} |",
        f"| Total Touch Targets | {results.total_touch_targets} |",
        f"| Compliant Targets | {results.compliant_targets} |",
        f"| **Compliance Rate** | **{results.compliance_rate:.1f}%** |",
        "",
        "## WCAG Guidelines",
        "",
        "| Level | Requirement | Size |",
        "| ----- | ----------- | ---- |",
        "| AAA | 2.5.5 Target Size (Enhanced) | 48x48px |",
        "| AA | 2.5.8 Target Size (Minimum) | 44x44px (or 24px spacing) |",
        "",
        "## Findings by Severity",
        "",
    ]

    by_severity = results._count_by_severity()
    for severity in Severity:
        count = by_severity[severity.name]
        if count > 0:
            report_lines.append(f"- **{severity.name}**: {count} findings")

    if len(results.findings) == 0:
        report_lines.append("- ✅ No issues found!")

    report_lines.extend(
        [
            "",
            "## Design System v2.0 Touch Target Scale",
            "",
            "| Size | Use Case |",
            "| ---- | -------- |",
            "| 48px | Primary buttons, main CTAs, important actions |",
            "| 44px | Standard buttons, menu items |",
            "| 36px | Compact elements with adequate spacing |",
            "| 24px | Icon-only buttons (must have spacing) |",
            "",
            "## Detailed Findings",
            "",
        ]
    )

    # Group findings by file
    findings_by_file: Dict[str, List[TouchTargetFinding]] = {}
    for finding in results.findings:
        if finding.file_path not in findings_by_file:
            findings_by_file[finding.file_path] = []
        findings_by_file[finding.file_path].append(finding)

    if findings_by_file:
        for file_path, findings in sorted(findings_by_file.items()):
            report_lines.append(f"### {file_path}")
            report_lines.append("")
            report_lines.append(
                "| Line | Element | Current | Recommended | Severity | Description |"
            )
            report_lines.append(
                "| ---- | ------- | ------- | ----------- | -------- | ----------- |"
            )

            for f in sorted(findings, key=lambda x: x.line_number):
                curr = f"{f.current_size[0]}x{f.current_size[1]}"
                rec = f"{f.recommended_size[0]}x{f.recommended_size[1]}"
                report_lines.append(
                    f"| {f.line_number} | {f.element_type} | {curr} | {rec} | "
                    f"{f.severity.name} | {f.description} |"
                )
            report_lines.append("")
    else:
        report_lines.append("✅ All touch targets meet recommended sizes!")
        report_lines.append("")

    report_lines.extend(
        [
            "## Recommendations",
            "",
            "1. **Increase Small Targets**: Expand all targets below 44px to at least 44x44px",
            "2. **Add Padding**: For icon buttons, add invisible hit area padding",
            "3. **Use Constants**: Reference `TouchTargetConstants` from `ui/core/touch_targets.py`",
            "4. **Test on Touch Devices**: Verify usability on tablets and touch screens",
            "",
            "## Implementation Pattern",
            "",
            "```python",
            "from kaiju_guardians.ui.core.touch_targets import TouchTargetSize",
            "",
            "# Use semantic touch target constants",
            "button_size = (TouchTargetSize.PRIMARY, TouchTargetSize.PRIMARY)  # 48x48",
            "menu_item_height = TouchTargetSize.STANDARD  # 44px",
            "compact_icon_size = TouchTargetSize.COMPACT  # 36px (with spacing)",
            "```",
            "",
        ]
    )

    output_path.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"Generated findings report: {output_path}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Audit UI components for touch target compliance"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )
    parser.add_argument(
        "--report", "-r", action="store_true", help="Generate findings report"
    )
    parser.add_argument("--json", "-j", action="store_true", help="Output JSON results")

    args = parser.parse_args()

    # Determine paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    src_root = project_root / "src"
    ui_dir = src_root / "kaiju_guardians" / "ui"
    reports_dir = project_root / "docs" / "reports"

    # Run audit
    print("=" * 60)
    print("VIS-009: Touch Target Expansion Audit")
    print("=" * 60)
    print()

    auditor = TouchTargetAuditor(src_root, verbose=args.verbose)
    results = auditor.audit_directory(ui_dir)

    # Print summary
    print()
    print("=" * 60)
    print("AUDIT SUMMARY")
    print("=" * 60)
    print(f"Files scanned:       {results.files_scanned}")
    print(f"Files with issues:   {len(results.files_with_issues)}")
    print(f"Total touch targets: {results.total_touch_targets}")
    print(f"Compliant targets:   {results.compliant_targets}")
    print(f"Compliance rate:     {results.compliance_rate:.1f}%")
    print()
    print("Findings by severity:")
    for severity, count in results._count_by_severity().items():
        if count > 0:
            print(f"  {severity}: {count}")
    print()

    # Output JSON if requested
    if args.json:
        print(json.dumps(results.to_dict(), indent=2))

    # Generate report if requested
    if args.report:
        reports_dir.mkdir(parents=True, exist_ok=True)
        report_path = reports_dir / "vis_009_touch_target_findings.md"
        generate_report(results, report_path)

    # Return exit code based on HIGH severity findings
    high_count = results._count_by_severity()["HIGH"]
    if high_count > 0:
        print(f"WARNING: {high_count} HIGH severity findings need attention!")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

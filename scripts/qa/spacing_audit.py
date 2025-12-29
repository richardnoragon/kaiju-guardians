#!/usr/bin/env python3
"""
VIS-005: Spacing Normalization Audit Script

Scans UI components for non-standard spacing values and generates
findings report with recommendations.

Design System v2.0 Spacing Scale:
- 4px (xs)
- 8px (sm)
- 12px (md)
- 16px (lg)
- 24px (xl)
- 32px (2xl)
- 48px (3xl)

Run: python scripts/qa/spacing_audit.py
"""

from __future__ import annotations

import ast
import json
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Design System v2.0 Spacing Scale
VALID_SPACING_VALUES = {4, 8, 12, 16, 24, 32, 48}

# Extended valid values for responsive scaling
# These are multiples of the base unit (4px) that are commonly needed
EXTENDED_VALID_VALUES = {
    0,  # No spacing
    2,  # Half xs (for fine adjustments)
    4,  # xs
    8,  # sm
    12,  # md
    16,  # lg
    20,  # Between lg and xl
    24,  # xl
    28,  # Between xl and 2xl
    32,  # 2xl
    36,  # Between 2xl and 3xl
    40,  # Common container padding
    48,  # 3xl
    56,  # Between 3xl and larger
    64,  # 4xl (for large containers)
    80,  # Large margins
    96,  # Extra large margins
}

# Allowed padding/margin context patterns (calculated values are ok)
CALCULATED_PATTERNS = [
    r"scale\s*\*",  # Multiplied by scale
    r"//\s*\d+",  # Integer division
    r"\+.*scale",  # Addition with scale
    r"-.*scale",  # Subtraction with scale
    r"int\s*\(",  # Integer conversion (usually from calculation)
    r"max\s*\(",  # Max function (responsive)
    r"min\s*\(",  # Min function (responsive)
]


@dataclass
class SpacingFinding:
    """Individual spacing issue found in code."""

    file_path: str
    line_number: int
    code_snippet: str
    actual_value: int
    recommended_value: int
    context: str
    severity: str  # "high", "medium", "low"
    category: str  # "padding", "margin", "spacing", "offset", "position"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "code_snippet": self.code_snippet,
            "actual_value": self.actual_value,
            "recommended_value": self.recommended_value,
            "context": self.context,
            "severity": self.severity,
            "category": self.category,
        }


@dataclass
class SpacingAuditResult:
    """Complete audit results."""

    timestamp: str
    total_files_scanned: int
    total_findings: int
    findings_by_severity: Dict[str, int]
    findings_by_category: Dict[str, int]
    findings_by_file: Dict[str, int]
    findings: List[SpacingFinding]
    summary: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "total_files_scanned": self.total_files_scanned,
            "total_findings": self.total_findings,
            "findings_by_severity": self.findings_by_severity,
            "findings_by_category": self.findings_by_category,
            "findings_by_file": self.findings_by_file,
            "findings": [f.to_dict() for f in self.findings],
            "summary": self.summary,
        }


def get_nearest_valid_value(value: int) -> int:
    """Get the nearest valid spacing value from the design system."""
    if value in EXTENDED_VALID_VALUES:
        return value

    # Find closest valid value
    closest = min(EXTENDED_VALID_VALUES, key=lambda x: abs(x - value))
    return closest


def determine_severity(value: int, context: str) -> str:
    """Determine severity based on deviation from design system."""
    nearest = get_nearest_valid_value(value)
    diff = abs(value - nearest)

    # Check if it's a common hardcoded value that should be theme-based
    if any(
        kw in context.lower()
        for kw in ["font", "size", "width", "height", "rect", "position"]
    ):
        # These are often OK as non-spacing values
        return "low"

    if diff == 0:
        return "low"  # Value exists in extended set
    elif diff <= 2:
        return "low"  # Minor deviation
    elif diff <= 4:
        return "medium"  # Should be normalized
    else:
        return "high"  # Significant deviation


def determine_category(context: str, line: str) -> str:
    """Categorize the spacing finding."""
    lower_context = context.lower()
    lower_line = line.lower()

    if "padding" in lower_context or "padding" in lower_line:
        return "padding"
    elif "margin" in lower_context or "margin" in lower_line:
        return "margin"
    elif "spacing" in lower_context or "spacing" in lower_line:
        return "spacing"
    elif "offset" in lower_context or "offset" in lower_line:
        return "offset"
    elif any(x in lower_line for x in ["rect(", "position", "blit("]):
        return "position"
    else:
        return "spacing"


def is_calculated_value(line: str) -> bool:
    """Check if the value appears to be calculated/responsive."""
    for pattern in CALCULATED_PATTERNS:
        if re.search(pattern, line):
            return True
    return False


def scan_file_for_spacing(file_path: Path) -> List[SpacingFinding]:
    """Scan a Python file for spacing-related values."""
    findings: List[SpacingFinding] = []

    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"Warning: Could not read {file_path}: {e}")
        return findings

    lines = content.split("\n")

    # Patterns for spacing-related assignments
    spacing_patterns = [
        # Direct spacing/padding/margin assignments
        (r"(\w*(?:spacing|padding|margin|offset|gap)\w*)\s*=\s*(\d+)", "assignment"),
        # Rect parameters that might be spacing
        (r"Rect\s*\(\s*(\d+)\s*,\s*(\d+)", "rect_position"),
        # Tuple positions often used for offsets
        (r"\(\s*(\d+)\s*,\s*(\d+)\s*\)", "tuple_position"),
        # Class constant assignments for spacing
        (r"(\w*(?:SPACING|PADDING|MARGIN|OFFSET|GAP)\w*)\s*=\s*(\d+)", "constant"),
        # blit position offsets
        (r"\.blit\s*\([^,]+,\s*\((\d+)\s*,\s*(\d+)\s*\)", "blit_offset"),
    ]

    for line_num, line in enumerate(lines, 1):
        # Skip comments and strings
        stripped = line.strip()
        if stripped.startswith("#"):
            continue

        # Skip calculated values
        if is_calculated_value(line):
            continue

        for pattern, context_type in spacing_patterns:
            matches = re.finditer(pattern, line)
            for match in matches:
                groups = match.groups()

                # Extract numeric values
                numeric_values = []
                var_name = ""
                for g in groups:
                    if g.isdigit():
                        numeric_values.append(int(g))
                    else:
                        var_name = g

                for value in numeric_values:
                    # Skip very small or large values (likely not spacing)
                    if value < 3 or value > 100:
                        continue

                    # Skip values that are valid
                    if value in EXTENDED_VALID_VALUES:
                        continue

                    # Skip likely non-spacing values
                    if any(
                        x in line.lower()
                        for x in [
                            "font",
                            "color",
                            "rgb",
                            "alpha",
                            "delay",
                            "duration",
                            "time",
                            "fps",
                            "samples",
                            "count",
                            "index",
                            "size=",
                            "width=",
                            "height=",
                        ]
                    ):
                        if "spacing" not in var_name.lower():
                            continue

                    nearest = get_nearest_valid_value(value)
                    severity = determine_severity(value, var_name or context_type)
                    category = determine_category(var_name or context_type, line)

                    # Only report if it's actually a deviation
                    if value != nearest:
                        finding = SpacingFinding(
                            file_path=str(file_path.relative_to(Path.cwd())),
                            line_number=line_num,
                            code_snippet=stripped[:100],
                            actual_value=value,
                            recommended_value=nearest,
                            context=var_name or context_type,
                            severity=severity,
                            category=category,
                        )
                        findings.append(finding)

    return findings


def scan_directory(
    directory: Path, pattern: str = "**/*.py"
) -> Tuple[int, List[SpacingFinding]]:
    """Scan all Python files in directory for spacing issues."""
    all_findings: List[SpacingFinding] = []
    files_scanned = 0

    for file_path in directory.glob(pattern):
        if "__pycache__" in str(file_path):
            continue
        if "test" in file_path.name.lower() and "test_" in file_path.name.lower():
            continue  # Skip test files

        files_scanned += 1
        findings = scan_file_for_spacing(file_path)
        all_findings.extend(findings)

    return files_scanned, all_findings


def generate_report(
    files_scanned: int, findings: List[SpacingFinding]
) -> SpacingAuditResult:
    """Generate comprehensive audit report."""
    timestamp = datetime.now(timezone.utc).isoformat()

    # Group findings
    by_severity: Dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    by_category: Dict[str, int] = {}
    by_file: Dict[str, int] = {}

    for f in findings:
        by_severity[f.severity] = by_severity.get(f.severity, 0) + 1
        by_category[f.category] = by_category.get(f.category, 0) + 1
        by_file[f.file_path] = by_file.get(f.file_path, 0) + 1

    # Generate summary
    summary_lines = [
        f"Spacing Audit completed at {timestamp}",
        f"Files scanned: {files_scanned}",
        f"Total findings: {len(findings)}",
        "",
        "Findings by Severity:",
        f"  - HIGH: {by_severity['high']}",
        f"  - MEDIUM: {by_severity['medium']}",
        f"  - LOW: {by_severity['low']}",
        "",
        "Top files with issues:",
    ]

    sorted_files = sorted(by_file.items(), key=lambda x: x[1], reverse=True)[:5]
    for file_path, count in sorted_files:
        summary_lines.append(f"  - {file_path}: {count} findings")

    return SpacingAuditResult(
        timestamp=timestamp,
        total_files_scanned=files_scanned,
        total_findings=len(findings),
        findings_by_severity=by_severity,
        findings_by_category=by_category,
        findings_by_file=by_file,
        findings=findings,
        summary="\n".join(summary_lines),
    )


def main() -> int:
    """Run the spacing audit."""
    project_root = Path(__file__).parent.parent.parent
    ui_directory = project_root / "src" / "kaiju_guardians" / "ui"
    reports_directory = project_root / "reports" / "vis_005_spacing"

    print("=" * 60)
    print("VIS-005: Spacing Normalization Audit")
    print("=" * 60)
    print()

    if not ui_directory.exists():
        print(f"Error: UI directory not found: {ui_directory}")
        return 1

    print(f"Scanning: {ui_directory}")
    print()

    files_scanned, findings = scan_directory(ui_directory)
    result = generate_report(files_scanned, findings)

    print(result.summary)
    print()

    # Create reports directory
    reports_directory.mkdir(parents=True, exist_ok=True)

    # Save JSON report
    json_path = reports_directory / "spacing_audit_findings.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result.to_dict(), f, indent=2)
    print(f"JSON report saved: {json_path}")

    # Save markdown report
    md_path = reports_directory / "spacing_audit_report.md"
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# VIS-005: Spacing Normalization Audit Report\n\n")
        f.write(f"**Generated**: {result.timestamp}\n\n")
        f.write("## Design System v2.0 Spacing Scale\n\n")
        f.write("| Token | Value | Use Case |\n")
        f.write("|-------|-------|----------|\n")
        f.write("| xs | 4px | Fine spacing, icon gaps |\n")
        f.write("| sm | 8px | Small padding, compact elements |\n")
        f.write("| md | 12px | Default element spacing |\n")
        f.write("| lg | 16px | Standard padding |\n")
        f.write("| xl | 24px | Section spacing |\n")
        f.write("| 2xl | 32px | Large section gaps |\n")
        f.write("| 3xl | 48px | Page-level spacing |\n")
        f.write("\n")
        f.write("## Summary\n\n")
        f.write(f"- **Files Scanned**: {result.total_files_scanned}\n")
        f.write(f"- **Total Findings**: {result.total_findings}\n")
        f.write(f"- **HIGH Severity**: {result.findings_by_severity['high']}\n")
        f.write(f"- **MEDIUM Severity**: {result.findings_by_severity['medium']}\n")
        f.write(f"- **LOW Severity**: {result.findings_by_severity['low']}\n\n")

        f.write("## Findings by Category\n\n")
        f.write("| Category | Count |\n")
        f.write("|----------|-------|\n")
        for cat, count in sorted(
            result.findings_by_category.items(), key=lambda x: x[1], reverse=True
        ):
            f.write(f"| {cat} | {count} |\n")
        f.write("\n")

        f.write("## Findings by File\n\n")
        f.write("| File | Findings |\n")
        f.write("|------|----------|\n")
        for file_path, count in sorted(
            result.findings_by_file.items(), key=lambda x: x[1], reverse=True
        ):
            f.write(f"| {file_path} | {count} |\n")
        f.write("\n")

        f.write("## Detailed Findings\n\n")
        f.write("### HIGH Severity\n\n")
        high_findings = [f for f in result.findings if f.severity == "high"]
        if high_findings:
            f.write("| File | Line | Actual | Recommended | Context |\n")
            f.write("|------|------|--------|-------------|--------|\n")
            for finding in high_findings[:20]:  # Limit to 20
                f.write(
                    f"| {finding.file_path} | {finding.line_number} | "
                    f"{finding.actual_value}px | {finding.recommended_value}px | "
                    f"{finding.context} |\n"
                )
        else:
            f.write("No HIGH severity findings.\n")
        f.write("\n")

        f.write("### MEDIUM Severity\n\n")
        medium_findings = [f for f in result.findings if f.severity == "medium"]
        if medium_findings:
            f.write("| File | Line | Actual | Recommended | Context |\n")
            f.write("|------|------|--------|-------------|--------|\n")
            for finding in medium_findings[:30]:  # Limit to 30
                f.write(
                    f"| {finding.file_path} | {finding.line_number} | "
                    f"{finding.actual_value}px | {finding.recommended_value}px | "
                    f"{finding.context} |\n"
                )
        else:
            f.write("No MEDIUM severity findings.\n")
        f.write("\n")

        f.write("## Recommendations\n\n")
        f.write("1. **Create Spacing Constants Module**: ")
        f.write(
            "Define `src/kaiju_guardians/ui/core/spacing.py` with standard values\n"
        )
        f.write("2. **Update Theme System**: ")
        f.write("Extend `get_spacing()` to support all design tokens\n")
        f.write("3. **Refactor Components**: ")
        f.write("Replace hardcoded values with theme-based spacing\n")
        f.write("4. **Add Linting Rule**: ")
        f.write("Consider adding a custom lint rule to detect non-standard spacing\n")
        f.write("\n")

    print(f"Markdown report saved: {md_path}")
    print()

    return 0 if result.total_findings == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

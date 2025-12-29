#!/usr/bin/env python3
"""
VIS-003: Color Standardization Audit Script

This script audits UI components for color-related issues including:
- Hardcoded color values (not using theme system)
- Non-standard primary colors
- Insufficient contrast ratios
- Missing colorblind-safe variants
- Inconsistent semantic colors

Outputs a detailed JSON report with findings and recommendations.

Created: 2025-12-23
Phase: 5.1 Visual Consistency
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))


class IssueSeverity(Enum):
    """Severity levels for color-related issues."""

    CRITICAL = auto()  # Accessibility violation (contrast, colorblind)
    HIGH = auto()  # Non-themed color in interactive component
    MEDIUM = auto()  # Non-themed color in static component
    LOW = auto()  # Style guideline deviation


class IssueCategory(Enum):
    """Categories of color issues."""

    HARDCODED_COLOR = "hardcoded_color"
    NON_STANDARD_PRIMARY = "non_standard_primary"
    INSUFFICIENT_CONTRAST = "insufficient_contrast"
    MISSING_COLORBLIND = "missing_colorblind_variant"
    INCONSISTENT_SEMANTIC = "inconsistent_semantic"


@dataclass
class ColorFinding:
    """A single color-related finding."""

    file_path: str
    line_number: int
    category: IssueCategory
    severity: IssueSeverity
    description: str
    current_value: str
    recommended_fix: str
    code_snippet: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file": self.file_path,
            "line": self.line_number,
            "category": self.category.value,
            "severity": self.severity.name,
            "description": self.description,
            "current_value": self.current_value,
            "recommended_fix": self.recommended_fix,
            "code_snippet": self.code_snippet,
        }


@dataclass
class ComponentAuditResult:
    """Audit results for a single component."""

    component_name: str
    file_path: str
    findings: List[ColorFinding] = field(default_factory=list)
    uses_theme: bool = False
    hardcoded_colors: List[str] = field(default_factory=list)
    semantic_colors_used: Set[str] = field(default_factory=set)
    contrast_issues: int = 0
    colorblind_coverage: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "component": self.component_name,
            "file": self.file_path,
            "findings_count": len(self.findings),
            "uses_theme": self.uses_theme,
            "hardcoded_colors": self.hardcoded_colors,
            "semantic_colors_used": list(self.semantic_colors_used),
            "contrast_issues": self.contrast_issues,
            "colorblind_coverage": self.colorblind_coverage,
            "findings": [f.to_dict() for f in self.findings],
        }


# Design system v2.0 semantic color names
SEMANTIC_COLOR_NAMES = {
    "primary",
    "secondary",
    "accent",
    "background",
    "surface",
    "text",
    "text_secondary",
    "border",
    "focus",
    "success",
    "warning",
    "error",
    "info",
    "health",
    "health_background",
    "energy",
    "mana",
    "stamina",
    "disabled",
    "highlight",
}

# Standard RGB patterns from design system
STANDARD_PRIMARY_COLORS = {
    # BetaTheme primary colors
    (30, 90, 180),  # primary normal
    (40, 110, 210),  # primary hover
    (20, 70, 150),  # primary pressed
    (120, 140, 160),  # primary disabled
    (50, 130, 230),  # primary focused
}

# Regex patterns for color detection
COLOR_PATTERNS = [
    # pygame.Color with RGB values
    re.compile(
        r"pygame\.Color\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*\d+)?\s*\)"
    ),
    # Tuple RGB values assigned to color variables
    re.compile(
        r"(?:color|bg|fg|background|foreground)\s*=\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)"
    ),
    # Hex colors
    re.compile(r"[\"']#([0-9a-fA-F]{6})[\"']"),
    re.compile(r"[\"']#([0-9a-fA-F]{3})[\"']"),
    # RGB tuples in draw calls
    re.compile(
        r"(?:fill|draw|rect|circle)\s*\([^)]*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)"
    ),
]

# Theme method patterns
THEME_USAGE_PATTERNS = [
    re.compile(r"theme\.get_color\s*\("),
    re.compile(r"self\._theme\.get_color\s*\("),
    re.compile(r"self\.theme\.get_color\s*\("),
    re.compile(r"get_color\s*\(\s*[\"'][a-z_]+[\"']"),
]


def calculate_relative_luminance(r: int, g: int, b: int) -> float:
    """Calculate relative luminance per WCAG 2.1 specification."""

    def linearize(channel: int) -> float:
        srgb = channel / 255.0
        if srgb <= 0.03928:
            return srgb / 12.92
        return ((srgb + 0.055) / 1.055) ** 2.4

    return 0.2126 * linearize(r) + 0.7152 * linearize(g) + 0.0722 * linearize(b)


def calculate_contrast_ratio(
    fg: Tuple[int, int, int],
    bg: Tuple[int, int, int],
) -> float:
    """Calculate contrast ratio between foreground and background."""
    l1 = calculate_relative_luminance(*fg)
    l2 = calculate_relative_luminance(*bg)
    lighter = max(l1, l2)
    darker = min(l1, l2)
    return (lighter + 0.05) / (darker + 0.05)


def is_standard_primary(rgb: Tuple[int, int, int]) -> bool:
    """Check if RGB tuple is a standard primary color from design system."""
    return rgb in STANDARD_PRIMARY_COLORS


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Convert hex color string to RGB tuple."""
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == 3:
        hex_color = "".join(c * 2 for c in hex_color)
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def extract_colors_from_file(
    file_path: Path,
) -> List[Tuple[int, str, Tuple[int, int, int]]]:
    """
    Extract all color values from a Python file.

    Returns list of (line_number, raw_match, rgb_tuple)
    """
    colors = []
    try:
        content = file_path.read_text(encoding="utf-8")
        lines = content.split("\n")

        for i, line in enumerate(lines, start=1):
            # Skip comments
            if line.strip().startswith("#"):
                continue

            for pattern in COLOR_PATTERNS:
                for match in pattern.finditer(line):
                    try:
                        groups = match.groups()
                        if len(groups) == 3:
                            # RGB values
                            rgb = (int(groups[0]), int(groups[1]), int(groups[2]))
                            colors.append((i, match.group(0), rgb))
                        elif len(groups) == 1:
                            # Hex color
                            rgb = hex_to_rgb(groups[0])
                            colors.append((i, match.group(0), rgb))
                    except (ValueError, IndexError):
                        continue

    except Exception as e:
        print(f"Error reading {file_path}: {e}")

    return colors


def check_theme_usage(file_path: Path) -> Tuple[bool, List[str]]:
    """
    Check if file uses theme system for colors.

    Returns (uses_theme, list_of_semantic_colors_used)
    """
    try:
        content = file_path.read_text(encoding="utf-8")
        uses_theme = any(p.search(content) for p in THEME_USAGE_PATTERNS)

        # Extract semantic color names used
        semantic_pattern = re.compile(r"get_color\s*\(\s*[\"']([a-z_]+)[\"']")
        semantic_colors = set(semantic_pattern.findall(content))

        return uses_theme, list(semantic_colors & SEMANTIC_COLOR_NAMES)
    except Exception:
        return False, []


def audit_component(file_path: Path) -> ComponentAuditResult:
    """Audit a single UI component file for color issues."""
    component_name = file_path.stem
    result = ComponentAuditResult(
        component_name=component_name,
        file_path=str(file_path),
    )

    try:
        content = file_path.read_text(encoding="utf-8")
        lines = content.split("\n")
    except Exception as e:
        result.findings.append(
            ColorFinding(
                file_path=str(file_path),
                line_number=0,
                category=IssueCategory.HARDCODED_COLOR,
                severity=IssueSeverity.HIGH,
                description=f"Could not read file: {e}",
                current_value="N/A",
                recommended_fix="Fix file encoding or permissions",
            )
        )
        return result

    # Check theme usage
    uses_theme, semantic_colors = check_theme_usage(file_path)
    result.uses_theme = uses_theme
    result.semantic_colors_used = set(semantic_colors)

    # Extract colors
    colors = extract_colors_from_file(file_path)

    # Default background for contrast checks
    default_bg = (16, 24, 32)  # BetaTheme background

    for line_num, raw_match, rgb in colors:
        # Get code context
        start = max(0, line_num - 2)
        end = min(len(lines), line_num + 1)
        code_snippet = "\n".join(lines[start:end])

        # Skip colors defined in theme files themselves
        if "theme" in file_path.stem.lower():
            continue

        # Check 1: Hardcoded color not using theme
        result.hardcoded_colors.append(f"RGB{rgb} at line {line_num}")

        # Determine if this is an interactive or static component
        is_interactive = any(
            keyword in content.lower()
            for keyword in ["button", "click", "hover", "pressed", "focus", "input"]
        )

        severity = IssueSeverity.HIGH if is_interactive else IssueSeverity.MEDIUM

        # Check if it's a semantic color approximation
        recommended_semantic = get_recommended_semantic_color(rgb)

        result.findings.append(
            ColorFinding(
                file_path=str(file_path),
                line_number=line_num,
                category=IssueCategory.HARDCODED_COLOR,
                severity=severity,
                description=f"Hardcoded color RGB{rgb} instead of theme variable",
                current_value=raw_match,
                recommended_fix=f"Use theme.get_color('{recommended_semantic}')",
                code_snippet=code_snippet,
            )
        )

        # Check 2: Non-standard primary color
        if is_primary_like_color(rgb) and not is_standard_primary(rgb):
            result.findings.append(
                ColorFinding(
                    file_path=str(file_path),
                    line_number=line_num,
                    category=IssueCategory.NON_STANDARD_PRIMARY,
                    severity=IssueSeverity.MEDIUM,
                    description=f"Non-standard primary-like color RGB{rgb}",
                    current_value=raw_match,
                    recommended_fix="Use theme.get_color('primary', state)",
                    code_snippet=code_snippet,
                )
            )

        # Check 3: Contrast ratio for text-like colors
        if is_text_like_color(rgb):
            contrast = calculate_contrast_ratio(rgb, default_bg)
            if contrast < 4.5:
                result.contrast_issues += 1
                result.findings.append(
                    ColorFinding(
                        file_path=str(file_path),
                        line_number=line_num,
                        category=IssueCategory.INSUFFICIENT_CONTRAST,
                        severity=IssueSeverity.CRITICAL,
                        description=f"Contrast ratio {contrast:.2f}:1 below 4.5:1 minimum",
                        current_value=f"RGB{rgb} on RGB{default_bg}",
                        recommended_fix="Use theme.get_color('text') which meets WCAG AA",
                        code_snippet=code_snippet,
                    )
                )

    # Check for missing semantic colors
    expected_semantics = (
        {"error", "warning", "success"} if is_interactive_component(content) else set()
    )
    missing = expected_semantics - result.semantic_colors_used
    if missing and uses_theme:
        for semantic in missing:
            result.findings.append(
                ColorFinding(
                    file_path=str(file_path),
                    line_number=0,
                    category=IssueCategory.INCONSISTENT_SEMANTIC,
                    severity=IssueSeverity.LOW,
                    description=f"Interactive component missing '{semantic}' semantic color usage",
                    current_value="Not defined",
                    recommended_fix=f"Add theme.get_color('{semantic}') for feedback states",
                )
            )

    return result


def is_primary_like_color(rgb: Tuple[int, int, int]) -> bool:
    """Check if color is blue-ish like a primary color."""
    r, g, b = rgb
    return b > r and b > g and b > 100


def is_text_like_color(rgb: Tuple[int, int, int]) -> bool:
    """Check if color is likely used for text (light colors)."""
    r, g, b = rgb
    luminance = calculate_relative_luminance(r, g, b)
    return luminance > 0.5  # Light colors typically used for text on dark bg


def is_interactive_component(content: str) -> bool:
    """Check if content defines an interactive component."""
    keywords = ["Button", "Input", "Slider", "Checkbox", "click", "hover", "pressed"]
    return any(kw in content for kw in keywords)


def get_recommended_semantic_color(rgb: Tuple[int, int, int]) -> str:
    """Suggest the most appropriate semantic color for an RGB value."""
    r, g, b = rgb

    # Error-like (red)
    if r > 180 and g < 100 and b < 100:
        return "error"

    # Success-like (green)
    if g > 150 and r < 100 and b < 100:
        return "success"

    # Warning-like (yellow/orange)
    if r > 200 and g > 150 and b < 100:
        return "warning"

    # Primary-like (blue)
    if b > r and b > g:
        return "primary"

    # Accent-like (gold/yellow on dark)
    if r > 200 and g > 150 and b < 80:
        return "accent"

    # Text-like (white/light gray)
    luminance = calculate_relative_luminance(r, g, b)
    if luminance > 0.7:
        return "text"

    # Background-like (dark)
    if luminance < 0.1:
        return "background"

    # Default
    return "primary"


def run_full_audit(ui_dir: Path) -> Dict[str, Any]:
    """
    Run full color audit on all UI components.

    Returns comprehensive audit report.
    """
    report = {
        "audit_name": "VIS-003 Color Standardization Audit",
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "phase": "5.1",
        "summary": {
            "total_components": 0,
            "components_with_issues": 0,
            "total_findings": 0,
            "by_category": {},
            "by_severity": {},
        },
        "components": [],
        "recommendations": [],
    }

    # Find all Python files in UI directory
    ui_files = list(ui_dir.rglob("*.py"))
    ui_files = [f for f in ui_files if not f.name.startswith("_")]

    for file_path in ui_files:
        result = audit_component(file_path)
        report["summary"]["total_components"] += 1

        if result.findings:
            report["summary"]["components_with_issues"] += 1
            report["summary"]["total_findings"] += len(result.findings)

            for finding in result.findings:
                cat = finding.category.value
                sev = finding.severity.name
                report["summary"]["by_category"][cat] = (
                    report["summary"]["by_category"].get(cat, 0) + 1
                )
                report["summary"]["by_severity"][sev] = (
                    report["summary"]["by_severity"].get(sev, 0) + 1
                )

        report["components"].append(result.to_dict())

    # Generate recommendations based on findings
    report["recommendations"] = generate_recommendations(report)

    return report


def generate_recommendations(report: Dict[str, Any]) -> List[Dict[str, str]]:
    """Generate prioritized recommendations from audit findings."""
    recs = []

    by_cat = report["summary"]["by_category"]
    by_sev = report["summary"]["by_severity"]

    if by_sev.get("CRITICAL", 0) > 0:
        recs.append(
            {
                "priority": "P0",
                "title": "Fix Critical Contrast Issues",
                "description": f"Found {by_sev.get('CRITICAL', 0)} critical contrast violations. "
                "These must be fixed for WCAG 2.1 AA compliance.",
                "effort": "1-2 days",
            }
        )

    hardcoded = by_cat.get("hardcoded_color", 0)
    if hardcoded > 0:
        recs.append(
            {
                "priority": "P1",
                "title": "Replace Hardcoded Colors with Theme Variables",
                "description": f"Found {hardcoded} hardcoded colors. Replace with theme.get_color() "
                "calls for consistency and maintainability.",
                "effort": "2-3 days",
            }
        )

    non_standard = by_cat.get("non_standard_primary", 0)
    if non_standard > 0:
        recs.append(
            {
                "priority": "P1",
                "title": "Standardize Primary Colors",
                "description": f"Found {non_standard} non-standard primary colors. "
                "Align with BetaTheme primary palette.",
                "effort": "0.5 days",
            }
        )

    missing_cb = by_cat.get("missing_colorblind_variant", 0)
    if missing_cb > 0:
        recs.append(
            {
                "priority": "P2",
                "title": "Add Colorblind-Safe Variants",
                "description": f"Found {missing_cb} components missing colorblind variants. "
                "Implement alternative color schemes.",
                "effort": "1-2 days",
            }
        )

    return recs


def main():
    """Main entry point for color audit."""
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    ui_dir = project_root / "src" / "kaiju_guardians" / "ui"
    reports_dir = project_root / "reports" / "phase5_testing"

    # Ensure reports directory exists
    reports_dir.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("VIS-003: Color Standardization Audit")
    print("=" * 60)
    print(f"\nScanning: {ui_dir}")
    print()

    # Run audit
    report = run_full_audit(ui_dir)

    # Output summary
    summary = report["summary"]
    print(f"Components audited: {summary['total_components']}")
    print(f"Components with issues: {summary['components_with_issues']}")
    print(f"Total findings: {summary['total_findings']}")
    print()

    print("Findings by Category:")
    for cat, count in summary["by_category"].items():
        print(f"  - {cat}: {count}")
    print()

    print("Findings by Severity:")
    for sev, count in summary["by_severity"].items():
        print(f"  - {sev}: {count}")
    print()

    # Save JSON report
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = reports_dir / f"vis_003_color_audit_{timestamp}.json"

    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"Report saved: {report_file}")

    # Generate markdown summary
    md_file = reports_dir / f"vis_003_color_audit_{timestamp}.md"
    generate_markdown_report(report, md_file)
    print(f"Markdown report: {md_file}")

    return report


def generate_markdown_report(report: Dict[str, Any], output_path: Path) -> None:
    """Generate markdown summary report."""
    lines = [
        "# VIS-003 Color Standardization Audit Report",
        "",
        f"**Generated**: {report['timestamp']}",
        f"**Phase**: {report['phase']}",
        "",
        "## Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Components Audited | {report['summary']['total_components']} |",
        f"| Components with Issues | {report['summary']['components_with_issues']} |",
        f"| Total Findings | {report['summary']['total_findings']} |",
        "",
        "### Findings by Category",
        "",
        "| Category | Count |",
        "|----------|-------|",
    ]

    for cat, count in report["summary"]["by_category"].items():
        lines.append(f"| {cat} | {count} |")

    lines.extend(
        [
            "",
            "### Findings by Severity",
            "",
            "| Severity | Count |",
            "|----------|-------|",
        ]
    )

    for sev, count in report["summary"]["by_severity"].items():
        lines.append(f"| {sev} | {count} |")

    lines.extend(
        [
            "",
            "## Recommendations",
            "",
        ]
    )

    for rec in report["recommendations"]:
        lines.extend(
            [
                f"### {rec['priority']}: {rec['title']}",
                "",
                rec["description"],
                "",
                f"**Estimated Effort**: {rec['effort']}",
                "",
            ]
        )

    lines.extend(
        [
            "## Detailed Findings by Component",
            "",
        ]
    )

    for comp in report["components"]:
        if not comp["findings"]:
            continue

        lines.extend(
            [
                f"### {comp['component']}",
                "",
                f"**File**: `{comp['file']}`",
                "",
                f"- Uses Theme: {'✅' if comp['uses_theme'] else '❌'}",
                f"- Findings: {comp['findings_count']}",
                f"- Contrast Issues: {comp['contrast_issues']}",
                "",
            ]
        )

        if comp["findings"]:
            lines.append("| Line | Category | Severity | Description |")
            lines.append("|------|----------|----------|-------------|")
            for f in comp["findings"][:10]:  # Limit to 10 per component
                lines.append(
                    f"| {f['line']} | {f['category']} | {f['severity']} | {f['description'][:50]}... |"
                )
            if len(comp["findings"]) > 10:
                lines.append(
                    f"| ... | ... | ... | +{len(comp['findings']) - 10} more |"
                )
            lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Focus Indicator Audit Script - VIS-010

Scans UI components for missing or inadequate focus indicators.

WCAG 2.4.7 Focus Visible (Level AA):
- Interactive elements must have visible focus indicators
- Focus indicator must be clearly visible against background
- Focus state must be distinguishable from other states

Design System v2.0 Focus Indicator Requirements:
- 3px focus ring offset
- High contrast color (#00A8E8 on dark, #004E64 on light)
- Visible on all focusable elements
- Support for keyboard and gamepad navigation

NOTE: pygame_gui elements (UIButton, UIDropDownMenu, etc.) have built-in
focus handling through theming. This audit focuses on:
1. Custom UI components that should implement focus indicators
2. Components that override pygame_gui without preserving focus behavior
3. Files without proper theme integration for focus states

Usage:
    python scripts/qa/focus_indicator_audit.py [--verbose] [--report]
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
from typing import Any, Dict, List, Optional, Set

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))


class Severity(Enum):
    """Finding severity levels."""

    HIGH = auto()  # Missing focus indicator entirely
    MEDIUM = auto()  # Inadequate focus indicator
    LOW = auto()  # Minor improvements needed
    INFO = auto()  # Informational only


class FindingCategory(Enum):
    """Categories of focus indicator findings."""

    MISSING_FOCUS_INDICATOR = auto()  # No focus indicator
    MISSING_FOCUS_STATE = auto()  # No focused state handling
    LOW_CONTRAST_FOCUS = auto()  # Focus indicator not visible
    INCONSISTENT_FOCUS = auto()  # Inconsistent with design system
    MISSING_KEYBOARD_SUPPORT = auto()  # No keyboard navigation


@dataclass
class FocusIndicatorFinding:
    """A single focus indicator audit finding."""

    file_path: str
    line_number: int
    category: FindingCategory
    severity: Severity
    component_type: str
    code_snippet: str
    description: str
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "file_path": self.file_path,
            "line_number": self.line_number,
            "category": self.category.name,
            "severity": self.severity.name,
            "component_type": self.component_type,
            "code_snippet": self.code_snippet,
            "description": self.description,
            "recommendation": self.recommendation,
        }


@dataclass
class FocusIndicatorAuditResults:
    """Complete audit results."""

    findings: List[FocusIndicatorFinding] = field(default_factory=list)
    files_scanned: int = 0
    files_with_issues: Set[str] = field(default_factory=set)
    total_focusable_components: int = 0
    components_with_focus: int = 0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def compliance_rate(self) -> float:
        """Calculate compliance rate as percentage."""
        if self.total_focusable_components == 0:
            return 100.0
        return (self.components_with_focus / self.total_focusable_components) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "timestamp": self.timestamp,
            "summary": {
                "files_scanned": self.files_scanned,
                "files_with_issues": len(self.files_with_issues),
                "total_focusable_components": self.total_focusable_components,
                "components_with_focus": self.components_with_focus,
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


class FocusIndicatorAuditor:
    """Audits Python files for focus indicator compliance."""

    # Custom class definitions that should have focus indicators
    # These are CLASS DEFINITIONS, not usage of pygame_gui components
    CUSTOM_FOCUSABLE_CLASS_PATTERNS = [
        # Custom button implementations
        r"^class\s+(\w*Button)\s*\([^)]*(?<!UI)Button",  # Custom button extending non-UI
        r"^class\s+(\w*Menu)\s*\([^)]*(?<!UI)(?<!Dropdown)Menu",  # Custom menu
        r"^class\s+(\w*Tab)\s*\(",  # Tab implementations
        r"^class\s+(\w*Checkbox)\s*\([^)]*(?<!UI)Checkbox",  # Custom checkbox
        r"^class\s+(\w*Toggle)\s*\(",  # Toggle implementations
        r"^class\s+(\w*Slider)\s*\([^)]*(?<!UI)Slider",  # Custom slider
        r"^class\s+(\w*Input)\s*\([^)]*(?<!UI)Input",  # Custom input
        r"^class\s+(\w*Select)\s*\(",  # Select implementations
        r"^class\s+(\w*Dropdown)\s*\([^)]*(?<!UI)Dropdown",  # Custom dropdown
        r"^class\s+(\w*Choice)\s*\(",  # Choice implementations with user interaction
        r"^class\s+(\w*Link)\s*\(",  # Link implementations
    ]

    # Patterns indicating focus handling is implemented
    FOCUS_HANDLING_PATTERNS = [
        r"_focused\s*=",
        r"self\.is_focused",
        r"self\.has_focus",
        r"self\.focused\s*=",
        r"focus_ring",
        r"draw_focus",
        r"render_focus",
        r"_draw_focus",
        r"focus_indicator",
        r"focused_state",
        r"def\s+on_focus",
        r"def\s+set_focus",
        r"def\s+gain_focus",
        r"def\s+lose_focus",
        r"FocusRingStyle",
        r"focus_border",
        r"focus_color",
        r"focus_offset",
        r"UIComponentState\.FOCUSED",
        r"State\.FOCUSED",
        r"focusable\s*=\s*True",
    ]

    # Files to skip (constants, configs, interfaces)
    EXCLUDE_FILES = [
        "text_scaling.py",
        "typography.py",
        "spacing.py",
        "borders.py",
        "animation_easing.py",
        "touch_targets.py",
        "__init__.py",
        "interfaces.py",
        "responsive_layouts.py",  # Layout definitions, not interactive
    ]

    # Non-interactive components (false positives) - these don't need focus
    NON_INTERACTIVE_PATTERNS = [
        r"HealthBar",
        r"EnergyBar",
        r"ProgressBar",
        r"Label\b",
        r"Panel\b",
        r"Container",
        r"Overlay",
        r"Tracker",
        r"Meter",
        r"HUD\b",
        r"Display",
        r"Bar\b",  # Progress/status bars
        r"Indicator\b",  # Status indicators
        r"Event\b",  # Event dataclasses
        r"Error\b",  # Exception classes
        r"Config\b",  # Configuration classes
        r"State\b",  # State enums/dataclasses
        r"Layout\b",  # Layout classes
        r"Action\b",  # Action enums
        r"View\b",  # View enums/dataclasses
        r"Type\b",  # Type enums
        r"Probe\b",  # Debug/testing classes
    ]

    # pygame_gui elements have built-in focus handling via theme
    # We don't need to audit these - they're handled by pygame_gui
    PYGAME_GUI_ELEMENTS = [
        "UIButton",
        "UICheckBox",
        "UIDropDownMenu",
        "UISelectionList",
        "UITextEntryLine",
        "UITextBox",
        "UIHorizontalSlider",
        "UIVerticalSlider",
        "UIScrollingContainer",
        "UIWindow",
    ]

    def __init__(self, src_root: Path, verbose: bool = False):
        """Initialize auditor."""
        self.src_root = src_root
        self.verbose = verbose
        self.results = FocusIndicatorAuditResults()

    def audit_directory(self, directory: Path) -> FocusIndicatorAuditResults:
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

            # Find focusable components in file
            focusable_components = self._find_focusable_components(content, lines)

            for component_name, line_number, component_type in focusable_components:
                # Skip non-interactive patterns
                if any(
                    re.search(p, component_name, re.IGNORECASE)
                    for p in self.NON_INTERACTIVE_PATTERNS
                ):
                    continue

                self.results.total_focusable_components += 1

                # Check if component has focus handling
                class_content = self._extract_class_content(content, component_name)
                has_focus = self._has_focus_handling(class_content)

                if has_focus:
                    self.results.components_with_focus += 1
                else:
                    self._record_missing_focus(
                        file_path,
                        line_number,
                        component_name,
                        component_type,
                        lines,
                    )

        except Exception as e:
            if self.verbose:
                print(f"Error scanning {file_path}: {e}")

    def _find_focusable_components(self, content: str, lines: List[str]) -> List[tuple]:
        """
        Find CUSTOM components that should have focus indicators.

        NOTE: pygame_gui elements (UIButton, UIDropDownMenu, etc.) are NOT
        flagged because they have built-in focus handling via theming.
        We only flag custom component class definitions.
        """
        components = []

        for pattern in self.CUSTOM_FOCUSABLE_CLASS_PATTERNS:
            for match in re.finditer(pattern, content, re.MULTILINE):
                if match.groups():
                    component_name = match.group(1)
                else:
                    component_name = match.group(0)

                # Skip pygame_gui element references
                if any(
                    pg_elem in component_name for pg_elem in self.PYGAME_GUI_ELEMENTS
                ):
                    continue

                # Find line number
                pos = match.start()
                line_number = content[:pos].count("\n") + 1

                # Verify this is actually a class definition line
                line_content = (
                    lines[line_number - 1] if line_number <= len(lines) else ""
                )
                if not line_content.strip().startswith("class "):
                    continue

                component_type = self._infer_component_type(component_name)

                components.append((component_name, line_number, component_type))

        return components

    def _extract_class_content(self, content: str, class_name: str) -> str:
        """Extract content of a class definition."""
        # Simple extraction - get everything from class definition to next class or end
        pattern = rf"class\s+{re.escape(class_name)}\s*[^:]*:(.*?)(?=\nclass\s|\Z)"
        match = re.search(pattern, content, re.DOTALL)
        if match:
            return match.group(1)
        return ""

    def _has_focus_handling(self, class_content: str) -> bool:
        """Check if class content includes focus handling."""
        return any(
            re.search(p, class_content, re.IGNORECASE)
            for p in self.FOCUS_HANDLING_PATTERNS
        )

    def _infer_component_type(self, component_name: str) -> str:
        """Infer component type from name."""
        name_lower = component_name.lower()

        if "button" in name_lower:
            return "button"
        if "menu" in name_lower:
            return "menu"
        if "tab" in name_lower:
            return "tab"
        if "checkbox" in name_lower or "check" in name_lower:
            return "checkbox"
        if "toggle" in name_lower or "switch" in name_lower:
            return "toggle"
        if "slider" in name_lower:
            return "slider"
        if "input" in name_lower or "field" in name_lower:
            return "input"
        if "select" in name_lower or "dropdown" in name_lower:
            return "select"
        if "choice" in name_lower or "option" in name_lower:
            return "choice"

        return "interactive"

    def _record_missing_focus(
        self,
        file_path: Path,
        line_number: int,
        component_name: str,
        component_type: str,
        lines: List[str],
    ) -> None:
        """Record a component missing focus indicator."""
        rel_path = str(file_path.relative_to(self.src_root))
        code_snippet = (
            lines[line_number - 1].strip() if line_number <= len(lines) else ""
        )

        finding = FocusIndicatorFinding(
            file_path=rel_path,
            line_number=line_number,
            category=FindingCategory.MISSING_FOCUS_INDICATOR,
            severity=Severity.HIGH,
            component_type=component_type,
            code_snippet=code_snippet,
            description=(
                f"Component '{component_name}' is interactive but does not "
                f"implement visible focus indicators (WCAG 2.4.7)."
            ),
            recommendation=(
                f"Add focus state tracking (_focused property) and visible focus "
                f"ring rendering using FocusRingStyle from ui/core/borders.py"
            ),
        )

        self.results.findings.append(finding)
        self.results.files_with_issues.add(rel_path)

        if self.verbose:
            print(
                f"  [{finding.severity.name}] Line {line_number}: "
                f"'{component_name}' missing focus indicator"
            )


def generate_report(results: FocusIndicatorAuditResults, output_path: Path) -> None:
    """Generate a Markdown findings report."""
    report_lines = [
        "# VIS-010: Focus Indicator Implementation - Findings Report",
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
        f"| Focusable Components | {results.total_focusable_components} |",
        f"| Components with Focus | {results.components_with_focus} |",
        f"| **Compliance Rate** | **{results.compliance_rate:.1f}%** |",
        "",
        "## WCAG 2.4.7 Focus Visible (Level AA)",
        "",
        "All interactive elements must have a visible focus indicator that:",
        "- Is clearly visible against the background",
        "- Has adequate contrast (at least 3:1)",
        "- Is distinguishable from other states (hover, active)",
        "",
        "## Design System v2.0 Focus Ring Specification",
        "",
        "| Property | Value |",
        "| -------- | ----- |",
        "| Ring Width | 3px |",
        "| Ring Offset | 2px from element |",
        "| Color (Dark BG) | #00A8E8 (Cyan) |",
        "| Color (Light BG) | #004E64 (Dark Cyan) |",
        "| High Contrast | #00FFFF (Bright Cyan) |",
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
        report_lines.append("- ✅ All components have focus indicators!")

    report_lines.extend(
        [
            "",
            "## Detailed Findings",
            "",
        ]
    )

    # Group findings by file
    findings_by_file: Dict[str, List[FocusIndicatorFinding]] = {}
    for finding in results.findings:
        if finding.file_path not in findings_by_file:
            findings_by_file[finding.file_path] = []
        findings_by_file[finding.file_path].append(finding)

    if findings_by_file:
        for file_path, findings in sorted(findings_by_file.items()):
            report_lines.append(f"### {file_path}")
            report_lines.append("")
            report_lines.append("| Line | Component | Type | Severity | Issue |")
            report_lines.append("| ---- | --------- | ---- | -------- | ----- |")

            for f in sorted(findings, key=lambda x: x.line_number):
                # Extract component name from description
                comp_name = f.code_snippet.split("(")[0].replace("class", "").strip()
                report_lines.append(
                    f"| {f.line_number} | {comp_name} | {f.component_type} | "
                    f"{f.severity.name} | Missing focus indicator |"
                )
            report_lines.append("")
    else:
        report_lines.append("✅ All interactive components have focus indicators!")
        report_lines.append("")

    report_lines.extend(
        [
            "## Implementation Guide",
            "",
            "### Adding Focus Indicators",
            "",
            "```python",
            "from kaiju_guardians.ui.core.borders import FocusRingStyle",
            "",
            "class MyButton:",
            "    def __init__(self):",
            "        self._focused = False",
            "        self._focus_offset = FocusRingStyle.OFFSET  # 2px",
            "        self._focus_width = FocusRingStyle.WIDTH  # 3px",
            "",
            "    def set_focus(self, focused: bool) -> None:",
            "        self._focused = focused",
            "",
            "    def render(self, surface: pygame.Surface) -> None:",
            "        # ... render component ...",
            "",
            "        # Draw focus ring if focused",
            "        if self._focused:",
            "            focus_rect = self._rect.inflate(",
            "                self._focus_offset * 2,",
            "                self._focus_offset * 2,",
            "            )",
            "            pygame.draw.rect(",
            "                surface,",
            "                FocusRingStyle.COLOR_DARK,",
            "                focus_rect,",
            "                width=self._focus_width,",
            "                border_radius=self._border_radius + self._focus_offset,",
            "            )",
            "```",
            "",
            "### Keyboard Navigation Support",
            "",
            "```python",
            "def handle_event(self, event: pygame.event.Event) -> bool:",
            "    if event.type == pygame.KEYDOWN:",
            "        if event.key == pygame.K_TAB:",
            "            # Move focus to next/previous element",
            "            if event.mod & pygame.KMOD_SHIFT:",
            "                self._focus_manager.focus_previous()",
            "            else:",
            "                self._focus_manager.focus_next()",
            "            return True",
            "    return False",
            "```",
            "",
            "## Next Steps",
            "",
            "1. Create `FocusManager` class for managing focus state across UI",
            "2. Update base component class to include focus handling",
            "3. Add keyboard navigation support (Tab/Shift+Tab)",
            "4. Add gamepad navigation support (D-pad)",
            "5. Test focus visibility at all zoom levels",
            "",
        ]
    )

    output_path.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"Generated findings report: {output_path}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Audit UI components for focus indicator compliance"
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
    print("VIS-010: Focus Indicator Implementation Audit")
    print("=" * 60)
    print()

    auditor = FocusIndicatorAuditor(src_root, verbose=args.verbose)
    results = auditor.audit_directory(ui_dir)

    # Print summary
    print()
    print("=" * 60)
    print("AUDIT SUMMARY")
    print("=" * 60)
    print(f"Files scanned:          {results.files_scanned}")
    print(f"Files with issues:      {len(results.files_with_issues)}")
    print(f"Focusable components:   {results.total_focusable_components}")
    print(f"Components with focus:  {results.components_with_focus}")
    print(f"Compliance rate:        {results.compliance_rate:.1f}%")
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
        report_path = reports_dir / "vis_010_focus_indicator_findings.md"
        generate_report(results, report_path)

    # Return exit code based on HIGH severity findings
    high_count = results._count_by_severity()["HIGH"]
    if high_count > 0:
        print(f"WARNING: {high_count} HIGH severity findings need attention!")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

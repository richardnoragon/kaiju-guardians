"""
Visual Consistency Audit Script
Phase 5.1 - Art Style Consistency Check

Automated auditing of UI screens, HUD elements, and visual components
for consistency with the established art style guide.

Author: Kaiju Guardians UX Team
Version: 1.0.0
Date: December 23, 2025
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import pygame


class AuditSeverity(Enum):
    """Severity levels for audit findings."""

    CRITICAL = auto()  # Blocks release
    HIGH = auto()  # Should fix before beta
    MEDIUM = auto()  # Should fix before release
    LOW = auto()  # Nice to have
    INFO = auto()  # Informational only


class AuditCategory(Enum):
    """Categories of visual consistency issues."""

    COLOR_PALETTE = auto()
    TYPOGRAPHY = auto()
    SPACING = auto()
    BORDER_STYLE = auto()
    ICON_CONSISTENCY = auto()
    ANIMATION = auto()
    ACCESSIBILITY = auto()
    COMPONENT_STATE = auto()
    LAYOUT = auto()


@dataclass
class AuditFinding:
    """A single finding from the visual audit."""

    finding_id: str
    category: AuditCategory
    severity: AuditSeverity
    component: str
    file_path: str
    line_number: Optional[int]
    description: str
    recommendation: str
    design_system_reference: str
    effort_estimate: str  # e.g., "1 hour", "2 days"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "finding_id": self.finding_id,
            "category": self.category.name,
            "severity": self.severity.name,
            "component": self.component,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "description": self.description,
            "recommendation": self.recommendation,
            "design_system_reference": self.design_system_reference,
            "effort_estimate": self.effort_estimate,
        }


@dataclass
class ComponentAuditResult:
    """Audit result for a single component."""

    component_name: str
    file_path: str
    passes: List[str] = field(default_factory=list)
    warnings: List[AuditFinding] = field(default_factory=list)
    failures: List[AuditFinding] = field(default_factory=list)

    @property
    def is_compliant(self) -> bool:
        return len(self.failures) == 0

    @property
    def compliance_score(self) -> float:
        total = len(self.passes) + len(self.warnings) + len(self.failures)
        if total == 0:
            return 100.0
        return (len(self.passes) / total) * 100


@dataclass
class VisualConsistencyReport:
    """Complete visual consistency audit report."""

    audit_id: str
    timestamp: str
    version: str = "1.0.0"
    total_components_audited: int = 0
    total_findings: int = 0
    critical_findings: int = 0
    high_findings: int = 0
    medium_findings: int = 0
    low_findings: int = 0
    info_findings: int = 0
    overall_compliance_score: float = 0.0
    component_results: List[ComponentAuditResult] = field(default_factory=list)
    prioritized_tasks: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "audit_id": self.audit_id,
            "timestamp": self.timestamp,
            "version": self.version,
            "summary": {
                "total_components_audited": self.total_components_audited,
                "total_findings": self.total_findings,
                "by_severity": {
                    "critical": self.critical_findings,
                    "high": self.high_findings,
                    "medium": self.medium_findings,
                    "low": self.low_findings,
                    "info": self.info_findings,
                },
                "overall_compliance_score": round(self.overall_compliance_score, 1),
            },
            "component_results": [
                {
                    "component": r.component_name,
                    "file_path": r.file_path,
                    "compliant": r.is_compliant,
                    "score": round(r.compliance_score, 1),
                    "passes": len(r.passes),
                    "warnings": len(r.warnings),
                    "failures": len(r.failures),
                }
                for r in self.component_results
            ],
            "findings": [
                f.to_dict()
                for r in self.component_results
                for f in r.warnings + r.failures
            ],
            "prioritized_tasks": self.prioritized_tasks,
        }


class DesignSystemRules:
    """Design system rules from v2.0 specification."""

    # Color definitions from BetaTheme
    COLORS = {
        "primary_normal": (30, 90, 180),
        "primary_hover": (40, 110, 210),
        "primary_pressed": (20, 70, 150),
        "primary_disabled": (120, 140, 160),
        "background_normal": (16, 24, 32),
        "background_hover": (24, 34, 42),
        "accent_normal": (240, 180, 40),
        "success_normal": (0, 170, 120),
        "error_normal": (210, 60, 60),
        "text_primary": (255, 255, 255),
        "text_secondary": (184, 196, 208),
        "text_muted": (120, 136, 150),
    }

    # Spacing values (base unit: 4px)
    SPACING = {
        "xs": 4,
        "s": 8,
        "m": 12,
        "l": 16,
        "xl": 24,
        "2xl": 32,
        "3xl": 48,
        "4xl": 64,
    }

    # Border widths
    BORDER_WIDTHS = {
        "button_normal": 3,
        "button_hover": 3,
        "button_focused": 4,
        "panel": 1,
        "input": 2,
    }

    # Border radii
    BORDER_RADII = {
        "button": 9,
        "panel": 6,
        "dialog": 10,
        "input": 3,
    }

    # Font sizes
    FONT_SIZES = {
        "display_xl": 48,
        "display_l": 36,
        "display_m": 28,
        "heading_l": 24,
        "heading_m": 20,
        "body_l": 18,
        "body_m": 16,
        "body_s": 14,
        "caption": 12,
        "caption_s": 10,
    }

    # Touch target minimum size
    MIN_TOUCH_TARGET = 48

    # Animation durations
    ANIMATION_DURATIONS = {
        "instant": 50,
        "fast": 100,
        "normal": 200,
        "slow": 400,
        "slower": 600,
    }

    # Contrast ratios
    MIN_CONTRAST_RATIO = 4.5  # WCAG AA
    ENHANCED_CONTRAST_RATIO = 7.0  # WCAG AAA


class VisualConsistencyAuditor:
    """
    Audits UI components for visual consistency with design system.
    """

    def __init__(self, project_root: Path):
        """Initialize auditor with project root path."""
        self.project_root = project_root
        self.ui_path = project_root / "src" / "kaiju_guardians" / "ui"
        self.themes_path = self.ui_path / "themes"
        self.components_path = self.ui_path / "components"
        self.menus_path = self.ui_path / "menus"
        self.hud_path = self.ui_path / "hud"
        self.dialogue_path = self.ui_path / "dialogue"
        self.assets_path = project_root / "assets" / "art" / "ui"

        self.rules = DesignSystemRules()
        self.findings: List[AuditFinding] = []
        self.finding_counter = 0

    def run_full_audit(self) -> VisualConsistencyReport:
        """Run complete visual consistency audit."""
        report = VisualConsistencyReport(
            audit_id=f"VCA-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            timestamp=datetime.now().isoformat(),
        )

        # Audit all UI component files
        component_files = self._discover_component_files()

        for file_path in component_files:
            result = self._audit_component_file(file_path)
            report.component_results.append(result)

        # Calculate summary statistics
        report.total_components_audited = len(report.component_results)

        all_findings = [
            f for r in report.component_results for f in r.warnings + r.failures
        ]
        report.total_findings = len(all_findings)

        for finding in all_findings:
            if finding.severity == AuditSeverity.CRITICAL:
                report.critical_findings += 1
            elif finding.severity == AuditSeverity.HIGH:
                report.high_findings += 1
            elif finding.severity == AuditSeverity.MEDIUM:
                report.medium_findings += 1
            elif finding.severity == AuditSeverity.LOW:
                report.low_findings += 1
            else:
                report.info_findings += 1

        # Calculate overall compliance score
        if report.component_results:
            scores = [r.compliance_score for r in report.component_results]
            report.overall_compliance_score = sum(scores) / len(scores)

        # Generate prioritized task list
        report.prioritized_tasks = self._generate_prioritized_tasks(all_findings)

        return report

    def _discover_component_files(self) -> List[Path]:
        """Discover all Python files in UI directories."""
        files = []
        search_dirs = [
            self.components_path,
            self.menus_path,
            self.hud_path,
            self.dialogue_path,
            self.themes_path,
        ]

        for search_dir in search_dirs:
            if search_dir.exists():
                for py_file in search_dir.glob("*.py"):
                    if not py_file.name.startswith("__"):
                        files.append(py_file)

        return files

    def _audit_component_file(self, file_path: Path) -> ComponentAuditResult:
        """Audit a single component file."""
        result = ComponentAuditResult(
            component_name=file_path.stem,
            file_path=str(file_path.relative_to(self.project_root)),
        )

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception as e:
            result.failures.append(
                self._create_finding(
                    category=AuditCategory.COMPONENT_STATE,
                    severity=AuditSeverity.CRITICAL,
                    component=file_path.stem,
                    file_path=str(file_path),
                    description=f"Could not read file: {e}",
                    recommendation="Fix file encoding or permissions",
                    reference="N/A",
                    effort="10 minutes",
                )
            )
            return result

        # Run individual audits
        self._audit_colors(content, file_path, result)
        self._audit_spacing(content, file_path, result)
        self._audit_borders(content, file_path, result)
        self._audit_typography(content, file_path, result)
        self._audit_touch_targets(content, file_path, result)
        self._audit_accessibility(content, file_path, result)
        self._audit_animations(content, file_path, result)
        self._audit_component_states(content, file_path, result)

        return result

    def _audit_colors(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit color usage against design system."""
        # Pattern for pygame.Color usage
        color_pattern = r"pygame\.Color\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)"

        for match in re.finditer(color_pattern, content):
            r, g, b = int(match.group(1)), int(match.group(2)), int(match.group(3))
            line_num = content[: match.start()].count("\n") + 1

            # Check if color is from design system
            is_valid = self._is_valid_design_color(r, g, b)

            if is_valid:
                result.passes.append(
                    f"Color ({r},{g},{b}) at line {line_num} is compliant"
                )
            else:
                # Check if it's close to a design color
                closest = self._find_closest_design_color(r, g, b)
                if closest:
                    result.warnings.append(
                        self._create_finding(
                            category=AuditCategory.COLOR_PALETTE,
                            severity=AuditSeverity.LOW,
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            description=f"Color ({r},{g},{b}) is not in design system",
                            recommendation=f"Consider using design token '{closest[0]}': {closest[1]}",
                            reference="docs/design/ui/design_system_v2.md#color-palette",
                            effort="15 minutes",
                        )
                    )
                else:
                    result.warnings.append(
                        self._create_finding(
                            category=AuditCategory.COLOR_PALETTE,
                            severity=AuditSeverity.MEDIUM,
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            description=f"Color ({r},{g},{b}) not found in design system",
                            recommendation="Add to design system or use existing token",
                            reference="docs/design/ui/design_system_v2.md#color-palette",
                            effort="30 minutes",
                        )
                    )

    def _is_valid_design_color(self, r: int, g: int, b: int) -> bool:
        """Check if color matches any design system color within tolerance."""
        tolerance = 10
        for color in self.rules.COLORS.values():
            if (
                abs(r - color[0]) <= tolerance
                and abs(g - color[1]) <= tolerance
                and abs(b - color[2]) <= tolerance
            ):
                return True
        return False

    def _find_closest_design_color(
        self,
        r: int,
        g: int,
        b: int,
    ) -> Optional[Tuple[str, Tuple[int, int, int]]]:
        """Find the closest design system color."""
        min_dist = float("inf")
        closest = None

        for name, color in self.rules.COLORS.items():
            dist = (
                (r - color[0]) ** 2 + (g - color[1]) ** 2 + (b - color[2]) ** 2
            ) ** 0.5
            if dist < min_dist and dist < 50:  # Within reasonable distance
                min_dist = dist
                closest = (name, color)

        return closest

    def _audit_spacing(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit spacing values against design system."""
        # Look for spacing-related values
        spacing_patterns = [
            (r"padding\s*[:=]\s*(\d+)", "padding"),
            (r"margin\s*[:=]\s*(\d+)", "margin"),
            (r"spacing\s*[:=]\s*(\d+)", "spacing"),
        ]

        valid_spacings = set(self.rules.SPACING.values())

        for pattern, spacing_type in spacing_patterns:
            for match in re.finditer(pattern, content, re.IGNORECASE):
                value = int(match.group(1))
                line_num = content[: match.start()].count("\n") + 1

                # Check if value is a multiple of 4 (base unit)
                if value % 4 == 0 and value <= 64:
                    result.passes.append(
                        f"{spacing_type} value {value}px at line {line_num} is compliant"
                    )
                else:
                    result.warnings.append(
                        self._create_finding(
                            category=AuditCategory.SPACING,
                            severity=AuditSeverity.LOW,
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            description=f"{spacing_type} value {value}px is not on 4px grid",
                            recommendation=f"Use nearest value: {self._nearest_spacing(value)}px",
                            reference="docs/design/ui/design_system_v2.md#spacing-system",
                            effort="10 minutes",
                        )
                    )

    def _nearest_spacing(self, value: int) -> int:
        """Find nearest valid spacing value."""
        spacings = sorted(self.rules.SPACING.values())
        return min(spacings, key=lambda x: abs(x - value))

    def _audit_borders(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit border styles against design system."""
        # Look for border radius usage
        radius_pattern = r"border_radius\s*[:=]\s*(\d+)"
        width_pattern = r"width\s*[:=]\s*(\d+)"

        valid_radii = set(self.rules.BORDER_RADII.values())
        valid_widths = set(self.rules.BORDER_WIDTHS.values())

        for match in re.finditer(radius_pattern, content, re.IGNORECASE):
            value = int(match.group(1))
            line_num = content[: match.start()].count("\n") + 1

            if value in valid_radii or value == 0:
                result.passes.append(
                    f"Border radius {value}px at line {line_num} is compliant"
                )
            else:
                result.warnings.append(
                    self._create_finding(
                        category=AuditCategory.BORDER_STYLE,
                        severity=AuditSeverity.LOW,
                        component=file_path.stem,
                        file_path=str(file_path),
                        line_number=line_num,
                        description=f"Border radius {value}px not in design system",
                        recommendation=f"Use design token value: {self._nearest_radius(value)}px",
                        reference="docs/design/ui/design_system_v2.md#border-system",
                        effort="10 minutes",
                    )
                )

    def _nearest_radius(self, value: int) -> int:
        """Find nearest valid border radius."""
        radii = sorted(self.rules.BORDER_RADII.values())
        return min(radii, key=lambda x: abs(x - value))

    def _audit_typography(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit font usage against design system."""
        # Look for font size definitions
        font_size_pattern = r"font_size\s*[:=]\s*(\d+)"

        valid_sizes = set(self.rules.FONT_SIZES.values())

        for match in re.finditer(font_size_pattern, content, re.IGNORECASE):
            value = int(match.group(1))
            line_num = content[: match.start()].count("\n") + 1

            if value in valid_sizes:
                result.passes.append(
                    f"Font size {value}px at line {line_num} is compliant"
                )
            else:
                result.warnings.append(
                    self._create_finding(
                        category=AuditCategory.TYPOGRAPHY,
                        severity=AuditSeverity.LOW,
                        component=file_path.stem,
                        file_path=str(file_path),
                        line_number=line_num,
                        description=f"Font size {value}px not in type scale",
                        recommendation=f"Use design token: {self._nearest_font_size(value)}px",
                        reference="docs/design/ui/design_system_v2.md#typography",
                        effort="10 minutes",
                    )
                )

    def _nearest_font_size(self, value: int) -> int:
        """Find nearest valid font size."""
        sizes = sorted(self.rules.FONT_SIZES.values())
        return min(sizes, key=lambda x: abs(x - value))

    def _audit_touch_targets(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit touch target sizes for accessibility."""
        # Look for button/interactive element sizes
        size_pattern = r"size\s*[:=]\s*\(\s*(\d+)\s*,\s*(\d+)\s*\)"

        for match in re.finditer(size_pattern, content):
            width = int(match.group(1))
            height = int(match.group(2))
            line_num = content[: match.start()].count("\n") + 1

            # Check context - is this an interactive element?
            context_start = max(0, match.start() - 200)
            context = content[context_start : match.start()].lower()

            is_interactive = any(
                kw in context
                for kw in ["button", "click", "press", "focusable", "interactive"]
            )

            if is_interactive:
                min_target = self.rules.MIN_TOUCH_TARGET
                if width >= min_target and height >= min_target:
                    result.passes.append(
                        f"Touch target {width}x{height}px at line {line_num} meets minimum"
                    )
                else:
                    severity = (
                        AuditSeverity.HIGH
                        if min(width, height) < 30
                        else AuditSeverity.MEDIUM
                    )
                    result.failures.append(
                        self._create_finding(
                            category=AuditCategory.ACCESSIBILITY,
                            severity=severity,
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            description=f"Touch target {width}x{height}px below {min_target}px minimum",
                            recommendation=f"Increase to at least {min_target}x{min_target}px",
                            reference="docs/design/ui/design_system_v2.md#accessibility-standards",
                            effort="30 minutes",
                        )
                    )

    def _audit_accessibility(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit accessibility features."""
        # Check for accessibility-related attributes
        has_accessible_name = "accessible_name" in content
        has_accessible_role = "accessible_role" in content
        has_focusable = "focusable" in content

        # Check if file defines interactive components
        is_interactive_component = any(
            kw in content.lower()
            for kw in ["class button", "class slider", "class toggle", "class input"]
        )

        if is_interactive_component:
            if has_accessible_name:
                result.passes.append("Component has accessible_name defined")
            else:
                result.failures.append(
                    self._create_finding(
                        category=AuditCategory.ACCESSIBILITY,
                        severity=AuditSeverity.HIGH,
                        component=file_path.stem,
                        file_path=str(file_path),
                        description="Interactive component missing accessible_name",
                        recommendation="Add accessible_name parameter for screen readers",
                        reference="docs/design/ui/design_system_v2.md#accessibility-standards",
                        effort="30 minutes",
                    )
                )

            if has_accessible_role:
                result.passes.append("Component has accessible_role defined")
            else:
                result.warnings.append(
                    self._create_finding(
                        category=AuditCategory.ACCESSIBILITY,
                        severity=AuditSeverity.MEDIUM,
                        component=file_path.stem,
                        file_path=str(file_path),
                        description="Interactive component missing accessible_role",
                        recommendation="Add accessible_role (e.g., 'button', 'slider')",
                        reference="docs/design/ui/design_system_v2.md#accessibility-standards",
                        effort="15 minutes",
                    )
                )

    def _audit_animations(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit animation timing and motion reduction support."""
        has_animations = any(
            kw in content.lower()
            for kw in ["animation", "transition", "interpolat", "easing", "tween"]
        )

        if has_animations:
            # Check for motion reduction support
            has_motion_reduction = (
                "motion_reduce" in content.lower()
                or "reduced_motion" in content.lower()
            )

            if has_motion_reduction:
                result.passes.append("Animation respects motion reduction setting")
            else:
                result.warnings.append(
                    self._create_finding(
                        category=AuditCategory.ANIMATION,
                        severity=AuditSeverity.MEDIUM,
                        component=file_path.stem,
                        file_path=str(file_path),
                        description="Animations may not respect motion reduction preference",
                        recommendation="Add check for reduced motion preference",
                        reference="docs/design/ui/design_system_v2.md#motion-reduction",
                        effort="1 hour",
                    )
                )

            # Check animation duration patterns
            duration_pattern = r"duration\s*[:=]\s*(\d+(?:\.\d+)?)"
            for match in re.finditer(duration_pattern, content):
                duration = float(match.group(1))
                line_num = content[: match.start()].count("\n") + 1

                # Check if duration is reasonable (not too slow)
                if duration > 600:  # ms
                    result.warnings.append(
                        self._create_finding(
                            category=AuditCategory.ANIMATION,
                            severity=AuditSeverity.LOW,
                            component=file_path.stem,
                            file_path=str(file_path),
                            line_number=line_num,
                            description=f"Animation duration {duration}ms may feel sluggish",
                            recommendation="Keep animations under 600ms for responsiveness",
                            reference="docs/design/ui/design_system_v2.md#animation-guidelines",
                            effort="15 minutes",
                        )
                    )

    def _audit_component_states(
        self,
        content: str,
        file_path: Path,
        result: ComponentAuditResult,
    ) -> None:
        """Audit component state handling."""
        # Check for state enum usage
        has_states = "UIComponentState" in content or "state" in content.lower()

        if has_states:
            required_states = ["NORMAL", "HOVER", "PRESSED", "DISABLED", "FOCUSED"]
            found_states = [s for s in required_states if s in content]

            if len(found_states) >= 4:
                result.passes.append(f"Component handles {len(found_states)}/5 states")
            else:
                missing = [s for s in required_states if s not in content]
                result.warnings.append(
                    self._create_finding(
                        category=AuditCategory.COMPONENT_STATE,
                        severity=AuditSeverity.MEDIUM,
                        component=file_path.stem,
                        file_path=str(file_path),
                        description=f"Missing state handling for: {', '.join(missing)}",
                        recommendation="Implement visual feedback for all states",
                        reference="docs/design/ui/design_system_v2.md#component-states",
                        effort="1 hour",
                    )
                )

    def _create_finding(
        self,
        category: AuditCategory,
        severity: AuditSeverity,
        component: str,
        file_path: str,
        description: str,
        recommendation: str,
        reference: str,
        effort: str,
        line_number: Optional[int] = None,
    ) -> AuditFinding:
        """Create a new audit finding."""
        self.finding_counter += 1
        return AuditFinding(
            finding_id=f"VCA-{self.finding_counter:04d}",
            category=category,
            severity=severity,
            component=component,
            file_path=file_path,
            line_number=line_number,
            description=description,
            recommendation=recommendation,
            design_system_reference=reference,
            effort_estimate=effort,
        )

    def _generate_prioritized_tasks(
        self,
        findings: List[AuditFinding],
    ) -> List[Dict[str, Any]]:
        """Generate prioritized task list from findings."""
        tasks = []

        # Group by severity
        severity_order = [
            AuditSeverity.CRITICAL,
            AuditSeverity.HIGH,
            AuditSeverity.MEDIUM,
            AuditSeverity.LOW,
        ]

        task_id = 0
        for severity in severity_order:
            severity_findings = [f for f in findings if f.severity == severity]

            # Group by component
            by_component: Dict[str, List[AuditFinding]] = {}
            for f in severity_findings:
                if f.component not in by_component:
                    by_component[f.component] = []
                by_component[f.component].append(f)

            for component, comp_findings in by_component.items():
                task_id += 1
                tasks.append(
                    {
                        "task_id": f"VPT-{task_id:03d}",
                        "priority": severity.name,
                        "component": component,
                        "finding_count": len(comp_findings),
                        "categories": list(set(f.category.name for f in comp_findings)),
                        "effort_estimate": self._aggregate_effort(comp_findings),
                        "description": f"Fix {len(comp_findings)} {severity.name.lower()} issues in {component}",
                    }
                )

        return tasks

    def _aggregate_effort(self, findings: List[AuditFinding]) -> str:
        """Aggregate effort estimates."""
        total_minutes = 0
        for f in findings:
            effort = f.effort_estimate.lower()
            if "hour" in effort:
                match = re.search(r"(\d+)", effort)
                if match:
                    total_minutes += int(match.group(1)) * 60
            elif "minute" in effort:
                match = re.search(r"(\d+)", effort)
                if match:
                    total_minutes += int(match.group(1))
            elif "day" in effort:
                match = re.search(r"(\d+)", effort)
                if match:
                    total_minutes += int(match.group(1)) * 480

        if total_minutes >= 480:
            days = total_minutes / 480
            return f"{days:.1f} days"
        elif total_minutes >= 60:
            hours = total_minutes / 60
            return f"{hours:.1f} hours"
        else:
            return f"{total_minutes} minutes"


def run_audit(project_root: Optional[Path] = None) -> VisualConsistencyReport:
    """Run the visual consistency audit and return report."""
    if project_root is None:
        project_root = Path(__file__).parent.parent.parent

    auditor = VisualConsistencyAuditor(project_root)
    return auditor.run_full_audit()


def save_report(report: VisualConsistencyReport, output_dir: Path) -> Tuple[Path, Path]:
    """Save report to JSON and Markdown files."""
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Save JSON report
    json_path = output_dir / f"visual_consistency_audit_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report.to_dict(), f, indent=2)

    # Generate and save Markdown report
    md_path = output_dir / f"visual_consistency_audit_{timestamp}.md"
    md_content = generate_markdown_report(report)
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(md_content)

    return json_path, md_path


def generate_markdown_report(report: VisualConsistencyReport) -> str:
    """Generate Markdown formatted report."""
    lines = [
        "# Visual Consistency Audit Report",
        "",
        f"**Audit ID**: {report.audit_id}",
        f"**Generated**: {report.timestamp}",
        f"**Version**: {report.version}",
        "",
        "---",
        "",
        "## Executive Summary",
        "",
        f"| Metric | Value |",
        f"|--------|-------|",
        f"| Components Audited | {report.total_components_audited} |",
        f"| Total Findings | {report.total_findings} |",
        f"| Overall Compliance | {report.overall_compliance_score:.1f}% |",
        "",
        "### Findings by Severity",
        "",
        "| Severity | Count | Action Required |",
        "|----------|-------|-----------------|",
        f"| 🔴 Critical | {report.critical_findings} | Must fix before release |",
        f"| 🟠 High | {report.high_findings} | Fix before beta |",
        f"| 🟡 Medium | {report.medium_findings} | Fix before release |",
        f"| 🔵 Low | {report.low_findings} | Nice to have |",
        f"| ⚪ Info | {report.info_findings} | Informational |",
        "",
        "---",
        "",
        "## Component Compliance Scores",
        "",
        "| Component | File | Score | Status |",
        "|-----------|------|-------|--------|",
    ]

    for r in sorted(report.component_results, key=lambda x: x.compliance_score):
        status = "✅" if r.is_compliant else "⚠️" if r.compliance_score >= 70 else "❌"
        lines.append(
            f"| {r.component_name} | {r.file_path} | {r.compliance_score:.1f}% | {status} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Detailed Findings",
            "",
        ]
    )

    # Group findings by category
    all_findings = [
        f for r in report.component_results for f in r.warnings + r.failures
    ]

    by_category: Dict[str, List[AuditFinding]] = {}
    for f in all_findings:
        cat = f.category.name
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(f)

    for category, findings in sorted(by_category.items()):
        lines.extend(
            [
                f"### {category.replace('_', ' ').title()}",
                "",
            ]
        )

        for f in findings:
            severity_icon = {
                AuditSeverity.CRITICAL: "🔴",
                AuditSeverity.HIGH: "🟠",
                AuditSeverity.MEDIUM: "🟡",
                AuditSeverity.LOW: "🔵",
                AuditSeverity.INFO: "⚪",
            }.get(f.severity, "⚪")

            line_info = f" (line {f.line_number})" if f.line_number else ""
            lines.extend(
                [
                    f"#### {severity_icon} {f.finding_id}: {f.component}{line_info}",
                    "",
                    f"- **Severity**: {f.severity.name}",
                    f"- **File**: `{f.file_path}`",
                    f"- **Issue**: {f.description}",
                    f"- **Recommendation**: {f.recommendation}",
                    f"- **Reference**: [{f.design_system_reference}]({f.design_system_reference})",
                    f"- **Effort**: {f.effort_estimate}",
                    "",
                ]
            )

    lines.extend(
        [
            "---",
            "",
            "## Prioritized Task List",
            "",
            "| ID | Priority | Component | Issues | Effort | Description |",
            "|----|----------|-----------|--------|--------|-------------|",
        ]
    )

    for task in report.prioritized_tasks[:50]:  # Top 50 tasks
        priority_icon = {
            "CRITICAL": "🔴",
            "HIGH": "🟠",
            "MEDIUM": "🟡",
            "LOW": "🔵",
        }.get(task["priority"], "⚪")

        lines.append(
            f"| {task['task_id']} | {priority_icon} {task['priority']} | "
            f"{task['component']} | {task['finding_count']} | "
            f"{task['effort_estimate']} | {task['description']} |"
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## Next Steps",
            "",
            "1. Address all CRITICAL findings immediately",
            "2. Review HIGH priority items with UX Lead",
            "3. Schedule MEDIUM priority fixes for next sprint",
            "4. Add LOW priority items to backlog",
            "",
            "---",
            "",
            f"*Report generated by Visual Consistency Auditor v{report.version}*",
        ]
    )

    return "\n".join(lines)


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent.parent
    report = run_audit(project_root)

    output_dir = project_root / "reports" / "art"
    json_path, md_path = save_report(report, output_dir)

    print(f"Audit complete!")
    print(f"- Components audited: {report.total_components_audited}")
    print(f"- Total findings: {report.total_findings}")
    print(f"- Compliance score: {report.overall_compliance_score:.1f}%")
    print(f"\nReports saved to:")
    print(f"  - {json_path}")
    print(f"  - {md_path}")

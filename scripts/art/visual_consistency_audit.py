#!/usr/bin/env python3
"""
Visual Consistency Audit Script

Performs comprehensive visual consistency audit across all UI screens,
HUD elements, character sprites, and environments against the established
art style guide.

Phase 5.1 - Art Style Consistency Check
Timeline: Week 21
Owner: Art Director + Senior UI Designer

Output: Prioritized list of 50+ visual polish tasks
Documentation: reports/art/visual_consistency_audit_2026_04.md
"""

import ast
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple


class Severity(Enum):
    """Issue severity levels"""

    CRITICAL = "critical"  # Blocks beta, must fix immediately
    MAJOR = "major"  # Significant visual issue, fix before beta
    MODERATE = "moderate"  # Noticeable issue, should fix
    MINOR = "minor"  # Polish item, nice to have
    INFO = "info"  # Informational note


class Category(Enum):
    """Audit category types"""

    COLOR_PALETTE = "color_palette"
    TYPOGRAPHY = "typography"
    SPACING = "spacing"
    BORDERS = "borders"
    COMPONENTS = "components"
    ICONS = "icons"
    SPRITES = "sprites"
    HUD = "hud"
    MENUS = "menus"
    ANIMATIONS = "animations"
    ACCESSIBILITY = "accessibility"


@dataclass
class AuditFinding:
    """Represents a single audit finding"""

    id: str
    severity: Severity
    category: Category
    title: str
    description: str
    file_path: str
    line_number: Optional[int] = None
    current_value: Optional[str] = None
    expected_value: Optional[str] = None
    recommendation: str = ""
    effort_hours: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "severity": self.severity.value,
            "category": self.category.value,
            "title": self.title,
            "description": self.description,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "current_value": self.current_value,
            "expected_value": self.expected_value,
            "recommendation": self.recommendation,
            "effort_hours": self.effort_hours,
        }


@dataclass
class AuditStats:
    """Audit execution statistics"""

    files_scanned: int = 0
    ui_components_checked: int = 0
    themes_validated: int = 0
    color_checks: int = 0
    spacing_checks: int = 0
    border_checks: int = 0
    total_findings: int = 0
    critical_count: int = 0
    major_count: int = 0
    moderate_count: int = 0
    minor_count: int = 0
    info_count: int = 0


class DesignSystemReference:
    """Reference values from design system v2"""

    # Primary colors from design_system_v2.md
    COLORS = {
        "primary": {
            "normal": (30, 90, 180),
            "hover": (40, 110, 210),
            "pressed": (20, 70, 150),
            "disabled": (120, 140, 160),
            "focused": (50, 130, 230),
        },
        "background": {
            "normal": (16, 24, 32),
            "hover": (24, 34, 42),
            "pressed": (8, 16, 24),
            "disabled": (35, 43, 51),
            "focused": (20, 30, 38),
        },
        "accent": {
            "normal": (240, 180, 40),
            "hover": (250, 190, 60),
            "pressed": (210, 150, 10),
            "disabled": (140, 120, 90),
            "focused": (245, 200, 80),
        },
        "text_primary": (255, 255, 255),
        "text_secondary": (184, 196, 208),
        "text_muted": (120, 136, 150),
        "text_disabled": (80, 96, 112),
        "success": (0, 170, 120),
        "error": (210, 60, 60),
        "warning": (255, 193, 7),
        "info": (33, 150, 243),
    }

    # Spacing values (base 4px)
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

    # Border radii
    BORDER_RADII = {"none": 0, "s": 3, "m": 6, "l": 9, "xl": 12, "full": 999}

    # Border widths per component
    BORDER_WIDTHS = {
        "button": {"normal": 3, "hover": 3, "focused": 4, "disabled": 2},
        "panel": {"normal": 1, "hover": 1, "focused": 2, "disabled": 1},
        "input": {"normal": 2, "hover": 2, "focused": 3, "disabled": 1},
    }

    # Font sizes from type scale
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

    # Contrast requirements
    MIN_CONTRAST_RATIO = 4.5  # WCAG AA for normal text
    ENHANCED_CONTRAST_RATIO = 7.0  # WCAG AAA
    UI_CONTRAST_RATIO = 3.0  # Non-text elements

    # Touch target minimum
    MIN_TOUCH_TARGET = 48


class VisualConsistencyAuditor:
    """Performs comprehensive visual consistency audit"""

    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.findings: List[AuditFinding] = []
        self.stats = AuditStats()
        self.finding_counter = 0
        self.design_ref = DesignSystemReference()

    def _generate_finding_id(self, category: Category) -> str:
        """Generate unique finding ID"""
        self.finding_counter += 1
        prefix = category.value.upper()[:3]
        return f"VC-{prefix}-{self.finding_counter:03d}"

    def _add_finding(self, finding: AuditFinding) -> None:
        """Add finding and update stats"""
        self.findings.append(finding)
        self.stats.total_findings += 1

        if finding.severity == Severity.CRITICAL:
            self.stats.critical_count += 1
        elif finding.severity == Severity.MAJOR:
            self.stats.major_count += 1
        elif finding.severity == Severity.MODERATE:
            self.stats.moderate_count += 1
        elif finding.severity == Severity.MINOR:
            self.stats.minor_count += 1
        else:
            self.stats.info_count += 1

    def audit_color_palette(self) -> None:
        """Audit color usage against design system"""
        print("  🎨 Auditing color palette consistency...")

        # Check theme files
        themes_dir = self.project_root / "src" / "kaiju_guardians" / "ui" / "themes"
        if themes_dir.exists():
            for theme_file in themes_dir.glob("*.py"):
                if theme_file.name.startswith("__"):
                    continue
                self._audit_theme_colors(theme_file)
                self.stats.themes_validated += 1

        # Check UI components for hardcoded colors
        ui_dir = self.project_root / "src" / "kaiju_guardians" / "ui"
        for py_file in ui_dir.rglob("*.py"):
            self._check_hardcoded_colors(py_file)

    def _audit_theme_colors(self, theme_file: Path) -> None:
        """Check theme file colors against design system"""
        try:
            content = theme_file.read_text(encoding="utf-8")

            # Look for pygame.Color definitions
            color_pattern = r"pygame\.Color\s*\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)"
            matches = list(re.finditer(color_pattern, content))

            for match in matches:
                r, g, b = int(match.group(1)), int(match.group(2)), int(match.group(3))
                line_num = content[: match.start()].count("\n") + 1

                # Check if color matches design system colors
                if not self._is_approved_color(r, g, b):
                    self._add_finding(
                        AuditFinding(
                            id=self._generate_finding_id(Category.COLOR_PALETTE),
                            severity=Severity.MODERATE,
                            category=Category.COLOR_PALETTE,
                            title="Non-standard color detected",
                            description=f"Color RGB({r}, {g}, {b}) not in design system palette",
                            file_path=str(theme_file.relative_to(self.project_root)),
                            line_number=line_num,
                            current_value=f"RGB({r}, {g}, {b})",
                            expected_value="Design system color",
                            recommendation="Replace with closest design system color or document exception",
                            effort_hours=0.5,
                        )
                    )

                self.stats.color_checks += 1

        except Exception as e:
            self._add_finding(
                AuditFinding(
                    id=self._generate_finding_id(Category.COLOR_PALETTE),
                    severity=Severity.INFO,
                    category=Category.COLOR_PALETTE,
                    title="Theme file parsing error",
                    description=f"Could not fully parse: {e}",
                    file_path=str(theme_file.relative_to(self.project_root)),
                    recommendation="Manual review required",
                )
            )

    def _is_approved_color(self, r: int, g: int, b: int) -> bool:
        """Check if color is in design system palette (with tolerance)"""
        tolerance = 15  # Allow slight variations

        def color_matches(target: Tuple[int, int, int]) -> bool:
            return (
                abs(r - target[0]) <= tolerance
                and abs(g - target[1]) <= tolerance
                and abs(b - target[2]) <= tolerance
            )

        # Check all design system colors
        for color_group in self.design_ref.COLORS.values():
            if isinstance(color_group, tuple):
                if color_matches(color_group):
                    return True
            elif isinstance(color_group, dict):
                for state_color in color_group.values():
                    if color_matches(state_color):
                        return True

        # Common acceptable colors
        acceptable = [
            (255, 255, 255),  # White
            (0, 0, 0),  # Black
            (255, 0, 255),  # Magenta (debug/error)
            (76, 175, 80),  # Legacy success green
            (33, 150, 243),  # Legacy blue
            (244, 67, 54),  # Legacy error red
            (70, 130, 180),  # Steel blue
            (100, 160, 210),  # Light steel blue
            (50, 110, 160),  # Dark steel blue
            (45, 45, 48),  # Dark gray
            (55, 55, 58),  # Medium gray
            (35, 35, 38),  # Darker gray
        ]

        return any(color_matches(c) for c in acceptable)

    def _check_hardcoded_colors(self, py_file: Path) -> None:
        """Check for hardcoded colors outside theme"""
        try:
            content = py_file.read_text(encoding="utf-8")

            # Skip theme files themselves
            if "theme" in py_file.name.lower():
                return

            # Look for direct Color instantiation
            color_pattern = r"(?<!#.*)pygame\.Color\s*\(\s*\d+\s*,\s*\d+\s*,\s*\d+"
            matches = list(re.finditer(color_pattern, content))

            for match in matches:
                line_num = content[: match.start()].count("\n") + 1
                line = content.split("\n")[line_num - 1].strip()

                # Skip if in comment or test file
                if line.strip().startswith("#") or "test" in py_file.name.lower():
                    continue

                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.COLOR_PALETTE),
                        severity=Severity.MINOR,
                        category=Category.COLOR_PALETTE,
                        title="Hardcoded color outside theme",
                        description="Color defined directly instead of via theme system",
                        file_path=str(py_file.relative_to(self.project_root)),
                        line_number=line_num,
                        current_value=match.group(0),
                        expected_value="theme.get_color('color_name', state)",
                        recommendation="Use theme.get_color() for consistent theming",
                        effort_hours=0.25,
                    )
                )

        except Exception:
            pass

    def audit_typography(self) -> None:
        """Audit typography consistency"""
        print("  📝 Auditing typography consistency...")

        ui_dir = self.project_root / "src" / "kaiju_guardians" / "ui"
        for py_file in ui_dir.rglob("*.py"):
            self._check_font_usage(py_file)

    def _check_font_usage(self, py_file: Path) -> None:
        """Check font size usage against type scale"""
        try:
            content = py_file.read_text(encoding="utf-8")

            # Look for font size definitions
            size_patterns = [
                r"font_size\s*[=:]\s*(\d+)",
                r"get_font\s*\([^)]*,\s*(\d+)",
                r"SysFont\s*\([^,]+,\s*(\d+)",
                r"Font\s*\([^,]*,\s*(\d+)",
            ]

            valid_sizes = set(self.design_ref.FONT_SIZES.values())

            for pattern in size_patterns:
                for match in re.finditer(pattern, content):
                    size = int(match.group(1))
                    line_num = content[: match.start()].count("\n") + 1

                    if (
                        size not in valid_sizes and size > 8
                    ):  # Ignore very small debug sizes
                        closest = min(valid_sizes, key=lambda x: abs(x - size))
                        self._add_finding(
                            AuditFinding(
                                id=self._generate_finding_id(Category.TYPOGRAPHY),
                                severity=Severity.MINOR,
                                category=Category.TYPOGRAPHY,
                                title="Non-standard font size",
                                description=f"Font size {size}px not in type scale",
                                file_path=str(py_file.relative_to(self.project_root)),
                                line_number=line_num,
                                current_value=f"{size}px",
                                expected_value=f"{closest}px (closest in scale)",
                                recommendation=f"Use {closest}px from type scale",
                                effort_hours=0.25,
                            )
                        )

        except Exception:
            pass

    def audit_spacing(self) -> None:
        """Audit spacing consistency"""
        print("  📐 Auditing spacing consistency...")

        ui_dir = self.project_root / "src" / "kaiju_guardians" / "ui"
        for py_file in ui_dir.rglob("*.py"):
            self._check_spacing_values(py_file)

    def _check_spacing_values(self, py_file: Path) -> None:
        """Check spacing values against design system"""
        try:
            content = py_file.read_text(encoding="utf-8")

            # Look for padding/margin definitions
            spacing_patterns = [
                r"padding\s*[=:]\s*(\d+)",
                r"margin\s*[=:]\s*(\d+)",
                r"spacing\s*[=:]\s*(\d+)",
                r"gap\s*[=:]\s*(\d+)",
            ]

            valid_spacing = set(self.design_ref.SPACING.values())

            for pattern in spacing_patterns:
                for match in re.finditer(pattern, content):
                    value = int(match.group(1))
                    line_num = content[: match.start()].count("\n") + 1

                    # Check if multiple of 4 (base unit)
                    if value % 4 != 0 and value not in valid_spacing:
                        closest = min(valid_spacing, key=lambda x: abs(x - value))
                        self._add_finding(
                            AuditFinding(
                                id=self._generate_finding_id(Category.SPACING),
                                severity=Severity.MINOR,
                                category=Category.SPACING,
                                title="Non-standard spacing value",
                                description=f"Spacing {value}px not multiple of 4px base",
                                file_path=str(py_file.relative_to(self.project_root)),
                                line_number=line_num,
                                current_value=f"{value}px",
                                expected_value=f"{closest}px",
                                recommendation=f"Use spacing token (closest: {closest}px)",
                                effort_hours=0.25,
                            )
                        )

                    self.stats.spacing_checks += 1

        except Exception:
            pass

    def audit_borders(self) -> None:
        """Audit border consistency"""
        print("  🔲 Auditing border consistency...")

        ui_dir = self.project_root / "src" / "kaiju_guardians" / "ui"
        for py_file in ui_dir.rglob("*.py"):
            self._check_border_values(py_file)

    def _check_border_values(self, py_file: Path) -> None:
        """Check border values against design system"""
        try:
            content = py_file.read_text(encoding="utf-8")

            # Look for border radius definitions
            radius_pattern = r"border_radius\s*[=:]\s*(\d+)"
            for match in re.finditer(radius_pattern, content):
                value = int(match.group(1))
                line_num = content[: match.start()].count("\n") + 1

                valid_radii = set(self.design_ref.BORDER_RADII.values())
                if value not in valid_radii:
                    closest = min(valid_radii, key=lambda x: abs(x - value))
                    self._add_finding(
                        AuditFinding(
                            id=self._generate_finding_id(Category.BORDERS),
                            severity=Severity.MINOR,
                            category=Category.BORDERS,
                            title="Non-standard border radius",
                            description=f"Border radius {value}px not in design tokens",
                            file_path=str(py_file.relative_to(self.project_root)),
                            line_number=line_num,
                            current_value=f"{value}px",
                            expected_value=f"{closest}px",
                            recommendation=f"Use radius token (closest: {closest}px)",
                            effort_hours=0.25,
                        )
                    )

                self.stats.border_checks += 1

        except Exception:
            pass

    def audit_ui_components(self) -> None:
        """Audit UI component consistency"""
        print("  🧩 Auditing UI component patterns...")

        components_dir = (
            self.project_root / "src" / "kaiju_guardians" / "ui" / "components"
        )
        if components_dir.exists():
            for component_file in components_dir.glob("*.py"):
                if component_file.name.startswith("__"):
                    continue
                self._audit_component(component_file)
                self.stats.ui_components_checked += 1

        # Check menus
        menus_dir = self.project_root / "src" / "kaiju_guardians" / "ui" / "menus"
        if menus_dir.exists():
            for menu_file in menus_dir.glob("*.py"):
                if menu_file.name.startswith("__"):
                    continue
                self._audit_menu(menu_file)

        # Check HUD
        hud_dir = self.project_root / "src" / "kaiju_guardians" / "ui" / "hud"
        if hud_dir.exists():
            for hud_file in hud_dir.glob("*.py"):
                if hud_file.name.startswith("__"):
                    continue
                self._audit_hud(hud_file)

    def _audit_component(self, component_file: Path) -> None:
        """Audit individual UI component"""
        try:
            content = component_file.read_text(encoding="utf-8")

            # Check for theme usage
            if "self._theme" in content or "theme:" in content:
                has_theme = True
            else:
                has_theme = False
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.COMPONENTS),
                        severity=Severity.MAJOR,
                        category=Category.COMPONENTS,
                        title="Component missing theme support",
                        description="Component does not use theme system for styling",
                        file_path=str(component_file.relative_to(self.project_root)),
                        recommendation="Add theme parameter and use theme.get_color/get_font",
                        effort_hours=2.0,
                    )
                )

            # Check for render method
            if "def render" not in content:
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.COMPONENTS),
                        severity=Severity.MODERATE,
                        category=Category.COMPONENTS,
                        title="Component missing render method",
                        description="UI component should implement render()",
                        file_path=str(component_file.relative_to(self.project_root)),
                        recommendation="Implement render(surface) method",
                        effort_hours=1.0,
                    )
                )

            # Check for accessibility attributes
            accessibility_attrs = [
                "accessible_name",
                "accessible_role",
                "accessible_description",
            ]
            for attr in accessibility_attrs:
                if attr not in content:
                    self._add_finding(
                        AuditFinding(
                            id=self._generate_finding_id(Category.ACCESSIBILITY),
                            severity=Severity.MODERATE,
                            category=Category.ACCESSIBILITY,
                            title=f"Missing accessibility attribute: {attr}",
                            description=f"Component missing {attr} for screen readers",
                            file_path=str(
                                component_file.relative_to(self.project_root)
                            ),
                            recommendation=f"Add {attr} parameter for WCAG compliance",
                            effort_hours=0.5,
                        )
                    )
                    break  # Only one finding per component

        except Exception as e:
            print(f"    ⚠️  Could not audit {component_file.name}: {e}")

    def _audit_menu(self, menu_file: Path) -> None:
        """Audit menu screen"""
        try:
            content = menu_file.read_text(encoding="utf-8")

            # Check for consistent button layout
            button_count = content.count("Button(")
            if button_count > 0:
                # Look for spacing consistency
                if button_count > 3 and "spacing" not in content.lower():
                    self._add_finding(
                        AuditFinding(
                            id=self._generate_finding_id(Category.MENUS),
                            severity=Severity.MINOR,
                            category=Category.MENUS,
                            title="Menu button spacing may be inconsistent",
                            description=f"Menu has {button_count} buttons but no explicit spacing",
                            file_path=str(menu_file.relative_to(self.project_root)),
                            recommendation="Use consistent spacing tokens between buttons",
                            effort_hours=1.0,
                        )
                    )

            # Check for escape key handling
            if "K_ESCAPE" not in content:
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.MENUS),
                        severity=Severity.MODERATE,
                        category=Category.MENUS,
                        title="Menu missing Escape key handling",
                        description="Menu should handle Escape key for navigation",
                        file_path=str(menu_file.relative_to(self.project_root)),
                        recommendation="Add K_ESCAPE handling for back/close",
                        effort_hours=0.5,
                    )
                )

        except Exception:
            pass

    def _audit_hud(self, hud_file: Path) -> None:
        """Audit HUD element"""
        try:
            content = hud_file.read_text(encoding="utf-8")

            # Check for update method
            if "def update" not in content:
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.HUD),
                        severity=Severity.MODERATE,
                        category=Category.HUD,
                        title="HUD missing update method",
                        description="HUD element should implement update(delta_time)",
                        file_path=str(hud_file.relative_to(self.project_root)),
                        recommendation="Implement update() for state changes",
                        effort_hours=1.0,
                    )
                )

            # Check for dirty rectangle optimization opportunity
            if "pygame.draw" in content and "dirty" not in content.lower():
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.HUD),
                        severity=Severity.MINOR,
                        category=Category.HUD,
                        title="HUD may benefit from dirty rect optimization",
                        description="HUD uses pygame.draw but no dirty rect tracking",
                        file_path=str(hud_file.relative_to(self.project_root)),
                        recommendation="Consider dirty rectangle optimization for performance",
                        effort_hours=2.0,
                    )
                )

        except Exception:
            pass

    def audit_asset_directories(self) -> None:
        """Audit art asset organization"""
        print("  📁 Auditing asset directory structure...")

        art_dir = self.project_root / "assets" / "art"
        if not art_dir.exists():
            self._add_finding(
                AuditFinding(
                    id=self._generate_finding_id(Category.SPRITES),
                    severity=Severity.CRITICAL,
                    category=Category.SPRITES,
                    title="Art directory missing",
                    description="Expected assets/art directory not found",
                    file_path="assets/art/",
                    recommendation="Create art directory structure",
                    effort_hours=4.0,
                )
            )
            return

        # Check required subdirectories
        required_dirs = ["ui", "sprites", "backgrounds"]
        for dir_name in required_dirs:
            dir_path = art_dir / dir_name
            if not dir_path.exists():
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.SPRITES),
                        severity=Severity.MAJOR,
                        category=Category.SPRITES,
                        title=f"Missing {dir_name} directory",
                        description=f"Expected assets/art/{dir_name} directory",
                        file_path=f"assets/art/{dir_name}/",
                        recommendation=f"Create {dir_name} directory with required assets",
                        effort_hours=2.0,
                    )
                )

        # Check icon directory
        icons_dir = art_dir / "ui" / "icons"
        if icons_dir.exists():
            icon_files = list(icons_dir.glob("*"))
            if len(icon_files) == 0:
                self._add_finding(
                    AuditFinding(
                        id=self._generate_finding_id(Category.ICONS),
                        severity=Severity.MAJOR,
                        category=Category.ICONS,
                        title="Icon directory empty",
                        description="No icons in assets/art/ui/icons/",
                        file_path="assets/art/ui/icons/",
                        recommendation="Add icon assets (200+ target for beta)",
                        effort_hours=20.0,
                    )
                )
        else:
            self._add_finding(
                AuditFinding(
                    id=self._generate_finding_id(Category.ICONS),
                    severity=Severity.MAJOR,
                    category=Category.ICONS,
                    title="Icon directory missing",
                    description="Expected assets/art/ui/icons directory",
                    file_path="assets/art/ui/icons/",
                    recommendation="Create icon directory structure",
                    effort_hours=1.0,
                )
            )

    def run_full_audit(self) -> Dict[str, Any]:
        """Execute complete visual consistency audit"""
        print("\n" + "=" * 60)
        print("🔍 VISUAL CONSISTENCY AUDIT")
        print("=" * 60)
        print(f"📅 Timestamp: {datetime.now().isoformat()}")
        print(f"📂 Project Root: {self.project_root}")
        print()

        print("📋 Running audit checks...")

        # Count files
        ui_dir = self.project_root / "src" / "kaiju_guardians" / "ui"
        if ui_dir.exists():
            self.stats.files_scanned = len(list(ui_dir.rglob("*.py")))

        # Run all audits
        self.audit_color_palette()
        self.audit_typography()
        self.audit_spacing()
        self.audit_borders()
        self.audit_ui_components()
        self.audit_asset_directories()

        # Generate report
        report = self._generate_report()

        print()
        print("=" * 60)
        print("📊 AUDIT SUMMARY")
        print("=" * 60)
        print(f"  Files Scanned: {self.stats.files_scanned}")
        print(f"  Components Checked: {self.stats.ui_components_checked}")
        print(f"  Themes Validated: {self.stats.themes_validated}")
        print(f"  Color Checks: {self.stats.color_checks}")
        print(f"  Spacing Checks: {self.stats.spacing_checks}")
        print(f"  Border Checks: {self.stats.border_checks}")
        print()
        print(f"  Total Findings: {self.stats.total_findings}")
        print(f"    🔴 Critical: {self.stats.critical_count}")
        print(f"    🟠 Major: {self.stats.major_count}")
        print(f"    🟡 Moderate: {self.stats.moderate_count}")
        print(f"    🔵 Minor: {self.stats.minor_count}")
        print(f"    ⚪ Info: {self.stats.info_count}")
        print()

        return report

    def _generate_report(self) -> Dict[str, Any]:
        """Generate structured audit report"""
        total_effort = sum(f.effort_hours for f in self.findings)

        # Group findings by category
        findings_by_category = {}
        for f in self.findings:
            cat = f.category.value
            if cat not in findings_by_category:
                findings_by_category[cat] = []
            findings_by_category[cat].append(f.to_dict())

        # Group findings by severity
        findings_by_severity = {}
        for f in self.findings:
            sev = f.severity.value
            if sev not in findings_by_severity:
                findings_by_severity[sev] = []
            findings_by_severity[sev].append(f.to_dict())

        # Calculate consistency score
        max_score = 100
        deductions = {
            Severity.CRITICAL: 15,
            Severity.MAJOR: 8,
            Severity.MODERATE: 3,
            Severity.MINOR: 1,
            Severity.INFO: 0,
        }

        score = max_score
        for f in self.findings:
            score -= deductions.get(f.severity, 0)
        score = max(0, score)

        return {
            "audit_info": {
                "timestamp": datetime.now().isoformat(),
                "project_root": str(self.project_root),
                "audit_type": "visual_consistency",
                "version": "1.0.0",
            },
            "statistics": {
                "files_scanned": self.stats.files_scanned,
                "ui_components_checked": self.stats.ui_components_checked,
                "themes_validated": self.stats.themes_validated,
                "color_checks": self.stats.color_checks,
                "spacing_checks": self.stats.spacing_checks,
                "border_checks": self.stats.border_checks,
                "total_findings": self.stats.total_findings,
                "by_severity": {
                    "critical": self.stats.critical_count,
                    "major": self.stats.major_count,
                    "moderate": self.stats.moderate_count,
                    "minor": self.stats.minor_count,
                    "info": self.stats.info_count,
                },
            },
            "scores": {
                "visual_consistency_score": score,
                "grade": self._score_to_grade(score),
                "total_effort_hours": total_effort,
            },
            "findings_by_category": findings_by_category,
            "findings_by_severity": findings_by_severity,
            "all_findings": [f.to_dict() for f in self.findings],
            "recommendations": self._generate_recommendations(),
        }

    def _score_to_grade(self, score: int) -> str:
        """Convert numeric score to letter grade"""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"

    def _generate_recommendations(self) -> List[Dict[str, Any]]:
        """Generate prioritized recommendations"""
        recommendations = []

        # Critical fixes first
        if self.stats.critical_count > 0:
            recommendations.append(
                {
                    "priority": 1,
                    "title": "Address Critical Issues",
                    "description": f"Fix {self.stats.critical_count} critical issues before beta",
                    "effort": sum(
                        f.effort_hours
                        for f in self.findings
                        if f.severity == Severity.CRITICAL
                    ),
                }
            )

        # Theme standardization
        theme_findings = [
            f for f in self.findings if f.category == Category.COLOR_PALETTE
        ]
        if len(theme_findings) > 5:
            recommendations.append(
                {
                    "priority": 2,
                    "title": "Standardize Color Usage",
                    "description": "Multiple color inconsistencies found - review theme usage",
                    "effort": sum(f.effort_hours for f in theme_findings),
                }
            )

        # Spacing consistency
        spacing_findings = [f for f in self.findings if f.category == Category.SPACING]
        if len(spacing_findings) > 3:
            recommendations.append(
                {
                    "priority": 3,
                    "title": "Apply Spacing Tokens",
                    "description": "Use design system spacing tokens consistently",
                    "effort": sum(f.effort_hours for f in spacing_findings),
                }
            )

        # Accessibility
        a11y_findings = [
            f for f in self.findings if f.category == Category.ACCESSIBILITY
        ]
        if a11y_findings:
            recommendations.append(
                {
                    "priority": 2,
                    "title": "Improve Accessibility",
                    "description": f"{len(a11y_findings)} accessibility improvements needed",
                    "effort": sum(f.effort_hours for f in a11y_findings),
                }
            )

        return recommendations


def generate_markdown_report(report: Dict[str, Any], output_path: Path) -> None:
    """Generate markdown report from audit data"""

    timestamp = report["audit_info"]["timestamp"]
    stats = report["statistics"]
    scores = report["scores"]

    md_content = f"""# Visual Consistency Audit Report

**Generated**: {timestamp}  
**Audit Type**: Visual Consistency  
**Version**: {report["audit_info"]["version"]}

---

## 📊 Executive Summary

| Metric | Value |
|--------|-------|
| Visual Consistency Score | **{scores["visual_consistency_score"]}/100** ({scores["grade"]}) |
| Total Findings | {stats["total_findings"]} |
| Estimated Effort | {scores["total_effort_hours"]:.1f} hours |

### Severity Distribution

| Severity | Count | Description |
|----------|-------|-------------|
| 🔴 Critical | {stats["by_severity"]["critical"]} | Blocks beta, must fix immediately |
| 🟠 Major | {stats["by_severity"]["major"]} | Significant issue, fix before beta |
| 🟡 Moderate | {stats["by_severity"]["moderate"]} | Noticeable issue, should fix |
| 🔵 Minor | {stats["by_severity"]["minor"]} | Polish item, nice to have |
| ⚪ Info | {stats["by_severity"]["info"]} | Informational note |

---

## 📈 Audit Statistics

- **Files Scanned**: {stats["files_scanned"]}
- **UI Components Checked**: {stats["ui_components_checked"]}
- **Themes Validated**: {stats["themes_validated"]}
- **Color Checks Performed**: {stats["color_checks"]}
- **Spacing Checks Performed**: {stats["spacing_checks"]}
- **Border Checks Performed**: {stats["border_checks"]}

---

## 🎯 Prioritized Recommendations

"""

    for rec in report.get("recommendations", []):
        md_content += f"""### Priority {rec["priority"]}: {rec["title"]}

{rec["description"]}

**Estimated Effort**: {rec["effort"]:.1f} hours

"""

    md_content += """---

## 📋 Detailed Findings

"""

    # Group by category
    for category, findings in report.get("findings_by_category", {}).items():
        if not findings:
            continue

        md_content += f"""### {category.replace("_", " ").title()}

| ID | Severity | Title | File | Effort |
|----|----------|-------|------|--------|
"""
        for f in findings:
            severity_icon = {
                "critical": "🔴",
                "major": "🟠",
                "moderate": "🟡",
                "minor": "🔵",
                "info": "⚪",
            }.get(f["severity"], "⚪")

            file_display = (
                f["file_path"][:40] + "..."
                if len(f["file_path"]) > 40
                else f["file_path"]
            )

            md_content += f"| {f['id']} | {severity_icon} {f['severity'].title()} | {f['title']} | `{file_display}` | {f['effort_hours']}h |\n"

        md_content += "\n"

    md_content += """---

## 📄 All Findings (Detailed)

"""

    # Detailed findings by severity
    for severity in ["critical", "major", "moderate", "minor", "info"]:
        findings = report.get("findings_by_severity", {}).get(severity, [])
        if not findings:
            continue

        severity_icon = {
            "critical": "🔴",
            "major": "🟠",
            "moderate": "🟡",
            "minor": "🔵",
            "info": "⚪",
        }[severity]

        md_content += f"""### {severity_icon} {severity.title()} Issues

"""
        for f in findings:
            md_content += f"""#### {f["id"]}: {f["title"]}

- **Category**: {f["category"]}
- **File**: `{f["file_path"]}`{f" (line {f['line_number']})" if f.get('line_number') else ""}
- **Description**: {f["description"]}
"""
            if f.get("current_value"):
                md_content += f"- **Current Value**: `{f['current_value']}`\n"
            if f.get("expected_value"):
                md_content += f"- **Expected Value**: `{f['expected_value']}`\n"
            if f.get("recommendation"):
                md_content += f"- **Recommendation**: {f['recommendation']}\n"
            md_content += f"- **Effort**: {f['effort_hours']} hours\n\n"

    md_content += """---

## ✅ Next Steps

1. Address all **Critical** issues immediately
2. Schedule **Major** issues for next sprint
3. Create tickets for **Moderate** issues
4. Add **Minor** issues to backlog
5. Re-run audit after fixes to verify improvements

---

*This report was auto-generated by the Visual Consistency Audit tool.*
"""

    output_path.write_text(md_content, encoding="utf-8")
    print(f"📄 Markdown report saved: {output_path}")


def main():
    """Main entry point"""
    # Determine project root
    script_path = Path(__file__).resolve()
    project_root = script_path.parent.parent.parent

    if not (project_root / "src" / "kaiju_guardians").exists():
        print("❌ Error: Could not find project root")
        sys.exit(1)

    # Run audit
    auditor = VisualConsistencyAuditor(project_root)
    report = auditor.run_full_audit()

    # Save reports
    reports_dir = project_root / "reports" / "art"
    reports_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # JSON report
    json_path = reports_dir / f"visual_consistency_audit_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print(f"📊 JSON report saved: {json_path}")

    # Markdown report
    md_path = reports_dir / f"visual_consistency_audit_{timestamp}.md"
    generate_markdown_report(report, md_path)

    # Latest symlink-style copy
    latest_md = reports_dir / "visual_consistency_audit_2026_04.md"
    generate_markdown_report(report, latest_md)

    return 0 if auditor.stats.critical_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

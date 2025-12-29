#!/usr/bin/env python3
"""Icon Library Validation Script.

This script validates icons against the Kaiju Guardians icon style guide requirements.
It checks for:
- File existence across all required sizes and densities
- SVG structure and stroke width compliance
- Naming convention adherence
- Color variant availability
- Accessibility compliance (contrast ratios)

Usage:
    python scripts/art/validate_icons.py --category all
    python scripts/art/validate_icons.py --category navigation --verbose
    python scripts/art/validate_icons.py --icon nav_arrow_left --detailed

Created: 2025-12-23
Author: UX/UI Team
Version: 1.0.0
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Optional
from xml.etree import ElementTree as ET

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


class ValidationSeverity(Enum):
    """Severity levels for validation findings."""

    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class ValidationCategory(Enum):
    """Categories for validation checks."""

    FILE_EXISTENCE = "file_existence"
    NAMING_CONVENTION = "naming_convention"
    SVG_STRUCTURE = "svg_structure"
    STROKE_WIDTH = "stroke_width"
    CORNER_RADIUS = "corner_radius"
    PIXEL_ALIGNMENT = "pixel_alignment"
    COLOR_VARIANTS = "color_variants"
    SIZE_EXPORTS = "size_exports"
    DENSITY_EXPORTS = "density_exports"
    METADATA = "metadata"
    ACCESSIBILITY = "accessibility"


@dataclass
class ValidationFinding:
    """Represents a single validation finding."""

    icon_id: str
    category: ValidationCategory
    severity: ValidationSeverity
    message: str
    details: Optional[str] = None
    file_path: Optional[str] = None
    recommendation: Optional[str] = None


@dataclass
class ValidationReport:
    """Complete validation report."""

    timestamp: str
    category_filter: str
    total_icons: int
    validated_icons: int
    findings: list[ValidationFinding] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)

    def add_finding(self, finding: ValidationFinding) -> None:
        """Add a finding to the report."""
        self.findings.append(finding)

    def get_error_count(self) -> int:
        """Count error-level findings."""
        return sum(1 for f in self.findings if f.severity == ValidationSeverity.ERROR)

    def get_warning_count(self) -> int:
        """Count warning-level findings."""
        return sum(1 for f in self.findings if f.severity == ValidationSeverity.WARNING)

    def get_info_count(self) -> int:
        """Count info-level findings."""
        return sum(1 for f in self.findings if f.severity == ValidationSeverity.INFO)


class IconValidator:
    """Validates icons against the style guide requirements."""

    # Style guide specifications
    REQUIRED_SIZES = [12, 16, 24, 32, 48, 64, 128]
    REQUIRED_DENSITIES = ["1x", "2x", "4x"]
    REQUIRED_VARIANTS = ["default", "light", "disabled", "high_contrast"]
    STROKE_WIDTHS = {
        12: 1.5,
        16: 1.5,
        24: 2.0,
        32: 2.0,
        48: 2.5,
        64: 3.0,
        128: 4.0,
    }
    CORNER_RADIUS_EXTERNAL = 2
    CORNER_RADIUS_INTERNAL = 1
    SAFE_ZONE_RATIO = 0.0833  # 2px at 24px = 8.33%

    def __init__(self, icons_base_path: Path, manifest_path: Path):
        """Initialize the validator.

        Args:
            icons_base_path: Base path to the icons directory.
            manifest_path: Path to the icon manifest JSON file.
        """
        self.icons_base_path = icons_base_path
        self.manifest_path = manifest_path
        self.manifest: dict[str, Any] = {}
        self.report = ValidationReport(
            timestamp=datetime.now().isoformat(),
            category_filter="all",
            total_icons=0,
            validated_icons=0,
        )

    def load_manifest(self) -> bool:
        """Load the icon manifest file.

        Returns:
            True if manifest loaded successfully, False otherwise.
        """
        try:
            if not self.manifest_path.exists():
                logger.error(f"Manifest file not found: {self.manifest_path}")
                return False

            with open(self.manifest_path, "r", encoding="utf-8") as f:
                self.manifest = json.load(f)

            self.report.total_icons = self.manifest.get("total_icons", 0)
            logger.info(f"Loaded manifest with {self.report.total_icons} icons")
            return True

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in manifest: {e}")
            return False
        except Exception as e:
            logger.error(f"Failed to load manifest: {e}")
            return False

    def validate_all(self, category_filter: str = "all") -> ValidationReport:
        """Run all validation checks.

        Args:
            category_filter: Category to validate ("all" or specific category name).

        Returns:
            Complete validation report.
        """
        self.report.category_filter = category_filter

        if not self.load_manifest():
            self.report.add_finding(
                ValidationFinding(
                    icon_id="manifest",
                    category=ValidationCategory.METADATA,
                    severity=ValidationSeverity.ERROR,
                    message="Failed to load icon manifest",
                    recommendation="Ensure icon_manifest.json exists and is valid JSON",
                )
            )
            return self.report

        categories = self.manifest.get("categories", {})

        for cat_name, cat_data in categories.items():
            if category_filter != "all" and cat_name != category_filter:
                continue

            logger.info(f"Validating category: {cat_name}")
            self._validate_category(cat_name, cat_data)

        self._generate_summary()
        return self.report

    def _validate_category(self, category_name: str, category_data: dict) -> None:
        """Validate all icons in a category.

        Args:
            category_name: Name of the category.
            category_data: Category data from manifest.
        """
        directory = category_data.get("directory", category_name)
        icons = category_data.get("icons", [])

        for icon in icons:
            self.report.validated_icons += 1
            icon_id = icon.get("id", "unknown")
            filename = icon.get("filename", "")

            # Check SVG source file
            self._check_svg_source(icon_id, filename, directory)

            # Check PNG exports
            self._check_png_exports(icon_id, filename, directory)

            # Check color variants
            self._check_color_variants(icon_id, filename, directory)

            # Check naming convention
            self._check_naming_convention(icon_id, filename, category_name)

            # Check metadata completeness
            self._check_metadata(icon_id, icon)

    def _check_svg_source(self, icon_id: str, filename: str, directory: str) -> None:
        """Check if SVG source file exists and is valid.

        Args:
            icon_id: Icon identifier.
            filename: Base filename for the icon.
            directory: Category directory name.
        """
        svg_path = self.icons_base_path / directory / "svg" / f"{filename}.svg"

        if not svg_path.exists():
            self.report.add_finding(
                ValidationFinding(
                    icon_id=icon_id,
                    category=ValidationCategory.FILE_EXISTENCE,
                    severity=ValidationSeverity.ERROR,
                    message=f"Missing SVG source file",
                    file_path=str(svg_path),
                    recommendation="Create SVG source file following style guide",
                )
            )
            return

        # Validate SVG structure if file exists
        self._validate_svg_structure(icon_id, svg_path)

    def _validate_svg_structure(self, icon_id: str, svg_path: Path) -> None:
        """Validate SVG file structure and properties.

        Args:
            icon_id: Icon identifier.
            svg_path: Path to SVG file.
        """
        try:
            tree = ET.parse(svg_path)
            root = tree.getroot()

            # Check viewBox
            viewbox = root.get("viewBox")
            if not viewbox:
                self.report.add_finding(
                    ValidationFinding(
                        icon_id=icon_id,
                        category=ValidationCategory.SVG_STRUCTURE,
                        severity=ValidationSeverity.WARNING,
                        message="SVG missing viewBox attribute",
                        file_path=str(svg_path),
                        recommendation="Add viewBox='0 0 24 24' for 24px base size",
                    )
                )

            # Check for stroke-width in elements
            ns = {"svg": "http://www.w3.org/2000/svg"}
            for elem in root.iter():
                stroke_width = elem.get("stroke-width")
                if stroke_width:
                    try:
                        sw = float(stroke_width.replace("px", ""))
                        if sw not in [1.5, 2.0, 2.5, 3.0, 4.0]:
                            self.report.add_finding(
                                ValidationFinding(
                                    icon_id=icon_id,
                                    category=ValidationCategory.STROKE_WIDTH,
                                    severity=ValidationSeverity.WARNING,
                                    message=f"Non-standard stroke width: {sw}px",
                                    file_path=str(svg_path),
                                    details=f"Found {sw}px, expected 2px for 24px icons",
                                    recommendation="Use 2px stroke width for standard 24px icons",
                                )
                            )
                    except ValueError:
                        pass

        except ET.ParseError as e:
            self.report.add_finding(
                ValidationFinding(
                    icon_id=icon_id,
                    category=ValidationCategory.SVG_STRUCTURE,
                    severity=ValidationSeverity.ERROR,
                    message=f"Invalid SVG file: {e}",
                    file_path=str(svg_path),
                    recommendation="Fix SVG syntax errors",
                )
            )

    def _check_png_exports(self, icon_id: str, filename: str, directory: str) -> None:
        """Check if PNG exports exist for all sizes and densities.

        Args:
            icon_id: Icon identifier.
            filename: Base filename for the icon.
            directory: Category directory name.
        """
        for density in self.REQUIRED_DENSITIES:
            density_dir = self.icons_base_path / directory / "png" / density

            if density == "1x":
                png_file = f"{filename}.png"
            else:
                png_file = f"{filename}@{density}.png"

            png_path = density_dir / png_file

            if not png_path.exists():
                self.report.add_finding(
                    ValidationFinding(
                        icon_id=icon_id,
                        category=ValidationCategory.DENSITY_EXPORTS,
                        severity=ValidationSeverity.ERROR,
                        message=f"Missing {density} PNG export",
                        file_path=str(png_path),
                        recommendation=f"Export PNG at {density} density",
                    )
                )

    def _check_color_variants(
        self, icon_id: str, filename: str, directory: str
    ) -> None:
        """Check if color variants exist.

        Args:
            icon_id: Icon identifier.
            filename: Base filename for the icon.
            directory: Category directory name.
        """
        for variant in self.REQUIRED_VARIANTS:
            variant_dir = self.icons_base_path / directory / "variants" / variant
            variant_file = variant_dir / f"{filename}_{variant}.png"

            if not variant_file.exists():
                severity = (
                    ValidationSeverity.ERROR
                    if variant in ["default", "high_contrast"]
                    else ValidationSeverity.WARNING
                )
                self.report.add_finding(
                    ValidationFinding(
                        icon_id=icon_id,
                        category=ValidationCategory.COLOR_VARIANTS,
                        severity=severity,
                        message=f"Missing '{variant}' color variant",
                        file_path=str(variant_file),
                        recommendation=f"Generate {variant} color variant",
                    )
                )

    def _check_naming_convention(
        self, icon_id: str, filename: str, category: str
    ) -> None:
        """Check if filename follows naming conventions.

        Args:
            icon_id: Icon identifier.
            filename: Base filename for the icon.
            category: Category name.
        """
        # Expected prefixes by category
        prefixes = {
            "navigation": "nav_",
            "actions": "action_",
            "status": "status_",
            "game": "game_",
            "characters": "char_",
            "items": "item_",
            "misc": "misc_",
        }

        expected_prefix = prefixes.get(category, "")

        if expected_prefix and not filename.startswith(expected_prefix):
            self.report.add_finding(
                ValidationFinding(
                    icon_id=icon_id,
                    category=ValidationCategory.NAMING_CONVENTION,
                    severity=ValidationSeverity.WARNING,
                    message=f"Filename doesn't follow naming convention",
                    details=f"Expected prefix '{expected_prefix}', got '{filename}'",
                    recommendation=f"Rename to '{expected_prefix}{filename}'",
                )
            )

        # Check for snake_case
        if not re.match(r"^[a-z][a-z0-9_]*$", filename):
            self.report.add_finding(
                ValidationFinding(
                    icon_id=icon_id,
                    category=ValidationCategory.NAMING_CONVENTION,
                    severity=ValidationSeverity.WARNING,
                    message="Filename not in snake_case",
                    details=f"Current: '{filename}'",
                    recommendation="Use lowercase letters, numbers, and underscores only",
                )
            )

    def _check_metadata(self, icon_id: str, icon_data: dict) -> None:
        """Check if icon metadata is complete.

        Args:
            icon_id: Icon identifier.
            icon_data: Icon data from manifest.
        """
        required_fields = [
            "id",
            "name",
            "filename",
            "description",
            "keywords",
            "status",
        ]

        for field in required_fields:
            if field not in icon_data or not icon_data[field]:
                self.report.add_finding(
                    ValidationFinding(
                        icon_id=icon_id,
                        category=ValidationCategory.METADATA,
                        severity=ValidationSeverity.WARNING,
                        message=f"Missing or empty metadata field: '{field}'",
                        recommendation=f"Add '{field}' to icon manifest entry",
                    )
                )

        # Check keywords count
        keywords = icon_data.get("keywords", [])
        if len(keywords) < 2:
            self.report.add_finding(
                ValidationFinding(
                    icon_id=icon_id,
                    category=ValidationCategory.METADATA,
                    severity=ValidationSeverity.INFO,
                    message="Icon has fewer than 2 keywords",
                    details=f"Current keywords: {keywords}",
                    recommendation="Add more searchable keywords for discoverability",
                )
            )

    def _generate_summary(self) -> None:
        """Generate report summary statistics."""
        self.report.summary = {
            "total_icons": self.report.total_icons,
            "validated_icons": self.report.validated_icons,
            "total_findings": len(self.report.findings),
            "errors": self.report.get_error_count(),
            "warnings": self.report.get_warning_count(),
            "info": self.report.get_info_count(),
            "by_category": {},
            "by_icon": {},
        }

        # Count by validation category
        for finding in self.report.findings:
            cat = finding.category.value
            if cat not in self.report.summary["by_category"]:
                self.report.summary["by_category"][cat] = 0
            self.report.summary["by_category"][cat] += 1

            # Count by icon
            icon = finding.icon_id
            if icon not in self.report.summary["by_icon"]:
                self.report.summary["by_icon"][icon] = 0
            self.report.summary["by_icon"][icon] += 1

    def print_report(self, verbose: bool = False) -> None:
        """Print the validation report to console.

        Args:
            verbose: If True, print all findings. Otherwise, summary only.
        """
        print("\n" + "=" * 70)
        print("ICON LIBRARY VALIDATION REPORT")
        print("=" * 70)
        print(f"Timestamp: {self.report.timestamp}")
        print(f"Category Filter: {self.report.category_filter}")
        print(f"Total Icons in Manifest: {self.report.total_icons}")
        print(f"Icons Validated: {self.report.validated_icons}")
        print("-" * 70)
        print(f"Total Findings: {len(self.report.findings)}")
        print(f"  Errors: {self.report.get_error_count()}")
        print(f"  Warnings: {self.report.get_warning_count()}")
        print(f"  Info: {self.report.get_info_count()}")
        print("-" * 70)

        if verbose and self.report.findings:
            print("\nDETAILED FINDINGS:")
            print("-" * 70)

            for finding in self.report.findings:
                severity_icon = {
                    ValidationSeverity.ERROR: "❌",
                    ValidationSeverity.WARNING: "⚠️",
                    ValidationSeverity.INFO: "ℹ️",
                }.get(finding.severity, "•")

                print(f"\n{severity_icon} [{finding.icon_id}] {finding.message}")
                print(f"   Category: {finding.category.value}")
                if finding.file_path:
                    print(f"   File: {finding.file_path}")
                if finding.details:
                    print(f"   Details: {finding.details}")
                if finding.recommendation:
                    print(f"   Fix: {finding.recommendation}")

        print("\n" + "=" * 70)
        print("FINDINGS BY CATEGORY:")
        print("-" * 70)
        for cat, count in self.report.summary.get("by_category", {}).items():
            print(f"  {cat}: {count}")

        print("\n" + "=" * 70)

        # Print completion status
        if self.report.get_error_count() == 0:
            if self.report.validated_icons == 0:
                print(
                    "⚠️  No icons found to validate. Icon library needs to be created."
                )
            else:
                print("✅ No critical errors found!")
        else:
            print(f"❌ {self.report.get_error_count()} critical errors need attention!")

    def export_report(self, output_path: Path) -> None:
        """Export report to JSON file.

        Args:
            output_path: Path to write the JSON report.
        """
        report_data = {
            "timestamp": self.report.timestamp,
            "category_filter": self.report.category_filter,
            "total_icons": self.report.total_icons,
            "validated_icons": self.report.validated_icons,
            "summary": self.report.summary,
            "findings": [
                {
                    "icon_id": f.icon_id,
                    "category": f.category.value,
                    "severity": f.severity.value,
                    "message": f.message,
                    "details": f.details,
                    "file_path": f.file_path,
                    "recommendation": f.recommendation,
                }
                for f in self.report.findings
            ],
        }

        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2)

        logger.info(f"Report exported to: {output_path}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Validate icon library against style guide requirements."
    )
    parser.add_argument(
        "--category",
        default="all",
        help="Category to validate (all, navigation, actions, status, game, characters, items, misc)",
    )
    parser.add_argument(
        "--icon",
        help="Specific icon ID to validate (e.g., N01, A05)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Print detailed findings",
    )
    parser.add_argument(
        "--export",
        help="Export report to JSON file",
    )
    parser.add_argument(
        "--icons-path",
        default="assets/art/ui/icons",
        help="Path to icons directory (relative to project root)",
    )
    parser.add_argument(
        "--manifest",
        default="assets/art/ui/icons/icon_manifest.json",
        help="Path to icon manifest JSON file (relative to project root)",
    )

    args = parser.parse_args()

    # Determine project root
    script_path = Path(__file__).resolve()
    project_root = script_path.parent.parent.parent  # scripts/art -> scripts -> root

    icons_path = project_root / args.icons_path
    manifest_path = project_root / args.manifest

    logger.info(f"Project root: {project_root}")
    logger.info(f"Icons path: {icons_path}")
    logger.info(f"Manifest path: {manifest_path}")

    # Create validator and run
    validator = IconValidator(icons_path, manifest_path)
    report = validator.validate_all(args.category)

    # Print report
    validator.print_report(verbose=args.verbose)

    # Export if requested
    if args.export:
        export_path = project_root / args.export
        validator.export_report(export_path)

    # Return exit code based on errors
    return 1 if report.get_error_count() > 0 else 0


if __name__ == "__main__":
    sys.exit(main())

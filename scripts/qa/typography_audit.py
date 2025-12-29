#!/usr/bin/env python3
"""
Typography Audit Script - VIS-008

Scans UI components for non-compliant typography values and provides
detailed findings for the Design System v2.0 typography scale.

Design System v2.0 Typography Scale:
- 10px (caption-xs)
- 12px (caption, small)
- 14px (body-sm)
- 16px (body - minimum for accessibility)
- 18px (body-lg)
- 20px (h5)
- 24px (h4)
- 32px (h3)
- 48px (h1/h2)

WCAG 2.1 References:
- 1.4.4 Resize text: Text can be resized up to 200% without loss
- 1.4.12 Text Spacing: No loss of content when spacing is adjusted

Usage:
    python scripts/qa/typography_audit.py [--fix] [--verbose] [--report]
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
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))


class Severity(Enum):
    """Finding severity levels."""

    HIGH = auto()  # Below minimum accessibility size (16px for body)
    MEDIUM = auto()  # Non-standard size but acceptable
    LOW = auto()  # Minor deviation, style preference
    INFO = auto()  # Informational only


class FindingCategory(Enum):
    """Categories of typography findings."""

    NON_STANDARD_SIZE = auto()
    BELOW_MINIMUM = auto()
    INCONSISTENT_LINE_HEIGHT = auto()
    HARDCODED_VALUE = auto()
    MISSING_CONTEXT = auto()


@dataclass
class TypographyFinding:
    """A single typography audit finding."""

    file_path: str
    line_number: int
    category: FindingCategory
    severity: Severity
    current_value: int
    recommended_value: int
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
            "current_value": self.current_value,
            "recommended_value": self.recommended_value,
            "context": self.context,
            "code_snippet": self.code_snippet,
            "description": self.description,
            "can_autofix": self.can_autofix,
        }


@dataclass
class TypographyAuditResults:
    """Complete audit results."""

    findings: List[TypographyFinding] = field(default_factory=list)
    files_scanned: int = 0
    files_with_issues: Set[str] = field(default_factory=set)
    total_font_usages: int = 0
    compliant_usages: int = 0
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def compliance_rate(self) -> float:
        """Calculate compliance rate as percentage."""
        if self.total_font_usages == 0:
            return 100.0
        return (self.compliant_usages / self.total_font_usages) * 100

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "timestamp": self.timestamp,
            "summary": {
                "files_scanned": self.files_scanned,
                "files_with_issues": len(self.files_with_issues),
                "total_font_usages": self.total_font_usages,
                "compliant_usages": self.compliant_usages,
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


class TypographyScale:
    """Design System v2.0 Typography Scale."""

    # Valid font sizes in the typography scale
    VALID_SIZES: Set[int] = {10, 12, 14, 16, 18, 20, 24, 32, 48}

    # Minimum accessible sizes by context
    MIN_SIZES: Dict[str, int] = {
        "body": 16,
        "caption": 12,
        "small": 12,
        "button": 14,
        "heading": 18,
        "title": 24,
        "tooltip": 12,
        "menu": 14,
        "dialog": 16,
        "hud": 14,
        "default": 14,
    }

    # Recommended sizes for target audience (ages 8-15)
    RECOMMENDED_SIZES: Dict[str, int] = {
        "body": 18,
        "caption": 14,
        "small": 14,
        "button": 16,
        "heading": 22,  # Round to 24 in scale
        "title": 28,  # Round to 32 in scale
        "tooltip": 14,
        "menu": 16,
        "dialog": 18,
        "hud": 16,
        "default": 16,
    }

    # Size name mapping
    SIZE_NAMES: Dict[int, str] = {
        10: "caption-xs",
        12: "caption/small",
        14: "body-sm",
        16: "body (minimum)",
        18: "body-lg",
        20: "h5",
        24: "h4",
        32: "h3",
        48: "h1/h2",
    }

    # Line height multipliers
    LINE_HEIGHT_MULTIPLIERS: Dict[str, float] = {
        "tight": 1.1,
        "normal": 1.3,
        "relaxed": 1.5,
        "loose": 1.8,
    }

    @classmethod
    def is_valid(cls, size: int) -> bool:
        """Check if size is in the valid typography scale."""
        return size in cls.VALID_SIZES

    @classmethod
    def get_nearest(cls, size: int) -> int:
        """Get the nearest valid size from the scale."""
        if size <= 0:
            return 12  # Minimum caption size
        if size <= 11:
            return 10
        if size <= 13:
            return 12
        if size <= 15:
            return 14
        if size <= 17:
            return 16
        if size <= 19:
            return 18
        if size <= 22:
            return 20
        if size <= 28:
            return 24
        if size <= 40:
            return 32
        return 48

    @classmethod
    def get_minimum(cls, context: str) -> int:
        """Get minimum size for context."""
        return cls.MIN_SIZES.get(context.lower(), cls.MIN_SIZES["default"])

    @classmethod
    def get_size_name(cls, size: int) -> str:
        """Get the semantic name for a size."""
        return cls.SIZE_NAMES.get(size, f"non-standard ({size}px)")


class TypographyAuditor:
    """Audits Python files for typography compliance."""

    # Patterns to detect font size usage
    FONT_SIZE_PATTERNS = [
        # Direct font_size parameter
        r"font_size\s*[=:]\s*(\d+)",
        # get_font with size
        r"get_font\s*\([^)]*,\s*(\d+)\s*\)",
        r"get_font\s*\([^)]*size\s*=\s*(\d+)",
        # Font constructor
        r"Font\s*\(\s*None\s*,\s*(\d+)\s*\)",
        r"pygame\.font\.Font\s*\(\s*None\s*,\s*(\d+)\s*\)",
        r"pygame\.font\.SysFont\s*\([^,]+,\s*(\d+)",
        # Font size in render calls (common pattern)
        r"\.render\([^,]+,\s*True\s*,[^)]+\)\s*#.*size\s*=?\s*(\d+)",
        # Explicit font size variables
        r"FONT_SIZE\s*[=:]\s*(\d+)",
        r"_font_size\s*=\s*(\d+)",
        r"text_size\s*[=:]\s*(\d+)",
        # Line height patterns
        r"line_height\s*[=:]\s*(\d+)",
        r"LINE_HEIGHT\s*[=:]\s*(\d+)",
    ]

    # Context detection patterns
    CONTEXT_PATTERNS = {
        "body": [r"body|text|content|paragraph|description"],
        "caption": [r"caption|small|fine|note|progress"],
        "button": [r"button|btn|action|submit"],
        "heading": [r"heading|header|h[1-6]|title"],
        "title": [r"title|headline|hero"],
        "menu": [r"menu|item|option|nav"],
        "dialog": [r"dialog|modal|popup|alert"],
        "tooltip": [r"tooltip|hint|help"],
        "hud": [
            r"hud|health|energy|score|status|objective|partner|label|hotkey|minimap|distance"
        ],
    }

    # Files/patterns to exclude from audit (constants, limits, not actual font sizes)
    EXCLUDE_PATTERNS = [
        r"_MIN_FONT_SIZE\s*=",
        r"_MAX_FONT_SIZE\s*=",
        r"min_size\s*=",
        r"max_size\s*=",
        r"MIN_FONT_SIZES",
        r"_MAX_EVENT_HISTORY",
        r"_DEFAULT_CACHE_SIZE",
        r"cache_max_size",
    ]

    # Files to exclude entirely (utility files, not actual UI rendering)
    EXCLUDE_FILES = [
        "text_scaling.py",  # Contains constraint constants, not actual font usages
        "typography.py",  # Typography constants module itself
    ]

    # HUD context patterns that allow 14px as minimum
    HUD_CONTEXT_PATTERNS = [
        r"hud",
        r"health",
        r"energy",
        r"score",
        r"status",
        r"objective",
        r"partner",
        r"label",
        r"hotkey",
        r"minimap",
        r"distance",
        r"ability",
        r"combo",
        r"tracker",
    ]

    def __init__(self, src_root: Path, verbose: bool = False):
        """Initialize auditor."""
        self.src_root = src_root
        self.verbose = verbose
        self.results = TypographyAuditResults()

    def audit_directory(self, directory: Path) -> TypographyAuditResults:
        """Audit all Python files in directory."""
        for py_file in directory.rglob("*.py"):
            # Skip test files and __pycache__
            if "__pycache__" in str(py_file) or "test_" in py_file.name:
                continue
            self.audit_file(py_file)

        return self.results

    def audit_file(self, file_path: Path) -> None:
        """Audit a single Python file."""
        # Skip excluded files
        if file_path.name in self.EXCLUDE_FILES:
            if self.verbose:
                print(f"Skipping excluded file: {file_path.name}")
            return

        try:
            content = file_path.read_text(encoding="utf-8")
            lines = content.split("\n")
            self.results.files_scanned += 1

            if self.verbose:
                print(f"Scanning: {file_path.relative_to(self.src_root)}")

            # Parse AST for more accurate detection
            try:
                tree = ast.parse(content)
                self._audit_ast(tree, file_path, lines)
            except SyntaxError:
                # Fall back to regex if AST parsing fails
                pass

            # Regex-based detection for patterns AST might miss
            self._audit_regex(file_path, lines)

        except Exception as e:
            if self.verbose:
                print(f"Error scanning {file_path}: {e}")

    def _audit_ast(self, tree: ast.AST, file_path: Path, lines: List[str]) -> None:
        """Audit using AST analysis."""
        for node in ast.walk(tree):
            # Check function calls
            if isinstance(node, ast.Call):
                self._check_call_node(node, file_path, lines)

            # Check assignments
            elif isinstance(node, ast.Assign):
                self._check_assign_node(node, file_path, lines)

            # Check class attributes
            elif isinstance(node, ast.AnnAssign):
                self._check_annotated_assign(node, file_path, lines)

    def _check_call_node(
        self, node: ast.Call, file_path: Path, lines: List[str]
    ) -> None:
        """Check function call for font size parameters."""
        func_name = ""
        if isinstance(node.func, ast.Attribute):
            func_name = node.func.attr
        elif isinstance(node.func, ast.Name):
            func_name = node.func.id

        # Check get_font calls
        if func_name == "get_font":
            for keyword in node.keywords:
                if keyword.arg == "size" and isinstance(keyword.value, ast.Constant):
                    size = keyword.value.value
                    if isinstance(size, int):
                        self._record_font_usage(
                            file_path, node.lineno, size, lines, "get_font"
                        )
            # Check positional argument (usually second)
            if len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
                size = node.args[1].value
                if isinstance(size, int):
                    self._record_font_usage(
                        file_path, node.lineno, size, lines, "get_font"
                    )

        # Check Font constructor
        elif func_name in ("Font", "SysFont"):
            for i, arg in enumerate(node.args):
                if isinstance(arg, ast.Constant) and isinstance(arg.value, int):
                    # Font(None, size) or SysFont(name, size)
                    if (func_name == "Font" and i == 1) or (
                        func_name == "SysFont" and i == 1
                    ):
                        self._record_font_usage(
                            file_path, node.lineno, arg.value, lines, func_name
                        )

    def _check_assign_node(
        self, node: ast.Assign, file_path: Path, lines: List[str]
    ) -> None:
        """Check assignment for font size values."""
        for target in node.targets:
            if isinstance(target, ast.Name):
                name_lower = target.id.lower()
                if any(
                    keyword in name_lower
                    for keyword in ["font_size", "text_size", "fontsize", "line_height"]
                ):
                    if isinstance(node.value, ast.Constant) and isinstance(
                        node.value.value, int
                    ):
                        context = self._infer_context(target.id, lines[node.lineno - 1])
                        self._record_font_usage(
                            file_path, node.lineno, node.value.value, lines, context
                        )

    def _check_annotated_assign(
        self, node: ast.AnnAssign, file_path: Path, lines: List[str]
    ) -> None:
        """Check annotated assignment for font sizes."""
        if isinstance(node.target, ast.Name) and node.value:
            name_lower = node.target.id.lower()
            if any(
                keyword in name_lower
                for keyword in ["font_size", "text_size", "fontsize"]
            ):
                if isinstance(node.value, ast.Constant) and isinstance(
                    node.value.value, int
                ):
                    self._record_font_usage(
                        file_path,
                        node.lineno,
                        node.value.value,
                        lines,
                        "annotated_assign",
                    )

    def _audit_regex(self, file_path: Path, lines: List[str]) -> None:
        """Audit using regex patterns for cases AST might miss."""
        for i, line in enumerate(lines, 1):
            # Skip excluded patterns (constants, limits)
            if any(re.search(p, line) for p in self.EXCLUDE_PATTERNS):
                continue

            for pattern in self.FONT_SIZE_PATTERNS:
                matches = re.findall(pattern, line, re.IGNORECASE)
                for match in matches:
                    try:
                        size = int(match)
                        context = self._infer_context(line, line)
                        # Check if already recorded from AST
                        if not self._already_recorded(file_path, i, size):
                            self._record_font_usage(file_path, i, size, lines, context)
                    except ValueError:
                        continue

    def _already_recorded(self, file_path: Path, line_number: int, size: int) -> bool:
        """Check if this finding was already recorded."""
        rel_path = str(file_path.relative_to(self.src_root))
        for finding in self.results.findings:
            if (
                finding.file_path == rel_path
                and finding.line_number == line_number
                and finding.current_value == size
            ):
                return True
        return False

    def _record_font_usage(
        self,
        file_path: Path,
        line_number: int,
        size: int,
        lines: List[str],
        call_context: str,
    ) -> None:
        """Record a font size usage and create finding if non-compliant."""
        self.results.total_font_usages += 1
        rel_path = str(file_path.relative_to(self.src_root))

        # Get code snippet
        snippet = lines[line_number - 1].strip() if line_number <= len(lines) else ""

        # Check if this is a caption context (comments like Typography.CAPTION)
        if "CAPTION" in snippet.upper() or "caption" in call_context.lower():
            context = "caption"
        # Infer the usage context - check file path for HUD context
        elif (
            "/hud/" in str(file_path).lower()
            or "\\hud\\" in str(file_path).lower()
            or "hud" in file_path.name.lower()
        ):
            context = "hud"
        elif "health_bar" in file_path.name.lower():
            context = "hud"  # Health bars are HUD elements
        else:
            context = self._infer_context(call_context, snippet)

        # Check compliance
        is_valid = TypographyScale.is_valid(size)
        min_size = TypographyScale.get_minimum(context)

        if is_valid and size >= min_size:
            self.results.compliant_usages += 1
            return

        # Create finding
        recommended = TypographyScale.get_nearest(size)
        if recommended < min_size:
            recommended = min_size

        # Determine severity
        if size < min_size:
            severity = Severity.HIGH
            category = FindingCategory.BELOW_MINIMUM
            description = (
                f"Font size {size}px is below minimum accessible size "
                f"({min_size}px) for {context} context"
            )
        elif not is_valid:
            severity = Severity.MEDIUM
            category = FindingCategory.NON_STANDARD_SIZE
            description = (
                f"Font size {size}px is not in the typography scale. "
                f"Nearest valid size: {recommended}px ({TypographyScale.get_size_name(recommended)})"
            )
        else:
            severity = Severity.LOW
            category = FindingCategory.HARDCODED_VALUE
            description = (
                f"Consider using typography constant instead of hardcoded {size}px"
            )

        finding = TypographyFinding(
            file_path=rel_path,
            line_number=line_number,
            category=category,
            severity=severity,
            current_value=size,
            recommended_value=recommended,
            context=context,
            code_snippet=snippet,
            description=description,
            can_autofix=abs(size - recommended) <= 4,
        )

        self.results.findings.append(finding)
        self.results.files_with_issues.add(rel_path)

        if self.verbose:
            print(
                f"  [{severity.name}] Line {line_number}: {size}px -> {recommended}px ({context})"
            )

    def _infer_context(self, call_context: str, code_line: str) -> str:
        """Infer the typography context from code."""
        combined = f"{call_context} {code_line}".lower()

        # Check HUD context first (allows 14px minimum)
        for pattern in self.HUD_CONTEXT_PATTERNS:
            if re.search(pattern, combined):
                return "hud"

        for context, patterns in self.CONTEXT_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, combined):
                    return context

        return "default"


class TypographyConstants:
    """
    Design System v2.0 Typography Constants.

    Centralized font size values following the typography scale.
    All UI components should use these constants instead of hardcoded values.
    """

    # Typography scale
    CAPTION_XS: int = 10
    CAPTION: int = 12
    SMALL: int = 12
    BODY_SM: int = 14
    BODY: int = 16
    BODY_LG: int = 18
    H5: int = 20
    H4: int = 24
    H3: int = 32
    H1: int = 48
    H2: int = 48

    # Context-specific defaults
    DEFAULT_BODY: int = 16
    DEFAULT_BUTTON: int = 14
    DEFAULT_HEADING: int = 24
    DEFAULT_TITLE: int = 32
    DEFAULT_CAPTION: int = 12
    DEFAULT_MENU: int = 14
    DEFAULT_DIALOG: int = 16
    DEFAULT_TOOLTIP: int = 12
    DEFAULT_HUD: int = 14

    # Line heights (as multipliers)
    LINE_HEIGHT_TIGHT: float = 1.1
    LINE_HEIGHT_NORMAL: float = 1.3
    LINE_HEIGHT_RELAXED: float = 1.5
    LINE_HEIGHT_LOOSE: float = 1.8


def generate_constants_module(output_path: Path) -> None:
    """Generate the typography constants module."""
    content = '''"""
Design System v2.0 Typography Constants

Centralized font size values following the typography scale.
All UI components should use these constants instead of hardcoded values.

Typography Scale:
- 10px (caption-xs)
- 12px (caption, small)
- 14px (body-sm)
- 16px (body - minimum for accessibility)
- 18px (body-lg)
- 20px (h5)
- 24px (h4)
- 32px (h3)
- 48px (h1/h2)

Usage:
    from kaiju_guardians.ui.core.typography import Typography, FontSize

    # Use semantic typography
    size = Typography.BODY  # 16px
    heading_size = Typography.H3  # 32px

    # Or use FontSize enum
    size = FontSize.BODY.value  # 16px

See also: docs/design/ui/typography_guide.md
"""

from __future__ import annotations

from enum import IntEnum
from typing import Dict, Final, Tuple


class FontSize(IntEnum):
    """
    Design System v2.0 Font Size Scale.

    All font sizes in the UI should use these values.
    WCAG 2.1 requires minimum 16px for body text.
    """

    # Typography scale
    CAPTION_XS: int = 10
    """Extra small caption (10px) - fine print only"""

    CAPTION: int = 12
    """Caption/small text (12px) - secondary information"""

    BODY_SM: int = 14
    """Small body text (14px) - compact contexts"""

    BODY: int = 16
    """Standard body text (16px) - minimum accessible size"""

    BODY_LG: int = 18
    """Large body text (18px) - enhanced readability"""

    H5: int = 20
    """Heading level 5 (20px) - minor headings"""

    H4: int = 24
    """Heading level 4 (24px) - section headings"""

    H3: int = 32
    """Heading level 3 (32px) - major headings"""

    H2: int = 48
    """Heading level 2 (48px) - page titles"""

    H1: int = 48
    """Heading level 1 (48px) - hero text"""


class LineHeight(IntEnum):
    """
    Line height values as percentages (multiply by font size / 100).
    """

    TIGHT: int = 110
    """Tight line height (1.1x) - headings"""

    NORMAL: int = 130
    """Normal line height (1.3x) - body text"""

    RELAXED: int = 150
    """Relaxed line height (1.5x) - improved readability"""

    LOOSE: int = 180
    """Loose line height (1.8x) - large text blocks"""


class Typography:
    """
    Semantic typography constants for common UI contexts.

    Use these for specific UI contexts to ensure consistency.
    """

    # Typography scale aliases
    CAPTION_XS: Final[int] = FontSize.CAPTION_XS  # 10px
    """Extra small caption text"""

    CAPTION: Final[int] = FontSize.CAPTION  # 12px
    """Caption and small text"""

    SMALL: Final[int] = FontSize.CAPTION  # 12px
    """Alias for caption size"""

    BODY_SM: Final[int] = FontSize.BODY_SM  # 14px
    """Small body text"""

    BODY: Final[int] = FontSize.BODY  # 16px
    """Standard body text (WCAG minimum)"""

    BODY_LG: Final[int] = FontSize.BODY_LG  # 18px
    """Large body text"""

    H5: Final[int] = FontSize.H5  # 20px
    """Heading level 5"""

    H4: Final[int] = FontSize.H4  # 24px
    """Heading level 4"""

    H3: Final[int] = FontSize.H3  # 32px
    """Heading level 3"""

    H2: Final[int] = FontSize.H2  # 48px
    """Heading level 2"""

    H1: Final[int] = FontSize.H1  # 48px
    """Heading level 1"""

    # Context-specific defaults
    BUTTON_TEXT: Final[int] = FontSize.BODY_SM  # 14px
    """Button label text"""

    MENU_ITEM: Final[int] = FontSize.BODY_SM  # 14px
    """Menu item text"""

    DIALOG_TEXT: Final[int] = FontSize.BODY  # 16px
    """Dialog body text"""

    DIALOG_TITLE: Final[int] = FontSize.H4  # 24px
    """Dialog title text"""

    TOOLTIP_TEXT: Final[int] = FontSize.CAPTION  # 12px
    """Tooltip text"""

    HUD_TEXT: Final[int] = FontSize.BODY_SM  # 14px
    """HUD element text"""

    HUD_VALUE: Final[int] = FontSize.BODY  # 16px
    """HUD value text"""

    INPUT_TEXT: Final[int] = FontSize.BODY  # 16px
    """Input field text"""

    INPUT_LABEL: Final[int] = FontSize.BODY_SM  # 14px
    """Input label text"""

    # Line heights
    LINE_HEIGHT_TIGHT: Final[float] = 1.1
    """Tight line height for headings"""

    LINE_HEIGHT_NORMAL: Final[float] = 1.3
    """Normal line height for body text"""

    LINE_HEIGHT_RELAXED: Final[float] = 1.5
    """Relaxed line height for readability"""

    LINE_HEIGHT_LOOSE: Final[float] = 1.8
    """Loose line height for large text blocks"""


# Minimum sizes per context (WCAG 2.1 compliance)
MIN_FONT_SIZES: Final[Dict[str, int]] = {
    "body": 16,
    "caption": 12,
    "small": 12,
    "button": 14,
    "heading": 18,
    "title": 24,
    "tooltip": 12,
    "menu": 14,
    "dialog": 16,
    "hud": 14,
    "default": 14,
}

# Valid scale values for validation
VALID_FONT_SIZES: Final[Tuple[int, ...]] = (10, 12, 14, 16, 18, 20, 24, 32, 48)


def validate_font_size(size: int) -> bool:
    """
    Validate if a font size follows the design system.

    Args:
        size: Font size to validate

    Returns:
        True if size is in the valid typography scale
    """
    return size in VALID_FONT_SIZES


def get_nearest_font_size(size: int) -> int:
    """
    Get the nearest valid font size from the scale.

    Args:
        size: Input font size

    Returns:
        Nearest valid font size
    """
    if size <= 0:
        return FontSize.CAPTION
    if size <= 11:
        return FontSize.CAPTION_XS
    if size <= 13:
        return FontSize.CAPTION
    if size <= 15:
        return FontSize.BODY_SM
    if size <= 17:
        return FontSize.BODY
    if size <= 19:
        return FontSize.BODY_LG
    if size <= 22:
        return FontSize.H5
    if size <= 28:
        return FontSize.H4
    if size <= 40:
        return FontSize.H3
    return FontSize.H1


def get_line_height(font_size: int, multiplier: float = 1.3) -> int:
    """
    Calculate line height for a font size.

    Args:
        font_size: Font size in pixels
        multiplier: Line height multiplier (default 1.3)

    Returns:
        Line height in pixels
    """
    return int(round(font_size * multiplier))


def get_minimum_size(context: str) -> int:
    """
    Get minimum font size for a context.

    Args:
        context: Typography context (body, caption, button, etc.)

    Returns:
        Minimum font size in pixels
    """
    return MIN_FONT_SIZES.get(context.lower(), MIN_FONT_SIZES["default"])


__all__ = [
    "FontSize",
    "LineHeight",
    "Typography",
    "MIN_FONT_SIZES",
    "VALID_FONT_SIZES",
    "validate_font_size",
    "get_nearest_font_size",
    "get_line_height",
    "get_minimum_size",
]
'''
    output_path.write_text(content, encoding="utf-8")
    print(f"Generated typography constants module: {output_path}")


def generate_report(results: TypographyAuditResults, output_path: Path) -> None:
    """Generate a Markdown findings report."""
    report_lines = [
        "# VIS-008: Typography Scale Enforcement - Findings Report",
        "",
        f"**Generated**: {results.timestamp}",
        f"**Status**: {'PASS' if results.compliance_rate >= 90 else 'NEEDS WORK'}",
        "",
        "## Executive Summary",
        "",
        f"| Metric | Value |",
        f"| ------ | ----- |",
        f"| Files Scanned | {results.files_scanned} |",
        f"| Files with Issues | {len(results.files_with_issues)} |",
        f"| Total Font Usages | {results.total_font_usages} |",
        f"| Compliant Usages | {results.compliant_usages} |",
        f"| **Compliance Rate** | **{results.compliance_rate:.1f}%** |",
        "",
        "## Findings by Severity",
        "",
    ]

    by_severity = results._count_by_severity()
    for severity in Severity:
        count = by_severity[severity.name]
        if count > 0:
            report_lines.append(f"- **{severity.name}**: {count} findings")

    report_lines.extend(
        [
            "",
            "## Findings by Category",
            "",
        ]
    )

    by_category = results._count_by_category()
    for category in FindingCategory:
        count = by_category[category.name]
        if count > 0:
            report_lines.append(f"- **{category.name}**: {count} findings")

    report_lines.extend(
        [
            "",
            "## Design System v2.0 Typography Scale",
            "",
            "| Size | Name | Use Case |",
            "| ---- | ---- | -------- |",
            "| 10px | caption-xs | Fine print, legal text |",
            "| 12px | caption/small | Secondary information, captions |",
            "| 14px | body-sm | Compact body text, buttons |",
            "| 16px | body | Standard body text (WCAG minimum) |",
            "| 18px | body-lg | Enhanced readability |",
            "| 20px | h5 | Minor headings |",
            "| 24px | h4 | Section headings |",
            "| 32px | h3 | Major headings |",
            "| 48px | h1/h2 | Page titles, hero text |",
            "",
            "## Detailed Findings",
            "",
        ]
    )

    # Group findings by file
    findings_by_file: Dict[str, List[TypographyFinding]] = {}
    for finding in results.findings:
        if finding.file_path not in findings_by_file:
            findings_by_file[finding.file_path] = []
        findings_by_file[finding.file_path].append(finding)

    for file_path, findings in sorted(findings_by_file.items()):
        report_lines.append(f"### {file_path}")
        report_lines.append("")
        report_lines.append("| Line | Current | Recommended | Severity | Description |")
        report_lines.append("| ---- | ------- | ----------- | -------- | ----------- |")

        for f in sorted(findings, key=lambda x: x.line_number):
            report_lines.append(
                f"| {f.line_number} | {f.current_value}px | {f.recommended_value}px | "
                f"{f.severity.name} | {f.description} |"
            )
        report_lines.append("")

    report_lines.extend(
        [
            "## Recommendations",
            "",
            "1. **Create Typography Constants Module**: Centralize all font sizes in `ui/core/typography.py`",
            "2. **Update Components**: Replace hardcoded values with typography constants",
            "3. **Enforce Minimums**: Ensure all body text is at least 16px (WCAG 2.1)",
            "4. **Add CI Check**: Include typography audit in pre-commit hooks",
            "",
            "## WCAG 2.1 Compliance Notes",
            "",
            "- **1.4.4 Resize Text**: All text must be resizable up to 200% without loss",
            "- **1.4.12 Text Spacing**: Users must be able to adjust spacing without loss",
            "- **Minimum Body Size**: 16px is the recommended minimum for body text",
            "",
        ]
    )

    output_path.write_text("\n".join(report_lines), encoding="utf-8")
    print(f"Generated findings report: {output_path}")


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Audit UI components for typography compliance"
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )
    parser.add_argument(
        "--report", "-r", action="store_true", help="Generate findings report"
    )
    parser.add_argument("--json", "-j", action="store_true", help="Output JSON results")
    parser.add_argument(
        "--generate-constants",
        action="store_true",
        help="Generate typography constants module",
    )

    args = parser.parse_args()

    # Determine paths
    script_dir = Path(__file__).parent
    project_root = script_dir.parent.parent
    src_root = project_root / "src"
    ui_dir = src_root / "kaiju_guardians" / "ui"
    reports_dir = project_root / "docs" / "reports"
    core_dir = src_root / "kaiju_guardians" / "ui" / "core"

    # Generate constants module if requested
    if args.generate_constants:
        generate_constants_module(core_dir / "typography.py")
        return 0

    # Run audit
    print("=" * 60)
    print("VIS-008: Typography Scale Enforcement Audit")
    print("=" * 60)
    print()

    auditor = TypographyAuditor(src_root, verbose=args.verbose)
    results = auditor.audit_directory(ui_dir)

    # Print summary
    print()
    print("=" * 60)
    print("AUDIT SUMMARY")
    print("=" * 60)
    print(f"Files scanned:      {results.files_scanned}")
    print(f"Files with issues:  {len(results.files_with_issues)}")
    print(f"Total font usages:  {results.total_font_usages}")
    print(f"Compliant usages:   {results.compliant_usages}")
    print(f"Compliance rate:    {results.compliance_rate:.1f}%")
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
        report_path = reports_dir / "vis_008_typography_findings.md"
        generate_report(results, report_path)

    # Return exit code based on HIGH severity findings
    high_count = results._count_by_severity()["HIGH"]
    if high_count > 0:
        print(f"WARNING: {high_count} HIGH severity findings need attention!")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())

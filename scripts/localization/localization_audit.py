#!/usr/bin/env python3
"""Localization preparation audit script.

This script performs a comprehensive audit for localization readiness:
1. UI Text Extraction - Verifies all strings are externalized
2. Layout Flexibility Testing - Tests UI with expanded text
3. Font Support Verification - Checks font availability for target languages

Usage:
    python scripts/localization/localization_audit.py [--output-dir REPORTS_DIR]

Outputs:
    - reports/localization/localization_audit_YYYYMMDD_HHMMSS.json
    - reports/localization/localization_audit_YYYYMMDD_HHMMSS.md
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from kaiju_guardians.localization.font_manager import FontManager
from kaiju_guardians.localization.text_expander import (
    ExpansionResult,
    LayoutFlexibilityTester,
    TextExpander,
)

# Configuration
DEFAULT_SOURCE_DIRS = [
    PROJECT_ROOT / "src" / "kaiju_guardians" / "ui",
    PROJECT_ROOT / "src" / "kaiju_guardians" / "gameplay" / "tutorial",
    PROJECT_ROOT / "src" / "kaiju_guardians" / "characters" / "ui",
    PROJECT_ROOT / "src" / "kaiju_guardians" / "combat",
]

TARGET_LANGUAGES = ["en", "es", "fr", "de", "ja"]

# Patterns indicating hardcoded strings
HARDCODED_PATTERNS = [
    r'text\s*=\s*["\'](?!{)[^"\']+["\']',
    r'label\s*=\s*["\'](?!{)[^"\']+["\']',
    r'title\s*=\s*["\'](?!{)[^"\']+["\']',
    r'message\s*=\s*["\'](?!{)[^"\']+["\']',
    r'tooltip\s*=\s*["\'](?!{)[^"\']+["\']',
    r'\.set_text\s*\(\s*["\'][^"\']+["\']\s*\)',
]

# Strings to exclude from hardcoded detection
EXCLUDED_PATTERNS = [
    r"^[0-9.,:%]+$",  # Numbers
    r"^[A-Z_]+$",  # Constants like "IDLE", "ACTIVE"
    r"^#[0-9a-fA-F]{3,8}$",  # Color codes
    r"^[a-z_]+_[a-f0-9]{8}$",  # Localization keys
    r"^\s*$",  # Empty/whitespace
    r"^[<>=/\-+*&|!]+$",  # Operators
    r"^https?://",  # URLs
    r"^assets/",  # Asset paths
    r"\.py$|\.json$|\.png$",  # File extensions
]


@dataclass
class HardcodedString:
    """A detected hardcoded string in the codebase."""

    text: str
    file_path: str
    line_number: int
    context: str  # keyword:text, method:set_text, etc.
    severity: str = "MEDIUM"  # LOW, MEDIUM, HIGH
    suggested_key: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LayoutIssue:
    """A layout flexibility issue detected."""

    element: str
    original_text: str
    language: str
    expanded_text: str
    expansion_ratio: float
    issue_description: str
    severity: str
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class FontIssue:
    """A font support issue detected."""

    language: str
    missing_fonts: List[str]
    severity: str
    recommendation: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AuditResult:
    """Complete audit result."""

    timestamp: str
    audit_type: str
    summary: Dict[str, Any]
    hardcoded_strings: List[HardcodedString]
    layout_issues: List[LayoutIssue]
    font_issues: List[FontIssue]
    recommendations: List[Dict[str, Any]]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "audit_type": self.audit_type,
            "summary": self.summary,
            "hardcoded_strings": [s.to_dict() for s in self.hardcoded_strings],
            "layout_issues": [i.to_dict() for i in self.layout_issues],
            "font_issues": [i.to_dict() for i in self.font_issues],
            "recommendations": self.recommendations,
            "metadata": self.metadata,
        }


class LocalizationAuditor:
    """Performs comprehensive localization readiness audit."""

    def __init__(
        self,
        source_dirs: Optional[List[Path]] = None,
        target_languages: Optional[List[str]] = None,
    ) -> None:
        self._source_dirs = source_dirs or DEFAULT_SOURCE_DIRS
        self._target_languages = target_languages or TARGET_LANGUAGES
        self._hardcoded: List[HardcodedString] = []
        self._layout_issues: List[LayoutIssue] = []
        self._font_issues: List[FontIssue] = []
        self._localization_path = PROJECT_ROOT / "assets" / "data" / "localization"

    def run_full_audit(self) -> AuditResult:
        """Run complete localization audit."""
        print("=" * 60)
        print("LOCALIZATION PREPARATION AUDIT")
        print("=" * 60)

        # Phase 1: UI Text Extraction Verification
        print("\n[1/3] Scanning for hardcoded strings...")
        self._scan_hardcoded_strings()

        # Phase 2: Layout Flexibility Testing
        print("\n[2/3] Testing layout flexibility...")
        self._test_layout_flexibility()

        # Phase 3: Font Support Verification
        print("\n[3/3] Verifying font support...")
        self._verify_font_support()

        # Generate recommendations
        recommendations = self._generate_recommendations()

        # Build summary
        summary = self._build_summary()

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

        return AuditResult(
            timestamp=timestamp,
            audit_type="localization_preparation",
            summary=summary,
            hardcoded_strings=self._hardcoded,
            layout_issues=self._layout_issues,
            font_issues=self._font_issues,
            recommendations=recommendations,
            metadata={
                "source_directories": [str(d) for d in self._source_dirs],
                "target_languages": self._target_languages,
                "localization_path": str(self._localization_path),
            },
        )

    def _scan_hardcoded_strings(self) -> None:
        """Scan source files for potentially hardcoded UI strings."""
        # Load known localized keys
        known_keys = self._load_known_keys()

        files_scanned = 0
        strings_found = 0

        for source_dir in self._source_dirs:
            if not source_dir.exists():
                continue

            for py_file in source_dir.rglob("*.py"):
                files_scanned += 1
                findings = self._scan_file(py_file, known_keys)
                self._hardcoded.extend(findings)
                strings_found += len(findings)

        print(f"   Scanned {files_scanned} files")
        print(f"   Found {strings_found} potentially hardcoded strings")

    def _load_known_keys(self) -> Set[str]:
        """Load already-extracted localization keys."""
        keys = set()
        catalog_path = self._localization_path / "ui_catalog.json"

        if catalog_path.exists():
            try:
                with open(catalog_path, encoding="utf-8") as f:
                    catalog = json.load(f)
                for entry in catalog.get("entries", []):
                    keys.add(entry.get("text", ""))
            except (json.JSONDecodeError, OSError):
                pass

        return keys

    def _scan_file(
        self, file_path: Path, known_keys: Set[str]
    ) -> List[HardcodedString]:
        """Scan a single file for hardcoded strings."""
        findings = []

        try:
            content = file_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return findings

        lines = content.split("\n")

        for line_num, line in enumerate(lines, 1):
            # Skip comments
            stripped = line.strip()
            if stripped.startswith("#"):
                continue

            # Check patterns
            for pattern in HARDCODED_PATTERNS:
                matches = re.finditer(pattern, line)
                for match in matches:
                    # Extract the string value
                    text = self._extract_string_value(match.group())

                    if not text or self._should_exclude(text):
                        continue

                    # Skip if already known
                    if text in known_keys:
                        continue

                    # Determine context
                    context = self._determine_context(match.group())

                    # Determine severity based on text content
                    severity = self._assess_severity(text)

                    # Generate suggested key
                    suggested_key = self._generate_key(text)

                    findings.append(
                        HardcodedString(
                            text=text,
                            file_path=str(file_path.relative_to(PROJECT_ROOT)),
                            line_number=line_num,
                            context=context,
                            severity=severity,
                            suggested_key=suggested_key,
                        )
                    )

        return findings

    def _extract_string_value(self, match_text: str) -> Optional[str]:
        """Extract the actual string value from a match."""
        # Find quoted string
        for quote in ['"', "'"]:
            start = match_text.find(quote)
            if start >= 0:
                end = match_text.rfind(quote)
                if end > start:
                    return match_text[start + 1 : end]
        return None

    def _should_exclude(self, text: str) -> bool:
        """Check if a string should be excluded from analysis."""
        for pattern in EXCLUDED_PATTERNS:
            if re.match(pattern, text):
                return True

        # Short strings are often IDs or codes
        if len(text) <= 2:
            return True

        return False

    def _determine_context(self, match_text: str) -> str:
        """Determine the context type of the string usage."""
        if "text=" in match_text or "text =" in match_text:
            return "keyword:text"
        if "label=" in match_text:
            return "keyword:label"
        if "title=" in match_text:
            return "keyword:title"
        if "tooltip=" in match_text:
            return "keyword:tooltip"
        if ".set_text(" in match_text:
            return "method:set_text"
        return "unknown"

    def _assess_severity(self, text: str) -> str:
        """Assess severity of hardcoded string."""
        # User-visible UI text is HIGH priority
        if any(
            word in text.lower()
            for word in [
                "click",
                "press",
                "menu",
                "button",
                "save",
                "load",
                "settings",
                "options",
                "confirm",
                "cancel",
                "error",
            ]
        ):
            return "HIGH"

        # Longer descriptive text is MEDIUM
        if len(text) > 20:
            return "MEDIUM"

        # Short labels might be less critical
        return "LOW"

    def _generate_key(self, text: str) -> str:
        """Generate a localization key for text."""
        import hashlib

        slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40]
        digest = hashlib.sha1(text.encode("utf-8")).hexdigest()[:8]
        return f"{slug}_{digest}"

    def _test_layout_flexibility(self) -> None:
        """Test UI components for layout flexibility with expanded text."""
        # Load current UI strings from catalog
        catalog_path = self._localization_path / "ui_catalog.json"

        if not catalog_path.exists():
            print("   No UI catalog found, skipping layout tests")
            return

        with open(catalog_path, encoding="utf-8") as f:
            catalog = json.load(f)

        entries = catalog.get("entries", [])
        expander = TextExpander(seed=42)

        # Test expansion for each string
        issues_found = 0

        # Common UI element widths (approximate)
        element_widths = {
            "button": 150,
            "label": 200,
            "title": 300,
            "text": 400,
            "tooltip": 250,
            "message": 350,
        }

        for entry in entries:
            text = entry.get("text", "")
            contexts = entry.get("contexts", [])

            if not text or not contexts:
                continue

            # Determine element type from context
            context = contexts[0].get("usage", "text")
            element_type = context.split(":")[-1] if ":" in context else "text"
            max_width = element_widths.get(element_type, 300)

            # Test expansion for each target language
            for lang in self._target_languages:
                if lang == "en":
                    continue

                result = expander.expand(text, lang)

                # Check if expansion causes issues
                if result.expansion_ratio > 1.5:
                    severity = "HIGH" if result.expansion_ratio > 2.0 else "MEDIUM"

                    self._layout_issues.append(
                        LayoutIssue(
                            element=f"{entry.get('key', 'unknown')}",
                            original_text=text,
                            language=lang,
                            expanded_text=result.expanded_text[:100],
                            expansion_ratio=round(result.expansion_ratio, 2),
                            issue_description=(
                                f"Text expands by {result.percentage_increase:.0f}% "
                                f"for {lang.upper()}"
                            ),
                            severity=severity,
                            recommendation=(
                                "Use flexible layout or truncation"
                                if severity == "HIGH"
                                else "Verify layout handles expansion"
                            ),
                        )
                    )
                    issues_found += 1

        print(f"   Tested {len(entries)} strings")
        print(f"   Found {issues_found} potential layout issues")

    def _verify_font_support(self) -> None:
        """Verify font availability for target languages."""
        font_manager = FontManager()
        report = font_manager.get_font_coverage_report()

        missing = report.get("missing_fonts", {})

        for lang, fonts in missing.items():
            severity = "HIGH" if lang in ("ja", "ko", "zh") else "MEDIUM"

            self._font_issues.append(
                FontIssue(
                    language=lang,
                    missing_fonts=fonts,
                    severity=severity,
                    recommendation=f"Install: {', '.join(fonts[:3])}",
                )
            )

        print(f"   Verified font support for {len(self._target_languages)} languages")
        print(f"   Found {len(self._font_issues)} font coverage issues")

    def _generate_recommendations(self) -> List[Dict[str, Any]]:
        """Generate prioritized recommendations."""
        recommendations = []

        # Hardcoded string recommendations
        high_priority = [s for s in self._hardcoded if s.severity == "HIGH"]
        if high_priority:
            recommendations.append(
                {
                    "priority": "P0",
                    "category": "text_extraction",
                    "title": "Externalize high-priority hardcoded strings",
                    "description": (
                        f"Found {len(high_priority)} high-priority hardcoded strings "
                        f"that should be moved to localization files"
                    ),
                    "estimated_effort": f"{len(high_priority) * 10} minutes",
                    "action": "Run extract_ui_text.py and update source files",
                }
            )

        medium_priority = [s for s in self._hardcoded if s.severity == "MEDIUM"]
        if medium_priority:
            recommendations.append(
                {
                    "priority": "P1",
                    "category": "text_extraction",
                    "title": "Externalize medium-priority strings",
                    "description": (
                        f"Found {len(medium_priority)} additional strings "
                        f"to externalize"
                    ),
                    "estimated_effort": f"{len(medium_priority) * 5} minutes",
                    "action": "Review and externalize strings",
                }
            )

        # Layout recommendations
        high_layout = [i for i in self._layout_issues if i.severity == "HIGH"]
        if high_layout:
            recommendations.append(
                {
                    "priority": "P0",
                    "category": "layout_flexibility",
                    "title": "Fix layout overflow issues",
                    "description": (
                        f"Found {len(high_layout)} UI elements that may overflow "
                        f"with translated text"
                    ),
                    "estimated_effort": f"{len(high_layout) * 30} minutes",
                    "action": "Review UI layouts and add flexibility",
                }
            )

        # Font recommendations
        cjk_issues = [i for i in self._font_issues if i.language in ("ja", "ko", "zh")]
        if cjk_issues:
            recommendations.append(
                {
                    "priority": "P0",
                    "category": "font_support",
                    "title": "Install CJK fonts",
                    "description": "Missing fonts for East Asian language support",
                    "estimated_effort": "30 minutes",
                    "action": "Download and install Noto Sans CJK fonts",
                }
            )

        return sorted(recommendations, key=lambda x: x["priority"])

    def _build_summary(self) -> Dict[str, Any]:
        """Build audit summary."""
        return {
            "total_hardcoded_strings": len(self._hardcoded),
            "hardcoded_by_severity": {
                "high": len([s for s in self._hardcoded if s.severity == "HIGH"]),
                "medium": len([s for s in self._hardcoded if s.severity == "MEDIUM"]),
                "low": len([s for s in self._hardcoded if s.severity == "LOW"]),
            },
            "total_layout_issues": len(self._layout_issues),
            "layout_by_severity": {
                "high": len([i for i in self._layout_issues if i.severity == "HIGH"]),
                "medium": len(
                    [i for i in self._layout_issues if i.severity == "MEDIUM"]
                ),
            },
            "total_font_issues": len(self._font_issues),
            "languages_with_font_issues": [i.language for i in self._font_issues],
            "localization_readiness_score": self._calculate_readiness_score(),
        }

    def _calculate_readiness_score(self) -> float:
        """Calculate overall localization readiness score (0-100)."""
        score = 100.0

        # Deduct for hardcoded strings
        high_count = len([s for s in self._hardcoded if s.severity == "HIGH"])
        med_count = len([s for s in self._hardcoded if s.severity == "MEDIUM"])
        low_count = len([s for s in self._hardcoded if s.severity == "LOW"])

        score -= min(high_count * 3, 30)  # Max 30 point deduction
        score -= min(med_count * 1, 15)  # Max 15 point deduction
        score -= min(low_count * 0.5, 5)  # Max 5 point deduction

        # Deduct for layout issues
        high_layout = len([i for i in self._layout_issues if i.severity == "HIGH"])
        score -= min(high_layout * 2, 20)

        # Deduct for font issues
        score -= min(len(self._font_issues) * 5, 15)

        return max(0, round(score, 1))


def generate_markdown_report(result: AuditResult) -> str:
    """Generate Markdown report from audit result."""
    lines = []

    lines.append("# Localization Preparation Audit Report")
    lines.append("")
    lines.append(f"**Generated**: {result.timestamp}")
    lines.append(
        f"**Readiness Score**: {result.summary['localization_readiness_score']}%"
    )
    lines.append("")

    # Executive Summary
    lines.append("## Executive Summary")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|--------|-------|")
    lines.append(f"| Hardcoded Strings | {result.summary['total_hardcoded_strings']} |")
    lines.append(f"| Layout Issues | {result.summary['total_layout_issues']} |")
    lines.append(f"| Font Issues | {result.summary['total_font_issues']} |")
    lines.append(
        f"| Readiness Score | {result.summary['localization_readiness_score']}% |"
    )
    lines.append("")

    # Recommendations
    lines.append("## Prioritized Recommendations")
    lines.append("")

    for rec in result.recommendations:
        lines.append(f"### [{rec['priority']}] {rec['title']}")
        lines.append("")
        lines.append(f"**Category**: {rec['category']}")
        lines.append(f"**Effort**: {rec['estimated_effort']}")
        lines.append("")
        lines.append(rec["description"])
        lines.append("")
        lines.append(f"**Action**: {rec['action']}")
        lines.append("")

    # Hardcoded Strings Detail
    if result.hardcoded_strings:
        lines.append("## Hardcoded Strings")
        lines.append("")

        by_severity = {"HIGH": [], "MEDIUM": [], "LOW": []}
        for s in result.hardcoded_strings:
            by_severity[s.severity].append(s)

        for severity in ["HIGH", "MEDIUM", "LOW"]:
            strings = by_severity[severity]
            if strings:
                lines.append(f"### {severity} Priority ({len(strings)})")
                lines.append("")
                lines.append("| Text | File | Line | Context |")
                lines.append("|------|------|------|---------|")
                for s in strings[:20]:  # Limit to 20 per severity
                    text_preview = s.text[:40] + "..." if len(s.text) > 40 else s.text
                    lines.append(
                        f"| `{text_preview}` | {s.file_path} | {s.line_number} | {s.context} |"
                    )
                if len(strings) > 20:
                    lines.append(f"| ... and {len(strings) - 20} more | | | |")
                lines.append("")

    # Layout Issues Detail
    if result.layout_issues:
        lines.append("## Layout Flexibility Issues")
        lines.append("")
        lines.append("| Element | Language | Expansion | Severity | Recommendation |")
        lines.append("|---------|----------|-----------|----------|----------------|")
        for issue in result.layout_issues[:30]:
            lines.append(
                f"| {issue.element[:30]} | {issue.language.upper()} | "
                f"{issue.expansion_ratio}x | {issue.severity} | {issue.recommendation} |"
            )
        lines.append("")

    # Font Issues Detail
    if result.font_issues:
        lines.append("## Font Support Issues")
        lines.append("")
        for issue in result.font_issues:
            lines.append(f"### {issue.language.upper()}")
            lines.append("")
            lines.append(f"**Missing Fonts**: {', '.join(issue.missing_fonts)}")
            lines.append(f"**Severity**: {issue.severity}")
            lines.append(f"**Recommendation**: {issue.recommendation}")
            lines.append("")

    # Metadata
    lines.append("## Audit Metadata")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(result.metadata, indent=2))
    lines.append("```")

    return "\n".join(lines)


def main() -> None:
    """Run the localization audit."""
    parser = argparse.ArgumentParser(description="Run localization preparation audit")
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "reports" / "localization"),
        help="Output directory for reports",
    )
    parser.add_argument(
        "--json-only",
        action="store_true",
        help="Only output JSON report",
    )
    args = parser.parse_args()

    # Run audit
    auditor = LocalizationAuditor()
    result = auditor.run_full_audit()

    # Create output directory
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Generate timestamp for filenames
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Write JSON report
    json_path = output_dir / f"localization_audit_{timestamp}.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result.to_dict(), f, indent=2, ensure_ascii=False)
    print(f"\nJSON report: {json_path}")

    # Write Markdown report
    if not args.json_only:
        md_path = output_dir / f"localization_audit_{timestamp}.md"
        md_content = generate_markdown_report(result)
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(md_content)
        print(f"Markdown report: {md_path}")

    # Print summary
    print("\n" + "=" * 60)
    print("AUDIT COMPLETE")
    print("=" * 60)
    print(f"Readiness Score: {result.summary['localization_readiness_score']}%")
    print(f"Hardcoded Strings: {result.summary['total_hardcoded_strings']}")
    print(f"Layout Issues: {result.summary['total_layout_issues']}")
    print(f"Font Issues: {result.summary['total_font_issues']}")
    print(f"Recommendations: {len(result.recommendations)}")


if __name__ == "__main__":
    main()

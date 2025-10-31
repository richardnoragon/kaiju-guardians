#!/usr/bin/env python3
"""
Warning triage automation for QA remediation.

Aggregates lint and runtime warnings from automation outputs and emits
a triage summary for auditors.

Usage:
    python scripts/qa/triage_warnings.py \
        --test-output reports/qa/2025-10-09/final/test_results.xml \
        --lint-output reports/qa/2025-10-09/final/lint_output.txt \
        --output reports/qa/2025-10-09/final/warnings.json
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List
from xml.etree import ElementTree as ET


class WarningTriageProcessor:
    """Processes and triages warnings from multiple sources."""

    def __init__(self):
        """Initialize warning processor."""
        self.warnings: List[Dict] = []
        self.categories: Dict[str, int] = {}
        self.severity_counts: Dict[str, int] = {}

    def process_pytest_warnings(self, xml_path: Path):
        """
        Extract warnings from pytest XML output.

        Args:
            xml_path: Path to pytest XML results file
        """
        if not xml_path.exists():
            print(f"Warning: Test output not found: {xml_path}", file=sys.stderr)
            return

        try:
            tree = ET.parse(xml_path)
            root = tree.getroot()

            # Look for warnings in testsuites
            for testsuite in root.findall(".//testsuite"):
                for warning in testsuite.findall(".//warning"):
                    self._add_warning(
                        source="pytest",
                        category="test_warning",
                        severity="medium",
                        message=warning.get("message", "Unknown warning"),
                        location=warning.get("file", "unknown"),
                    )

            # Look for deprecated features
            for testcase in root.findall(".//testcase"):
                for warning in testcase.findall(".//warning"):
                    message = warning.text or ""
                    if "DeprecationWarning" in message:
                        category = "deprecation"
                    elif "PendingDeprecationWarning" in message:
                        category = "pending_deprecation"
                    elif "asyncio" in message.lower():
                        category = "asyncio_fixture"
                    else:
                        category = "test_warning"

                    self._add_warning(
                        source="pytest",
                        category=category,
                        severity="low" if "Pending" in message else "medium",
                        message=self._truncate_message(message),
                        location=f"{testcase.get('classname', 'unknown')}::{testcase.get('name', 'unknown')}",
                    )

            print(f"Processed pytest warnings from {xml_path}")

        except ET.ParseError as e:
            print(
                f"Error parsing pytest XML {xml_path}: {e}",
                file=sys.stderr,
            )
        except Exception as e:
            print(
                f"Error processing pytest warnings: {e}",
                file=sys.stderr,
            )

    def process_lint_warnings(self, lint_path: Path):
        """
        Extract warnings from pylint output.

        Args:
            lint_path: Path to pylint output file
        """
        if not lint_path.exists():
            print(f"Warning: Lint output not found: {lint_path}", file=sys.stderr)
            return

        try:
            content = lint_path.read_text(encoding="utf-8")

            # Parse pylint messages
            # Format: file:line:column: code: message
            pattern = r"([^:]+):(\d+):(\d+):\s+([A-Z]\d+):\s+(.+)"

            for match in re.finditer(pattern, content):
                file_path, line, column, code, message = match.groups()

                # Determine severity from code prefix
                severity = self._pylint_severity(code)
                category = self._pylint_category(code)

                self._add_warning(
                    source="pylint",
                    category=category,
                    severity=severity,
                    message=message.strip(),
                    location=f"{file_path}:{line}:{column}",
                    code=code,
                )

            print(f"Processed pylint warnings from {lint_path}")

        except Exception as e:
            print(
                f"Error processing lint warnings: {e}",
                file=sys.stderr,
            )

    def _add_warning(
        self,
        source: str,
        category: str,
        severity: str,
        message: str,
        location: str,
        code: str = None,
    ):
        """
        Add a warning to the collection.

        Args:
            source: Warning source (pytest, pylint, runtime)
            category: Warning category
            severity: Severity level (low, medium, high)
            message: Warning message
            location: File/test location
            code: Warning code (optional)
        """
        warning = {
            "source": source,
            "category": category,
            "severity": severity,
            "message": message,
            "location": location,
            "timestamp": datetime.now().isoformat(),
        }

        if code:
            warning["code"] = code

        self.warnings.append(warning)

        # Update counts
        self.categories[category] = self.categories.get(category, 0) + 1
        self.severity_counts[severity] = self.severity_counts.get(severity, 0) + 1

    def _truncate_message(self, message: str, max_length: int = 200) -> str:
        """Truncate long warning messages."""
        if len(message) <= max_length:
            return message
        return message[:max_length] + "..."

    def _pylint_severity(self, code: str) -> str:
        """Map pylint code to severity."""
        if code.startswith("E"):
            return "high"
        elif code.startswith("W"):
            return "medium"
        elif code.startswith("R"):
            return "medium"
        elif code.startswith("C"):
            return "low"
        return "low"

    def _pylint_category(self, code: str) -> str:
        """Map pylint code to category."""
        code_map = {
            "C": "convention",
            "R": "refactor",
            "W": "warning",
            "E": "error",
            "F": "fatal",
        }
        return code_map.get(code[0], "other")

    def generate_summary(self) -> Dict:
        """
        Generate triage summary.

        Returns:
            Summary dictionary
        """
        total_warnings = len(self.warnings)

        summary = {
            "triage_date": datetime.now().isoformat(),
            "total_warnings": total_warnings,
            "by_category": self.categories,
            "by_severity": self.severity_counts,
            "warnings": self.warnings,
            "triage_status": self._determine_status(total_warnings),
            "recommendations": self._generate_recommendations(),
        }

        return summary

    def _determine_status(self, total: int) -> str:
        """Determine overall triage status."""
        if total == 0:
            return "PASS"
        elif total <= 5:
            return "ACCEPTABLE"
        else:
            return "REQUIRES_REVIEW"

    def _generate_recommendations(self) -> List[str]:
        """Generate triage recommendations."""
        recommendations = []
        total = len(self.warnings)

        if total == 0:
            recommendations.append("No warnings detected - excellent!")
        elif total <= 5:
            recommendations.append(
                f"Warning count ({total}) within acceptable threshold (≤5)"
            )
        else:
            recommendations.append(
                f"Warning count ({total}) exceeds threshold - triage required"
            )
            recommendations.append("Link tickets for deferred warnings")
            recommendations.append("Update remediation checklist with approvals")

        # Category-specific recommendations
        if self.categories.get("deprecation", 0) > 0:
            recommendations.append(
                "Address deprecation warnings to avoid future breakage"
            )

        if self.categories.get("asyncio_fixture", 0) > 0:
            recommendations.append("Migrate asyncio fixtures to pytest_asyncio.fixture")

        if self.severity_counts.get("high", 0) > 0:
            recommendations.append(
                "High-severity warnings should be addressed immediately"
            )

        return recommendations

    def save_summary(self, output_path: Path):
        """
        Save triage summary to JSON file.

        Args:
            output_path: Path to output JSON file
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)

        summary = self.generate_summary()

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)

        print(f"\n{'=' * 60}")
        print("Warning Triage Summary")
        print(f"{'=' * 60}")
        print(f"Total Warnings: {summary['total_warnings']}")
        print(f"Status: {summary['triage_status']}")
        print(f"\nBy Category:")
        for category, count in sorted(summary["by_category"].items()):
            print(f"  {category}: {count}")
        print(f"\nBy Severity:")
        for severity, count in sorted(summary["by_severity"].items()):
            print(f"  {severity}: {count}")
        print(f"\nRecommendations:")
        for rec in summary["recommendations"]:
            print(f"  - {rec}")
        print(f"\nOutput: {output_path}")
        print(f"{'=' * 60}\n")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Triage warnings from automation outputs"
    )
    parser.add_argument(
        "--test-output",
        type=Path,
        help="Path to pytest XML results file",
    )
    parser.add_argument(
        "--lint-output",
        type=Path,
        help="Path to pylint output text file",
    )
    parser.add_argument(
        "--output",
        type=Path,
        required=True,
        help="Path to output warnings JSON file",
    )

    return parser.parse_args()


def main() -> int:
    """Main entry point for warning triage."""
    args = parse_args()

    if not args.test_output and not args.lint_output:
        print(
            "Error: At least one of --test-output or --lint-output required",
            file=sys.stderr,
        )
        return 1

    try:
        processor = WarningTriageProcessor()

        # Process test warnings
        if args.test_output:
            processor.process_pytest_warnings(args.test_output)

        # Process lint warnings
        if args.lint_output:
            processor.process_lint_warnings(args.lint_output)

        # Save summary
        processor.save_summary(args.output)

        # Determine exit code based on status
        summary = processor.generate_summary()
        if summary["triage_status"] == "REQUIRES_REVIEW":
            print(
                "\n⚠ Warning count exceeds threshold - manual review required",
                file=sys.stderr,
            )
            return 1
        else:
            print("\n✓ Warning triage complete")
            return 0

    except Exception as e:
        print(f"\n✗ Error during warning triage: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

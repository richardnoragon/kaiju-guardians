#!/usr/bin/env python3
"""
QA verification CLI for Step 4 remediation sign-off.

Generates QA remediation reports capturing automation artifacts, warning
triage results, and ticket references for governance approval.

Usage:
    python scripts/qa/generate_remediation_report.py \\
        --cycle-date 2025-10-09 \\
        --artifacts-dir reports/qa/2025-10-09/final \\
        --warnings 3 \\
        --tickets KG-123,KG-456 \\
        --output reports/qa/2025-10-09/verification.json
"""

import argparse
import sys
from datetime import date
from pathlib import Path

# Ensure we can import from src
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from kaiju_guardians.qa.remediation_report import (
    QARemediationReportBuilder,
)


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate QA remediation report for Step 4 verification"
    )
    parser.add_argument(
        "--cycle-date",
        required=True,
        help="Verification cycle date (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--artifacts-dir",
        required=True,
        help="Directory containing automation artifacts",
    )
    parser.add_argument(
        "--warnings",
        type=int,
        default=0,
        help="Count of outstanding warnings after triage",
    )
    parser.add_argument(
        "--tickets",
        default="",
        help="Comma-separated ticket IDs for deferred items",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output path for verification report JSON",
    )
    parser.add_argument(
        "--clusters",
        default="cluster_1_di,cluster_2_multiplayer,"
        "cluster_3_events,cluster_4_zones",
        help="Comma-separated cluster IDs (default: all four clusters)",
    )

    return parser.parse_args()


def main() -> int:
    """Main entry point for QA verification report generation."""
    args = parse_args()

    try:
        # Parse cycle date
        cycle_date = date.fromisoformat(args.cycle_date)
        print(f"Cycle Date: {cycle_date.isoformat()}")

        # Parse clusters
        clusters = [c.strip() for c in args.clusters.split(",") if c.strip()]
        print(f"Clusters: {', '.join(clusters)}")

        # Parse artifacts directory
        artifacts_dir = Path(args.artifacts_dir)
        if not artifacts_dir.exists():
            print(
                f"Error: Artifacts directory not found: {artifacts_dir}",
                file=sys.stderr,
            )
            return 1

        print(f"Artifacts Directory: {artifacts_dir}")

        # Parse tickets
        tickets = (
            [t.strip() for t in args.tickets.split(",") if t.strip()]
            if args.tickets
            else []
        )

        if tickets:
            print(f"Follow-up Tickets: {', '.join(tickets)}")

        # Validate warnings vs tickets
        if args.warnings > 5 and not tickets:
            print(
                f"\nError: Outstanding warnings ({args.warnings}) > 5 "
                f"requires linked tickets",
                file=sys.stderr,
            )
            return 1

        print(f"Outstanding Warnings: {args.warnings}")

        # Build report
        print("\nBuilding remediation report...")

        builder = QARemediationReportBuilder()
        builder.set_cycle_date(cycle_date)
        builder.add_clusters(clusters)
        builder.set_outstanding_warnings(args.warnings)

        if tickets:
            builder.add_tickets(tickets)

        # Scan artifacts directory
        print(f"Scanning artifacts in {artifacts_dir}...")
        builder.scan_artifacts_directory(artifacts_dir)

        print(f"Found {len(builder.automation_artifacts)} automation artifacts")

        # Save report
        output_path = Path(args.output)
        print(f"\nSaving report to {output_path}...")

        saved_path = builder.save(output_path)

        print(f"\n{'=' * 60}")
        print("QA Remediation Report Generated")
        print(f"{'=' * 60}")
        print(f"Report Path: {saved_path}")
        print(f"Report ID: {builder.report_id}")
        print(f"Clusters Closed: {len(clusters)}")
        print(f"Artifacts: {len(builder.automation_artifacts)}")
        print(f"Warnings: {args.warnings}")
        print(f"Tickets: {len(tickets)}")
        print(f"{'=' * 60}\n")

        # Validation summary
        if args.warnings <= 5:
            print("✓ Warning count within acceptance threshold (≤5)")
        else:
            print(
                f"⚠ Warning count ({args.warnings}) above threshold "
                f"- tickets required"
            )

        if len(clusters) == 4:
            print("✓ All four roadmap clusters included")
        else:
            print(f"⚠ Missing clusters (expected 4, got {len(clusters)})")

        if builder.automation_artifacts:
            print(
                f"✓ Automation artifacts captured "
                f"({len(builder.automation_artifacts)} files)"
            )
        else:
            print("⚠ No automation artifacts found")

        print(f"\n✓ QA remediation report ready for verification")
        return 0

    except ValueError as e:
        print(f"\n✗ Validation error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n✗ Error generating report: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())

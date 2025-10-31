"""
QA remediation report builder for Step 4 verification.

Captures clusters, artifacts, outstanding warnings, and tickets for final
QA sign-off and governance approval.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional
from uuid import UUID, uuid4


@dataclass
class QARemediationReport:
    """
    QA remediation report for final Step 4 verification.

    Aggregates diagnostics from remediation streams for governance sign-off.

    Attributes:
        report_id: Unique identifier per remediation cycle (UUIDv4)
        cycle_date: Date of QA verification completion
        clusters_closed: Cluster identifiers resolved (e.g., 'cluster_1_di')
        automation_artifacts: Paths to task outputs
        outstanding_warnings: Count of remaining warnings after triage
        tickets: Linked follow-up ticket IDs for deferred items
    """

    report_id: UUID
    cycle_date: date
    clusters_closed: List[str]
    automation_artifacts: List[str]
    outstanding_warnings: int
    tickets: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        """Validate report data after initialization."""
        # Convert string UUID to UUID object if needed
        if isinstance(self.report_id, str):
            self.report_id = UUID(self.report_id)

        # Convert date string to date object if needed
        if isinstance(self.cycle_date, str):
            self.cycle_date = date.fromisoformat(self.cycle_date)

        # Validate clusters_closed includes all four roadmap clusters
        required_clusters = {
            "cluster_1_di",
            "cluster_2_multiplayer",
            "cluster_3_events",
            "cluster_4_zones",
        }

        provided_clusters = set(self.clusters_closed)
        missing = required_clusters - provided_clusters

        if missing:
            raise ValueError(
                f"Missing required clusters: {missing}. "
                f"All four roadmap clusters must be included."
            )

        # Validate outstanding warnings requirement
        if self.outstanding_warnings > 5:
            if not self.tickets:
                raise ValueError(
                    f"Outstanding warnings ({self.outstanding_warnings}) > 5 "
                    f"requires linked tickets"
                )

        # Validate artifact paths exist
        for artifact_path in self.automation_artifacts:
            path = Path(artifact_path)
            if not path.exists():
                raise FileNotFoundError(
                    f"Automation artifact not found: {artifact_path}"
                )

    def to_dict(self) -> Dict:
        """Convert report to dictionary for serialization."""
        return {
            "report_id": str(self.report_id),
            "cycle_date": self.cycle_date.isoformat(),
            "clusters_closed": self.clusters_closed,
            "automation_artifacts": self.automation_artifacts,
            "outstanding_warnings": self.outstanding_warnings,
            "tickets": self.tickets,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "QARemediationReport":
        """Create report from dictionary."""
        return cls(
            report_id=UUID(data["report_id"]),
            cycle_date=date.fromisoformat(data["cycle_date"]),
            clusters_closed=data["clusters_closed"],
            automation_artifacts=data["automation_artifacts"],
            outstanding_warnings=data["outstanding_warnings"],
            tickets=data.get("tickets", []),
        )


class QARemediationReportBuilder:
    """
    Builder for QA remediation reports.

    Provides fluent interface for constructing reports with validation.
    """

    def __init__(self):
        """Initialize builder with defaults."""
        self.report_id = uuid4()
        self.cycle_date = date.today()
        self.clusters_closed: List[str] = []
        self.automation_artifacts: List[str] = []
        self.outstanding_warnings = 0
        self.tickets: List[str] = []

    def set_cycle_date(self, cycle_date: date) -> "QARemediationReportBuilder":
        """Set verification cycle date."""
        self.cycle_date = cycle_date
        return self

    def add_cluster(self, cluster_id: str) -> "QARemediationReportBuilder":
        """Add a closed cluster."""
        if cluster_id not in self.clusters_closed:
            self.clusters_closed.append(cluster_id)
        return self

    def add_clusters(self, cluster_ids: List[str]) -> "QARemediationReportBuilder":
        """Add multiple closed clusters."""
        for cluster_id in cluster_ids:
            self.add_cluster(cluster_id)
        return self

    def add_artifact(self, artifact_path: str) -> "QARemediationReportBuilder":
        """Add an automation artifact path."""
        if artifact_path not in self.automation_artifacts:
            self.automation_artifacts.append(artifact_path)
        return self

    def add_artifacts(self, artifact_paths: List[str]) -> "QARemediationReportBuilder":
        """Add multiple automation artifact paths."""
        for artifact_path in artifact_paths:
            self.add_artifact(artifact_path)
        return self

    def set_outstanding_warnings(self, count: int) -> "QARemediationReportBuilder":
        """Set count of outstanding warnings."""
        self.outstanding_warnings = count
        return self

    def add_ticket(self, ticket_id: str) -> "QARemediationReportBuilder":
        """Add a follow-up ticket."""
        if ticket_id not in self.tickets:
            self.tickets.append(ticket_id)
        return self

    def add_tickets(self, ticket_ids: List[str]) -> "QARemediationReportBuilder":
        """Add multiple follow-up tickets."""
        for ticket_id in ticket_ids:
            self.add_ticket(ticket_id)
        return self

    def scan_artifacts_directory(self, directory: Path) -> "QARemediationReportBuilder":
        """
        Scan a directory for automation artifacts.

        Args:
            directory: Path to scan for artifacts

        Returns:
            Self for chaining
        """
        if not directory.exists():
            raise FileNotFoundError(f"Artifacts directory not found: {directory}")

        # Look for common artifact patterns
        patterns = [
            "test_results*.json",
            "test_results*.xml",
            "lint_results*.txt",
            "validation_results*.json",
            "*.log",
        ]

        for pattern in patterns:
            for artifact in directory.glob(pattern):
                self.add_artifact(str(artifact))

        return self

    def build(self) -> QARemediationReport:
        """
        Build and validate the report.

        Returns:
            QARemediationReport instance

        Raises:
            ValueError: If report validation fails
        """
        return QARemediationReport(
            report_id=self.report_id,
            cycle_date=self.cycle_date,
            clusters_closed=self.clusters_closed,
            automation_artifacts=self.automation_artifacts,
            outstanding_warnings=self.outstanding_warnings,
            tickets=self.tickets,
        )

    def save(self, output_path: Path) -> Path:
        """
        Build and save the report to JSON.

        Args:
            output_path: Path to save report

        Returns:
            Path to saved report
        """
        report = self.build()

        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Save report
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report.to_dict(), f, indent=2)

        return output_path


def load_report(path: Path) -> QARemediationReport:
    """
    Load remediation report from JSON file.

    Args:
        path: Path to report file

    Returns:
        QARemediationReport instance

    Raises:
        FileNotFoundError: If report file doesn't exist
        ValueError: If report format is invalid
    """
    if not path.exists():
        raise FileNotFoundError(f"Report file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return QARemediationReport.from_dict(data)

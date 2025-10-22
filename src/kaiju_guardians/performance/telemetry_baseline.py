"""
Telemetry baseline management for zone performance validation.

This module provides dataclasses and utilities for managing performance
telemetry baselines, linking metrics to artifact sources, and validating
against tolerance windows.
"""

import json
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Dict, Optional


@dataclass
class TelemetryBaseline:
    """
    Telemetry baseline record for zone performance metrics.

    Captures aggregated performance metrics from multiple telemetry runs,
    linking them to source artifacts for traceability and QA validation.

    Attributes:
        zone_id: Zone identifier (kebab-case, e.g., 'temple_of_titans')
        capture_date: Date telemetry was captured
        runs: Number of telemetry runs recorded (must equal 30)
        metrics: Aggregated metrics with P50/P90/P99 percentiles
        source_report: Relative path to artifact in reports/performance/zones/
    """

    zone_id: str
    capture_date: date
    runs: int
    metrics: Dict[str, Dict[str, float]]
    source_report: str

    def __post_init__(self):
        """Validate baseline data after initialization."""
        # Convert date string to date object if needed
        if isinstance(self.capture_date, str):
            self.capture_date = date.fromisoformat(self.capture_date)

        # Validate zone_id format (kebab-case)
        if not self.zone_id.replace("_", "").replace("-", "").isalnum():
            raise ValueError(f"zone_id must be kebab-case alphanumeric: {self.zone_id}")

        # Validate runs count
        if self.runs != 30:
            raise ValueError(f"runs must equal 30 (got {self.runs})")

        # Validate metrics structure
        self._validate_metrics()

    def _validate_metrics(self):
        """Validate metrics structure and required percentiles."""
        if not self.metrics:
            raise ValueError("metrics cannot be empty")

        required_percentiles = {"p50", "p90", "p99"}

        for metric_name, percentiles in self.metrics.items():
            if not isinstance(percentiles, dict):
                raise ValueError(
                    f"Metric '{metric_name}' must be a dict of percentiles"
                )

            missing = required_percentiles - set(percentiles.keys())
            if missing:
                raise ValueError(
                    f"Metric '{metric_name}' missing percentiles: {missing}"
                )

            # Validate all percentile values are numeric
            for p, value in percentiles.items():
                if not isinstance(value, (int, float)):
                    raise ValueError(
                        f"Metric '{metric_name}' percentile '{p}' must be "
                        f"numeric (got {type(value).__name__})"
                    )

    def is_fresh(self, max_age_days: int = 30) -> bool:
        """
        Check if telemetry is fresh enough for QA sign-off.

        Args:
            max_age_days: Maximum allowed age in days (default: 30)

        Returns:
            True if capture_date is within max_age_days of today
        """
        age = date.today() - self.capture_date
        return age.days <= max_age_days

    def get_metric_value(
        self, metric_name: str, percentile: str = "p90"
    ) -> Optional[float]:
        """
        Get a specific metric percentile value.

        Args:
            metric_name: Name of the metric (e.g., 'zone_load_time')
            percentile: Percentile to retrieve ('p50', 'p90', or 'p99')

        Returns:
            Metric value or None if not found
        """
        if metric_name not in self.metrics:
            return None

        return self.metrics[metric_name].get(percentile)

    def to_dict(self) -> Dict:
        """Convert baseline to dictionary for serialization."""
        return {
            "zone_id": self.zone_id,
            "capture_date": self.capture_date.isoformat(),
            "runs": self.runs,
            "metrics": self.metrics,
            "source_report": self.source_report,
        }

    @classmethod
    def from_dict(cls, data: Dict) -> "TelemetryBaseline":
        """
        Create baseline from dictionary.

        Args:
            data: Dictionary with baseline fields

        Returns:
            TelemetryBaseline instance
        """
        return cls(
            zone_id=data["zone_id"],
            capture_date=date.fromisoformat(data["capture_date"]),
            runs=data["runs"],
            metrics=data["metrics"],
            source_report=data["source_report"],
        )

    @classmethod
    def from_file(cls, path: Path) -> "TelemetryBaseline":
        """
        Load baseline from JSON artifact.

        Args:
            path: Path to telemetry artifact

        Returns:
            TelemetryBaseline instance

        Raises:
            FileNotFoundError: If artifact does not exist
            ValueError: If artifact format is invalid
        """
        if not path.exists():
            raise FileNotFoundError(f"Telemetry artifact not found: {path}")

        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)

        return cls.from_dict(data)


class TelemetryValidator:
    """
    Validates telemetry metrics against baseline with tolerance windows.

    Supports ±5% tolerance for performance assertions in integration and
    performance test suites.
    """

    def __init__(self, baseline: TelemetryBaseline, tolerance: float = 0.05):
        """
        Initialize validator.

        Args:
            baseline: Telemetry baseline to validate against
            tolerance: Tolerance as decimal (default: 0.05 for ±5%)
        """
        self.baseline = baseline
        self.tolerance = tolerance

    def validate_metric(
        self,
        metric_name: str,
        observed_value: float,
        percentile: str = "p90",
    ) -> tuple[bool, str]:
        """
        Validate an observed metric value against baseline.

        Args:
            metric_name: Name of the metric
            observed_value: Observed value to validate
            percentile: Baseline percentile to compare against

        Returns:
            Tuple of (is_valid, message)
        """
        baseline_value = self.baseline.get_metric_value(metric_name, percentile)

        if baseline_value is None:
            return (
                False,
                f"Metric '{metric_name}' not found in baseline",
            )

        # Calculate tolerance window
        lower_bound = baseline_value * (1 - self.tolerance)
        upper_bound = baseline_value * (1 + self.tolerance)

        # Check if observed value is within tolerance
        if lower_bound <= observed_value <= upper_bound:
            return (
                True,
                f"{metric_name} within ±{self.tolerance*100}% "
                f"({observed_value:.3f} vs baseline {baseline_value:.3f})",
            )
        else:
            deviation = (observed_value - baseline_value) / baseline_value * 100
            return (
                False,
                f"{metric_name} outside tolerance: {observed_value:.3f} vs "
                f"baseline {baseline_value:.3f} ({deviation:+.1f}% deviation)",
            )

    def validate_all_metrics(
        self, observed_metrics: Dict[str, float], percentile: str = "p90"
    ) -> tuple[bool, list[str]]:
        """
        Validate all observed metrics against baseline.

        Args:
            observed_metrics: Dictionary of metric_name -> observed_value
            percentile: Baseline percentile to compare against

        Returns:
            Tuple of (all_valid, messages)
        """
        all_valid = True
        messages = []

        for metric_name, observed_value in observed_metrics.items():
            is_valid, message = self.validate_metric(
                metric_name, observed_value, percentile
            )

            messages.append(message)

            if not is_valid:
                all_valid = False

        return all_valid, messages

    def assert_metric_within_tolerance(
        self,
        metric_name: str,
        observed_value: float,
        percentile: str = "p90",
    ):
        """
        Assert that metric is within tolerance (for use in tests).

        Args:
            metric_name: Name of the metric
            observed_value: Observed value to validate
            percentile: Baseline percentile to compare against

        Raises:
            AssertionError: If metric is outside tolerance
        """
        is_valid, message = self.validate_metric(
            metric_name, observed_value, percentile
        )

        assert is_valid, message

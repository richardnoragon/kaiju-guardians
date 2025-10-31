"""
Zone performance baseline integration tests.

Validates zone performance against telemetry baselines with ±5% tolerance.
"""

import asyncio
import time
from pathlib import Path

import pygame
import pytest

from kaiju_guardians.core.camera import Camera
from kaiju_guardians.gameplay.zones import TempleOfTitans
from kaiju_guardians.performance.telemetry_baseline import (
    TelemetryBaseline,
    TelemetryValidator,
)


@pytest.fixture
def pygame_screen():
    """Create pygame screen for tests."""
    pygame.init()
    screen = pygame.display.set_mode((800, 600))
    yield screen
    pygame.quit()


@pytest.fixture
def temple_baseline():
    """
    Load Temple of Titans telemetry baseline.

    This fixture looks for the most recent telemetry artifact in the
    reports/performance/zones/ directory.
    """
    # Look for baseline artifact
    baseline_dir = Path(__file__).parents[4] / "reports" / "performance" / "zones"

    # Find most recent telemetry file for temple_of_titans
    artifacts = sorted(
        baseline_dir.glob("**/telemetry_temple_of_titans_*.json"),
        reverse=True,
    )

    if not artifacts:
        pytest.skip("No telemetry baseline found for temple_of_titans")

    baseline_path = artifacts[0]
    baseline = TelemetryBaseline.from_file(baseline_path)

    # Verify baseline is fresh (within 30 days)
    if not baseline.is_fresh(max_age_days=30):
        pytest.skip(f"Telemetry baseline is stale (captured {baseline.capture_date})")

    return baseline


class TestZonePerformanceBaseline:
    """Integration tests validating zones against telemetry baselines."""

    @pytest.mark.asyncio
    async def test_temple_zone_load_within_baseline(
        self, pygame_screen, temple_baseline
    ):
        """
        Test Temple of Titans load time against baseline.

        Validates load time is within ±5% of P90 baseline.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()

        # Measure load time
        start_time = time.time()
        success = await temple.load()
        load_time = time.time() - start_time

        assert success, "Zone failed to load"

        # Validate against baseline
        validator.assert_metric_within_tolerance(
            "zone_load_time", load_time, percentile="p90"
        )

    def test_temple_update_performance_within_baseline(
        self, pygame_screen, temple_baseline
    ):
        """
        Test Temple of Titans update performance against baseline.

        Validates avg/max update times are within ±5% of P90 baseline.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        # Measure update time over 100 frames
        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.update(0.016)  # 60 FPS delta
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)
        max_time = max(frame_times)

        # Validate both metrics
        validator.assert_metric_within_tolerance(
            "avg_update_time", avg_time, percentile="p90"
        )
        validator.assert_metric_within_tolerance(
            "max_update_time", max_time, percentile="p90"
        )

    def test_temple_render_performance_within_baseline(
        self, pygame_screen, temple_baseline
    ):
        """
        Test Temple of Titans render performance against baseline.

        Validates avg/max render times are within ±5% of P90 baseline.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera_offset = (0, 0)

        # Measure render time over 100 frames
        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.render(pygame_screen, camera_offset)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)
        max_time = max(frame_times)

        # Validate both metrics
        validator.assert_metric_within_tolerance(
            "avg_render_time", avg_time, percentile="p90"
        )
        validator.assert_metric_within_tolerance(
            "max_render_time", max_time, percentile="p90"
        )

    def test_temple_full_frame_performance_within_baseline(
        self, pygame_screen, temple_baseline
    ):
        """
        Test Temple of Titans full frame performance against baseline.

        Validates avg frame time and FPS are within ±5% of P90 baseline.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera = Camera(800, 600, 3200, 2400)
        camera.set_target(1600, 1200)

        # Measure full frame performance over 60 frames
        frame_times = []
        for _ in range(60):
            start = time.perf_counter()

            camera.update(0.016)
            temple.update(0.016)
            offset = camera.get_offset()
            temple.render(pygame_screen, offset)

            frame_times.append(time.perf_counter() - start)

        avg_frame_time = sum(frame_times) / len(frame_times)
        fps = 1.0 / avg_frame_time if avg_frame_time > 0 else 0

        # Validate both metrics
        validator.assert_metric_within_tolerance(
            "avg_frame_time", avg_frame_time, percentile="p90"
        )
        validator.assert_metric_within_tolerance("fps_estimate", fps, percentile="p90")

    @pytest.mark.asyncio
    async def test_temple_transition_performance_within_baseline(
        self, pygame_screen, temple_baseline
    ):
        """
        Test zone transition performance against baseline.

        Validates transition time is within ±5% of P90 baseline.
        """
        from kaiju_guardians.gameplay.zones import ZoneManager
        from kaiju_guardians.gameplay.zones.interfaces import (
            ZoneTransitionType,
        )

        validator = TelemetryValidator(temple_baseline, tolerance=0.05)

        manager = ZoneManager(pygame_screen)
        temple = TempleOfTitans()
        manager.register_zone(temple)

        # Measure transition time
        start_time = time.time()
        success = await manager.transition_to_zone(
            "temple_of_titans", transition_type=ZoneTransitionType.INSTANT
        )
        transition_time = time.time() - start_time

        assert success, "Zone transition failed"

        # Validate against baseline
        validator.assert_metric_within_tolerance(
            "transition_time", transition_time, percentile="p90"
        )

    def test_baseline_freshness_validation(self, temple_baseline):
        """
        Verify baseline is fresh enough for QA sign-off.

        Baselines must be captured within 30 days for Step 4 verification.
        """
        assert temple_baseline.is_fresh(
            max_age_days=30
        ), f"Baseline too old: {temple_baseline.capture_date}"

    def test_baseline_runs_count(self, temple_baseline):
        """
        Verify baseline was captured with required run count.

        Baselines must include exactly 30 runs per data model spec.
        """
        assert (
            temple_baseline.runs == 30
        ), f"Expected 30 runs, got {temple_baseline.runs}"

    def test_baseline_required_metrics(self, temple_baseline):
        """
        Verify baseline includes all required metrics.

        Ensures telemetry capture collected expected performance dimensions.
        """
        required_metrics = {
            "zone_load_time",
            "avg_update_time",
            "max_update_time",
            "avg_render_time",
            "max_render_time",
            "avg_frame_time",
            "fps_estimate",
            "transition_time",
        }

        baseline_metrics = set(temple_baseline.metrics.keys())

        missing = required_metrics - baseline_metrics
        assert not missing, f"Missing required metrics: {missing}"

    def test_baseline_percentiles_present(self, temple_baseline):
        """
        Verify all metrics include P50/P90/P99 percentiles.

        Required for tolerance window validation per data model spec.
        """
        required_percentiles = {"p50", "p90", "p99"}

        for metric_name, percentiles in temple_baseline.metrics.items():
            missing = required_percentiles - set(percentiles.keys())
            assert not missing, f"Metric '{metric_name}' missing percentiles: {missing}"


class TestTelemetryValidator:
    """Unit tests for TelemetryValidator."""

    def test_validator_within_tolerance(self, temple_baseline):
        """Test validator accepts values within tolerance."""
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)

        # Get baseline value
        baseline_value = temple_baseline.get_metric_value("zone_load_time", "p90")

        # Test value exactly at baseline
        is_valid, message = validator.validate_metric(
            "zone_load_time", baseline_value, "p90"
        )
        assert is_valid, message

        # Test value at lower bound
        lower_value = baseline_value * 0.95
        is_valid, message = validator.validate_metric(
            "zone_load_time", lower_value, "p90"
        )
        assert is_valid, message

        # Test value at upper bound
        upper_value = baseline_value * 1.05
        is_valid, message = validator.validate_metric(
            "zone_load_time", upper_value, "p90"
        )
        assert is_valid, message

    def test_validator_outside_tolerance(self, temple_baseline):
        """Test validator rejects values outside tolerance."""
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)

        # Get baseline value
        baseline_value = temple_baseline.get_metric_value("zone_load_time", "p90")

        # Test value below lower bound
        low_value = baseline_value * 0.90
        is_valid, message = validator.validate_metric(
            "zone_load_time", low_value, "p90"
        )
        assert not is_valid, "Should reject value below lower bound"

        # Test value above upper bound
        high_value = baseline_value * 1.10
        is_valid, message = validator.validate_metric(
            "zone_load_time", high_value, "p90"
        )
        assert not is_valid, "Should reject value above upper bound"

    def test_validator_missing_metric(self, temple_baseline):
        """Test validator handles missing metrics gracefully."""
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)

        is_valid, message = validator.validate_metric("nonexistent_metric", 1.0, "p90")

        assert not is_valid
        assert "not found in baseline" in message

    def test_validator_all_metrics(self, temple_baseline):
        """Test validator can validate multiple metrics at once."""
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)

        # Get baseline values
        observed = {
            "zone_load_time": temple_baseline.get_metric_value("zone_load_time", "p90"),
            "avg_update_time": temple_baseline.get_metric_value(
                "avg_update_time", "p90"
            ),
        }

        all_valid, messages = validator.validate_all_metrics(observed, "p90")

        assert all_valid
        assert len(messages) == 2

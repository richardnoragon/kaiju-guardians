"""
Performance regression tests for zone systems.

Validates telemetry thresholds using fresh baseline data to detect
performance regressions before production deployment.
"""

import asyncio
import time
from pathlib import Path

import pygame
import pytest

from kaiju_guardians.core.camera import Camera
from kaiju_guardians.gameplay.zones import TempleOfTitans, ZoneManager
from kaiju_guardians.gameplay.zones.interfaces import ZoneTransitionType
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

    Uses the most recent telemetry artifact for threshold validation.
    """
    baseline_dir = Path(__file__).parents[4] / "reports" / "performance" / "zones"

    artifacts = sorted(
        baseline_dir.glob("**/telemetry_temple_of_titans_*.json"),
        reverse=True,
    )

    if not artifacts:
        pytest.fail("No telemetry baseline found - run collect_zone_metrics")

    baseline = TelemetryBaseline.from_file(artifacts[0])

    if not baseline.is_fresh(max_age_days=30):
        pytest.fail(
            f"Telemetry baseline is stale: {baseline.capture_date}. "
            f"Run collect_zone_metrics to refresh."
        )

    return baseline


class TestZonePerformanceThresholds:
    """
    Performance regression tests using telemetry thresholds.

    These tests validate current zone performance against fresh baseline
    data to catch regressions before they reach production.
    """

    @pytest.mark.asyncio
    async def test_temple_load_time_threshold(self, pygame_screen, temple_baseline):
        """
        Validate Temple of Titans load time meets P90 threshold.

        Regression detected if load time exceeds P90 + 5% tolerance.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()

        start_time = time.time()
        success = await temple.load()
        load_time = time.time() - start_time

        assert success, "Zone failed to load"

        # Assert against P90 threshold
        validator.assert_metric_within_tolerance(
            "zone_load_time", load_time, percentile="p90"
        )

    def test_temple_update_time_threshold(self, pygame_screen, temple_baseline):
        """
        Validate Temple of Titans update time meets P90 threshold.

        Regression detected if avg update exceeds P90 + 5% tolerance.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        # Measure update performance
        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.update(0.016)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)
        max_time = max(frame_times)

        # Assert both avg and max against thresholds
        validator.assert_metric_within_tolerance(
            "avg_update_time", avg_time, percentile="p90"
        )
        validator.assert_metric_within_tolerance(
            "max_update_time", max_time, percentile="p90"
        )

    def test_temple_render_time_threshold(self, pygame_screen, temple_baseline):
        """
        Validate Temple of Titans render time meets P90 threshold.

        Regression detected if avg render exceeds P90 + 5% tolerance.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera_offset = (0, 0)

        # Measure render performance
        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.render(pygame_screen, camera_offset)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)
        max_time = max(frame_times)

        # Assert both avg and max against thresholds
        validator.assert_metric_within_tolerance(
            "avg_render_time", avg_time, percentile="p90"
        )
        validator.assert_metric_within_tolerance(
            "max_render_time", max_time, percentile="p90"
        )

    def test_temple_fps_threshold(self, pygame_screen, temple_baseline):
        """
        Validate Temple of Titans FPS meets P90 threshold.

        Regression detected if FPS falls below P90 - 5% tolerance.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera = Camera(800, 600, 3200, 2400)
        camera.set_target(1600, 1200)

        # Measure full frame performance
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

        # Assert both metrics against thresholds
        validator.assert_metric_within_tolerance(
            "avg_frame_time", avg_frame_time, percentile="p90"
        )
        validator.assert_metric_within_tolerance("fps_estimate", fps, percentile="p90")

    @pytest.mark.asyncio
    async def test_temple_transition_threshold(self, pygame_screen, temple_baseline):
        """
        Validate zone transition time meets P90 threshold.

        Regression detected if transition exceeds P90 + 5% tolerance.
        """
        validator = TelemetryValidator(temple_baseline, tolerance=0.05)

        manager = ZoneManager(pygame_screen)
        temple = TempleOfTitans()
        manager.register_zone(temple)

        start_time = time.time()
        success = await manager.transition_to_zone(
            "temple_of_titans", transition_type=ZoneTransitionType.INSTANT
        )
        transition_time = time.time() - start_time

        assert success, "Zone transition failed"

        validator.assert_metric_within_tolerance(
            "transition_time", transition_time, percentile="p90"
        )

    def test_no_performance_degradation_vs_p50(self, pygame_screen, temple_baseline):
        """
        Validate performance hasn't degraded below P50 baseline.

        This test ensures typical performance (P50) remains stable even
        if P90 tolerance is met.
        """
        validator_p50 = TelemetryValidator(temple_baseline, tolerance=0.10)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        # Quick smoke test of key metrics against P50
        frame_times = []
        for _ in range(60):
            start = time.perf_counter()
            temple.update(0.016)
            frame_times.append(time.perf_counter() - start)

        avg_update = sum(frame_times) / len(frame_times)

        # P50 should have more lenient tolerance (±10%)
        validator_p50.assert_metric_within_tolerance(
            "avg_update_time", avg_update, percentile="p50"
        )

    def test_worst_case_performance_within_p99(self, pygame_screen, temple_baseline):
        """
        Validate worst-case performance stays within P99 bounds.

        This test ensures outliers don't exceed historical worst-case
        performance (P99 + 10% tolerance).
        """
        validator_p99 = TelemetryValidator(temple_baseline, tolerance=0.10)
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        # Run enough iterations to potentially hit worst case
        frame_times = []
        for _ in range(200):
            start = time.perf_counter()
            temple.update(0.016)
            frame_times.append(time.perf_counter() - start)

        max_update = max(frame_times)

        # P99 threshold with relaxed tolerance for outliers
        validator_p99.assert_metric_within_tolerance(
            "max_update_time", max_update, percentile="p99"
        )


class TestPerformanceBudgets:
    """
    Hard performance budget tests.

    These tests enforce absolute thresholds regardless of baseline,
    ensuring zone performance meets minimum quality standards.
    """

    @pytest.mark.asyncio
    async def test_temple_load_under_2_seconds(self, pygame_screen):
        """
        Ensure Temple of Titans loads within 2 second budget.

        Hard requirement for acceptable user experience.
        """
        temple = TempleOfTitans()

        start_time = time.time()
        success = await temple.load()
        load_time = time.time() - start_time

        assert success, "Zone failed to load"
        assert load_time < 2.0, f"Load time {load_time:.3f}s exceeds 2.0s budget"

    def test_temple_maintains_60fps(self, pygame_screen):
        """
        Ensure Temple of Titans maintains 60 FPS under load.

        Hard requirement for smooth gameplay experience.
        """
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera = Camera(800, 600, 3200, 2400)
        camera.set_target(1600, 1200)

        # Measure sustained FPS over 1 second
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

        # Hard 60 FPS requirement
        assert fps >= 60.0, f"FPS {fps:.1f} below 60 FPS requirement"

    def test_temple_update_under_2ms(self, pygame_screen):
        """
        Ensure Temple of Titans update stays under 2ms budget.

        Allows headroom for rendering and other systems.
        """
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.update(0.016)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)

        # Hard 2ms budget
        assert avg_time < 0.002, f"Avg update {avg_time*1000:.2f}ms exceeds 2ms budget"

    def test_temple_render_under_5ms(self, pygame_screen):
        """
        Ensure Temple of Titans rendering stays under 5ms budget.

        Allows sufficient time for 60 FPS target.
        """
        temple = TempleOfTitans()
        asyncio.run(temple.load())
        temple.activate()

        camera_offset = (0, 0)

        frame_times = []
        for _ in range(100):
            start = time.perf_counter()
            temple.render(pygame_screen, camera_offset)
            frame_times.append(time.perf_counter() - start)

        avg_time = sum(frame_times) / len(frame_times)

        # Hard 5ms budget
        assert avg_time < 0.005, f"Avg render {avg_time*1000:.2f}ms exceeds 5ms budget"

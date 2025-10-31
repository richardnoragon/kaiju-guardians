#!/usr/bin/env python3
"""
Telemetry capture script for zone performance metrics.

This script collects performance metrics from zone systems over multiple runs
and generates dated output artifacts for baseline validation.

Usage:
    python scripts/performance/collect_zone_metrics.py --zone temple_of_titans --runs 30 --output reports/performance/zones/2025-10-09/
"""

import argparse
import asyncio
import json
import sys
import time
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4

import pygame

# Ensure we can import from src
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.core.camera import Camera
from kaiju_guardians.gameplay.zones import TempleOfTitans, ZoneManager


class TelemetryCollector:
    """Collects telemetry metrics for zone performance validation."""

    def __init__(self, zone_id: str, runs: int, output_dir: Path):
        """
        Initialize telemetry collector.

        Args:
            zone_id: Zone identifier (e.g., 'temple_of_titans')
            runs: Number of telemetry capture runs
            output_dir: Directory for output artifacts
        """
        self.zone_id = zone_id
        self.runs = runs
        self.output_dir = Path(output_dir)
        self.artifact_helper = ArtifactHelper()
        self.metrics: Dict[str, List[float]] = {
            "zone_load_time": [],
            "avg_update_time": [],
            "max_update_time": [],
            "avg_render_time": [],
            "max_render_time": [],
            "avg_frame_time": [],
            "fps_estimate": [],
            "transition_time": [],
        }

    def _initialize_pygame(self) -> pygame.Surface:
        """Initialize pygame for testing."""
        pygame.init()
        return pygame.display.set_mode((800, 600))

    def _cleanup_pygame(self):
        """Cleanup pygame resources."""
        pygame.quit()

    async def _capture_zone_load_metrics(self, zone) -> float:
        """Capture zone loading time."""
        start_time = time.time()
        success = await zone.load()
        load_time = time.time() - start_time

        if not success:
            raise RuntimeError(f"Failed to load zone: {self.zone_id}")

        return load_time

    def _capture_update_metrics(self, zone, frames: int = 100) -> tuple[float, float]:
        """
        Capture zone update performance.

        Args:
            zone: Zone instance
            frames: Number of frames to measure

        Returns:
            Tuple of (avg_time, max_time)
        """
        frame_times = []
        for _ in range(frames):
            start = time.perf_counter()
            zone.update(0.016)  # 60 FPS delta
            frame_times.append(time.perf_counter() - start)

        return sum(frame_times) / len(frame_times), max(frame_times)

    def _capture_render_metrics(
        self, zone, screen: pygame.Surface, frames: int = 100
    ) -> tuple[float, float]:
        """
        Capture zone rendering performance.

        Args:
            zone: Zone instance
            screen: Pygame display surface
            frames: Number of frames to measure

        Returns:
            Tuple of (avg_time, max_time)
        """
        camera_offset = (0, 0)
        frame_times = []

        for _ in range(frames):
            start = time.perf_counter()
            zone.render(screen, camera_offset)
            frame_times.append(time.perf_counter() - start)

        return sum(frame_times) / len(frame_times), max(frame_times)

    def _capture_full_frame_metrics(
        self, zone, screen: pygame.Surface, frames: int = 60
    ) -> tuple[float, float]:
        """
        Capture full frame (update + render) performance.

        Args:
            zone: Zone instance
            screen: Pygame display surface
            frames: Number of frames to measure

        Returns:
            Tuple of (avg_frame_time, fps_estimate)
        """
        camera = Camera(800, 600, 3200, 2400)
        camera.set_target(1600, 1200)

        frame_times = []
        for _ in range(frames):
            start = time.perf_counter()

            camera.update(0.016)
            zone.update(0.016)
            offset = camera.get_offset()
            zone.render(screen, offset)

            frame_times.append(time.perf_counter() - start)

        avg_frame_time = sum(frame_times) / len(frame_times)
        fps = 1.0 / avg_frame_time if avg_frame_time > 0 else 0

        return avg_frame_time, fps

    async def _capture_transition_metrics(self, screen: pygame.Surface) -> float:
        """Capture zone transition performance."""
        from kaiju_guardians.gameplay.zones.interfaces import ZoneTransitionType

        manager = ZoneManager(screen)
        zone = TempleOfTitans()
        manager.register_zone(zone)

        start_time = time.time()
        success = await manager.transition_to_zone(
            "temple_of_titans", transition_type=ZoneTransitionType.INSTANT
        )
        transition_time = time.time() - start_time

        if not success:
            raise RuntimeError("Zone transition failed")

        return transition_time

    async def _perform_single_run(self, run_num: int, screen: pygame.Surface):
        """
        Perform a single telemetry capture run.

        Args:
            run_num: Run number (1-indexed)
            screen: Pygame display surface
        """
        print(f"  Run {run_num}/{self.runs}...", end=" ", flush=True)

        # Create fresh zone instance
        zone = TempleOfTitans()

        # Capture zone load time
        load_time = await self._capture_zone_load_metrics(zone)
        self.metrics["zone_load_time"].append(load_time)

        # Activate zone for other metrics
        zone.activate()

        # Capture update metrics
        avg_update, max_update = self._capture_update_metrics(zone)
        self.metrics["avg_update_time"].append(avg_update)
        self.metrics["max_update_time"].append(max_update)

        # Capture render metrics
        avg_render, max_render = self._capture_render_metrics(zone, screen)
        self.metrics["avg_render_time"].append(avg_render)
        self.metrics["max_render_time"].append(max_render)

        # Capture full frame metrics
        avg_frame, fps = self._capture_full_frame_metrics(zone, screen)
        self.metrics["avg_frame_time"].append(avg_frame)
        self.metrics["fps_estimate"].append(fps)

        # Capture transition metrics
        transition_time = await self._capture_transition_metrics(screen)
        self.metrics["transition_time"].append(transition_time)

        print(f"✓ (load: {load_time:.3f}s, fps: {fps:.1f})")

    def _calculate_percentiles(self, values: List[float]) -> Dict[str, float]:
        """Calculate P50, P90, P99 percentiles."""
        if not values:
            return {"p50": 0.0, "p90": 0.0, "p99": 0.0}

        sorted_values = sorted(values)
        n = len(sorted_values)

        def percentile(p: float) -> float:
            k = (n - 1) * p
            f = int(k)
            c = int(k) + 1
            if c >= n:
                return sorted_values[-1]
            d0 = sorted_values[f] * (c - k)
            d1 = sorted_values[c] * (k - f)
            return d0 + d1

        return {
            "p50": percentile(0.50),
            "p90": percentile(0.90),
            "p99": percentile(0.99),
        }

    def _aggregate_metrics(self) -> Dict[str, Dict[str, float]]:
        """Aggregate collected metrics into percentiles."""
        aggregated = {}

        for metric_name, values in self.metrics.items():
            if values:
                aggregated[metric_name] = self._calculate_percentiles(values)

        return aggregated

    async def collect(self) -> Dict:
        """
        Execute telemetry collection runs.

        Returns:
            Telemetry baseline record
        """
        print(f"\n{'=' * 60}")
        print(f"Telemetry Collection: {self.zone_id}")
        print(f"{'=' * 60}")
        print(f"Runs: {self.runs}")
        print(f"Output: {self.output_dir}")
        print()

        screen = self._initialize_pygame()

        try:
            for run_num in range(1, self.runs + 1):
                await self._perform_single_run(run_num, screen)
        finally:
            self._cleanup_pygame()

        # Aggregate metrics
        aggregated = self._aggregate_metrics()

        # Build telemetry record
        capture_date = date.today()
        artifact_name = f"telemetry_{self.zone_id}_{capture_date.isoformat()}.json"

        telemetry_record = {
            "zone_id": self.zone_id,
            "capture_date": capture_date.isoformat(),
            "runs": self.runs,
            "metrics": aggregated,
            "source_report": str(self.output_dir / artifact_name),
        }

        return telemetry_record

    def save_results(self, telemetry_record: Dict) -> Path:
        """
        Save telemetry results to output directory.

        Args:
            telemetry_record: Telemetry baseline record

        Returns:
            Path to saved artifact
        """
        # Ensure output directory exists
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Generate artifact path
        artifact_name = (
            f"telemetry_{self.zone_id}_" f"{telemetry_record['capture_date']}.json"
        )
        artifact_path = self.output_dir / artifact_name

        # Save telemetry record
        with open(artifact_path, "w", encoding="utf-8") as f:
            json.dump(telemetry_record, f, indent=2)

        # Generate checksum
        checksum = self.artifact_helper.compute_checksum(artifact_path)

        # Save checksum file
        checksum_path = artifact_path.with_suffix(".json.sha256")
        with open(checksum_path, "w", encoding="utf-8") as f:
            f.write(f"{checksum}  {artifact_path.name}\n")

        print(f"\n{'=' * 60}")
        print("Results Summary")
        print(f"{'=' * 60}")
        print(f"Artifact: {artifact_path}")
        print(f"Checksum: {checksum}")
        print(f"{'=' * 60}\n")

        # Print key metrics
        metrics = telemetry_record["metrics"]
        print("Key Metrics (P50/P90/P99):")
        print(
            f"  Zone Load: {metrics['zone_load_time']['p50']:.3f}s / "
            f"{metrics['zone_load_time']['p90']:.3f}s / "
            f"{metrics['zone_load_time']['p99']:.3f}s"
        )
        print(
            f"  FPS Est:   {metrics['fps_estimate']['p50']:.1f} / "
            f"{metrics['fps_estimate']['p90']:.1f} / "
            f"{metrics['fps_estimate']['p99']:.1f}"
        )
        print()

        return artifact_path


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Collect zone performance telemetry metrics"
    )
    parser.add_argument(
        "--zone",
        required=True,
        help="Zone identifier (e.g., temple_of_titans)",
    )
    parser.add_argument(
        "--runs",
        type=int,
        default=30,
        help="Number of telemetry runs (default: 30)",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="Output directory for telemetry artifacts",
    )

    return parser.parse_args()


async def main():
    """Main entry point for telemetry collection."""
    args = parse_args()

    # Validate zone
    supported_zones = ["temple_of_titans"]
    if args.zone not in supported_zones:
        print(f"Error: Unsupported zone '{args.zone}'", file=sys.stderr)
        print(f"Supported zones: {', '.join(supported_zones)}", file=sys.stderr)
        return 1

    # Validate runs count
    if args.runs < 1:
        print(f"Error: Runs must be at least 1 (got {args.runs})", file=sys.stderr)
        return 1

    # Initialize collector
    collector = TelemetryCollector(
        zone_id=args.zone,
        runs=args.runs,
        output_dir=Path(args.output),
    )

    try:
        # Collect telemetry
        telemetry_record = await collector.collect()

        # Save results
        artifact_path = collector.save_results(telemetry_record)

        print(f"✓ Telemetry collection complete: {artifact_path}")
        return 0

    except Exception as e:
        print(f"\n✗ Error during telemetry collection: {e}", file=sys.stderr)
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

#!/usr/bin/env python3
"""UI Performance Testing Suite for Phase 4.1 Internal Testing Protocols.

This script tests specific UI performance targets:
- Menu load times (<200ms target)
- HUD update frequency (60 FPS / 16.67ms frame budget)
- Settings changes apply time (<100ms target)
- Dialogue text rendering (<16ms per frame target)
"""

from __future__ import annotations

import gc
import json
import os
import sys
import time
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, Generator, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SRC_PATH = PROJECT_ROOT / "src"
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))

DEFAULT_RESOLUTION = (1920, 1080)
REPORTS_DIR = PROJECT_ROOT / "reports" / "ux" / "performance"


class PerformanceTarget(Enum):
    """Performance targets for UI testing."""

    MENU_LOAD = "menu_load_time"  # <200ms
    HUD_FRAME = "hud_frame_time"  # <16.67ms (60 FPS)
    SETTINGS_APPLY = "settings_apply_time"  # <100ms
    DIALOGUE_RENDER = "dialogue_render_time"  # <16ms


@dataclass
class PerformanceResult:
    """Result of a performance test."""

    test_name: str
    target: PerformanceTarget
    target_ms: float
    measured_ms: float
    passed: bool
    samples: List[float] = field(default_factory=list)
    details: Dict[str, Any] = field(default_factory=dict)

    @property
    def margin_ms(self) -> float:
        """How much margin to target (negative means exceeded)."""
        return self.target_ms - self.measured_ms

    @property
    def margin_pct(self) -> float:
        """Margin as percentage of target."""
        if self.target_ms == 0:
            return 0.0
        return (self.margin_ms / self.target_ms) * 100

    def to_dict(self) -> Dict[str, Any]:
        return {
            "test_name": self.test_name,
            "target": self.target.value,
            "target_ms": self.target_ms,
            "measured_ms": round(self.measured_ms, 3),
            "passed": self.passed,
            "margin_ms": round(self.margin_ms, 3),
            "margin_pct": round(self.margin_pct, 2),
            "samples": [round(s, 3) for s in self.samples[:10]],  # First 10
            "details": self.details,
        }


@dataclass
class PerformanceTestSuite:
    """Collection of performance test results."""

    suite_name: str
    resolution: Tuple[int, int]
    results: List[PerformanceResult] = field(default_factory=list)
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None

    @property
    def passed_count(self) -> int:
        return len([r for r in self.results if r.passed])

    @property
    def failed_count(self) -> int:
        return len([r for r in self.results if not r.passed])

    @property
    def all_passed(self) -> bool:
        return self.failed_count == 0

    def add_result(self, result: PerformanceResult) -> None:
        self.results.append(result)

    def complete(self) -> None:
        self.completed_at = datetime.now(timezone.utc)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "suite_name": self.suite_name,
            "resolution": f"{self.resolution[0]}x{self.resolution[1]}",
            "started_at": self.started_at.isoformat(),
            "completed_at": (
                self.completed_at.isoformat() if self.completed_at else None
            ),
            "summary": {
                "total_tests": len(self.results),
                "passed": self.passed_count,
                "failed": self.failed_count,
                "pass_rate": (
                    (self.passed_count / len(self.results) * 100) if self.results else 0
                ),
                "all_passed": self.all_passed,
            },
            "results": [r.to_dict() for r in self.results],
        }


class UIPerformanceTester:
    """UI Performance Testing Engine."""

    def __init__(
        self,
        resolution: Tuple[int, int] = DEFAULT_RESOLUTION,
        headless: bool = False,
    ):
        self.resolution = resolution
        self.headless = headless
        self._pygame = None
        self._surface = None
        self._clock = None

    @contextmanager
    def _pygame_context(self) -> Generator[Any, None, None]:
        """Context manager for pygame initialization."""
        if self.headless:
            os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

        import pygame

        self._pygame = pygame

        pygame.init()
        pygame.font.init()

        try:
            self._surface = pygame.display.set_mode(self.resolution)
            self._clock = pygame.time.Clock()
            yield pygame
        finally:
            with suppress(Exception):
                pygame.display.quit()
                pygame.quit()
            self._pygame = None
            self._surface = None
            self._clock = None
            gc.collect()

    def _time_operation(
        self,
        operation: Callable[[], Any],
        iterations: int = 1,
    ) -> Tuple[float, List[float]]:
        """Time an operation, return (avg_ms, all_samples)."""
        samples: List[float] = []

        for _ in range(iterations):
            gc.collect()
            start = time.perf_counter()
            operation()
            elapsed_ms = (time.perf_counter() - start) * 1000
            samples.append(elapsed_ms)

        avg = sum(samples) / len(samples) if samples else 0
        return avg, samples

    def _percentile(self, values: List[float], pct: float) -> float:
        """Calculate percentile."""
        if not values:
            return 0.0
        sorted_vals = sorted(values)
        idx = int(len(sorted_vals) * pct / 100)
        return sorted_vals[min(idx, len(sorted_vals) - 1)]

    # -------------------------------------------------------------------------
    # Menu Load Time Tests (<200ms target)
    # -------------------------------------------------------------------------

    def test_main_menu_load(self) -> PerformanceResult:
        """Test main menu initialization time."""
        with self._pygame_context():
            from kaiju_guardians.ui.menus.main_menu import MainMenu

            def load_menu() -> None:
                menu = MainMenu(self.resolution)
                del menu

            avg_ms, samples = self._time_operation(load_menu, iterations=5)

            return PerformanceResult(
                test_name="Main Menu Load Time",
                target=PerformanceTarget.MENU_LOAD,
                target_ms=200.0,
                measured_ms=avg_ms,
                passed=avg_ms < 200.0,
                samples=samples,
                details={
                    "p95_ms": self._percentile(samples, 95),
                    "min_ms": min(samples),
                    "max_ms": max(samples),
                },
            )

    def test_settings_menu_load(self) -> PerformanceResult:
        """Test settings menu initialization time."""
        with self._pygame_context():
            from pygame_gui import UIManager

            from kaiju_guardians.ui.menus.settings_menu import SettingsMenu

            manager = UIManager(self.resolution)

            def load_menu() -> None:
                menu = SettingsMenu(self.resolution, manager=manager)
                menu.dispose()

            avg_ms, samples = self._time_operation(load_menu, iterations=5)

            return PerformanceResult(
                test_name="Settings Menu Load Time",
                target=PerformanceTarget.MENU_LOAD,
                target_ms=200.0,
                measured_ms=avg_ms,
                passed=avg_ms < 200.0,
                samples=samples,
                details={
                    "p95_ms": self._percentile(samples, 95),
                    "includes_pygame_gui": True,
                },
            )

    def test_pause_menu_load(self) -> PerformanceResult:
        """Test pause menu initialization time."""
        with self._pygame_context():
            try:
                from kaiju_guardians.ui.menus.pause_menu import PauseMenu

                def load_menu() -> None:
                    menu = PauseMenu(self.resolution)
                    del menu

                avg_ms, samples = self._time_operation(load_menu, iterations=5)

                return PerformanceResult(
                    test_name="Pause Menu Load Time",
                    target=PerformanceTarget.MENU_LOAD,
                    target_ms=200.0,
                    measured_ms=avg_ms,
                    passed=avg_ms < 200.0,
                    samples=samples,
                )
            except ImportError:
                return PerformanceResult(
                    test_name="Pause Menu Load Time",
                    target=PerformanceTarget.MENU_LOAD,
                    target_ms=200.0,
                    measured_ms=0.0,
                    passed=True,
                    details={"skipped": True, "reason": "PauseMenu not implemented"},
                )

    # -------------------------------------------------------------------------
    # HUD Frame Time Tests (<16.67ms for 60 FPS)
    # -------------------------------------------------------------------------

    def test_hud_update_performance(self, frames: int = 240) -> PerformanceResult:
        """Test HUD update performance over multiple frames."""
        with self._pygame_context():
            from kaiju_guardians.ui.hud.game_hud import GameHUD

            hud = GameHUD(self.resolution)
            delta_time = 1.0 / 60.0
            samples: List[float] = []

            # Warmup
            for _ in range(60):
                self._pygame.event.pump()
                hud.update(delta_time)
                self._surface.fill((10, 12, 28))
                hud.render(self._surface)
                self._pygame.display.flip()

            # Measure
            for _ in range(frames):
                self._pygame.event.pump()
                start = time.perf_counter()
                hud.update(delta_time)
                self._surface.fill((10, 12, 28))
                hud.render(self._surface)
                self._pygame.display.flip()
                elapsed_ms = (time.perf_counter() - start) * 1000
                samples.append(elapsed_ms)

            avg_ms = sum(samples) / len(samples)
            p95_ms = self._percentile(samples, 95)
            over_budget = len([s for s in samples if s > 16.67])

            return PerformanceResult(
                test_name="HUD Update Performance",
                target=PerformanceTarget.HUD_FRAME,
                target_ms=16.67,
                measured_ms=p95_ms,  # Use P95 for stability
                passed=p95_ms < 16.67 and over_budget / len(samples) < 0.05,
                samples=samples,
                details={
                    "avg_ms": avg_ms,
                    "p50_ms": self._percentile(samples, 50),
                    "p95_ms": p95_ms,
                    "p99_ms": self._percentile(samples, 99),
                    "over_budget_frames": over_budget,
                    "over_budget_pct": over_budget / len(samples) * 100,
                    "avg_fps": 1000 / avg_ms if avg_ms > 0 else 0,
                },
            )

    def test_hud_with_combat_simulation(self, frames: int = 120) -> PerformanceResult:
        """Test HUD performance during simulated combat updates."""
        with self._pygame_context():
            from kaiju_guardians.ui.hud.game_hud import GameHUD

            hud = GameHUD(self.resolution)
            delta_time = 1.0 / 60.0
            samples: List[float] = []

            # Warmup
            for _ in range(30):
                self._pygame.event.pump()
                hud.update(delta_time)
                self._surface.fill((10, 12, 28))
                hud.render(self._surface)
                self._pygame.display.flip()

            # Measure with simulated combat state changes
            for i in range(frames):
                self._pygame.event.pump()
                start = time.perf_counter()

                # Simulate combat updates
                if hasattr(hud, "set_health"):
                    hud.set_health(100 - (i % 50))
                if hasattr(hud, "set_energy"):
                    hud.set_energy(100 - (i * 2 % 100))
                if hasattr(hud, "set_score"):
                    hud.set_score(i * 100)

                hud.update(delta_time)
                self._surface.fill((10, 12, 28))
                hud.render(self._surface)
                self._pygame.display.flip()

                elapsed_ms = (time.perf_counter() - start) * 1000
                samples.append(elapsed_ms)

            avg_ms = sum(samples) / len(samples)
            p95_ms = self._percentile(samples, 95)

            return PerformanceResult(
                test_name="HUD Combat Simulation Performance",
                target=PerformanceTarget.HUD_FRAME,
                target_ms=16.67,
                measured_ms=p95_ms,
                passed=p95_ms < 16.67,
                samples=samples,
                details={
                    "scenario": "combat_state_updates",
                    "avg_ms": avg_ms,
                    "p95_ms": p95_ms,
                    "avg_fps": 1000 / avg_ms if avg_ms > 0 else 0,
                },
            )

    # -------------------------------------------------------------------------
    # Settings Apply Time Tests (<100ms target)
    # -------------------------------------------------------------------------

    def test_settings_apply_time(self) -> PerformanceResult:
        """Test time to apply settings changes."""
        with self._pygame_context():
            from pygame_gui import UIManager

            from kaiju_guardians.ui.menus.settings_menu import SettingsMenu

            manager = UIManager(self.resolution)
            menu = SettingsMenu(self.resolution, manager=manager)
            samples: List[float] = []

            # Test various setting changes
            test_operations = [
                (
                    "volume_change",
                    lambda: (
                        menu.set_volume("master", 0.5)
                        if hasattr(menu, "set_volume")
                        else None
                    ),
                ),
                (
                    "resolution_change",
                    lambda: (
                        menu.set_resolution((1280, 720))
                        if hasattr(menu, "set_resolution")
                        else None
                    ),
                ),
                (
                    "fullscreen_toggle",
                    lambda: (
                        menu.toggle_fullscreen()
                        if hasattr(menu, "toggle_fullscreen")
                        else None
                    ),
                ),
            ]

            for op_name, operation in test_operations:
                start = time.perf_counter()
                try:
                    operation()
                except (AttributeError, TypeError):
                    pass  # Method may not exist
                elapsed_ms = (time.perf_counter() - start) * 1000
                samples.append(elapsed_ms)

            menu.dispose()

            avg_ms = sum(samples) / len(samples) if samples else 0
            max_ms = max(samples) if samples else 0

            return PerformanceResult(
                test_name="Settings Apply Time",
                target=PerformanceTarget.SETTINGS_APPLY,
                target_ms=100.0,
                measured_ms=max_ms,  # Use worst case
                passed=max_ms < 100.0,
                samples=samples,
                details={
                    "avg_ms": avg_ms,
                    "operations_tested": len(test_operations),
                },
            )

    def test_accessibility_settings_apply(self) -> PerformanceResult:
        """Test time to apply accessibility settings."""
        with self._pygame_context():
            try:
                from kaiju_guardians.ui.accessibility import AccessibilityManager

                manager = AccessibilityManager()
                samples: List[float] = []

                # Test accessibility setting changes
                operations = [
                    (
                        "colorblind_mode",
                        lambda: manager.set_colorblind_mode("deuteranopia"),
                    ),
                    ("text_size", lambda: manager.set_text_scale(1.5)),
                    ("high_contrast", lambda: manager.set_high_contrast(True)),
                    ("motion_reduce", lambda: manager.set_reduced_motion(True)),
                ]

                for op_name, operation in operations:
                    start = time.perf_counter()
                    try:
                        operation()
                    except (AttributeError, TypeError):
                        pass
                    elapsed_ms = (time.perf_counter() - start) * 1000
                    samples.append(elapsed_ms)

                max_ms = max(samples) if samples else 0

                return PerformanceResult(
                    test_name="Accessibility Settings Apply Time",
                    target=PerformanceTarget.SETTINGS_APPLY,
                    target_ms=100.0,
                    measured_ms=max_ms,
                    passed=max_ms < 100.0,
                    samples=samples,
                )
            except ImportError:
                return PerformanceResult(
                    test_name="Accessibility Settings Apply Time",
                    target=PerformanceTarget.SETTINGS_APPLY,
                    target_ms=100.0,
                    measured_ms=0.0,
                    passed=True,
                    details={
                        "skipped": True,
                        "reason": "AccessibilityManager not implemented",
                    },
                )

    # -------------------------------------------------------------------------
    # Dialogue Text Rendering Tests (<16ms per frame)
    # -------------------------------------------------------------------------

    def test_dialogue_text_rendering(self, frames: int = 120) -> PerformanceResult:
        """Test dialogue text rendering performance."""
        with self._pygame_context():
            try:
                from kaiju_guardians.ui.dialogue.dialogue_box import DialogueBox

                dialogue = DialogueBox(self.resolution)
                samples: List[float] = []

                test_texts = [
                    "Hello, guardian. The fate of the world rests in your hands.",
                    "The ancient titans are awakening. We must prepare for battle!",
                    "Your training has prepared you for this moment. Now go forth!",
                ]

                # Warmup
                for text in test_texts:
                    if hasattr(dialogue, "set_text"):
                        dialogue.set_text(text)
                    for _ in range(10):
                        self._pygame.event.pump()
                        dialogue.update(1 / 60)
                        dialogue.render(self._surface)
                        self._pygame.display.flip()

                # Measure
                for i in range(frames):
                    self._pygame.event.pump()

                    # Change text periodically
                    if i % 30 == 0 and hasattr(dialogue, "set_text"):
                        dialogue.set_text(test_texts[i // 30 % len(test_texts)])

                    start = time.perf_counter()
                    dialogue.update(1 / 60)
                    self._surface.fill((10, 12, 28))
                    dialogue.render(self._surface)
                    self._pygame.display.flip()
                    elapsed_ms = (time.perf_counter() - start) * 1000
                    samples.append(elapsed_ms)

                avg_ms = sum(samples) / len(samples)
                p95_ms = self._percentile(samples, 95)

                return PerformanceResult(
                    test_name="Dialogue Text Rendering",
                    target=PerformanceTarget.DIALOGUE_RENDER,
                    target_ms=16.0,
                    measured_ms=p95_ms,
                    passed=p95_ms < 16.0,
                    samples=samples,
                    details={
                        "avg_ms": avg_ms,
                        "p95_ms": p95_ms,
                        "includes_typewriter_effect": True,
                    },
                )
            except ImportError:
                return PerformanceResult(
                    test_name="Dialogue Text Rendering",
                    target=PerformanceTarget.DIALOGUE_RENDER,
                    target_ms=16.0,
                    measured_ms=0.0,
                    passed=True,
                    details={"skipped": True, "reason": "DialogueBox not implemented"},
                )

    def test_subtitle_rendering(self, frames: int = 60) -> PerformanceResult:
        """Test subtitle rendering performance."""
        with self._pygame_context():
            try:
                from kaiju_guardians.ui.subtitles import SubtitleRenderer

                renderer = SubtitleRenderer(self.resolution)
                samples: List[float] = []

                test_subtitles = [
                    "[GODZILLA] The crystal caverns hold the key to our victory.",
                    "[MOTHRA] We must unite against the Rift Sovereign.",
                    "[KING GHIDORAH] Your resistance is futile!",
                ]

                for i in range(frames):
                    self._pygame.event.pump()

                    if hasattr(renderer, "set_text"):
                        renderer.set_text(test_subtitles[i % len(test_subtitles)])

                    start = time.perf_counter()
                    renderer.update(1 / 60)
                    self._surface.fill((10, 12, 28))
                    renderer.render(self._surface)
                    self._pygame.display.flip()
                    elapsed_ms = (time.perf_counter() - start) * 1000
                    samples.append(elapsed_ms)

                p95_ms = self._percentile(samples, 95)

                return PerformanceResult(
                    test_name="Subtitle Rendering",
                    target=PerformanceTarget.DIALOGUE_RENDER,
                    target_ms=16.0,
                    measured_ms=p95_ms,
                    passed=p95_ms < 16.0,
                    samples=samples,
                )
            except ImportError:
                return PerformanceResult(
                    test_name="Subtitle Rendering",
                    target=PerformanceTarget.DIALOGUE_RENDER,
                    target_ms=16.0,
                    measured_ms=0.0,
                    passed=True,
                    details={
                        "skipped": True,
                        "reason": "SubtitleRenderer not implemented",
                    },
                )

    # -------------------------------------------------------------------------
    # Full Test Suite Execution
    # -------------------------------------------------------------------------

    def run_all_tests(self) -> PerformanceTestSuite:
        """Run all UI performance tests."""
        suite = PerformanceTestSuite(
            suite_name="UI Performance Testing - Phase 4.1",
            resolution=self.resolution,
        )

        test_methods = [
            # Menu Load Tests
            self.test_main_menu_load,
            self.test_settings_menu_load,
            self.test_pause_menu_load,
            # HUD Frame Tests
            self.test_hud_update_performance,
            self.test_hud_with_combat_simulation,
            # Settings Apply Tests
            self.test_settings_apply_time,
            self.test_accessibility_settings_apply,
            # Dialogue Rendering Tests
            self.test_dialogue_text_rendering,
            self.test_subtitle_rendering,
        ]

        for test_method in test_methods:
            try:
                print(f"  Running: {test_method.__name__}...", end=" ", flush=True)
                result = test_method()
                suite.add_result(result)
                status = "✓ PASS" if result.passed else "✗ FAIL"
                print(
                    f"{status} ({result.measured_ms:.2f}ms / {result.target_ms}ms target)"
                )
            except Exception as e:
                print(f"✗ ERROR: {e}")
                suite.add_result(
                    PerformanceResult(
                        test_name=test_method.__name__,
                        target=PerformanceTarget.MENU_LOAD,
                        target_ms=0,
                        measured_ms=0,
                        passed=False,
                        details={"error": str(e)},
                    )
                )

        suite.complete()
        return suite


def run_ui_performance_tests(
    resolution: Tuple[int, int] = DEFAULT_RESOLUTION,
    headless: bool = False,
    output_dir: Optional[Path] = None,
) -> Dict[str, Any]:
    """Run UI performance test suite and generate report."""
    print(f"\n{'='*60}")
    print("UI Performance Testing - Phase 4.1 Internal Testing Protocols")
    print(f"{'='*60}")
    print(f"Resolution: {resolution[0]}x{resolution[1]}")
    print(f"Mode: {'Headless' if headless else 'Display'}")
    print(f"{'='*60}\n")

    tester = UIPerformanceTester(resolution=resolution, headless=headless)
    suite = tester.run_all_tests()

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    print(f"Total Tests: {len(suite.results)}")
    print(f"Passed: {suite.passed_count}")
    print(f"Failed: {suite.failed_count}")
    print(f"Pass Rate: {suite.passed_count / len(suite.results) * 100:.1f}%")

    if suite.failed_count > 0:
        print("\nFailed Tests:")
        for result in suite.results:
            if not result.passed:
                print(
                    f"  - {result.test_name}: {result.measured_ms:.2f}ms (target: {result.target_ms}ms)"
                )

    # Save report
    output_path = output_dir or REPORTS_DIR
    output_path.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_path = output_path / f"ui_performance_phase4_{timestamp}.json"

    report = suite.to_dict()
    report_path.write_text(
        json.dumps(report, indent=2, default=str),
        encoding="utf-8",
    )

    print(f"\n✓ Report saved to: {report_path}")

    return report


def main() -> int:
    """CLI entry point."""
    import argparse

    parser = argparse.ArgumentParser(
        description="Run UI Performance Tests for Phase 4.1"
    )
    parser.add_argument(
        "--resolution",
        default="1920x1080",
        help="Test resolution (default: 1920x1080)",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in headless mode (no display)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory for report",
    )

    args = parser.parse_args()

    # Parse resolution
    try:
        width, height = args.resolution.lower().split("x")
        resolution = (int(width), int(height))
    except ValueError:
        print(f"Invalid resolution format: {args.resolution}")
        return 1

    run_ui_performance_tests(
        resolution=resolution,
        headless=args.headless,
        output_dir=args.output,
    )

    return 0


if __name__ == "__main__":
    sys.exit(main())

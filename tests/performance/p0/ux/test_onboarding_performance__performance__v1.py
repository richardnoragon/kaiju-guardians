"""Performance coverage for onboarding launch timing."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Callable, Iterator

import pytest

from kaiju_guardians.utils.pygame_compat import pygame
from tests.helpers.ux_runtime import build_runtime

pytestmark = pytest.mark.performance


@pytest.fixture(scope="module", name="_perf_pygame_headless_display")
def perf_pygame_headless_display() -> Iterator[None]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((1280, 720))
    try:
        yield
    finally:
        getattr(display, "quit")()
        getattr(pygame, "quit")()


def test_onboarding_flow_completes_within_budget(
    _perf_pygame_headless_display: None,
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    runtime, telemetry, _exporter, _state_manager = build_runtime(
        tmp_path / "settings",
        tmp_path / "telemetry",
    )

    start_time = time.perf_counter()
    assert runtime.launch_story_mode() is True
    elapsed_seconds = time.perf_counter() - start_time

    record_test_event(
        "onboarding_launch_duration",
        seconds=elapsed_seconds,
    )
    assert elapsed_seconds < 30.0

    metric = telemetry.active_metric
    tutorial_duration = metric.tutorial_completion_time_ms if metric else 0
    duration_seconds = max(1, int(elapsed_seconds) + 1)
    if metric is not None:
        telemetry.end_session(
            duration_seconds=duration_seconds,
            tutorial_completion_time_ms=tutorial_duration,
            flush=False,
        )

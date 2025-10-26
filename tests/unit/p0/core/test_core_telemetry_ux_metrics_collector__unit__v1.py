#!/usr/bin/env python3
"""Unit coverage for the UX telemetry metrics collector."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from kaiju_guardians.core.telemetry import (
    UXMetricError,
    UXMetricsCollector,
)


class _IncrementingClock:
    """Deterministic clock helper for unit testing."""

    def __init__(self, start: datetime, step_seconds: float = 1.0) -> None:
        self._current = start
        self._step = step_seconds

    def __call__(self) -> float:
        value = self._current
        self._current = self._current + timedelta(seconds=self._step)
        return value.timestamp()


def _utc(
    year: int,
    month: int,
    day: int,
    hour: int = 0,
    minute: int = 0,
) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


def test_export_session_generates_summary(tmp_path: Path) -> None:
    clock = _IncrementingClock(_utc(2025, 10, 22, 10, 5), step_seconds=5.0)
    collector = UXMetricsCollector(output_directory=tmp_path, clock=clock)
    collector.start_session("beta-session", {"profile": "ux_beta"})

    collector.track_navigation_time("main_menu", "settings", 420)
    collector.track_task_completion("tutorial", success=True, attempts=2)
    collector.track_tutorial_progress(1, 3100)
    collector.track_error_recovery("menu_confusion", 900)

    artifact = collector.export_session()
    payload = json.loads(artifact.read_text(encoding="utf-8"))

    assert artifact.parent == tmp_path
    assert payload["session"]["id"] == "beta-session"
    assert payload["summary"]["navigation_count"] == 1
    assert payload["summary"]["tasks_completed"] == 1
    assert payload["summary"]["error_recovery_count"] == 1
    assert payload["summary"]["tutorial_highest_step"] == 1


def test_navigation_validation_rejects_negative_duration(
    tmp_path: Path,
) -> None:
    clock = _IncrementingClock(_utc(2025, 10, 22, 11, 0))
    collector = UXMetricsCollector(output_directory=tmp_path, clock=clock)
    collector.start_session()

    try:
        collector.track_navigation_time("main_menu", "settings", -1)
    except UXMetricError as exc:
        assert "non-negative" in str(exc)
    else:
        raise AssertionError("Expected UXMetricError for negative duration")


def test_snapshot_matches_export_contents(tmp_path: Path) -> None:
    clock = _IncrementingClock(_utc(2025, 10, 22, 12, 15))
    collector = UXMetricsCollector(output_directory=tmp_path, clock=clock)
    collector.start_session("session-42")
    collector.track_task_completion("ftue", success=False, attempts=3)

    snapshot = collector.snapshot()
    export_path = collector.export_session()
    payload = json.loads(export_path.read_text(encoding="utf-8"))

    assert snapshot["summary"] == payload["summary"]
    assert snapshot["metrics"]["tasks"] == payload["metrics"]["tasks"]

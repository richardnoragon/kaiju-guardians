"""Integration coverage for tutorial telemetry export."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

import pytest

from tests.helpers.ux_runtime import build_runtime

pytestmark = pytest.mark.integration


def test_tutorial_completion_records_telemetry(
    _pygame_headless_display: None,
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    runtime, telemetry, exporter, _state_manager = build_runtime(
        tmp_path / "settings",
        tmp_path / "telemetry",
    )

    record_test_event("tutorial_telemetry_test_start")

    assert runtime.launch_tutorial() is True

    outcome = runtime.get_tutorial_outcome()
    assert outcome is not None and outcome.completed is True
    assert runtime.get_tutorial_events()

    metric = telemetry.active_metric
    assert metric is not None
    assert metric.tutorial_completion_time_ms > 0
    assert metric.menu_transitions

    duration_ms = metric.tutorial_completion_time_ms
    duration_seconds = max(1, duration_ms // 1000 + 1)
    finalised = telemetry.end_session(
        duration_seconds=duration_seconds,
        tutorial_completion_time_ms=duration_ms,
        flush=True,
    )
    assert finalised.tutorial_completion_time_ms == duration_ms

    exported_paths = exporter.recent_flush_paths
    assert exported_paths
    payload = json.loads(exported_paths[-1].read_text(encoding="utf-8"))
    assert payload["tutorial_completion_time_ms"] == duration_ms
    assert payload["menu_transitions"]

    record_test_event(
        "tutorial_telemetry_test_complete",
        export_path=str(exported_paths[-1]),
    )

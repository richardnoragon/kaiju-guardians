"""Performance coverage for settings menu rendering baselines."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

pytestmark = pytest.mark.performance

BASELINE_PATH = (
    Path(__file__).resolve().parents[4]
    / "reports"
    / "ux"
    / "baselines"
    / "ui_render_baseline_20251031T143637Z.json"
)


def test_settings_menu_baseline_stays_under_budget() -> None:
    """Ensure the stored baseline stays within the 60 FPS budget."""
    assert BASELINE_PATH.is_file(), f"Missing baseline file: {BASELINE_PATH}"

    baseline_data = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    assert baseline_data.get("profile") == "ux_rendering_baseline"

    settings_menu = baseline_data["presets"]["settings_menu"]["1280x720"]
    runs = settings_menu["runs"]
    assert len(runs) == baseline_data["runs"]

    summary = settings_menu["summary"]
    assert summary["avg_frame_ms"]["mean"] < 1.0
    assert summary["max_frame_ms"]["max"] <= baseline_data["budget_ms"]

    over_budget = summary["over_budget_pct"]
    assert over_budget["mean"] == pytest.approx(0.0)
    assert over_budget["max"] == pytest.approx(0.0)

    teardown_events = [
        event
        for event in settings_menu["events"]
        if event.get("name") == "settings_menu_teardown_complete"
    ]
    assert len(teardown_events) == len(runs)
    assert all(event.get("service_closed") is True for event in teardown_events)
    assert all("released_panels" in event for event in teardown_events)

    budget_ms = baseline_data["budget_ms"]
    high_res_summary = baseline_data["presets"]["settings_menu"]["1920x1080"]["summary"]
    assert high_res_summary["avg_frame_ms"]["mean"] < 3.0
    assert high_res_summary["p95_frame_ms"]["max"] <= budget_ms
    assert high_res_summary["over_budget_pct"]["max"] <= 1.0

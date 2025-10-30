from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List
from uuid import UUID, uuid4

import pytest

from kaiju_guardians.telemetry.ux import (
    ErrorRecoveryType,
    SessionTracker,
    TelemetryExporter,
    TelemetryValidationError,
    UXTelemetryCollector,
    session_metric_from_dict,
)


class DummyClock:
    def __init__(self, start: datetime) -> None:
        self._current = start

    def advance(self, minutes: int = 0, seconds: int = 0) -> None:
        self._current += timedelta(minutes=minutes, seconds=seconds)

    def now(self) -> datetime:
        return self._current


@pytest.fixture
def clock() -> DummyClock:
    return DummyClock(datetime(2025, 10, 26, 12, 0, tzinfo=timezone.utc))


@pytest.fixture
def exporter(tmp_path: Path, clock: DummyClock) -> TelemetryExporter:
    return TelemetryExporter(
        tmp_path / "telemetry",
        batch_interval_minutes=5,
        clock=clock.now,
    )


@pytest.fixture
def tracker() -> SessionTracker:
    events: List[tuple[str, UUID]] = []

    def _hook(name: str, metric):
        events.append((name, metric.session_id))

    tracker = SessionTracker(event_hook=_hook)
    tracker.events = events  # type: ignore[attr-defined]
    return tracker


@pytest.fixture
def collector(
    tracker: SessionTracker, exporter: TelemetryExporter
) -> UXTelemetryCollector:
    return UXTelemetryCollector(tracker, exporter)


def test_collector_records_session_lifecycle(
    tmp_path: Path,
    collector: UXTelemetryCollector,
    tracker: SessionTracker,
    exporter: TelemetryExporter,
    clock: DummyClock,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(
        tester_id,
        profile_id,
        system_snapshot={"cpu": "mid", "input": "controller"},
    )
    collector.record_menu_transition(
        target="settings",
        source_view="root",
        duration_ms=42,
        handled=True,
        metadata={"callback": "open_settings"},
    )
    collector.record_menu_click()
    collector.record_menu_click(count=2)
    collector.record_error_recovery(
        ErrorRecoveryType.NETWORK,
        recovery_duration_ms=1200,
    )
    collector.record_tutorial_completion(28500)
    clock.advance(minutes=6)
    metric = collector.end_session(
        duration_seconds=120,
        tutorial_completion_time_ms=30000,
        satisfaction_rating=4,
        flush=True,
    )
    # Transition auto-increments click counters plus explicit increments.
    assert metric.menu_navigation_clicks == 4
    assert len(metric.error_recovery_events) == 1
    # Ensure exporter wrote payload
    output_dir = tmp_path / "telemetry"
    files = list(output_dir.glob("session_*.json"))
    assert len(files) == 1
    payload = files[0].read_text(encoding="utf-8")
    restored = session_metric_from_dict(json.loads(payload))
    assert restored.session_id == metric.session_id
    assert restored.export_path == files[0].relative_to(output_dir).as_posix()
    assert exporter.recent_flush_paths == [files[0]]
    assert len(restored.menu_transitions) == 1
    assert restored.menu_transitions[0].target == "settings"
    assert restored.menu_transitions[0].handled is True
    # Session tracker emitted lifecycle events
    event_log = getattr(tracker, "events")
    assert event_log[0][0] == "session_started"
    assert event_log[-1][0] == "session_finished"


def test_collector_rejects_double_start(
    collector: UXTelemetryCollector, tracker: SessionTracker
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    with pytest.raises(TelemetryValidationError):
        collector.start_session(tester_id, profile_id)


def test_collector_requires_active_session(
    collector: UXTelemetryCollector,
) -> None:
    with pytest.raises(TelemetryValidationError):
        collector.record_menu_click()


def test_record_settings_change_tracks_snapshots(
    collector: UXTelemetryCollector,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    collector.record_settings_change(
        category="audio",
        attribute="master_volume",
        change_type="value",
        before_value=0.5,
        after_value=0.8,
        snapshot_before={"master_volume": 0.5},
        snapshot_after={"master_volume": 0.8},
    )
    metric = collector.active_metric
    assert metric is not None
    assert len(metric.settings_change_events) == 1
    event = metric.settings_change_events[0]
    assert event.category == "audio"
    assert event.attribute == "master_volume"
    assert event.before_value == pytest.approx(0.5)
    assert event.after_value == pytest.approx(0.8)


def test_satisfaction_prompt_records_rating(
    collector: UXTelemetryCollector,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    event = collector.record_satisfaction_prompt(
        "tutorial_complete",
        responded=True,
        response_value=5,
    )
    metric = collector.active_metric
    assert metric is not None
    assert metric.satisfaction_rating == 5
    assert len(metric.satisfaction_prompt_events) == 1
    assert metric.satisfaction_prompt_events[0] == event


def test_record_settings_change_tracks_event(
    collector: UXTelemetryCollector,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    
    collector.record_settings_change(
        category="accessibility",
        attribute="colorblind_mode",
        change_type="value",
        before_value="off",
        after_value="protanopia",
        snapshot_before={"colorblind_mode": "off", "text_scale": 100},
        snapshot_after={"colorblind_mode": "protanopia", "text_scale": 100},
    )
    
    metric = collector.active_metric
    assert metric is not None
    assert len(metric.settings_change_events) == 1
    
    event = metric.settings_change_events[0]
    assert event.category == "accessibility"
    assert event.attribute == "colorblind_mode"
    assert event.change_type == "value"
    assert event.before_value == "off"
    assert event.after_value == "protanopia"
    assert event.snapshot_before["colorblind_mode"] == "off"
    assert event.snapshot_after["colorblind_mode"] == "protanopia"


def test_accessibility_change_updates_profile_snapshot(
    collector: UXTelemetryCollector,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    
    accessibility_snapshot = {
        "colorblind_mode": "deuteranopia",
        "text_scale": 125,
        "high_contrast_mode": True,
        "motion_reduction": False,
    }
    
    collector.record_settings_change(
        category="accessibility",
        attribute="colorblind_mode",
        change_type="value",
        before_value="off",
        after_value="deuteranopia",
        snapshot_after=accessibility_snapshot,
    )
    
    metric = collector.active_metric
    assert metric is not None
    assert metric.accessibility_profile_snapshot is not None
    assert metric.accessibility_profile_snapshot["colorblind_mode"] == "deuteranopia"
    assert metric.accessibility_profile_snapshot["text_scale"] == 125


def test_non_accessibility_change_does_not_update_snapshot(
    collector: UXTelemetryCollector,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    
    collector.record_settings_change(
        category="video",
        attribute="brightness",
        change_type="value",
        before_value=1.0,
        after_value=1.2,
        snapshot_after={"brightness": 1.2, "vsync": True},
    )
    
    metric = collector.active_metric
    assert metric is not None
    assert metric.accessibility_profile_snapshot is None


def test_settings_change_serialization_roundtrip(
    tmp_path: Path,
    collector: UXTelemetryCollector,
    exporter: TelemetryExporter,
) -> None:
    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(tester_id, profile_id)
    
    collector.record_settings_change(
        category="accessibility",
        attribute="text_scale",
        change_type="value",
        before_value=100,
        after_value=150,
        snapshot_before={"text_scale": 100, "colorblind_mode": "off"},
        snapshot_after={"text_scale": 150, "colorblind_mode": "off"},
    )
    
    metric = collector.end_session(
        duration_seconds=120,
        tutorial_completion_time_ms=5000,
        satisfaction_rating=4,
    )
    
    # Load from disk
    output_dir = exporter._output_dir
    session_file = output_dir / f"session_{metric.session_id}.json"
    assert session_file.exists()
    
    with session_file.open("r") as f:
        data = json.load(f)
    
    # Verify settings change was persisted
    assert "settings_change_events" in data
    assert len(data["settings_change_events"]) == 1
    
    event_data = data["settings_change_events"][0]
    assert event_data["category"] == "accessibility"
    assert event_data["attribute"] == "text_scale"
    assert event_data["change_type"] == "value"
    assert event_data["before_value"] == 100
    assert event_data["after_value"] == 150
    
    # Verify accessibility profile snapshot
    assert data["accessibility_profile_snapshot"] is not None
    assert data["accessibility_profile_snapshot"]["text_scale"] == 150
    
    # Verify round-trip
    loaded_metric = session_metric_from_dict(data)
    assert len(loaded_metric.settings_change_events) == 1
    assert loaded_metric.settings_change_events[0].category == "accessibility"
    assert loaded_metric.accessibility_profile_snapshot is not None

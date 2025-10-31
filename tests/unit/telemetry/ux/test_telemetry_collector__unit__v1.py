from __future__ import annotations

import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List
from uuid import UUID, uuid4

import pytest

from kaiju_guardians.rendering.accessibility import AccessibilityProfileService
from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux import (
    ErrorRecoveryType,
    SessionTracker,
    TelemetryExporter,
    TelemetryValidationError,
    TextScale,
    UXSessionMetric,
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

    def _hook(name: str, metric: UXSessionMetric) -> None:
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
    assert math.isclose(float(event.before_value), 0.5, rel_tol=1e-6)
    assert math.isclose(float(event.after_value), 0.8, rel_tol=1e-6)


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


def test_collector_captures_accessibility_snapshots(
    tmp_path: Path,
    tracker: SessionTracker,
    exporter: TelemetryExporter,
) -> None:
    settings_manager = SettingsManager(settings_dir=tmp_path / "settings")
    settings_manager.load_settings()
    service = AccessibilityProfileService(settings_manager)
    collector = UXTelemetryCollector(tracker, exporter)
    collector.bind_accessibility_service(service)

    active_profile = service.get_active_profile()
    assert active_profile is not None

    tester_id = uuid4()
    collector.start_session(tester_id, active_profile.profile_id)
    metric = collector.active_metric
    assert metric is not None
    assert metric.accessibility_snapshots
    first_snapshot = metric.accessibility_snapshots[-1]

    service.update_profile(
        active_profile.profile_id,
        {"text_scale": TextScale.SCALE_150},
    )

    final_metric = collector.end_session(
        duration_seconds=60,
        tutorial_completion_time_ms=0,
        flush=False,
    )
    assert final_metric is metric
    assert len(final_metric.accessibility_snapshots) >= 2
    last_snapshot = final_metric.accessibility_snapshots[-1]
    assert last_snapshot.text_scale == TextScale.SCALE_150
    assert last_snapshot.last_updated >= first_snapshot.last_updated
    exporter.flush()

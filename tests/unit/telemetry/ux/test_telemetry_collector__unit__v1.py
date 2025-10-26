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
    collector.record_menu_click()
    collector.record_menu_click(count=2)
    collector.record_error_recovery(
        ErrorRecoveryType.NETWORK,
        recovery_duration_ms=1200,
    )
    clock.advance(minutes=6)
    metric = collector.end_session(
        duration_seconds=120,
        tutorial_completion_time_ms=30000,
        satisfaction_rating=4,
        flush=True,
    )
    assert metric.menu_navigation_clicks == 3
    assert len(metric.error_recovery_events) == 1
    # Ensure exporter wrote payload
    output_dir = tmp_path / "telemetry"
    files = list(output_dir.glob("session_*.json"))
    assert len(files) == 1
    payload = files[0].read_text(encoding="utf-8")
    restored = session_metric_from_dict(json.loads(payload))
    assert restored.session_id == metric.session_id
    assert restored.export_path == files[0].relative_to(output_dir).as_posix()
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

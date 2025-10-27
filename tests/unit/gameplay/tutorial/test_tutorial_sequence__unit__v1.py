"""Unit tests for the guided tutorial sequence orchestration."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest

from kaiju_guardians.gameplay.tutorial import TutorialSequence
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.exporter import TelemetryExporter
from kaiju_guardians.telemetry.ux.session_tracker import SessionTracker


@pytest.fixture()
def telemetry(tmp_path: Path) -> UXTelemetryCollector:
    tracker = SessionTracker()
    exporter = TelemetryExporter(tmp_path)
    return UXTelemetryCollector(tracker, exporter)


def test_tutorial_sequence_records_events_with_active_telemetry(
    telemetry: UXTelemetryCollector,
) -> None:
    telemetry.start_session(uuid4(), uuid4())
    sequence = TutorialSequence(telemetry=telemetry)

    outcome = sequence.run(lambda: True)

    assert outcome.completed is True
    assert outcome.duration_ms >= 0
    events = sequence.get_event_history()
    names = [event["name"] for event in events]
    assert names[0] == "tutorial_start"
    assert "telemetry_session_confirmed" in names
    assert names[-1] == "tutorial_completed"
    assert any("session_id" in event for event in events)


def test_tutorial_sequence_failure_records_diagnostics(
    telemetry: UXTelemetryCollector,
) -> None:
    sequence = TutorialSequence(telemetry=telemetry)

    outcome = sequence.run(lambda: False)

    assert outcome.completed is False
    events = sequence.get_event_history()
    names = [event["name"] for event in events]
    assert names[0] == "tutorial_start"
    assert "tutorial_loader_failed" in names
    assert sequence.attempts == 1

    telemetry.start_session(uuid4(), uuid4())
    outcome_retry = sequence.run(lambda: True)

    assert outcome_retry.completed is True
    names_retry = [event["name"] for event in sequence.get_event_history()]
    assert "tutorial_restart" in names_retry
    assert names_retry[-1] == "tutorial_completed"

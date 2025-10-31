"""Verify DI registrations for settings and telemetry services."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from kaiju_guardians.core.dependency_injection.master_container import (
    MasterContainer,
)
from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.exporter import TelemetryExporter
from kaiju_guardians.telemetry.ux.session_tracker import SessionTracker


def test_master_container_registers_settings_and_telemetry_services() -> None:
    container = MasterContainer()

    settings_manager = container.resolve(SettingsManager)
    tracker = container.resolve(SessionTracker)
    exporter = container.resolve(TelemetryExporter)
    collector = container.resolve(UXTelemetryCollector)

    assert settings_manager is container.resolve(SettingsManager)
    assert tracker is container.resolve(SessionTracker)
    assert exporter is container.resolve(TelemetryExporter)
    assert collector is container.resolve(UXTelemetryCollector)

    event_names = [event["name"] for event in settings_manager.get_event_history()]
    assert "listener_added" in event_names

    telemetry_dir = Path("reports") / "ux" / "telemetry"
    assert telemetry_dir.exists()

    session = tracker.create_session(uuid4(), uuid4())
    tracker.finalise_session(
        session,
        duration_seconds=5,
        tutorial_completion_time_ms=1000,
    )

    collector.start_session(uuid4(), uuid4(), system_snapshot={})
    collector.record_menu_click()
    collector.end_session(
        duration_seconds=8,
        tutorial_completion_time_ms=2500,
        flush=True,
    )

    session_files = list(telemetry_dir.glob("session_*.json"))
    assert session_files

    for artifact in session_files:
        artifact.unlink()

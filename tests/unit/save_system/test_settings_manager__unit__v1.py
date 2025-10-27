"""Unit tests for SettingsManager persistence and recovery."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, cast

import pytest

from kaiju_guardians.save_system.settings_manager import (
    SettingsEvent,
    SettingsManager,
)


def _read_json(path: Path) -> Dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        return cast(Dict[str, Any], json.load(handle))


def test_save_and_load_round_trip_persists_checksum(tmp_path: Path) -> None:
    manager = SettingsManager(settings_dir=tmp_path)

    profile = manager.load_settings()
    profile.audio.master_volume = 0.42

    assert manager.save_settings(profile)

    debug_info = manager.export_for_debugging()
    assert debug_info["profile"]["checksum"]
    assert any(event["name"] == "save_completed" for event in debug_info["events"])

    reloaded = SettingsManager(settings_dir=tmp_path)
    loaded_profile = reloaded.load_settings()

    assert loaded_profile.audio.master_volume == pytest.approx(0.42)
    assert loaded_profile.checksum

    reload_debug = reloaded.export_for_debugging()
    assert any(event["name"] == "load_completed" for event in reload_debug["events"])


def test_change_listener_receives_events(tmp_path: Path) -> None:
    manager = SettingsManager(settings_dir=tmp_path)
    _ = manager.load_settings()

    received_events: List[str] = []

    def _listener(event: SettingsEvent) -> None:
        received_events.append(event.name)
        assert "profile" in event.details

    listener_id = manager.add_change_listener(_listener)

    profile = manager.load_settings()
    profile.video.brightness = 1.2

    assert manager.save_settings(profile, source="test_listener")
    assert "save_completed" in received_events

    manager.remove_change_listener(listener_id)
    remove_events = manager.get_event_history()
    assert remove_events[-1]["name"] == "listener_removed"


def test_load_detects_corruption_and_restores_from_backup(
    tmp_path: Path,
) -> None:
    manager = SettingsManager(settings_dir=tmp_path)

    profile = manager.load_settings()
    profile.audio.master_volume = 0.55
    assert manager.save_settings(profile)

    profile.audio.master_volume = 0.65
    assert manager.save_settings(profile)

    corrupted_payload = _read_json(manager.settings_path)
    corrupted_payload["audio"]["master_volume"] = 0.1
    manager.settings_path.write_text(
        json.dumps(corrupted_payload, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    restored = manager.load_settings()
    assert restored.audio.master_volume == pytest.approx(0.55)

    debug_info = manager.export_for_debugging()
    event_names = [event["name"] for event in debug_info["events"]]
    assert "load_checksum_mismatch" in event_names
    assert "backup_restore_success" in event_names

    on_disk = _read_json(manager.settings_path)
    assert on_disk["audio"]["master_volume"] == pytest.approx(0.55)

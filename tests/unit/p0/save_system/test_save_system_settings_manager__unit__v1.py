#!/usr/bin/env python3
"""Unit coverage for the settings persistence manager."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from kaiju_guardians.save_system.settings_manager import SettingsManager


def test_load_settings_returns_defaults_when_file_missing(
    tmp_path: Path,
) -> None:
    manager = SettingsManager(settings_dir=tmp_path)

    profile = manager.load_settings()

    assert profile.audio.master_volume == pytest.approx(0.8)
    assert manager.settings_path.exists() is False


def test_save_settings_persists_payload_and_backup(tmp_path: Path) -> None:
    manager = SettingsManager(settings_dir=tmp_path)
    profile = manager.load_settings()
    profile.audio.master_volume = 0.9
    profile.video.resolution_width = 1920
    profile.video.resolution_height = 1080

    assert manager.save_settings(profile)
    assert manager.settings_path.exists()
    saved = json.loads(manager.settings_path.read_text(encoding="utf-8"))
    assert saved["audio"]["master_volume"] == pytest.approx(0.9)

    # Second save should create a backup file.
    profile.audio.master_volume = 0.7
    assert manager.save_settings(profile)
    assert manager.backup_path.exists()


def test_validate_settings_flags_out_of_range_values(tmp_path: Path) -> None:
    manager = SettingsManager(settings_dir=tmp_path)
    profile = manager.load_settings()
    profile.audio.master_volume = 1.5

    result = manager.validate_settings(profile)

    assert result.is_valid is False
    assert any("Audio master_volume" in message for message in result.errors)
    assert manager.save_settings(profile) is False


def test_reset_category_restores_defaults(tmp_path: Path) -> None:
    manager = SettingsManager(settings_dir=tmp_path)
    profile = manager.load_settings()
    profile.accessibility.text_scale = 200
    assert manager.save_settings(profile)

    profile.accessibility.text_scale = 150
    assert manager.save_settings(profile)

    refreshed = manager.reset_to_defaults("accessibility")
    assert refreshed.accessibility.text_scale == 100

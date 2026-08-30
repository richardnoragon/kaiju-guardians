"""Unit coverage for the accessibility profile service."""

from __future__ import annotations

from uuid import uuid4

from kaiju_guardians.rendering.accessibility.models import (
    InputModality,
    merge_profile_defaults,
)
from kaiju_guardians.rendering.accessibility.profile_service import (
    AccessibilityProfileService,
    ProfileServiceEvent,
)
from kaiju_guardians.save_system.settings_manager import SettingsManager


def test_profile_lifecycle_persists_and_records_events(tmp_path) -> None:
    settings_dir = tmp_path / "settings"
    manager = SettingsManager(settings_dir=settings_dir)
    manager.load_settings()

    tester_id = uuid4()
    captured_events: list[ProfileServiceEvent] = []

    with AccessibilityProfileService(
        manager,
        default_tester_id=tester_id,
        event_logger=captured_events.append,
    ) as service:
        # Create and activate a profile.
        new_profile = merge_profile_defaults(
            tester_id,
            {
                "colorblind_mode": "tritanopia",
                "text_scale": 150,
                "input_modality": InputModality.KEYBOARD,
            },
        )
        created = service.create_profile(new_profile, activate=True)

        persisted_after_create = manager.load_settings()
        assert persisted_after_create.accessibility.colorblind_mode == "tritanopia"

        # Update active profile and confirm persistence.
        service.update_profile(created.profile_id, {"text_scale": 200})
        persisted_after_update = manager.load_settings()
        assert persisted_after_update.accessibility.text_scale == 200

        # Delete the active profile and verify active state clears.
        assert service.delete_profile(created.profile_id) is True
        assert service.get_active_profile() is None

        # Activate the seeded profile to ensure recovery works.
        remaining = [
            profile
            for profile in service.list_profiles()
            if profile.profile_id != created.profile_id
        ]
        assert remaining
        service.set_active_profile(remaining[0].profile_id)
        seeded_settings = manager.load_settings()
        assert seeded_settings.accessibility.colorblind_mode in {
            "off",
            "protanopia",
            "deuteranopia",
            "tritanopia",
            "monochrome",
        }

        history_names = [entry["name"] for entry in service.get_event_history()]
        assert "profile_created" in history_names
        assert "profile_activated" in history_names
        assert "profile_updated" in history_names
        assert "profile_deleted" in history_names
        assert "active_profile_cleared" in history_names
        assert "settings_synced" in history_names

        exported = service.export_profiles()
        assert exported

    captured_names = [event.name for event in captured_events]
    assert "listener_removed" in captured_names

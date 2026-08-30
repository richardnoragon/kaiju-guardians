"""Unit tests for input modality detector."""

from __future__ import annotations

from types import SimpleNamespace

from kaiju_guardians.core.input.modality_detector import InputModalityDetector
from kaiju_guardians.telemetry.ux.models import InputModality


def _event(name: str) -> SimpleNamespace:
    return SimpleNamespace(type=name)


def test_keyboard_and_controller_events_toggle_modality() -> None:
    events = []
    detector = InputModalityDetector(event_logger=events.append)

    detector.process_event(_event("KEYDOWN"))
    assert detector.get_active_modality() == InputModality.KEYBOARD
    detector.process_event(_event("JOYBUTTONDOWN"))
    modality = detector.get_active_modality()
    assert modality in {InputModality.CONTROLLER, InputModality.MIXED}

    history_names = [entry["name"] for entry in detector.get_event_history()]
    assert "modality_changed" in history_names
    assert events[0].name in {"modality_changed", "modality_observed"}


def test_mixed_modality_window() -> None:
    detector = InputModalityDetector(mix_window_seconds=5.0)
    detector.process_event(_event("KEYDOWN"))
    detector.process_event(_event("JOYBUTTONDOWN"))
    assert detector.get_active_modality() == InputModality.MIXED

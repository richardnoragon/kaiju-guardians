"""Unit tests for motion controller."""

from __future__ import annotations

from kaiju_guardians.rendering.motion_controller import MotionController
from kaiju_guardians.telemetry.ux.models import MotionReductionLevel


def test_motion_controller_scales_values_and_records_events() -> None:
    events = []
    controller = MotionController(event_logger=events.append)

    controller.set_level(MotionReductionLevel.REDUCED)
    scaled = controller.apply_scalar(10.0)
    assert scaled == 6.0

    controller.set_level(MotionReductionLevel.MINIMAL)
    scaled = controller.apply_scalar(10.0)
    assert scaled == 3.5

    history = controller.get_event_history()
    names = [entry["name"] for entry in history]
    assert "controller_initialized" in names
    assert "level_changed" in names
    assert events[-1].name == "motion_applied"


def test_listener_notified_on_level_change() -> None:
    notifications = []
    controller = MotionController()

    token = controller.add_listener(lambda level: notifications.append(level))
    controller.set_level(MotionReductionLevel.MINIMAL)

    assert notifications[-1] == MotionReductionLevel.MINIMAL
    assert controller.remove_listener(token) is True
    assert controller.remove_listener(token) is False

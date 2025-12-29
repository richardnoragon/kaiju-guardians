"""Unit coverage for the debug overlay HUD."""

from __future__ import annotations

import os
from typing import Iterator

import pytest

from kaiju_guardians.ui.hud.debug_overlay import (
    K_F9,
    KEYDOWN,
    DebugOverlay,
)
from kaiju_guardians.utils.pygame_compat import pygame


@pytest.fixture(scope="module", autouse=True)
def _setup_pygame() -> Iterator[None]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((320, 240))
    yield
    getattr(display, "quit")()
    getattr(pygame, "quit")()


def test_overlay_toggles_with_f9() -> None:
    overlay = DebugOverlay()
    assert overlay.visible is False

    toggle_event = pygame.event.Event(KEYDOWN, {"key": K_F9})
    handled = overlay.handle_event(toggle_event)

    assert handled is True
    assert overlay.visible is True

    history = overlay.get_event_history()
    assert history[-1]["name"] == "overlay_toggled"
    assert history[-1]["visible"] is True


def test_overlay_render_draws_metrics() -> None:
    metrics = {
        "fps": 58.5,
        "frame_ms": 17.1,
        "latency_avg_ms": 6.3,
        "latency_peak_ms": 9.8,
    }
    overlay = DebugOverlay(metrics_provider=lambda: metrics)
    overlay.toggle()
    surface = pygame.Surface((320, 240))

    overlay.update(0.016)
    overlay.render(surface)

    computed = overlay.get_overlay_metrics()
    assert computed["fps"] == pytest.approx(58.5, rel=1e-3)
    assert computed["latency_peak_ms"] == pytest.approx(9.8, rel=1e-3)


def test_input_event_records_latency() -> None:
    overlay = DebugOverlay()
    overlay.toggle()
    surface = pygame.Surface((320, 240))

    overlay.update(0.016)
    overlay.handle_event(pygame.event.Event(KEYDOWN, {"key": pygame.K_SPACE}))
    overlay.update(0.016)
    overlay.render(surface)

    metrics = overlay.get_overlay_metrics()
    assert metrics["latency_avg_ms"] >= 0.0


def test_accessibility_info_default_values() -> None:
    """Test WCAG 4.1.2 compliance: Name, Role, Value (Level A)."""
    overlay = DebugOverlay()

    # Verify default accessibility attributes
    assert overlay.accessible_name == "Debug Overlay Panel"
    assert overlay.accessible_role == "region"
    assert "debug information overlay" in overlay.accessible_description.lower()

    # Verify get_accessibility_info method
    info = overlay.get_accessibility_info()
    assert info["name"] == "Debug Overlay Panel"
    assert info["role"] == "region"
    assert info["hidden"] is True  # Overlay starts hidden
    assert info["aria-live"] == "polite"
    assert info["aria-atomic"] is True
    assert info["metrics"] is None  # No metrics when hidden


def test_accessibility_info_when_visible() -> None:
    """Test accessibility info includes metrics when overlay is visible."""
    metrics = {"fps": 60.0, "frame_ms": 16.67}
    overlay = DebugOverlay(metrics_provider=lambda: metrics)
    overlay.toggle()  # Make visible

    info = overlay.get_accessibility_info()
    assert info["hidden"] is False
    assert info["metrics"] is not None
    assert info["metrics"]["fps"] == pytest.approx(60.0, rel=1e-3)


def test_accessibility_name_override() -> None:
    """Test custom accessibility attributes can be provided."""
    overlay = DebugOverlay(
        accessible_name="Custom Debug Panel",
        accessible_description="Custom description for testing",
    )

    assert overlay.accessible_name == "Custom Debug Panel"
    assert overlay.accessible_description == "Custom description for testing"

    info = overlay.get_accessibility_info()
    assert info["name"] == "Custom Debug Panel"
    assert info["description"] == "Custom description for testing"

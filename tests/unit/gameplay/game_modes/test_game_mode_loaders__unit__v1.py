"""Unit tests for gameplay.game_modes.loaders."""

from __future__ import annotations

import os
from typing import Dict, Iterator, List

import pytest

from kaiju_guardians.gameplay.game_modes.loaders import (
    arcade_mode_loader,
    clear_event_history,
    configure_runtime_factory,
    get_event_history,
    open_settings_panel,
    quit_to_desktop,
    register_loader,
    reset_runtime_factory,
    story_mode_loader,
    tutorial_sequence_loader,
    unregister_loader,
)
from kaiju_guardians.utils.pygame_compat import pygame


@pytest.fixture(scope="module", autouse=True)
def _pygame_bootstrap() -> Iterator[None]:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((320, 240))
    yield
    getattr(display, "quit")()
    getattr(pygame, "quit")()


@pytest.fixture(autouse=True)
def _reset_loader_state() -> Iterator[None]:
    clear_event_history()
    reset_runtime_factory()
    for name in ("story", "arcade", "settings", "tutorial", "quit"):
        unregister_loader(name)
    yield
    clear_event_history()
    reset_runtime_factory()
    for name in ("story", "arcade", "settings", "tutorial", "quit"):
        unregister_loader(name)


def _event_names() -> List[str]:
    return [entry["name"] for entry in get_event_history()]


class RuntimeProbe:
    def __init__(self, results: Dict[str, bool]) -> None:
        self.results = results
        self.calls: List[str] = []

    def launch_story_mode(self) -> bool:
        self.calls.append("story")
        return self.results.get("story", False)

    def launch_arcade_mode(self) -> bool:
        self.calls.append("arcade")
        return self.results.get("arcade", False)

    def launch_tutorial(self) -> bool:
        self.calls.append("tutorial")
        return self.results.get("tutorial", False)

    def open_settings_menu(self) -> bool:
        self.calls.append("settings")
        return self.results.get("settings", False)


@pytest.fixture()
def runtime_probe() -> Iterator[RuntimeProbe]:
    probe = RuntimeProbe(
        {
            "story": True,
            "arcade": True,
            "tutorial": True,
            "settings": True,
        }
    )
    configure_runtime_factory(lambda: probe)
    yield probe
    reset_runtime_factory()


def test_override_loader_executes_registered_callable() -> None:
    called: List[str] = []

    def custom_story() -> bool:
        called.append("story")
        return True

    register_loader("story", custom_story)
    clear_event_history()

    handled = story_mode_loader()

    assert handled is True
    assert called == ["story"]
    assert _event_names() == ["loader_invoked", "loader_completed"]


def test_default_story_loader_uses_runtime(
    runtime_probe: RuntimeProbe,
) -> None:
    handled = story_mode_loader()
    assert handled is True
    assert runtime_probe.calls == ["story"]
    assert _event_names() == ["loader_invoked", "loader_completed"]


def test_default_arcade_loader_uses_runtime(
    runtime_probe: RuntimeProbe,
) -> None:
    clear_event_history()

    handled = arcade_mode_loader()

    assert handled is True
    assert runtime_probe.calls == ["arcade"]
    assert _event_names() == ["loader_invoked", "loader_completed"]


def test_default_tutorial_loader_uses_runtime(
    runtime_probe: RuntimeProbe,
) -> None:
    clear_event_history()

    handled = tutorial_sequence_loader()

    assert handled is True
    assert runtime_probe.calls == ["tutorial"]
    assert _event_names() == ["loader_invoked", "loader_completed"]


def test_default_settings_loader_uses_runtime(
    runtime_probe: RuntimeProbe,
) -> None:
    clear_event_history()

    handled = open_settings_panel()

    assert handled is True
    assert runtime_probe.calls == ["settings"]
    assert _event_names() == ["loader_invoked", "loader_completed"]


def test_runtime_instance_cached_between_loaders(
    runtime_probe: RuntimeProbe,
) -> None:
    clear_event_history()

    story_mode_loader()
    arcade_mode_loader()
    tutorial_sequence_loader()

    assert runtime_probe.calls == ["story", "arcade", "tutorial"]


def test_quit_loader_posts_event_and_returns_true(monkeypatch) -> None:
    posted: List[int] = []

    def fake_post(event: object) -> None:
        posted.append(getattr(event, "type", None))

    monkeypatch.setattr(pygame.event, "post", fake_post)
    clear_event_history()

    handled = quit_to_desktop()

    assert handled is True
    assert posted  # ensures an event was attempted
    assert _event_names() == ["loader_invoked", "loader_completed"]


def test_loader_failure_records_error(monkeypatch) -> None:
    def breaking_loader() -> bool:
        raise RuntimeError("boom")

    register_loader("story", breaking_loader)
    clear_event_history()

    handled = story_mode_loader()

    assert handled is False
    assert _event_names() == ["loader_invoked", "loader_failed"]
    assert get_event_history()[-1]["error"] == "boom"

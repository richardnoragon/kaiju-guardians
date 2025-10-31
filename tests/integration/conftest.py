"""Shared fixtures for UX integration suites."""

from __future__ import annotations

import os
from typing import Iterator

import pytest

from kaiju_guardians.utils.pygame_compat import pygame


@pytest.fixture(scope="module")
def pygame_headless_display() -> Iterator[None]:
    """Initialise a headless pygame display for UI-driven tests."""

    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    getattr(pygame, "init")()
    display = pygame.display
    getattr(display, "init")()
    getattr(display, "set_mode")((1280, 720))
    try:
        yield
    finally:
        getattr(display, "quit")()
        getattr(pygame, "quit")()


@pytest.fixture(scope="module")
def _pygame_headless_display(
    pygame_headless_display: Iterator[None],
) -> Iterator[None]:
    """Backwards-compatible alias for legacy test fixture name."""

    yield pygame_headless_display

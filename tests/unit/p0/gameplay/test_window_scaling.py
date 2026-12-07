"""Pointer mapping must match the integer letterboxed render rectangle."""

import pygame
import pytest

from kaiju_guardians.gameplay.first_playable import _canvas_point


@pytest.mark.parametrize(
    "size",
    [(320, 240), (960, 540), (1280, 720), (1920, 1080), (1001, 701), (701, 1001)],
)
def test_letterbox_pointer_edges(size):
    screen = pygame.Surface(size)
    scale = min(size[0] / 960, size[1] / 540)
    image = pygame.Rect(0, 0, max(1, int(960 * scale)), max(1, int(540 * scale)))
    image.center = screen.get_rect().center
    assert _canvas_point(screen, image.topleft) == (0, 0)
    assert _canvas_point(screen, (image.left - 1, image.top)) is None
    assert _canvas_point(screen, (image.left, image.top - 1)) is None
    assert _canvas_point(screen, (image.right, image.top)) is None
    assert _canvas_point(screen, (image.left, image.bottom)) is None
    assert _canvas_point(screen, (image.right - 1, image.bottom - 1)) is not None

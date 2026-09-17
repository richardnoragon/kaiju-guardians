"""Exercise packaged artwork and gameplay animation with real pygame surfaces."""

import pytest

from kaiju_guardians.gameplay.first_playable import Encounter
from kaiju_guardians.gameplay.guardian_sprites import ROWS, _frames, draw_guardian


def test_movement_updates_animation_and_keeps_facing_when_stopped():
    game = Encounter()
    player = game.players[0]
    game.update_player(player, 0.1, (-1, 0, False))
    assert player.moving and player.facing_left
    assert player.animation_time == pytest.approx(0.1)
    game.update_player(player, 0.1, (0, 0, False))
    assert not player.moving
    assert player.facing_left


@pytest.mark.parametrize("role", ["Godzilla", "Kong", "Suko"])
def test_packaged_frames_render_transparently_and_mirror(role):
    import pygame as pg

    frames = _frames(pg, role, 80, False)
    mirrored = _frames(pg, role, 80, True)
    assert len(frames) == 16
    for frame, mirror in zip(frames, mirrored):
        assert frame.get_at((0, 0)).a == 0
        assert frame.get_bounding_rect().width > 20
        assert pg.image.tobytes(mirror, "RGBA") == pg.image.tobytes(
            pg.transform.flip(frame, True, False), "RGBA"
        )
    target = pg.Surface((100, 100), pg.SRCALPHA)
    for state in ROWS:
        assert draw_guardian(target, pg, role, (50, 50), state=state, elapsed=0.16)
    assert target.get_bounding_rect().width > 20
    # Fallen rendering must not mutate the shared cached frame.
    before = pg.image.tobytes(frames[-1], "RGBA")
    draw_guardian(target, pg, role, (50, 50), fallen=True)
    assert pg.image.tobytes(frames[-1], "RGBA") == before

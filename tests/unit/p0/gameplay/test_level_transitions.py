"""Campaign transitions pause gameplay, preserve progress, and respect mute."""

from unittest.mock import Mock

import pygame
import pytest

import kaiju_guardians.gameplay.first_playable as playable
from kaiju_guardians.gameplay.level_transitions import (
    LevelTransition,
    TransitionAudio,
    transition_samples,
)
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore


@pytest.fixture
def scene(tmp_path):
    pygame.init()
    screen = pygame.display.set_mode((960, 540))
    session = playable.FirstPlayableSession(
        ProfileStore(tmp_path), ProfileScreen(), phase="playing"
    )
    session.encounter.story_seen.add("verdant")
    yield session, screen, pygame.font.Font(None, 48), pygame.font.Font(None, 28)
    session.transition_audio.stop(pygame)
    session.combat_audio.stop()
    session.cutscene_audio.stop()
    pygame.quit()


@pytest.mark.parametrize("mouse", [False, True])
def test_advance_plays_once_and_preserves_progress(scene, mouse):
    session, screen, title, body = scene
    old = session.encounter
    old.status = "won"
    old.rewards.add("souvenir")
    old.players[2].active = True
    session.transition_audio.play = Mock()
    event = (
        pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(700, 390))
        if mouse
        else pygame.event.Event(pygame.KEYDOWN, key=pygame.K_n)
    )
    session.handle_event(event, screen)
    assert session.phase == "transition"
    assert session.encounter is old
    session.handle_event(event, screen)
    session.transition_audio.play.assert_called_once_with(
        pygame, "advance", muted=False
    )
    clock = old.combat.clock
    session.draw(screen, pygame, title, body, 0.5)
    assert old.combat.clock == clock
    session.draw(screen, pygame, title, body, 2)
    assert session.phase == "playing"
    assert session.encounter.level == 2
    assert "souvenir" in session.encounter.rewards
    assert 1 in session.encounter.upgrades.cleared
    assert session.encounter.players[2].active


def test_defeat_plays_once_then_allows_replay(scene):
    session, screen, title, body = scene
    session.transition_audio.play = Mock()
    for player in session.encounter.players:
        player.health = 0
    session.draw(screen, pygame, title, body, 0.01)
    assert session.transition.kind == "defeat"
    assert session.encounter.status == "lost"
    session.draw(screen, pygame, title, body, 2)
    session.draw(screen, pygame, title, body, 0.01)
    session.transition_audio.play.assert_called_once_with(pygame, "defeat", muted=False)
    assert session.phase == "playing"
    session.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r), screen)
    assert session.encounter.status == "playing"
    assert session.encounter.players[0].alive


def test_transition_skip_mute_and_reduced_motion(scene):
    session, screen, title, body = scene
    session.encounter.status = "won"
    session.combat_audio.muted = True
    session._advance_level()
    assert session.transition_audio.channel is None
    session.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h), screen)
    assert session.reduced_motion
    session.draw(screen, pygame, title, body, 0.2)
    session.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F6), screen)
    assert session.transition is None
    assert session.encounter.level == 2


def test_final_zone_and_unfinished_zone_do_not_advance(scene):
    session, *_ = scene
    session._advance_level()
    assert session.transition is None
    session.encounter.level = 7
    session.encounter.status = "won"
    session._advance_level()
    assert session.transition is None


@pytest.mark.parametrize("kind", ["advance", "defeat"])
def test_transition_audio_and_animation_with_real_pygame(scene, kind):
    _, screen, title, body = scene
    audio = TransitionAudio()
    try:
        audio.play(pygame, kind)
        assert audio.channel is not None and audio.channel.get_busy()
        transition = LevelTransition(kind, "Crystal Caverns")
        frames = []
        for dt in (0, 0.6, 0.6):
            transition.update(dt)
            screen.fill((0, 0, 0))
            transition.draw(screen, pygame, title, body)
            frames.append(pygame.image.tobytes(screen, "RGB"))
        assert len(set(frames)) == 3
        audio.stop(pygame)
        assert audio.channel is None
        audio.play(pygame, kind, muted=True)
        assert audio.channel is None
        pygame.mixer.quit()
        audio.play(pygame, kind)
        assert audio.channel is None
    finally:
        audio.stop(pygame)


def test_outcome_cues_are_distinct_and_fade_out():
    rising = transition_samples("advance", 22050, 1)
    falling = transition_samples("defeat", 22050, 1)
    assert rising != falling
    for samples in (rising, falling):
        assert len(samples) == 35280
        assert max(abs(value) for value in samples) > 1000
        assert abs(samples[-1]) < 5

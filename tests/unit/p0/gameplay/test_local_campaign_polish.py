"""Regressions for local input, progress guidance, and sound feedback."""

from collections import deque

import pygame
import pytest

import kaiju_guardians.gameplay.first_playable as playable
from kaiju_guardians.gameplay.combat_audio import CombatAudio, SoundEvent
from kaiju_guardians.gameplay.first_playable_content import ROLES
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore
from kaiju_guardians.gameplay.training_nexus import TrainingNexus, draw_training


@pytest.fixture
def session(tmp_path):
    return playable.FirstPlayableSession(ProfileStore(tmp_path), ProfileScreen())


def test_restart_earlier_zone_preserves_unlocked_map_and_party(session):
    session.encounter = playable.Encounter.with_party(list(ROLES), 3, 2)
    session.encounter.unlocked_level = 7
    session.encounter.upgrades.cleared = set(range(1, 8))
    session.encounter.rewards.add("campaign souvenir")
    session.encounter.players[1].active = False
    session.encounter.players[0].health = 0
    session._game_key(pygame.K_r)
    assert session.encounter.level == 2
    assert session.encounter.unlocked_level == 7
    assert session.encounter.upgrades.cleared == set(range(1, 8))
    assert "campaign souvenir" in session.encounter.rewards
    assert [p.active for p in session.encounter.players] == [True, False, True]
    assert session.encounter.players[0].health > 0


def test_typing_v_in_profile_does_not_toggle_sound(session):
    session.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_v), None)
    session.handle_event(pygame.event.Event(pygame.TEXTINPUT, text="v"), None)
    assert session.profile.username == "v"
    assert not session.combat_audio.muted
    assert not session.cutscene_audio.muted


def test_sound_toggle_gives_in_game_feedback_and_mutes_both_channels(session):
    session.phase = "playing"
    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_v)
    session.handle_event(event, None)
    assert session.combat_audio.muted and session.cutscene_audio.muted
    assert session.encounter.combat.notice == "Sound off"
    session.handle_event(event, None)
    assert not session.combat_audio.muted and not session.cutscene_audio.muted
    assert session.encounter.combat.notice == "Sound on"


class RecordingFont:
    def __init__(self):
        self.text = []

    def render(self, text, *_args):
        self.text.append(text)
        return pygame.Surface((1, 1))


@pytest.mark.parametrize(
    "notice, expected",
    [
        ("Sound off", "Sound off"),
        (
            "Could not save training: disk full. Press F to retry.",
            "Training save failed. F: retry",
        ),
    ],
)
def test_training_distinguishes_sound_feedback_from_save_errors(notice, expected):
    font = RecordingFont()
    draw_training(
        pygame.Surface((960, 540)),
        TrainingNexus(playable.Encounter()),
        pygame,
        font,
        notice=notice,
    )
    assert expected in font.text
    if notice == "Sound off":
        assert not any("save failed" in text for text in font.text)


@pytest.mark.parametrize(
    "remaining, crystals, expected",
    [
        (1, 1, "Defeat the remaining foes: 1"),
        (0, 1, "Collect the remaining crystals: 1"),
        (0, 0, "Move any living guardian into the exit beacon"),
    ],
)
def test_completed_chambers_guide_player_to_remaining_objectives(
    monkeypatch, remaining, crystals, expected
):
    game = playable.Encounter.with_party(list(ROLES), 1, 1)
    game.objective.complete = True
    for enemy in game.enemies:
        enemy.health = 0
        enemy.alive = False
    if remaining:
        survivor = next(e for e in game.enemies if not e.boss)
        survivor.health = 1
        survivor.alive = True
    game.crystals = game.crystals[:crystals]
    text = []
    monkeypatch.setattr(
        playable, "_put_text", lambda _s, _f, value, *_args: text.append(value)
    )
    pygame.font.init()
    try:
        playable._draw_zone_objective(
            pygame.Surface((960, 540)), game, pygame, pygame.font.Font(None, 28)
        )
    finally:
        pygame.font.quit()
    assert any(expected in line for line in text)
    assert not any("miniboss" in line for line in text)


def test_unavailable_combat_cues_do_not_block_later_valid_cues():
    pygame.mixer.init()
    audio = CombatAudio()
    audio.manifest = {"broken": "absent.wav", "valid": ""}
    # Use a real packaged cue for the sound following the unavailable ones.
    import json
    from kaiju_guardians.gameplay.combat_audio import SOUND_DIR

    audio.manifest["valid"] = next(
        iter(json.loads((SOUND_DIR / "manifest.json").read_text()).values())
    )
    events = deque([SoundEvent("unknown"), SoundEvent("broken"), SoundEvent("valid")])
    try:
        audio.play_pending(pygame, events)
        assert not events
        assert "valid" in audio.cache
        assert any(channel.get_busy() for channel in audio.channels)
    finally:
        audio.stop()
        pygame.mixer.quit()

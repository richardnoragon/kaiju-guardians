"""Five-zone objectives, cinematic triggers, and bundled spoken narration."""

import wave
from pathlib import Path
from types import SimpleNamespace

from kaiju_guardians.gameplay.cutscene_content import CUTSCENES
from kaiju_guardians.gameplay.cutscenes import (
    CutsceneAudio,
    CutscenePlayer,
    synthesized_cue,
    wrapped_lines,
)
from kaiju_guardians.gameplay.first_playable import Encounter, FirstPlayableSession
from kaiju_guardians.gameplay.first_playable_content import LEVELS, ROLES
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore


def test_campaign_has_seven_documented_zones():
    assert [layout.name for layout in LEVELS] == [
        "TEMPLE OF TITANS",
        "CRYSTAL CAVERNS",
        "SUKO’S TUNNEL RUN",
        "COASTAL CITY",
        "VOLCANIC RIDGE",
        "TITAN ARENA",
        "SKY RIFT",
    ]


def test_flamebound_cutscene_requires_final_hit_and_fires_once():
    game = Encounter.with_party(list(ROLES), 1, 3)
    game.objective.complete = True
    game.objective.exposure = 12
    boss = game.enemies[-1]
    game.damage_enemy(boss, 3)
    assert "ashen" not in game.story_events
    game.damage_enemy(boss, 1)
    assert game.story_events == ["ashen"]
    game.damage_enemy(boss, 1)
    assert game.story_events == ["ashen"]


def test_narration_waits_for_input_and_reduced_motion_freezes_animation():
    player = CutscenePlayer.open("verdant")
    for _ in range(100):
        player.update(10)
    assert player.line == 0
    assert not player.finished
    player.reduced_motion = True
    before = player.elapsed
    player.update(1)
    assert player.elapsed == before
    for _ in player.scene.lines:
        player.advance()
    assert player.finished


def test_entry_queues_once_and_replay_queues_again(tmp_path):
    session = FirstPlayableSession(
        ProfileStore(tmp_path), ProfileScreen(), phase="playing"
    )
    session._queue_zone_entry()
    session._queue_zone_entry()
    assert session.encounter.story_events == ["verdant"]
    session.encounter = Encounter.with_party(list(ROLES), 1, 7)
    session._queue_zone_entry()
    assert session.encounter.story_events == ["rift"]


def test_every_subtitle_has_a_nonempty_bundled_voice_clip():
    import kaiju_guardians.gameplay.cutscenes as module

    directory = Path(module.__file__).with_name("narration")
    for key, scene in CUTSCENES.items():
        for index in range(len(scene.lines)):
            with wave.open(str(directory / f"{key}_{index}.wav")) as clip:
                assert clip.getnchannels() == 1
                assert clip.getsampwidth() == 2
                assert clip.getnframes() > clip.getframerate()
                assert any(clip.readframes(clip.getnframes()))


def test_audio_stops_old_voice_on_line_change_mute_and_skip():
    class Channel:
        stopped = False

        def stop(self):
            self.stopped = True

    class Sound:
        def __init__(self, *args, **kwargs):
            pass

        def play(self):
            return Channel()

    pg = SimpleNamespace(
        mixer=SimpleNamespace(get_init=lambda: (1000, -16, 2), Sound=Sound),
        error=RuntimeError,
    )
    audio = CutsceneAudio()
    audio.play(pg, CUTSCENES["verdant"])
    first_voice = audio.voice_channel
    audio.play_line(pg, CUTSCENES["verdant"], 1)
    assert first_voice.stopped
    second_voice = audio.voice_channel
    audio.muted = True
    audio.play(pg, CUTSCENES["verdant"], 1)
    assert second_voice.stopped
    assert audio.voice_channel is None
    assert audio.channel is None
    audio.play(None, CUTSCENES["verdant"])


def test_subtitles_wrap_without_dropping_words_and_cue_is_quiet():
    font = SimpleNamespace(size=lambda text: (len(text) * 14, 28))
    for scene in CUTSCENES.values():
        for line in scene.lines:
            wrapped = wrapped_lines(line, font, 900)
            assert " ".join(wrapped) == line
            assert len(wrapped) <= 2
            assert all(font.size(text)[0] <= 900 for text in wrapped)
        samples = synthesized_cue(scene, 1000, 2)
        assert len(samples) == 8000
        assert max(abs(value) for value in samples) < 6000

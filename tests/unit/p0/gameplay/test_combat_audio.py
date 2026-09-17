"""Combat events must describe actual actions and play packaged, distinct cues."""

import hashlib
import json
import wave
from collections import deque
from types import SimpleNamespace

from kaiju_guardians.gameplay.combat_audio import SOUND_DIR, CombatAudio, SoundEvent
from kaiju_guardians.gameplay.first_playable import Encounter, Enemy
from kaiju_guardians.gameplay.guardian_content import ABILITIES


def test_every_successful_ability_has_its_own_cue_and_rejected_casts_are_silent():
    manifest = json.loads((SOUND_DIR / "manifest.json").read_text())
    for role, abilities in ABILITIES.items():
        for slot, ability in enumerate(abilities):
            game = Encounter.with_party(list(ABILITIES), 3, 7)
            game.training = True
            player = next(p for p in game.players if p.role == role)
            assert game.combat.cast(game, player, slot)
            cue = "attack:" + ability.name
            assert cue in manifest
            assert cue in [event.cue for event in game.sound_events]
            game.sound_events.clear()
            assert not game.combat.cast(game, player, slot)
            assert not game.sound_events


def test_health_changes_and_eliminations_emit_once():
    game = Encounter()
    player = game.players[0]
    game.hurt_player(player, 0)
    assert not game.sound_events
    game.hurt_player(player, 1)
    assert game.sound_events.pop().cue == "hurt:Godzilla"
    game.hurt_player(player, 99)
    assert game.sound_events.pop().cue == "eliminated:Godzilla"
    game.hurt_player(player, 1)
    assert not game.sound_events
    enemy = Enemy(200, 200, health=2, name="Stone Scarab")
    game.damage_enemy(enemy, 0.5)
    assert game.sound_events.pop().cue == "hurt:Stone Scarab"
    game.damage_enemy(enemy, 9)
    game.damage_enemy(enemy, 9)
    assert [event.cue for event in game.sound_events] == ["eliminated:Stone Scarab"]


def test_boss_shield_is_silent_and_phase_change_is_not_elimination():
    game = Encounter.with_party(list(ABILITIES), 1, 7)
    boss = next(e for e in game.enemies if e.boss)
    game.damage_enemy(boss, 1)
    assert not game.sound_events
    game.sovereign.started = True
    game.sovereign.exposed = 10
    game.damage_enemy(boss, 99)
    assert game.sovereign.phase == 1
    assert [e.cue for e in game.sound_events] == ["hurt:Rift Sovereign"]
    game.sound_events.clear()
    game.sovereign.finish(game, False)
    assert sum(e.cue == "eliminated:Rift Sovereign" for e in game.sound_events) == 1


def test_bank_has_unique_nonempty_pcm_and_loads_in_mixer(monkeypatch):
    import pygame as pg

    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    pg.mixer.init()
    try:
        manifest = json.loads((SOUND_DIR / "manifest.json").read_text())
        hashes = set()
        for filename in manifest.values():
            path = SOUND_DIR / filename
            with wave.open(str(path)) as wav:
                assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (
                    1,
                    2,
                    44100,
                )
                pcm = wav.readframes(wav.getnframes())
                assert any(pcm)
                hashes.add(hashlib.sha256(pcm).digest())
            assert pg.mixer.Sound(str(path)).get_length() > 0.2
        assert len(hashes) == len(manifest)
        audio = CombatAudio()
        events = deque(
            [
                SoundEvent("attack:Atomic Breath"),
                SoundEvent("eliminated:Kong", priority=4),
            ]
        )
        audio.play_pending(pg, events)
        assert not events
        assert len(audio.cache) == 2
        assert audio.channels[9].get_busy()
        audio.stop_attacks()
        assert audio.channels[9].get_busy()
        audio.play_pending(pg, deque([SoundEvent("hurt:Godzilla", health_ratio=0.5)]))
        audio.play_pending(pg, deque([SoundEvent("hurt:Godzilla", health_ratio=0.2)]))
        assert "hurt:Godzilla|wounded" in audio.cache
        assert "hurt:Godzilla|critical" in audio.cache
        audio.stop()
    finally:
        pg.mixer.quit()


def test_muting_or_missing_device_discards_events_without_replaying():
    audio = CombatAudio()
    events = deque([SoundEvent("attack:Atomic Breath")])
    audio.muted = True
    audio.play_pending(None, events)
    assert not events
    audio.muted = False
    events.append(SoundEvent("hurt:Kong"))
    pg = SimpleNamespace(
        mixer=SimpleNamespace(get_init=lambda: None), error=RuntimeError
    )
    audio.play_pending(pg, events)
    assert not events


def test_health_bands_use_actual_remaining_health_and_enemy_spawn_maximum():
    from kaiju_guardians.gameplay.health_feedback import health_band

    game = Encounter()
    player = game.players[0]
    game.hurt_player(player, 2.5)
    event = game.sound_events.pop()
    assert event.health_ratio == 0.5
    assert health_band(event.health_ratio) == "wounded"
    game.hurt_player(player, 1.5)
    assert health_band(game.sound_events.pop().health_ratio) == "critical"
    enemy = Enemy(200, 200, health=8, name="Stone Scarab")
    game.damage_enemy(enemy, 6)
    event = game.sound_events.pop()
    assert enemy.max_health == 8
    assert event.health_ratio == 0.25
    assert enemy.last_damage == 6
    assert enemy.damage_flash == 0.5

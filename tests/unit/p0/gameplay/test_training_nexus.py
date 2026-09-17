"""Pre-level onboarding, safe practice, and per-profile completion."""

from types import SimpleNamespace

import pytest

import kaiju_guardians.gameplay.first_playable as playable
from kaiju_guardians.gameplay.first_playable import Encounter, FirstPlayableSession
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore, Progress
from kaiju_guardians.gameplay.training_nexus import BEACON, TrainingNexus


@pytest.fixture
def session(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Alice")
    return FirstPlayableSession(
        store, ProfileScreen(), username="Alice", phase="splash"
    )


def finish_lessons(training):
    player = next(p for p in training.game.players if p.active)
    for crystal in list(training.game.crystals):
        player.x, player.y = crystal
        training.update(0, {})
    assert training.ready
    assert not training.advance()
    for enemy in training.game.enemies:
        player.x, player.y = enemy.x, enemy.y
        player.attack_cooldown = 0
        slot = training.game.players.index(player)
        training.update(0, {slot: (0, 0, True)})
    assert training.ready
    assert not training.advance()
    for player in training.game.players:
        if player.active:
            player.x, player.y = BEACON
    training.update(0, {})
    assert training.complete


def test_lessons_require_real_objectives_and_safe_targets():
    training = TrainingNexus(Encounter())
    assert not training.advance()
    assert training.lesson == 0
    player = training.game.players[0]
    for crystal in list(training.game.crystals):
        player.x, player.y = crystal
        training.update(0, {})
    training.advance()
    positions = [(e.x, e.y) for e in training.game.enemies]
    player.x, player.y = positions[0]
    for _ in range(200):
        training.update(0.05, {})
    assert player.health == 5
    assert [(e.x, e.y) for e in training.game.enemies] == positions
    assert not training.ready


def test_first_run_cannot_exit_before_completion(session):
    session.start_training()
    session.finish_training()
    assert session.phase == "training"
    assert not session.store.training_completed("Alice")
    finish_lessons(session.training)
    session.finish_training()
    assert session.phase == "playing"
    assert session.encounter.level == 1
    assert len(session.encounter.crystals) == 3
    assert all(e.alive for e in session.encounter.enemies)
    assert session.store.training_completed("alice")
    assert not session.store.has_progress("Alice")


def test_completion_is_separate_from_checkpoint_and_other_profiles(session):
    saved = Progress(2, ("Suko", "Kong", "Godzilla"), (False, True, False))
    session.store.save("Alice", saved)
    session.store.create("Bob")
    session.start_training()
    finish_lessons(session.training)
    session.finish_training()
    assert session.store.load("Alice") == saved
    assert not session.store.training_completed("Bob")


def test_replay_can_exit_without_changing_campaign_checkpoint(session):
    session.store.complete_training("Alice")
    session.training_completed = True
    session.lobby.roles = ["Suko", "Godzilla", "Kong"]
    session.lobby.set_player_count(3)
    session.start_training()
    session.encounter.toggle_player(0)
    session.finish_training()
    assert session.phase == "playing"
    assert [p.role for p in session.encounter.players] == session.lobby.roles
    assert [p.active for p in session.encounter.players] == [False, True, True]


def test_all_active_guardians_must_reach_beacon():
    training = TrainingNexus(Encounter.with_party(["Kong", "Suko", "Godzilla"], 2))
    finish_lessons(training)
    training.ready = False
    training.game.players[1].x = 120
    training.update(0, {})
    assert not training.complete
    training.game.players[1].x, training.game.players[1].y = BEACON
    training.update(0, {})
    assert training.complete


def test_failed_completion_save_stays_in_training_for_retry(session, monkeypatch):
    session.start_training()
    finish_lessons(session.training)
    with monkeypatch.context() as patch:

        def fail(_username):
            raise OSError("disk full")

        patch.setattr(session.store, "complete_training", fail)
        session.finish_training()
    assert session.phase == "training"
    assert not session.training_completed
    assert "disk full" in session.notice
    session.finish_training()
    assert session.phase == "playing"


def test_continue_preserves_saved_level_after_required_training(session):
    saved = Encounter.with_party(["Godzilla", "Kong", "Suko"], 2, level=2)
    saved.toggle_player(0)
    session.lobby.set_player_count(2)
    session.start_training(resume=saved)
    finish_lessons(session.training)
    session.finish_training()
    assert session.encounter is saved
    assert session.encounter.level == 2


def test_practice_movement_stays_clear_of_guide_panels():
    training = TrainingNexus(Encounter())
    player = training.game.players[0]
    for _ in range(100):
        training.update(0.05, {0: (0, -1, False)})
    assert player.y == 215


def test_lobby_start_requires_training_but_completed_profile_starts_game(
    session, monkeypatch
):
    monkeypatch.setattr(
        playable,
        "pygame",
        SimpleNamespace(
            KEYDOWN=1,
            MOUSEBUTTONDOWN=2,
            K_t=3,
        ),
    )
    monkeypatch.setattr(playable, "_handle_splash_event", lambda *_args: True)
    event = SimpleNamespace(type=1, key=10)
    session._splash_event(event, None)
    assert session.phase == "training"
    session.training_completed = True
    session.phase = "splash"
    session._splash_event(event, None)
    assert session.phase == "playing"


def test_reopening_profile_loads_completion(session, monkeypatch):
    session.store.complete_training("Alice")
    session.profile.username = "Alice"
    monkeypatch.setattr(playable, "_handle_profile_event", lambda *_args: "new")
    session._profile_event(None, None)
    assert session.training_completed
    assert session.phase == "splash"


def test_skip_key_cannot_bypass_required_training(session, monkeypatch):
    monkeypatch.setattr(
        playable,
        "pygame",
        SimpleNamespace(
            KEYDOWN=1,
            K_F6=2,
            K_f=3,
            K_r=4,
            K_m=5,
            K_1=6,
            K_2=7,
            K_3=8,
        ),
    )
    session.start_training()
    session._training_event(SimpleNamespace(type=1, key=2))
    assert session.phase == "training"
    assert not session.store.training_completed("Alice")


def test_old_checkpoint_routes_through_training_on_continue(session, monkeypatch):
    session.store.save(
        "Alice", Progress(2, ("Kong", "Suko", "Godzilla"), (False, True, False))
    )
    session.profile.username = "Alice"
    monkeypatch.setattr(playable, "_handle_profile_event", lambda *_args: "continue")
    session._profile_event(None, None)
    assert session.phase == "training"
    assert session.resume_after_training.level == 2
    assert [p.role for p in session.encounter.players] == ["Kong", "Suko", "Godzilla"]
    assert [p.active for p in session.encounter.players] == [False, True, False]
    finish_lessons(session.training)
    session.finish_training()
    assert session.encounter.level == 2
    session._profile_event(None, None)
    assert session.phase == "playing"

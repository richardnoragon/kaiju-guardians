"""Named save checkpoints and developer-level access."""

import pytest

from kaiju_guardians.gameplay.first_playable import (
    Encounter,
    _handle_won_click,
    _open_profile,
    _restore_progress,
    _save_checkpoint,
)
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import (
    ProfileStore,
    Progress,
    validate_username,
)


def _finish(game):
    game.objective.complete = True
    if game.sovereign:
        game.sovereign.victorious = True
    game.crystals.clear()
    for enemy in game.enemies:
        enemy.alive = False
    player = next(player for player in game.players if player.alive)
    player.x, player.y = game.beacon
    game.update(0, {})
    assert game.status == "won"


def test_named_profile_saves_and_continues_after_each_level(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Alice")
    assert not store.has_progress("Alice")
    game = Encounter.with_party(["Suko", "Kong", "Godzilla"], 2)
    game.toggle_player(0)
    _finish(game)
    assert "continue at level 2" in _save_checkpoint(
        store, "Alice", game, False
    )
    progress = store.load("alice")
    assert progress.level == 2
    lobby, restored = _restore_progress(progress)
    assert lobby.roles == ["Suko", "Kong", "Godzilla"]
    assert restored.level == 2
    assert [player.active for player in restored.players] == [
        False, True, False
    ]
    _finish(restored)
    assert "continue at level 3" in _save_checkpoint(
        store, "Alice", restored, False
    )
    assert not store.load("Alice").completed
    final = Encounter.with_party(lobby.roles, 1, level=7)
    _finish(final)
    assert "campaign complete" in _save_checkpoint(store, "Alice", final, False)
    assert store.load("Alice").completed
    assert _restore_progress(store.load("Alice"))[1].level == 7


def test_profiles_are_separate_and_reserve_developer_name(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Alice")
    store.create("Bob")
    store.save("Alice", Progress(
        2, ("Godzilla", "Kong", "Suko"), (True, False, False)
    ))
    assert store.has_progress("Alice")
    assert not store.has_progress("Bob")
    with pytest.raises(FileNotFoundError):
        store.load("Bob")
    with pytest.raises(ValueError):
        validate_username("developer")
    with pytest.raises(ValueError):
        validate_username("../wrong")


def test_corrupt_progress_is_rejected_without_replacing_profile(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Alice")
    path = tmp_path / "alice.json"
    path.write_text('{"version":1,"username":"Alice","save":{}}')
    with pytest.raises(ValueError, match="Saved progress is invalid"):
        store.load("Alice")


def test_developer_account_can_open_level_two_without_a_save(tmp_path):
    store = ProfileStore(tmp_path)
    screen = ProfileScreen(developer_enabled=True, developer_level=2)
    opened = _open_profile(store, screen, "developer")
    assert opened.username == "developer"
    assert opened.developer
    assert opened.encounter.level == 2
    assert opened.encounter.status == "playing"
    assert not tmp_path.joinpath("developer.json").exists()
    assert "do not save" in _save_checkpoint(
        store, "developer", opened.encounter, True
    )
    with pytest.raises(ValueError):
        _open_profile(store, ProfileScreen(), "developer")


def test_profile_screen_buttons_and_username_input():
    screen = ProfileScreen(developer_enabled=True)
    screen.add_text("Alice!")
    assert screen.username == "Alice"
    screen.backspace()
    assert screen.username == "Alic"
    assert screen.click(100, 250) == "new"
    assert screen.click(400, 250) == "continue"
    assert screen.click(550, 400) is None
    assert screen.developer_level == 2
    assert screen.click(700, 410) == "developer"


def test_clicking_victory_buttons_saves_and_advances(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Alice")
    game = Encounter()
    _finish(game)
    same_game, notice = _handle_won_click(
        store, "Alice", game, False, (400, 390), notice=""
    )
    assert same_game is game
    assert "continue at level 2" in notice
    assert store.load("Alice").level == 2
    next_game, notice = _handle_won_click(
        store, "Alice", game, False, (700, 390), notice=notice
    )
    assert next_game.level == 2
    assert notice == ""


@pytest.mark.parametrize("rewards", ["Titan Relic", {"Titan Relic": True}])
def test_malformed_reward_container_rejected_without_write(tmp_path, rewards):
    import json

    store = ProfileStore(tmp_path)
    store.create("Alice")
    store.save("Alice", Progress(2, ("Godzilla", "Kong", "Suko"), (True, False, False)))
    path = tmp_path / "alice.json"
    data = json.loads(path.read_text())
    data["save"]["rewards"] = rewards
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    with pytest.raises(ValueError, match="Saved progress is invalid"):
        store.load("Alice")
    assert path.read_bytes() == original


@pytest.mark.parametrize("version", [True, 1.0, "1", 2])
def test_invalid_profile_version_is_rejected(tmp_path, version):
    import json

    path = tmp_path / "alice.json"
    path.write_text(json.dumps({"version": version, "username": "Alice", "save": None}))
    with pytest.raises(ValueError, match="format is unsupported"):
        ProfileStore(tmp_path).load("Alice")


def test_interrupted_replace_preserves_checkpoint_and_allows_retry(tmp_path, monkeypatch):
    import kaiju_guardians.gameplay.profile_store as profiles

    store = ProfileStore(tmp_path)
    store.create("Alice")
    first = Progress(2, ("Godzilla", "Kong", "Suko"), (True, False, False))
    store.save("Alice", first)
    before = (tmp_path / "alice.json").read_bytes()
    following = Progress(3, first.roles, first.active)
    with monkeypatch.context() as patch:
        def fail(*args):
            raise OSError("simulated interrupted replacement")
        patch.setattr(profiles.os, "replace", fail)
        with pytest.raises(OSError):
            store.save("Alice", following)
    assert (tmp_path / "alice.json").read_bytes() == before
    assert store.load("Alice") == first
    store.save("Alice", following)
    assert store.load("Alice") == following


@pytest.mark.parametrize("old_level,new_level", [(1, 1), (2, 3), (3, 2), (4, 4), (5, 7)])
def test_legacy_checkpoint_translation(tmp_path, old_level, new_level):
    import json

    path = tmp_path / "alice.json"
    path.write_text(json.dumps({"version": 1, "username": "Alice", "save": {
        "level": old_level, "roles": ["Godzilla", "Kong", "Suko"],
        "active": [True, False, False], "completed": False,
    }}))
    store = ProfileStore(tmp_path)
    saved = store.load("Alice")
    assert saved.level == new_level
    assert saved.highest_unlocked == new_level
    store.save("Alice", saved)
    assert store.load("Alice") == saved


def test_completed_legacy_campaign_restores_final_zone_credit(tmp_path):
    import json

    path = tmp_path / "alice.json"
    path.write_text(json.dumps({"version": 1, "username": "Alice", "save": {
        "level": 5, "roles": ["Godzilla", "Kong", "Suko"],
        "active": [True, False, False], "completed": True,
    }}))
    saved = ProfileStore(tmp_path).load("Alice")
    assert saved.completed
    _, game = _restore_progress(saved)
    assert game.level == 7
    assert game.upgrades.cleared == set(range(1, 8))

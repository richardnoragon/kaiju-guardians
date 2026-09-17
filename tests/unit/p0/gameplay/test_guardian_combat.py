"""Acceptance coverage for character identities, progression and timed fusions."""

import json

import pytest

from kaiju_guardians.gameplay.first_playable import (
    Encounter,
    Enemy,
    FirstPlayableSession,
)
from kaiju_guardians.gameplay.first_playable_content import ROLES
from kaiju_guardians.gameplay.guardian_content import ABILITIES, COMBOS
from kaiju_guardians.gameplay.guardian_journal import GuardianJournal
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore


def arena(level=4):
    game = Encounter.with_party(list(ROLES), 3, level)
    game.enemies = [Enemy(600, 270, health=100, element="rift")]
    game.crystals = []
    return game


def role(game, name):
    return next(player for player in game.players if player.role == name)


def cast_named(game, name):
    for character, abilities in ABILITIES.items():
        for slot, ability in enumerate(abilities):
            if ability.name == name:
                return game.combat.cast(game, role(game, character), slot)
    if name == "Phantom Dash":
        return game.combat.cast(game, role(game, "Suko"), 0)
    raise AssertionError(name)


def test_unlocks_follow_zone_completion_and_invalid_casts_cost_nothing():
    game = arena(1)
    player = role(game, "Godzilla")
    assert not game.combat.cast(game, player, 3)
    assert game.combat.fighters["Godzilla"].energy == 100
    assert game.combat.cast(game, player, 0)
    assert not game.combat.cast(game, player, 0)
    assert not game.combat.cast(game, player, -1)
    game.status = "won"
    next_game = game.advance()
    assert next_game.combat.stage == 2
    assert next_game.combat.unlocked("Kong", 1)
    assert not next_game.combat.unlocked("Kong", 2)


@pytest.mark.parametrize(
    "character,slot", [(character, slot) for character in ROLES for slot in range(4)]
)
def test_every_signature_ability_has_a_playable_execution(character, slot):
    game = arena()
    player = role(game, character)
    player.x, player.y = 580, 270
    assert game.combat.cast(game, player, slot)
    assert (
        game.combat.fighters[character].cooldowns[ABILITIES[character][slot].name] > 0
    )
    assert game.combat.notice


def test_beam_pierces_multiple_targets_in_aim_direction():
    game = arena(1)
    player = role(game, "Godzilla")
    player.x, player.y = 120, 270
    game.enemies = [
        Enemy(220, 270, health=10),
        Enemy(410, 270, health=10),
        Enemy(220, 380, health=10),
    ]
    assert cast_named(game, "Atomic Breath")
    assert [e.health for e in game.enemies] == [8.2, 8.2, 10]


def test_trap_waits_for_enemy_and_detonates_only_once():
    game = arena()
    player = role(game, "Suko")
    player.x, player.y = 200, 200
    assert cast_named(game, "Crystal Trap")
    game.combat.update(game, 0.05)
    assert any(f.kind == "trap" for f in game.combat.fields)
    game.enemies[0].x, game.enemies[0].y = 200, 200
    game.combat.update(game, 0.05)
    health = game.enemies[0].health
    assert health < 100
    assert not any(f.kind == "trap" for f in game.combat.fields)
    game.combat.update(game, 0.05)
    assert game.enemies[0].health == health


@pytest.mark.parametrize("combo", COMBOS, ids=lambda c: c.name)
def test_all_fusions_require_their_documented_ingredients(combo):
    game = arena()
    for ingredient in combo.ingredients:
        assert cast_named(game, ingredient)
    assert game.combat.active(combo.name)
    assert game.combat.buffs[combo.name] - game.combat.clock == combo.duration


def test_combo_window_expires_and_reusing_one_ingredient_does_not_retrigger():
    game = arena()
    assert cast_named(game, "Void Breaker")
    game.combat.clock = 10.01
    assert cast_named(game, "Echo Surge")
    assert not game.combat.active("Titan Resonance")
    game = arena()
    cast_named(game, "Void Breaker")
    cast_named(game, "Echo Surge")
    expiry = game.combat.buffs["Titan Resonance"]
    game.combat.clock = 1
    game.combat.fighters["Kong"].cooldowns.clear()
    game.combat.fighters["Kong"].energy = 100
    cast_named(game, "Echo Surge")
    assert game.combat.buffs["Titan Resonance"] == expiry


def test_bonus_damage_and_resistance_expire_at_documented_times():
    game = arena()
    game.combat.buffs["Titan Resonance"] = 30
    enemy = game.enemies[0]
    game.combat.hit(game, enemy, 10, "Godzilla")
    assert enemy.health == 88.5
    game.combat.clock = 30
    game.combat.hit(game, enemy, 10, "Godzilla")
    assert enemy.health == 78.5
    game.combat.buffs["Titan Trinity"] = 60
    suko = role(game, "Suko")
    assert game.combat.incoming(suko, 1, "energy") == 0.75
    game.combat.clock = 60
    assert game.combat.incoming(suko, 1, "energy") == 1


def test_immunities_armor_and_lightning_energy_conversion():
    game = arena(3)
    assert game.combat.incoming(role(game, "Godzilla"), 1, "heat") == 0
    assert game.combat.incoming(role(game, "Suko"), 1, "pressure") == 0
    game.combat.fighters["Kong"].energy = 10
    assert game.combat.incoming(role(game, "Kong"), 1, "thunder") == 0
    assert game.combat.fighters["Kong"].energy == 20
    assert game.combat.incoming(role(game, "Godzilla"), 1, "rift") == 0.7


def test_solo_switch_preserves_health_cooldowns_and_allows_trinity():
    game = Encounter.with_party(list(ROLES), 1, 4)
    game.enemies = []
    game.players[0].health = 2
    assert cast_named(game, "Void Breaker")
    assert game.switch_solo()
    assert game.players[0].role == "Kong"
    assert cast_named(game, "Echo Surge")
    assert game.switch_solo()
    assert game.players[0].role == "Suko"
    assert cast_named(game, "Volcanic Bloom")
    assert game.combat.active("Titan Trinity")
    assert game.switch_solo()
    assert game.players[0].role == "Godzilla"
    assert game.players[0].health == 2
    assert not cast_named(game, "Void Breaker")
    assert game.combat.fighters["Godzilla"].energy < 100


def test_coop_does_not_let_one_player_switch_another_characters_role():
    game = arena()
    assert not game.switch_solo()
    assert [p.role for p in game.players] == list(ROLES)


def test_gravity_well_pulls_and_tech_overload_disables():
    game = arena()
    enemy = game.enemies[0]
    enemy.x, enemy.y = 300, 270
    cast_named(game, "Void Breaker")
    cast_named(game, "Volcanic Bloom")
    before = enemy.x
    game.combat.update(game, 0.05)
    assert enemy.x < before
    game = arena()
    game.enemies[0].element = "tech"
    cast_named(game, "Radiation Pulse")
    cast_named(game, "Volcanic Bloom")
    assert game.enemies[0].stunned == 5


def test_hidden_trial_returns_original_encounter_without_changing_checkpoint(tmp_path):
    game = arena()
    for name in ("Void Breaker", "Echo Surge", "Volcanic Bloom"):
        cast_named(game, name)
    session = FirstPlayableSession(
        ProfileStore(tmp_path), ProfileScreen(), encounter=game, phase="playing"
    )
    game.players[0].x, game.players[0].y = 85, 305
    session._enter_trial()
    assert session.trial_return is game
    assert session.encounter.simulation
    assert session.encounter.enemies[0].name == "Echo of You"
    session._leave_trial()
    assert session.encounter is game
    assert session.trial_return is None


def test_lore_keeps_young_titan_suko_and_all_alliances():
    journal = GuardianJournal()
    text = json.dumps(journal.documents)
    assert "Young Titan Ape" in text
    assert "Human (Enhanced)" not in text
    assert "Age: 27" not in text
    for name in (
        "Lyra",
        "Arkon",
        "Riftwalker",
        "Captain Rell",
        "Nyra",
        "Dr. Vex",
        "Korr",
        "Trialmaster",
    ):
        assert name in text
    assert "Mentor-Figure" in text
    assert "Reluctant Ally" in text


def test_save_continue_restores_unlocked_zone_tier(tmp_path):
    from kaiju_guardians.gameplay.first_playable import _restore_progress
    from kaiju_guardians.gameplay.profile_store import Progress

    store = ProfileStore(tmp_path)
    store.create("Alice")
    store.save("Alice", Progress(4, tuple(ROLES), (True, False, False)))
    _, restored = _restore_progress(store.load("Alice"))
    assert restored.combat.stage == 4
    assert all(restored.combat.unlocked(character, 3) for character in ROLES)


def test_journal_pauses_timers_and_return_restores_phase(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import kaiju_guardians.gameplay.first_playable as playable

    pg = SimpleNamespace(
        KEYDOWN=1, QUIT=2, K_ESCAPE=3, K_b=4, K_LEFT=5, K_RIGHT=6, K_UP=7, K_DOWN=8
    )
    monkeypatch.setattr(playable, "pygame", pg)
    session = FirstPlayableSession(
        ProfileStore(tmp_path), ProfileScreen(), encounter=arena(), phase="playing"
    )
    session.encounter.combat.buffs["Trial Spark"] = 20
    event = SimpleNamespace(type=1, key=4)
    session.handle_event(event, None)
    assert session.phase == "journal"
    monkeypatch.setattr(session.journal, "draw", lambda *_args: None)
    session.draw(None, pg, None, None, 10)
    assert session.encounter.combat.clock == 0
    session.handle_event(event, None)
    assert session.phase == "playing"


def test_ultimate_does_not_reactivate_when_only_one_combo_input_is_refreshed():
    game = arena()
    cast_named(game, "Thunder Slam")
    cast_named(game, "Crystal Trap")
    end = game.combat.buffs["Stormfire Pulse"]
    game.combat.clock = 1
    game.combat.fighters["Suko"].cooldowns.clear()
    cast_named(game, "Crystal Trap")
    assert game.combat.buffs["Stormfire Pulse"] == end


def test_trial_entry_expires_and_normal_save_stays_untouched(tmp_path):
    game = arena()
    game.combat.trial_unlocked = True
    game.combat.trial_until = 30
    game.combat.clock = 31
    game.players[0].x, game.players[0].y = 85, 305
    session = FirstPlayableSession(
        ProfileStore(tmp_path), ProfileScreen(), encounter=game, phase="playing"
    )
    session._enter_trial()
    assert session.trial_return is None
    assert session.encounter is game

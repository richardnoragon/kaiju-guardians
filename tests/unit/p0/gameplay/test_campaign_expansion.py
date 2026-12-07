"""Campaign puzzle gates, purchases, NPC services and the four-phase finale."""

import json
from types import SimpleNamespace

import pytest

import kaiju_guardians.gameplay.first_playable as playable
from kaiju_guardians.gameplay.campaign_content import NODES, SHRINE, ZONES
from kaiju_guardians.gameplay.first_playable import (
    Encounter,
    FirstPlayableSession,
    _restore_progress,
    _save_checkpoint,
)
from kaiju_guardians.gameplay.first_playable_content import ROLES
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore
from kaiju_guardians.gameplay.rift_sovereign import NODES as COSMIC_NODES
from kaiju_guardians.gameplay.upgrade_trees import TREES, Upgrades
from kaiju_guardians.gameplay.zone_npcs import NPCS, POSITIONS


def pulse(game, position):
    player = game.players[0]
    player.x, player.y = position
    player.damage_cooldown = 100
    player.attack_cooldown = 0
    game.update(0, {0: (0, 0, True)})


def solve_chambers(game):
    """Operate the same nodes and traversal pads exposed to human players."""
    for _ in range(3):
        while game.objective.transition > 0:
            game.update(0.05, {})
        design = game.objective.design
        if design.kind in ("mirrors", "harmony"):
            for i, count in enumerate(design.sequence):
                for _ in range(count):
                    pulse(game, NODES[i])
            if design.kind == "harmony":
                assert game.objective.harmony_aligned
                for i in range(4):
                    pulse(game, NODES[i])
        elif design.kind in ("timed", "race"):
            for i in design.sequence:
                game.players[0].x, game.players[0].y = NODES[i]
                old = (
                    game.objective.chamber,
                    game.objective.progress,
                    game.objective.complete,
                )
                for _ in range(120):
                    game.update(0.05, {})
                    new = (
                        game.objective.chamber,
                        game.objective.progress,
                        game.objective.complete,
                    )
                    if new != old:
                        break
                else:
                    pytest.fail("Traversal pad failed to advance")
        else:
            for i in design.sequence:
                pulse(game, NODES[i])
    assert game.objective.complete


def solve_cosmic(game):
    boss = next(e for e in game.enemies if e.boss)
    game.update(0, {})
    for phase in range(4):
        assert game.sovereign.phase == phase
        if phase == 0:
            for index, direction in enumerate((1, 2, 3, 0)):
                for _ in range(direction):
                    pulse(game, COSMIC_NODES[index])
                game.players[0].x, game.players[0].y = COSMIC_NODES[index]
                assert game.sovereign.interact(game, game.players[0])
            game.players[0].x, game.players[0].y = (480, 280)
            assert game.sovereign.interact(game, game.players[0])
            order = ()
        elif phase == 1:
            order = (1, 3, 0, 2)
        elif phase == 2:
            for index in (1, 3):
                game.players[0].x, game.players[0].y = COSMIC_NODES[index]
                assert game.sovereign.interact(game, game.players[0])
            order = (0, 1, 1, 2, 2, 2)
        else:
            for enemy in game.enemies:
                if enemy.name in ("Void Echo", "Rift Beast"):
                    enemy.alive = False
            assert game.sovereign.interact(game, game.players[0])
            order = (0, 2, 3)
        for i in order:
            pulse(game, COSMIC_NODES[i])
        if phase == 2:
            game.players[0].x, game.players[0].y = (480, 280)
            assert game.sovereign.interact(game, game.players[0])
        assert game.sovereign.exposed > 0
        game.damage_enemy(boss, 100)
    assert game.sovereign.final
    assert boss.alive
    for player in game.players:
        if player.alive:
            assert game.sovereign.form(game, player, 0)
    for slot in range(1, 4):
        assert game.sovereign.form(game, game.players[0], slot)
    assert game.sovereign.qte


def finish_zone(game):
    solve_chambers(game)
    if game.sovereign:
        solve_cosmic(game)
        game.sovereign.rhythm(game, skip=True)
    else:
        for enemy in game.enemies:
            game.damage_enemy(enemy, 100)
    for crystal in list(game.crystals):
        game.players[0].x, game.players[0].y = crystal
        game.update(0, {})
    game.players[0].x, game.players[0].y = game.beacon
    game.update(0, {})
    assert game.status == "won"


def test_seven_zones_complete_in_order_and_award_once():
    game = Encounter.with_party(list(ROLES), 1)
    events = []
    for level, zone in enumerate(ZONES, 1):
        assert game.level == level
        if level in (1, 7):
            game.queue_story("verdant" if level == 1 else "rift")
        finish_zone(game)
        assert game.upgrades.cleared == set(range(1, level + 1))
        assert game.upgrades.points("Suko") == level * 2
        events.extend(game.story_events)
        following = game.advance()
        if level < 7:
            game = following
        else:
            assert following is None
    assert events == ["verdant", "echoing", "ashen", "clockwork", "rift", "sovereign"]


@pytest.mark.parametrize("level", range(1, 8))
def test_miniboss_cannot_bypass_puzzles(level):
    game = Encounter.with_party(list(ROLES), 1, level)
    boss = game.enemies[-1]
    original = boss.health
    game.damage_enemy(boss, 100)
    assert boss.health == original
    game.crystals.clear()
    game.players[0].x, game.players[0].y = game.beacon
    game.update(0, {})
    assert game.status == "playing"


def test_upgrade_points_prerequisites_validation_and_no_farming(tmp_path):
    upgrades = Upgrades()
    assert not upgrades.buy("Godzilla", 0)
    upgrades.cleared.add(1)
    assert upgrades.buy("Godzilla", 0)
    assert not upgrades.buy("Godzilla", 0)
    upgrades.cleared.add(2)
    assert upgrades.buy("Godzilla", 0)
    assert upgrades.has("Godzilla", "Abyssal Endurance")
    assert Upgrades.from_dict(upgrades.to_dict(), 7) == upgrades
    bad = upgrades.to_dict()
    bad["ranks"]["Godzilla"][0] = 4
    with pytest.raises(ValueError):
        Upgrades.from_dict(bad, 7)
    game = Encounter.with_party(list(ROLES), 1, 2)
    game.upgrades = upgrades
    game.status = "won"
    store = ProfileStore(tmp_path)
    store.create("Player")
    _save_checkpoint(store, "Player", game, False)
    _save_checkpoint(store, "Player", game, False)
    restored = _restore_progress(store.load("Player"))[1]
    assert restored.upgrades == upgrades
    assert restored.players[0].health == 6
    assert restored.upgrades.points("Godzilla") == 2


@pytest.mark.parametrize("old,new", [(1, 1), (2, 3), (3, 2), (4, 4), (5, 7)])
def test_old_checkpoints_migrate_without_losing_training(tmp_path, old, new):
    store = ProfileStore(tmp_path)
    store.create("Player")
    path = tmp_path / "player.json"
    data = json.loads(path.read_text())
    data.update(
        training_completed=True,
        save={
            "level": old,
            "roles": list(ROLES),
            "active": [True, False, False],
            "completed": False,
        },
    )
    path.write_text(json.dumps(data))
    assert store.load("Player").level == new
    assert store.training_completed("Player")


def test_npc_assistance_is_once_per_zone_and_dialogue_is_authored():
    game = Encounter.with_party(list(ROLES), 1, 2)
    player = game.players[0]
    player.health = 2
    player.x, player.y = POSITIONS[1]
    visit = game.interact()
    assert visit.npc["name"] == "Tharn the Gemsmith"
    assert "shards" in visit.npc["lines"][0]
    assert player.health == 3
    game.interact()
    assert player.health == 3
    assert len(NPCS) == 12
    assert all(len(n["lines"]) == 2 for n in NPCS)


def test_shrine_revives_party_once():
    game = Encounter.with_party(list(ROLES), 2)
    game.players[1].health = 0
    game.players[0].x, game.players[0].y = SHRINE
    game.interact()
    assert game.players[1].alive
    assert game.players[1].health == 2
    game.players[1].health = 0
    game.interact()
    assert not game.players[1].alive


def test_timed_checkpoint_failure_is_recoverable():
    game = Encounter.with_party(list(ROLES), 1, 3)
    game.players[0].x, game.players[0].y = NODES[0]
    game.update(0, {})
    assert game.objective.progress == 1
    game.players[0].x, game.players[0].y = (100, 150)
    game.objective.race_left = 0.01
    game.update(0.05, {})
    assert (game.players[0].x, game.players[0].y) == NODES[0]
    assert game.objective.progress == 1
    assert game.status == "playing"


@pytest.mark.parametrize("alternate", [True, False])
def test_finale_qte_success_or_skip_always_wins_and_saves_rewards(tmp_path, alternate):
    game = Encounter.with_party(list(ROLES), 1, 7)
    solve_chambers(game)
    solve_cosmic(game)
    if alternate:
        for second in range(1, 5):
            while game.sovereign.qte_clock < second - 0.02:
                game.update(0.05, {})
            game.sovereign.rhythm(game)
    else:
        game.sovereign.rhythm(game, skip=True)
    assert game.sovereign.victorious
    assert game.sovereign.alternate == alternate
    assert "Cosmic Armor" in game.rewards
    assert ("Gravity Crown" in game.rewards) == alternate
    game.status = "won"
    store = ProfileStore(tmp_path)
    store.create("Player")
    _save_checkpoint(store, "Player", game, False)
    assert set(store.load("Player").rewards) == game.rewards
    assert store.load("Player").completed


def test_qte_failure_and_timeout_still_win():
    for press_early in (True, False):
        game = Encounter.with_party(list(ROLES), 1, 7)
        solve_chambers(game)
        solve_cosmic(game)
        if press_early:
            game.sovereign.rhythm(game)
        else:
            for _ in range(30):
                game.update(0.05, {})
        assert game.sovereign.victorious
        assert not game.sovereign.alternate


def test_purchased_modifiers_change_combat():
    game = Encounter.with_party(list(ROLES), 1, 5)
    game.upgrades.ranks = {role: [4, 4, 4] for role in ROLES}
    game.apply_upgrades()
    g, k, s = game.players
    g.health = 3
    game.level = 2
    game.combat.update(game, 1)
    assert g.health > 3  # Water regeneration.
    game.combat.cast(game, g, 0)
    assert game.combat.fighters["Godzilla"].cooldowns["Atomic Breath"] == pytest.approx(
        1.75
    )
    k.health = 2
    assert game.combat.incoming(k, 1, "thunder") == 0
    assert k.health > 2
    s.active = True
    game.combat.cast(game, s, 0)
    assert game.combat.slow_until > game.combat.clock
    assert any(f.kind == "bloom" for f in game.combat.fields)


def test_menus_pause_and_purchase_uses_selected_guardian(tmp_path, monkeypatch):
    pg = SimpleNamespace(
        KEYDOWN=1, K_u=2, K_TAB=3, K_LEFT=4, K_RIGHT=5, K_RETURN=6, K_b=7, K_f=8
    )
    monkeypatch.setattr(playable, "pygame", pg)
    session = FirstPlayableSession(ProfileStore(tmp_path), ProfileScreen())
    session.encounter = Encounter.with_party(list(ROLES), 1, 2)
    session.phase = "upgrades"
    session._upgrade_event(SimpleNamespace(type=1, key=pg.K_TAB))
    session._upgrade_event(SimpleNamespace(type=1, key=pg.K_RETURN))
    assert session.encounter.upgrades.has("Kong", "Bonebreaker Fists")
    assert session.encounter.combat.clock == 0
    session._upgrade_event(SimpleNamespace(type=1, key=pg.K_u))
    assert session.phase == "playing"


def test_all_36_nodes_have_names_and_four_tiers():
    assert sum(len(b["nodes"]) for tree in TREES.values() for b in tree) == 36
    assert all(len(tree) == 3 for tree in TREES.values())


def test_celestial_forms_require_coop_readiness_within_five_seconds():
    game = Encounter.with_party(list(ROLES), 2, 7)
    boss = game.sovereign
    boss.final = True
    boss.started = True
    boss.form(game, game.players[0], 0)
    assert not boss.converged
    game.combat.clock = 6
    boss.form(game, game.players[1], 0)
    assert not boss.converged
    boss.form(game, game.players[0], 0)
    assert boss.converged
    assert boss.strike == 1
    for slot in (1, 2, 3):
        boss.form(game, game.players[slot % 2], slot)
    assert boss.qte


def test_exposure_expiry_relocks_core_without_resetting_damage():
    game = Encounter.with_party(list(ROLES), 1, 7)
    game.objective.complete = True
    game.update(0, {})
    boss = game.enemies[3]
    for index, direction in enumerate((1, 2, 3, 0)):
        for _ in range(direction):
            pulse(game, COSMIC_NODES[index])
        game.players[0].x, game.players[0].y = COSMIC_NODES[index]
        game.sovereign.interact(game, game.players[0])
    game.players[0].x, game.players[0].y = (480, 280)
    game.sovereign.interact(game, game.players[0])
    game.damage_enemy(boss, 1)
    assert boss.health == 4
    game.sovereign.exposed = 0.01
    game.update(0.05, {})
    assert not game.sovereign.progress
    game.damage_enemy(boss, 10)
    assert boss.health == 4
    game.combat.buffs["Titan Trinity"] = game.combat.clock + 30
    game.update(0, {})
    assert game.sovereign.exposed == 0  # Fusion cannot skip the cosmic puzzle.


def test_rewind_uses_elapsed_seconds_and_mantle_protects_suko():
    game = Encounter.with_party(list(ROLES), 1, 7)
    boss = game.sovereign
    boss.attack = "Chrono Reversal"
    boss.history.extend([(0, {"Godzilla": (100, 200)}), (2, {"Godzilla": (300, 350)})])
    game.combat.clock = 3.1
    game.players[0].x = 800
    boss._resolve(game)
    assert (game.players[0].x, game.players[0].y) == (100, 200)
    game = Encounter.with_party(["Suko", "Kong", "Godzilla"], 1, 7)
    game.rewards.add("Riftwalker’s Mantle")
    game.sovereign.attack = "Chrono Reversal"
    game.sovereign.history.append((0, {"Suko": (100, 200)}))
    game.combat.clock = 4
    game.sovereign._resolve(game)
    assert (game.players[0].x, game.players[0].y) == (120, 270)


def test_telegraphed_attack_can_be_dodged_and_ally_pulse_frees_time_freeze():
    game = Encounter.with_party(list(ROLES), 2, 7)
    boss = game.sovereign
    boss.started = True
    boss.attack = "Meteor Spiral"
    boss.targets = [(100, 200)]
    game.players[0].x, game.players[0].y = 100, 200
    game.players[1].x, game.players[1].y = 800, 400
    boss._resolve(game)
    assert game.players[0].health < 5
    assert game.players[1].health == 5
    boss.attack = "Time Fracture"
    boss._resolve(game)
    assert boss.frozen["Godzilla"] > 0
    game.players[1].x, game.players[1].y = 120, 200
    boss.pulse(game, game.players[1], 100)
    assert boss.frozen["Godzilla"] == 0


def test_adaptive_boss_reacts_to_repeated_beam_tactics():
    game = Encounter.with_party(list(ROLES), 1, 7)
    boss = game.sovereign
    boss.started = True
    for _ in range(3):
        game.combat.record("Atomic Breath")
        boss.update(game, 0)
    boss.attack_index = 2
    boss.attack_clock = 0
    boss.update(game, 0)
    assert boss.attack == "Graviton Surge"
    assert boss.telegraph > 0


def test_lyra_temporarily_fights_and_arkon_opens_trial():
    game = Encounter.with_party(list(ROLES), 1, 6)
    game.npcs.assist(game, "Lyra of the Echo Flame")
    assert game.combat.active("Lyra Companion")
    enemy = game.enemies[0]
    enemy.x, enemy.y, enemy.health = 130, 270, 10
    game.combat.update(game, 0.01)
    assert enemy.health < 10
    game.npcs.assist(game, "Arkon the Trialmaster")
    assert game.combat.trial_unlocked
    assert game.combat.trial_until > game.combat.clock


def test_malformed_upgrade_data_and_unknown_campaign_are_rejected(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Player")
    path = tmp_path / "player.json"
    for patch in ({"campaign": "unknown"}, {"upgrades": []}, {"level": True}):
        data = {
            "version": 1,
            "username": "Player",
            "save": {
                "campaign": "seven-zones-v1",
                "level": 2,
                "roles": list(ROLES),
                "active": [True, False, False],
                "completed": False,
                **patch,
            },
        }
        path.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="Saved progress is invalid"):
            store.load("Player")


def test_gravity_directions_require_weights_and_move_players():
    game = Encounter.with_party(list(ROLES), 1, 7)
    game.objective.complete = True
    game.update(0, {})
    boss = game.sovereign
    player = game.players[0]
    player.x, player.y = COSMIC_NODES[0]
    before = player.y
    boss.update(game, 0.5)
    assert player.y < before
    pulse(game, COSMIC_NODES[0])
    assert boss.gravity_directions[0] == 1
    assert boss.interact(game, player)
    assert 0 in boss.gravity_locked
    locked_position = (player.x, player.y)
    boss.update(game, 0.5)
    assert (player.x, player.y) == locked_position
    player.x, player.y = (480, 280)
    boss.interact(game, player)
    assert boss.exposed == 0
    assert player.health < game.max_health(player)


def test_time_perspectives_rate_controls_and_pair_checkpoint():
    game = Encounter.with_party(list(ROLES), 2, 7)
    game.objective.complete = True
    game.update(0, {})
    boss = game.sovereign
    boss.phase = 1
    assert boss.perspectives == {"Godzilla": "past", "Kong": "future"}
    player = game.players[0]
    player.x, player.y = (100, 300)
    boss.interact(game, player)
    assert boss.perspectives["Godzilla"] == "future"
    player.x, player.y = (480, 280)
    boss.interact(game, player)
    assert boss.time_rate == 1.5
    pulse(game, COSMIC_NODES[1])
    pulse(game, COSMIC_NODES[3])
    assert boss.progress == [1, 3]
    health = player.health
    pulse(game, COSMIC_NODES[3])
    assert boss.progress == [1, 3]
    assert player.health < health


def test_light_optics_need_unlocks_alignment_and_shadow_blocks():
    game = Encounter.with_party(list(ROLES), 1, 7)
    game.objective.complete = True
    game.update(0, {})
    boss = game.sovereign
    boss.phase = 2
    pulse(game, COSMIC_NODES[1])
    assert boss.rotations[1] == 0
    for index in (1, 3):
        game.players[0].x, game.players[0].y = COSMIC_NODES[index]
        boss.interact(game, game.players[0])
    for index, turns in enumerate((1, 2, 3, 0)):
        for _ in range(turns):
            pulse(game, COSMIC_NODES[index])
    assert boss.rotations == [1, 2, 3, 0]
    assert boss.exposed == 0
    game.players[0].x, game.players[0].y = (480, 280)
    boss.interact(game, game.players[0])
    assert boss.shadow_blocks == {0, 3}
    assert boss.exposed > 0


def test_void_lens_rejects_illusions_and_echoes_erase_marks():
    game = Encounter.with_party(list(ROLES), 1, 7)
    game.objective.complete = True
    game.sovereign.phase = 3
    game.update(0, {})
    boss = game.sovereign
    pulse(game, COSMIC_NODES[0])
    assert not boss.void_marked
    boss.interact(game, game.players[0])
    pulse(game, COSMIC_NODES[0])
    assert boss.void_marked == {0}
    health = game.players[0].health
    pulse(game, COSMIC_NODES[1])
    assert not boss.void_marked
    assert game.players[0].health < health
    pulse(game, COSMIC_NODES[0])
    boss.echo_reset_left = 0.01
    boss.update(game, 0.05)
    assert not boss.void_marked


def test_celestial_harmony_alignment_and_rhythm_timeout():
    game = Encounter.with_party(list(ROLES), 1, 7)
    game.objective.chamber = 2
    for index, turns in enumerate((1, 3, 2, 0)):
        for _ in range(turns):
            pulse(game, NODES[index])
    assert game.objective.harmony_aligned
    pulse(game, NODES[0])
    assert game.objective.progress == 1
    game.objective.update(game, 1.5)
    assert game.objective.progress == 0
    for index in range(4):
        pulse(game, NODES[index])
    assert game.objective.complete


@pytest.mark.parametrize("players", [1, 2, 3])
def test_training_campaign_checkpoints_and_replay(tmp_path, players):
    """Deterministic rules journey; positioning and damage are accelerated."""
    from test_training_nexus import finish_lessons

    store = ProfileStore(tmp_path)
    store.create("Journey")
    session = FirstPlayableSession(store, ProfileScreen(), username="Journey", phase="splash")
    session.lobby.set_player_count(players)
    session.start_training()
    finish_lessons(session.training)
    session.finish_training()
    assert store.training_completed("Journey")
    game = session.encounter
    for level in range(1, 8):
        assert game.level == level
        assert sum(p.active for p in game.players) == players
        finish_zone(game)
        if level == 1:
            assert game.upgrades.buy("Godzilla", 0)
        expected_rewards = game.rewards.copy()
        assert "Saved for Journey" in _save_checkpoint(store, "Journey", game, False)
        # Reopen from disk, rather than continuing an in-memory store.
        saved = ProfileStore(tmp_path).load("Journey")
        assert saved.completed == (level == 7)
        _, game = _restore_progress(saved)
        assert game.rewards == expected_rewards
        assert game.upgrades.ranks["Godzilla"][0] == 1
        assert game.upgrades.cleared == set(range(1, level + 1))
        assert game.unlocked_level == min(level + 1, 7)
    points = game.upgrades.points("Godzilla")
    finish_zone(game)
    assert game.upgrades.points("Godzilla") == points
    assert game.advance() is None


def test_saving_replayed_early_zone_keeps_campaign_completion(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Replay")
    game = Encounter.with_party(list(ROLES), 1, 7)
    finish_zone(game)
    _save_checkpoint(store, "Replay", game, False)
    saved = store.load("Replay")
    assert saved.completed
    session = FirstPlayableSession(store, ProfileScreen(), username="Replay", phase="playing")
    session.lobby, session.encounter = _restore_progress(saved)
    # Recreate the same unlocked early-zone replay state as map travel.
    replay = Encounter.with_party(list(ROLES), 1, 1)
    replay.upgrades = session.encounter.upgrades
    replay.rewards = session.encounter.rewards.copy()
    replay.unlocked_level = session.encounter.unlocked_level
    finish_zone(replay)
    _save_checkpoint(store, "Replay", replay, False)
    restored = store.load("Replay")
    assert restored.completed
    assert restored.highest_unlocked == 7
    assert restored.rewards == saved.rewards

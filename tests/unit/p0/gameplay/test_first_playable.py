"""Acceptance coverage for deterministic local cooperative play."""

from kaiju_guardians.gameplay.first_playable import Encounter


def test_solo_victory_requires_shared_objectives_and_beacon():
    game = Encounter()
    player = game.players[0]
    player.x, player.y = 845, 270
    game.update(0, {})
    assert game.status == "playing"
    for enemy in game.enemies:
        player.x, player.y = enemy.x, enemy.y
        player.attack_cooldown = 0
        game.update(0, {0: (0, 0, True)})
    for crystal in list(game.crystals):
        player.x, player.y = crystal
        game.update(0, {})
    player.x, player.y = 845, 270
    game.update(0, {})
    assert game.status == "won"


def test_players_can_join_leave_and_keep_one_active():
    game = Encounter()
    assert not game.toggle_player(0)
    assert game.toggle_player(1)
    assert game.toggle_player(2)
    assert sum(p.active for p in game.players) == 3
    assert game.toggle_player(0)
    assert game.toggle_player(1)
    assert not game.toggle_player(2)


def test_cooperative_collection_attack_and_win():
    game = Encounter()
    game.toggle_player(1)
    game.toggle_player(2)
    for index, crystal in enumerate(list(game.crystals)):
        game.players[index].x, game.players[index].y = crystal
    game.update(0, {})
    assert not game.crystals
    for index, enemy in enumerate(game.enemies):
        game.players[index].x, game.players[index].y = enemy.x, enemy.y
    game.update(0, {0: (0, 0, True), 1: (0, 0, True), 2: (0, 0, True)})
    assert all(not enemy.alive for enemy in game.enemies)
    game.players[1].x, game.players[1].y = 845, 270
    game.update(0, {})
    assert game.status == "won"


def test_knockout_targets_living_players_and_all_down_loses():
    game = Encounter()
    game.toggle_player(1)
    enemy = game.enemies[0]
    first, second = game.players[:2]
    first.x, first.y = enemy.x, enemy.y
    second.x, second.y = 120, 320
    for _ in range(5):
        first.damage_cooldown = 0
        game.update(0, {})
    assert first.health == 0 and game.status == "playing"
    second.x, second.y = enemy.x, enemy.y
    for _ in range(5):
        second.damage_cooldown = 0
        game.update(0, {})
    assert game.status == "lost"
    assert Encounter().players[0].health == 5


def test_diagonal_motion_is_normalized_and_clamped():
    game = Encounter()
    player = game.players[0]
    game.update(0.05, {0: (1, 1, False)})
    assert abs((player.x - 120) - (player.y - 270)) < 0.001
    player.x, player.y = 909, 484
    game.update(0.05, {0: (1, 1, False)})
    assert player.x <= 910 and player.y <= 485

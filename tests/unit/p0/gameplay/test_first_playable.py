"""Acceptance coverage for the deterministic solo encounter."""

from kaiju_guardians.gameplay.first_playable import Encounter


def test_solo_victory_requires_objectives_and_beacon():
    game = Encounter()
    assert game.status == "playing"
    game.x, game.y = 845, 270
    game.update(0, 0, 0, False)
    assert game.status == "playing"
    for enemy in game.enemies:
        game.x, game.y = enemy.x, enemy.y
        game.attack_cooldown = 0
        game.update(0, 0, 0, True)
    assert all(not enemy.alive for enemy in game.enemies)
    for crystal in list(game.crystals):
        game.x, game.y = crystal
        game.update(0, 0, 0, False)
    assert not game.crystals
    game.x, game.y = 845, 270
    game.update(0, 0, 0, False)
    assert game.status == "won"


def test_damage_defeat_and_restart_are_repeatable():
    game = Encounter()
    enemy = game.enemies[0]
    game.x, game.y = enemy.x, enemy.y
    for _ in range(5):
        game.damage_cooldown = 0
        game.update(0, 0, 0, False)
    assert game.status == "lost"
    fresh = Encounter()
    assert (fresh.x, fresh.y, fresh.health, fresh.crystals) == (
        120, 270, 5, [(300, 145), (510, 390), (735, 160)]
    )


def test_diagonal_motion_is_normalized_and_clamped():
    game = Encounter()
    game.update(0.05, 1, 1, False)
    assert abs((game.x - 120) - (game.y - 270)) < 0.001
    game.x, game.y = 909, 484
    game.update(0.05, 1, 1, False)
    assert game.x <= 910 and game.y <= 485

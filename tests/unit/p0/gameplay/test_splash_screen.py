"""Check character selection and its effect on the encounter."""

from kaiju_guardians.gameplay.first_playable import Encounter
from kaiju_guardians.gameplay.splash_screen import Lobby


def test_lobby_assigns_unique_characters_to_three_players():
    lobby = Lobby()
    lobby.set_player_count(3)
    lobby.select_slot(0)
    lobby.choose_role("Suko")
    lobby.select_slot(1)
    lobby.choose_role("Godzilla")
    assert lobby.roles == ["Suko", "Godzilla", "Kong"]
    game = Encounter.with_party(lobby.roles, lobby.player_count)
    assert [player.role for player in game.players] == lobby.roles
    assert all(player.active for player in game.players)


def test_selected_role_controls_speed_and_pulse_range():
    lobby = Lobby()
    lobby.choose_role("Suko")
    game = Encounter.with_party(lobby.roles, lobby.player_count)
    player = game.players[0]
    game.update(0.05, {0: (1, 0, False)})
    assert player.x == 133.5  # Suko moves at 270 units per second.
    enemy = game.enemies[0]
    enemy.x, enemy.y = player.x + 80, player.y
    game.update(0, {0: (0, 0, True)})
    assert enemy.alive  # Suko's pulse is focused within 76 units.


def test_lobby_clicks_change_count_slot_role_and_start():
    lobby = Lobby()
    assert not lobby.click(600, 120)  # Two players.
    assert lobby.player_count == 2
    assert not lobby.click(400, 175)  # Select player two.
    assert lobby.selected_slot == 1
    assert not lobby.click(100, 250)  # Choose Godzilla.
    assert lobby.roles[1] == "Godzilla"
    assert lobby.click(800, 480)  # Start.


def test_one_player_lobby_remains_ready_to_start():
    lobby = Lobby()
    game = Encounter.with_party(lobby.roles, lobby.player_count)
    assert game.players[0].active
    assert not game.players[1].active
    assert not game.players[2].active

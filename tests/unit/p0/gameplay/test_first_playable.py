"""Acceptance coverage for deterministic local cooperative play."""

from collections import defaultdict
from types import SimpleNamespace

import kaiju_guardians.gameplay.first_playable as playable
from kaiju_guardians.gameplay.first_playable import Encounter, _draw


class DummySurface:
    def fill(self, *_args, **_kwargs):
        pass

    def blit(self, *_args, **_kwargs):
        pass


class DummyFont:
    def __init__(self):
        self.rendered = []

    def render(self, text, *_args, **_kwargs):
        self.rendered.append(text)
        return DummyImage(text)


class DummyImage:
    def __init__(self, text):
        self.text = text

    def get_rect(self, **_kwargs):
        return SimpleNamespace()


class DummyDraw:
    @staticmethod
    def line(*_args, **_kwargs):
        pass

    @staticmethod
    def rect(*_args, **_kwargs):
        pass

    @staticmethod
    def circle(*_args, **_kwargs):
        pass

    @staticmethod
    def polygon(*_args, **_kwargs):
        pass

    @staticmethod
    def ellipse(*_args, **_kwargs):
        pass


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
    assert first.health == 0
    assert game.status == "playing"
    second.x, second.y = enemy.x, enemy.y
    for _ in range(5):
        second.damage_cooldown = 0
        game.update(0, {})
    assert game.status == "lost"
    assert Encounter().players[0].health == 5


def test_inactive_zero_health_player_cannot_rejoin():
    game = Encounter()
    game.toggle_player(1)
    player = game.players[1]
    player.health = 0
    player.active = False

    assert not game.toggle_player(1)
    assert player.health == 0
    assert not player.active


def test_shadow_counter_reports_cleared_progress():
    game = Encounter()
    game.crystals.pop()
    game.enemies[0].alive = False
    body = DummyFont()
    title = DummyFont()
    pg = SimpleNamespace(draw=DummyDraw(), SRCALPHA=1)

    _draw(DummySurface(), game, pg, title, body)

    assert "CRYSTALS 1/3    SHADOWS 1/3" in body.rendered


def test_diagonal_motion_is_normalized_and_clamped():
    game = Encounter()
    player = game.players[0]
    game.update(0.05, {0: (1, 1, False)})
    assert abs((player.x - 120) - (player.y - 270)) < 0.001
    player.x, player.y = 909, 484
    game.update(0.05, {0: (1, 1, False)})
    assert player.x <= 910
    assert player.y <= 485


def test_arrow_keys_move_solo_player_and_switch_to_player_two(monkeypatch):
    names = (
        "K_RIGHT", "K_LEFT", "K_DOWN", "K_UP", "K_d", "K_a",
        "K_s", "K_w", "K_SPACE", "K_RCTRL", "K_l", "K_j",
        "K_k", "K_i", "K_RETURN",
    )
    key_codes = {name: index for index, name in enumerate(names)}
    monkeypatch.setattr(playable, "pygame", SimpleNamespace(**key_codes))
    keys = defaultdict(int, {key_codes["K_RIGHT"]: 1})

    solo = Encounter()
    solo.update(0.05, playable._read_controls(keys, False))
    assert solo.players[0].x > 120

    coop = Encounter()
    coop.toggle_player(1)
    coop.update(0.05, playable._read_controls(keys, True))
    assert coop.players[0].x == 120
    assert coop.players[1].x > 120

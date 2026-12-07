"""Position indicators track slots and actual location rather than map selection."""
from unittest.mock import Mock

import pygame
import pytest

from kaiju_guardians.gameplay import first_playable, level_map, level_transitions
from kaiju_guardians.gameplay.player_markers import PLAYER_COLORS, draw_player_marker


@pytest.fixture
def canvas():
    pygame.font.init()
    yield pygame.Surface((960, 540)), pygame.font.Font(None, 28)
    pygame.font.quit()


def test_map_markers_stay_at_current_zone_when_selection_changes(canvas, monkeypatch):
    surface, font = canvas
    marker = Mock()
    monkeypatch.setattr(level_map, 'draw_player_marker', marker)
    campaign = level_map.CampaignMap(selected=4)
    campaign.draw(surface, pygame, font, font, unlocked=5, cleared={1, 2},
                  rewards=set(), roles=['Suko', 'Kong', 'Godzilla'],
                  active=[True, False, True], current_level=2)
    x, y = level_map.MAP_NODES[1]
    assert [(call.args[3], call.args[4]) for call in marker.call_args_list] == [
        (0, (x - 42, y)), (2, (x + 42, y))]


@pytest.mark.parametrize('kind', ['advance', 'defeat'])
def test_transition_preserves_active_player_positions(canvas, monkeypatch, kind):
    surface, font = canvas
    marker = Mock()
    monkeypatch.setattr(level_transitions, 'draw_player_marker', marker)
    game = first_playable.Encounter.with_party(['Suko', 'Godzilla', 'Kong'], 2, 3)
    game.players[1].health = 0
    transition = level_transitions.LevelTransition(kind)
    transition.draw(surface, pygame, font, font, players=game.players, reduced_motion=True)
    assert [call.args[3] for call in marker.call_args_list] == [0, 1]
    for call, player in zip(marker.call_args_list, game.players):
        assert call.args[4] == (player.x, player.y)
        assert call.kwargs['fallen'] == (not player.alive)


def test_badge_stays_on_canvas_and_uses_slot_color(canvas):
    surface, font = canvas
    recording = Mock(wraps=surface)
    recording.get_rect.return_value = surface.get_rect()
    draw_player_marker(recording, Mock(draw=Mock()), font, 2, (0, 0), fallen=True)
    label, rect = recording.blit.call_args.args
    assert surface.get_rect().contains(rect)
    assert any(label.get_at((x, y))[:3] == PLAYER_COLORS[2]
               for x in range(label.get_width()) for y in range(label.get_height()))

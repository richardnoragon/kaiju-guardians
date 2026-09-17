"""Real-surface coverage for every world atlas and the scenes consuming it."""

import pytest

from kaiju_guardians.gameplay.campaign_content import ZONES
from kaiju_guardians.gameplay.first_playable import Encounter, _draw
from kaiju_guardians.gameplay.first_playable_content import ROLES
from kaiju_guardians.gameplay.guardian_combat import Field
from kaiju_guardians.gameplay.world_sprites import (
    ASSETS,
    FRAME_RECTS,
    SHEETS,
    _sheet,
    draw_asset,
    frames,
    puzzle_asset,
)
from kaiju_guardians.gameplay.zone_npcs import NPCS


@pytest.fixture
def canvas():
    import pygame as pg

    pg.font.init()
    return pg, pg.Surface((960, 540)), pg.font.Font(None, 24)


def test_manifest_covers_campaign_characters_and_mechanisms():
    for zone in ZONES:
        assert {*zone.enemies, zone.boss, zone.shrine, zone.relic} <= ASSETS.keys()
    assert {npc["name"] for npc in NPCS} <= ASSETS.keys()
    for level, zone in enumerate(ZONES, 1):
        for chamber in zone.chambers:
            assert puzzle_asset(level, chamber.kind) in ASSETS


def test_all_atlas_frames_are_in_bounds_and_render_with_alpha(canvas):
    pg, surface, _ = canvas
    for name in SHEETS:
        sheet = _sheet(pg, name)
        assert sheet.get_flags() & pg.SRCALPHA
        assert len(FRAME_RECTS[name]) == 16
        for rect in FRAME_RECTS[name]:
            assert sheet.get_rect().contains(pg.Rect(rect))
    for name, (_, _, animated) in ASSETS.items():
        strip = frames(pg, name, (64, 64))
        assert len(strip) == (4 if animated else 1)
        for frame in strip:
            assert frame.get_at((0, 0)).a == 0
            assert frame.get_bounding_rect().width > 5
        before = pg.image.tobytes(strip[0], "RGBA")
        assert draw_asset(surface, pg, name, (50, 50), opacity=90)
        assert pg.image.tobytes(strip[0], "RGBA") == before


def test_all_zones_chambers_boss_phases_and_effects_render(canvas):
    pg, surface, font = canvas
    for level in range(1, 8):
        game = Encounter.with_party(list(ROLES), 3, level)
        game.combat.path_revealed = True
        for chamber in range(3):
            game.objective.chamber = chamber
            _draw(surface, game, pg, font, font)
        if game.sovereign:
            game.sovereign.started = True
            for phase in range(4):
                game.sovereign.phase = phase
                game.sovereign._summon(game)
                _draw(surface, game, pg, font, font)
    game = Encounter()
    for name, (sheet, _, _) in ASSETS.items():
        if SHEETS[sheet]["kind"] == "effect" and name != "atomic":
            game.combat.fields = [Field(name, 400, 300, "Godzilla")]
            _draw(surface, game, pg, font, font)
    game.combat.beams = [(100, 100, 350, 300, 1)]
    _draw(surface, game, pg, font, font)


def test_npc_dialogues_cutscenes_and_map_render(canvas):
    from kaiju_guardians.gameplay.cutscene_content import CUTSCENES
    from kaiju_guardians.gameplay.cutscenes import CutscenePlayer, _draw_scene
    from kaiju_guardians.gameplay.level_map import CampaignMap
    from kaiju_guardians.gameplay.zone_npcs import NpcVisit

    pg, surface, font = canvas
    for npc in NPCS:
        NpcVisit(npc).draw(surface, pg, font, font)
    for scene in CUTSCENES.values():
        _draw_scene(surface, CutscenePlayer(scene), pg, 0)
    atlas = CampaignMap()
    for camp in (False, True):
        atlas.camp = camp
        for tab in range(3):
            atlas.camp_tab = tab
            atlas.draw(
                surface,
                pg,
                font,
                font,
                unlocked=7,
                cleared=set(),
                rewards=set(),
                roles=list(ROLES),
                active=[True] * 3,
            )

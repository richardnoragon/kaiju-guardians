"""Campaign-map navigation, camp activities, and replay-safe progression."""

from types import SimpleNamespace

from kaiju_guardians.gameplay.first_playable import (
    Encounter,
    FirstPlayableSession,
    _restore_progress,
    _save_checkpoint,
)
from kaiju_guardians.gameplay.first_playable_content import ROLES
from kaiju_guardians.gameplay.level_map import (
    CAMP_RECT,
    MAP_NODES,
    NEXUS_RECT,
    CampaignMap,
)
from kaiju_guardians.gameplay.profile_screen import ProfileScreen
from kaiju_guardians.gameplay.profile_store import ProfileStore, Progress


def test_map_only_opens_unlocked_zones_and_tracks_regions():
    campaign_map = CampaignMap()
    assert campaign_map.click(MAP_NODES[0], 2) == 1
    assert campaign_map.click(MAP_NODES[1], 2) == 2
    assert campaign_map.click(MAP_NODES[2], 2) is None
    assert "glowing mission" in campaign_map.message
    campaign_map.select(1, 2)
    assert campaign_map.selected == 0
    assert campaign_map.click((CAMP_RECT[0] + 1, CAMP_RECT[1] + 1), 2) == "camp"
    campaign_map.camp = False
    assert campaign_map.click((NEXUS_RECT[0] + 1, NEXUS_RECT[1] + 1), 2) == "training"


def test_kaiju_camp_pebble_dash_earns_one_badge():
    campaign_map = CampaignMap(camp=True, camp_tab=2)
    rewards = set()
    for _ in range(3):
        campaign_map.play_pebble_dash(rewards)
    assert campaign_map.pebble_score == 3
    assert "Camp: Pebble Dash" in rewards
    campaign_map.play_pebble_dash(rewards)
    assert campaign_map.pebble_score == 3


def test_map_launch_preserves_party_rewards_upgrades_and_unlocks(tmp_path):
    session = FirstPlayableSession(ProfileStore(tmp_path), ProfileScreen())
    session.encounter = Encounter.with_party(["Suko", "Kong", "Godzilla"], 2, 4)
    session.encounter.unlocked_level = 5
    session.encounter.upgrades.cleared = {1, 2, 3, 4}
    session.encounter.rewards.add("Titan Relic")
    session._open_map()
    assert session.phase == "map"
    session._launch_map_zone(2)
    assert session.phase == "playing"
    assert session.encounter.level == 2
    assert session.encounter.unlocked_level == 5
    assert session.encounter.rewards == {"Titan Relic"}
    assert [player.role for player in session.encounter.players] == [
        "Suko",
        "Kong",
        "Godzilla",
    ]
    assert [player.active for player in session.encounter.players] == [True, True, False]


def test_camp_changes_guardian_for_the_next_map_mission(tmp_path, monkeypatch):
    import kaiju_guardians.gameplay.first_playable as playable

    pg = SimpleNamespace(
        KEYDOWN=1,
        MOUSEBUTTONDOWN=10,
        K_m=11,
        K_c=2,
        K_b=3,
        K_LEFT=4,
        K_RIGHT=5,
        K_1=6,
        K_2=7,
        K_3=8,
        K_f=9,
    )
    monkeypatch.setattr(playable, "pygame", pg)
    session = FirstPlayableSession(ProfileStore(tmp_path), ProfileScreen())
    session.encounter = Encounter.with_party(["Godzilla", "Kong", "Suko"], 1, 2)
    session._open_map()
    session._map_event(SimpleNamespace(type=pg.KEYDOWN, key=pg.K_c), None)
    session._map_event(SimpleNamespace(type=pg.KEYDOWN, key=pg.K_3), None)
    session._launch_map_zone(1)
    assert session.encounter.players[0].role == "Suko"


def test_map_unlocked_level_persists_and_replay_save_does_not_regress(tmp_path):
    store = ProfileStore(tmp_path)
    store.create("Player")
    game = Encounter.with_party(list(ROLES), 1, 2)
    game.unlocked_level = 5
    game.status = "won"
    assert "continue at level 5" in _save_checkpoint(store, "Player", game, False)
    progress = store.load("Player")
    assert progress.level == 5
    assert progress.highest_unlocked == 5
    lobby, restored = _restore_progress(progress)
    assert restored.level == 5
    assert restored.unlocked_level == 5
    store.save("Player", Progress(3, tuple(lobby.roles), (True, False, False), unlocked_level=5))
    assert store.load("Player").highest_unlocked == 5


def test_map_keyboard_events_launch_training_and_camp(tmp_path, monkeypatch):
    import kaiju_guardians.gameplay.first_playable as playable

    pg = SimpleNamespace(
        KEYDOWN=1,
        MOUSEBUTTONDOWN=2,
        K_m=3,
        K_b=4,
        K_c=5,
        K_t=6,
        K_LEFT=7,
        K_RIGHT=8,
        K_RETURN=9,
        K_f=10,
    )
    monkeypatch.setattr(playable, "pygame", pg)
    session = FirstPlayableSession(ProfileStore(tmp_path), ProfileScreen())
    session.encounter = Encounter.with_party(list(ROLES), 1, 3)
    session.encounter.unlocked_level = 3
    session._open_map()
    session._map_event(SimpleNamespace(type=pg.KEYDOWN, key=pg.K_c), None)
    assert session.campaign_map.camp
    session.campaign_map.camp_tab = 2
    session._map_event(SimpleNamespace(type=pg.KEYDOWN, key=pg.K_f), None)
    assert session.campaign_map.pebble_score == 1
    session._map_event(SimpleNamespace(type=pg.KEYDOWN, key=pg.K_b), None)
    assert not session.campaign_map.camp
    session._map_event(SimpleNamespace(type=pg.KEYDOWN, key=pg.K_t), None)
    assert session.phase == "training"

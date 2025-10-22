"""Unit tests covering the Kong character implementation."""

import pytest

from kaiju_guardians.characters.base.character_stats import Position
from kaiju_guardians.characters.factories.interfaces import CharacterType
from kaiju_guardians.characters.factories.kaiju_factory import KaijuFactory
from kaiju_guardians.characters.implementations.kong import Kong

pytestmark = pytest.mark.unit


class DummyCharacter:
    """Simple stub exposing the minimal synergy API."""

    def __init__(self, affinity: str, combat_style: str) -> None:
        self._affinity = affinity
        self._combat_style = combat_style

    def get_elemental_affinity(self) -> str:
        return self._affinity

    def get_combat_style(self) -> str:
        return self._combat_style


def test_kong_initializes_with_expected_defaults() -> None:
    kong = Kong()

    assert kong.name == "Kong"
    assert kong.character_type == "Primal Guardian"
    assert kong.stats.max_health == pytest.approx(650.0)
    assert kong.stats.max_energy == pytest.approx(250.0)
    assert kong.stats.speed == pytest.approx(70.0)
    assert kong.position.x == pytest.approx(0.0)
    assert kong.position.y == pytest.approx(0.0)


def test_kong_all_signature_abilities_exposed() -> None:
    kong = Kong()

    expected = {
        "barrel_throw",
        "thunder_fist",
        "climbing_leap",
        "primal_rage",
        "environmental_awareness",
    }

    assert set(kong.abilities.keys()) == expected

    thunder_fist = kong.get_ability("thunder_fist")
    assert thunder_fist.metadata.damage == pytest.approx(90.0)
    assert thunder_fist.metadata.elemental_type == "thunder"
    assert thunder_fist.metadata.cooldown == pytest.approx(6.0)


def test_kong_damage_resistances_and_vulnerabilities() -> None:
    kong = Kong(position=Position(2.0, 3.0))

    thunder_damage = kong.take_damage(100.0, "thunder")
    assert thunder_damage == pytest.approx(30.0)
    assert kong.stats.current_health == pytest.approx(620.0)

    kong.heal(999.0)
    fire_damage = kong.take_damage(100.0, "fire")
    assert fire_damage == pytest.approx(120.0)
    assert kong.stats.current_health == pytest.approx(530.0)


def test_kong_synergy_bonus_caps_at_expected_threshold() -> None:
    kong = Kong()
    allies = [
        DummyCharacter("atomic", "Area Control"),
        DummyCharacter("thunder", "Mobility Specialist"),
        DummyCharacter("wind", "Agile Scout"),
    ]

    bonus = kong.calculate_synergy_bonus(allies)
    assert bonus == pytest.approx(1.5)


def test_kaiju_factory_creates_kong_with_factory_defaults() -> None:
    factory = KaijuFactory()

    kong = factory.create_kong(level=3, position=Position(10.0, 25.0))

    assert isinstance(kong, Kong)
    assert kong.stats.level == 3
    assert kong.position.x == pytest.approx(10.0)
    assert kong.position.y == pytest.approx(25.0)
    stats = factory.get_creation_statistics()
    assert stats["characters_by_type"][CharacterType.KONG] >= 1

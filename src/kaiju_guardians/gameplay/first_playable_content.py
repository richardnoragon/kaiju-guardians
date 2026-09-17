"""Shared fixed content for the first playable encounter and lobby."""

from dataclasses import dataclass

WIDTH, HEIGHT = 960, 540
ROLES = ("Godzilla", "Kong", "Suko")
STARTS = ((120.0, 270.0), (120.0, 320.0), (120.0, 220.0))
SPEEDS = (220, 245, 270)
PULSE_RADII = (105, 88, 76)
COLORS = ((125, 219, 169), (247, 190, 101), (126, 197, 248))


@dataclass(frozen=True)
class LevelLayout:
    name: str
    crystals: tuple[tuple[float, float], ...]
    enemies: tuple[tuple[float, float], ...]
    beacon: tuple[float, float]
    background: tuple[int, int, int]
    accent: tuple[int, int, int]


# Stable order is also used by save migration and developer level selection.
from kaiju_guardians.gameplay.campaign_content import ZONES

_PALETTES = (
    ((20, 47, 40), (103, 227, 184)),
    ((12, 35, 58), (112, 220, 243)),
    ((48, 25, 29), (248, 148, 86)),
    ((25, 30, 48), (103, 202, 237)),
    ((52, 29, 22), (249, 180, 94)),
    ((36, 34, 55), (237, 192, 115)),
    ((25, 19, 53), (187, 158, 251)),
)
LEVELS = tuple(
    LevelLayout(
        zone.name.upper(),
        ((300, 145), (510, 425), (735, 160)),
        ((390, 275), (680, 330), (710, 260)),
        (845, 270 if index % 2 == 0 else 355),
        bg,
        accent,
    )
    for index, (zone, (bg, accent)) in enumerate(zip(ZONES, _PALETTES))
)

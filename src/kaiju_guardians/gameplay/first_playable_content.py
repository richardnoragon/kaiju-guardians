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


LEVELS = (
    LevelLayout(
        "TEMPLE CLEARING",
        ((300, 145), (510, 390), (735, 160)),
        ((390, 255), (680, 330), (710, 260)),
        (845, 270),
        (20, 47, 61),
        (103, 227, 184),
    ),
    LevelLayout(
        "CRYSTAL CAVERNS",
        ((265, 365), (480, 145), (715, 325)),
        ((385, 300), (605, 230), (740, 410)),
        (845, 375),
        (23, 34, 69),
        (129, 190, 246),
    ),
)

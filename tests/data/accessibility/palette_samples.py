"""Sample palettes and expected outputs for colorblind shader validation."""

from __future__ import annotations

from typing import Dict, List, Tuple

from kaiju_guardians.telemetry.ux.models import ColorblindMode

ColorTuple = Tuple[int, int, int]

SAMPLE_PALETTE: List[ColorTuple] = [
    (64, 96, 128),
    (200, 50, 30),
    (20, 220, 160),
    (250, 240, 20),
]

EXPECTED_TRANSFORMS: Dict[ColorblindMode, List[ColorTuple]] = {
    ColorblindMode.OFF: [
        (64, 96, 128),
        (200, 50, 30),
        (20, 220, 160),
        (250, 240, 20),
    ],
    ColorblindMode.PROTANOPIA: [
        (78, 78, 120),
        (135, 134, 35),
        (107, 108, 175),
        (246, 246, 73),
    ],
    ColorblindMode.DEUTERANOPIA: [
        (76, 74, 118),
        (144, 155, 36),
        (95, 80, 178),
        (246, 247, 86),
    ],
    ColorblindMode.TRITANOPIA: [
        (66, 114, 113),
        (192, 39, 40),
        (30, 186, 188),
        (250, 115, 124),
    ],
    ColorblindMode.MONOCHROME: [
        (90, 90, 90),
        (93, 93, 93),
        (153, 153, 153),
        (218, 218, 218),
    ],
}

__all__ = [
    "ColorTuple",
    "EXPECTED_TRANSFORMS",
    "SAMPLE_PALETTE",
]

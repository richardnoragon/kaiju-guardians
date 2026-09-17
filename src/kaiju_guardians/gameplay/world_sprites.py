"""Manifest-driven world artwork with cached source sheets and animation strips."""

import json
from functools import lru_cache
from math import atan2, degrees, hypot
from typing import Any

from kaiju_guardians.gameplay.guardian_sprites import SPRITE_DIR

SHEETS = json.loads((SPRITE_DIR / "world_manifest.json").read_text())
FRAME_RECTS = json.loads((SPRITE_DIR / "world_frames.json").read_text())
ASSETS = {
    name: (sheet, index, spec["animated"])
    for sheet, spec in SHEETS.items()
    for index, name in enumerate(spec["items"])
}


@lru_cache(maxsize=24)
def _sheet(pg: Any, name: str) -> Any:
    return pg.image.load(str(SPRITE_DIR / f"{name}.png"))


@lru_cache(maxsize=256)
def frames(pg: Any, name: str, size: tuple[int, int]) -> tuple[Any, ...]:
    sheet_name, index, animated = ASSETS[name]
    sheet = _sheet(pg, sheet_name)
    indices = range(index * 4, index * 4 + 4) if animated else (index,)
    rectangles = [FRAME_RECTS[sheet_name][cell] for cell in indices]
    max_width = max(rect[2] for rect in rectangles)
    max_height = max(rect[3] for rect in rectangles)
    scale = min(size[0] * 0.9 / max_width, size[1] * 0.9 / max_height)
    grounded = SHEETS[sheet_name]["kind"] in ("enemy", "npc")
    result = []
    for rect in rectangles:
        sprite = pg.transform.smoothscale(
            sheet.subsurface(rect),
            (max(1, round(rect[2] * scale)), max(1, round(rect[3] * scale))),
        )
        frame = pg.Surface(size, pg.SRCALPHA)
        target = sprite.get_rect(center=(size[0] // 2, size[1] // 2))
        if grounded:
            target.bottom = round(size[1] * 0.95)
        frame.blit(sprite, target)
        result.append(frame)
    return tuple(result)


def draw_asset(
    surface: Any,
    pg: Any,
    name: str,
    center: tuple[float, float],
    *,
    size: int | tuple[int, int] = 64,
    clock: float = 0,
    opacity: int = 255,
) -> bool:
    """Return False only for geometry-only adapters; missing artwork is an error."""
    if not hasattr(pg, "image") or not hasattr(pg, "transform"):
        return False
    dimensions = (size, size) if isinstance(size, int) else size
    strip = frames(pg, name, dimensions)
    frame = strip[int(clock * 6) % len(strip)]
    if opacity != 255:
        frame = frame.copy()
        frame.set_alpha(opacity)
    surface.blit(frame, frame.get_rect(center=tuple(map(round, center))))
    return True


def draw_beam(surface: Any, pg: Any, start: tuple, end: tuple, clock: float) -> bool:
    """Rotate a horizontal atomic strip along the actual combat ray."""
    if not hasattr(pg, "image") or not hasattr(pg, "transform"):
        return False
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = hypot(dx, dy)
    if length < 1:
        return True
    strip = frames(pg, "atomic", (256, 48))
    frame = pg.transform.smoothscale(strip[int(clock * 12) % 4], (round(length), 34))
    frame = pg.transform.rotate(frame, -degrees(atan2(dy, dx)))
    surface.blit(
        frame, frame.get_rect(center=((start[0] + end[0]) / 2, (start[1] + end[1]) / 2))
    )
    return True


ZONE_DECOR = (
    ("Temple Pillar", "Temple Vine"),
    ("Cavern Crystal", "Cavern Rock"),
    ("Tunnel Vent", "Tunnel Ridge"),
    ("City Tower", "City Barrier"),
    ("Volcanic Rock", "Lava Pool"),
    ("Arena Pillar", "Arena Gong"),
    ("Rift Gate", "Rift Island"),
)


def puzzle_asset(level: int, kind: str) -> str:
    """Use the same puzzle mechanics with zone-specific visual mechanisms."""
    if kind == "mirrors":
        return {3: "Puzzle Valve", 4: "Puzzle Circuit", 5: "Puzzle Conduit"}.get(
            level, "Puzzle Mirror"
        )
    if kind == "race":
        return "Puzzle Pump" if level == 4 else "Puzzle Checkpoint"
    if kind == "sequence":
        return {4: "Puzzle Tower", 5: "Puzzle Conduit", 6: "Puzzle Pillar"}.get(
            level, "Puzzle Glyph"
        )
    return {
        "plates": "Puzzle Statue",
        "memory": "Puzzle Drum",
        "timed": "Puzzle Platform",
        "harmony": "Puzzle Sigil",
    }[kind]

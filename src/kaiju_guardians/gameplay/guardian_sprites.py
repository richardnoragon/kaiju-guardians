"""Cached, display-independent sprite sheets for the three playable guardians."""

from functools import lru_cache
from pathlib import Path
from typing import Any


SPRITE_DIR = Path(__file__).with_name("sprites")
ROWS = {"idle": 0, "walk": 1, "attack": 2, "hurt": 3}


@lru_cache(maxsize=24)
def _frames(pg: Any, role: str, size: int, left: bool) -> tuple[Any, ...]:
    sheet = pg.image.load(str(SPRITE_DIR / f"{role.lower()}.png"))
    width, height = sheet.get_size()
    frames = []
    for row in range(4):
        for column in range(4):
            # Fractional grid boundaries preserve every pixel of generated sheets.
            x, y = round(column * width / 4), round(row * height / 4)
            right, bottom = round((column + 1) * width / 4), round((row + 1) * height / 4)
            frame = sheet.subsurface(
                (x, y, right - x, bottom - y)
            )
            frame = pg.transform.smoothscale(frame, (size, size))
            if left:
                frame = pg.transform.flip(frame, True, False)
            frames.append(frame)
    return tuple(frames)


def draw_guardian(
    surface: Any,
    pg: Any,
    role: str,
    center: tuple[int, int],
    *,
    state: str = "idle",
    elapsed: float = 0,
    left: bool = False,
    size: int = 80,
    fallen: bool = False,
) -> bool:
    """Draw a frame; allow geometry-only render adapters to retain their fallback."""
    if not hasattr(pg, "image") or not hasattr(pg, "transform"):
        return False
    column = min(3, int(elapsed * 18)) if state == "attack" else int(elapsed * 8) % 4
    if fallen:
        state, column = "hurt", 3
    frame = _frames(pg, role, size, left)[ROWS[state] * 4 + column]
    if fallen:
        frame = frame.copy()
        frame.set_alpha(110)
    surface.blit(frame, frame.get_rect(center=center))
    return True

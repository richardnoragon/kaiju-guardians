"""Index transparent gutters in generated atlases without modifying the PNGs.

Run with the project's Python environment after replacing any world atlas.
Only frame rectangles are written; source artwork and alpha remain intact.
"""

import json
from itertools import pairwise
from pathlib import Path

import pygame

ROOT = Path(__file__).resolve().parents[2]
SPRITES = ROOT / "src/kaiju_guardians/gameplay/sprites"


def boundaries(counts):
    length = len(counts)
    cuts = [0]
    for index in (1, 2, 3):
        target = round(length * index / 4)
        radius = round(length * 0.105)
        candidates = range(target - radius, target + radius)
        # Prefer genuinely empty gutters, then the nearest nominal grid line.
        cut = min(candidates, key=lambda p: (int(counts[p]), abs(p - target)))
        left = right = cut
        while left > target - radius and counts[left - 1] == counts[cut]:
            left -= 1
        while right + 1 < target + radius and counts[right + 1] == counts[cut]:
            right += 1
        cuts.append((left + right) // 2)
    return cuts + [length]


def main():
    manifest = json.loads((SPRITES / "world_manifest.json").read_text())
    result = {}
    for name in manifest:
        path = SPRITES / f"{name}.png"
        if not path.exists():
            raise FileNotFoundError(path)
        sheet = pygame.image.load(str(path))
        alpha = pygame.surfarray.array_alpha(sheet)
        visible = alpha > 16
        rows = boundaries(visible.sum(axis=0))
        rects = []
        for top, bottom in pairwise(rows):
            columns = boundaries(visible[:, top:bottom].sum(axis=1))
            for left, right in pairwise(columns):
                cell = sheet.subsurface((left, top, right - left, bottom - top))
                bounds = cell.get_bounding_rect(min_alpha=1)
                if not bounds.width or not bounds.height:
                    raise ValueError(f"Empty frame in {name}: {len(rects)}")
                rects.append([left + bounds.x, top + bounds.y, bounds.w, bounds.h])
        result[name] = rects
        print(name, sheet.get_size(), "16 frames indexed")
    (SPRITES / "world_frames.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()

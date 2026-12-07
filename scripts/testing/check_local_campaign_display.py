"""Measure windowed campaign pacing using the runtime's clock.tick(60) limiter.

Run from outside the checkout with an installed candidate. Audio remains muted.
"""

import argparse
import json
import os
import statistics
import time
from pathlib import Path

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, default=360)
    args = parser.parse_args()
    if args.frames < 2:
        parser.error("--frames must be at least two")
    import pygame as pg
    import kaiju_guardians
    from kaiju_guardians.gameplay.first_playable import Encounter, _draw
    from kaiju_guardians.gameplay.first_playable_content import ROLES

    pg.init()
    records = []
    canvas = pg.Surface((960, 540))
    title, body = pg.font.Font(None, 48), pg.font.Font(None, 28)
    try:
        for size in ((1280, 720), (1920, 1080)):
            screen = pg.display.set_mode(size)
            pg.display.set_caption("Kaiju Guardians - automated pacing check")
            for level in (1, 7):
                game = Encounter.with_party(list(ROLES), 3, level)
                for player in game.players:
                    player.damage_cooldown = 10000
                clock = pg.time.Clock()
                previous = time.perf_counter()
                intervals = []
                for frame in range(args.frames + 60):
                    dt = clock.tick(60) / 1000
                    if any(e.type == pg.QUIT for e in pg.event.get()):
                        raise RuntimeError("Display check cancelled")
                    game.update(dt, {})
                    _draw(canvas, game, pg, title, body)
                    screen.blit(pg.transform.smoothscale(canvas, size), (0, 0))
                    pg.display.flip()
                    now = time.perf_counter()
                    if frame >= 60:
                        intervals.append((now - previous) * 1000)
                    previous = now
                ordered = sorted(intervals)
                records.append(
                    {
                        "resolution": list(size),
                        "level": level,
                        "frames": len(intervals),
                        "mean_fps": 1000 / statistics.mean(intervals),
                        "median_interval_ms": statistics.median(intervals),
                        "p95_interval_ms": ordered[int(len(ordered) * 0.95)],
                        "max_interval_ms": max(intervals),
                        "intervals_over_33_33_ms": sum(
                            t > 1000 / 30 for t in intervals
                        ),
                    }
                )
        result = {
            "driver": pg.display.get_driver(),
            "package_path": str(Path(kaiju_guardians.__file__).resolve()),
            "method": "Three stationary damage-protected guardians; tick(60); 60 warmup frames; software display flip; no compositor presentation timestamps",
            "measurements": records,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
    finally:
        pg.quit()


if __name__ == "__main__":
    main()

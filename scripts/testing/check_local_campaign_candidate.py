"""Exercise an installed local playable and measure headless frame work.

Run with the candidate environment's Python from outside the checkout:
  python /path/to/check_local_campaign_candidate.py --output /tmp/candidate-results
No source path is injected. Dummy SDL measurements are not display FPS claims.
"""

import argparse
import hashlib
import json
import os
import platform
import statistics
import tempfile
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--frames", type=int, default=180)
    args = parser.parse_args()
    if args.frames < 1:
        parser.error("--frames must be positive")
    args.output.mkdir(parents=True, exist_ok=True)
    import pygame as pg
    import kaiju_guardians
    from kaiju_guardians.gameplay import first_playable as playable
    from kaiju_guardians.gameplay.combat_audio import SOUND_DIR
    from kaiju_guardians.gameplay.first_playable_content import ROLES
    from kaiju_guardians.gameplay.profile_screen import ProfileScreen
    from kaiju_guardians.gameplay.profile_store import ProfileStore, Progress

    pg.init()
    canvas = pg.Surface((960, 540))
    title, body = pg.font.Font(None, 48), pg.font.Font(None, 28)
    result = {
        "platform": platform.platform(),
        "python": platform.python_version(),
        "pygame": pg.version.ver,
        "package_path": str(Path(kaiju_guardians.__file__).resolve()),
        "video_driver": pg.display.get_driver(),
        "method": "60 warmup frames; uncapped update + draw + smoothscale + flip; selected SDL driver; no sleep",
        "frames_per_case": args.frames,
        "timings": [],
    }
    # Decode every bundled combat sound through a real mixer using dummy output.
    manifest = json.loads((SOUND_DIR / "manifest.json").read_text())
    for filename in manifest.values():
        assert pg.mixer.Sound(str(SOUND_DIR / filename)).get_length() > 0
    result["decoded_combat_sounds"] = len(manifest)
    with tempfile.TemporaryDirectory(prefix="kaiju-candidate-profiles-") as directory:
        store = ProfileStore(Path(directory))
        store.create("Candidate")
        store.complete_training("Candidate")
        for level in range(1, 8):
            store.save("Candidate", Progress(level, tuple(ROLES), (True, True, True)))
            assert ProfileStore(Path(directory)).load("Candidate").level == level
        result["checkpoint_roundtrips"] = 7
        session = playable.FirstPlayableSession(
            store, ProfileScreen(), username="Candidate"
        )
        for phase in ("profile", "splash", "map", "journal", "upgrades"):
            session.phase = phase
            session.draw(canvas, pg, title, body, 0)
            pg.image.save(canvas, str(args.output / f"{phase}.png"))
        session.start_training()
        session.draw(canvas, pg, title, body, 0)
        pg.image.save(canvas, str(args.output / "training.png"))
        for size in ((320, 240), (1280, 720), (1920, 1080), (1001, 701)):
            screen = pg.display.set_mode(size)
            for level in range(1, 8):
                game = playable.Encounter.with_party(list(ROLES), 3, level)
                # Avoid stationary-player knockouts while timing live enemy updates.
                for player in game.players:
                    player.damage_cooldown = 10000
                timings = []
                for frame in range(args.frames + 60):
                    begin = time.perf_counter_ns()
                    pg.event.pump()
                    game.update(1 / 60, {})
                    playable._draw(canvas, game, pg, title, body)
                    scale = min(size[0] / 960, size[1] / 540)
                    image = pg.transform.smoothscale(
                        canvas, (int(960 * scale), int(540 * scale))
                    )
                    screen.fill((8, 16, 28))
                    screen.blit(image, image.get_rect(center=screen.get_rect().center))
                    pg.display.flip()
                    elapsed = (time.perf_counter_ns() - begin) / 1e6
                    if frame >= 60:
                        timings.append(elapsed)
                ordered = sorted(timings)
                result["timings"].append(
                    {
                        "resolution": list(size),
                        "level": level,
                        "players": 3,
                        "median_ms": round(statistics.median(timings), 3),
                        "p95_ms": round(
                            ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))], 3
                        ),
                        "max_ms": round(max(timings), 3),
                        "over_16_67_ms": sum(t > 1000 / 60 for t in timings),
                    }
                )
                if size == (1280, 720):
                    pg.image.save(screen, str(args.output / f"zone_{level}.png"))
        # Enter the actual launch loop, render one frame, then quit cleanly.
        original_get = pg.event.get
        calls = 0

        def quit_after_frame():
            nonlocal calls
            calls += 1
            return [] if calls == 1 else [pg.event.Event(pg.QUIT)]

        pg.event.get = quit_after_frame
        os.environ["KAIJU_GUARDIANS_SAVE_DIR"] = directory
        try:
            assert playable.run((1280, 720)) == 0
        finally:
            pg.event.get = original_get
        result["launcher_smoke"] = "passed: render then clean quit"
    pg.quit()
    result["screenshots"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(args.output.glob("*.png"))
    }
    (args.output / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        json.dumps(
            {k: v for k, v in result.items() if k not in ("timings", "screenshots")},
            indent=2,
        )
    )
    print("Worst p95 frame work (ms):", max(t["p95_ms"] for t in result["timings"]))


if __name__ == "__main__":
    main()

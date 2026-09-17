"""Text-led, skippable cinematics for the playable campaign.

Bundled sprites, procedural backdrops, and quiet cues illustrate the story.
Dialogue waits for the player; animation never advances or dismisses the text.
"""

from __future__ import annotations

from array import array
from dataclasses import dataclass
from math import cos, exp, pi, sin
from pathlib import Path
from typing import Any

from kaiju_guardians.gameplay.cutscene_content import CUTSCENES, Cutscene


@dataclass
class CutscenePlayer:
    scene: Cutscene
    line: int = 0
    elapsed: float = 0.0
    finished: bool = False
    reduced_motion: bool = False

    @classmethod
    def open(cls, key: str) -> CutscenePlayer:
        return cls(CUTSCENES[key])

    def update(self, dt: float) -> None:
        if not self.finished and not self.reduced_motion:
            self.elapsed += min(0.1, max(0.0, dt))

    def advance(self) -> None:
        if self.line + 1 < len(self.scene.lines):
            self.line += 1
        else:
            self.finished = True

    def skip(self) -> None:
        self.finished = True

    @property
    def shot(self) -> int:
        return min(2, self.line * 3 // len(self.scene.lines))


def wrapped_lines(text: str, font: Any, width: int) -> list[str]:
    """Wrap subtitles using actual font metrics, keeping all narration visible."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and font.size(candidate)[0] > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def draw_cutscene(
    surface: Any,
    player: CutscenePlayer,
    pg: Any,
    title: Any,
    body: Any,
    roles: list[str],
    *,
    muted: bool = False,
) -> None:
    scene = player.scene
    surface.fill(scene.background)
    # Keep camera movement isolated from the static, high-contrast subtitles.
    art = pg.Surface((960, 350))
    art.fill(scene.background)
    t = 0.0 if player.reduced_motion else player.elapsed
    _draw_scene(art, player, pg, t)
    if player.shot == 2 or scene.key in ("rift", "sovereign", "sovereign_restored"):
        _draw_guardians(art, pg, roles, scene.accent, t)
    art = _camera_frame(art, player, pg, t)
    surface.blit(art, (0, 44))
    pg.draw.rect(surface, (8, 14, 24), (0, 0, 960, 48))
    surface.blit(title.render(scene.title.upper(), True, scene.accent), (24, 5))
    pg.draw.rect(surface, (8, 14, 24), (0, 394, 960, 146))
    surface.blit(body.render("NARRATOR", True, scene.accent), (28, 403))
    for index, text in enumerate(wrapped_lines(scene.lines[player.line], body, 900)):
        surface.blit(body.render(text, True, (245, 247, 251)), (28, 431 + index * 26))
    sound = "off" if muted else "on"
    motion = "still" if player.reduced_motion else "animated"
    hint = (
        f"F / click: next   F6: skip   V: sound {sound}   "
        f"H: {motion}   {player.line + 1}/{len(scene.lines)}"
    )
    surface.blit(body.render(hint, True, (183, 204, 219)), (28, 508))


def _camera_frame(art: Any, player: CutscenePlayer, pg: Any, t: float) -> Any:
    # Each shot has its own framing; optional drift stays behind the subtitles.
    key, shot = player.scene.key.removesuffix("_restored"), player.shot
    frames = {
        "verdant": ((1.0, 480, 175), (1.3, 420, 210), (2.0, 480, 240)),
        "ashen": ((1.0, 480, 175), (1.7, 480, 110), (1.15, 480, 145)),
        "echoing": ((1.0, 480, 175), (1.25, 480, 210), (1.4, 480, 190)),
        "clockwork": ((1.6, 460, 170), (1.0, 480, 175), (1.0, 480, 175)),
        "rift": ((1.0, 480, 175), (1.0, 480, 175), (1.1, 480, 175)),
        "sovereign": ((1.6, 480, 180), (1.0, 480, 175), (1.0, 480, 175)),
    }
    zoom, cx, cy = frames[key][shot]
    if not player.reduced_motion:
        cx += 8 * sin(t * 0.3)
    image = pg.transform.smoothscale(art, (int(960 * zoom), int(350 * zoom)))
    frame = pg.Surface((960, 350))
    frame.fill(player.scene.background)
    frame.blit(image, (int(480 - cx * zoom), int(175 - cy * zoom)))
    if key == "rift" and shot == 2 and not player.reduced_motion:
        rotated = pg.transform.rotozoom(frame, min(t * 18, 360), 1.35)
        frame.blit(rotated, rotated.get_rect(center=(480, 175)))
    if key == "echoing" and not player.reduced_motion:
        frame.set_alpha(min(255, int(100 + t * 80)))
    return frame


def _draw_scene(art: Any, player: CutscenePlayer, pg: Any, t: float) -> None:
    key = player.scene.key.removesuffix("_restored")
    color = player.scene.accent
    renderer = {
        "verdant": _draw_verdant,
        "ashen": _draw_ashen,
        "echoing": _draw_echoing,
        "clockwork": _draw_clockwork,
    }.get(key, _draw_cosmic)
    renderer(art, player, pg, t, color)
    from kaiju_guardians.gameplay.world_sprites import draw_asset

    props = {
        "verdant": ("Temple Pillar", "Temple Vine"),
        "ashen": ("Volcanic Rock", "Lava Pool"),
        "echoing": ("Cavern Crystal", "Echo Crystal Shrine"),
        "clockwork": ("City Tower", "Puzzle Circuit"),
        "rift": ("Rift Island", "Rift Gate"),
        "sovereign": ("Rift Island", "Rift Echo"),
    }[key]
    for x in (110, 850):
        draw_asset(art, pg, props[0], (x, 255), size=170, clock=t)
    draw_asset(art, pg, props[1], (480, 215), size=150, clock=t)


def _draw_verdant(
    art: Any, player: CutscenePlayer, pg: Any, t: float, color: tuple
) -> None:
    for x in (170, 340, 620, 790):
        pg.draw.rect(art, (62, 91, 74), (x, 105, 62, 230))
        pg.draw.circle(art, (87, 121, 87), (x + 31, 104), 40)
        for y in range(100, 330, 22):
            sway = int(12 * sin(t * 0.4 + y))
            pg.draw.ellipse(art, color, (x + sway, y, 24, 10))
    bloom = 14 + int(8 * min(t / 6, 1)) + player.shot * 6
    for angle in range(0, 360, 60):
        r = angle * pi / 180
        pg.draw.circle(
            art,
            (231, 169, 211),
            (480 + int(bloom * cos(r)), 248 + int(bloom * sin(r))),
            bloom,
        )
    pg.draw.circle(art, (248, 226, 127), (480, 248), 12)


def _draw_ashen(
    art: Any, player: CutscenePlayer, pg: Any, t: float, color: tuple
) -> None:
    pg.draw.polygon(art, (97, 46, 42), ((110, 335), (480, 75), (850, 335)))
    pg.draw.ellipse(art, color, (350, 64, 260, 64))
    for i in range(9):
        x = 240 + i * 58
        pg.draw.line(art, color, (480, 104), (x + int(12 * sin(t + i)), 350), 7)
    if player.shot == 2:
        pg.draw.polygon(
            art,
            (255, 222, 139),
            (
                (290, 72),
                (445, 140),
                (480, 100),
                (515, 140),
                (670, 72),
                (540, 215),
                (480, 176),
                (420, 215),
            ),
        )


def _draw_echoing(
    art: Any, player: CutscenePlayer, pg: Any, t: float, color: tuple
) -> None:
    for x in (190, 380, 570, 760):
        pg.draw.rect(art, (33, 76, 101), (x, 140, 36, 180))
        pg.draw.circle(art, color, (x + 18, 142), 10)
    for i in range(7):
        radius = 40 + i * 42 + int(12 * sin(t * 0.4))
        pg.draw.ellipse(
            art, color, (480 - radius, 210 - radius // 4, radius * 2, radius // 2), 2
        )
    if player.shot == 2:
        for x in (310, 480, 650):
            pg.draw.circle(art, (90, 142, 165), (x, 170), 16)
            pg.draw.line(art, (90, 142, 165), (x, 187), (x, 240), 9)


def _draw_clockwork(
    art: Any, player: CutscenePlayer, pg: Any, t: float, color: tuple
) -> None:
    pg.draw.rect(art, (68, 62, 69), (395, 30, 170, 300))
    for x, y, radius, direction in (
        (320, 200, 85, 1),
        (570, 210, 110, -1),
        (480, 90, 48, 1),
    ):
        pg.draw.circle(art, color, (x, y), radius, 8)
        for i in range(12):
            angle = i * pi / 6 + t * 0.2 * direction
            pg.draw.line(
                art,
                color,
                (
                    x + int((radius - 20) * cos(angle)),
                    y + int((radius - 20) * sin(angle)),
                ),
                (
                    x + int((radius + 12) * cos(angle)),
                    y + int((radius + 12) * sin(angle)),
                ),
                12,
            )


def _draw_cosmic(
    art: Any, player: CutscenePlayer, pg: Any, t: float, color: tuple
) -> None:
    key = player.scene.key.removesuffix("_restored")
    angle = t * 0.12 if key == "rift" else 0.0
    points = []
    for i in range(48):
        radius = 65 + (i * 43) % 390
        a = i * 2.4 + angle
        point = (480 + int(radius * cos(a)), 180 + int(radius * 0.4 * sin(a)))
        pg.draw.circle(art, color, point, 2 + i % 3)
        points.append(point)
    if player.shot > 0:
        pg.draw.lines(art, color, False, points[::6], 2)
    radius = 100 if key == "rift" else max(12, 100 - int(min(t, 10) * 8))
    pg.draw.ellipse(art, color, (480 - radius, 60, radius * 2, 240), 5)
    if key == "sovereign":
        pg.draw.circle(art, (255, 243, 207), (480, 180), max(8, radius // 3))


def _draw_guardians(
    art: Any, pg: Any, roles: list[str], color: tuple, t: float
) -> None:
    from kaiju_guardians.gameplay.guardian_sprites import draw_guardian

    for index, role in enumerate(roles):
        x = 420 + index * 60
        y = 290 + int(3 * sin(t * 0.5 + index))
        if draw_guardian(art, pg, role, (x, y + 8), size=78, elapsed=t):
            continue
        pg.draw.circle(art, (10, 20, 32), (x, y), 19)
        pg.draw.polygon(art, (10, 20, 32), ((x - 20, y + 40), (x, y), (x + 20, y + 40)))
        pg.draw.line(art, color, (x - 18, y + 8), (x - 32, y - 5), 3)


class CutsceneAudio:
    """Own one cue channel; gracefully support missing audio devices."""

    def __init__(self) -> None:
        self.channel: Any = None
        self.muted = False
        self.voice_channel: Any = None
        self.voice_cache: dict[tuple[str, int], Any] = {}
        self.cache: dict[tuple, Any] = {}

    def stop(self) -> None:
        if self.voice_channel is not None:
            self.voice_channel.stop()
            self.voice_channel = None
        if self.channel is not None:
            self.channel.stop()
            self.channel = None

    def play(self, pg: Any, scene: Cutscene, line: int = 0) -> None:
        self.stop()
        if self.muted or pg is None:
            return
        try:
            settings = pg.mixer.get_init()
            if settings is None or settings[1] != -16:
                return
            rate, _format, channels = settings
            key = (scene.key, rate, channels)
            if key not in self.cache:
                samples = synthesized_cue(scene, rate, channels)
                self.cache[key] = pg.mixer.Sound(buffer=samples)
            self.channel = self.cache[key].play()
            self.play_line(pg, scene, line)
        except (AttributeError, RuntimeError, pg.error):
            self.channel = None

    def play_line(self, pg: Any, scene: Cutscene, line: int) -> None:
        """Replace spoken audio whenever its matching subtitle changes."""
        if self.voice_channel is not None:
            self.voice_channel.stop()
            self.voice_channel = None
        if self.muted or pg is None:
            return
        try:
            if pg.mixer.get_init() is None:
                return
            key = (scene.key, line)
            if key not in self.voice_cache:
                path = Path(__file__).with_name("narration") / f"{scene.key}_{line}.wav"
                self.voice_cache[key] = pg.mixer.Sound(str(path))
            self.voice_channel = self.voice_cache[key].play()
        except (OSError, AttributeError, RuntimeError, pg.error):
            self.voice_channel = None


def synthesized_cue(scene: Cutscene, rate: int, channels: int) -> array:
    """Four soft instrument-like phrases, with a fade to silence (no voice)."""
    samples = array("h")
    for index in range(rate * 4):
        t = index / rate
        beat = min(3, int(t))
        local = t - beat
        note = scene.notes[beat]
        envelope = min(1.0, local * 30) * exp(-local * 3) * min(1.0, (4 - t) * 2)
        value = sin(2 * pi * note * t) + 0.3 * sin(2 * pi * note * 2 * t)
        if scene.key in ("ashen", "clockwork"):
            value += 0.4 * sin(2 * pi * 55 * local) * exp(-local * 15)
        sample = int(2200 * envelope * value)
        samples.extend([sample] * channels)
    return samples

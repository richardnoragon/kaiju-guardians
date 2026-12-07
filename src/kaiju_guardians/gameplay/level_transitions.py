"""Brief procedural beacon animations and synthesized campaign outcome cues."""

from array import array
from dataclasses import dataclass
from math import cos, exp, pi, sin
from typing import Any

from kaiju_guardians.gameplay.player_markers import draw_player_marker


@dataclass
class LevelTransition:
    kind: str
    destination: str = ""
    elapsed: float = 0.0
    duration: float = 1.8

    def update(self, dt: float) -> bool:
        self.elapsed = min(self.duration, self.elapsed + max(0, dt))
        return self.elapsed >= self.duration

    def draw(self, surface, pg, title, body, *, reduced_motion=False, muted=False, players=()):
        progress = min(1, self.elapsed / self.duration)
        advancing = self.kind == "advance"
        color = (135, 239, 211) if advancing else (231, 156, 146)
        overlay = pg.Surface(surface.get_size(), pg.SRCALPHA)
        overlay.fill((8, 17, 32, int(180 + 45 * progress)))
        surface.blit(overlay, (0, 0))
        center = (480, 215)
        motion = 0.5 if reduced_motion else progress
        for ring in range(3):
            radius = int(30 + ring * 24 + (35 * motion if advancing else -20 * motion))
            pg.draw.circle(surface, color, center, radius, 2)
        for index in range(18):
            angle = index * 2 * pi / 18 + (motion if advancing else 0)
            radius = 38 + 54 * motion
            x = int(center[0] + cos(angle) * radius)
            y = int(
                center[1] + sin(angle) * radius + (20 * motion if not advancing else 0)
            )
            pg.draw.circle(surface, color, (x, y), 3)
        if advancing:
            points = [(480, 175), (505, 215), (480, 255), (455, 215)]
            pg.draw.polygon(surface, color, points, 3)
        else:
            # A split beacon sinks gently; no flashing or camera shake.
            gap = int(5 + 18 * motion)
            pg.draw.lines(
                surface,
                color,
                False,
                [(480 - gap, 175), (455 - gap, 215), (480 - gap, 255)],
                4,
            )
            pg.draw.lines(
                surface,
                color,
                False,
                [(480 + gap, 175), (505 + gap, 215), (480 + gap, 255)],
                4,
            )
        for slot, player in enumerate(players):
            if player.active:
                draw_player_marker(surface, pg, body, slot, (player.x, player.y),
                                   fallen=not player.alive)
        heading = "BEACON RESTORED" if advancing else "GUARDIANS DOWN"
        subtitle = (
            f"Journey to {self.destination}"
            if advancing
            else "Regroup and try again. Your saved progress is safe."
        )
        footer = f"F6 skip   H reduced motion   V sound: {'off' if muted else 'on'}"
        for font, text, y in (
            (title, heading, 350),
            (body, subtitle, 397),
            (body, footer, 480),
        ):
            image = font.render(text, True, color)
            surface.blit(image, image.get_rect(center=(480, y)))


def transition_samples(kind: str, rate: int, channels: int) -> array:
    """A rising beacon arpeggio or a soft descending defeat chord, signed PCM16."""
    notes = (
        (261.63, 329.63, 392.0, 523.25)
        if kind == "advance"
        else (293.66, 246.94, 196.0, 146.83)
    )
    samples = array("h")
    duration = 1.6
    for index in range(int(rate * duration)):
        t = index / rate
        value = 0.0
        for step, frequency in enumerate(notes):
            age = t - step * 0.22
            if age >= 0:
                envelope = min(1, age / 0.015) * exp(-3.5 * age)
                value += sin(2 * pi * frequency * age) * envelope
        fade = min(1, (duration - t) / 0.15)
        samples.extend([int(3200 * value * fade)] * channels)
    return samples


class TransitionAudio:
    def __init__(self):
        self.channel: Any = None
        self.cache = {}

    def stop(self, pg):
        if self.channel is not None:
            try:
                self.channel.stop()
            except (AttributeError, RuntimeError, pg.error):
                pass
            self.channel = None

    def play(self, pg, kind, *, muted=False):
        self.stop(pg)
        if muted:
            return
        try:
            settings = pg.mixer.get_init()
            if settings is None or settings[1] != -16:
                return
            # Combat reserves channels 0–11; leave room for outcome cues.
            pg.mixer.set_num_channels(max(16, pg.mixer.get_num_channels()))
            rate, _, channels = settings
            key = (kind, settings)
            if key not in self.cache:
                self.cache[key] = pg.mixer.Sound(
                    buffer=transition_samples(kind, rate, channels)
                )
            self.channel = self.cache[key].play()
        except (AttributeError, RuntimeError, pg.error):
            self.channel = None

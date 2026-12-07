"""Queued combat cues, separate from rules and safe without an audio device."""

import json
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from kaiju_guardians.gameplay.health_feedback import health_band

SOUND_DIR = Path(__file__).with_name("sounds")


@dataclass(frozen=True)
class SoundEvent:
    cue: str
    x: float = 480
    priority: int = 1
    health_ratio: float = 1.0


def cue_name(kind: str, name: str) -> str:
    return f"{kind}:{name}"


class CombatAudio:
    """Cache WAVs and reserve channels so impacts cannot bury elimination cues."""

    def __init__(self) -> None:
        self.muted = False
        self.volume = 0.55
        self.cache: dict[str, Any] = {}
        self.channels: list[Any] = []
        self.manifest: dict[str, str] | None = None
        self.device = None

    def stop(self) -> None:
        for channel in self.channels:
            channel.stop()

    def stop_attacks(self) -> None:
        for channel in self.channels[:6]:
            channel.stop()

    def play_pending(self, pg: Any, events: deque[SoundEvent]) -> None:
        pending = list(events)
        events.clear()  # Never replay stale effects when unmuting/reconnecting.
        if self.muted or not pending or pg is None or not hasattr(pg, "mixer"):
            return
        try:
            settings = pg.mixer.get_init()
            if settings is None:
                return
            if self.device != settings or not self.channels:
                self.cache.clear()
                self.device = settings
                pg.mixer.set_num_channels(max(16, pg.mixer.get_num_channels()))
                pg.mixer.set_reserved(12)
                self.channels = [pg.mixer.Channel(i) for i in range(12)]
            if self.manifest is None:
                self.manifest = json.loads((SOUND_DIR / "manifest.json").read_text())
            # Repeated same-frame AOE hits share one cue; death is always distinct.
            unique = {event.cue: event for event in pending}
            for event in sorted(
                unique.values(), key=lambda event: event.priority, reverse=True
            ):
                cue = event.cue
                band = health_band(event.health_ratio)
                if cue.startswith("hurt:") and band != "healthy":
                    cue += "|" + band
                if cue not in self.cache:
                    filename = self.manifest.get(cue)
                    if filename is None:
                        continue
                    try:
                        self.cache[cue] = pg.mixer.Sound(str(SOUND_DIR / filename))
                    except (OSError, pg.error):
                        continue
                if event.priority >= 4:
                    pool = self.channels[9:12]
                elif event.priority == 3:
                    pool = self.channels[6:9]
                else:
                    pool = self.channels[:6]
                channel = next((c for c in pool if not c.get_busy()), None)
                if channel is None:
                    if event.priority < 3:
                        continue
                    channel = pool[0]
                pan = min(1.0, max(0.0, event.x / 960))
                channel.play(self.cache[cue])
                channel.set_volume(
                    self.volume * (1 - 0.45 * pan), self.volume * (0.55 + 0.45 * pan)
                )
        except (OSError, AttributeError, RuntimeError, pg.error):
            self.channels = []

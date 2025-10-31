"""Runtime debug overlay for FPS and input latency probes."""

from __future__ import annotations

import logging
import time
from collections import deque
from dataclasses import dataclass
from typing import Callable, Deque, Dict, List, Optional

from kaiju_guardians.utils.pygame_compat import pygame

logger = logging.getLogger(__name__)

KEYDOWN = getattr(pygame, "KEYDOWN", 768)
K_F9 = getattr(pygame, "K_F9", 298)
SRCALPHA = getattr(pygame, "SRCALPHA", 65536)


@dataclass(frozen=True)
class DebugOverlayEvent:
    name: str
    timestamp: float
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        payload = {
            "name": self.name,
            "timestamp": self.timestamp,
        }
        payload.update(self.details)
        return payload


class InputLatencyProbe:
    """Tracks frame cadence and input-to-frame latency."""

    def __init__(self, *, max_samples: int = 120) -> None:
        self._frame_intervals: Deque[float] = deque(maxlen=max_samples)
        self._latency_samples: Deque[float] = deque(maxlen=max_samples)
        self._last_frame_at = time.perf_counter()

    def register_frame(self) -> None:
        now = time.perf_counter()
        interval = now - self._last_frame_at
        self._last_frame_at = now
        if interval > 0:
            self._frame_intervals.append(interval)

    def record_input(self) -> None:
        latency = time.perf_counter() - self._last_frame_at
        if latency >= 0:
            self._latency_samples.append(latency)

    def average_fps(self) -> float:
        if not self._frame_intervals:
            return 0.0
        avg = sum(self._frame_intervals) / len(self._frame_intervals)
        return 1.0 / avg if avg > 0 else 0.0

    def frame_time_ms(self) -> float:
        fps = self.average_fps()
        return 1000.0 / fps if fps > 0 else 0.0

    def average_latency_ms(self) -> float:
        if not self._latency_samples:
            return 0.0
        return sum(self._latency_samples) / len(self._latency_samples) * 1000.0

    def peak_latency_ms(self) -> float:
        if not self._latency_samples:
            return 0.0
        return max(self._latency_samples) * 1000.0

    def reset(self) -> None:
        self._frame_intervals.clear()
        self._latency_samples.clear()
        self._last_frame_at = time.perf_counter()


class DebugOverlay:
    """Renders a compact diagnostics panel toggled via F9."""

    def __init__(
        self,
        metrics_provider: Optional[Callable[[], Dict[str, float]]] = None,
        *,
        font: Optional[pygame.font.Font] = None,
    ) -> None:
        self._metrics_provider = metrics_provider
        self._latency_probe = InputLatencyProbe()
        self._visible = False
        self._events: List[DebugOverlayEvent] = []
        self._font = font or pygame.font.Font(None, 20)
        self._surface_size = (300, 130)

    @property
    def visible(self) -> bool:
        return self._visible

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type != KEYDOWN:
            return False
        self._latency_probe.record_input()
        if event.key == K_F9:
            self.toggle()
            return True
        return False

    def toggle(self) -> None:
        self._visible = not self._visible
        self._record_event("overlay_toggled", visible=self._visible)

    def update(self, delta_time: float) -> None:
        del delta_time
        self._latency_probe.register_frame()

    def render(self, surface: pygame.Surface) -> None:
        if not self._visible:
            return
        metrics = self._fetch_metrics()
        overlay_surface = pygame.Surface(self._surface_size, SRCALPHA)
        overlay_surface.fill((12, 12, 16, 190))
        lines = [
            f"FPS: {metrics['fps']:.1f}",
            f"Frame Time: {metrics['frame_ms']:.2f} ms",
            f"Input Latency: {metrics['latency_avg_ms']:.2f} ms",
            f"Latency Peak: {metrics['latency_peak_ms']:.2f} ms",
        ]
        y_offset = 10
        for line in lines:
            text_surface = self._font.render(line, True, (190, 232, 255))
            overlay_surface.blit(text_surface, (12, y_offset))
            y_offset += 26
        surface.blit(overlay_surface, (15, 15))

    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def get_overlay_metrics(self) -> Dict[str, float]:
        return self._fetch_metrics()

    def _fetch_metrics(self) -> Dict[str, float]:
        provider_metrics = self._metrics_provider() if self._metrics_provider else {}
        fps = float(provider_metrics.get("fps", self._latency_probe.average_fps()))
        frame_ms = float(
            provider_metrics.get(
                "frame_ms",
                self._latency_probe.frame_time_ms(),
            )
        )
        latency_avg = float(
            provider_metrics.get(
                "latency_avg_ms", self._latency_probe.average_latency_ms()
            )
        )
        latency_peak = float(
            provider_metrics.get(
                "latency_peak_ms", self._latency_probe.peak_latency_ms()
            )
        )
        return {
            "fps": fps,
            "frame_ms": frame_ms,
            "latency_avg_ms": latency_avg,
            "latency_peak_ms": latency_peak,
        }

    def _record_event(self, name: str, **details: object) -> None:
        event = DebugOverlayEvent(
            name=name,
            timestamp=time.time(),
            details=details,
        )
        self._events.append(event)
        logger.debug("DebugOverlay event %s: %s", name, details)

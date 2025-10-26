from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, List

from .models import UXSessionMetric, session_metric_to_dict

Clock = Callable[[], datetime]


class TelemetryExporter:
    """Persists UX telemetry sessions to disk with simple batching."""

    def __init__(
        self,
        output_dir: Path,
        *,
        batch_interval_minutes: int = 15,
        clock: Clock | None = None,
    ) -> None:
        self._output_dir = output_dir
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._batch_interval = timedelta(minutes=batch_interval_minutes)
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._queue: List[UXSessionMetric] = []
        self._last_flush = self._clock()

    @property
    def batch_interval(self) -> timedelta:
        return self._batch_interval

    def enqueue(self, metric: UXSessionMetric) -> None:
        self._queue.append(metric)
        if self._clock() - self._last_flush >= self._batch_interval:
            self.flush()

    def flush(self) -> None:
        if not self._queue:
            return
        for metric in self._queue:
            self._write_metric(metric)
        self._queue.clear()
        self._last_flush = self._clock()

    def _write_metric(self, metric: UXSessionMetric) -> None:
        filename = f"session_{metric.session_id}.json"
        output_path = self._output_dir / filename
        metric.export_path = str(output_path.relative_to(self._output_dir))
        payload = session_metric_to_dict(metric)
        with output_path.open("w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)

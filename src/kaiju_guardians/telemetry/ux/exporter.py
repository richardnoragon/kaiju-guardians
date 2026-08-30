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
        self._recent_flush: List[Path] = []

    @property
    def batch_interval(self) -> timedelta:
        return self._batch_interval

    @property
    def last_flush(self) -> datetime:
        return self._last_flush

    @property
    def recent_flush_paths(self) -> List[Path]:
        return list(self._recent_flush)

    def pending_count(self) -> int:
        return len(self._queue)

    def seconds_until_flush(self) -> float:
        deadline = self._last_flush + self._batch_interval
        remaining = (deadline - self._clock()).total_seconds()
        return remaining if remaining > 0 else 0.0

    def flush_if_due(self) -> bool:
        if self._clock() - self._last_flush >= self._batch_interval:
            self.flush()
            return True
        return False

    def enqueue(self, metric: UXSessionMetric) -> None:
        self._queue.append(metric)
        self.flush_if_due()

    def flush(self) -> List[Path]:
        if not self._queue:
            return []
        written: List[Path] = []
        for metric in self._queue:
            written.append(self._write_metric(metric))
        self._queue.clear()
        self._last_flush = self._clock()
        self._recent_flush = written
        return written

    def _write_metric(self, metric: UXSessionMetric) -> Path:
        filename = f"session_{metric.session_id}.json"
        output_path = self._output_dir / filename
        metric.export_path = str(output_path.relative_to(self._output_dir))
        payload = session_metric_to_dict(metric)
        with output_path.open("w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
        return output_path

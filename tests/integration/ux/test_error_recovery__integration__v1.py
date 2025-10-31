from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, List
from uuid import uuid4

import pytest
from aiohttp import ClientError

from kaiju_guardians.telemetry.ux.batch_upload import (
    TelemetryBatchEvent,
    TelemetryBatchUploader,
    TelemetryBatchUploadError,
)
from kaiju_guardians.telemetry.ux.error_recovery import (
    TelemetryErrorRecoveryLogger,
)
from kaiju_guardians.telemetry.ux.models import (
    UXSessionMetric,
    session_metric_to_dict,
)

pytestmark = pytest.mark.integration


class _ControlledClock:
    def __init__(self, start: datetime) -> None:
        self._current = start

    def now(self) -> datetime:
        return self._current


class _FakeSleep:
    def __init__(self) -> None:
        self.calls: List[float] = []

    async def __call__(self, delay: float) -> None:
        self.calls.append(delay)
        await asyncio.sleep(0)


class _FakeSession:
    def __init__(self, outcomes: List[Any]) -> None:
        self._outcomes = list(outcomes)

    def post(
        self,
        url: str,
        *,
        data: bytes,
        headers: dict[str, str],
        timeout: Any,
    ) -> Any:
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def close(self) -> None:  # pragma: no cover - compatibility shim
        await asyncio.sleep(0)


def _write_metric(export_dir: Path, metric: UXSessionMetric) -> Path:
    export_dir.mkdir(parents=True, exist_ok=True)
    metric.export_path = f"session_{metric.session_id}.json"
    payload = session_metric_to_dict(metric)
    output_path = export_dir / metric.export_path
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


@pytest.mark.asyncio
async def test_error_recovery_logs_network_and_save_events(
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    export_dir = tmp_path / "telemetry"
    metric = UXSessionMetric(
        session_id=uuid4(),
        tester_id=uuid4(),
        accessibility_profile_id=uuid4(),
        start_timestamp=datetime.now(timezone.utc),
        duration_seconds=45,
        tutorial_completion_time_ms=1500,
    )
    _write_metric(export_dir, metric)

    clock = _ControlledClock(datetime(2025, 10, 31, 12, 0, tzinfo=timezone.utc))
    fake_session = _FakeSession([ClientError("offline"), ClientError("timeout")])
    sleep_stub = _FakeSleep()
    captured_events: List[TelemetryBatchEvent] = []
    log_path = tmp_path / "logs" / "error_recovery.jsonl"
    logger = TelemetryErrorRecoveryLogger(
        log_path=log_path,
        event_logger=lambda event: record_test_event(
            "error_recovery_event",
            payload=event.to_dict(),
        ),
    )

    uploader = TelemetryBatchUploader(
        "https://staging.beta.kaijuguardians.com/api/v1/ux/sessions",
        export_dir=export_dir,
        uploads_dir=tmp_path / "uploads",
        clock=clock.now,
        sleep_fn=sleep_stub.__call__,
        max_retries=1,
        backoff_seconds=1.5,
        event_logger=captured_events.append,
        error_logger=logger,
    )
    uploader._http_session = fake_session  # type: ignore[attr-defined]
    uploader._owns_session = False  # type: ignore[attr-defined]

    with pytest.raises(TelemetryBatchUploadError):
        await uploader.run_once()

    assert sleep_stub.calls == [1.5]
    recent_events = logger.get_recent_events()
    assert recent_events
    assert recent_events[-1]["error_type"] in {"network"}
    assert log_path.exists()
    log_lines = log_path.read_text(encoding="utf-8").strip().splitlines()
    assert log_lines

    corruption_event = logger.log_save_corruption(
        file_path=tmp_path / "save.dat",
        recovered=False,
        recovery_duration_ms=0,
        action="read",
    )
    throttle_event = logger.log_feedback_throttled(
        queue_size=250,
        recovered=True,
        recovery_duration_ms=250,
    )

    summary_details = {
        "network_events": recent_events,
        "save_corruption": corruption_event.to_dict(),
        "feedback_throttle": throttle_event.to_dict(),
    }
    record_test_event("error_recovery_summary", details=summary_details)

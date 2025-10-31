from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, List
from uuid import uuid4

import pytest
from aiohttp import ClientError

from kaiju_guardians.telemetry.ux.batch_upload import (
    TelemetryBatchEvent,
    TelemetryBatchUploader,
)
from kaiju_guardians.telemetry.ux.error_recovery import (
    TelemetryErrorRecoveryLogger,
)
from kaiju_guardians.telemetry.ux.models import (
    UXSessionMetric,
    session_metric_to_dict,
)


class ControlledClock:
    def __init__(self, start: datetime) -> None:
        self._current = start

    def now(self) -> datetime:
        return self._current

    def advance(self, *, minutes: int = 0, seconds: int = 0) -> None:
        self._current += timedelta(minutes=minutes, seconds=seconds)


class FakeSleep:
    def __init__(self) -> None:
        self.calls: List[float] = []

    async def __call__(self, delay: float) -> None:
        self.calls.append(delay)
        await asyncio.sleep(0)


class FakeResponse:
    def __init__(self, status: int = 202, body: str = "accepted") -> None:
        self.status = status
        self._body = body

    async def __aenter__(self) -> "FakeResponse":
        return self

    async def __aexit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> None:  # pragma: no cover - api parity
        await asyncio.sleep(0)

    async def text(self) -> str:
        await asyncio.sleep(0)
        return self._body


class FakeSession:
    def __init__(self, outcomes: List[Any]) -> None:
        self._outcomes = list(outcomes)
        self.calls: List[dict[str, Any]] = []

    def post(
        self,
        url: str,
        *,
        data: bytes,
        headers: dict[str, str],
        timeout: Any,
    ) -> Any:
        outcome = self._outcomes.pop(0)
        self.calls.append(
            {
                "url": url,
                "data_length": len(data),
                "headers": dict(headers),
            }
        )
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def close(self) -> None:  # pragma: no cover - compatibility shim
        await asyncio.sleep(0)


def _write_metric(export_dir: Path, metric: UXSessionMetric) -> Path:
    metric.export_path = f"session_{metric.session_id}.json"
    payload = session_metric_to_dict(metric)
    output_path = export_dir / metric.export_path
    export_dir.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return output_path


@pytest.mark.asyncio
async def test_run_once_skips_until_due(tmp_path: Path) -> None:
    clock = ControlledClock(datetime(2025, 10, 31, 12, 0, tzinfo=timezone.utc))
    events: List[TelemetryBatchEvent] = []

    uploader = TelemetryBatchUploader(
        "https://example.invalid/api",
        export_dir=tmp_path / "telemetry",
        uploads_dir=tmp_path / "uploads",
        clock=clock.now,
        sleep_fn=FakeSleep(),
        event_logger=events.append,
        error_logger=TelemetryErrorRecoveryLogger(
            log_path=tmp_path / "logs" / "errors.jsonl"
        ),
    )

    # First run performs state update but finds no sessions.
    result = await uploader.run_once()
    assert result is None
    remaining = uploader.seconds_until_next_upload()
    assert pytest.approx(900.0, abs=1e-3) == remaining

    # Advance less than the interval and confirm the uploader defers.
    clock.advance(minutes=5)
    result = await uploader.run_once()
    assert result is None
    assert uploader.seconds_until_next_upload() > 0

    # Advance beyond the interval; still no sessions but cadence resets.
    clock.advance(minutes=11)
    result = await uploader.run_once()
    assert result is None

    event_names = [event.name for event in events]
    assert "telemetry_batch_not_due" in event_names
    assert "telemetry_batch_no_sessions" in event_names


@pytest.mark.asyncio
async def test_successful_batch_upload_writes_manifest(tmp_path: Path) -> None:
    clock = ControlledClock(datetime(2025, 10, 31, 12, 0, tzinfo=timezone.utc))
    export_dir = tmp_path / "telemetry"
    uploads_dir = tmp_path / "uploads"
    metric = UXSessionMetric(
        session_id=uuid4(),
        tester_id=uuid4(),
        accessibility_profile_id=uuid4(),
        start_timestamp=clock.now(),
        duration_seconds=60,
        tutorial_completion_time_ms=1000,
    )
    _write_metric(export_dir, metric)

    sleep_stub = FakeSleep()
    fake_session = FakeSession([FakeResponse(status=202, body="accepted")])
    captured_events: List[TelemetryBatchEvent] = []

    uploader = TelemetryBatchUploader(
        "https://example.invalid/api",
        export_dir=export_dir,
        uploads_dir=uploads_dir,
        clock=clock.now,
        sleep_fn=sleep_stub,
        event_logger=captured_events.append,
        error_logger=TelemetryErrorRecoveryLogger(
            log_path=tmp_path / "logs" / "errors.jsonl"
        ),
    )
    uploader._http_session = fake_session  # type: ignore[attr-defined]
    uploader._owns_session = False  # type: ignore[attr-defined]

    result = await uploader.run_once()
    assert result is not None
    assert result.success is True
    assert result.status_code == 202
    assert fake_session.calls

    processed_dir = export_dir / "processed"
    assert any(processed_dir.glob("session_*.json"))

    manifest_paths = list(uploads_dir.glob("batch_*_manifest.json"))
    assert len(manifest_paths) == 1
    manifest = json.loads(manifest_paths[0].read_text(encoding="utf-8"))
    assert manifest["session_count"] == 1
    assert manifest["status_code"] == 202

    event_names = [event.name for event in captured_events]
    assert "telemetry_batch_upload_started" in event_names
    assert "telemetry_batch_upload_succeeded" in event_names
    assert "telemetry_batch_manifest_written" in event_names
    assert not sleep_stub.calls


@pytest.mark.asyncio
async def test_upload_retries_on_failure(tmp_path: Path) -> None:
    clock = ControlledClock(datetime(2025, 10, 31, 12, 0, tzinfo=timezone.utc))
    export_dir = tmp_path / "telemetry"
    uploads_dir = tmp_path / "uploads"
    metric = UXSessionMetric(
        session_id=uuid4(),
        tester_id=uuid4(),
        accessibility_profile_id=uuid4(),
        start_timestamp=clock.now(),
        duration_seconds=30,
        tutorial_completion_time_ms=500,
    )
    _write_metric(export_dir, metric)

    sleep_stub = FakeSleep()
    fake_session = FakeSession([ClientError("offline"), FakeResponse(status=202)])
    captured_events: List[TelemetryBatchEvent] = []

    uploader = TelemetryBatchUploader(
        "https://example.invalid/api",
        export_dir=export_dir,
        uploads_dir=uploads_dir,
        clock=clock.now,
        sleep_fn=sleep_stub,
        event_logger=captured_events.append,
        error_logger=TelemetryErrorRecoveryLogger(
            log_path=tmp_path / "logs" / "errors.jsonl"
        ),
    )
    uploader._http_session = fake_session  # type: ignore[attr-defined]
    uploader._owns_session = False  # type: ignore[attr-defined]

    result = await uploader.run_once()
    assert result is not None
    assert result.success is True
    assert result.attempts == 2
    assert pytest.approx([5.0]) == sleep_stub.calls

    event_names = [event.name for event in captured_events]
    assert "telemetry_batch_upload_failed" in event_names
    assert "telemetry_batch_backoff_scheduled" in event_names

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, List
from uuid import uuid4

import pytest

from kaiju_guardians.telemetry.ux.batch_upload import (
    TelemetryBatchEvent,
    TelemetryBatchUploader,
)
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.error_recovery import (
    TelemetryErrorRecoveryLogger,
)
from kaiju_guardians.telemetry.ux.exporter import TelemetryExporter
from kaiju_guardians.telemetry.ux.session_tracker import SessionTracker

pytestmark = pytest.mark.integration


class _ControlledClock:
    def __init__(self, start: datetime) -> None:
        self._current = start

    def now(self) -> datetime:
        return self._current

    def advance(self, *, seconds: int = 0, minutes: int = 0) -> None:
        self._current += timedelta(seconds=seconds, minutes=minutes)


class _FakeResponse:
    def __init__(self, *, status: int = 202, body: str = "accepted") -> None:
        self.status = status
        self._body = body

    async def __aenter__(self) -> "_FakeResponse":
        return self

    async def __aexit__(
        self,
        exc_type,
        exc,
        tb,
    ) -> None:  # pragma: no cover - API parity
        await asyncio.sleep(0)

    async def text(self) -> str:
        await asyncio.sleep(0)
        return self._body


class _FakeSession:
    def __init__(self, responses: List[_FakeResponse]) -> None:
        self._responses = list(responses)
        self.requests: List[dict[str, Any]] = []

    def post(
        self,
        url: str,
        *,
        data: bytes,
        headers: dict[str, str],
        timeout: Any,
    ) -> _FakeResponse:
        response = self._responses.pop(0)
        self.requests.append({"url": url, "size": len(data)})
        return response

    async def close(self) -> None:  # pragma: no cover - compatibility shim
        await asyncio.sleep(0)


@pytest.mark.asyncio
async def test_telemetry_export_and_batch_upload(
    tmp_path: Path,
    record_test_event: Callable[..., None],
) -> None:
    telemetry_dir = tmp_path / "telemetry"
    tracker = SessionTracker()
    exporter = TelemetryExporter(telemetry_dir)
    collector = UXTelemetryCollector(tracker, exporter)

    tester_id = uuid4()
    profile_id = uuid4()
    collector.start_session(
        tester_id,
        profile_id,
        system_snapshot={"hardware": "mid"},
    )
    collector.record_menu_click()
    collector.record_menu_transition(
        target="settings",
        source_view="main_menu",
        duration_ms=42,
        handled=True,
    )
    collector.record_tutorial_completion(15000)
    collector.record_satisfaction_prompt(
        "tutorial_complete",
        responded=True,
        response_value=4,
    )

    metric = collector.end_session(
        duration_seconds=180,
        tutorial_completion_time_ms=15000,
        satisfaction_rating=4,
        flush=True,
    )
    assert metric.export_path

    session_files = list(telemetry_dir.glob("session_*.json"))
    assert session_files

    clock = _ControlledClock(datetime(2025, 10, 31, 12, 0, tzinfo=timezone.utc))
    fake_session = _FakeSession([_FakeResponse(status=202)])
    captured_events: List[TelemetryBatchEvent] = []

    uploader = TelemetryBatchUploader(
        "https://staging.beta.kaijuguardians.com/api/v1/ux/sessions",
        export_dir=telemetry_dir,
        uploads_dir=tmp_path / "uploads",
        clock=clock.now,
        sleep_fn=lambda _: asyncio.sleep(0),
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
    assert fake_session.requests

    manifest_paths = list((tmp_path / "uploads").glob("batch_*_manifest.json"))
    assert len(manifest_paths) == 1
    manifest = json.loads(manifest_paths[0].read_text(encoding="utf-8"))
    assert manifest["session_count"] == 1
    assert manifest["status_code"] == 202

    event_names = [event.name for event in captured_events]
    assert "telemetry_batch_upload_started" in event_names
    assert "telemetry_batch_manifest_written" in event_names

    record_test_event(
        "telemetry_export_batch_complete",
        details={
            "manifest_path": str(manifest_paths[0]),
            "exported_sessions": [path.name for path in session_files],
        },
    )

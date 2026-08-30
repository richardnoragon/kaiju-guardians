from __future__ import annotations

import asyncio
import json
import logging
import shutil
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import TracebackType
from typing import Awaitable, Callable, Dict, List, Optional, Sequence

import aiohttp

from .error_recovery import TelemetryErrorRecoveryLogger
from .models import (
    TelemetryValidationError,
    session_metric_from_dict,
    session_metric_to_dict,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_BATCH_INTERVAL_MINUTES = 15
DEFAULT_MAX_SESSIONS_PER_BATCH = 50
DEFAULT_MAX_RETRIES = 3
DEFAULT_BACKOFF_SECONDS = 5.0
DEFAULT_TIMEOUT_SECONDS = 15.0
DEFAULT_EXPORT_DIR = Path("reports/ux/telemetry")
DEFAULT_UPLOADS_DIR = Path("reports/ux/uploads")
DEFAULT_PROCESSED_SUBDIR = "processed"
STATE_FILENAME = "batch_state.json"
BATCH_PREFIX = "batch_"
BATCH_SUFFIX = ".jsonl"

Clock = Callable[[], datetime]
SleepFn = Callable[[float], Awaitable[None]]


@dataclass(frozen=True)
class TelemetryBatchEvent:
    """Structured diagnostic payload for batch uploader activity."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> Dict[str, object]:
        payload: Dict[str, object] = {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
            "details": dict(self.details),
        }
        return payload


@dataclass(frozen=True)
class TelemetryBatchUploadResult:
    """Outcome of an upload attempt."""

    success: bool
    status_code: Optional[int]
    response_body: Optional[str]
    attempts: int


class TelemetryBatchUploadError(RuntimeError):
    """Raised when batch uploads exhaust retries."""


class TelemetryBatchUploader:
    """Batches telemetry session exports and uploads them on a cadence."""

    def __init__(
        self,
        endpoint: str,
        *,
        export_dir: Path | str = DEFAULT_EXPORT_DIR,
        uploads_dir: Path | str = DEFAULT_UPLOADS_DIR,
        batch_interval: timedelta | None = None,
        max_sessions_per_batch: int = DEFAULT_MAX_SESSIONS_PER_BATCH,
        clock: Clock | None = None,
        sleep_fn: SleepFn | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        backoff_seconds: float = DEFAULT_BACKOFF_SECONDS,
        timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
        event_logger: Optional[Callable[[TelemetryBatchEvent], None]] = None,
        error_logger: Optional[TelemetryErrorRecoveryLogger] = None,
        http_session: Optional[aiohttp.ClientSession] = None,
    ) -> None:
        self._endpoint = endpoint.rstrip("/")
        self._export_dir = Path(export_dir)
        self._export_dir.mkdir(parents=True, exist_ok=True)
        self._uploads_dir = Path(uploads_dir)
        self._uploads_dir.mkdir(parents=True, exist_ok=True)
        self._processed_dir = self._export_dir / DEFAULT_PROCESSED_SUBDIR
        self._processed_dir.mkdir(parents=True, exist_ok=True)
        self._batch_interval = batch_interval or timedelta(
            minutes=DEFAULT_BATCH_INTERVAL_MINUTES
        )
        self._max_sessions_per_batch = max(1, max_sessions_per_batch)
        self._clock: Clock = clock or (lambda: datetime.now(timezone.utc))
        self._sleep: SleepFn = sleep_fn or asyncio.sleep
        self._max_retries = max(0, max_retries)
        self._backoff_seconds = max(0.0, backoff_seconds)
        self._timeout = aiohttp.ClientTimeout(total=timeout_seconds)
        self._event_logger = event_logger
        self._error_logger = error_logger or TelemetryErrorRecoveryLogger()
        self._http_session = http_session
        self._owns_session = http_session is None
        self._events: List[TelemetryBatchEvent] = []
        self._state_path = self._export_dir / STATE_FILENAME
        self._last_upload_at = self._load_last_upload_at()

        self._record_event(
            "telemetry_batch_uploader_initialized",
            {
                "endpoint": self._endpoint,
                "batch_interval_seconds": int(self._batch_interval.total_seconds()),
                "max_sessions_per_batch": self._max_sessions_per_batch,
            },
        )

    @property
    def last_upload_at(self) -> datetime:
        return self._last_upload_at

    def seconds_until_next_upload(self) -> float:
        deadline = self._last_upload_at + self._batch_interval
        remaining = (deadline - self._clock()).total_seconds()
        if remaining < 0:
            return 0.0
        return remaining

    def pending_session_paths(self) -> List[Path]:
        candidates: List[Path] = []
        for path in sorted(self._export_dir.glob("session_*.json")):
            if path.is_file():
                candidates.append(path)
        return candidates

    async def run_once(self) -> Optional[TelemetryBatchUploadResult]:
        if self.seconds_until_next_upload() > 0:
            self._record_event(
                "telemetry_batch_not_due",
                {"seconds_remaining": self.seconds_until_next_upload()},
            )
            return None
        session_paths = self.pending_session_paths()
        if not session_paths:
            self._record_event("telemetry_batch_no_sessions", {})
            self._last_upload_at = self._clock()
            self._save_state()
            return None
        selected = session_paths[: self._max_sessions_per_batch]
        timestamp = self._clock()
        batch_path, processed_paths = self._create_batch_file(
            selected,
            timestamp,
        )
        if not processed_paths:
            self._record_event(
                "telemetry_batch_no_valid_sessions",
                {"selected": len(selected)},
            )
            self._last_upload_at = timestamp
            self._save_state()
            return None
        if batch_path is None:
            self._last_upload_at = timestamp
            self._save_state()
            return None
        try:
            result = await self._upload_batch(batch_path, len(processed_paths))
        except TelemetryBatchUploadError as exc:
            LOGGER.error("Telemetry batch upload failed: %s", exc)
            raise
        self._finalise_batch(batch_path, processed_paths, timestamp, result)
        self._last_upload_at = timestamp
        self._save_state()
        return result

    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    def batch_interval_seconds(self) -> float:
        return self._batch_interval.total_seconds()

    async def close(self) -> None:
        if self._owns_session and self._http_session is not None:
            await self._http_session.close()
            self._http_session = None

    async def __aenter__(self) -> "TelemetryBatchUploader":
        self._ensure_session()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.close()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _load_last_upload_at(self) -> datetime:
        if not self._state_path.exists():
            return self._clock() - self._batch_interval
        try:
            payload = json.loads(self._state_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return self._clock() - self._batch_interval
        raw = payload.get("last_upload_at")
        if not raw:
            return self._clock() - self._batch_interval
        try:
            parsed = datetime.fromisoformat(str(raw))
        except ValueError:
            return self._clock() - self._batch_interval
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)

    def _save_state(self) -> None:
        payload = {
            "last_upload_at": self._last_upload_at.isoformat(),
        }
        self._state_path.write_text(
            json.dumps(payload, indent=2),
            encoding="utf-8",
        )

    def _create_batch_file(
        self,
        session_paths: Sequence[Path],
        timestamp: datetime,
    ) -> tuple[Optional[Path], List[Path]]:
        batch_filename = (
            f"{BATCH_PREFIX}"
            f"{timestamp.strftime('%Y%m%dT%H%M%SZ')}"
            f"{BATCH_SUFFIX}"
        )
        batch_path = self._export_dir / batch_filename
        records: List[Dict[str, object]] = []
        successful_paths: List[Path] = []
        for path in session_paths:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                metric = session_metric_from_dict(payload)
                records.append(session_metric_to_dict(metric))
                successful_paths.append(path)
            except (json.JSONDecodeError, TelemetryValidationError) as exc:
                self._record_event(
                    "telemetry_batch_session_skipped",
                    {
                        "path": str(path),
                        "error": str(exc),
                    },
                )
                continue
        if not records:
            self._record_event("telemetry_batch_empty", {})
            return None, successful_paths
        with batch_path.open("w", encoding="utf-8") as stream:
            for record in records:
                stream.write(json.dumps(record, ensure_ascii=False))
                stream.write("\n")
        self._record_event(
            "telemetry_batch_file_created",
            {
                "path": str(batch_path),
                "session_count": len(records),
            },
        )
        return batch_path, successful_paths

    async def _upload_batch(
        self,
        batch_path: Path,
        session_count: int,
    ) -> TelemetryBatchUploadResult:
        data = batch_path.read_bytes()
        session = self._ensure_session()
        attempts = 0
        status_code: Optional[int] = None
        response_body: Optional[str] = None
        while True:
            attempts += 1
            self._record_event(
                "telemetry_batch_upload_started",
                {
                    "path": str(batch_path),
                    "attempt": attempts,
                    "session_count": session_count,
                },
            )
            error_message: Optional[str] = None
            try:
                async with session.post(
                    self._endpoint,
                    data=data,
                    headers={"Content-Type": "application/json"},
                    timeout=self._timeout,
                ) as response:
                    status_code = response.status
                    response_body = await response.text()
                    if 200 <= status_code < 300:
                        self._record_event(
                            "telemetry_batch_upload_succeeded",
                            {
                                "status_code": status_code,
                                "attempt": attempts,
                            },
                        )
                        return TelemetryBatchUploadResult(
                            success=True,
                            status_code=status_code,
                            response_body=response_body,
                            attempts=attempts,
                        )
                    error_message = response_body or "non-success response"
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                error_message = str(exc)
            should_retry = attempts <= self._max_retries
            self._record_event(
                "telemetry_batch_upload_failed",
                {
                    "status_code": status_code,
                    "attempt": attempts,
                    "error": error_message,
                    "will_retry": should_retry,
                },
            )
            recovery = self._error_logger.log_network_failure(
                endpoint=self._endpoint,
                attempts=attempts,
                recovered=False,
                recovery_duration_ms=int(self._backoff_seconds * 1000),
                status_code=status_code,
                error=error_message,
            )
            if not should_retry:
                raise TelemetryBatchUploadError(
                    "Failed to upload telemetry batch after " f"{attempts} attempts."
                )
            backoff = self._backoff_seconds * attempts
            if backoff > 0:
                self._record_event(
                    "telemetry_batch_backoff_scheduled",
                    {
                        "attempt": attempts,
                        "delay_seconds": backoff,
                        "error_type": recovery.error_type.value,
                    },
                )
                await self._sleep(backoff)

    def _finalise_batch(
        self,
        batch_path: Path,
        session_paths: Sequence[Path],
        timestamp: datetime,
        result: TelemetryBatchUploadResult,
    ) -> None:
        for path in session_paths:
            if path.exists():
                destination = self._processed_dir / path.name
                try:
                    path.rename(destination)
                except OSError:
                    shutil.copy2(path, destination)
                    path.unlink(missing_ok=True)
        uploads_path = self._uploads_dir / batch_path.name
        shutil.copy2(batch_path, uploads_path)
        manifest_path = self._uploads_dir / f"{batch_path.stem}_manifest.json"
        manifest = {
            "batch_file": uploads_path.name,
            "uploaded_at": timestamp.isoformat(),
            "endpoint": self._endpoint,
            "status_code": result.status_code,
            "session_count": len(session_paths),
            "sessions": [path.name for path in session_paths],
        }
        manifest_path.write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8",
        )
        self._record_event(
            "telemetry_batch_manifest_written",
            {
                "manifest_path": str(manifest_path),
                "status_code": result.status_code,
            },
        )

    def _ensure_session(self) -> aiohttp.ClientSession:
        if self._http_session is None:
            self._http_session = aiohttp.ClientSession(timeout=self._timeout)
        return self._http_session

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = TelemetryBatchEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        LOGGER.debug("Telemetry batch event %s: %s", name, details)
        if self._event_logger is not None:
            self._event_logger(event)


async def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Telemetry batch upload service")
    parser.add_argument(
        "--endpoint",
        required=True,
        help="Upload endpoint URL",
    )
    parser.add_argument(
        "--export-dir",
        default=str(DEFAULT_EXPORT_DIR),
        help="Directory containing session exports",
    )
    parser.add_argument(
        "--uploads-dir",
        default=str(DEFAULT_UPLOADS_DIR),
        help="Directory to store uploaded batches",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single batch cycle instead of looping",
    )
    args = parser.parse_args()

    uploader = TelemetryBatchUploader(
        args.endpoint,
        export_dir=Path(args.export_dir),
        uploads_dir=Path(args.uploads_dir),
    )
    try:
        if args.once:
            await uploader.run_once()
        else:
            while True:
                await uploader.run_once()
                delay = uploader.seconds_until_next_upload()
                if delay <= 0:
                    delay = uploader.batch_interval_seconds()
                await asyncio.sleep(delay)
    finally:
        await uploader.close()


if __name__ == "__main__":
    asyncio.run(main())

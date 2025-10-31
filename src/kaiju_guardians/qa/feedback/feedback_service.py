"""Feedback submission queue management with persistence and diagnostics."""

from __future__ import annotations

import json
import logging
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Deque, Dict, Iterable, List, Optional
from uuid import UUID

from kaiju_guardians.qa.feedback.models import (
    FeedbackStatus,
    FeedbackSubmission,
    FeedbackValidationError,
    feedback_submission_from_dict,
    feedback_submission_to_dict,
    validate_feedback_submission,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_MAX_PERSISTED_RECORDS = 200
DEFAULT_PERSIST_THROTTLE_SECONDS = 15.0
QUEUE_FILENAME = "queue.json"
ARCHIVE_DIRNAME = "archive"
UTC_SUFFIX = "+00:00"
UTC_Z = "Z"


@dataclass(frozen=True)
class FeedbackServiceEvent:
    """Serialized diagnostic payload for troubleshooting."""

    name: str
    timestamp: datetime
    details: Dict[str, object]

    def to_dict(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
        }
        payload = {**payload, **self.details}
        return payload


@dataclass(slots=True)
class FeedbackSubmissionRecord:
    """Container tracking submission metadata and sync state."""

    submission: FeedbackSubmission
    status: FeedbackStatus = FeedbackStatus.NEW
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_synced_at: Optional[datetime] = None
    sync_attempts: int = 0
    last_error: Optional[str] = None

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)

    def to_serializable(self) -> Dict[str, object]:
        payload = {
            "submission": feedback_submission_to_dict(self.submission),
            "status": self.status.value,
            "created_at": _isoformat(self.created_at),
            "updated_at": _isoformat(self.updated_at),
            "sync_attempts": self.sync_attempts,
            "last_error": self.last_error,
        }
        payload["last_synced_at"] = (
            _isoformat(self.last_synced_at) if self.last_synced_at is not None else None
        )
        return payload

    @classmethod
    def from_serializable(
        cls,
        payload: Dict[str, object],
    ) -> "FeedbackSubmissionRecord":
        submission_payload = payload.get("submission", {})
        submission = feedback_submission_from_dict(dict(submission_payload))
        status_value = payload.get("status", submission.status.value)
        status = FeedbackStatus(status_value)
        record = cls(
            submission=submission,
            status=status,
            created_at=_parse_timestamp(payload.get("created_at")),
            updated_at=_parse_timestamp(payload.get("updated_at")),
            last_synced_at=_parse_optional_timestamp(payload.get("last_synced_at")),
            sync_attempts=int(payload.get("sync_attempts", 0)),
            last_error=payload.get("last_error"),
        )
        submission.status = status
        return record


class FeedbackService:
    """Manages submissions, persistence, and troubleshooting events."""

    def __init__(
        self,
        storage_dir: Path | str,
        *,
        max_persisted_records: int = DEFAULT_MAX_PERSISTED_RECORDS,
        persist_throttle_seconds: float = DEFAULT_PERSIST_THROTTLE_SECONDS,
        event_logger: Optional[Callable[[FeedbackServiceEvent], None]] = None,
    ) -> None:
        self._storage_dir = Path(storage_dir)
        self._storage_dir.mkdir(parents=True, exist_ok=True)
        self._archive_dir = self._storage_dir / ARCHIVE_DIRNAME
        self._archive_dir.mkdir(parents=True, exist_ok=True)
        self._queue_path = self._storage_dir / QUEUE_FILENAME
        self._max_persisted_records = max(1, max_persisted_records)
        self._persist_interval = timedelta(seconds=max(0.1, persist_throttle_seconds))
        self._event_logger = event_logger
        self._events: List[FeedbackServiceEvent] = []
        self._records: Dict[UUID, FeedbackSubmissionRecord] = {}
        self._queue: Deque[UUID] = deque()
        self._last_persist_at: Optional[datetime] = None

        self._record_event(
            "feedback_service_initialized",
            {
                "storage_dir": str(self._storage_dir),
                "max_persisted_records": self._max_persisted_records,
                "persist_throttle_seconds": persist_throttle_seconds,
            },
        )
        self._restore_from_disk()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def enqueue_submission(
        self,
        submission: FeedbackSubmission,
        *,
        consent_status: Optional[Dict[str, object]] = None,
    ) -> FeedbackSubmissionRecord:
        """Register a submission and queue it for syncing."""

        if consent_status is not None:
            submission.consent_status = dict(consent_status)
            self._record_event(
                "feedback_submission_consent_attached",
                {
                    "feedback_id": str(submission.feedback_id),
                    "tester_id": str(submission.tester_id),
                },
            )
        validate_feedback_submission(submission)
        existing = self._records.get(submission.feedback_id)
        if existing is not None:
            self._merge_duplicate(existing, submission)
            self._record_event(
                "feedback_duplicate_detected",
                {"feedback_id": str(submission.feedback_id)},
            )
            return existing

        submission.status = FeedbackStatus.NEW
        record = FeedbackSubmissionRecord(submission=submission)
        self._records[submission.feedback_id] = record
        self._queue.append(submission.feedback_id)
        self._record_event(
            "feedback_submission_enqueued",
            {
                "feedback_id": str(submission.feedback_id),
                "tester_id": str(submission.tester_id),
                "category": submission.category.value,
                "severity": submission.severity.value,
            },
        )
        self._maybe_persist()
        return record

    def dequeue_next(self) -> Optional[FeedbackSubmissionRecord]:
        while self._queue:
            feedback_id = self._queue[0]
            record = self._records.get(feedback_id)
            if record is None:
                self._queue.popleft()
                continue
            if record.status in {
                FeedbackStatus.RESOLVED,
                FeedbackStatus.CLOSED,
            }:
                self._queue.popleft()
                continue
            self._record_event(
                "feedback_submission_dequeued",
                {"feedback_id": str(feedback_id)},
            )
            return record
        return None

    def mark_status(
        self,
        feedback_id: UUID,
        status: FeedbackStatus,
        *,
        synced_at: Optional[datetime] = None,
        error: Optional[str] = None,
    ) -> None:
        record = self._records.get(feedback_id)
        if record is None:
            raise KeyError(f"Unknown feedback_id: {feedback_id}")
        record.status = status
        record.submission.status = status
        record.last_synced_at = synced_at
        record.last_error = error
        record.touch()
        if status in {FeedbackStatus.RESOLVED, FeedbackStatus.CLOSED}:
            self._discard_from_queue(feedback_id)
        self._record_event(
            "feedback_submission_status_updated",
            {
                "feedback_id": str(feedback_id),
                "status": status.value,
                "synced_at": synced_at.isoformat() if synced_at else None,
                "error": error,
            },
        )
        self._maybe_persist()

    def record_sync_attempt(
        self,
        feedback_id: UUID,
        *,
        success: bool,
        status_code: Optional[int] = None,
        error: Optional[str] = None,
    ) -> None:
        record = self._records.get(feedback_id)
        if record is None:
            raise KeyError(f"Unknown feedback_id: {feedback_id}")
        record.sync_attempts += 1
        record.last_error = error
        record.touch()
        event_name = (
            "feedback_submission_sync_succeeded"
            if success
            else "feedback_submission_sync_failed"
        )
        details: Dict[str, object] = {
            "feedback_id": str(feedback_id),
            "attempt": record.sync_attempts,
            "status_code": status_code,
            "error": error,
        }
        if success:
            record.last_synced_at = datetime.now(timezone.utc)
        self._record_event(event_name, details)
        self._maybe_persist()

    def pending_records(self) -> List[FeedbackSubmissionRecord]:
        return [
            self._records[identifier]
            for identifier in self._queue
            if identifier in self._records
        ]

    def remove_submission(self, feedback_id: UUID) -> None:
        if feedback_id in self._records:
            del self._records[feedback_id]
            self._discard_from_queue(feedback_id)
            self._record_event(
                "feedback_submission_removed",
                {"feedback_id": str(feedback_id)},
            )
            self._maybe_persist(force=True)

    def flush_to_disk(self) -> None:
        self._persist(force=True)

    def get_event_history(self) -> List[Dict[str, object]]:
        return [event.to_dict() for event in self._events]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _merge_duplicate(
        self,
        existing: FeedbackSubmissionRecord,
        incoming: FeedbackSubmission,
    ) -> None:
        existing.submission.description = incoming.description
        existing.submission.severity = incoming.severity
        existing.submission.category = incoming.category
        if incoming.consent_status is not None:
            existing.submission.consent_status = dict(incoming.consent_status)
        attachments = set(existing.submission.attachments)
        attachments.update(incoming.attachments)
        existing.submission.attachments[:] = sorted(attachments)
        existing.touch()
        self._maybe_persist()

    def _discard_from_queue(self, feedback_id: UUID) -> None:
        try:
            self._queue.remove(feedback_id)
        except ValueError:
            return

    def _maybe_persist(self, *, force: bool = False) -> None:
        now = datetime.now(timezone.utc)
        if force or self._should_persist(now):
            self._persist(force=force, now=now)

    def _should_persist(self, now: datetime) -> bool:
        if self._last_persist_at is None:
            return True
        return (now - self._last_persist_at) >= self._persist_interval

    def _persist(
        self,
        *,
        force: bool = False,
        now: Optional[datetime] = None,
    ) -> None:
        timestamp = now or datetime.now(timezone.utc)
        data = {
            "updated_at": _isoformat(timestamp),
            "records": [
                self._serialize_record(record)
                for record in sorted(
                    self._records.values(),
                    key=lambda record: record.created_at,
                )
            ],
        }
        self._queue_path.write_text(json.dumps(data, indent=2))
        for record in data["records"]:
            archive_path = self._archive_dir / (
                f"{record['submission']['feedback_id']}.json"
            )
            archive_path.write_text(json.dumps(record, indent=2))
        self._cleanup_archive()
        self._last_persist_at = timestamp
        self._record_event(
            "feedback_queue_persisted",
            {
                "record_count": len(self._records),
                "force": force,
                "path": str(self._queue_path),
            },
        )

    def _serialize_record(
        self,
        record: FeedbackSubmissionRecord,
    ) -> Dict[str, object]:
        serialized = record.to_serializable()
        serialized["submission"] = feedback_submission_to_dict(record.submission)
        return serialized

    def _cleanup_archive(self) -> None:
        entries = sorted(
            self._archive_dir.glob("*.json"),
            key=lambda path: path.stat().st_mtime,
        )
        excess = len(entries) - self._max_persisted_records
        if excess > 0:
            for path in entries[:excess]:
                path.unlink(missing_ok=True)
            self._record_event(
                "feedback_archive_trimmed",
                {"removed": excess},
            )

    def _record_event(self, name: str, details: Dict[str, object]) -> None:
        event = FeedbackServiceEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        LOGGER.debug("Feedback service event: %s", details)
        if self._event_logger is not None:
            self._event_logger(event)

    def _restore_from_disk(self) -> None:
        if not self._queue_path.exists():
            return
        try:
            payload = json.loads(self._queue_path.read_text())
            records: Iterable[Dict[str, object]] = payload.get("records", [])
        except json.JSONDecodeError as exc:
            self._record_event(
                "feedback_restore_failed",
                {"error": str(exc)},
            )
            return
        for record_data in records:
            try:
                record = FeedbackSubmissionRecord.from_serializable(dict(record_data))
            except (KeyError, ValueError) as exc:
                self._record_event(
                    "feedback_restore_record_skipped",
                    {"error": str(exc), "payload": record_data},
                )
                continue
            feedback_id = record.submission.feedback_id
            self._records[feedback_id] = record
            if record.status not in {
                FeedbackStatus.RESOLVED,
                FeedbackStatus.CLOSED,
            }:
                self._queue.append(feedback_id)
        self._record_event(
            "feedback_service_restored",
            {
                "record_count": len(self._records),
                "queue_length": len(self._queue),
            },
        )


def _parse_timestamp(raw: Optional[object]) -> datetime:
    if raw is None:
        return datetime.now(timezone.utc)
    if isinstance(raw, datetime):
        return raw if raw.tzinfo else raw.replace(tzinfo=timezone.utc)
    value = str(raw)
    if value.endswith(UTC_Z):
        value = f"{value[:-1]}{UTC_SUFFIX}"
    return datetime.fromisoformat(value).astimezone(timezone.utc)


def _parse_optional_timestamp(raw: Optional[object]) -> Optional[datetime]:
    if raw in {None, "", "null"}:
        return None
    return _parse_timestamp(raw)


def _isoformat(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    else:
        value = value.astimezone(timezone.utc)
    return value.isoformat().replace(UTC_SUFFIX, UTC_Z)


__all__ = [
    "FeedbackService",
    "FeedbackServiceEvent",
    "FeedbackSubmissionRecord",
]

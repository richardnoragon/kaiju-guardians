"""Privacy-aware screenshot capture service for feedback attachments."""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional
from uuid import UUID, uuid4

from PIL import Image

LOGGER = logging.getLogger(__name__)
DEFAULT_PRIVATE_SUBDIR = "private"
DEFAULT_REDACTED_SUBDIR = "redacted"
DEFAULT_PLACEHOLDER_COLOR = (18, 24, 36, 255)
DEFAULT_REDACTED_OVERLAY = (8, 12, 16, 200)


@dataclass(frozen=True)
class ScreenshotCaptureEvent:
    """Diagnostic payload recording capture attempts."""

    name: str
    timestamp: datetime
    details: dict[str, object]


@dataclass(frozen=True)
class ScreenshotCaptureResult:
    """Return payload for captured screenshots."""

    path: Path
    relative_path: Path
    captured_at: datetime
    reference_id: UUID
    private_path: Path
    checksum: str


class ScreenshotCaptureError(RuntimeError):
    """Raised when the capture pipeline fails."""


class FeedbackScreenshotCapture:
    """Create placeholder screenshots until the full pipeline lands."""

    def __init__(
        self,
        output_dir: Path,
        *,
        event_logger: Optional[Callable[[ScreenshotCaptureEvent], None]] = None,
    ) -> None:
        self._output_dir = output_dir
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._private_dir = self._output_dir / DEFAULT_PRIVATE_SUBDIR
        self._private_dir.mkdir(parents=True, exist_ok=True)
        self._redacted_dir = self._output_dir / DEFAULT_REDACTED_SUBDIR
        self._redacted_dir.mkdir(parents=True, exist_ok=True)
        self._manifest_path = self._output_dir / "manifest.jsonl"
        self._events: List[ScreenshotCaptureEvent] = []
        self._event_logger = event_logger

    @property
    def events(self) -> List[dict[str, object]]:
        """Return recorded events as serializable dictionaries."""

        return [
            {
                "name": event.name,
                "timestamp": event.timestamp.isoformat(),
                "details": event.details,
            }
            for event in self._events
        ]

    def capture(
        self,
        *,
        tester_id: Optional[UUID] = None,
        session_id: Optional[UUID] = None,
        consent_granted: bool = True,
        redact: bool = True,
    ) -> ScreenshotCaptureResult:
        """Create a placeholder PNG file and record the capture event."""

        if not consent_granted:
            event = ScreenshotCaptureEvent(
                name="feedback_screenshot_blocked",
                timestamp=datetime.now(timezone.utc),
                details={
                    "tester_id": str(tester_id) if tester_id else None,
                    "session_id": str(session_id) if session_id else None,
                },
            )
            self._record_event(event)
            raise ScreenshotCaptureError("Consent required for screenshot capture.")

        captured_at = datetime.now(timezone.utc)
        reference_id = uuid4()
        private_filename = (
            f"feedback_{captured_at:%Y%m%dT%H%M%SZ}_{reference_id.hex}.png"
        )
        private_path = self._private_dir / private_filename
        base_image = Image.new("RGBA", (2, 2), DEFAULT_PLACEHOLDER_COLOR)
        base_image.save(private_path)

        redacted_filename = f"{self._hash_identifier(private_filename)}.png"
        redacted_path = self._redacted_dir / redacted_filename
        redacted_image = (
            self._build_redacted_image(base_image) if redact else base_image
        )
        redacted_image.save(redacted_path)

        checksum = hashlib.sha256(private_path.read_bytes()).hexdigest()
        relative_path = redacted_path.relative_to(self._output_dir.parent)

        manifest_entry: Dict[str, object] = {
            "reference_id": str(reference_id),
            "captured_at": captured_at.isoformat(),
            "public_path": str(redacted_path.relative_to(self._output_dir)),
            "private_path": str(private_path.relative_to(self._output_dir)),
            "checksum": checksum,
            "tester_id": str(tester_id) if tester_id else None,
            "session_id": str(session_id) if session_id else None,
            "redacted": redact,
        }
        self._append_manifest(manifest_entry)

        event = ScreenshotCaptureEvent(
            name="feedback_screenshot_captured",
            timestamp=captured_at,
            details={
                "path": str(relative_path),
                "tester_id": str(tester_id) if tester_id else None,
                "session_id": str(session_id) if session_id else None,
                "reference_id": str(reference_id),
                "redacted": redact,
            },
        )
        self._record_event(event)

        return ScreenshotCaptureResult(
            path=redacted_path,
            relative_path=relative_path,
            captured_at=captured_at,
            reference_id=reference_id,
            private_path=private_path,
            checksum=checksum,
        )

    def _record_event(self, event: ScreenshotCaptureEvent) -> None:
        self._events.append(event)
        LOGGER.debug("Screenshot capture event: %s", event.details)
        if self._event_logger is not None:
            self._event_logger(event)

    def _append_manifest(self, entry: Dict[str, object]) -> None:
        line = json.dumps(entry, ensure_ascii=False)
        with self._manifest_path.open("a", encoding="utf-8") as stream:
            stream.write(line)
            stream.write("\n")

    def _hash_identifier(self, value: str) -> str:
        digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
        return digest[:32]

    def _build_redacted_image(self, image: Image.Image) -> Image.Image:
        redacted = image.copy()
        overlay = Image.new("RGBA", redacted.size, DEFAULT_REDACTED_OVERLAY)
        redacted.alpha_composite(overlay)
        return redacted


__all__ = [
    "ScreenshotCaptureEvent",
    "ScreenshotCaptureResult",
    "ScreenshotCaptureError",
    "FeedbackScreenshotCapture",
]

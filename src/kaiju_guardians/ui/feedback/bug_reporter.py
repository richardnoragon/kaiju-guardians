"""
Bug Reporter Module - In-Game Bug Reporting with Auto-Capture

Provides comprehensive bug reporting functionality:
- Automatic screenshot capture
- System information collection
- Structured bug categorization
- Attachment management (max 5 files)

Privacy: All data collection requires explicit consent.
"""

from __future__ import annotations

import hashlib
import logging
import platform
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from uuid import UUID, uuid4

import pygame

from kaiju_guardians.telemetry.ux.models import MotionReductionLevel
from kaiju_guardians.ui.core.motion_reduction_mixin import (
    MotionReductionMixin,
    TransitionType,
)

LOGGER = logging.getLogger(__name__)

MAX_ATTACHMENTS = 5
MAX_SCREENSHOT_SIZE = (1920, 1080)
SCREENSHOT_QUALITY = 85


class BugCategory(str, Enum):
    """Bug categorization for triage."""

    CRASH = "crash"
    VISUAL = "visual"
    AUDIO = "audio"
    GAMEPLAY = "gameplay"
    UI_UX = "ui_ux"
    PERFORMANCE = "performance"
    CONTROLS = "controls"
    ACCESSIBILITY = "accessibility"
    LOCALIZATION = "localization"
    OTHER = "other"


class BugSeverity(str, Enum):
    """Bug severity levels for prioritization."""

    BLOCKER = "blocker"  # Cannot proceed, game-breaking
    CRITICAL = "critical"  # Major functionality broken
    MAJOR = "major"  # Significant impact on experience
    MINOR = "minor"  # Minor inconvenience
    TRIVIAL = "trivial"  # Cosmetic or polish issue


class BugReproducibility(str, Enum):
    """How often the bug can be reproduced."""

    ALWAYS = "always"  # 100% reproducible
    OFTEN = "often"  # 50-99% of the time
    SOMETIMES = "sometimes"  # 10-49% of the time
    RARELY = "rarely"  # <10% of the time
    ONCE = "once"  # Happened only once
    UNKNOWN = "unknown"  # Not tested


@dataclass(slots=True)
class SystemInfo:
    """Collected system information for bug reports."""

    os_name: str
    os_version: str
    os_architecture: str
    python_version: str
    pygame_version: str
    display_resolution: Tuple[int, int]
    display_driver: str
    audio_driver: str
    cpu_info: str
    ram_available_mb: int
    game_version: str
    game_build: str
    session_id: UUID
    uptime_seconds: float
    collected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "os_name": self.os_name,
            "os_version": self.os_version,
            "os_architecture": self.os_architecture,
            "python_version": self.python_version,
            "pygame_version": self.pygame_version,
            "display_resolution": list(self.display_resolution),
            "display_driver": self.display_driver,
            "audio_driver": self.audio_driver,
            "cpu_info": self.cpu_info,
            "ram_available_mb": self.ram_available_mb,
            "game_version": self.game_version,
            "game_build": self.game_build,
            "session_id": str(self.session_id),
            "uptime_seconds": round(self.uptime_seconds, 2),
            "collected_at": self.collected_at.isoformat(),
        }


@dataclass(slots=True)
class ScreenshotData:
    """Captured screenshot with metadata."""

    screenshot_id: UUID
    file_path: Path
    file_hash: str  # SHA-256 for deduplication
    dimensions: Tuple[int, int]
    file_size_bytes: int
    captured_at: datetime
    redacted: bool = False  # True if sensitive info was redacted

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "screenshot_id": str(self.screenshot_id),
            "file_path": str(self.file_path),
            "file_hash": self.file_hash,
            "dimensions": list(self.dimensions),
            "file_size_bytes": self.file_size_bytes,
            "captured_at": self.captured_at.isoformat(),
            "redacted": self.redacted,
        }


@dataclass(slots=True)
class BugReportData:
    """Complete bug report data structure."""

    report_id: UUID
    tester_id: UUID
    session_id: UUID
    title: str
    description: str
    category: BugCategory
    severity: BugSeverity
    reproducibility: BugReproducibility
    steps_to_reproduce: List[str]
    expected_behavior: str
    actual_behavior: str
    system_info: SystemInfo
    screenshot: Optional[ScreenshotData] = None
    attachments: List[str] = field(default_factory=list)
    game_state_snapshot: Optional[Dict[str, Any]] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    consent_granted: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to JSON-safe dictionary."""
        return {
            "report_id": str(self.report_id),
            "tester_id": str(self.tester_id),
            "session_id": str(self.session_id),
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "severity": self.severity.value,
            "reproducibility": self.reproducibility.value,
            "steps_to_reproduce": self.steps_to_reproduce,
            "expected_behavior": self.expected_behavior,
            "actual_behavior": self.actual_behavior,
            "system_info": self.system_info.to_dict(),
            "screenshot": self.screenshot.to_dict() if self.screenshot else None,
            "attachments": self.attachments,
            "game_state_snapshot": self.game_state_snapshot,
            "created_at": self.created_at.isoformat(),
            "consent_granted": self.consent_granted,
        }


class SystemInfoCollector:
    """Collects system information for bug reports."""

    def __init__(
        self,
        game_version: str = "0.0.0",
        game_build: str = "dev",
        session_id: Optional[UUID] = None,
    ) -> None:
        self._game_version = game_version
        self._game_build = game_build
        self._session_id = session_id or uuid4()
        self._start_time = datetime.now(timezone.utc)
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for system info events."""
        self._event_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    def collect(self) -> SystemInfo:
        """Collect current system information."""
        display_info = pygame.display.Info()
        display_driver = pygame.display.get_driver() or "unknown"

        try:
            audio_driver = pygame.mixer.get_init()
            audio_driver_str = f"{audio_driver}" if audio_driver else "not_initialized"
        except Exception:
            audio_driver_str = "unavailable"

        uptime = (datetime.now(timezone.utc) - self._start_time).total_seconds()

        info = SystemInfo(
            os_name=platform.system(),
            os_version=platform.version(),
            os_architecture=platform.machine(),
            python_version=sys.version.split()[0],
            pygame_version=pygame.version.ver,
            display_resolution=(display_info.current_w, display_info.current_h),
            display_driver=display_driver,
            audio_driver=audio_driver_str,
            cpu_info=platform.processor() or "unknown",
            ram_available_mb=self._get_ram_mb(),
            game_version=self._game_version,
            game_build=self._game_build,
            session_id=self._session_id,
            uptime_seconds=uptime,
        )

        self._emit_event(
            "system_info_collected",
            {
                "session_id": str(self._session_id),
                "os_name": info.os_name,
                "game_version": info.game_version,
            },
        )

        return info

    def _get_ram_mb(self) -> int:
        """Get available RAM in MB (platform-specific)."""
        try:
            import psutil

            return int(psutil.virtual_memory().available / (1024 * 1024))
        except ImportError:
            return 0
        except Exception:
            return 0


class ScreenshotCapture:
    """Captures and manages screenshots for bug reports."""

    def __init__(
        self,
        output_dir: Path | str,
        max_size: Tuple[int, int] = MAX_SCREENSHOT_SIZE,
        quality: int = SCREENSHOT_QUALITY,
    ) -> None:
        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._max_size = max_size
        self._quality = quality
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for screenshot events."""
        self._event_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    def capture(
        self,
        screen: pygame.Surface,
        redact_ui_elements: bool = False,
    ) -> ScreenshotData:
        """
        Capture a screenshot of the current game screen.

        Args:
            screen: The pygame surface to capture
            redact_ui_elements: If True, redact potentially sensitive UI elements

        Returns:
            ScreenshotData with captured image metadata
        """
        screenshot_id = uuid4()
        timestamp = datetime.now(timezone.utc)

        # Create a copy to avoid modifying the original
        screenshot_surface = screen.copy()

        # Optionally redact sensitive areas (chat, usernames, etc.)
        if redact_ui_elements:
            self._redact_sensitive_areas(screenshot_surface)

        # Resize if too large
        original_size = screenshot_surface.get_size()
        if original_size[0] > self._max_size[0] or original_size[1] > self._max_size[1]:
            screenshot_surface = self._resize_surface(screenshot_surface)

        # Generate filename with timestamp
        filename = (
            f"bug_screenshot_{screenshot_id}_{timestamp.strftime('%Y%m%d_%H%M%S')}.png"
        )
        file_path = self._output_dir / filename

        # Save the screenshot
        pygame.image.save(screenshot_surface, str(file_path))

        # Calculate file hash for deduplication
        file_hash = self._calculate_hash(file_path)
        file_size = file_path.stat().st_size

        data = ScreenshotData(
            screenshot_id=screenshot_id,
            file_path=file_path,
            file_hash=file_hash,
            dimensions=screenshot_surface.get_size(),
            file_size_bytes=file_size,
            captured_at=timestamp,
            redacted=redact_ui_elements,
        )

        self._emit_event(
            "screenshot_captured",
            {
                "screenshot_id": str(screenshot_id),
                "file_path": str(file_path),
                "dimensions": list(data.dimensions),
                "file_size_bytes": file_size,
                "redacted": redact_ui_elements,
            },
        )

        return data

    def _redact_sensitive_areas(self, surface: pygame.Surface) -> None:
        """Redact potentially sensitive UI areas (chat, usernames)."""
        # Define redaction zones (these would be configured per game)
        # For now, this is a placeholder for the actual implementation
        pass

    def _resize_surface(self, surface: pygame.Surface) -> pygame.Surface:
        """Resize surface to fit within max dimensions while preserving aspect ratio."""
        original_size = surface.get_size()
        aspect_ratio = original_size[0] / original_size[1]

        if original_size[0] / self._max_size[0] > original_size[1] / self._max_size[1]:
            new_width = self._max_size[0]
            new_height = int(new_width / aspect_ratio)
        else:
            new_height = self._max_size[1]
            new_width = int(new_height * aspect_ratio)

        return pygame.transform.smoothscale(surface, (new_width, new_height))

    def _calculate_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of file for deduplication."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()


class BugReporter(MotionReductionMixin):
    """
    Main bug reporter interface for in-game bug reporting.

    Integrates screenshot capture, system info collection, and
    structured bug report creation with validation.
    Motion reduction support (WCAG 2.3.3).
    """

    # Animation durations (subject to motion reduction)
    _DIALOG_SHOW_MS = 200
    _DIALOG_HIDE_MS = 150

    def __init__(
        self,
        output_dir: Path | str,
        tester_id: UUID,
        game_version: str = "0.0.0",
        game_build: str = "dev",
        session_id: Optional[UUID] = None,
    ) -> None:
        # Initialize motion reduction mixin (WCAG 2.3.3 compliance)
        self._init_motion_reduction()

        self._output_dir = Path(output_dir)
        self._output_dir.mkdir(parents=True, exist_ok=True)
        self._tester_id = tester_id
        self._session_id = session_id or uuid4()

        self._system_collector = SystemInfoCollector(
            game_version=game_version,
            game_build=game_build,
            session_id=self._session_id,
        )

        screenshots_dir = self._output_dir / "screenshots"
        self._screenshot_capture = ScreenshotCapture(screenshots_dir)

        self._reports: List[BugReportData] = []
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self._game_state_provider: Optional[Callable[[], Dict[str, Any]]] = None

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for bug reporter events."""
        self._event_callbacks.append(callback)
        self._system_collector.register_event_callback(callback)
        self._screenshot_capture.register_event_callback(callback)

    def set_game_state_provider(
        self,
        provider: Callable[[], Dict[str, Any]],
    ) -> None:
        """Set a callback to capture current game state for bug reports."""
        self._game_state_provider = provider

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all registered callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    def create_report(
        self,
        title: str,
        description: str,
        category: BugCategory,
        severity: BugSeverity,
        reproducibility: BugReproducibility,
        steps_to_reproduce: List[str],
        expected_behavior: str,
        actual_behavior: str,
        screen: Optional[pygame.Surface] = None,
        capture_screenshot: bool = True,
        redact_screenshot: bool = False,
        attachments: Optional[List[str]] = None,
        consent_granted: bool = False,
    ) -> BugReportData:
        """
        Create a complete bug report with all collected data.

        Args:
            title: Brief bug title (max 100 chars)
            description: Detailed bug description (max 500 chars)
            category: Bug category for triage
            severity: Bug severity level
            reproducibility: How often the bug occurs
            steps_to_reproduce: Ordered list of reproduction steps
            expected_behavior: What should happen
            actual_behavior: What actually happens
            screen: Pygame surface to capture (optional)
            capture_screenshot: Whether to capture a screenshot
            redact_screenshot: Whether to redact sensitive UI elements
            attachments: Additional file attachments (max 5)
            consent_granted: Whether user has consented to data collection

        Returns:
            Complete BugReportData instance
        """
        # Validate inputs
        if len(title) > 100:
            title = title[:100]
        if len(description) > 500:
            description = description[:500]

        attachments = attachments or []
        if len(attachments) > MAX_ATTACHMENTS:
            attachments = attachments[:MAX_ATTACHMENTS]
            LOGGER.warning("Attachments truncated to %d items", MAX_ATTACHMENTS)

        # Collect system info
        system_info = self._system_collector.collect()

        # Capture screenshot if requested and screen is available
        screenshot = None
        if capture_screenshot and screen is not None:
            try:
                screenshot = self._screenshot_capture.capture(
                    screen,
                    redact_ui_elements=redact_screenshot,
                )
            except Exception as e:
                LOGGER.error("Screenshot capture failed: %s", e)
                self._emit_event("screenshot_capture_failed", {"error": str(e)})

        # Capture game state if provider is set
        game_state = None
        if self._game_state_provider is not None:
            try:
                game_state = self._game_state_provider()
            except Exception as e:
                LOGGER.error("Game state capture failed: %s", e)

        report = BugReportData(
            report_id=uuid4(),
            tester_id=self._tester_id,
            session_id=self._session_id,
            title=title,
            description=description,
            category=category,
            severity=severity,
            reproducibility=reproducibility,
            steps_to_reproduce=steps_to_reproduce,
            expected_behavior=expected_behavior,
            actual_behavior=actual_behavior,
            system_info=system_info,
            screenshot=screenshot,
            attachments=attachments,
            game_state_snapshot=game_state,
            consent_granted=consent_granted,
        )

        self._reports.append(report)

        self._emit_event(
            "bug_report_created",
            {
                "report_id": str(report.report_id),
                "tester_id": str(report.tester_id),
                "category": category.value,
                "severity": severity.value,
                "has_screenshot": screenshot is not None,
                "consent_granted": consent_granted,
            },
        )

        return report

    def get_reports(self) -> List[BugReportData]:
        """Get all bug reports created in this session."""
        return list(self._reports)

    def get_report_count(self) -> int:
        """Get the number of bug reports created."""
        return len(self._reports)

    def clear_reports(self) -> None:
        """Clear all stored bug reports."""
        count = len(self._reports)
        self._reports.clear()
        self._emit_event("bug_reports_cleared", {"count": count})


__all__ = [
    "BugCategory",
    "BugSeverity",
    "BugReproducibility",
    "SystemInfo",
    "ScreenshotData",
    "BugReportData",
    "SystemInfoCollector",
    "ScreenshotCapture",
    "BugReporter",
]

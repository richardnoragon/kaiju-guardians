"""
Build Manager - Beta Builds Download Area

Manages beta build distribution, version tracking, and
automatic update notifications.

Features:
- List available builds
- Track installed version
- Download management
- Changelog display
- Auto-update notifications
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional
from uuid import UUID, uuid4

LOGGER = logging.getLogger(__name__)


class BuildChannel(str, Enum):
    """Build distribution channel."""

    STABLE = "stable"  # Most stable beta builds
    BETA = "beta"  # Regular beta updates
    NIGHTLY = "nightly"  # Latest, potentially unstable
    HOTFIX = "hotfix"  # Emergency fixes


class BuildPlatform(str, Enum):
    """Supported platforms."""

    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"
    ALL = "all"  # Platform-independent


class BuildStatus(str, Enum):
    """Status of a build."""

    AVAILABLE = "available"
    DOWNLOADING = "downloading"
    INSTALLED = "installed"
    DEPRECATED = "deprecated"
    RECALLED = "recalled"  # Critical issue found


@dataclass(slots=True)
class ChangelogEntry:
    """A changelog entry for a build."""

    category: str  # "feature", "bugfix", "improvement", "breaking"
    description: str
    issue_refs: List[str] = field(default_factory=list)  # e.g., ["#123", "#456"]

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "category": self.category,
            "description": self.description,
            "issue_refs": self.issue_refs,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ChangelogEntry":
        """Create from dictionary."""
        return cls(
            category=data["category"],
            description=data["description"],
            issue_refs=data.get("issue_refs", []),
        )


@dataclass(slots=True)
class BetaBuild:
    """Information about a beta build."""

    build_id: UUID
    version: str  # Semantic version e.g., "0.9.1-beta.3"
    channel: BuildChannel
    platform: BuildPlatform
    release_date: datetime
    download_url: str
    file_size_bytes: int
    checksum_sha256: str
    changelog: List[ChangelogEntry] = field(default_factory=list)
    min_required_version: Optional[str] = None  # Minimum version to upgrade from
    status: BuildStatus = BuildStatus.AVAILABLE
    download_count: int = 0
    notes: Optional[str] = None  # Additional release notes
    known_issues: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "build_id": str(self.build_id),
            "version": self.version,
            "channel": self.channel.value,
            "platform": self.platform.value,
            "release_date": self.release_date.isoformat(),
            "download_url": self.download_url,
            "file_size_bytes": self.file_size_bytes,
            "checksum_sha256": self.checksum_sha256,
            "changelog": [c.to_dict() for c in self.changelog],
            "min_required_version": self.min_required_version,
            "status": self.status.value,
            "download_count": self.download_count,
            "notes": self.notes,
            "known_issues": self.known_issues,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BetaBuild":
        """Create from dictionary."""
        return cls(
            build_id=UUID(data["build_id"]),
            version=data["version"],
            channel=BuildChannel(data["channel"]),
            platform=BuildPlatform(data["platform"]),
            release_date=datetime.fromisoformat(data["release_date"]),
            download_url=data["download_url"],
            file_size_bytes=data["file_size_bytes"],
            checksum_sha256=data["checksum_sha256"],
            changelog=[ChangelogEntry.from_dict(c) for c in data.get("changelog", [])],
            min_required_version=data.get("min_required_version"),
            status=BuildStatus(data.get("status", "available")),
            download_count=data.get("download_count", 0),
            notes=data.get("notes"),
            known_issues=data.get("known_issues", []),
        )

    @property
    def file_size_mb(self) -> float:
        """Get file size in megabytes."""
        return self.file_size_bytes / (1024 * 1024)

    def is_available(self) -> bool:
        """Check if build is available for download."""
        return self.status == BuildStatus.AVAILABLE

    def can_upgrade_from(self, current_version: str) -> bool:
        """Check if upgrade is possible from current version."""
        if not self.min_required_version:
            return True
        return self._compare_versions(current_version, self.min_required_version) >= 0

    @staticmethod
    def _compare_versions(v1: str, v2: str) -> int:
        """Compare two version strings. Returns -1, 0, or 1."""

        # Simplified comparison - production should use proper semver
        def normalize(v: str) -> List[int]:
            # Strip beta/alpha suffixes for base comparison
            base = v.split("-")[0]
            return [int(x) for x in base.split(".")]

        parts1 = normalize(v1)
        parts2 = normalize(v2)

        for p1, p2 in zip(parts1, parts2):
            if p1 < p2:
                return -1
            if p1 > p2:
                return 1

        return len(parts1) - len(parts2)


@dataclass(slots=True)
class DownloadProgress:
    """Track download progress."""

    build_id: UUID
    total_bytes: int
    downloaded_bytes: int
    started_at: datetime
    status: str  # "downloading", "paused", "completed", "failed"
    error_message: Optional[str] = None

    @property
    def progress_percent(self) -> float:
        """Get download progress as percentage."""
        if self.total_bytes == 0:
            return 0.0
        return (self.downloaded_bytes / self.total_bytes) * 100


class BuildManager:
    """
    Manages beta build distribution and updates.

    Features:
    - List available builds by channel/platform
    - Track installed version
    - Download with progress tracking
    - Verify checksum
    - Changelog display
    - Auto-update notifications
    """

    def __init__(
        self,
        storage_path: Optional[Path | str] = None,
        current_version: str = "0.0.0",
        current_platform: Optional[BuildPlatform] = None,
    ) -> None:
        self._storage_path = Path(storage_path) if storage_path else None
        self._current_version = current_version
        self._current_platform = current_platform or self._detect_platform()
        self._builds: Dict[UUID, BetaBuild] = {}
        self._downloads: Dict[UUID, DownloadProgress] = {}
        self._installed_build_id: Optional[UUID] = None
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []
        self._preferred_channel = BuildChannel.BETA

        if self._storage_path:
            self._storage_path.mkdir(parents=True, exist_ok=True)
            self._load_from_storage()

    @property
    def current_version(self) -> str:
        """Get current installed version."""
        return self._current_version

    @property
    def current_platform(self) -> BuildPlatform:
        """Get current platform."""
        return self._current_platform

    @property
    def preferred_channel(self) -> BuildChannel:
        """Get preferred update channel."""
        return self._preferred_channel

    @preferred_channel.setter
    def preferred_channel(self, channel: BuildChannel) -> None:
        """Set preferred update channel."""
        self._preferred_channel = channel
        self._save_to_storage()

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register callback for events."""
        self._event_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit event to callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    # ------------------------------------------------------------------
    # Build Registry
    # ------------------------------------------------------------------

    def register_build(self, build: BetaBuild) -> None:
        """Register a new build."""
        self._builds[build.build_id] = build
        self._save_to_storage()

        self._emit_event(
            "build_registered",
            {
                "build_id": str(build.build_id),
                "version": build.version,
                "channel": build.channel.value,
            },
        )

    def get_build(self, build_id: UUID) -> Optional[BetaBuild]:
        """Get a specific build."""
        return self._builds.get(build_id)

    def get_build_by_version(self, version: str) -> Optional[BetaBuild]:
        """Get a build by version string."""
        for build in self._builds.values():
            if build.version == version and build.platform in {
                self._current_platform,
                BuildPlatform.ALL,
            }:
                return build
        return None

    def get_available_builds(
        self,
        channel: Optional[BuildChannel] = None,
        platform: Optional[BuildPlatform] = None,
        include_deprecated: bool = False,
    ) -> List[BetaBuild]:
        """Get list of available builds."""
        platform = platform or self._current_platform

        builds = []
        for build in self._builds.values():
            # Filter by platform
            if build.platform not in {platform, BuildPlatform.ALL}:
                continue

            # Filter by channel
            if channel and build.channel != channel:
                continue

            # Filter by status
            if not include_deprecated:
                if build.status in {BuildStatus.DEPRECATED, BuildStatus.RECALLED}:
                    continue

            builds.append(build)

        # Sort by release date, newest first
        builds.sort(key=lambda b: b.release_date, reverse=True)
        return builds

    def get_latest_build(
        self,
        channel: Optional[BuildChannel] = None,
    ) -> Optional[BetaBuild]:
        """Get the latest available build."""
        channel = channel or self._preferred_channel
        builds = self.get_available_builds(channel=channel)
        return builds[0] if builds else None

    # ------------------------------------------------------------------
    # Update Checking
    # ------------------------------------------------------------------

    def check_for_updates(self) -> Optional[BetaBuild]:
        """Check if a newer version is available."""
        latest = self.get_latest_build()

        if not latest:
            return None

        # Compare versions
        if BetaBuild._compare_versions(latest.version, self._current_version) > 0:
            if latest.can_upgrade_from(self._current_version):
                self._emit_event(
                    "update_available",
                    {
                        "current_version": self._current_version,
                        "new_version": latest.version,
                        "channel": latest.channel.value,
                    },
                )
                return latest

        return None

    def get_version_history(
        self,
        limit: int = 10,
    ) -> List[BetaBuild]:
        """Get version history for changelog viewing."""
        builds = self.get_available_builds(include_deprecated=True)
        return builds[:limit]

    def get_changelog_since(
        self,
        since_version: str,
    ) -> List[ChangelogEntry]:
        """Get combined changelog since a specific version."""
        entries: List[ChangelogEntry] = []

        for build in self._builds.values():
            if BetaBuild._compare_versions(build.version, since_version) > 0:
                entries.extend(build.changelog)

        return entries

    # ------------------------------------------------------------------
    # Download Management
    # ------------------------------------------------------------------

    def start_download(self, build_id: UUID) -> Optional[DownloadProgress]:
        """Start downloading a build."""
        build = self._builds.get(build_id)
        if not build or not build.is_available():
            return None

        # Check if already downloading
        if build_id in self._downloads:
            existing = self._downloads[build_id]
            if existing.status == "downloading":
                return existing

        progress = DownloadProgress(
            build_id=build_id,
            total_bytes=build.file_size_bytes,
            downloaded_bytes=0,
            started_at=datetime.now(timezone.utc),
            status="downloading",
        )
        self._downloads[build_id] = progress

        build.download_count += 1
        self._save_to_storage()

        self._emit_event(
            "download_started",
            {
                "build_id": str(build_id),
                "version": build.version,
                "size_mb": build.file_size_mb,
            },
        )

        return progress

    def update_download_progress(
        self,
        build_id: UUID,
        downloaded_bytes: int,
    ) -> Optional[DownloadProgress]:
        """Update download progress."""
        progress = self._downloads.get(build_id)
        if not progress:
            return None

        progress.downloaded_bytes = downloaded_bytes

        if downloaded_bytes >= progress.total_bytes:
            progress.status = "completed"
            self._emit_event(
                "download_completed",
                {
                    "build_id": str(build_id),
                },
            )

        return progress

    def fail_download(
        self,
        build_id: UUID,
        error_message: str,
    ) -> None:
        """Mark download as failed."""
        progress = self._downloads.get(build_id)
        if progress:
            progress.status = "failed"
            progress.error_message = error_message

            self._emit_event(
                "download_failed",
                {
                    "build_id": str(build_id),
                    "error": error_message,
                },
            )

    def get_download_progress(self, build_id: UUID) -> Optional[DownloadProgress]:
        """Get download progress for a build."""
        return self._downloads.get(build_id)

    def verify_checksum(
        self,
        build_id: UUID,
        file_path: Path | str,
    ) -> bool:
        """Verify downloaded file checksum."""
        build = self._builds.get(build_id)
        if not build:
            return False

        file_path = Path(file_path)
        if not file_path.exists():
            return False

        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256.update(chunk)

        calculated = sha256.hexdigest()
        return calculated.lower() == build.checksum_sha256.lower()

    # ------------------------------------------------------------------
    # Installation
    # ------------------------------------------------------------------

    def mark_installed(
        self,
        build_id: UUID,
    ) -> bool:
        """Mark a build as installed."""
        build = self._builds.get(build_id)
        if not build:
            return False

        # Update old installed build status
        if self._installed_build_id:
            old_build = self._builds.get(self._installed_build_id)
            if old_build:
                old_build.status = BuildStatus.DEPRECATED

        build.status = BuildStatus.INSTALLED
        self._installed_build_id = build_id
        self._current_version = build.version
        self._save_to_storage()

        self._emit_event(
            "build_installed",
            {
                "build_id": str(build_id),
                "version": build.version,
            },
        )

        return True

    def get_installed_build(self) -> Optional[BetaBuild]:
        """Get the currently installed build."""
        if self._installed_build_id:
            return self._builds.get(self._installed_build_id)
        return None

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get build distribution statistics."""
        builds = list(self._builds.values())

        by_channel: Dict[str, int] = {}
        by_status: Dict[str, int] = {}
        total_downloads = 0

        for build in builds:
            by_channel[build.channel.value] = by_channel.get(build.channel.value, 0) + 1
            by_status[build.status.value] = by_status.get(build.status.value, 0) + 1
            total_downloads += build.download_count

        return {
            "total_builds": len(builds),
            "current_version": self._current_version,
            "preferred_channel": self._preferred_channel.value,
            "by_channel": by_channel,
            "by_status": by_status,
            "total_downloads": total_downloads,
            "active_downloads": sum(
                1 for d in self._downloads.values() if d.status == "downloading"
            ),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _detect_platform(self) -> BuildPlatform:
        """Detect current platform."""
        import sys

        if sys.platform.startswith("win"):
            return BuildPlatform.WINDOWS
        elif sys.platform == "darwin":
            return BuildPlatform.MACOS
        else:
            return BuildPlatform.LINUX

    # ------------------------------------------------------------------
    # Storage
    # ------------------------------------------------------------------

    def _save_to_storage(self) -> None:
        """Save data to storage."""
        if not self._storage_path:
            return

        data = {
            "version": "1.0",
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "current_version": self._current_version,
            "preferred_channel": self._preferred_channel.value,
            "installed_build_id": (
                str(self._installed_build_id) if self._installed_build_id else None
            ),
            "builds": [b.to_dict() for b in self._builds.values()],
        }

        file_path = self._storage_path / "builds.json"
        file_path.write_text(json.dumps(data, indent=2))

    def _load_from_storage(self) -> None:
        """Load data from storage."""
        if not self._storage_path:
            return

        file_path = self._storage_path / "builds.json"
        if not file_path.exists():
            return

        try:
            data = json.loads(file_path.read_text())

            self._current_version = data.get("current_version", "0.0.0")
            self._preferred_channel = BuildChannel(
                data.get("preferred_channel", "beta")
            )

            if data.get("installed_build_id"):
                self._installed_build_id = UUID(data["installed_build_id"])

            for b_data in data.get("builds", []):
                build = BetaBuild.from_dict(b_data)
                self._builds[build.build_id] = build

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            LOGGER.error("Failed to load builds: %s", e)


__all__ = [
    "BuildChannel",
    "BuildPlatform",
    "BuildStatus",
    "ChangelogEntry",
    "BetaBuild",
    "DownloadProgress",
    "BuildManager",
]

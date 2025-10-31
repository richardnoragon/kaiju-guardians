"""Settings persistence utilities for beta UX readiness."""

from __future__ import annotations

import hashlib
import json
import logging
import shutil
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Deque, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Encapsulates validation status for a settings profile."""

    is_valid: bool
    errors: List[str] = field(default_factory=list)

    def raise_for_errors(self) -> None:
        """Raise ValueError when validation fails."""

        if not self.is_valid:
            raise ValueError("; ".join(self.errors))


@dataclass
class AudioSettings:
    """Audio settings with per-channel gain values."""

    master_volume: float = 0.8
    music_volume: float = 0.7
    sfx_volume: float = 0.8
    voice_volume: float = 0.85
    device: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "master_volume": self.master_volume,
            "music_volume": self.music_volume,
            "sfx_volume": self.sfx_volume,
            "voice_volume": self.voice_volume,
            "device": self.device,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioSettings":
        return cls(
            master_volume=float(data.get("master_volume", 0.8)),
            music_volume=float(data.get("music_volume", 0.7)),
            sfx_volume=float(data.get("sfx_volume", 0.8)),
            voice_volume=float(data.get("voice_volume", 0.85)),
            device=data.get("device"),
        )


@dataclass
class VideoSettings:
    """Video, display, and rendering preferences."""

    resolution_width: int = 1920
    resolution_height: int = 1080
    fullscreen: bool = False
    vsync: bool = True
    quality_preset: str = "high"
    frame_limit: int = 60
    brightness: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "resolution_width": self.resolution_width,
            "resolution_height": self.resolution_height,
            "fullscreen": self.fullscreen,
            "vsync": self.vsync,
            "quality_preset": self.quality_preset,
            "frame_limit": self.frame_limit,
            "brightness": self.brightness,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VideoSettings":
        return cls(
            resolution_width=int(data.get("resolution_width", 1920)),
            resolution_height=int(data.get("resolution_height", 1080)),
            fullscreen=bool(data.get("fullscreen", False)),
            vsync=bool(data.get("vsync", True)),
            quality_preset=str(data.get("quality_preset", "high")),
            frame_limit=int(data.get("frame_limit", 60)),
            brightness=float(data.get("brightness", 1.0)),
        )


@dataclass
class AccessibilitySettings:
    """Accessibility toggles exposed in the UX settings surface."""

    colorblind_mode: str = "off"
    text_scale: int = 100
    high_contrast_mode: bool = False
    motion_reduction: bool = False
    subtitles_enabled: bool = True
    subtitle_size: str = "standard"
    motion_reduction_level: str = "off"

    def __post_init__(self) -> None:
        self.colorblind_mode = _normalise_colorblind_mode(self.colorblind_mode)
        self.text_scale = _normalise_text_scale(self.text_scale)
        self.motion_reduction_level = _normalise_motion_level(
            self.motion_reduction_level,
            self.motion_reduction,
        )
        self.motion_reduction = self.motion_reduction_level != "off"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "colorblind_mode": self.colorblind_mode,
            "text_scale": self.text_scale,
            "high_contrast_mode": self.high_contrast_mode,
            "motion_reduction": self.motion_reduction,
            "subtitles_enabled": self.subtitles_enabled,
            "subtitle_size": self.subtitle_size,
            "motion_reduction_level": self.motion_reduction_level,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AccessibilitySettings":
        return cls(
            colorblind_mode=str(data.get("colorblind_mode", "off")),
            text_scale=int(data.get("text_scale", 100)),
            high_contrast_mode=bool(data.get("high_contrast_mode", False)),
            motion_reduction=bool(data.get("motion_reduction", False)),
            subtitles_enabled=bool(data.get("subtitles_enabled", True)),
            subtitle_size=str(data.get("subtitle_size", "standard")),
            motion_reduction_level=str(
                data.get(
                    "motion_reduction_level",
                    data.get("motion_reduction", "off"),
                )
            ),
        )


_ALLOWED_COLORBLIND_MODES = {
    "off",
    "protanopia",
    "deuteranopia",
    "tritanopia",
    "monochrome",
}

_LEGACY_COLORBLIND_ALIASES = {
    "monochromacy": "monochrome",
    "grayscale": "monochrome",
}


def _normalise_colorblind_mode(value: Any) -> str:
    candidate = str(value).strip().lower()
    mapped = _LEGACY_COLORBLIND_ALIASES.get(candidate, candidate)
    if mapped not in _ALLOWED_COLORBLIND_MODES:
        return "off"
    return mapped


_ALLOWED_TEXT_SCALES = [100, 125, 150, 200]


def _normalise_text_scale(value: Any) -> int:
    try:
        candidate = int(value)
    except (TypeError, ValueError):
        return 100
    if candidate in _ALLOWED_TEXT_SCALES:
        return candidate
    # Fall back to the closest supported value for legacy payloads such as 175.
    nearest = min(
        _ALLOWED_TEXT_SCALES,
        key=lambda option: abs(option - candidate),
    )
    return nearest


_ALLOWED_MOTION_LEVELS = {"off", "reduced", "minimal"}


def _normalise_motion_level(value: Any, legacy_flag: bool) -> str:
    candidate = str(value).strip().lower()
    if candidate in {"true", "1"}:
        candidate = "reduced"
    elif candidate in {"false", "0"}:
        candidate = "off"
    if candidate not in _ALLOWED_MOTION_LEVELS:
        return "reduced" if legacy_flag else "off"
    return candidate


@dataclass
class ControlsSettings:
    """Control scheme and sensitivity preferences."""

    control_scheme: str = "keyboard_mouse"
    controller_layout: str = "default"
    sensitivity: float = 1.0
    invert_y_axis: bool = False
    dead_zone: float = 0.05

    def to_dict(self) -> Dict[str, Any]:
        return {
            "control_scheme": self.control_scheme,
            "controller_layout": self.controller_layout,
            "sensitivity": self.sensitivity,
            "invert_y_axis": self.invert_y_axis,
            "dead_zone": self.dead_zone,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ControlsSettings":
        return cls(
            control_scheme=str(data.get("control_scheme", "keyboard_mouse")),
            controller_layout=str(data.get("controller_layout", "default")),
            sensitivity=float(data.get("sensitivity", 1.0)),
            invert_y_axis=bool(data.get("invert_y_axis", False)),
            dead_zone=float(data.get("dead_zone", 0.05)),
        )


@dataclass
class GameplaySettings:
    """Gameplay level preferences and helper toggles."""

    difficulty: str = "normal"
    tutorials_enabled: bool = True
    hints_enabled: bool = True
    coop_enabled: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "difficulty": self.difficulty,
            "tutorials_enabled": self.tutorials_enabled,
            "hints_enabled": self.hints_enabled,
            "coop_enabled": self.coop_enabled,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameplaySettings":
        return cls(
            difficulty=str(data.get("difficulty", "normal")),
            tutorials_enabled=bool(data.get("tutorials_enabled", True)),
            hints_enabled=bool(data.get("hints_enabled", True)),
            coop_enabled=bool(data.get("coop_enabled", True)),
        )


@dataclass
class SettingsProfile:
    """Aggregate settings profile broken into UX categories."""

    audio: AudioSettings = field(default_factory=AudioSettings)
    video: VideoSettings = field(default_factory=VideoSettings)
    accessibility: AccessibilitySettings = field(default_factory=AccessibilitySettings)
    controls: ControlsSettings = field(default_factory=ControlsSettings)
    gameplay: GameplaySettings = field(default_factory=GameplaySettings)
    profile_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    checksum: str = ""

    def __post_init__(self) -> None:
        if not self.profile_id:
            self.profile_id = str(uuid.uuid4())
        self.updated_at = _coerce_datetime(self.updated_at)
        if not self.checksum:
            self.checksum = self.compute_checksum()

    def to_dict(self, *, include_checksum: bool = True) -> Dict[str, Any]:
        data = {
            "profile_id": self.profile_id,
            "updated_at": self.updated_at.isoformat(),
            "audio": self.audio.to_dict(),
            "video": self.video.to_dict(),
            "accessibility": self.accessibility.to_dict(),
            "controls": self.controls.to_dict(),
            "gameplay": self.gameplay.to_dict(),
        }
        if include_checksum:
            data["checksum"] = self.checksum
        return data

    def canonical_payload(self) -> Dict[str, Any]:
        """Return payload used for checksum (excludes checksum)."""

        return self.to_dict(include_checksum=False)

    def compute_checksum(self) -> str:
        payload = self.canonical_payload()
        serialized = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        return hashlib.sha256(serialized).hexdigest()

    def refresh_integrity(self, *, updated_at: Optional[datetime] = None) -> None:
        if updated_at is not None:
            self.updated_at = _coerce_datetime(updated_at)
        else:
            self.updated_at = _coerce_datetime(self.updated_at)
        self.checksum = self.compute_checksum()

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SettingsProfile":
        profile = cls(
            audio=AudioSettings.from_dict(data.get("audio", {})),
            video=VideoSettings.from_dict(data.get("video", {})),
            accessibility=AccessibilitySettings.from_dict(
                data.get("accessibility", {})
            ),
            controls=ControlsSettings.from_dict(data.get("controls", {})),
            gameplay=GameplaySettings.from_dict(data.get("gameplay", {})),
            profile_id=str(data.get("profile_id") or uuid.uuid4()),
            updated_at=_coerce_datetime(data.get("updated_at")),
            checksum=str(data.get("checksum") or ""),
        )
        return profile

    @classmethod
    def default(cls) -> "SettingsProfile":
        profile = cls()
        profile.refresh_integrity(updated_at=datetime.now(timezone.utc))
        return profile

    def copy(self) -> "SettingsProfile":
        return SettingsProfile.from_dict(self.to_dict())


@dataclass(frozen=True)
class SettingsEvent:
    """Represents a SettingsManager lifecycle event."""

    name: str
    timestamp: datetime
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat(),
            "details": self.details,
        }


SettingsListener = Callable[[SettingsEvent], None]


def _coerce_datetime(value: Optional[Any]) -> datetime:
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    if isinstance(value, str):
        candidate = value.strip()
        if candidate.endswith("Z"):
            candidate = candidate.replace("Z", "+00:00")
        try:
            return datetime.fromisoformat(candidate).astimezone(timezone.utc)
        except ValueError:
            logger.warning("Invalid datetime during settings parse: %s", value)
    return datetime.now(timezone.utc)


class SettingsManager:
    """Manages user settings with validation, events, and persistence."""

    _MAX_BACKUPS = 3

    def __init__(self, settings_dir: Optional[Path | str] = None) -> None:
        base_dir = Path(settings_dir) if settings_dir else Path("saves") / "settings"
        base_dir.mkdir(parents=True, exist_ok=True)
        self._settings_path = base_dir / "user_settings.json"
        self._backup_path = base_dir / "user_settings.backup.json"
        self._backup_rotation: List[Path] = [
            self._backup_path,
            *[
                base_dir / f"user_settings.backup.{index}.json"
                for index in range(1, self._MAX_BACKUPS)
            ],
        ]

        self._current_profile: SettingsProfile = SettingsProfile.default()
        self._last_validation: Optional[ValidationResult] = None
        self._last_saved_at: Optional[datetime] = None
        self._listeners: Dict[str, SettingsListener] = {}
        self._events: Deque[SettingsEvent] = deque(maxlen=100)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def load_settings(self) -> SettingsProfile:
        """Load settings from disk, falling back to backups or defaults."""

        self._record_event("load_started", path=str(self._settings_path))

        if not self._settings_path.exists():
            self._record_event("load_missing_file", path=str(self._settings_path))
            defaults = SettingsProfile.default()
            self._current_profile = defaults.copy()
            self._last_validation = self.validate_settings(self._current_profile)
            return self._current_profile.copy()

        try:
            payload = json.loads(self._settings_path.read_text(encoding="utf-8"))
            profile = SettingsProfile.from_dict(payload)
        except (OSError, json.JSONDecodeError) as error:
            self._record_event(
                "load_parse_failed",
                path=str(self._settings_path),
                error=str(error),
            )
            restored = self._attempt_restore_from_backups(reason="parse_error")
            if restored:
                return restored
            return self._fallback_to_defaults(reason="parse_error")

        computed_checksum = profile.compute_checksum()
        if not profile.checksum or profile.checksum != computed_checksum:
            self._record_event(
                "load_checksum_mismatch",
                expected=profile.checksum,
                actual=computed_checksum,
            )
            restored = self._attempt_restore_from_backups(reason="checksum_mismatch")
            if restored:
                return restored
            return self._fallback_to_defaults(reason="checksum_mismatch")

        validation = self.validate_settings(profile)
        self._last_validation = validation
        if not validation.is_valid:
            self._record_event(
                "load_validation_failed",
                errors=list(validation.errors),
            )
            restored = self._attempt_restore_from_backups(reason="validation_failed")
            if restored:
                return restored
            return self._fallback_to_defaults(reason="validation_failed")

        self._current_profile = profile
        self._last_saved_at = profile.updated_at
        self._record_event(
            "load_completed",
            checksum=profile.checksum,
            updated_at=profile.updated_at.isoformat(),
        )
        return profile.copy()

    def save_settings(self, profile: SettingsProfile, *, source: str = "user") -> bool:
        """Persist the provided profile when it passes validation."""

        self._record_event("save_started", source=source)

        validation = self.validate_settings(profile)
        self._last_validation = validation
        if not validation.is_valid:
            self._record_event(
                "save_validation_failed",
                source=source,
                errors=list(validation.errors),
            )
            return False

        profile_copy = SettingsProfile.from_dict(profile.to_dict())
        profile_copy.refresh_integrity(updated_at=datetime.now(timezone.utc))

        self._settings_path.parent.mkdir(parents=True, exist_ok=True)
        self._rotate_backups()

        serialized = json.dumps(profile_copy.to_dict(), indent=2, sort_keys=True)
        self._settings_path.write_text(serialized, encoding="utf-8")
        self._current_profile = profile_copy.copy()
        self._last_saved_at = self._current_profile.updated_at

        event = self._record_event(
            "save_completed",
            source=source,
            checksum=self._current_profile.checksum,
            updated_at=self._current_profile.updated_at.isoformat(),
            profile=self._current_profile.to_dict(),
        )
        self._notify_listeners(event)
        return True

    def validate_settings(self, profile: SettingsProfile) -> ValidationResult:
        """Run a full validation pass across all settings categories."""

        errors: List[str] = []

        def _within(value: float, lower: float, upper: float) -> bool:
            return lower <= value <= upper

        # Audio checks
        for label, value in {
            "master_volume": profile.audio.master_volume,
            "music_volume": profile.audio.music_volume,
            "sfx_volume": profile.audio.sfx_volume,
            "voice_volume": profile.audio.voice_volume,
        }.items():
            if not _within(value, 0.0, 1.0):
                errors.append(f"Audio {label} must be between 0.0 and 1.0")

        # Video checks
        if (
            profile.video.resolution_width < 640
            or profile.video.resolution_height < 480
        ):
            errors.append("Resolution must be at least 640x480")
        if profile.video.frame_limit not in {30, 45, 60, 90, 120, 144}:
            errors.append("Frame limit must match supported presets")
        if not _within(profile.video.brightness, 0.5, 1.5):
            errors.append("Brightness must be between 0.5 and 1.5")
        if profile.video.quality_preset not in {
            "low",
            "medium",
            "high",
            "ultra",
        }:
            errors.append("Quality preset is not recognised")

        # Accessibility checks
        allowed_modes = {
            "off",
            "protanopia",
            "deuteranopia",
            "tritanopia",
            "monochromacy",
        }
        if profile.accessibility.colorblind_mode not in allowed_modes:
            errors.append("Colorblind mode is not supported")
        if profile.accessibility.text_scale not in {100, 125, 150, 175, 200}:
            errors.append("Text scale must be 100, 125, 150, 175, or 200")
        if profile.accessibility.subtitle_size not in {
            "small",
            "standard",
            "large",
        }:
            errors.append("Subtitle size must be small, standard, or large")

        # Controls checks
        if profile.controls.control_scheme not in {
            "keyboard_mouse",
            "controller",
        }:
            errors.append("Control scheme must be keyboard_mouse/controller")
        if not _within(profile.controls.sensitivity, 0.1, 10.0):
            errors.append("Control sensitivity must be between 0.1 and 10.0")
        if not _within(profile.controls.dead_zone, 0.0, 0.5):
            errors.append("Dead zone must be between 0.0 and 0.5")

        # Gameplay checks
        if profile.gameplay.difficulty not in {"story", "normal", "challenge"}:
            errors.append("Difficulty must be story, normal, or challenge")

        return ValidationResult(is_valid=not errors, errors=errors)

    def reset_to_defaults(self, category: Optional[str] = None) -> SettingsProfile:
        """Reset either the entire profile or a single category to defaults."""

        defaults = SettingsProfile.default()
        if category is None:
            self.save_settings(defaults, source="reset_all")
            return self._current_profile.copy()

        if not hasattr(self._current_profile, category):
            raise ValueError(f"Unknown settings category: {category}")

        refreshed = self._current_profile.copy()
        setattr(refreshed, category, getattr(defaults, category))
        self.save_settings(refreshed, source=f"reset_{category}")
        return self._current_profile.copy()

    def export_for_debugging(self) -> Dict[str, Any]:
        """Return diagnostic information for telemetry or support tickets."""

        profile_dict = self._current_profile.to_dict()
        return {
            "settings_path": str(self._settings_path),
            "backup_path": str(self._backup_path),
            "has_backup": self._backup_path.exists(),
            "last_saved_at": (
                self._last_saved_at.isoformat() if self._last_saved_at else None
            ),
            "profile": profile_dict,
            "validation": (
                {
                    "is_valid": self._last_validation.is_valid,
                    "errors": list(self._last_validation.errors),
                }
                if self._last_validation
                else None
            ),
            "events": [event.to_dict() for event in self._events],
        }

    @property
    def settings_path(self) -> Path:
        return self._settings_path

    @property
    def backup_path(self) -> Path:
        return self._backup_path

    # ------------------------------------------------------------------
    # Event listener handling
    # ------------------------------------------------------------------
    def add_change_listener(self, listener: SettingsListener) -> str:
        listener_id = str(uuid.uuid4())
        self._listeners[listener_id] = listener
        self._record_event("listener_added", listener_id=listener_id)
        return listener_id

    def remove_change_listener(self, listener_id: str) -> None:
        if listener_id in self._listeners:
            self._listeners.pop(listener_id)
            self._record_event("listener_removed", listener_id=listener_id)

    def clear_listeners(self) -> None:
        self._listeners.clear()
        self._record_event("listeners_cleared")

    def get_event_history(self) -> List[Dict[str, Any]]:
        return [event.to_dict() for event in self._events]

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _rotate_backups(self) -> None:
        if not self._settings_path.exists():
            return

        for index in range(len(self._backup_rotation) - 1, 0, -1):
            src = self._backup_rotation[index - 1]
            dst = self._backup_rotation[index]
            if src.exists():
                try:
                    src.replace(dst)
                except OSError as error:
                    self._record_event(
                        "backup_rotate_failed",
                        source=str(src),
                        destination=str(dst),
                        error=str(error),
                    )

        try:
            shutil.copy2(self._settings_path, self._backup_path)
            self._record_event(
                "backup_rotated",
                source=str(self._settings_path),
                destination=str(self._backup_path),
            )
        except OSError as error:
            self._record_event(
                "backup_copy_failed",
                source=str(self._settings_path),
                destination=str(self._backup_path),
                error=str(error),
            )

    def _attempt_restore_from_backups(
        self, *, reason: str
    ) -> Optional[SettingsProfile]:
        attempted: List[str] = []
        for backup_path in self._backup_rotation:
            if not backup_path.exists():
                continue
            attempted.append(str(backup_path))
            try:
                payload = json.loads(backup_path.read_text(encoding="utf-8"))
                candidate = SettingsProfile.from_dict(payload)
                if candidate.checksum != candidate.compute_checksum():
                    continue
                validation = self.validate_settings(candidate)
                if not validation.is_valid:
                    continue
                shutil.copy2(backup_path, self._settings_path)
                self._current_profile = candidate
                self._last_validation = validation
                self._last_saved_at = candidate.updated_at
                event = self._record_event(
                    "backup_restore_success",
                    reason=reason,
                    source=str(backup_path),
                )
                self._notify_listeners(event)
                return candidate.copy()
            except (OSError, json.JSONDecodeError) as error:
                self._record_event(
                    "backup_restore_read_failed",
                    reason=reason,
                    source=str(backup_path),
                    error=str(error),
                )

        if attempted:
            self._record_event(
                "backup_restore_failed",
                reason=reason,
                attempted=list(attempted),
            )
        return None

    def _fallback_to_defaults(self, *, reason: str) -> SettingsProfile:
        defaults = SettingsProfile.default()
        self._current_profile = defaults.copy()
        self._last_validation = self.validate_settings(self._current_profile)
        self._record_event("defaults_applied", reason=reason)
        self.save_settings(defaults, source=f"defaults_{reason}")
        return self._current_profile.copy()

    def _notify_listeners(self, event: SettingsEvent) -> None:
        listeners_snapshot = list(self._listeners.items())
        for listener_id, listener in listeners_snapshot:
            try:
                listener(event)
            except Exception as error:  # pylint: disable=broad-except
                logger.exception(
                    "Settings listener %s failed during %s: %s",
                    listener_id,
                    event.name,
                    error,
                )

    def _record_event(self, name: str, **details: Any) -> SettingsEvent:
        event = SettingsEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)
        log_method = logger.info
        if name.endswith("failed") or name.endswith("_error"):
            log_method = logger.error
        elif "restore" in name or "missing" in name:
            log_method = logger.warning
        log_method("SettingsManager event %s: %s", name, details)
        return event

"""Settings persistence utilities for beta UX readiness."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "colorblind_mode": self.colorblind_mode,
            "text_scale": self.text_scale,
            "high_contrast_mode": self.high_contrast_mode,
            "motion_reduction": self.motion_reduction,
            "subtitles_enabled": self.subtitles_enabled,
            "subtitle_size": self.subtitle_size,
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
        )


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

    def to_dict(self) -> Dict[str, Any]:
        return {
            "audio": self.audio.to_dict(),
            "video": self.video.to_dict(),
            "accessibility": self.accessibility.to_dict(),
            "controls": self.controls.to_dict(),
            "gameplay": self.gameplay.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SettingsProfile":
        return cls(
            audio=AudioSettings.from_dict(data.get("audio", {})),
            video=VideoSettings.from_dict(data.get("video", {})),
            accessibility=AccessibilitySettings.from_dict(
                data.get("accessibility", {})
            ),
            controls=ControlsSettings.from_dict(data.get("controls", {})),
            gameplay=GameplaySettings.from_dict(data.get("gameplay", {})),
        )

    @classmethod
    def default(cls) -> "SettingsProfile":
        return cls()

    def copy(self) -> "SettingsProfile":
        return SettingsProfile.from_dict(self.to_dict())


class SettingsManager:
    """Manages user settings with validation and persistence."""

    def __init__(self, settings_dir: Optional[Path | str] = None) -> None:
        base_dir = Path(settings_dir) if settings_dir else Path("saves") / "settings"
        base_dir.mkdir(parents=True, exist_ok=True)
        self._settings_path = base_dir / "user_settings.json"
        self._backup_path = base_dir / "user_settings.backup.json"

        self._current_profile: SettingsProfile = SettingsProfile.default()
        self._last_validation: Optional[ValidationResult] = None
        self._last_saved_at: Optional[datetime] = None

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def load_settings(self) -> SettingsProfile:
        """Load settings from disk, falling back to defaults when needed."""

        if not self._settings_path.exists():
            self._current_profile = SettingsProfile.default()
            self._last_validation = self.validate_settings(self._current_profile)
            return self._current_profile.copy()

        try:
            raw_text = self._settings_path.read_text(encoding="utf-8")
            payload = json.loads(raw_text)
            profile = SettingsProfile.from_dict(payload)
            validation = self.validate_settings(profile)
            if validation.is_valid:
                self._current_profile = profile
                self._last_validation = validation
                return profile.copy()

            self._last_validation = validation
            self._current_profile = SettingsProfile.default()
            return self._current_profile.copy()

        except (OSError, json.JSONDecodeError):
            self._current_profile = SettingsProfile.default()
            self._last_validation = ValidationResult(
                is_valid=False,
                errors=["Failed to parse settings file; defaults restored."],
            )
            return self._current_profile.copy()

    def save_settings(self, profile: SettingsProfile) -> bool:
        """Persist the provided profile when it passes validation."""

        validation = self.validate_settings(profile)
        self._last_validation = validation
        if not validation.is_valid:
            return False

        profile_dict = profile.to_dict()
        self._settings_path.parent.mkdir(parents=True, exist_ok=True)

        if self._settings_path.exists():
            shutil.copy2(self._settings_path, self._backup_path)

        serialized = json.dumps(profile_dict, indent=2, sort_keys=True)
        self._settings_path.write_text(serialized, encoding="utf-8")
        self._current_profile = profile.copy()
        self._last_saved_at = datetime.now(tz=timezone.utc)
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
            self._current_profile = defaults
            self.save_settings(self._current_profile)
            return self._current_profile.copy()

        if not hasattr(self._current_profile, category):
            raise ValueError(f"Unknown settings category: {category}")

        refreshed = self._current_profile.copy()
        setattr(refreshed, category, getattr(defaults, category))
        self.save_settings(refreshed)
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
        }

    @property
    def settings_path(self) -> Path:
        return self._settings_path

    @property
    def backup_path(self) -> Path:
        return self._backup_path

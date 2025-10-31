"""Accessibility profile data models and validation helpers."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Dict, Mapping, Optional, cast
from uuid import UUID, uuid4

from kaiju_guardians.telemetry.ux.models import (
    AccessibilityProfileSnapshot,
    ColorblindMode,
    InputModality,
    MotionReductionLevel,
    TextScale,
)

ProfileDict = Dict[str, Any]


class AccessibilityProfileValidationError(ValueError):
    """Raised when accessibility profile payloads fail validation."""


@dataclass(frozen=True)
class AccessibilityProfile:
    """Represents a tester-specific accessibility configuration snapshot."""

    profile_id: UUID
    tester_id: UUID
    colorblind_mode: ColorblindMode
    text_scale: TextScale
    high_contrast_enabled: bool
    motion_reduction_level: MotionReductionLevel
    input_modality: InputModality
    last_updated: datetime

    def to_dict(self) -> ProfileDict:
        """Serialise the profile into a JSON-friendly dictionary."""

        return {
            "profile_id": str(self.profile_id),
            "tester_id": str(self.tester_id),
            "colorblind_mode": self.colorblind_mode.value,
            "text_scale": int(self.text_scale),
            "high_contrast_enabled": self.high_contrast_enabled,
            "motion_reduction_level": self.motion_reduction_level.value,
            "input_modality": self.input_modality.value,
            "last_updated": _datetime_to_iso(self.last_updated),
        }


def profile_to_dict(profile: AccessibilityProfile) -> ProfileDict:
    """Convenience wrapper mirroring :meth:`AccessibilityProfile.to_dict`."""

    return profile.to_dict()


def profile_to_snapshot(profile: AccessibilityProfile) -> AccessibilityProfileSnapshot:
    """Convert an accessibility profile into a telemetry snapshot."""

    return AccessibilityProfileSnapshot(
        profile_id=profile.profile_id,
        tester_id=profile.tester_id,
        colorblind_mode=profile.colorblind_mode,
        text_scale=profile.text_scale,
        high_contrast_enabled=profile.high_contrast_enabled,
        motion_reduction_level=profile.motion_reduction_level,
        input_modality=profile.input_modality,
        last_updated=profile.last_updated,
    )


def profile_from_dict(
    payload: Mapping[str, Any],
    *,
    default_tester_id: Optional[UUID] = None,
    profile_id: Optional[UUID] = None,
) -> AccessibilityProfile:
    """Rehydrate a profile from a dictionary payload."""

    tester_id = _coerce_uuid(payload.get("tester_id") or default_tester_id)
    if tester_id is None:
        raise AccessibilityProfileValidationError("tester_id is required")

    resolved_profile_id = (
        _coerce_uuid(payload.get("profile_id") or profile_id) or uuid4()
    )

    profile = AccessibilityProfile(
        profile_id=resolved_profile_id,
        tester_id=tester_id,
        colorblind_mode=_coerce_colorblind(payload.get("colorblind_mode")),
        text_scale=_coerce_text_scale(payload.get("text_scale")),
        high_contrast_enabled=bool(payload.get("high_contrast_enabled", False)),
        motion_reduction_level=_coerce_motion(payload.get("motion_reduction_level")),
        input_modality=_coerce_input(payload.get("input_modality")),
        last_updated=_coerce_datetime(payload.get("last_updated")),
    )
    validate_profile(profile)
    return profile


def merge_profile_defaults(
    tester_id: UUID,
    overrides: Mapping[str, Any],
    *,
    profile_id: Optional[UUID] = None,
    base: Optional[AccessibilityProfile] = None,
) -> AccessibilityProfile:
    """Merge overrides into defaults or an existing profile snapshot."""

    source = base or default_profile(tester_id)
    resolved = {
        "colorblind_mode": overrides.get("colorblind_mode", source.colorblind_mode),
        "text_scale": overrides.get("text_scale", source.text_scale),
        "high_contrast_enabled": overrides.get(
            "high_contrast_enabled", source.high_contrast_enabled
        ),
        "motion_reduction_level": overrides.get(
            "motion_reduction_level", source.motion_reduction_level
        ),
        "input_modality": overrides.get("input_modality", source.input_modality),
        "last_updated": overrides.get("last_updated", datetime.now(timezone.utc)),
    }

    profile = AccessibilityProfile(
        profile_id=profile_id or source.profile_id or uuid4(),
        tester_id=source.tester_id,
        colorblind_mode=_coerce_colorblind(resolved["colorblind_mode"]),
        text_scale=_coerce_text_scale(resolved["text_scale"]),
        high_contrast_enabled=bool(resolved["high_contrast_enabled"]),
        motion_reduction_level=_coerce_motion(resolved["motion_reduction_level"]),
        input_modality=_coerce_input(resolved["input_modality"]),
        last_updated=_coerce_datetime(resolved["last_updated"]),
    )
    validate_profile(profile)
    return profile


def default_profile(tester_id: UUID) -> AccessibilityProfile:
    """Return a default accessibility profile for the provided tester."""

    profile = AccessibilityProfile(
        profile_id=uuid4(),
        tester_id=tester_id,
        colorblind_mode=ColorblindMode.OFF,
        text_scale=TextScale.SCALE_100,
        high_contrast_enabled=False,
        motion_reduction_level=MotionReductionLevel.OFF,
        input_modality=InputModality.KEYBOARD,
        last_updated=datetime.now(timezone.utc),
    )
    return profile


def update_profile_timestamp(
    profile: AccessibilityProfile,
) -> AccessibilityProfile:
    """Return a copy of the profile with ``last_updated`` set to now."""

    return cast(
        AccessibilityProfile,
        replace(profile, last_updated=datetime.now(timezone.utc)),
    )


def validate_profile(profile: AccessibilityProfile) -> None:
    """Validate profile invariants, raising on violations."""

    if profile.last_updated.tzinfo is None:
        raise AccessibilityProfileValidationError("last_updated must be timezone-aware")

    # Enum validation occurs during construction, but double-check for clarity.
    try:
        ColorblindMode(profile.colorblind_mode.value)
    except ValueError as exc:  # pragma: no cover - defensive double-check
        raise AccessibilityProfileValidationError("Invalid colorblind mode") from exc

    if int(profile.text_scale) not in {100, 125, 150, 200}:
        raise AccessibilityProfileValidationError("Unsupported text scale percentage")

    if profile.motion_reduction_level not in {
        MotionReductionLevel.OFF,
        MotionReductionLevel.REDUCED,
        MotionReductionLevel.MINIMAL,
    }:
        raise AccessibilityProfileValidationError("Unsupported motion reduction level")

    if profile.input_modality not in {
        InputModality.KEYBOARD,
        InputModality.CONTROLLER,
        InputModality.MIXED,
    }:
        raise AccessibilityProfileValidationError("Unsupported input modality")


def _coerce_uuid(value: Any) -> Optional[UUID]:
    if value is None:
        return None
    if isinstance(value, UUID):
        return value
    return UUID(str(value))


def _coerce_colorblind(value: Any) -> ColorblindMode:
    if isinstance(value, ColorblindMode):
        return value
    try:
        return ColorblindMode(str(value))
    except ValueError as exc:
        raise AccessibilityProfileValidationError("Invalid colorblind mode") from exc


def _coerce_text_scale(value: Any) -> TextScale:
    if isinstance(value, TextScale):
        return value
    try:
        return TextScale(int(value))
    except (TypeError, ValueError) as exc:
        raise AccessibilityProfileValidationError("Invalid text scale") from exc


def _coerce_motion(value: Any) -> MotionReductionLevel:
    if isinstance(value, MotionReductionLevel):
        return value
    if value is None:
        return MotionReductionLevel.OFF
    try:
        return MotionReductionLevel(str(value))
    except ValueError as exc:
        raise AccessibilityProfileValidationError(
            "Invalid motion reduction level"
        ) from exc


def _coerce_input(value: Any) -> InputModality:
    if isinstance(value, InputModality):
        return value
    if value is None:
        return InputModality.KEYBOARD
    try:
        return InputModality(str(value))
    except ValueError as exc:
        raise AccessibilityProfileValidationError("Invalid input modality") from exc


def _coerce_datetime(value: Any) -> datetime:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    if isinstance(value, str):
        raw = value.strip()
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    return datetime.now(timezone.utc)


def _datetime_to_iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

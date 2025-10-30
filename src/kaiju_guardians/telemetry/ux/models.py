from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, IntEnum
from typing import Any, Dict, Iterable, Optional
from uuid import UUID


class TelemetryValidationError(ValueError):
    """Raised when telemetry payloads fail validation."""


class ColorblindMode(str, Enum):
    OFF = "off"
    PROTANOPIA = "protanopia"
    DEUTERANOPIA = "deuteranopia"
    TRITANOPIA = "tritanopia"
    MONOCHROME = "monochrome"


class TextScale(IntEnum):
    SCALE_100 = 100
    SCALE_125 = 125
    SCALE_150 = 150
    SCALE_200 = 200


class MotionReductionLevel(str, Enum):
    OFF = "off"
    REDUCED = "reduced"
    MINIMAL = "minimal"


class InputModality(str, Enum):
    KEYBOARD = "keyboard"
    CONTROLLER = "controller"
    MIXED = "mixed"


class ErrorRecoveryType(str, Enum):
    NETWORK = "network"
    SAVE_CORRUPT = "save_corrupt"
    SETTINGS_RESTORE = "settings_restore"
    FEEDBACK_THROTTLE = "feedback_throttle"
    OTHER = "other"


@dataclass
class AccessibilityProfileSnapshot:
    profile_id: UUID
    tester_id: UUID
    colorblind_mode: ColorblindMode = ColorblindMode.OFF
    text_scale: TextScale = TextScale.SCALE_100
    high_contrast_enabled: bool = False
    motion_reduction_level: MotionReductionLevel = MotionReductionLevel.OFF
    input_modality: InputModality = InputModality.KEYBOARD
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return accessibility_profile_to_dict(self)


@dataclass
class ErrorRecoveryEvent:
    error_type: ErrorRecoveryType
    occurred_at: datetime
    recovery_duration_ms: int
    recovered: bool

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_type": self.error_type.value,
            "occurred_at": _datetime_to_iso(self.occurred_at),
            "recovery_duration_ms": self.recovery_duration_ms,
            "recovered": self.recovered,
        }


@dataclass
class SettingsChangeEvent:
    """Records a settings change with before/after state."""
    
    category: str
    attribute: str
    change_type: str  # "value", "reset", "error"
    occurred_at: datetime
    before_value: Any
    after_value: Any
    snapshot_before: Dict[str, Any] = field(default_factory=dict)
    snapshot_after: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "attribute": self.attribute,
            "change_type": self.change_type,
            "occurred_at": _datetime_to_iso(self.occurred_at),
            "before_value": self.before_value,
            "after_value": self.after_value,
            "snapshot_before": self.snapshot_before,
            "snapshot_after": self.snapshot_after,
        }


@dataclass
class UXSessionMetric:
    session_id: UUID
    tester_id: UUID
    accessibility_profile_id: UUID
    start_timestamp: datetime
    system_snapshot: Dict[str, Any] = field(default_factory=dict)
    duration_seconds: int = 0
    tutorial_completion_time_ms: int = 0
    menu_navigation_clicks: int = 0
    error_recovery_events: list[ErrorRecoveryEvent] = field(default_factory=list)
    settings_change_events: list[SettingsChangeEvent] = field(default_factory=list)
    accessibility_profile_snapshot: Optional[Dict[str, Any]] = None
    satisfaction_rating: Optional[int] = None
    export_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return session_metric_to_dict(self)


def _datetime_to_iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_datetime(raw: str) -> datetime:
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    parsed = datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _decode_enum(enum_cls: type[Enum], value: Any, field_name: str) -> Enum:
    try:
        return enum_cls(value)  # type: ignore[call-arg]
    except ValueError as error:
        raise TelemetryValidationError(
            f"Invalid value '{value}' for {field_name}."
        ) from error


def _ensure_non_negative(value: int, field_name: str) -> None:
    if value < 0:
        raise TelemetryValidationError(f"{field_name} must be non-negative.")


def validate_error_recovery_event(event: ErrorRecoveryEvent) -> None:
    _ensure_non_negative(event.recovery_duration_ms, "recovery_duration_ms")


def _validate_satisfaction_rating(value: Optional[int]) -> None:
    if value is None:
        return
    if value < 1 or value > 5:
        raise TelemetryValidationError("satisfaction_rating must be between 1 and 5.")


def validate_session_metric(metric: UXSessionMetric) -> None:
    _ensure_non_negative(metric.duration_seconds, "duration_seconds")
    _ensure_non_negative(
        metric.tutorial_completion_time_ms, "tutorial_completion_time_ms"
    )
    _ensure_non_negative(metric.menu_navigation_clicks, "menu_navigation_clicks")
    tutorial_duration_ceiling = metric.duration_seconds * 1000
    if (
        metric.tutorial_completion_time_ms
        and metric.tutorial_completion_time_ms > tutorial_duration_ceiling
    ):
        raise TelemetryValidationError(
            "tutorial_completion_time_ms exceeds total duration."
        )
    for event in metric.error_recovery_events:
        validate_error_recovery_event(event)
    _validate_satisfaction_rating(metric.satisfaction_rating)


def accessibility_profile_to_dict(
    profile: AccessibilityProfileSnapshot,
) -> Dict[str, Any]:
    return {
        "profile_id": str(profile.profile_id),
        "tester_id": str(profile.tester_id),
        "colorblind_mode": profile.colorblind_mode.value,
        "text_scale": int(profile.text_scale),
        "high_contrast_enabled": profile.high_contrast_enabled,
        "motion_reduction_level": profile.motion_reduction_level.value,
        "input_modality": profile.input_modality.value,
        "last_updated": _datetime_to_iso(profile.last_updated),
    }


def accessibility_profile_from_dict(
    payload: Dict[str, Any],
) -> AccessibilityProfileSnapshot:
    try:
        profile = AccessibilityProfileSnapshot(
            profile_id=UUID(payload["profile_id"]),
            tester_id=UUID(payload["tester_id"]),
            colorblind_mode=_decode_enum(
                ColorblindMode, payload["colorblind_mode"], "colorblind_mode"
            ),
            text_scale=_decode_enum(TextScale, payload["text_scale"], "text_scale"),
            high_contrast_enabled=bool(payload.get("high_contrast_enabled", False)),
            motion_reduction_level=_decode_enum(
                MotionReductionLevel,
                payload["motion_reduction_level"],
                "motion_reduction_level",
            ),
            input_modality=_decode_enum(
                InputModality, payload["input_modality"], "input_modality"
            ),
            last_updated=_parse_datetime(payload["last_updated"]),
        )
    except KeyError as error:
        raise TelemetryValidationError(f"Missing field: {error.args[0]}") from error
    return profile


def session_metric_to_dict(metric: UXSessionMetric) -> Dict[str, Any]:
    validate_session_metric(metric)
    return {
        "session_id": str(metric.session_id),
        "tester_id": str(metric.tester_id),
        "accessibility_profile_id": str(metric.accessibility_profile_id),
        "start_timestamp": _datetime_to_iso(metric.start_timestamp),
        "duration_seconds": metric.duration_seconds,
        "tutorial_completion_time_ms": metric.tutorial_completion_time_ms,
        "menu_navigation_clicks": metric.menu_navigation_clicks,
        "error_recovery_events": [
            event.to_dict() for event in metric.error_recovery_events
        ],
        "settings_change_events": [
            event.to_dict() for event in metric.settings_change_events
        ],
        "accessibility_profile_snapshot": metric.accessibility_profile_snapshot,
        "satisfaction_rating": metric.satisfaction_rating,
        "export_path": metric.export_path,
        "system_snapshot": metric.system_snapshot,
    }


def session_metric_from_dict(payload: Dict[str, Any]) -> UXSessionMetric:
    try:
        metric = UXSessionMetric(
            session_id=UUID(payload["session_id"]),
            tester_id=UUID(payload["tester_id"]),
            accessibility_profile_id=UUID(payload["accessibility_profile_id"]),
            start_timestamp=_parse_datetime(payload["start_timestamp"]),
            system_snapshot=dict(payload.get("system_snapshot", {})),
            duration_seconds=int(payload.get("duration_seconds", 0)),
            tutorial_completion_time_ms=int(
                payload.get("tutorial_completion_time_ms", 0)
            ),
            menu_navigation_clicks=int(payload.get("menu_navigation_clicks", 0)),
            error_recovery_events=[
                ErrorRecoveryEvent(
                    error_type=_decode_enum(
                        ErrorRecoveryType, item["error_type"], "error_type"
                    ),
                    occurred_at=_parse_datetime(item["occurred_at"]),
                    recovery_duration_ms=int(item["recovery_duration_ms"]),
                    recovered=bool(item["recovered"]),
                )
                for item in payload.get("error_recovery_events", [])
            ],
            settings_change_events=[
                SettingsChangeEvent(
                    category=str(item["category"]),
                    attribute=str(item["attribute"]),
                    change_type=str(item["change_type"]),
                    occurred_at=_parse_datetime(item["occurred_at"]),
                    before_value=item["before_value"],
                    after_value=item["after_value"],
                    snapshot_before=dict(item.get("snapshot_before", {})),
                    snapshot_after=dict(item.get("snapshot_after", {})),
                )
                for item in payload.get("settings_change_events", [])
            ],
            accessibility_profile_snapshot=payload.get("accessibility_profile_snapshot"),
            satisfaction_rating=payload.get("satisfaction_rating"),
            export_path=str(payload.get("export_path", "")),
        )
    except KeyError as error:
        raise TelemetryValidationError(f"Missing field: {error.args[0]}") from error
    if metric.satisfaction_rating is not None:
        metric.satisfaction_rating = int(metric.satisfaction_rating)
    validate_session_metric(metric)
    return metric


def apply_error_events(
    metric: UXSessionMetric, events: Iterable[ErrorRecoveryEvent]
) -> None:
    for event in events:
        validate_error_recovery_event(event)
        metric.error_recovery_events.append(event)

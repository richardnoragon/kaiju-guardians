"""UX telemetry data models and services."""

from .collector import UXTelemetryCollector
from .exporter import TelemetryExporter
from .models import (
    AccessibilityProfileSnapshot,
    ColorblindMode,
    ErrorRecoveryEvent,
    ErrorRecoveryType,
    InputModality,
    MotionReductionLevel,
    TelemetryValidationError,
    TextScale,
    UXSessionMetric,
    accessibility_profile_from_dict,
    accessibility_profile_to_dict,
    session_metric_from_dict,
    session_metric_to_dict,
    validate_error_recovery_event,
    validate_session_metric,
)
from .session_tracker import SessionTracker

__all__ = [
    "AccessibilityProfileSnapshot",
    "ColorblindMode",
    "ErrorRecoveryEvent",
    "ErrorRecoveryType",
    "InputModality",
    "MotionReductionLevel",
    "TelemetryValidationError",
    "TextScale",
    "UXSessionMetric",
    "UXTelemetryCollector",
    "SessionTracker",
    "TelemetryExporter",
    "accessibility_profile_from_dict",
    "accessibility_profile_to_dict",
    "session_metric_from_dict",
    "session_metric_to_dict",
    "validate_error_recovery_event",
    "validate_session_metric",
]

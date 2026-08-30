"""UX telemetry data models and services."""

from .batch_upload import (
    TelemetryBatchEvent,
    TelemetryBatchUploader,
    TelemetryBatchUploadError,
    TelemetryBatchUploadResult,
)
from .collector import UXTelemetryCollector
from .error_recovery import (
    ErrorRecoveryDiagnostic,
    TelemetryErrorRecoveryLogger,
)
from .exporter import TelemetryExporter
from .models import (
    AccessibilityProfileSnapshot,
    ColorblindMode,
    ErrorRecoveryEvent,
    ErrorRecoveryType,
    InputModality,
    MenuTransitionEvent,
    MotionReductionLevel,
    SatisfactionPromptEvent,
    SettingsChangeEvent,
    TelemetryValidationError,
    TextScale,
    UXSessionMetric,
    accessibility_profile_from_dict,
    accessibility_profile_to_dict,
    session_metric_from_dict,
    session_metric_to_dict,
    validate_error_recovery_event,
    validate_menu_transition_event,
    validate_satisfaction_prompt_event,
    validate_session_metric,
    validate_settings_change_event,
)
from .session_tracker import SessionTracker

__all__ = [
    "AccessibilityProfileSnapshot",
    "ColorblindMode",
    "ErrorRecoveryDiagnostic",
    "ErrorRecoveryEvent",
    "ErrorRecoveryType",
    "InputModality",
    "MenuTransitionEvent",
    "MotionReductionLevel",
    "SatisfactionPromptEvent",
    "SettingsChangeEvent",
    "TelemetryValidationError",
    "TextScale",
    "UXSessionMetric",
    "UXTelemetryCollector",
    "SessionTracker",
    "TelemetryExporter",
    "TelemetryBatchEvent",
    "TelemetryBatchUploadError",
    "TelemetryBatchUploadResult",
    "TelemetryBatchUploader",
    "TelemetryErrorRecoveryLogger",
    "accessibility_profile_from_dict",
    "accessibility_profile_to_dict",
    "session_metric_from_dict",
    "session_metric_to_dict",
    "validate_error_recovery_event",
    "validate_menu_transition_event",
    "validate_satisfaction_prompt_event",
    "validate_session_metric",
    "validate_settings_change_event",
]

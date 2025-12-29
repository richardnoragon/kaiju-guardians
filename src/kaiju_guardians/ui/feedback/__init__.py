"""
Kaiju Guardians In-Game Feedback System

Provides integrated feedback collection tools for beta testing:
- Bug reporter with screenshot + system info auto-capture
- Quick satisfaction rating (1-5 stars)
- Open-ended feedback form (500 character limit)
- Opt-in telemetry for anonymized UX metrics

GDPR/CCPA compliant with explicit consent required.
"""

from kaiju_guardians.ui.feedback.bug_reporter import (
    BugReportData,
    BugReporter,
    SystemInfoCollector,
)
from kaiju_guardians.ui.feedback.feedback_form import (
    FeedbackForm,
    FeedbackFormConfig,
    FeedbackFormData,
)
from kaiju_guardians.ui.feedback.feedback_menu import (
    FeedbackMenu,
    FeedbackMenuConfig,
    FeedbackMenuState,
)
from kaiju_guardians.ui.feedback.satisfaction_rating import (
    SatisfactionRatingConfig,
    SatisfactionRatingWidget,
)
from kaiju_guardians.ui.feedback.telemetry_manager import (
    TelemetryConfig,
    TelemetryConsent,
    TelemetryEvent,
    TelemetryManager,
)

__all__ = [
    # Menu
    "FeedbackMenu",
    "FeedbackMenuConfig",
    "FeedbackMenuState",
    # Bug Reporter
    "BugReporter",
    "BugReportData",
    "SystemInfoCollector",
    # Satisfaction Rating
    "SatisfactionRatingWidget",
    "SatisfactionRatingConfig",
    # Feedback Form
    "FeedbackForm",
    "FeedbackFormConfig",
    "FeedbackFormData",
    # Telemetry
    "TelemetryManager",
    "TelemetryConfig",
    "TelemetryEvent",
    "TelemetryConsent",
]

__version__ = "1.0.0"

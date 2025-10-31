"""Feedback package for QA workflows."""

from .feedback_service import (
    FeedbackService,
    FeedbackServiceEvent,
    FeedbackSubmissionRecord,
)
from .models import (
    FeedbackCategory,
    FeedbackSeverity,
    FeedbackStatus,
    FeedbackSubmission,
    FeedbackValidationError,
    feedback_submission_from_dict,
    feedback_submission_to_dict,
    validate_feedback_submission,
)
from .screenshot_capture import (
    FeedbackScreenshotCapture,
    ScreenshotCaptureError,
    ScreenshotCaptureEvent,
    ScreenshotCaptureResult,
)
from .sync_client import (
    FeedbackSyncClient,
    FeedbackSyncError,
    FeedbackSyncEvent,
    FeedbackSyncResult,
)

__all__ = [
    "FeedbackCategory",
    "FeedbackSeverity",
    "FeedbackStatus",
    "FeedbackSubmission",
    "FeedbackValidationError",
    "feedback_submission_from_dict",
    "feedback_submission_to_dict",
    "validate_feedback_submission",
    "FeedbackService",
    "FeedbackServiceEvent",
    "FeedbackSubmissionRecord",
    "FeedbackSyncClient",
    "FeedbackSyncEvent",
    "FeedbackSyncError",
    "FeedbackSyncResult",
    "ScreenshotCaptureError",
    "ScreenshotCaptureEvent",
    "ScreenshotCaptureResult",
    "FeedbackScreenshotCapture",
]

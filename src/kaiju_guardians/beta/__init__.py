"""Beta tester enrollment, consent, and portal utilities."""

from .build_manager import (
    BetaBuild,
    BuildChannel,
    BuildManager,
    BuildPlatform,
    BuildStatus,
    ChangelogEntry,
    DownloadProgress,
)
from .consent_pipeline import (
    ConsentAwareFeedbackGateway,
    ConsentAwareTelemetry,
    ConsentRequiredError,
    ConsentSnapshot,
    ConsentStateRegistry,
)
from .enrollment_service import EnrollmentResult, EnrollmentService
from .faq_system import (
    FAQCategory,
    FAQEntry,
    FAQSearchResult,
    FAQSystem,
    TroubleshootingDifficulty,
    TroubleshootingGuide,
    TroubleshootingStep,
)
from .feedback_history import (
    DeveloperResponse,
    FeedbackHistoryManager,
    FeedbackStatus,
    FeedbackSubmission,
    FeedbackType,
    TesterProfile,
)
from .known_issues import (
    IssueCategory,
    IssueSearchResult,
    IssueSeverity,
    IssueStatus,
    KnownIssue,
    KnownIssuesTracker,
)
from .models import (
    AgeBand,
    BetaTesterRecord,
    EnrollmentStatus,
    GuardianVerificationStatus,
    Region,
)
from .portal_client import PortalClient

__all__ = [
    # Enrollment
    "AgeBand",
    "BetaTesterRecord",
    "EnrollmentService",
    "EnrollmentResult",
    "EnrollmentStatus",
    "GuardianVerificationStatus",
    "PortalClient",
    "Region",
    # Consent
    "ConsentAwareFeedbackGateway",
    "ConsentAwareTelemetry",
    "ConsentRequiredError",
    "ConsentSnapshot",
    "ConsentStateRegistry",
    # Known Issues
    "IssueCategory",
    "IssueSearchResult",
    "IssueSeverity",
    "IssueStatus",
    "KnownIssue",
    "KnownIssuesTracker",
    # Feedback History
    "DeveloperResponse",
    "FeedbackHistoryManager",
    "FeedbackStatus",
    "FeedbackSubmission",
    "FeedbackType",
    "TesterProfile",
    # Build Manager
    "BetaBuild",
    "BuildChannel",
    "BuildManager",
    "BuildPlatform",
    "BuildStatus",
    "ChangelogEntry",
    "DownloadProgress",
    # FAQ System
    "FAQCategory",
    "FAQEntry",
    "FAQSearchResult",
    "FAQSystem",
    "TroubleshootingDifficulty",
    "TroubleshootingGuide",
    "TroubleshootingStep",
]

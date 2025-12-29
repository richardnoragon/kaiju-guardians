"""
Feedback History Manager - Track Tester Submissions

Manages feedback submission history for beta testers, allowing
them to view past submissions, track status, and see responses.

Features:
- View submission history
- Track feedback status
- Developer responses
- Priority updates
- Export personal data (GDPR)
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import UUID, uuid4

LOGGER = logging.getLogger(__name__)


class FeedbackStatus(str, Enum):
    """Status of a feedback submission."""

    PENDING = "pending"  # Awaiting review
    UNDER_REVIEW = "under_review"  # Being reviewed by team
    ACKNOWLEDGED = "acknowledged"  # Received and noted
    IN_PROGRESS = "in_progress"  # Being addressed
    RESOLVED = "resolved"  # Issue fixed / suggestion implemented
    DECLINED = "declined"  # Won't implement / not a bug
    DUPLICATE = "duplicate"  # Already reported
    NEEDS_INFO = "needs_info"  # More info needed from tester


class FeedbackType(str, Enum):
    """Type of feedback submission."""

    BUG_REPORT = "bug_report"
    FEATURE_REQUEST = "feature_request"
    SUGGESTION = "suggestion"
    QUESTION = "question"
    PRAISE = "praise"
    PERFORMANCE = "performance"
    ACCESSIBILITY = "accessibility"
    OTHER = "other"


@dataclass(slots=True)
class DeveloperResponse:
    """A response from the development team."""

    response_id: UUID
    responder_name: str  # "Dev Team" or specific name
    message: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_internal: bool = False  # Internal notes not shown to tester

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "response_id": str(self.response_id),
            "responder_name": self.responder_name,
            "message": self.message,
            "created_at": self.created_at.isoformat(),
            "is_internal": self.is_internal,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DeveloperResponse":
        """Create from dictionary."""
        return cls(
            response_id=UUID(data["response_id"]),
            responder_name=data["responder_name"],
            message=data["message"],
            created_at=datetime.fromisoformat(data["created_at"]),
            is_internal=data.get("is_internal", False),
        )


@dataclass(slots=True)
class FeedbackSubmission:
    """A feedback submission record."""

    submission_id: UUID
    tester_id: str  # Anonymized tester ID
    feedback_type: FeedbackType
    title: str
    description: str
    status: FeedbackStatus
    priority: int  # 1 (low) - 5 (critical)
    tags: Set[str]
    game_version: str
    platform: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    responses: List[DeveloperResponse] = field(default_factory=list)
    related_issue_id: Optional[UUID] = None  # Link to known issue
    attachments: List[str] = field(default_factory=list)  # File references
    upvotes: int = 0  # Community support
    is_public: bool = True  # Visible to other testers

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "submission_id": str(self.submission_id),
            "tester_id": self.tester_id,
            "feedback_type": self.feedback_type.value,
            "title": self.title,
            "description": self.description,
            "status": self.status.value,
            "priority": self.priority,
            "tags": list(self.tags),
            "game_version": self.game_version,
            "platform": self.platform,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "responses": [r.to_dict() for r in self.responses],
            "related_issue_id": (
                str(self.related_issue_id) if self.related_issue_id else None
            ),
            "attachments": self.attachments,
            "upvotes": self.upvotes,
            "is_public": self.is_public,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeedbackSubmission":
        """Create from dictionary."""
        return cls(
            submission_id=UUID(data["submission_id"]),
            tester_id=data["tester_id"],
            feedback_type=FeedbackType(data["feedback_type"]),
            title=data["title"],
            description=data["description"],
            status=FeedbackStatus(data["status"]),
            priority=data["priority"],
            tags=set(data.get("tags", [])),
            game_version=data["game_version"],
            platform=data["platform"],
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            responses=[
                DeveloperResponse.from_dict(r) for r in data.get("responses", [])
            ],
            related_issue_id=(
                UUID(data["related_issue_id"]) if data.get("related_issue_id") else None
            ),
            attachments=data.get("attachments", []),
            upvotes=data.get("upvotes", 0),
            is_public=data.get("is_public", True),
        )

    def has_unread_response(self, last_read: datetime) -> bool:
        """Check if there are responses after last_read."""
        return any(
            r.created_at > last_read and not r.is_internal for r in self.responses
        )

    def get_public_responses(self) -> List[DeveloperResponse]:
        """Get only public (non-internal) responses."""
        return [r for r in self.responses if not r.is_internal]


@dataclass(slots=True)
class TesterProfile:
    """Profile for a beta tester."""

    tester_id: str
    display_name: Optional[str]  # Optional display name
    joined_at: datetime
    submission_count: int = 0
    helpful_votes: int = 0  # Received from community
    last_active: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_read_notifications: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    preferences: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "tester_id": self.tester_id,
            "display_name": self.display_name,
            "joined_at": self.joined_at.isoformat(),
            "submission_count": self.submission_count,
            "helpful_votes": self.helpful_votes,
            "last_active": self.last_active.isoformat(),
            "last_read_notifications": self.last_read_notifications.isoformat(),
            "preferences": self.preferences,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TesterProfile":
        """Create from dictionary."""
        return cls(
            tester_id=data["tester_id"],
            display_name=data.get("display_name"),
            joined_at=datetime.fromisoformat(data["joined_at"]),
            submission_count=data.get("submission_count", 0),
            helpful_votes=data.get("helpful_votes", 0),
            last_active=datetime.fromisoformat(
                data.get("last_active", datetime.now(timezone.utc).isoformat())
            ),
            last_read_notifications=datetime.fromisoformat(
                data.get(
                    "last_read_notifications", datetime.now(timezone.utc).isoformat()
                )
            ),
            preferences=data.get("preferences", {}),
        )


class FeedbackHistoryManager:
    """
    Manages feedback submission history for beta testers.

    Features:
    - Submit new feedback
    - Track submission history
    - Update status
    - Add developer responses
    - Search and filter
    - GDPR data export/deletion
    """

    def __init__(
        self,
        storage_path: Optional[Path | str] = None,
        current_version: str = "0.0.0",
    ) -> None:
        self._storage_path = Path(storage_path) if storage_path else None
        self._current_version = current_version
        self._submissions: Dict[UUID, FeedbackSubmission] = {}
        self._profiles: Dict[str, TesterProfile] = {}
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []

        if self._storage_path:
            self._storage_path.mkdir(parents=True, exist_ok=True)
            self._load_from_storage()

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register a callback for events."""
        self._event_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit an event to all callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    # ------------------------------------------------------------------
    # Submission Management
    # ------------------------------------------------------------------

    def submit_feedback(
        self,
        tester_id: str,
        feedback_type: FeedbackType,
        title: str,
        description: str,
        tags: Optional[Set[str]] = None,
        attachments: Optional[List[str]] = None,
        is_public: bool = True,
    ) -> FeedbackSubmission:
        """Submit new feedback."""
        submission = FeedbackSubmission(
            submission_id=uuid4(),
            tester_id=tester_id,
            feedback_type=feedback_type,
            title=title,
            description=description,
            status=FeedbackStatus.PENDING,
            priority=2,  # Default medium
            tags=tags or set(),
            game_version=self._current_version,
            platform=self._detect_platform(),
            attachments=attachments or [],
            is_public=is_public,
        )

        self._submissions[submission.submission_id] = submission
        self._update_tester_profile(tester_id)
        self._save_to_storage()

        self._emit_event(
            "feedback_submitted",
            {
                "submission_id": str(submission.submission_id),
                "tester_id": tester_id,
                "type": feedback_type.value,
            },
        )

        return submission

    def get_submission(self, submission_id: UUID) -> Optional[FeedbackSubmission]:
        """Get a specific submission."""
        return self._submissions.get(submission_id)

    def get_tester_submissions(
        self,
        tester_id: str,
        include_hidden: bool = False,
    ) -> List[FeedbackSubmission]:
        """Get all submissions from a tester."""
        submissions = [
            s for s in self._submissions.values() if s.tester_id == tester_id
        ]

        if not include_hidden:
            submissions = [s for s in submissions if s.is_public]

        return sorted(submissions, key=lambda s: s.created_at, reverse=True)

    def update_submission_status(
        self,
        submission_id: UUID,
        new_status: FeedbackStatus,
        response_message: Optional[str] = None,
    ) -> Optional[FeedbackSubmission]:
        """Update the status of a submission."""
        submission = self._submissions.get(submission_id)
        if not submission:
            return None

        old_status = submission.status
        submission.status = new_status
        submission.updated_at = datetime.now(timezone.utc)

        if response_message:
            response = DeveloperResponse(
                response_id=uuid4(),
                responder_name="Dev Team",
                message=response_message,
            )
            submission.responses.append(response)

        self._save_to_storage()

        self._emit_event(
            "feedback_status_updated",
            {
                "submission_id": str(submission_id),
                "old_status": old_status.value,
                "new_status": new_status.value,
            },
        )

        return submission

    def add_developer_response(
        self,
        submission_id: UUID,
        responder_name: str,
        message: str,
        is_internal: bool = False,
    ) -> Optional[DeveloperResponse]:
        """Add a developer response to a submission."""
        submission = self._submissions.get(submission_id)
        if not submission:
            return None

        response = DeveloperResponse(
            response_id=uuid4(),
            responder_name=responder_name,
            message=message,
            is_internal=is_internal,
        )
        submission.responses.append(response)
        submission.updated_at = datetime.now(timezone.utc)

        self._save_to_storage()

        if not is_internal:
            self._emit_event(
                "feedback_response_added",
                {
                    "submission_id": str(submission_id),
                    "tester_id": submission.tester_id,
                },
            )

        return response

    def upvote_submission(
        self,
        submission_id: UUID,
        voter_id: str,
    ) -> int:
        """Upvote a submission (returns new count)."""
        submission = self._submissions.get(submission_id)
        if not submission or not submission.is_public:
            return 0

        # Prevent self-voting
        if submission.tester_id == voter_id:
            return submission.upvotes

        submission.upvotes += 1
        submission.updated_at = datetime.now(timezone.utc)

        # Update submitter's helpful votes
        profile = self._profiles.get(submission.tester_id)
        if profile:
            profile.helpful_votes += 1

        self._save_to_storage()
        return submission.upvotes

    # ------------------------------------------------------------------
    # Tester Profile
    # ------------------------------------------------------------------

    def get_tester_profile(self, tester_id: str) -> Optional[TesterProfile]:
        """Get a tester's profile."""
        return self._profiles.get(tester_id)

    def update_tester_profile(
        self,
        tester_id: str,
        display_name: Optional[str] = None,
        preferences: Optional[Dict[str, Any]] = None,
    ) -> TesterProfile:
        """Update or create a tester profile."""
        profile = self._profiles.get(tester_id)

        if not profile:
            profile = TesterProfile(
                tester_id=tester_id,
                display_name=display_name,
                joined_at=datetime.now(timezone.utc),
            )
            self._profiles[tester_id] = profile

        if display_name is not None:
            profile.display_name = display_name
        if preferences is not None:
            profile.preferences.update(preferences)

        profile.last_active = datetime.now(timezone.utc)
        self._save_to_storage()

        return profile

    def _update_tester_profile(self, tester_id: str) -> None:
        """Update tester activity on submission."""
        profile = self._profiles.get(tester_id)

        if not profile:
            profile = TesterProfile(
                tester_id=tester_id,
                display_name=None,
                joined_at=datetime.now(timezone.utc),
            )
            self._profiles[tester_id] = profile

        profile.submission_count += 1
        profile.last_active = datetime.now(timezone.utc)

    def mark_notifications_read(self, tester_id: str) -> None:
        """Mark all notifications as read for a tester."""
        profile = self._profiles.get(tester_id)
        if profile:
            profile.last_read_notifications = datetime.now(timezone.utc)
            self._save_to_storage()

    def get_unread_count(self, tester_id: str) -> int:
        """Get count of unread responses for a tester."""
        profile = self._profiles.get(tester_id)
        if not profile:
            return 0

        last_read = profile.last_read_notifications
        count = 0

        for submission in self._submissions.values():
            if submission.tester_id == tester_id:
                if submission.has_unread_response(last_read):
                    count += 1

        return count

    # ------------------------------------------------------------------
    # Search and Filter
    # ------------------------------------------------------------------

    def search_submissions(
        self,
        query: str,
        feedback_type: Optional[FeedbackType] = None,
        status: Optional[FeedbackStatus] = None,
        only_public: bool = True,
        max_results: int = 50,
    ) -> List[FeedbackSubmission]:
        """Search submissions by query."""
        results: List[FeedbackSubmission] = []
        query_lower = query.lower()

        for submission in self._submissions.values():
            if only_public and not submission.is_public:
                continue
            if feedback_type and submission.feedback_type != feedback_type:
                continue
            if status and submission.status != status:
                continue

            if (
                query_lower in submission.title.lower()
                or query_lower in submission.description.lower()
                or any(query_lower in tag.lower() for tag in submission.tags)
            ):
                results.append(submission)

        results.sort(key=lambda s: s.upvotes, reverse=True)
        return results[:max_results]

    def get_popular_submissions(
        self,
        limit: int = 10,
    ) -> List[FeedbackSubmission]:
        """Get most upvoted submissions."""
        public = [s for s in self._submissions.values() if s.is_public]
        public.sort(key=lambda s: s.upvotes, reverse=True)
        return public[:limit]

    def get_recent_submissions(
        self,
        limit: int = 20,
        only_public: bool = True,
    ) -> List[FeedbackSubmission]:
        """Get most recent submissions."""
        submissions = list(self._submissions.values())

        if only_public:
            submissions = [s for s in submissions if s.is_public]

        submissions.sort(key=lambda s: s.created_at, reverse=True)
        return submissions[:limit]

    # ------------------------------------------------------------------
    # GDPR Compliance
    # ------------------------------------------------------------------

    def export_tester_data(self, tester_id: str) -> Dict[str, Any]:
        """Export all data for a tester (GDPR right to access)."""
        profile = self._profiles.get(tester_id)
        submissions = self.get_tester_submissions(tester_id, include_hidden=True)

        return {
            "export_date": datetime.now(timezone.utc).isoformat(),
            "tester_id": tester_id,
            "profile": profile.to_dict() if profile else None,
            "submissions": [s.to_dict() for s in submissions],
            "total_submissions": len(submissions),
        }

    def delete_tester_data(self, tester_id: str) -> int:
        """Delete all data for a tester (GDPR right to erasure)."""
        deleted_count = 0

        # Delete submissions
        to_delete = [
            sid for sid, s in self._submissions.items() if s.tester_id == tester_id
        ]
        for sid in to_delete:
            del self._submissions[sid]
            deleted_count += 1

        # Delete profile
        if tester_id in self._profiles:
            del self._profiles[tester_id]

        self._save_to_storage()

        self._emit_event(
            "tester_data_deleted",
            {
                "tester_id": tester_id,
                "submissions_deleted": deleted_count,
            },
        )

        return deleted_count

    def anonymize_submission(self, submission_id: UUID) -> bool:
        """Anonymize a submission (keep content, remove identity)."""
        submission = self._submissions.get(submission_id)
        if not submission:
            return False

        submission.tester_id = "anonymous"
        submission.attachments = []
        submission.updated_at = datetime.now(timezone.utc)

        self._save_to_storage()
        return True

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get feedback statistics."""
        submissions = list(self._submissions.values())
        profiles = list(self._profiles.values())

        by_type: Dict[str, int] = {}
        by_status: Dict[str, int] = {}

        for s in submissions:
            by_type[s.feedback_type.value] = by_type.get(s.feedback_type.value, 0) + 1
            by_status[s.status.value] = by_status.get(s.status.value, 0) + 1

        return {
            "total_submissions": len(submissions),
            "total_testers": len(profiles),
            "public_submissions": sum(1 for s in submissions if s.is_public),
            "total_upvotes": sum(s.upvotes for s in submissions),
            "by_type": by_type,
            "by_status": by_status,
            "average_responses": sum(len(s.responses) for s in submissions)
            / max(len(submissions), 1),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _detect_platform(self) -> str:
        """Detect current platform."""
        import sys

        return sys.platform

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
            "submissions": [s.to_dict() for s in self._submissions.values()],
            "profiles": [p.to_dict() for p in self._profiles.values()],
        }

        file_path = self._storage_path / "feedback_history.json"
        file_path.write_text(json.dumps(data, indent=2))

    def _load_from_storage(self) -> None:
        """Load data from storage."""
        if not self._storage_path:
            return

        file_path = self._storage_path / "feedback_history.json"
        if not file_path.exists():
            return

        try:
            data = json.loads(file_path.read_text())

            for s_data in data.get("submissions", []):
                submission = FeedbackSubmission.from_dict(s_data)
                self._submissions[submission.submission_id] = submission

            for p_data in data.get("profiles", []):
                profile = TesterProfile.from_dict(p_data)
                self._profiles[profile.tester_id] = profile

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            LOGGER.error("Failed to load feedback history: %s", e)


__all__ = [
    "FeedbackStatus",
    "FeedbackType",
    "DeveloperResponse",
    "FeedbackSubmission",
    "TesterProfile",
    "FeedbackHistoryManager",
]

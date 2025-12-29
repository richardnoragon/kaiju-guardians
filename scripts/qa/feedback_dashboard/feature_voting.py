"""
Feature Voting System - Feature Request Voting

Allows beta testers to vote on feature requests,
helping prioritize development roadmap.

Features:
- Submit feature requests
- Vote (upvote/downvote)
- Comment and discussion
- Status tracking
- Priority calculation
- Export for roadmap planning
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set
from uuid import UUID, uuid4

LOGGER = logging.getLogger(__name__)


class VoteType(str, Enum):
    """Types of votes."""

    UPVOTE = "upvote"
    DOWNVOTE = "downvote"


class FeatureStatus(str, Enum):
    """Status of a feature request."""

    SUBMITTED = "submitted"  # New request
    UNDER_REVIEW = "under_review"  # Being evaluated
    PLANNED = "planned"  # On the roadmap
    IN_PROGRESS = "in_progress"  # Being developed
    COMPLETED = "completed"  # Implemented
    DECLINED = "declined"  # Not implementing
    DUPLICATE = "duplicate"  # Already requested


class FeatureCategory(str, Enum):
    """Categories for feature requests."""

    GAMEPLAY = "gameplay"
    UI_UX = "ui_ux"
    GRAPHICS = "graphics"
    AUDIO = "audio"
    CONTROLS = "controls"
    PERFORMANCE = "performance"
    ACCESSIBILITY = "accessibility"
    MULTIPLAYER = "multiplayer"
    CONTENT = "content"
    MODDING = "modding"
    QUALITY_OF_LIFE = "quality_of_life"
    OTHER = "other"


@dataclass(slots=True)
class Vote:
    """A vote on a feature request."""

    vote_id: UUID
    voter_id: str
    vote_type: VoteType
    voted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "vote_id": str(self.vote_id),
            "voter_id": self.voter_id,
            "vote_type": self.vote_type.value,
            "voted_at": self.voted_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Vote":
        """Create from dictionary."""
        return cls(
            vote_id=UUID(data["vote_id"]),
            voter_id=data["voter_id"],
            vote_type=VoteType(data["vote_type"]),
            voted_at=datetime.fromisoformat(data["voted_at"]),
        )


@dataclass(slots=True)
class FeatureComment:
    """A comment on a feature request."""

    comment_id: UUID
    commenter_id: str
    content: str
    is_developer: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "comment_id": str(self.comment_id),
            "commenter_id": self.commenter_id,
            "content": self.content,
            "is_developer": self.is_developer,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeatureComment":
        """Create from dictionary."""
        return cls(
            comment_id=UUID(data["comment_id"]),
            commenter_id=data["commenter_id"],
            content=data["content"],
            is_developer=data.get("is_developer", False),
            created_at=datetime.fromisoformat(data["created_at"]),
        )


@dataclass(slots=True)
class FeatureRequest:
    """A feature request with voting."""

    feature_id: UUID
    title: str
    description: str
    category: FeatureCategory
    submitter_id: str
    status: FeatureStatus
    tags: Set[str]
    votes: Dict[str, Vote] = field(default_factory=dict)  # voter_id -> Vote
    comments: List[FeatureComment] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    planned_version: Optional[str] = None
    implemented_version: Optional[str] = None
    related_features: List[UUID] = field(default_factory=list)

    @property
    def upvote_count(self) -> int:
        """Get upvote count."""
        return sum(1 for v in self.votes.values() if v.vote_type == VoteType.UPVOTE)

    @property
    def downvote_count(self) -> int:
        """Get downvote count."""
        return sum(1 for v in self.votes.values() if v.vote_type == VoteType.DOWNVOTE)

    @property
    def score(self) -> int:
        """Get net score (upvotes - downvotes)."""
        return self.upvote_count - self.downvote_count

    @property
    def vote_count(self) -> int:
        """Get total vote count."""
        return len(self.votes)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "feature_id": str(self.feature_id),
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "submitter_id": self.submitter_id,
            "status": self.status.value,
            "tags": list(self.tags),
            "votes": {k: v.to_dict() for k, v in self.votes.items()},
            "comments": [c.to_dict() for c in self.comments],
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "planned_version": self.planned_version,
            "implemented_version": self.implemented_version,
            "related_features": [str(f) for f in self.related_features],
            "upvote_count": self.upvote_count,
            "downvote_count": self.downvote_count,
            "score": self.score,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FeatureRequest":
        """Create from dictionary."""
        return cls(
            feature_id=UUID(data["feature_id"]),
            title=data["title"],
            description=data["description"],
            category=FeatureCategory(data["category"]),
            submitter_id=data["submitter_id"],
            status=FeatureStatus(data["status"]),
            tags=set(data.get("tags", [])),
            votes={k: Vote.from_dict(v) for k, v in data.get("votes", {}).items()},
            comments=[FeatureComment.from_dict(c) for c in data.get("comments", [])],
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            planned_version=data.get("planned_version"),
            implemented_version=data.get("implemented_version"),
            related_features=[UUID(f) for f in data.get("related_features", [])],
        )


class FeatureVotingSystem:
    """
    Manages feature request voting and prioritization.

    Features:
    - Submit feature requests
    - Vote on requests
    - Comment and discuss
    - Track status
    - Calculate priority scores
    - Export for roadmap
    """

    def __init__(
        self,
        storage_path: Optional[Path | str] = None,
    ) -> None:
        self._storage_path = Path(storage_path) if storage_path else None
        self._features: Dict[UUID, FeatureRequest] = {}
        self._voter_history: Dict[str, Set[UUID]] = (
            {}
        )  # voter_id -> feature_ids voted on
        self._event_callbacks: List[Callable[[str, Dict[str, Any]], None]] = []

        if self._storage_path:
            self._storage_path.mkdir(parents=True, exist_ok=True)
            self._load_from_storage()

    def register_event_callback(
        self,
        callback: Callable[[str, Dict[str, Any]], None],
    ) -> None:
        """Register event callback."""
        self._event_callbacks.append(callback)

    def _emit_event(self, name: str, details: Dict[str, Any]) -> None:
        """Emit event to callbacks."""
        for callback in self._event_callbacks:
            try:
                callback(name, details)
            except Exception as e:
                LOGGER.warning("Event callback failed: %s", e)

    # ------------------------------------------------------------------
    # Feature Request Management
    # ------------------------------------------------------------------

    def submit_feature(
        self,
        submitter_id: str,
        title: str,
        description: str,
        category: FeatureCategory,
        tags: Optional[Set[str]] = None,
    ) -> FeatureRequest:
        """Submit a new feature request."""
        feature = FeatureRequest(
            feature_id=uuid4(),
            title=title,
            description=description,
            category=category,
            submitter_id=submitter_id,
            status=FeatureStatus.SUBMITTED,
            tags=tags or set(),
        )

        self._features[feature.feature_id] = feature
        self._save_to_storage()

        self._emit_event(
            "feature_submitted",
            {
                "feature_id": str(feature.feature_id),
                "title": title,
                "category": category.value,
            },
        )

        return feature

    def get_feature(self, feature_id: UUID) -> Optional[FeatureRequest]:
        """Get a specific feature request."""
        return self._features.get(feature_id)

    def update_feature_status(
        self,
        feature_id: UUID,
        new_status: FeatureStatus,
        planned_version: Optional[str] = None,
        implemented_version: Optional[str] = None,
    ) -> Optional[FeatureRequest]:
        """Update feature status."""
        feature = self._features.get(feature_id)
        if not feature:
            return None

        old_status = feature.status
        feature.status = new_status
        feature.updated_at = datetime.now(timezone.utc)

        if planned_version:
            feature.planned_version = planned_version
        if implemented_version:
            feature.implemented_version = implemented_version

        self._save_to_storage()

        self._emit_event(
            "feature_status_changed",
            {
                "feature_id": str(feature_id),
                "old_status": old_status.value,
                "new_status": new_status.value,
            },
        )

        return feature

    def delete_feature(self, feature_id: UUID) -> bool:
        """Delete a feature request."""
        if feature_id in self._features:
            del self._features[feature_id]
            self._save_to_storage()
            return True
        return False

    # ------------------------------------------------------------------
    # Voting
    # ------------------------------------------------------------------

    def vote(
        self,
        feature_id: UUID,
        voter_id: str,
        vote_type: VoteType,
    ) -> Optional[int]:
        """
        Vote on a feature request.

        Returns new score or None if failed.
        """
        feature = self._features.get(feature_id)
        if not feature:
            return None

        # Check if already voted
        existing_vote = feature.votes.get(voter_id)

        if existing_vote:
            if existing_vote.vote_type == vote_type:
                # Same vote - remove it (toggle off)
                del feature.votes[voter_id]
            else:
                # Different vote - change it
                existing_vote.vote_type = vote_type
                existing_vote.voted_at = datetime.now(timezone.utc)
        else:
            # New vote
            vote = Vote(
                vote_id=uuid4(),
                voter_id=voter_id,
                vote_type=vote_type,
            )
            feature.votes[voter_id] = vote

            # Track voter history
            if voter_id not in self._voter_history:
                self._voter_history[voter_id] = set()
            self._voter_history[voter_id].add(feature_id)

        feature.updated_at = datetime.now(timezone.utc)
        self._save_to_storage()

        self._emit_event(
            "feature_voted",
            {
                "feature_id": str(feature_id),
                "voter_id": voter_id,
                "vote_type": vote_type.value,
                "new_score": feature.score,
            },
        )

        return feature.score

    def get_voter_votes(self, voter_id: str) -> List[Dict[str, Any]]:
        """Get all votes cast by a voter."""
        votes = []
        for feature in self._features.values():
            if voter_id in feature.votes:
                votes.append(
                    {
                        "feature_id": str(feature.feature_id),
                        "title": feature.title,
                        "vote_type": feature.votes[voter_id].vote_type.value,
                        "voted_at": feature.votes[voter_id].voted_at.isoformat(),
                    }
                )
        return votes

    # ------------------------------------------------------------------
    # Comments
    # ------------------------------------------------------------------

    def add_comment(
        self,
        feature_id: UUID,
        commenter_id: str,
        content: str,
        is_developer: bool = False,
    ) -> Optional[FeatureComment]:
        """Add a comment to a feature request."""
        feature = self._features.get(feature_id)
        if not feature:
            return None

        comment = FeatureComment(
            comment_id=uuid4(),
            commenter_id=commenter_id,
            content=content,
            is_developer=is_developer,
        )
        feature.comments.append(comment)
        feature.updated_at = datetime.now(timezone.utc)

        self._save_to_storage()

        self._emit_event(
            "feature_comment_added",
            {
                "feature_id": str(feature_id),
                "comment_id": str(comment.comment_id),
                "is_developer": is_developer,
            },
        )

        return comment

    def delete_comment(
        self,
        feature_id: UUID,
        comment_id: UUID,
    ) -> bool:
        """Delete a comment."""
        feature = self._features.get(feature_id)
        if not feature:
            return False

        for i, comment in enumerate(feature.comments):
            if comment.comment_id == comment_id:
                feature.comments.pop(i)
                self._save_to_storage()
                return True

        return False

    # ------------------------------------------------------------------
    # Search and Filter
    # ------------------------------------------------------------------

    def search_features(
        self,
        query: str,
        category: Optional[FeatureCategory] = None,
        status: Optional[FeatureStatus] = None,
        min_score: Optional[int] = None,
        max_results: int = 50,
    ) -> List[FeatureRequest]:
        """Search feature requests."""
        results = []
        query_lower = query.lower()

        for feature in self._features.values():
            # Apply filters
            if category and feature.category != category:
                continue
            if status and feature.status != status:
                continue
            if min_score is not None and feature.score < min_score:
                continue

            # Check query match
            if (
                query_lower in feature.title.lower()
                or query_lower in feature.description.lower()
                or any(query_lower in tag.lower() for tag in feature.tags)
            ):
                results.append(feature)

        # Sort by score
        results.sort(key=lambda f: f.score, reverse=True)
        return results[:max_results]

    def get_top_features(
        self,
        limit: int = 10,
        status_filter: Optional[List[FeatureStatus]] = None,
    ) -> List[FeatureRequest]:
        """Get top-voted feature requests."""
        features = list(self._features.values())

        if status_filter:
            features = [f for f in features if f.status in status_filter]

        features.sort(key=lambda f: f.score, reverse=True)
        return features[:limit]

    def get_recent_features(
        self,
        limit: int = 10,
    ) -> List[FeatureRequest]:
        """Get most recent feature requests."""
        features = sorted(
            self._features.values(),
            key=lambda f: f.created_at,
            reverse=True,
        )
        return features[:limit]

    def get_trending_features(
        self,
        days: int = 7,
        limit: int = 10,
    ) -> List[FeatureRequest]:
        """Get features with most votes in recent period."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

        # Count recent votes per feature
        feature_recent_votes: Dict[UUID, int] = {}

        for feature in self._features.values():
            recent_votes = sum(
                1
                for v in feature.votes.values()
                if v.voted_at >= cutoff and v.vote_type == VoteType.UPVOTE
            )
            if recent_votes > 0:
                feature_recent_votes[feature.feature_id] = recent_votes

        # Sort by recent votes
        sorted_ids = sorted(
            feature_recent_votes.keys(),
            key=lambda fid: feature_recent_votes[fid],
            reverse=True,
        )

        return [self._features[fid] for fid in sorted_ids[:limit]]

    def get_by_category(
        self,
        category: FeatureCategory,
    ) -> List[FeatureRequest]:
        """Get features in a category."""
        features = [f for f in self._features.values() if f.category == category]
        features.sort(key=lambda f: f.score, reverse=True)
        return features

    def get_by_status(
        self,
        status: FeatureStatus,
    ) -> List[FeatureRequest]:
        """Get features with a specific status."""
        features = [f for f in self._features.values() if f.status == status]
        features.sort(key=lambda f: f.score, reverse=True)
        return features

    # ------------------------------------------------------------------
    # Priority Calculation
    # ------------------------------------------------------------------

    def calculate_priority_score(
        self,
        feature: FeatureRequest,
    ) -> float:
        """
        Calculate a priority score for roadmap planning.

        Factors:
        - Vote score (upvotes - downvotes)
        - Vote count (engagement)
        - Recency (newer requests weighted slightly higher)
        - Comment count (discussion level)
        """
        # Base score from votes
        vote_score = feature.score * 10

        # Engagement bonus
        engagement_bonus = min(feature.vote_count, 50) * 0.5

        # Recency bonus (decay over 30 days)
        age_days = (datetime.now(timezone.utc) - feature.created_at).days
        recency_bonus = max(0, (30 - age_days) / 30) * 10

        # Discussion bonus
        discussion_bonus = min(len(feature.comments), 20) * 0.5

        return vote_score + engagement_bonus + recency_bonus + discussion_bonus

    def get_priority_ranking(
        self,
        status_filter: Optional[List[FeatureStatus]] = None,
        limit: int = 20,
    ) -> List[Dict[str, Any]]:
        """Get prioritized feature ranking."""
        status_filter = status_filter or [
            FeatureStatus.SUBMITTED,
            FeatureStatus.UNDER_REVIEW,
        ]

        features = [f for f in self._features.values() if f.status in status_filter]

        rankings = []
        for feature in features:
            priority = self.calculate_priority_score(feature)
            rankings.append(
                {
                    "feature_id": str(feature.feature_id),
                    "title": feature.title,
                    "category": feature.category.value,
                    "score": feature.score,
                    "vote_count": feature.vote_count,
                    "comment_count": len(feature.comments),
                    "priority_score": round(priority, 1),
                }
            )

        rankings.sort(key=lambda r: r["priority_score"], reverse=True)
        return rankings[:limit]

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get voting system statistics."""
        features = list(self._features.values())

        by_status: Dict[str, int] = {}
        by_category: Dict[str, int] = {}
        total_votes = 0
        total_comments = 0

        for feature in features:
            by_status[feature.status.value] = by_status.get(feature.status.value, 0) + 1
            by_category[feature.category.value] = (
                by_category.get(feature.category.value, 0) + 1
            )
            total_votes += feature.vote_count
            total_comments += len(feature.comments)

        return {
            "total_features": len(features),
            "total_votes": total_votes,
            "total_comments": total_comments,
            "unique_voters": len(self._voter_history),
            "by_status": by_status,
            "by_category": by_category,
            "average_score": sum(f.score for f in features) / max(len(features), 1),
            "average_votes_per_feature": total_votes / max(len(features), 1),
        }

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def export_roadmap(
        self,
        status_filter: Optional[List[FeatureStatus]] = None,
    ) -> Dict[str, Any]:
        """Export data for roadmap planning."""
        status_filter = status_filter or [
            FeatureStatus.SUBMITTED,
            FeatureStatus.UNDER_REVIEW,
            FeatureStatus.PLANNED,
            FeatureStatus.IN_PROGRESS,
        ]

        features = [f for f in self._features.values() if f.status in status_filter]

        # Group by category
        by_category: Dict[str, List[Dict[str, Any]]] = {}
        for feature in features:
            cat = feature.category.value
            if cat not in by_category:
                by_category[cat] = []

            by_category[cat].append(
                {
                    "title": feature.title,
                    "description": feature.description[:200],
                    "status": feature.status.value,
                    "score": feature.score,
                    "vote_count": feature.vote_count,
                    "priority": round(self.calculate_priority_score(feature), 1),
                    "planned_version": feature.planned_version,
                }
            )

        # Sort each category by priority
        for cat in by_category:
            by_category[cat].sort(key=lambda f: f["priority"], reverse=True)

        return {
            "export_date": datetime.now(timezone.utc).isoformat(),
            "total_features": len(features),
            "by_category": by_category,
            "top_10_priority": self.get_priority_ranking(limit=10),
        }

    # ------------------------------------------------------------------
    # Storage
    # ------------------------------------------------------------------

    def _save_to_storage(self) -> None:
        """Save to storage."""
        if not self._storage_path:
            return

        data = {
            "version": "1.0",
            "saved_at": datetime.now(timezone.utc).isoformat(),
            "features": [f.to_dict() for f in self._features.values()],
        }

        file_path = self._storage_path / "feature_voting.json"
        file_path.write_text(json.dumps(data, indent=2))

    def _load_from_storage(self) -> None:
        """Load from storage."""
        if not self._storage_path:
            return

        file_path = self._storage_path / "feature_voting.json"
        if not file_path.exists():
            return

        try:
            data = json.loads(file_path.read_text())

            for f_data in data.get("features", []):
                feature = FeatureRequest.from_dict(f_data)
                self._features[feature.feature_id] = feature

                # Rebuild voter history
                for voter_id in feature.votes:
                    if voter_id not in self._voter_history:
                        self._voter_history[voter_id] = set()
                    self._voter_history[voter_id].add(feature.feature_id)

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            LOGGER.error("Failed to load feature voting: %s", e)


__all__ = [
    "VoteType",
    "FeatureStatus",
    "FeatureCategory",
    "Vote",
    "FeatureComment",
    "FeatureRequest",
    "FeatureVotingSystem",
]

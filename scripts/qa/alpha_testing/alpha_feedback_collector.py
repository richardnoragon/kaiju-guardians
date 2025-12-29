#!/usr/bin/env python3
"""Alpha Feedback Collector.

Collects and manages feedback from alpha testers including:
- In-game surveys
- Discord channel feedback
- Structured questionnaires
- Bug reports
- Feature requests
- Open-ended comments

Features:
- Multi-channel feedback aggregation
- Sentiment analysis
- Categorization and tagging
- Priority scoring
- Duplicate detection
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import UUID, uuid4

logger = logging.getLogger(__name__)


class FeedbackCategory(Enum):
    """Categories for feedback classification."""

    BUG = ("bug", "Bug Report", "Technical issues and bugs")
    USABILITY = ("usability", "Usability Issue", "Difficulty using features")
    FEATURE_REQUEST = ("feature", "Feature Request", "New feature suggestions")
    PRAISE = ("praise", "Positive Feedback", "What's working well")
    CONFUSION = ("confusion", "Confusion/Unclear", "Unclear UI or instructions")
    PERFORMANCE = ("performance", "Performance Issue", "FPS, lag, loading times")
    ACCESSIBILITY = ("accessibility", "Accessibility", "Accessibility-related feedback")
    BALANCE = ("balance", "Game Balance", "Difficulty, rewards, progression")
    CONTENT = ("content", "Content Feedback", "Story, dialogue, art feedback")
    OTHER = ("other", "Other", "Miscellaneous feedback")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]


class FeedbackSentiment(Enum):
    """Sentiment classification for feedback."""

    VERY_POSITIVE = ("very_positive", 2, "😄")
    POSITIVE = ("positive", 1, "🙂")
    NEUTRAL = ("neutral", 0, "😐")
    NEGATIVE = ("negative", -1, "😕")
    VERY_NEGATIVE = ("very_negative", -2, "😞")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def score(self) -> int:
        return self.value[1]

    @property
    def emoji(self) -> str:
        return self.value[2]


class FeedbackSource(Enum):
    """Source channels for feedback."""

    IN_GAME = ("in_game", "In-Game Reporter")
    DISCORD = ("discord", "Discord Channel")
    SURVEY = ("survey", "Post-Session Survey")
    INTERVIEW = ("interview", "Structured Interview")
    EMAIL = ("email", "Email Submission")
    PORTAL = ("portal", "Beta Portal")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def label(self) -> str:
        return self.value[1]


class FeedbackPriority(Enum):
    """Priority levels for feedback items."""

    CRITICAL = ("P0", 4, "Critical - Blocks testing")
    HIGH = ("P1", 3, "High - Major impact")
    MEDIUM = ("P2", 2, "Medium - Noticeable impact")
    LOW = ("P3", 1, "Low - Minor impact")
    ENHANCEMENT = ("P4", 0, "Enhancement - Nice to have")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def weight(self) -> int:
        return self.value[1]

    @property
    def description(self) -> str:
        return self.value[2]


@dataclass
class FeedbackEntry:
    """Individual feedback entry from an alpha tester."""

    feedback_id: UUID = field(default_factory=uuid4)

    # Source
    participant_id: UUID = field(default_factory=uuid4)
    source: FeedbackSource = FeedbackSource.IN_GAME
    session_id: Optional[UUID] = None

    # Timing
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    game_context: str = ""  # Where in game (menu, level, etc.)

    # Content
    title: str = ""
    description: str = ""

    # Classification
    category: FeedbackCategory = FeedbackCategory.OTHER
    sentiment: FeedbackSentiment = FeedbackSentiment.NEUTRAL
    priority: FeedbackPriority = FeedbackPriority.MEDIUM

    # Tags
    tags: Set[str] = field(default_factory=set)
    focus_area: str = ""  # Related focus area code

    # Attachments
    screenshot_path: str = ""
    video_path: str = ""
    system_info: Dict[str, Any] = field(default_factory=dict)

    # Status
    is_duplicate: bool = False
    duplicate_of: Optional[UUID] = None
    is_resolved: bool = False
    resolution_notes: str = ""
    resolved_at: Optional[datetime] = None

    # Votes (for feature requests)
    upvotes: int = 0

    # Content hash for duplicate detection
    _content_hash: str = ""

    def __post_init__(self) -> None:
        # Generate content hash for duplicate detection
        content = f"{self.title.lower().strip()}{self.description.lower().strip()}"
        self._content_hash = hashlib.md5(content.encode()).hexdigest()[:16]

    def mark_duplicate(self, original_id: UUID) -> None:
        """Mark this entry as a duplicate."""
        self.is_duplicate = True
        self.duplicate_of = original_id

    def resolve(self, notes: str = "") -> None:
        """Mark feedback as resolved."""
        self.is_resolved = True
        self.resolution_notes = notes
        self.resolved_at = datetime.now(timezone.utc)

    def add_tag(self, tag: str) -> None:
        """Add a tag to the feedback."""
        self.tags.add(tag.lower().strip())

    def to_dict(self) -> Dict[str, Any]:
        return {
            "feedback_id": str(self.feedback_id),
            "participant_id": str(self.participant_id),
            "source": self.source.code,
            "session_id": str(self.session_id) if self.session_id else None,
            "submitted_at": self.submitted_at.isoformat(),
            "game_context": self.game_context,
            "title": self.title,
            "description": self.description,
            "category": self.category.code,
            "category_label": self.category.label,
            "sentiment": self.sentiment.code,
            "sentiment_score": self.sentiment.score,
            "priority": self.priority.code,
            "priority_weight": self.priority.weight,
            "tags": list(self.tags),
            "focus_area": self.focus_area,
            "screenshot_path": self.screenshot_path,
            "video_path": self.video_path,
            "system_info": self.system_info,
            "is_duplicate": self.is_duplicate,
            "duplicate_of": str(self.duplicate_of) if self.duplicate_of else None,
            "is_resolved": self.is_resolved,
            "resolution_notes": self.resolution_notes,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "upvotes": self.upvotes,
            "content_hash": self._content_hash,
        }


class AlphaFeedbackCollector:
    """Collector and manager for alpha test feedback."""

    # Sentiment keywords for basic analysis
    POSITIVE_KEYWORDS = {
        "love",
        "great",
        "amazing",
        "awesome",
        "excellent",
        "perfect",
        "intuitive",
        "smooth",
        "fun",
        "enjoy",
        "beautiful",
        "clear",
        "helpful",
        "easy",
        "responsive",
        "polished",
        "impressed",
    }

    NEGATIVE_KEYWORDS = {
        "bug",
        "broken",
        "confusing",
        "frustrating",
        "annoying",
        "slow",
        "unclear",
        "difficult",
        "hard",
        "laggy",
        "crash",
        "stuck",
        "impossible",
        "terrible",
        "awful",
        "hate",
        "wrong",
        "bad",
    }

    def __init__(
        self,
        data_dir: Optional[Path] = None,
    ):
        self.data_dir = data_dir or Path("reports/ux/alpha_testing/feedback")
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self._feedback: Dict[UUID, FeedbackEntry] = {}
        self._hash_index: Dict[str, UUID] = {}  # For duplicate detection

        self._load_feedback()

    def _load_feedback(self) -> None:
        """Load feedback from storage."""
        feedback_file = self.data_dir / "feedback.json"
        if feedback_file.exists():
            try:
                data = json.loads(feedback_file.read_text(encoding="utf-8"))
                for f_data in data.get("feedback", []):
                    entry = self._dict_to_entry(f_data)
                    self._feedback[entry.feedback_id] = entry
                    self._hash_index[entry._content_hash] = entry.feedback_id
                logger.info(f"Loaded {len(self._feedback)} feedback entries")
            except Exception as e:
                logger.error(f"Error loading feedback: {e}")

    def _dict_to_entry(self, data: Dict[str, Any]) -> FeedbackEntry:
        """Convert dictionary to FeedbackEntry."""
        entry = FeedbackEntry(
            feedback_id=UUID(data.get("feedback_id", str(uuid4()))),
            participant_id=UUID(data.get("participant_id", str(uuid4()))),
            title=data.get("title", ""),
            description=data.get("description", ""),
            game_context=data.get("game_context", ""),
            focus_area=data.get("focus_area", ""),
            screenshot_path=data.get("screenshot_path", ""),
            video_path=data.get("video_path", ""),
            system_info=data.get("system_info", {}),
            is_duplicate=data.get("is_duplicate", False),
            is_resolved=data.get("is_resolved", False),
            resolution_notes=data.get("resolution_notes", ""),
            upvotes=data.get("upvotes", 0),
        )

        # Parse enums
        for source in FeedbackSource:
            if source.code == data.get("source"):
                entry.source = source
                break

        for cat in FeedbackCategory:
            if cat.code == data.get("category"):
                entry.category = cat
                break

        for sent in FeedbackSentiment:
            if sent.code == data.get("sentiment"):
                entry.sentiment = sent
                break

        for pri in FeedbackPriority:
            if pri.code == data.get("priority"):
                entry.priority = pri
                break

        entry.tags = set(data.get("tags", []))

        if data.get("session_id"):
            entry.session_id = UUID(data["session_id"])
        if data.get("duplicate_of"):
            entry.duplicate_of = UUID(data["duplicate_of"])

        return entry

    def _save_feedback(self) -> None:
        """Save feedback to storage."""
        feedback_file = self.data_dir / "feedback.json"
        data = {
            "version": "1.0",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "feedback": [f.to_dict() for f in self._feedback.values()],
        }
        feedback_file.write_text(
            json.dumps(data, indent=2, default=str),
            encoding="utf-8",
        )

    def submit_feedback(
        self,
        participant_id: UUID,
        title: str,
        description: str,
        source: FeedbackSource = FeedbackSource.IN_GAME,
        session_id: Optional[UUID] = None,
        game_context: str = "",
        category: Optional[FeedbackCategory] = None,
        priority: Optional[FeedbackPriority] = None,
        tags: Optional[List[str]] = None,
        focus_area: str = "",
        screenshot_path: str = "",
        system_info: Optional[Dict[str, Any]] = None,
    ) -> Tuple[FeedbackEntry, bool]:
        """
        Submit feedback and return (entry, is_new).

        Returns:
            Tuple of (FeedbackEntry, is_new) where is_new is False if duplicate
        """
        # Auto-classify if not provided
        if category is None:
            category = self._auto_classify_category(title, description)

        if priority is None:
            priority = self._auto_classify_priority(category, title, description)

        entry = FeedbackEntry(
            participant_id=participant_id,
            source=source,
            session_id=session_id,
            game_context=game_context,
            title=title,
            description=description,
            category=category,
            priority=priority,
            focus_area=focus_area,
            screenshot_path=screenshot_path,
            system_info=system_info or {},
        )

        # Auto-detect sentiment
        entry.sentiment = self._analyze_sentiment(title + " " + description)

        # Add tags
        if tags:
            for tag in tags:
                entry.add_tag(tag)

        # Auto-tag based on content
        auto_tags = self._extract_tags(title + " " + description)
        for tag in auto_tags:
            entry.add_tag(tag)

        # Check for duplicates
        is_new = True
        if entry._content_hash in self._hash_index:
            original_id = self._hash_index[entry._content_hash]
            entry.mark_duplicate(original_id)

            # Increment upvotes on original
            original = self._feedback.get(original_id)
            if original:
                original.upvotes += 1

            is_new = False
            logger.info(f"Duplicate feedback detected, linked to {original_id}")
        else:
            self._hash_index[entry._content_hash] = entry.feedback_id

        self._feedback[entry.feedback_id] = entry
        self._save_feedback()

        return entry, is_new

    def _auto_classify_category(self, title: str, description: str) -> FeedbackCategory:
        """Auto-classify feedback category based on content."""
        text = (title + " " + description).lower()

        # Bug indicators
        if any(
            word in text
            for word in ["bug", "crash", "error", "broken", "doesn't work", "glitch"]
        ):
            return FeedbackCategory.BUG

        # Performance indicators
        if any(
            word in text
            for word in ["slow", "lag", "fps", "loading", "freeze", "stutter"]
        ):
            return FeedbackCategory.PERFORMANCE

        # Accessibility indicators
        if any(
            word in text
            for word in [
                "colorblind",
                "contrast",
                "text size",
                "controller",
                "accessibility",
            ]
        ):
            return FeedbackCategory.ACCESSIBILITY

        # Feature request indicators
        if any(
            word in text
            for word in [
                "should",
                "would be nice",
                "suggestion",
                "add",
                "feature",
                "wish",
            ]
        ):
            return FeedbackCategory.FEATURE_REQUEST

        # Confusion indicators
        if any(
            word in text
            for word in [
                "confusing",
                "unclear",
                "don't understand",
                "what does",
                "how do",
            ]
        ):
            return FeedbackCategory.CONFUSION

        # Praise indicators
        if any(
            word in text for word in ["love", "great", "amazing", "awesome", "perfect"]
        ):
            return FeedbackCategory.PRAISE

        # Balance indicators
        if any(
            word in text
            for word in [
                "too hard",
                "too easy",
                "unfair",
                "overpowered",
                "underpowered",
            ]
        ):
            return FeedbackCategory.BALANCE

        return FeedbackCategory.USABILITY

    def _auto_classify_priority(
        self,
        category: FeedbackCategory,
        title: str,
        description: str,
    ) -> FeedbackPriority:
        """Auto-classify priority based on category and content."""
        text = (title + " " + description).lower()

        # Critical indicators
        if any(
            word in text
            for word in ["crash", "data loss", "can't play", "unplayable", "blocks"]
        ):
            return FeedbackPriority.CRITICAL

        # High priority by category
        if category == FeedbackCategory.BUG:
            return FeedbackPriority.HIGH

        if category == FeedbackCategory.PERFORMANCE:
            if any(word in text for word in ["unplayable", "constant", "always"]):
                return FeedbackPriority.HIGH
            return FeedbackPriority.MEDIUM

        if category == FeedbackCategory.ACCESSIBILITY:
            return FeedbackPriority.HIGH  # Accessibility is always important

        if category == FeedbackCategory.CONFUSION:
            return FeedbackPriority.MEDIUM

        if category == FeedbackCategory.FEATURE_REQUEST:
            return FeedbackPriority.ENHANCEMENT

        if category == FeedbackCategory.PRAISE:
            return FeedbackPriority.LOW

        return FeedbackPriority.MEDIUM

    def _analyze_sentiment(self, text: str) -> FeedbackSentiment:
        """Analyze sentiment of feedback text."""
        text_lower = text.lower()
        words = set(re.findall(r"\b\w+\b", text_lower))

        positive_count = len(words & self.POSITIVE_KEYWORDS)
        negative_count = len(words & self.NEGATIVE_KEYWORDS)

        score = positive_count - negative_count

        if score >= 3:
            return FeedbackSentiment.VERY_POSITIVE
        elif score >= 1:
            return FeedbackSentiment.POSITIVE
        elif score <= -3:
            return FeedbackSentiment.VERY_NEGATIVE
        elif score <= -1:
            return FeedbackSentiment.NEGATIVE
        else:
            return FeedbackSentiment.NEUTRAL

    def _extract_tags(self, text: str) -> List[str]:
        """Extract auto-tags from text."""
        tags = []
        text_lower = text.lower()

        # UI elements
        if any(word in text_lower for word in ["menu", "button", "screen"]):
            tags.append("ui")

        # Tutorial
        if any(word in text_lower for word in ["tutorial", "learn", "instruction"]):
            tags.append("tutorial")

        # Controls
        if any(word in text_lower for word in ["control", "input", "key", "button"]):
            tags.append("controls")

        # Combat
        if any(word in text_lower for word in ["combat", "fight", "attack", "damage"]):
            tags.append("combat")

        # Audio
        if any(word in text_lower for word in ["sound", "audio", "music", "volume"]):
            tags.append("audio")

        # Visual
        if any(
            word in text_lower for word in ["visual", "graphic", "animation", "effect"]
        ):
            tags.append("visual")

        return tags

    def get_feedback(self, feedback_id: UUID) -> Optional[FeedbackEntry]:
        """Get feedback by ID."""
        return self._feedback.get(feedback_id)

    def get_all_feedback(self, include_duplicates: bool = False) -> List[FeedbackEntry]:
        """Get all feedback entries."""
        if include_duplicates:
            return list(self._feedback.values())
        return [f for f in self._feedback.values() if not f.is_duplicate]

    def get_feedback_by_participant(self, participant_id: UUID) -> List[FeedbackEntry]:
        """Get all feedback from a participant."""
        return [
            f for f in self._feedback.values() if f.participant_id == participant_id
        ]

    def get_feedback_by_category(
        self, category: FeedbackCategory
    ) -> List[FeedbackEntry]:
        """Get feedback by category."""
        return [
            f
            for f in self._feedback.values()
            if f.category == category and not f.is_duplicate
        ]

    def get_feedback_by_priority(
        self, priority: FeedbackPriority
    ) -> List[FeedbackEntry]:
        """Get feedback by priority."""
        return [
            f
            for f in self._feedback.values()
            if f.priority == priority and not f.is_duplicate
        ]

    def get_unresolved_feedback(self) -> List[FeedbackEntry]:
        """Get all unresolved feedback."""
        return [
            f
            for f in self._feedback.values()
            if not f.is_resolved and not f.is_duplicate
        ]

    def get_high_priority_feedback(self) -> List[FeedbackEntry]:
        """Get critical and high priority unresolved feedback."""
        return [
            f
            for f in self._feedback.values()
            if f.priority in [FeedbackPriority.CRITICAL, FeedbackPriority.HIGH]
            and not f.is_resolved
            and not f.is_duplicate
        ]

    def resolve_feedback(self, feedback_id: UUID, notes: str = "") -> bool:
        """Resolve a feedback entry."""
        entry = self._feedback.get(feedback_id)
        if not entry:
            return False

        entry.resolve(notes)
        self._save_feedback()
        return True

    def upvote_feedback(self, feedback_id: UUID) -> bool:
        """Upvote a feedback entry."""
        entry = self._feedback.get(feedback_id)
        if not entry:
            return False

        entry.upvotes += 1
        self._save_feedback()
        return True

    def get_summary(self) -> Dict[str, Any]:
        """Get feedback summary statistics."""
        all_feedback = self.get_all_feedback(include_duplicates=False)

        # Category distribution
        by_category: Dict[str, int] = {}
        for cat in FeedbackCategory:
            by_category[cat.label] = len([f for f in all_feedback if f.category == cat])

        # Priority distribution
        by_priority: Dict[str, int] = {}
        for pri in FeedbackPriority:
            by_priority[pri.code] = len([f for f in all_feedback if f.priority == pri])

        # Sentiment distribution
        by_sentiment: Dict[str, int] = {}
        for sent in FeedbackSentiment:
            by_sentiment[sent.code] = len(
                [f for f in all_feedback if f.sentiment == sent]
            )

        # Source distribution
        by_source: Dict[str, int] = {}
        for src in FeedbackSource:
            by_source[src.label] = len([f for f in all_feedback if f.source == src])

        # Calculate sentiment score
        total_sentiment = sum(f.sentiment.score for f in all_feedback)
        avg_sentiment = total_sentiment / len(all_feedback) if all_feedback else 0

        # Top voted items
        top_voted = sorted(all_feedback, key=lambda f: f.upvotes, reverse=True)[:10]

        # Resolution rate
        resolved_count = len([f for f in all_feedback if f.is_resolved])
        resolution_rate = (
            (resolved_count / len(all_feedback) * 100) if all_feedback else 0
        )

        return {
            "total_feedback": len(all_feedback),
            "total_with_duplicates": len(self._feedback),
            "duplicates_merged": len(self._feedback) - len(all_feedback),
            "by_category": by_category,
            "by_priority": by_priority,
            "by_sentiment": by_sentiment,
            "by_source": by_source,
            "average_sentiment": avg_sentiment,
            "sentiment_label": self._sentiment_label(avg_sentiment),
            "resolution_rate": resolution_rate,
            "unresolved_count": len(all_feedback) - resolved_count,
            "critical_unresolved": len(
                [
                    f
                    for f in all_feedback
                    if f.priority == FeedbackPriority.CRITICAL and not f.is_resolved
                ]
            ),
            "top_voted": [
                {"title": f.title, "upvotes": f.upvotes} for f in top_voted[:5]
            ],
        }

    def _sentiment_label(self, score: float) -> str:
        """Get sentiment label from score."""
        if score >= 1.5:
            return "Very Positive"
        elif score >= 0.5:
            return "Positive"
        elif score <= -1.5:
            return "Very Negative"
        elif score <= -0.5:
            return "Negative"
        else:
            return "Neutral"

    def export_for_triage(self, output_path: Optional[Path] = None) -> str:
        """Export feedback in markdown format for triage meetings."""
        unresolved = self.get_unresolved_feedback()

        # Sort by priority
        unresolved.sort(key=lambda f: f.priority.weight, reverse=True)

        lines = [
            "# Alpha Feedback Triage Report",
            "",
            f"**Generated**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            f"**Total Unresolved**: {len(unresolved)}",
            "",
        ]

        # Group by priority
        for priority in FeedbackPriority:
            items = [f for f in unresolved if f.priority == priority]
            if not items:
                continue

            lines.extend(
                [
                    f"## {priority.code} - {priority.description}",
                    "",
                ]
            )

            for item in items:
                emoji = item.sentiment.emoji
                lines.extend(
                    [
                        f"### {emoji} {item.title}",
                        f"- **Category**: {item.category.label}",
                        f"- **Votes**: {item.upvotes}",
                        f"- **Context**: {item.game_context or 'N/A'}",
                        f"- **Description**: {item.description[:200]}{'...' if len(item.description) > 200 else ''}",
                        f"- **Tags**: {', '.join(item.tags) if item.tags else 'None'}",
                        "",
                    ]
                )

        markdown = "\n".join(lines)

        if output_path:
            output_path.write_text(markdown, encoding="utf-8")

        return markdown

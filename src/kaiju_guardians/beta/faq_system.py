"""
FAQ System - Troubleshooting Guides

Provides FAQ and troubleshooting guides for beta testers.
Helps reduce support burden by providing self-service resources.

Features:
- Categorized FAQ entries
- Step-by-step troubleshooting guides
- Search functionality
- Helpfulness voting
- Dynamic content based on version/platform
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


class FAQCategory(str, Enum):
    """Categories for FAQ entries."""

    GETTING_STARTED = "getting_started"
    INSTALLATION = "installation"
    GAMEPLAY = "gameplay"
    CONTROLS = "controls"
    GRAPHICS = "graphics"
    AUDIO = "audio"
    PERFORMANCE = "performance"
    CRASHES = "crashes"
    SAVES = "saves"
    MULTIPLAYER = "multiplayer"
    ACCESSIBILITY = "accessibility"
    ACCOUNT = "account"
    FEEDBACK = "feedback"
    OTHER = "other"


class TroubleshootingDifficulty(str, Enum):
    """Difficulty level of troubleshooting steps."""

    EASY = "easy"  # Simple settings change
    MODERATE = "moderate"  # Multiple steps required
    ADVANCED = "advanced"  # Technical knowledge needed
    EXPERT = "expert"  # Developer/support intervention


@dataclass(slots=True)
class TroubleshootingStep:
    """A single step in a troubleshooting guide."""

    step_number: int
    title: str
    description: str
    expected_outcome: str
    warning: Optional[str] = None  # Caution for the step
    image_url: Optional[str] = None  # Visual guide

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "step_number": self.step_number,
            "title": self.title,
            "description": self.description,
            "expected_outcome": self.expected_outcome,
            "warning": self.warning,
            "image_url": self.image_url,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TroubleshootingStep":
        """Create from dictionary."""
        return cls(
            step_number=data["step_number"],
            title=data["title"],
            description=data["description"],
            expected_outcome=data["expected_outcome"],
            warning=data.get("warning"),
            image_url=data.get("image_url"),
        )


@dataclass(slots=True)
class FAQEntry:
    """A FAQ entry with question and answer."""

    entry_id: UUID
    question: str
    answer: str
    category: FAQCategory
    keywords: Set[str]
    related_entries: List[UUID] = field(default_factory=list)
    helpful_votes: int = 0
    not_helpful_votes: int = 0
    view_count: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    applies_to_versions: Optional[List[str]] = None  # None means all versions
    applies_to_platforms: Optional[List[str]] = None  # None means all platforms
    is_pinned: bool = False  # Show at top of category

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "entry_id": str(self.entry_id),
            "question": self.question,
            "answer": self.answer,
            "category": self.category.value,
            "keywords": list(self.keywords),
            "related_entries": [str(e) for e in self.related_entries],
            "helpful_votes": self.helpful_votes,
            "not_helpful_votes": self.not_helpful_votes,
            "view_count": self.view_count,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "applies_to_versions": self.applies_to_versions,
            "applies_to_platforms": self.applies_to_platforms,
            "is_pinned": self.is_pinned,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FAQEntry":
        """Create from dictionary."""
        return cls(
            entry_id=UUID(data["entry_id"]),
            question=data["question"],
            answer=data["answer"],
            category=FAQCategory(data["category"]),
            keywords=set(data.get("keywords", [])),
            related_entries=[UUID(e) for e in data.get("related_entries", [])],
            helpful_votes=data.get("helpful_votes", 0),
            not_helpful_votes=data.get("not_helpful_votes", 0),
            view_count=data.get("view_count", 0),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            applies_to_versions=data.get("applies_to_versions"),
            applies_to_platforms=data.get("applies_to_platforms"),
            is_pinned=data.get("is_pinned", False),
        )

    @property
    def helpfulness_score(self) -> float:
        """Calculate helpfulness score (0.0 - 1.0)."""
        total = self.helpful_votes + self.not_helpful_votes
        if total == 0:
            return 0.5  # Neutral
        return self.helpful_votes / total

    def applies_to(
        self,
        version: Optional[str] = None,
        platform: Optional[str] = None,
    ) -> bool:
        """Check if entry applies to given version/platform."""
        if version and self.applies_to_versions:
            if version not in self.applies_to_versions:
                return False
        if platform and self.applies_to_platforms:
            if platform not in self.applies_to_platforms:
                return False
        return True

    def matches_query(self, query: str) -> float:
        """Check if entry matches query. Returns relevance score."""
        query_lower = query.lower()
        score = 0.0

        # Question match (highest)
        if query_lower in self.question.lower():
            score = max(score, 0.9)

        # Answer match
        if query_lower in self.answer.lower():
            score = max(score, 0.6)

        # Keyword match
        for keyword in self.keywords:
            if query_lower in keyword.lower():
                score = max(score, 0.8)

        return score


@dataclass(slots=True)
class TroubleshootingGuide:
    """A troubleshooting guide with multiple steps."""

    guide_id: UUID
    title: str
    description: str
    category: FAQCategory
    difficulty: TroubleshootingDifficulty
    estimated_time_minutes: int
    symptoms: List[str]  # What problems this guide addresses
    steps: List[TroubleshootingStep]
    keywords: Set[str]
    success_rate: float = 0.0  # Based on feedback
    view_count: int = 0
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    applies_to_versions: Optional[List[str]] = None
    applies_to_platforms: Optional[List[str]] = None
    related_known_issues: List[UUID] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "guide_id": str(self.guide_id),
            "title": self.title,
            "description": self.description,
            "category": self.category.value,
            "difficulty": self.difficulty.value,
            "estimated_time_minutes": self.estimated_time_minutes,
            "symptoms": self.symptoms,
            "steps": [s.to_dict() for s in self.steps],
            "keywords": list(self.keywords),
            "success_rate": self.success_rate,
            "view_count": self.view_count,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "applies_to_versions": self.applies_to_versions,
            "applies_to_platforms": self.applies_to_platforms,
            "related_known_issues": [str(i) for i in self.related_known_issues],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TroubleshootingGuide":
        """Create from dictionary."""
        return cls(
            guide_id=UUID(data["guide_id"]),
            title=data["title"],
            description=data["description"],
            category=FAQCategory(data["category"]),
            difficulty=TroubleshootingDifficulty(data["difficulty"]),
            estimated_time_minutes=data["estimated_time_minutes"],
            symptoms=data["symptoms"],
            steps=[TroubleshootingStep.from_dict(s) for s in data["steps"]],
            keywords=set(data.get("keywords", [])),
            success_rate=data.get("success_rate", 0.0),
            view_count=data.get("view_count", 0),
            created_at=datetime.fromisoformat(data["created_at"]),
            updated_at=datetime.fromisoformat(data["updated_at"]),
            applies_to_versions=data.get("applies_to_versions"),
            applies_to_platforms=data.get("applies_to_platforms"),
            related_known_issues=[
                UUID(i) for i in data.get("related_known_issues", [])
            ],
        )

    def applies_to(
        self,
        version: Optional[str] = None,
        platform: Optional[str] = None,
    ) -> bool:
        """Check if guide applies to given version/platform."""
        if version and self.applies_to_versions:
            if version not in self.applies_to_versions:
                return False
        if platform and self.applies_to_platforms:
            if platform not in self.applies_to_platforms:
                return False
        return True

    def matches_symptoms(self, description: str) -> float:
        """Check if guide matches described symptoms."""
        description_lower = description.lower()
        matched = 0

        for symptom in self.symptoms:
            if symptom.lower() in description_lower:
                matched += 1

        if not self.symptoms:
            return 0.0

        return matched / len(self.symptoms)


@dataclass(slots=True)
class FAQSearchResult:
    """Search result from FAQ system."""

    item: FAQEntry | TroubleshootingGuide
    item_type: str  # "faq" or "guide"
    relevance_score: float
    match_reason: str


class FAQSystem:
    """
    FAQ and Troubleshooting System for Beta Testers.

    Features:
    - Add/update/remove FAQ entries and guides
    - Search by keywords, symptoms
    - Category filtering
    - Helpfulness voting
    - Version/platform-specific content
    - Popular/trending items
    """

    def __init__(
        self,
        storage_path: Optional[Path | str] = None,
        current_version: str = "0.0.0",
        current_platform: str = "unknown",
    ) -> None:
        self._storage_path = Path(storage_path) if storage_path else None
        self._current_version = current_version
        self._current_platform = current_platform
        self._faq_entries: Dict[UUID, FAQEntry] = {}
        self._guides: Dict[UUID, TroubleshootingGuide] = {}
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
    # FAQ Entry Management
    # ------------------------------------------------------------------

    def add_faq_entry(self, entry: FAQEntry) -> None:
        """Add a new FAQ entry."""
        self._faq_entries[entry.entry_id] = entry
        self._save_to_storage()

        self._emit_event(
            "faq_entry_added",
            {
                "entry_id": str(entry.entry_id),
                "category": entry.category.value,
            },
        )

    def update_faq_entry(
        self,
        entry_id: UUID,
        **updates: Any,
    ) -> Optional[FAQEntry]:
        """Update an existing FAQ entry."""
        entry = self._faq_entries.get(entry_id)
        if not entry:
            return None

        for key, value in updates.items():
            if hasattr(entry, key):
                setattr(entry, key, value)

        entry.updated_at = datetime.now(timezone.utc)
        self._save_to_storage()
        return entry

    def remove_faq_entry(self, entry_id: UUID) -> bool:
        """Remove a FAQ entry."""
        if entry_id in self._faq_entries:
            del self._faq_entries[entry_id]
            self._save_to_storage()
            return True
        return False

    def get_faq_entry(self, entry_id: UUID) -> Optional[FAQEntry]:
        """Get a specific FAQ entry."""
        entry = self._faq_entries.get(entry_id)
        if entry:
            entry.view_count += 1
        return entry

    def get_faq_entries_by_category(
        self,
        category: FAQCategory,
    ) -> List[FAQEntry]:
        """Get FAQ entries in a category."""
        entries = [
            e
            for e in self._faq_entries.values()
            if e.category == category
            and e.applies_to(self._current_version, self._current_platform)
        ]

        # Pinned first, then by helpfulness
        entries.sort(
            key=lambda e: (not e.is_pinned, -e.helpfulness_score, -e.view_count)
        )
        return entries

    def vote_faq_helpful(
        self,
        entry_id: UUID,
        is_helpful: bool,
    ) -> bool:
        """Vote on FAQ helpfulness."""
        entry = self._faq_entries.get(entry_id)
        if not entry:
            return False

        if is_helpful:
            entry.helpful_votes += 1
        else:
            entry.not_helpful_votes += 1

        self._save_to_storage()
        return True

    # ------------------------------------------------------------------
    # Troubleshooting Guide Management
    # ------------------------------------------------------------------

    def add_guide(self, guide: TroubleshootingGuide) -> None:
        """Add a troubleshooting guide."""
        self._guides[guide.guide_id] = guide
        self._save_to_storage()

        self._emit_event(
            "guide_added",
            {
                "guide_id": str(guide.guide_id),
                "title": guide.title,
            },
        )

    def update_guide(
        self,
        guide_id: UUID,
        **updates: Any,
    ) -> Optional[TroubleshootingGuide]:
        """Update an existing guide."""
        guide = self._guides.get(guide_id)
        if not guide:
            return None

        for key, value in updates.items():
            if hasattr(guide, key):
                setattr(guide, key, value)

        guide.updated_at = datetime.now(timezone.utc)
        self._save_to_storage()
        return guide

    def remove_guide(self, guide_id: UUID) -> bool:
        """Remove a troubleshooting guide."""
        if guide_id in self._guides:
            del self._guides[guide_id]
            self._save_to_storage()
            return True
        return False

    def get_guide(self, guide_id: UUID) -> Optional[TroubleshootingGuide]:
        """Get a specific guide."""
        guide = self._guides.get(guide_id)
        if guide:
            guide.view_count += 1
        return guide

    def get_guides_by_category(
        self,
        category: FAQCategory,
    ) -> List[TroubleshootingGuide]:
        """Get guides in a category."""
        guides = [
            g
            for g in self._guides.values()
            if g.category == category
            and g.applies_to(self._current_version, self._current_platform)
        ]

        # Sort by success rate
        guides.sort(key=lambda g: (-g.success_rate, -g.view_count))
        return guides

    def find_guides_for_symptoms(
        self,
        symptom_description: str,
    ) -> List[TroubleshootingGuide]:
        """Find guides matching symptoms."""
        results: List[tuple[float, TroubleshootingGuide]] = []

        for guide in self._guides.values():
            if not guide.applies_to(self._current_version, self._current_platform):
                continue

            score = guide.matches_symptoms(symptom_description)
            if score > 0:
                results.append((score, guide))

        results.sort(key=lambda r: r[0], reverse=True)
        return [g for _, g in results]

    def report_guide_success(
        self,
        guide_id: UUID,
        was_successful: bool,
    ) -> bool:
        """Report success/failure of using a guide."""
        guide = self._guides.get(guide_id)
        if not guide:
            return False

        # Simple moving average for success rate
        current_total = guide.view_count
        if was_successful:
            new_success = (guide.success_rate * current_total + 1) / (current_total + 1)
        else:
            new_success = (guide.success_rate * current_total) / (current_total + 1)

        guide.success_rate = min(1.0, max(0.0, new_success))
        self._save_to_storage()
        return True

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------

    def search(
        self,
        query: str,
        categories: Optional[List[FAQCategory]] = None,
        max_results: int = 20,
    ) -> List[FAQSearchResult]:
        """Search FAQ entries and guides."""
        results: List[FAQSearchResult] = []
        query_lower = query.lower()

        # Search FAQ entries
        for entry in self._faq_entries.values():
            if categories and entry.category not in categories:
                continue
            if not entry.applies_to(self._current_version, self._current_platform):
                continue

            score = entry.matches_query(query)
            if score > 0:
                results.append(
                    FAQSearchResult(
                        item=entry,
                        item_type="faq",
                        relevance_score=score,
                        match_reason="question/answer match",
                    )
                )

        # Search guides
        for guide in self._guides.values():
            if categories and guide.category not in categories:
                continue
            if not guide.applies_to(self._current_version, self._current_platform):
                continue

            # Title match
            if query_lower in guide.title.lower():
                results.append(
                    FAQSearchResult(
                        item=guide,
                        item_type="guide",
                        relevance_score=0.9,
                        match_reason="title match",
                    )
                )
            # Keyword match
            elif any(query_lower in kw.lower() for kw in guide.keywords):
                results.append(
                    FAQSearchResult(
                        item=guide,
                        item_type="guide",
                        relevance_score=0.7,
                        match_reason="keyword match",
                    )
                )
            # Symptom match
            elif any(query_lower in s.lower() for s in guide.symptoms):
                results.append(
                    FAQSearchResult(
                        item=guide,
                        item_type="guide",
                        relevance_score=0.6,
                        match_reason="symptom match",
                    )
                )

        results.sort(key=lambda r: r.relevance_score, reverse=True)
        return results[:max_results]

    # ------------------------------------------------------------------
    # Popular/Trending
    # ------------------------------------------------------------------

    def get_popular_faqs(
        self,
        limit: int = 10,
    ) -> List[FAQEntry]:
        """Get most viewed FAQ entries."""
        entries = [
            e
            for e in self._faq_entries.values()
            if e.applies_to(self._current_version, self._current_platform)
        ]
        entries.sort(key=lambda e: e.view_count, reverse=True)
        return entries[:limit]

    def get_helpful_faqs(
        self,
        limit: int = 10,
    ) -> List[FAQEntry]:
        """Get highest rated FAQ entries."""
        entries = [
            e
            for e in self._faq_entries.values()
            if e.applies_to(self._current_version, self._current_platform)
            and (e.helpful_votes + e.not_helpful_votes) >= 5  # Min votes
        ]
        entries.sort(key=lambda e: e.helpfulness_score, reverse=True)
        return entries[:limit]

    def get_all_categories(self) -> List[Dict[str, Any]]:
        """Get all categories with counts."""
        categories: Dict[FAQCategory, Dict[str, int]] = {}

        for cat in FAQCategory:
            categories[cat] = {"faq_count": 0, "guide_count": 0}

        for entry in self._faq_entries.values():
            if entry.applies_to(self._current_version, self._current_platform):
                categories[entry.category]["faq_count"] += 1

        for guide in self._guides.values():
            if guide.applies_to(self._current_version, self._current_platform):
                categories[guide.category]["guide_count"] += 1

        return [
            {
                "category": cat.value,
                "faq_count": counts["faq_count"],
                "guide_count": counts["guide_count"],
            }
            for cat, counts in categories.items()
            if counts["faq_count"] > 0 or counts["guide_count"] > 0
        ]

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> Dict[str, Any]:
        """Get FAQ system statistics."""
        faqs = list(self._faq_entries.values())
        guides = list(self._guides.values())

        return {
            "total_faq_entries": len(faqs),
            "total_guides": len(guides),
            "total_views": sum(f.view_count for f in faqs)
            + sum(g.view_count for g in guides),
            "total_votes": sum(f.helpful_votes + f.not_helpful_votes for f in faqs),
            "average_helpfulness": sum(f.helpfulness_score for f in faqs)
            / max(len(faqs), 1),
            "average_guide_success_rate": sum(g.success_rate for g in guides)
            / max(len(guides), 1),
            "categories_used": len(self.get_all_categories()),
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
            "faq_entries": [e.to_dict() for e in self._faq_entries.values()],
            "guides": [g.to_dict() for g in self._guides.values()],
        }

        file_path = self._storage_path / "faq_system.json"
        file_path.write_text(json.dumps(data, indent=2))

    def _load_from_storage(self) -> None:
        """Load from storage."""
        if not self._storage_path:
            return

        file_path = self._storage_path / "faq_system.json"
        if not file_path.exists():
            return

        try:
            data = json.loads(file_path.read_text())

            for e_data in data.get("faq_entries", []):
                entry = FAQEntry.from_dict(e_data)
                self._faq_entries[entry.entry_id] = entry

            for g_data in data.get("guides", []):
                guide = TroubleshootingGuide.from_dict(g_data)
                self._guides[guide.guide_id] = guide

        except (json.JSONDecodeError, KeyError, ValueError) as e:
            LOGGER.error("Failed to load FAQ system: %s", e)

    # ------------------------------------------------------------------
    # Default Content
    # ------------------------------------------------------------------

    def initialize_default_content(self) -> int:
        """Initialize with default FAQ content."""
        default_faqs = [
            FAQEntry(
                entry_id=uuid4(),
                question="How do I submit bug reports?",
                answer="Press F12 or go to the Pause Menu > Feedback to access the bug reporter. "
                "Screenshots and system info are automatically attached.",
                category=FAQCategory.FEEDBACK,
                keywords={"bug", "report", "feedback", "submit"},
                is_pinned=True,
            ),
            FAQEntry(
                entry_id=uuid4(),
                question="How do I opt out of telemetry?",
                answer="Go to Settings > Privacy > Telemetry and uncheck the categories you want "
                "to opt out of. You can also disable all telemetry at once.",
                category=FAQCategory.ACCOUNT,
                keywords={"telemetry", "privacy", "opt out", "data"},
            ),
            FAQEntry(
                entry_id=uuid4(),
                question="What are the minimum system requirements?",
                answer="OS: Windows 10 / macOS 11 / Ubuntu 20.04\n"
                "CPU: Intel i5 or AMD Ryzen 5\n"
                "RAM: 8 GB\n"
                "GPU: NVIDIA GTX 1060 / AMD RX 580\n"
                "Storage: 10 GB",
                category=FAQCategory.INSTALLATION,
                keywords={"requirements", "specs", "minimum", "system"},
            ),
            FAQEntry(
                entry_id=uuid4(),
                question="Game crashes on startup - what should I do?",
                answer="1. Update your graphics drivers\n"
                "2. Verify game files\n"
                "3. Check the Troubleshooting guides for detailed steps\n"
                "4. If problem persists, submit a bug report with logs",
                category=FAQCategory.CRASHES,
                keywords={"crash", "startup", "launch", "error"},
            ),
        ]

        count = 0
        for faq in default_faqs:
            if faq.entry_id not in self._faq_entries:
                self.add_faq_entry(faq)
                count += 1

        return count


__all__ = [
    "FAQCategory",
    "TroubleshootingDifficulty",
    "TroubleshootingStep",
    "FAQEntry",
    "TroubleshootingGuide",
    "FAQSearchResult",
    "FAQSystem",
]

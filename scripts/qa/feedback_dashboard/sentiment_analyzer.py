"""
Sentiment Analyzer - Analyze Feedback Sentiment

Analyzes the sentiment of beta tester feedback using
rule-based NLP (no external dependencies required).

Features:
- Positive/Negative/Neutral classification
- Intensity scoring (1-5)
- Emotion detection (frustration, satisfaction, confusion)
- Keyword extraction
- Trend analysis over time
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

LOGGER = logging.getLogger(__name__)


class SentimentCategory(str, Enum):
    """Primary sentiment categories."""

    VERY_POSITIVE = "very_positive"
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"
    VERY_NEGATIVE = "very_negative"


class EmotionType(str, Enum):
    """Detected emotions in feedback."""

    SATISFACTION = "satisfaction"
    EXCITEMENT = "excitement"
    FRUSTRATION = "frustration"
    CONFUSION = "confusion"
    DISAPPOINTMENT = "disappointment"
    APPRECIATION = "appreciation"
    ANGER = "anger"
    NEUTRAL = "neutral"


@dataclass(slots=True)
class SentimentResult:
    """Result of sentiment analysis."""

    text: str
    category: SentimentCategory
    score: float  # -1.0 (very negative) to 1.0 (very positive)
    intensity: int  # 1-5 scale
    emotions: List[EmotionType]
    keywords: List[str]
    analyzed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    confidence: float = 0.0  # 0.0-1.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "text": self.text[:100] + "..." if len(self.text) > 100 else self.text,
            "category": self.category.value,
            "score": round(self.score, 3),
            "intensity": self.intensity,
            "emotions": [e.value for e in self.emotions],
            "keywords": self.keywords,
            "analyzed_at": self.analyzed_at.isoformat(),
            "confidence": round(self.confidence, 2),
        }


@dataclass(slots=True)
class SentimentTrend:
    """Sentiment trend over time period."""

    period_start: datetime
    period_end: datetime
    total_analyzed: int
    average_score: float
    category_distribution: Dict[str, int]
    top_emotions: List[Tuple[str, int]]
    top_keywords: List[Tuple[str, int]]


class SentimentAnalyzer:
    """
    Analyzes sentiment in beta tester feedback.

    Uses rule-based NLP with extensive word lists for:
    - Gaming-specific terminology
    - Technical feedback patterns
    - Emotional expression detection
    """

    # Positive word lists (gaming/UX specific)
    POSITIVE_WORDS: Set[str] = {
        # General positive
        "good",
        "great",
        "excellent",
        "amazing",
        "awesome",
        "fantastic",
        "perfect",
        "wonderful",
        "brilliant",
        "superb",
        "outstanding",
        "love",
        "loving",
        "loved",
        "like",
        "liked",
        "enjoy",
        "enjoyed",
        "fun",
        "nice",
        "cool",
        "impressive",
        "incredible",
        "beautiful",
        # Gaming specific
        "smooth",
        "responsive",
        "polished",
        "balanced",
        "rewarding",
        "satisfying",
        "immersive",
        "engaging",
        "addictive",
        "intuitive",
        "innovative",
        "creative",
        "unique",
        "well-designed",
        "clever",
        # Technical positive
        "fast",
        "stable",
        "reliable",
        "efficient",
        "optimized",
        "consistent",
        "clear",
        "accurate",
        "helpful",
        "useful",
        # UX positive
        "easy",
        "simple",
        "seamless",
        "comfortable",
        "accessible",
        "convenient",
        "straightforward",
        "user-friendly",
    }

    NEGATIVE_WORDS: Set[str] = {
        # General negative
        "bad",
        "terrible",
        "awful",
        "horrible",
        "poor",
        "worst",
        "hate",
        "hated",
        "dislike",
        "annoying",
        "annoyed",
        "frustrating",
        "disappointed",
        "disappointing",
        "boring",
        "tedious",
        "dull",
        # Gaming specific
        "laggy",
        "choppy",
        "unbalanced",
        "unfair",
        "broken",
        "buggy",
        "glitchy",
        "unresponsive",
        "clunky",
        "repetitive",
        "grindy",
        "overpowered",
        "underpowered",
        "unfinished",
        "rushed",
        # Technical negative
        "slow",
        "crash",
        "crashed",
        "crashes",
        "freeze",
        "freezes",
        "stuck",
        "error",
        "errors",
        "bug",
        "bugs",
        "broken",
        "failed",
        "missing",
        "wrong",
        "incorrect",
        "inaccurate",
        # UX negative
        "confusing",
        "confused",
        "unclear",
        "difficult",
        "hard",
        "complicated",
        "unintuitive",
        "awkward",
        "clumsy",
        "messy",
    }

    INTENSIFIERS: Set[str] = {
        "very",
        "really",
        "extremely",
        "incredibly",
        "absolutely",
        "completely",
        "totally",
        "super",
        "so",
        "quite",
        "highly",
    }

    NEGATORS: Set[str] = {
        "not",
        "no",
        "never",
        "none",
        "nothing",
        "neither",
        "don't",
        "doesn't",
        "didn't",
        "can't",
        "couldn't",
        "won't",
        "wouldn't",
        "shouldn't",
        "isn't",
        "aren't",
    }

    # Emotion patterns
    EMOTION_PATTERNS: Dict[EmotionType, List[str]] = {
        EmotionType.FRUSTRATION: [
            r"\bfrustrat\w*\b",
            r"\bannoy\w*\b",
            r"\birritat\w*\b",
            r"\bwhy (won't|doesn't|can't)\b",
            r"\bkeeps? (crash|freez|break)\w*\b",
        ],
        EmotionType.CONFUSION: [
            r"\bconfus\w*\b",
            r"\bdon't understand\b",
            r"\bhow (do|does|to)\b",
            r"\bwhat (is|does)\b",
            r"\bunclear\b",
            r"\blost\b",
        ],
        EmotionType.SATISFACTION: [
            r"\bsatisf\w*\b",
            r"\bhappy\b",
            r"\bpleased\b",
            r"\bglad\b",
            r"\bperfect\b",
            r"\bexactly what\b",
            r"\bjust what\b",
        ],
        EmotionType.EXCITEMENT: [
            r"\bexcit\w*\b",
            r"\bamazin\w*\b",
            r"\bcan't wait\b",
            r"\blove this\b",
            r"\bawesome\b",
            r"\bfantastic\b",
        ],
        EmotionType.DISAPPOINTMENT: [
            r"\bdisappoint\w*\b",
            r"\bexpected (better|more)\b",
            r"\bhoped\b",
            r"\blet down\b",
            r"\bwished\b",
        ],
        EmotionType.APPRECIATION: [
            r"\bthank\w*\b",
            r"\bappreciat\w*\b",
            r"\bgrateful\b",
            r"\bkudos\b",
            r"\bgreat (job|work)\b",
        ],
        EmotionType.ANGER: [
            r"\banger\w*\b",
            r"\bfurious\b",
            r"\blivid\b",
            r"\bunacceptable\b",
            r"\bridiculous\b",
            r"\bwaste\b",
        ],
    }

    def __init__(self) -> None:
        self._analysis_history: List[SentimentResult] = []
        self._compiled_patterns: Dict[EmotionType, List[re.Pattern]] = {}
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Pre-compile regex patterns for performance."""
        for emotion, patterns in self.EMOTION_PATTERNS.items():
            self._compiled_patterns[emotion] = [
                re.compile(p, re.IGNORECASE) for p in patterns
            ]

    def analyze(self, text: str) -> SentimentResult:
        """
        Analyze sentiment of a text.

        Args:
            text: The feedback text to analyze

        Returns:
            SentimentResult with category, score, emotions, etc.
        """
        if not text or not text.strip():
            return SentimentResult(
                text=text,
                category=SentimentCategory.NEUTRAL,
                score=0.0,
                intensity=1,
                emotions=[EmotionType.NEUTRAL],
                keywords=[],
                confidence=0.0,
            )

        # Normalize text
        text_lower = text.lower()
        words = self._tokenize(text_lower)

        # Calculate base sentiment score
        positive_score, negative_score = self._calculate_word_scores(words)

        # Detect negation patterns
        negation_adjustment = self._detect_negation(words)

        # Calculate final score
        raw_score = positive_score - negative_score + negation_adjustment
        score = max(-1.0, min(1.0, raw_score))

        # Determine category
        category = self._score_to_category(score)

        # Calculate intensity
        intensity = self._calculate_intensity(words, abs(score))

        # Detect emotions
        emotions = self._detect_emotions(text_lower)

        # Extract keywords
        keywords = self._extract_keywords(words, text_lower)

        # Calculate confidence
        confidence = self._calculate_confidence(words, positive_score, negative_score)

        result = SentimentResult(
            text=text,
            category=category,
            score=score,
            intensity=intensity,
            emotions=emotions if emotions else [EmotionType.NEUTRAL],
            keywords=keywords,
            confidence=confidence,
        )

        self._analysis_history.append(result)
        return result

    def analyze_batch(self, texts: List[str]) -> List[SentimentResult]:
        """Analyze multiple texts."""
        return [self.analyze(text) for text in texts]

    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization."""
        # Remove punctuation except apostrophes
        text = re.sub(r"[^\w\s']", " ", text)
        return text.split()

    def _calculate_word_scores(
        self,
        words: List[str],
    ) -> Tuple[float, float]:
        """Calculate positive and negative scores from words."""
        positive_score = 0.0
        negative_score = 0.0

        previous_word = ""
        for word in words:
            # Check for intensifier
            multiplier = 1.5 if previous_word in self.INTENSIFIERS else 1.0

            if word in self.POSITIVE_WORDS:
                positive_score += 0.1 * multiplier
            elif word in self.NEGATIVE_WORDS:
                negative_score += 0.1 * multiplier

            previous_word = word

        return positive_score, negative_score

    def _detect_negation(self, words: List[str]) -> float:
        """
        Detect negation and return adjustment.
        e.g., "not good" should flip sentiment.
        """
        adjustment = 0.0

        for i, word in enumerate(words):
            if word in self.NEGATORS:
                # Check next 3 words for sentiment words
                for j in range(i + 1, min(i + 4, len(words))):
                    next_word = words[j]
                    if next_word in self.POSITIVE_WORDS:
                        adjustment -= 0.2  # Flip positive to negative
                    elif next_word in self.NEGATIVE_WORDS:
                        adjustment += (
                            0.15  # Flip negative to positive (slightly less strong)
                        )

        return adjustment

    def _score_to_category(self, score: float) -> SentimentCategory:
        """Convert numeric score to category."""
        if score >= 0.5:
            return SentimentCategory.VERY_POSITIVE
        elif score >= 0.15:
            return SentimentCategory.POSITIVE
        elif score <= -0.5:
            return SentimentCategory.VERY_NEGATIVE
        elif score <= -0.15:
            return SentimentCategory.NEGATIVE
        else:
            return SentimentCategory.NEUTRAL

    def _calculate_intensity(
        self,
        words: List[str],
        abs_score: float,
    ) -> int:
        """Calculate intensity on 1-5 scale."""
        # Base intensity from score
        if abs_score >= 0.6:
            base = 5
        elif abs_score >= 0.4:
            base = 4
        elif abs_score >= 0.2:
            base = 3
        elif abs_score >= 0.1:
            base = 2
        else:
            base = 1

        # Boost for intensifiers
        intensifier_count = sum(1 for w in words if w in self.INTENSIFIERS)
        boost = min(intensifier_count, 2)  # Max boost of 2

        return min(5, base + boost)

    def _detect_emotions(self, text: str) -> List[EmotionType]:
        """Detect specific emotions in text."""
        emotions: List[EmotionType] = []

        for emotion, patterns in self._compiled_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    emotions.append(emotion)
                    break  # One match per emotion is enough

        return emotions

    def _extract_keywords(
        self,
        words: List[str],
        text: str,
    ) -> List[str]:
        """Extract relevant keywords."""
        # Stop words to ignore
        stop_words = {
            "the",
            "a",
            "an",
            "is",
            "are",
            "was",
            "were",
            "be",
            "been",
            "being",
            "have",
            "has",
            "had",
            "do",
            "does",
            "did",
            "will",
            "would",
            "could",
            "should",
            "may",
            "might",
            "can",
            "this",
            "that",
            "these",
            "those",
            "i",
            "you",
            "he",
            "she",
            "it",
            "we",
            "they",
            "what",
            "which",
            "who",
            "when",
            "where",
            "why",
            "how",
            "all",
            "each",
            "every",
            "both",
            "few",
            "more",
            "most",
            "other",
            "some",
            "such",
            "no",
            "nor",
            "not",
            "only",
            "own",
            "same",
            "so",
            "than",
            "too",
            "very",
            "just",
            "but",
            "and",
            "or",
            "as",
            "if",
            "then",
            "because",
            "until",
            "while",
            "of",
            "at",
            "by",
            "for",
            "with",
            "about",
            "into",
            "through",
            "to",
            "from",
            "in",
            "on",
            "up",
            "out",
            "off",
            "over",
            "under",
        }

        # Extract meaningful words
        keywords = []
        for word in words:
            if (
                len(word) > 2
                and word not in stop_words
                and word not in self.INTENSIFIERS
                and word not in self.NEGATORS
            ):
                keywords.append(word)

        # Return unique keywords, limited to top 5
        seen: Set[str] = set()
        unique_keywords: List[str] = []
        for kw in keywords:
            if kw not in seen:
                seen.add(kw)
                unique_keywords.append(kw)
                if len(unique_keywords) >= 5:
                    break

        return unique_keywords

    def _calculate_confidence(
        self,
        words: List[str],
        positive_score: float,
        negative_score: float,
    ) -> float:
        """Calculate confidence in the analysis."""
        # More sentiment words = higher confidence
        sentiment_word_count = sum(
            1 for w in words if w in self.POSITIVE_WORDS or w in self.NEGATIVE_WORDS
        )

        # Minimum words for reliable analysis
        word_count = len(words)
        if word_count < 3:
            return 0.3

        # Score clarity (difference between positive and negative)
        clarity = abs(positive_score - negative_score) / max(
            positive_score + negative_score, 0.1
        )

        # Combined confidence
        word_factor = min(1.0, sentiment_word_count / 3)
        length_factor = min(1.0, word_count / 10)

        confidence = word_factor * 0.4 + length_factor * 0.3 + clarity * 0.3
        return min(1.0, confidence)

    # ------------------------------------------------------------------
    # Aggregate Analysis
    # ------------------------------------------------------------------

    def get_trend(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> SentimentTrend:
        """Get sentiment trend for a time period."""
        # Filter by date range
        results = self._analysis_history
        if start_date:
            results = [r for r in results if r.analyzed_at >= start_date]
        if end_date:
            results = [r for r in results if r.analyzed_at <= end_date]

        if not results:
            return SentimentTrend(
                period_start=start_date or datetime.now(timezone.utc),
                period_end=end_date or datetime.now(timezone.utc),
                total_analyzed=0,
                average_score=0.0,
                category_distribution={},
                top_emotions=[],
                top_keywords=[],
            )

        # Calculate statistics
        average_score = sum(r.score for r in results) / len(results)

        category_dist: Dict[str, int] = {}
        emotion_counts: Counter[str] = Counter()
        keyword_counts: Counter[str] = Counter()

        for result in results:
            cat = result.category.value
            category_dist[cat] = category_dist.get(cat, 0) + 1

            for emotion in result.emotions:
                emotion_counts[emotion.value] += 1

            for keyword in result.keywords:
                keyword_counts[keyword] += 1

        return SentimentTrend(
            period_start=min(r.analyzed_at for r in results),
            period_end=max(r.analyzed_at for r in results),
            total_analyzed=len(results),
            average_score=average_score,
            category_distribution=category_dist,
            top_emotions=emotion_counts.most_common(5),
            top_keywords=keyword_counts.most_common(10),
        )

    def get_summary_stats(self) -> Dict[str, Any]:
        """Get summary statistics."""
        if not self._analysis_history:
            return {
                "total_analyzed": 0,
                "average_score": 0.0,
                "positive_percent": 0.0,
                "negative_percent": 0.0,
                "neutral_percent": 0.0,
            }

        total = len(self._analysis_history)
        positive = sum(
            1
            for r in self._analysis_history
            if r.category
            in {SentimentCategory.POSITIVE, SentimentCategory.VERY_POSITIVE}
        )
        negative = sum(
            1
            for r in self._analysis_history
            if r.category
            in {SentimentCategory.NEGATIVE, SentimentCategory.VERY_NEGATIVE}
        )
        neutral = total - positive - negative

        return {
            "total_analyzed": total,
            "average_score": sum(r.score for r in self._analysis_history) / total,
            "positive_percent": (positive / total) * 100,
            "negative_percent": (negative / total) * 100,
            "neutral_percent": (neutral / total) * 100,
            "average_confidence": sum(r.confidence for r in self._analysis_history)
            / total,
        }

    def clear_history(self) -> None:
        """Clear analysis history."""
        self._analysis_history.clear()


__all__ = [
    "SentimentCategory",
    "EmotionType",
    "SentimentResult",
    "SentimentTrend",
    "SentimentAnalyzer",
]

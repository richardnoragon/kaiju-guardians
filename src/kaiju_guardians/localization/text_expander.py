"""Text expansion utilities for layout flexibility testing.

This module provides tools to simulate text expansion for different languages,
helping identify UI layouts that may break with longer translated text.

Typical expansion ratios by language:
- German: 30-35% longer than English
- French: 15-20% longer than English
- Spanish: 15-25% longer than English
- Japanese: 10-30% shorter (but may need more vertical space)

Example:
    >>> from kaiju_guardians.localization.text_expander import TextExpander
    >>> expander = TextExpander()
    >>> result = expander.expand("Settings", "de")
    >>> print(result.expanded_text)
    "Einstellungen Xx"  # Simulated German expansion
"""

from __future__ import annotations

import random
import re
import string
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Tuple


class ExpansionProfile(Enum):
    """Pre-defined text expansion profiles."""

    GERMAN = "de"
    FRENCH = "fr"
    SPANISH = "es"
    JAPANESE = "ja"
    EXTREME = "extreme"  # For stress testing
    CUSTOM = "custom"


@dataclass
class ExpansionResult:
    """Result of text expansion simulation."""

    original_text: str
    expanded_text: str
    original_length: int
    expanded_length: int
    expansion_ratio: float
    language: str
    visual_width_estimate: int  # Approximate pixel width at 12pt

    @property
    def length_increase(self) -> int:
        """Get the absolute length increase."""
        return self.expanded_length - self.original_length

    @property
    def percentage_increase(self) -> float:
        """Get the percentage increase."""
        if self.original_length == 0:
            return 0.0
        return (
            (self.expanded_length - self.original_length) / self.original_length * 100
        )


@dataclass
class LayoutTestResult:
    """Result of testing a UI element with expanded text."""

    element_id: str
    original_text: str
    expanded_texts: Dict[str, ExpansionResult]
    max_width_available: int
    issues_found: List[str] = field(default_factory=list)
    severity: str = "none"  # none, low, medium, high, critical

    def add_issue(self, issue: str, severity: str = "low") -> None:
        """Add an issue found during testing."""
        self.issues_found.append(issue)
        severity_order = ["none", "low", "medium", "high", "critical"]
        if severity_order.index(severity) > severity_order.index(self.severity):
            self.severity = severity


# Character width estimates (relative to 'M' = 100)
CHAR_WIDTH_ESTIMATES = {
    # Latin characters
    "a": 55,
    "b": 60,
    "c": 50,
    "d": 60,
    "e": 55,
    "f": 35,
    "g": 55,
    "h": 60,
    "i": 25,
    "j": 25,
    "k": 55,
    "l": 25,
    "m": 95,
    "n": 60,
    "o": 60,
    "p": 60,
    "q": 60,
    "r": 40,
    "s": 50,
    "t": 40,
    "u": 60,
    "v": 55,
    "w": 80,
    "x": 55,
    "y": 55,
    "z": 50,
    "A": 70,
    "B": 65,
    "C": 70,
    "D": 75,
    "E": 60,
    "F": 55,
    "G": 75,
    "H": 75,
    "I": 30,
    "J": 45,
    "K": 70,
    "L": 55,
    "M": 90,
    "N": 75,
    "O": 80,
    "P": 60,
    "Q": 80,
    "R": 65,
    "S": 60,
    "T": 65,
    "U": 75,
    "V": 70,
    "W": 95,
    "X": 70,
    "Y": 65,
    "Z": 65,
    # Numbers
    "0": 60,
    "1": 40,
    "2": 55,
    "3": 55,
    "4": 60,
    "5": 55,
    "6": 55,
    "7": 55,
    "8": 55,
    "9": 55,
    # Common punctuation
    " ": 30,
    ".": 25,
    ",": 25,
    ":": 25,
    ";": 25,
    "!": 25,
    "?": 55,
    "-": 35,
    "_": 55,
    "'": 20,
    '"': 35,
    # Special characters
    "ä": 55,
    "ö": 60,
    "ü": 60,
    "ß": 55,  # German
    "é": 55,
    "è": 55,
    "ê": 55,
    "à": 55,
    "ù": 60,
    "ç": 50,  # French
    "ñ": 60,
    "á": 55,
    "í": 25,
    "ó": 60,
    "ú": 60,  # Spanish
}

# CJK characters are typically monospace
CJK_CHAR_WIDTH = 100

# Expansion ratios by language (compared to English)
EXPANSION_RATIOS = {
    "de": (1.25, 1.40),  # German: 25-40% longer
    "fr": (1.15, 1.25),  # French: 15-25% longer
    "es": (1.15, 1.30),  # Spanish: 15-30% longer
    "ja": (0.70, 1.00),  # Japanese: 0-30% shorter (character-wise)
    "it": (1.15, 1.25),  # Italian: 15-25% longer
    "pt": (1.15, 1.30),  # Portuguese: 15-30% longer
    "nl": (1.20, 1.35),  # Dutch: 20-35% longer
    "ru": (1.25, 1.35),  # Russian: 25-35% longer
    "ko": (0.80, 1.10),  # Korean: variable
    "zh": (0.60, 0.80),  # Chinese: 20-40% shorter (character-wise)
    "extreme": (1.50, 2.00),  # Stress test: 50-100% longer
}

# German-like suffixes and prefixes for simulation
GERMAN_PREFIXES = ["Haupt", "Unter", "Über", "Vor", "Nach", "Aus", "Ein"]
GERMAN_SUFFIXES = ["ung", "keit", "heit", "schaft", "chen", "lein", "nis"]

# Padding characters for expansion
PADDING_CHARS = ["x", "X", "•", "—", "…"]


class TextExpander:
    """Simulates text expansion for different languages.

    Used to test UI layouts with pseudo-localized or expanded text
    to identify potential layout issues before actual translation.
    """

    def __init__(
        self,
        seed: Optional[int] = None,
        use_realistic_padding: bool = True,
    ) -> None:
        """Initialize the text expander.

        Args:
            seed: Random seed for reproducible expansion
            use_realistic_padding: If True, use language-specific patterns
        """
        self._random = random.Random(seed)
        self._use_realistic = use_realistic_padding

    def expand(
        self,
        text: str,
        language: str = "de",
        min_ratio: Optional[float] = None,
        max_ratio: Optional[float] = None,
    ) -> ExpansionResult:
        """Expand text to simulate a target language.

        Args:
            text: The source English text
            language: Target language code for expansion ratio
            min_ratio: Override minimum expansion ratio
            max_ratio: Override maximum expansion ratio

        Returns:
            ExpansionResult with expanded text and statistics
        """
        if not text:
            return ExpansionResult(
                original_text="",
                expanded_text="",
                original_length=0,
                expanded_length=0,
                expansion_ratio=1.0,
                language=language,
                visual_width_estimate=0,
            )

        # Get expansion ratio for language
        lang_ratios = EXPANSION_RATIOS.get(language, (1.0, 1.0))
        ratio_min = min_ratio if min_ratio is not None else lang_ratios[0]
        ratio_max = max_ratio if max_ratio is not None else lang_ratios[1]

        # Calculate target length
        target_ratio = self._random.uniform(ratio_min, ratio_max)
        original_len = len(text)
        target_len = int(original_len * target_ratio)

        # Expand the text
        if target_len <= original_len:
            expanded = text[:target_len] if target_len < original_len else text
        else:
            expanded = self._expand_text(text, target_len, language)

        # Calculate visual width
        visual_width = self._estimate_visual_width(expanded)

        return ExpansionResult(
            original_text=text,
            expanded_text=expanded,
            original_length=original_len,
            expanded_length=len(expanded),
            expansion_ratio=len(expanded) / original_len if original_len else 1.0,
            language=language,
            visual_width_estimate=visual_width,
        )

    def _expand_text(self, text: str, target_len: int, language: str) -> str:
        """Expand text to target length using language-specific patterns."""
        chars_needed = target_len - len(text)

        if not self._use_realistic:
            # Simple padding
            padding = " " + "x" * chars_needed
            return text + padding[:chars_needed]

        if language == "de":
            return self._expand_german_style(text, chars_needed)
        elif language == "fr":
            return self._expand_french_style(text, chars_needed)
        elif language == "es":
            return self._expand_spanish_style(text, chars_needed)
        else:
            return self._expand_generic(text, chars_needed)

    def _expand_german_style(self, text: str, chars_needed: int) -> str:
        """Expand text with German-like patterns.

        German tends to have longer compound words and special characters.
        """
        words = text.split()
        result_words = []

        remaining = chars_needed
        for word in words:
            if remaining > 0:
                # Add a suffix
                suffix = self._random.choice(GERMAN_SUFFIXES)
                if len(suffix) <= remaining + 3:
                    expanded_word = word + suffix[: min(len(suffix), remaining + 2)]
                    remaining -= len(expanded_word) - len(word)
                    result_words.append(expanded_word)
                else:
                    result_words.append(word)
            else:
                result_words.append(word)

        result = " ".join(result_words)

        # Add trailing padding if still needed
        if len(result) < len(text) + chars_needed:
            pad_needed = (len(text) + chars_needed) - len(result)
            result += " " + "Xx" * ((pad_needed + 1) // 2)
            result = result[: len(text) + chars_needed]

        return result

    def _expand_french_style(self, text: str, chars_needed: int) -> str:
        """Expand text with French-like patterns.

        French often uses article modifiers and accented characters.
        """
        # Add articles and conjunctions
        words = text.split()
        result_words = []

        articles = ["le", "la", "de", "du", "des"]
        remaining = chars_needed

        for i, word in enumerate(words):
            if remaining > 3 and self._random.random() > 0.5:
                article = self._random.choice(articles)
                result_words.append(article)
                remaining -= len(article) + 1
            result_words.append(word)

        result = " ".join(result_words)

        # Add accents
        accent_map = {"e": "é", "a": "à", "u": "ù"}
        chars = list(result)
        for i, c in enumerate(chars):
            if c.lower() in accent_map and self._random.random() > 0.7:
                chars[i] = accent_map[c.lower()]
        result = "".join(chars)

        # Pad if needed
        if len(result) < len(text) + chars_needed:
            pad_needed = (len(text) + chars_needed) - len(result)
            result += " " + "…" * (pad_needed // 1)

        return result[: len(text) + chars_needed]

    def _expand_spanish_style(self, text: str, chars_needed: int) -> str:
        """Expand text with Spanish-like patterns.

        Spanish uses inverted punctuation and tends to be verbose.
        """
        words = text.split()
        result_words = []

        connectors = ["de", "el", "la", "los", "las"]
        remaining = chars_needed

        for word in words:
            result_words.append(word)
            if remaining > 3 and self._random.random() > 0.6:
                connector = self._random.choice(connectors)
                result_words.append(connector)
                remaining -= len(connector) + 1

        result = " ".join(result_words)

        # Pad if needed
        if len(result) < len(text) + chars_needed:
            pad_needed = (len(text) + chars_needed) - len(result)
            result += " " + "x" * pad_needed

        return result[: len(text) + chars_needed]

    def _expand_generic(self, text: str, chars_needed: int) -> str:
        """Generic text expansion with padding."""
        # Add word-like padding
        padding_words = []
        remaining = chars_needed

        while remaining > 0:
            word_len = min(self._random.randint(2, 6), remaining)
            word = "".join(
                self._random.choice(string.ascii_lowercase) for _ in range(word_len)
            )
            padding_words.append(word)
            remaining -= word_len + 1  # +1 for space

        if padding_words:
            return text + " " + " ".join(padding_words)
        return text

    def _estimate_visual_width(self, text: str) -> int:
        """Estimate the visual width of text in relative units.

        Uses character width estimates to approximate rendered width.
        Assumes 12pt font size baseline.
        """
        width = 0
        for char in text:
            if ord(char) > 0x3000:  # CJK range
                width += CJK_CHAR_WIDTH
            else:
                width += CHAR_WIDTH_ESTIMATES.get(char, 60)  # Default to 60

        # Convert to approximate pixels at 12pt
        return int(width * 0.12)


def simulate_german_expansion(text: str) -> ExpansionResult:
    """Convenience function to simulate German text expansion."""
    return TextExpander(seed=42).expand(text, "de")


def simulate_french_expansion(text: str) -> ExpansionResult:
    """Convenience function to simulate French text expansion."""
    return TextExpander(seed=42).expand(text, "fr")


def simulate_spanish_expansion(text: str) -> ExpansionResult:
    """Convenience function to simulate Spanish text expansion."""
    return TextExpander(seed=42).expand(text, "es")


def simulate_japanese_expansion(text: str) -> ExpansionResult:
    """Convenience function to simulate Japanese text behavior.

    Note: Japanese text is often shorter character-wise but may need
    more vertical space due to character complexity.
    """
    return TextExpander(seed=42).expand(text, "ja")


class LayoutFlexibilityTester:
    """Tests UI layouts for text expansion tolerance.

    Analyzes UI elements to identify potential layout issues when
    text is translated to languages with longer strings.
    """

    def __init__(
        self,
        languages: Optional[List[str]] = None,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize the layout tester.

        Args:
            languages: List of languages to test against
            seed: Random seed for reproducible results
        """
        self._languages = languages or ["de", "fr", "es", "ja"]
        self._expander = TextExpander(seed=seed)
        self._results: List[LayoutTestResult] = []

    def test_element(
        self,
        element_id: str,
        text: str,
        max_width: int,
        allow_wrapping: bool = False,
        allow_truncation: bool = False,
    ) -> LayoutTestResult:
        """Test a single UI element for layout flexibility.

        Args:
            element_id: Identifier for the UI element
            text: Current English text
            max_width: Maximum available width in pixels
            allow_wrapping: Whether text can wrap to multiple lines
            allow_truncation: Whether text can be truncated with ellipsis

        Returns:
            LayoutTestResult with findings
        """
        result = LayoutTestResult(
            element_id=element_id,
            original_text=text,
            expanded_texts={},
            max_width_available=max_width,
        )

        for lang in self._languages:
            expanded = self._expander.expand(text, lang)
            result.expanded_texts[lang] = expanded

            # Check for width overflow
            if expanded.visual_width_estimate > max_width:
                overflow = expanded.visual_width_estimate - max_width
                overflow_pct = (overflow / max_width) * 100

                if not allow_wrapping and not allow_truncation:
                    if overflow_pct > 50:
                        result.add_issue(
                            f"[{lang.upper()}] Text overflows by {overflow_pct:.0f}% "
                            f"({overflow}px). Requires layout redesign.",
                            severity="high",
                        )
                    elif overflow_pct > 25:
                        result.add_issue(
                            f"[{lang.upper()}] Text overflows by {overflow_pct:.0f}% "
                            f"({overflow}px). Consider wider container.",
                            severity="medium",
                        )
                    else:
                        result.add_issue(
                            f"[{lang.upper()}] Minor overflow: {overflow_pct:.0f}% "
                            f"({overflow}px).",
                            severity="low",
                        )
                elif allow_truncation:
                    if overflow_pct > 30:
                        result.add_issue(
                            f"[{lang.upper()}] Significant truncation expected: "
                            f"{overflow_pct:.0f}% of text may be hidden.",
                            severity="medium",
                        )

        self._results.append(result)
        return result

    def get_summary(self) -> Dict[str, any]:
        """Get summary of all test results."""
        severity_counts = {"none": 0, "low": 0, "medium": 0, "high": 0, "critical": 0}
        for result in self._results:
            severity_counts[result.severity] += 1

        return {
            "total_elements_tested": len(self._results),
            "elements_with_issues": sum(
                1 for r in self._results if r.severity != "none"
            ),
            "severity_breakdown": severity_counts,
            "languages_tested": self._languages,
            "worst_elements": [
                {
                    "element_id": r.element_id,
                    "severity": r.severity,
                    "issues": r.issues_found[:3],
                }
                for r in sorted(
                    self._results,
                    key=lambda x: ["none", "low", "medium", "high", "critical"].index(
                        x.severity
                    ),
                    reverse=True,
                )[:10]
            ],
        }

    def get_all_results(self) -> List[LayoutTestResult]:
        """Get all test results."""
        return list(self._results)

    def clear_results(self) -> None:
        """Clear all stored results."""
        self._results.clear()

"""Localization system for Kaiju Guardians.

This module provides comprehensive internationalization (i18n) support including:
- String translation loading and retrieval
- Language switching at runtime
- Text expansion simulation for layout testing
- Font fallback management for multi-language support
- Pluralization rules
"""

from __future__ import annotations

from .font_manager import (
    FontManager,
    FontStack,
    FontWeight,
    get_font_for_language,
)
from .localization_manager import (
    LocalizationError,
    LocalizationManager,
    get_available_languages,
    get_current_language,
    get_text,
    set_language,
)
from .text_expander import (
    ExpansionProfile,
    TextExpander,
    simulate_french_expansion,
    simulate_german_expansion,
    simulate_japanese_expansion,
    simulate_spanish_expansion,
)

__all__ = [
    # Core localization
    "LocalizationManager",
    "get_text",
    "set_language",
    "get_current_language",
    "get_available_languages",
    "LocalizationError",
    # Text expansion
    "TextExpander",
    "ExpansionProfile",
    "simulate_german_expansion",
    "simulate_french_expansion",
    "simulate_spanish_expansion",
    "simulate_japanese_expansion",
    # Font management
    "FontManager",
    "FontStack",
    "FontWeight",
    "get_font_for_language",
]

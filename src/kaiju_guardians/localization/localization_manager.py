"""Core localization manager for string translation and language switching.

This module provides the main localization infrastructure including:
- Loading translations from JSON files
- String lookup with fallback to source language
- Runtime language switching
- Interpolation of dynamic values
- Pluralization support

Example:
    >>> from kaiju_guardians.localization import LocalizationManager, get_text
    >>> manager = LocalizationManager.get_instance()
    >>> manager.set_language("de")
    >>> print(get_text("settings_c7f73bb5"))
    Einstellungen
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_LOCALIZATION_PATH = PROJECT_ROOT / "assets" / "data" / "localization"


class LocalizationError(Exception):
    """Base exception for localization-related errors."""

    pass


class MissingTranslationError(LocalizationError):
    """Raised when a translation key is not found."""

    pass


class InvalidLanguageError(LocalizationError):
    """Raised when an unsupported language is requested."""

    pass


class PluralCategory(Enum):
    """Unicode CLDR plural categories."""

    ZERO = "zero"
    ONE = "one"
    TWO = "two"
    FEW = "few"
    MANY = "many"
    OTHER = "other"


@dataclass
class TranslationEntry:
    """A single translation entry with metadata."""

    key: str
    text: str
    language: str
    source_file: Optional[str] = None
    last_updated: Optional[str] = None

    def __post_init__(self) -> None:
        if not self.key:
            raise ValueError("Translation key cannot be empty")


@dataclass
class LanguageInfo:
    """Information about a supported language."""

    code: str
    name: str
    native_name: str
    text_direction: str = "ltr"  # ltr or rtl
    plural_rules: str = "western"  # western, east_asian, arabic, etc.
    requires_special_font: bool = False
    font_families: List[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> LanguageInfo:
        return cls(
            code=data.get("code", ""),
            name=data.get("name", ""),
            native_name=data.get("native_name", ""),
            text_direction=data.get("text_direction", "ltr"),
            plural_rules=data.get("plural_rules", "western"),
            requires_special_font=data.get("requires_special_font", False),
            font_families=data.get("font_families", []),
        )


# Default language configurations
DEFAULT_LANGUAGES: Dict[str, LanguageInfo] = {
    "en": LanguageInfo(
        code="en",
        name="English",
        native_name="English",
        plural_rules="western",
        font_families=["Roboto", "Arial", "sans-serif"],
    ),
    "es": LanguageInfo(
        code="es",
        name="Spanish",
        native_name="Español",
        plural_rules="western",
        font_families=["Roboto", "Arial", "sans-serif"],
    ),
    "fr": LanguageInfo(
        code="fr",
        name="French",
        native_name="Français",
        plural_rules="western",
        font_families=["Roboto", "Arial", "sans-serif"],
    ),
    "de": LanguageInfo(
        code="de",
        name="German",
        native_name="Deutsch",
        plural_rules="western",
        font_families=["Roboto", "Arial", "sans-serif"],
    ),
    "ja": LanguageInfo(
        code="ja",
        name="Japanese",
        native_name="日本語",
        plural_rules="east_asian",
        requires_special_font=True,
        font_families=["Noto Sans JP", "Hiragino Sans", "Yu Gothic", "sans-serif"],
    ),
}


class LocalizationManager:
    """Main localization manager singleton.

    Handles loading, caching, and retrieval of localized strings.
    Supports dynamic language switching and fallback mechanisms.

    Attributes:
        source_language: The source/default language code (typically 'en')
        current_language: The currently active language code
        translations: Cached translations per language
        listeners: Callbacks invoked on language change
    """

    _instance: Optional[LocalizationManager] = None

    def __init__(
        self,
        localization_path: Optional[Path] = None,
        source_language: str = "en",
    ) -> None:
        """Initialize the localization manager.

        Args:
            localization_path: Path to the localization data directory
            source_language: The source language code for fallback
        """
        self._localization_path = localization_path or DEFAULT_LOCALIZATION_PATH
        self._source_language = source_language
        self._current_language = source_language
        self._translations: Dict[str, Dict[str, str]] = {}
        self._languages: Dict[str, LanguageInfo] = dict(DEFAULT_LANGUAGES)
        self._listeners: List[Callable[[str, str], None]] = []
        self._missing_keys: Dict[str, set] = {}  # Track missing keys per language
        self._load_catalog()
        self._load_language(source_language)

    @classmethod
    def get_instance(cls) -> LocalizationManager:
        """Get or create the singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton instance (for testing)."""
        cls._instance = None

    def _load_catalog(self) -> None:
        """Load the UI catalog with string metadata."""
        catalog_path = self._localization_path / "ui_catalog.json"
        if not catalog_path.exists():
            logger.warning(f"Catalog not found: {catalog_path}")
            return

        try:
            with open(catalog_path, encoding="utf-8") as f:
                catalog = json.load(f)

            # Extract available languages
            for lang_code in catalog.get("languages", []):
                if lang_code not in self._languages:
                    self._languages[lang_code] = LanguageInfo(
                        code=lang_code,
                        name=lang_code.upper(),
                        native_name=lang_code.upper(),
                    )

            logger.info(
                f"Loaded catalog with {catalog.get('total_strings', 0)} strings"
            )

        except (json.JSONDecodeError, OSError) as e:
            logger.error(f"Failed to load catalog: {e}")

    def _load_language(self, language: str) -> bool:
        """Load translations for a specific language.

        Args:
            language: The language code to load

        Returns:
            True if loaded successfully, False otherwise
        """
        if language in self._translations:
            return True

        lang_file = self._localization_path / language / "ui_strings.json"
        if not lang_file.exists():
            logger.warning(f"Language file not found: {lang_file}")
            return False

        try:
            with open(lang_file, encoding="utf-8") as f:
                data = json.load(f)

            strings = data.get("strings", data)
            if isinstance(strings, dict):
                self._translations[language] = strings
                logger.info(f"Loaded {len(strings)} strings for '{language}'")
                return True

        except (json.JSONDecodeError, OSError) as e:
            logger.error(f"Failed to load language '{language}': {e}")

        return False

    @property
    def source_language(self) -> str:
        """Get the source language code."""
        return self._source_language

    @property
    def current_language(self) -> str:
        """Get the current language code."""
        return self._current_language

    def get_available_languages(self) -> List[LanguageInfo]:
        """Get list of available languages."""
        return [
            self._languages[code]
            for code in sorted(self._languages.keys())
            if (self._localization_path / code / "ui_strings.json").exists()
        ]

    def set_language(self, language: str) -> None:
        """Switch to a different language.

        Args:
            language: The language code to switch to

        Raises:
            InvalidLanguageError: If the language is not supported
        """
        if language == self._current_language:
            return

        # Try to load the language if not cached
        if language not in self._translations:
            if not self._load_language(language):
                raise InvalidLanguageError(f"Language '{language}' is not available")

        old_language = self._current_language
        self._current_language = language

        # Notify listeners
        for listener in self._listeners:
            try:
                listener(old_language, language)
            except Exception as e:
                logger.error(f"Language change listener error: {e}")

        logger.info(f"Language changed: {old_language} -> {language}")

    def add_language_change_listener(
        self, callback: Callable[[str, str], None]
    ) -> None:
        """Register a callback for language changes.

        Args:
            callback: Function called with (old_language, new_language)
        """
        if callback not in self._listeners:
            self._listeners.append(callback)

    def remove_language_change_listener(
        self, callback: Callable[[str, str], None]
    ) -> None:
        """Remove a language change callback."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def get_text(
        self,
        key: str,
        default: Optional[str] = None,
        **kwargs: Any,
    ) -> str:
        """Get a localized string by key.

        Args:
            key: The translation key
            default: Default value if key not found
            **kwargs: Values for interpolation

        Returns:
            The localized string with interpolated values
        """
        # Try current language
        text = self._translations.get(self._current_language, {}).get(key)

        # Fallback to source language
        if text is None or text.startswith("[TODO"):
            text = self._translations.get(self._source_language, {}).get(key)

        # Use default or key itself
        if text is None:
            self._track_missing_key(key)
            text = default if default is not None else key

        # Interpolate values
        if kwargs:
            text = self._interpolate(text, kwargs)

        return text

    def get_plural(
        self,
        key: str,
        count: int,
        **kwargs: Any,
    ) -> str:
        """Get a pluralized string.

        Looks for keys with suffixes: _zero, _one, _two, _few, _many, _other

        Args:
            key: Base translation key
            count: The count for pluralization
            **kwargs: Additional interpolation values

        Returns:
            The appropriately pluralized string
        """
        category = self._get_plural_category(count, self._current_language)
        plural_key = f"{key}_{category.value}"

        # Try the plural form
        text = self.get_text(plural_key, default=None, count=count, **kwargs)

        # Fallback to base key
        if text == plural_key:
            text = self.get_text(key, count=count, **kwargs)

        return text

    def _get_plural_category(self, count: int, language: str) -> PluralCategory:
        """Determine the plural category for a count in a language."""
        lang_info = self._languages.get(language)
        rules = lang_info.plural_rules if lang_info else "western"

        if rules == "east_asian":
            # Japanese, Chinese, Korean - no grammatical plurals
            return PluralCategory.OTHER

        # Western languages (English, German, French, Spanish, etc.)
        if count == 0:
            return PluralCategory.ZERO
        elif count == 1:
            return PluralCategory.ONE
        else:
            return PluralCategory.OTHER

    def _interpolate(self, text: str, values: Dict[str, Any]) -> str:
        """Interpolate values into a string.

        Supports {name} style placeholders.
        """
        try:
            return text.format(**values)
        except (KeyError, ValueError) as e:
            logger.warning(f"Interpolation error in '{text}': {e}")
            return text

    def _track_missing_key(self, key: str) -> None:
        """Track missing translation keys for reporting."""
        if self._current_language not in self._missing_keys:
            self._missing_keys[self._current_language] = set()
        self._missing_keys[self._current_language].add(key)

    def get_missing_keys(self, language: Optional[str] = None) -> Dict[str, set]:
        """Get tracked missing translation keys."""
        if language:
            return {language: self._missing_keys.get(language, set())}
        return dict(self._missing_keys)

    def get_language_info(self, language: str) -> Optional[LanguageInfo]:
        """Get information about a language."""
        return self._languages.get(language)

    def get_translation_stats(self) -> Dict[str, Any]:
        """Get statistics about translations."""
        stats = {
            "current_language": self._current_language,
            "source_language": self._source_language,
            "languages_loaded": list(self._translations.keys()),
            "languages_available": len(self.get_available_languages()),
            "strings_per_language": {},
            "missing_keys": {
                lang: len(keys) for lang, keys in self._missing_keys.items()
            },
        }

        for lang, strings in self._translations.items():
            total = len(strings)
            translated = sum(1 for v in strings.values() if not v.startswith("[TODO"))
            stats["strings_per_language"][lang] = {
                "total": total,
                "translated": translated,
                "percentage": round(translated / total * 100, 1) if total else 0,
            }

        return stats


# Module-level convenience functions
_manager: Optional[LocalizationManager] = None


def _get_manager() -> LocalizationManager:
    """Get the default manager instance."""
    global _manager
    if _manager is None:
        _manager = LocalizationManager.get_instance()
    return _manager


def get_text(key: str, default: Optional[str] = None, **kwargs: Any) -> str:
    """Get a localized string by key.

    Convenience function that uses the default manager.

    Args:
        key: The translation key
        default: Default value if key not found
        **kwargs: Values for interpolation

    Returns:
        The localized string
    """
    return _get_manager().get_text(key, default, **kwargs)


def set_language(language: str) -> None:
    """Set the current language.

    Args:
        language: The language code to switch to
    """
    _get_manager().set_language(language)


def get_current_language() -> str:
    """Get the current language code."""
    return _get_manager().current_language


def get_available_languages() -> List[LanguageInfo]:
    """Get list of available languages."""
    return _get_manager().get_available_languages()

"""Font management for multi-language support.

This module provides font stack management, language-specific font selection,
and fallback font handling for proper rendering of all supported languages.

Key features:
- Font stack definitions for each supported language
- Automatic fallback to system fonts
- Japanese/CJK font support
- Font weight and style management

Example:
    >>> from kaiju_guardians.localization.font_manager import FontManager
    >>> manager = FontManager()
    >>> font = manager.get_font_for_language("ja", size=24)
    >>> # Returns a font suitable for Japanese text
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]
FONTS_DIR = PROJECT_ROOT / "assets" / "fonts"


class FontWeight(Enum):
    """Standard font weights."""

    THIN = 100
    EXTRA_LIGHT = 200
    LIGHT = 300
    REGULAR = 400
    MEDIUM = 500
    SEMI_BOLD = 600
    BOLD = 700
    EXTRA_BOLD = 800
    BLACK = 900


class FontStyle(Enum):
    """Font styles."""

    NORMAL = "normal"
    ITALIC = "italic"
    OBLIQUE = "oblique"


@dataclass
class FontInfo:
    """Information about a font file."""

    family: str
    path: Path
    weight: FontWeight = FontWeight.REGULAR
    style: FontStyle = FontStyle.NORMAL
    supports_cjk: bool = False
    character_ranges: List[Tuple[int, int]] = field(default_factory=list)

    def exists(self) -> bool:
        """Check if the font file exists."""
        return self.path.exists()

    @property
    def filename(self) -> str:
        """Get the font filename."""
        return self.path.name


@dataclass
class FontStack:
    """A stack of fonts with fallback ordering.

    Represents a prioritized list of fonts to use, with the first
    available font being used and subsequent fonts as fallbacks.
    """

    name: str
    fonts: List[FontInfo]
    language_code: Optional[str] = None

    def get_first_available(self) -> Optional[FontInfo]:
        """Get the first available font in the stack."""
        for font in self.fonts:
            if font.exists():
                return font
        return None

    def get_all_available(self) -> List[FontInfo]:
        """Get all available fonts in order."""
        return [f for f in self.fonts if f.exists()]

    @property
    def is_empty(self) -> bool:
        """Check if no fonts are available."""
        return not any(f.exists() for f in self.fonts)


# Pre-defined font stacks for each language
LANGUAGE_FONT_STACKS: Dict[str, List[str]] = {
    # Latin languages - can share fonts
    "en": ["Roboto", "Inter", "Open Sans", "Arial", "Helvetica", "sans-serif"],
    "es": ["Roboto", "Inter", "Open Sans", "Arial", "Helvetica", "sans-serif"],
    "fr": ["Roboto", "Inter", "Open Sans", "Arial", "Helvetica", "sans-serif"],
    "de": ["Roboto", "Inter", "Open Sans", "Arial", "Helvetica", "sans-serif"],
    "it": ["Roboto", "Inter", "Open Sans", "Arial", "Helvetica", "sans-serif"],
    "pt": ["Roboto", "Inter", "Open Sans", "Arial", "Helvetica", "sans-serif"],
    # East Asian languages - need CJK fonts
    "ja": [
        "Noto Sans JP",
        "Noto Sans CJK JP",
        "Source Han Sans JP",
        "Hiragino Sans",
        "Meiryo",
        "Yu Gothic",
        "MS Gothic",
        "sans-serif",
    ],
    "ko": [
        "Noto Sans KR",
        "Noto Sans CJK KR",
        "Source Han Sans KR",
        "Malgun Gothic",
        "Apple SD Gothic Neo",
        "sans-serif",
    ],
    "zh": [
        "Noto Sans SC",
        "Noto Sans CJK SC",
        "Source Han Sans SC",
        "Microsoft YaHei",
        "PingFang SC",
        "sans-serif",
    ],
    "zh-TW": [
        "Noto Sans TC",
        "Noto Sans CJK TC",
        "Source Han Sans TC",
        "Microsoft JhengHei",
        "PingFang TC",
        "sans-serif",
    ],
    # RTL languages
    "ar": ["Noto Sans Arabic", "Amiri", "Tahoma", "Arial", "sans-serif"],
    "he": ["Noto Sans Hebrew", "David", "Arial Hebrew", "sans-serif"],
    # Cyrillic
    "ru": ["Roboto", "Noto Sans", "PT Sans", "Arial", "sans-serif"],
    # Thai
    "th": ["Noto Sans Thai", "Tahoma", "sans-serif"],
}

# Character ranges for detecting script requirements
SCRIPT_RANGES = {
    "hiragana": (0x3040, 0x309F),
    "katakana": (0x30A0, 0x30FF),
    "cjk_unified": (0x4E00, 0x9FFF),
    "cjk_ext_a": (0x3400, 0x4DBF),
    "hangul": (0xAC00, 0xD7AF),
    "arabic": (0x0600, 0x06FF),
    "hebrew": (0x0590, 0x05FF),
    "cyrillic": (0x0400, 0x04FF),
    "thai": (0x0E00, 0x0E7F),
    "latin_extended": (0x0100, 0x024F),
}


class FontManager:
    """Manages fonts for multi-language rendering.

    Provides font selection based on language and text content,
    handles fallbacks, and caches loaded fonts for performance.
    """

    def __init__(
        self,
        fonts_dir: Optional[Path] = None,
        default_size: int = 16,
        default_weight: FontWeight = FontWeight.REGULAR,
    ) -> None:
        """Initialize the font manager.

        Args:
            fonts_dir: Directory containing font files
            default_size: Default font size in points
            default_weight: Default font weight
        """
        self._fonts_dir = fonts_dir or FONTS_DIR
        self._default_size = default_size
        self._default_weight = default_weight
        self._font_stacks: Dict[str, FontStack] = {}
        self._loaded_fonts: Dict[str, Any] = {}
        self._font_inventory: List[FontInfo] = []

        self._scan_fonts()
        self._build_font_stacks()

    def _scan_fonts(self) -> None:
        """Scan the fonts directory for available fonts."""
        if not self._fonts_dir.exists():
            logger.warning(f"Fonts directory not found: {self._fonts_dir}")
            return

        font_extensions = {".ttf", ".otf", ".woff", ".woff2"}

        for path in self._fonts_dir.rglob("*"):
            if path.suffix.lower() in font_extensions:
                font_info = self._parse_font_info(path)
                if font_info:
                    self._font_inventory.append(font_info)

        logger.info(f"Scanned {len(self._font_inventory)} fonts from {self._fonts_dir}")

    def _parse_font_info(self, path: Path) -> Optional[FontInfo]:
        """Parse font information from a font file path.

        Extracts family, weight, and style from filename conventions.
        """
        name = path.stem.lower()

        # Detect weight from filename
        weight = FontWeight.REGULAR
        for w in FontWeight:
            if w.name.lower().replace("_", "") in name:
                weight = w
                break
            if f"-{w.value}" in name or f"_{w.value}" in name:
                weight = w
                break

        # Detect style
        style = FontStyle.NORMAL
        if "italic" in name or "oblique" in name:
            style = FontStyle.ITALIC if "italic" in name else FontStyle.OBLIQUE

        # Detect CJK support from name
        supports_cjk = any(
            kw in name for kw in ["cjk", "jp", "kr", "sc", "tc", "noto", "source han"]
        )

        # Extract family name (simplified)
        family_parts = []
        for part in path.stem.split("-")[0].split("_"):
            if part.lower() not in ["regular", "bold", "italic", "light", "medium"]:
                family_parts.append(part)
        family = " ".join(family_parts) if family_parts else path.stem

        return FontInfo(
            family=family,
            path=path,
            weight=weight,
            style=style,
            supports_cjk=supports_cjk,
        )

    def _build_font_stacks(self) -> None:
        """Build font stacks for each supported language."""
        for lang_code, font_names in LANGUAGE_FONT_STACKS.items():
            fonts = []

            for font_name in font_names:
                if font_name == "sans-serif":
                    # System fallback
                    continue

                # Find matching fonts in inventory
                matching = [
                    f
                    for f in self._font_inventory
                    if font_name.lower() in f.family.lower()
                ]
                fonts.extend(matching)

            self._font_stacks[lang_code] = FontStack(
                name=f"{lang_code}_stack",
                fonts=fonts,
                language_code=lang_code,
            )

    def get_font_stack(self, language: str) -> FontStack:
        """Get the font stack for a language.

        Args:
            language: Language code (e.g., 'ja', 'en')

        Returns:
            FontStack for the language, or English fallback
        """
        if language in self._font_stacks:
            return self._font_stacks[language]

        # Fallback to base language (e.g., 'zh-TW' -> 'zh')
        base_lang = language.split("-")[0]
        if base_lang in self._font_stacks:
            return self._font_stacks[base_lang]

        # Final fallback to English
        return self._font_stacks.get("en", FontStack("fallback", []))

    def get_font_for_language(
        self,
        language: str,
        size: Optional[int] = None,
        weight: Optional[FontWeight] = None,
        style: FontStyle = FontStyle.NORMAL,
    ) -> Optional[FontInfo]:
        """Get the best available font for a language.

        Args:
            language: Language code
            size: Font size (for caching key)
            weight: Desired font weight
            style: Desired font style

        Returns:
            FontInfo for the best available font, or None
        """
        stack = self.get_font_stack(language)
        target_weight = weight or self._default_weight

        # Find best match considering weight and style
        available = stack.get_all_available()

        if not available:
            return None

        # Score fonts by how well they match requirements
        def score_font(f: FontInfo) -> int:
            score = 0
            # Weight match
            weight_diff = abs(f.weight.value - target_weight.value)
            score -= weight_diff // 100
            # Style match
            if f.style == style:
                score += 10
            return score

        best = max(available, key=score_font)
        return best

    def get_font_for_text(
        self,
        text: str,
        preferred_language: Optional[str] = None,
    ) -> Optional[FontInfo]:
        """Get an appropriate font for specific text content.

        Analyzes the text to determine script requirements and
        returns a suitable font.

        Args:
            text: The text to render
            preferred_language: Preferred language if known

        Returns:
            FontInfo for a suitable font
        """
        # Detect script from text
        detected = self._detect_script(text)

        if detected:
            script_language_map = {
                "hiragana": "ja",
                "katakana": "ja",
                "hangul": "ko",
                "arabic": "ar",
                "hebrew": "he",
                "cyrillic": "ru",
                "thai": "th",
            }
            if detected in script_language_map:
                return self.get_font_for_language(script_language_map[detected])
            if detected in ("cjk_unified", "cjk_ext_a"):
                # CJK - use preferred language or default to Japanese
                lang = (
                    preferred_language
                    if preferred_language in ("ja", "ko", "zh")
                    else "ja"
                )
                return self.get_font_for_language(lang)

        # Use preferred language or English
        return self.get_font_for_language(preferred_language or "en")

    def _detect_script(self, text: str) -> Optional[str]:
        """Detect the primary script used in text."""
        script_counts: Dict[str, int] = {}

        for char in text:
            code = ord(char)
            for script, (start, end) in SCRIPT_RANGES.items():
                if start <= code <= end:
                    script_counts[script] = script_counts.get(script, 0) + 1
                    break

        if script_counts:
            return max(script_counts, key=script_counts.get)
        return None

    def get_required_fonts(self) -> Dict[str, List[str]]:
        """Get list of required fonts per language.

        Returns fonts that should be included for each language.
        """
        required = {}
        for lang_code, font_names in LANGUAGE_FONT_STACKS.items():
            required[lang_code] = [name for name in font_names if name != "sans-serif"][
                :3
            ]  # Top 3 preferred fonts
        return required

    def get_missing_fonts(self) -> Dict[str, List[str]]:
        """Get fonts that are needed but not available.

        Returns:
            Dict mapping language code to list of missing font names
        """
        missing = {}
        for lang_code, stack in self._font_stacks.items():
            expected = LANGUAGE_FONT_STACKS.get(lang_code, [])[:3]
            found = {f.family for f in stack.get_all_available()}
            missing_names = [
                name
                for name in expected
                if name != "sans-serif"
                and not any(name.lower() in f.lower() for f in found)
            ]
            if missing_names:
                missing[lang_code] = missing_names
        return missing

    def get_font_coverage_report(self) -> Dict[str, Any]:
        """Generate a report on font coverage for all languages."""
        report = {
            "fonts_directory": str(self._fonts_dir),
            "fonts_found": len(self._font_inventory),
            "languages_configured": len(self._font_stacks),
            "per_language": {},
            "missing_fonts": self.get_missing_fonts(),
            "recommendations": [],
        }

        for lang_code, stack in self._font_stacks.items():
            available = stack.get_all_available()
            expected = LANGUAGE_FONT_STACKS.get(lang_code, [])

            report["per_language"][lang_code] = {
                "fonts_available": len(available),
                "fonts_configured": len(expected),
                "coverage": (len(available) / len(expected) * 100 if expected else 100),
                "available_fonts": [f.family for f in available],
            }

        # Generate recommendations
        missing = report["missing_fonts"]
        if missing:
            for lang, fonts in missing.items():
                for font in fonts:
                    report["recommendations"].append(
                        {
                            "language": lang,
                            "action": f"Install {font} font",
                            "priority": (
                                "HIGH" if lang in ("ja", "ko", "zh") else "MEDIUM"
                            ),
                            "source": f"https://fonts.google.com/?query={font.replace(' ', '+')}",
                        }
                    )

        return report


# Convenience function
def get_font_for_language(
    language: str,
    size: int = 16,
    weight: FontWeight = FontWeight.REGULAR,
) -> Optional[FontInfo]:
    """Get a font suitable for the given language.

    Convenience function using the global FontManager.
    """
    manager = FontManager()
    return manager.get_font_for_language(language, size, weight)

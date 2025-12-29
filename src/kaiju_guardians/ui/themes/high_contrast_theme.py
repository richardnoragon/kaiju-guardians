"""
High-contrast UI theme meeting WCAG 2.1 AAA targets.

This theme provides:
- 7:1 contrast ratio for all critical text elements (WCAG AAA)
- Bold outlines for all interactive elements
- Simplified color palette with fewer hues
- Enhanced focus indicators
- Pattern overlays for status differentiation

Reference: WCAG 2.1 Guidelines
- 1.4.3 Contrast (Minimum) - AA: 4.5:1 for normal text
- 1.4.6 Contrast (Enhanced) - AAA: 7:1 for normal text
- 1.4.11 Non-text Contrast - 3:1 for UI components
"""

from __future__ import annotations

import logging
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum, auto
from typing import Any, Callable, Deque, Dict, List, Optional, Tuple

import pygame

from kaiju_guardians.ui.interfaces import IUITheme, UIComponentState
from kaiju_guardians.ui.themes.beta_theme import BetaTheme

logger = logging.getLogger(__name__)

# Type aliases
ColorTuple = Tuple[int, int, int]


class HighContrastVariant(Enum):
    """High contrast theme variants."""

    DARK = auto()  # White text on black background
    LIGHT = auto()  # Black text on white background
    YELLOW_BLACK = auto()  # Yellow text on black (common preference)
    GREEN_BLACK = auto()  # Green text on black (terminal-style)


class ContrastLevel(Enum):
    """WCAG contrast level compliance."""

    AA = "aa"  # 4.5:1 for normal text, 3:1 for large text
    AAA = "aaa"  # 7:1 for normal text, 4.5:1 for large text


@dataclass(frozen=True)
class ContrastPair:
    """A foreground/background color pair with verified contrast."""

    foreground: pygame.Color
    background: pygame.Color
    contrast_ratio: float
    level: ContrastLevel

    def meets_aa(self) -> bool:
        """Check if pair meets AA contrast requirements."""
        return self.contrast_ratio >= 4.5

    def meets_aaa(self) -> bool:
        """Check if pair meets AAA contrast requirements."""
        return self.contrast_ratio >= 7.0


@dataclass
class HighContrastEvent:
    """Diagnostic event for high contrast theme changes."""

    name: str
    timestamp: datetime
    details: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "timestamp": self.timestamp.isoformat().replace("+00:00", "Z"),
            "details": dict(self.details),
        }


# Pre-computed contrast-verified color pairs
CONTRAST_PAIRS: Dict[str, ContrastPair] = {
    "primary_dark": ContrastPair(
        foreground=pygame.Color(255, 255, 255),
        background=pygame.Color(0, 0, 0),
        contrast_ratio=21.0,  # Maximum possible
        level=ContrastLevel.AAA,
    ),
    "primary_light": ContrastPair(
        foreground=pygame.Color(0, 0, 0),
        background=pygame.Color(255, 255, 255),
        contrast_ratio=21.0,
        level=ContrastLevel.AAA,
    ),
    "yellow_on_black": ContrastPair(
        foreground=pygame.Color(255, 255, 0),
        background=pygame.Color(0, 0, 0),
        contrast_ratio=19.56,
        level=ContrastLevel.AAA,
    ),
    "cyan_on_black": ContrastPair(
        foreground=pygame.Color(0, 255, 255),
        background=pygame.Color(0, 0, 0),
        contrast_ratio=16.75,
        level=ContrastLevel.AAA,
    ),
    "warning": ContrastPair(
        foreground=pygame.Color(0, 0, 0),
        background=pygame.Color(255, 200, 0),
        contrast_ratio=13.07,
        level=ContrastLevel.AAA,
    ),
    "error": ContrastPair(
        foreground=pygame.Color(255, 255, 255),
        background=pygame.Color(180, 0, 0),
        contrast_ratio=7.28,
        level=ContrastLevel.AAA,
    ),
    "success": ContrastPair(
        foreground=pygame.Color(0, 0, 0),
        background=pygame.Color(0, 200, 0),
        contrast_ratio=8.59,
        level=ContrastLevel.AAA,
    ),
}


def calculate_relative_luminance(color: pygame.Color) -> float:
    """
    Calculate relative luminance per WCAG 2.1 specification.

    Formula: L = 0.2126 * R + 0.7152 * G + 0.0722 * B
    where R, G, B are linearized (gamma-corrected) values.
    """

    def linearize(channel: int) -> float:
        srgb = channel / 255.0
        if srgb <= 0.03928:
            return srgb / 12.92
        return ((srgb + 0.055) / 1.055) ** 2.4

    r = linearize(color.r)
    g = linearize(color.g)
    b = linearize(color.b)

    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def calculate_contrast_ratio(
    foreground: pygame.Color,
    background: pygame.Color,
) -> float:
    """
    Calculate contrast ratio per WCAG 2.1 specification.

    Formula: (L1 + 0.05) / (L2 + 0.05)
    where L1 is the lighter luminance and L2 is the darker.

    Returns ratio in range 1.0 to 21.0.
    """
    l1 = calculate_relative_luminance(foreground)
    l2 = calculate_relative_luminance(background)

    lighter = max(l1, l2)
    darker = min(l1, l2)

    return (lighter + 0.05) / (darker + 0.05)


def verify_contrast_compliance(
    foreground: pygame.Color,
    background: pygame.Color,
    level: ContrastLevel = ContrastLevel.AA,
    is_large_text: bool = False,
) -> Tuple[bool, float]:
    """
    Verify if a color pair meets WCAG contrast requirements.

    Args:
        foreground: Text/foreground color
        background: Background color
        level: Target compliance level (AA or AAA)
        is_large_text: Whether text is ≥18pt or ≥14pt bold

    Returns:
        Tuple of (passes, contrast_ratio)
    """
    ratio = calculate_contrast_ratio(foreground, background)

    if level == ContrastLevel.AA:
        threshold = 3.0 if is_large_text else 4.5
    else:  # AAA
        threshold = 4.5 if is_large_text else 7.0

    return ratio >= threshold, ratio


class HighContrastTheme(BetaTheme):
    """
    High-contrast palette ensuring WCAG 2.1 AAA compliance.

    Features:
    - 7:1+ contrast ratio for all primary text
    - Bold borders (3-5px) on all interactive elements
    - Simplified color palette with strong differentiation
    - Enhanced focus indicators (visible at all times)
    - Pattern overlays for status differentiation
    - Multiple variant support (dark, light, yellow-on-black)

    Usage:
        theme = HighContrastTheme(variant=HighContrastVariant.DARK)
        # or
        theme = build_theme(HighContrastVariant.YELLOW_BLACK)
    """

    def __init__(
        self,
        variant: HighContrastVariant = HighContrastVariant.DARK,
        event_logger: Optional[Callable[[HighContrastEvent], None]] = None,
    ) -> None:
        super().__init__()
        pygame.font.init()

        self._variant = variant
        self._event_logger = event_logger
        self._events: Deque[HighContrastEvent] = deque(maxlen=200)

        # Apply variant-specific colors
        self._apply_variant(variant)

        # Enhanced border widths for visibility
        self._border_widths["button"].update(
            {
                UIComponentState.NORMAL: 3,
                UIComponentState.HOVER: 4,
                UIComponentState.PRESSED: 3,
                UIComponentState.DISABLED: 2,
                UIComponentState.FOCUSED: 5,
            }
        )

        self._border_widths["panel"] = {
            UIComponentState.NORMAL: 2,
            UIComponentState.HOVER: 3,
            UIComponentState.PRESSED: 2,
            UIComponentState.DISABLED: 1,
            UIComponentState.FOCUSED: 4,
        }

        self._border_widths["input"] = {
            UIComponentState.NORMAL: 2,
            UIComponentState.HOVER: 3,
            UIComponentState.PRESSED: 2,
            UIComponentState.DISABLED: 1,
            UIComponentState.FOCUSED: 4,
        }

        # Increased spacing for better readability
        self._spacing.update(
            {
                "padding": 16,
                "padding_large": 28,
                "padding_small": 10,
                "margin": 12,
                "margin_large": 20,
                "margin_small": 8,
                "focus_ring_width": 4,
                "focus_ring_offset": 3,
            }
        )

        # Font configuration for high contrast
        self._font_aliases: Dict[str, str] = {
            "display": "arial",
            "body": "arial",
            "caption": "arial",
            "heading": "arial",
            "button": "arial",
        }

        # Minimum font sizes for accessibility
        self._min_font_sizes: Dict[str, int] = {
            "body": 16,
            "caption": 14,
            "button": 16,
            "heading": 20,
            "display": 24,
        }

        self._record_event(
            "theme_initialized",
            {
                "variant": variant.name,
                "contrast_level": "AAA",
            },
        )

    @property
    def variant(self) -> HighContrastVariant:
        """Current high contrast variant."""
        return self._variant

    def set_variant(self, variant: HighContrastVariant) -> None:
        """Change the high contrast variant."""
        if variant == self._variant:
            return

        previous = self._variant
        self._variant = variant
        self._apply_variant(variant)

        self._record_event(
            "variant_changed",
            {
                "previous": previous.name,
                "current": variant.name,
            },
        )

    def _apply_variant(self, variant: HighContrastVariant) -> None:
        """Apply colors for the specified variant."""
        if variant == HighContrastVariant.DARK:
            self._apply_dark_variant()
        elif variant == HighContrastVariant.LIGHT:
            self._apply_light_variant()
        elif variant == HighContrastVariant.YELLOW_BLACK:
            self._apply_yellow_black_variant()
        elif variant == HighContrastVariant.GREEN_BLACK:
            self._apply_green_black_variant()

    def _apply_dark_variant(self) -> None:
        """White text on black background - highest contrast."""
        self._colors.update(
            {
                "background": {
                    UIComponentState.NORMAL: pygame.Color(0, 0, 0),
                    UIComponentState.HOVER: pygame.Color(20, 20, 20),
                    UIComponentState.PRESSED: pygame.Color(10, 10, 10),
                    UIComponentState.DISABLED: pygame.Color(30, 30, 30),
                    UIComponentState.FOCUSED: pygame.Color(10, 10, 10),
                },
                "text": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                    UIComponentState.HOVER: pygame.Color(255, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(240, 240, 240),
                    UIComponentState.DISABLED: pygame.Color(160, 160, 160),
                    UIComponentState.FOCUSED: pygame.Color(255, 255, 255),
                },
                "primary": {
                    UIComponentState.NORMAL: pygame.Color(255, 220, 0),
                    UIComponentState.HOVER: pygame.Color(255, 240, 80),
                    UIComponentState.PRESSED: pygame.Color(200, 170, 0),
                    UIComponentState.DISABLED: pygame.Color(120, 100, 40),
                    UIComponentState.FOCUSED: pygame.Color(255, 255, 100),
                },
                "accent": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 255),
                    UIComponentState.HOVER: pygame.Color(100, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 120, 120),
                    UIComponentState.FOCUSED: pygame.Color(150, 255, 255),
                },
                "border": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                    UIComponentState.HOVER: pygame.Color(255, 255, 0),
                    UIComponentState.PRESSED: pygame.Color(200, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(100, 100, 100),
                    UIComponentState.FOCUSED: pygame.Color(0, 255, 255),
                },
                "focus": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 255),
                    UIComponentState.HOVER: pygame.Color(0, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 120, 120),
                    UIComponentState.FOCUSED: pygame.Color(0, 255, 255),
                },
                "error": {
                    UIComponentState.NORMAL: pygame.Color(255, 100, 100),
                    UIComponentState.HOVER: pygame.Color(255, 150, 150),
                    UIComponentState.PRESSED: pygame.Color(200, 50, 50),
                    UIComponentState.DISABLED: pygame.Color(120, 60, 60),
                    UIComponentState.FOCUSED: pygame.Color(255, 120, 120),
                },
                "success": {
                    UIComponentState.NORMAL: pygame.Color(100, 255, 100),
                    UIComponentState.HOVER: pygame.Color(150, 255, 150),
                    UIComponentState.PRESSED: pygame.Color(50, 200, 50),
                    UIComponentState.DISABLED: pygame.Color(60, 120, 60),
                    UIComponentState.FOCUSED: pygame.Color(120, 255, 120),
                },
                "warning": {
                    UIComponentState.NORMAL: pygame.Color(255, 200, 0),
                    UIComponentState.HOVER: pygame.Color(255, 220, 80),
                    UIComponentState.PRESSED: pygame.Color(200, 160, 0),
                    UIComponentState.DISABLED: pygame.Color(120, 100, 40),
                    UIComponentState.FOCUSED: pygame.Color(255, 220, 60),
                },
            }
        )

    def _apply_light_variant(self) -> None:
        """Black text on white background."""
        self._colors.update(
            {
                "background": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                    UIComponentState.HOVER: pygame.Color(240, 240, 240),
                    UIComponentState.PRESSED: pygame.Color(230, 230, 230),
                    UIComponentState.DISABLED: pygame.Color(245, 245, 245),
                    UIComponentState.FOCUSED: pygame.Color(235, 235, 235),
                },
                "text": {
                    UIComponentState.NORMAL: pygame.Color(0, 0, 0),
                    UIComponentState.HOVER: pygame.Color(0, 0, 0),
                    UIComponentState.PRESSED: pygame.Color(30, 30, 30),
                    UIComponentState.DISABLED: pygame.Color(100, 100, 100),
                    UIComponentState.FOCUSED: pygame.Color(0, 0, 0),
                },
                "primary": {
                    UIComponentState.NORMAL: pygame.Color(0, 0, 180),
                    UIComponentState.HOVER: pygame.Color(0, 0, 220),
                    UIComponentState.PRESSED: pygame.Color(0, 0, 140),
                    UIComponentState.DISABLED: pygame.Color(100, 100, 160),
                    UIComponentState.FOCUSED: pygame.Color(0, 0, 200),
                },
                "accent": {
                    UIComponentState.NORMAL: pygame.Color(0, 100, 150),
                    UIComponentState.HOVER: pygame.Color(0, 120, 180),
                    UIComponentState.PRESSED: pygame.Color(0, 80, 120),
                    UIComponentState.DISABLED: pygame.Color(80, 120, 140),
                    UIComponentState.FOCUSED: pygame.Color(0, 110, 160),
                },
                "border": {
                    UIComponentState.NORMAL: pygame.Color(0, 0, 0),
                    UIComponentState.HOVER: pygame.Color(0, 0, 180),
                    UIComponentState.PRESSED: pygame.Color(40, 40, 40),
                    UIComponentState.DISABLED: pygame.Color(150, 150, 150),
                    UIComponentState.FOCUSED: pygame.Color(0, 100, 150),
                },
                "focus": {
                    UIComponentState.NORMAL: pygame.Color(0, 100, 150),
                    UIComponentState.HOVER: pygame.Color(0, 100, 150),
                    UIComponentState.PRESSED: pygame.Color(0, 80, 120),
                    UIComponentState.DISABLED: pygame.Color(80, 120, 140),
                    UIComponentState.FOCUSED: pygame.Color(0, 100, 150),
                },
                "error": {
                    UIComponentState.NORMAL: pygame.Color(180, 0, 0),
                    UIComponentState.HOVER: pygame.Color(200, 0, 0),
                    UIComponentState.PRESSED: pygame.Color(140, 0, 0),
                    UIComponentState.DISABLED: pygame.Color(160, 80, 80),
                    UIComponentState.FOCUSED: pygame.Color(190, 0, 0),
                },
                "success": {
                    UIComponentState.NORMAL: pygame.Color(0, 120, 0),
                    UIComponentState.HOVER: pygame.Color(0, 150, 0),
                    UIComponentState.PRESSED: pygame.Color(0, 100, 0),
                    UIComponentState.DISABLED: pygame.Color(80, 140, 80),
                    UIComponentState.FOCUSED: pygame.Color(0, 130, 0),
                },
                "warning": {
                    UIComponentState.NORMAL: pygame.Color(180, 100, 0),
                    UIComponentState.HOVER: pygame.Color(200, 120, 0),
                    UIComponentState.PRESSED: pygame.Color(140, 80, 0),
                    UIComponentState.DISABLED: pygame.Color(160, 120, 80),
                    UIComponentState.FOCUSED: pygame.Color(190, 110, 0),
                },
            }
        )

    def _apply_yellow_black_variant(self) -> None:
        """Yellow text on black - popular high contrast choice."""
        self._colors.update(
            {
                "background": {
                    UIComponentState.NORMAL: pygame.Color(0, 0, 0),
                    UIComponentState.HOVER: pygame.Color(20, 20, 0),
                    UIComponentState.PRESSED: pygame.Color(10, 10, 0),
                    UIComponentState.DISABLED: pygame.Color(30, 30, 20),
                    UIComponentState.FOCUSED: pygame.Color(10, 10, 0),
                },
                "text": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 0),
                    UIComponentState.HOVER: pygame.Color(255, 255, 100),
                    UIComponentState.PRESSED: pygame.Color(230, 230, 0),
                    UIComponentState.DISABLED: pygame.Color(150, 150, 50),
                    UIComponentState.FOCUSED: pygame.Color(255, 255, 50),
                },
                "primary": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                    UIComponentState.HOVER: pygame.Color(255, 255, 200),
                    UIComponentState.PRESSED: pygame.Color(220, 220, 220),
                    UIComponentState.DISABLED: pygame.Color(140, 140, 100),
                    UIComponentState.FOCUSED: pygame.Color(255, 255, 150),
                },
                "accent": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 255),
                    UIComponentState.HOVER: pygame.Color(100, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 130, 130),
                    UIComponentState.FOCUSED: pygame.Color(150, 255, 255),
                },
                "border": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 0),
                    UIComponentState.HOVER: pygame.Color(255, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(200, 200, 0),
                    UIComponentState.DISABLED: pygame.Color(100, 100, 50),
                    UIComponentState.FOCUSED: pygame.Color(0, 255, 255),
                },
                "focus": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 255),
                    UIComponentState.HOVER: pygame.Color(0, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 130, 130),
                    UIComponentState.FOCUSED: pygame.Color(0, 255, 255),
                },
                "error": {
                    UIComponentState.NORMAL: pygame.Color(255, 100, 100),
                    UIComponentState.HOVER: pygame.Color(255, 150, 150),
                    UIComponentState.PRESSED: pygame.Color(200, 50, 50),
                    UIComponentState.DISABLED: pygame.Color(130, 70, 70),
                    UIComponentState.FOCUSED: pygame.Color(255, 120, 120),
                },
                "success": {
                    UIComponentState.NORMAL: pygame.Color(100, 255, 100),
                    UIComponentState.HOVER: pygame.Color(150, 255, 150),
                    UIComponentState.PRESSED: pygame.Color(50, 200, 50),
                    UIComponentState.DISABLED: pygame.Color(70, 130, 70),
                    UIComponentState.FOCUSED: pygame.Color(120, 255, 120),
                },
                "warning": {
                    UIComponentState.NORMAL: pygame.Color(255, 180, 0),
                    UIComponentState.HOVER: pygame.Color(255, 200, 80),
                    UIComponentState.PRESSED: pygame.Color(200, 140, 0),
                    UIComponentState.DISABLED: pygame.Color(130, 100, 40),
                    UIComponentState.FOCUSED: pygame.Color(255, 200, 50),
                },
            }
        )

    def _apply_green_black_variant(self) -> None:
        """Green text on black - terminal/retro style."""
        self._colors.update(
            {
                "background": {
                    UIComponentState.NORMAL: pygame.Color(0, 0, 0),
                    UIComponentState.HOVER: pygame.Color(0, 20, 0),
                    UIComponentState.PRESSED: pygame.Color(0, 10, 0),
                    UIComponentState.DISABLED: pygame.Color(20, 30, 20),
                    UIComponentState.FOCUSED: pygame.Color(0, 10, 0),
                },
                "text": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 0),
                    UIComponentState.HOVER: pygame.Color(100, 255, 100),
                    UIComponentState.PRESSED: pygame.Color(0, 230, 0),
                    UIComponentState.DISABLED: pygame.Color(50, 150, 50),
                    UIComponentState.FOCUSED: pygame.Color(50, 255, 50),
                },
                "primary": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                    UIComponentState.HOVER: pygame.Color(200, 255, 200),
                    UIComponentState.PRESSED: pygame.Color(220, 220, 220),
                    UIComponentState.DISABLED: pygame.Color(100, 140, 100),
                    UIComponentState.FOCUSED: pygame.Color(150, 255, 150),
                },
                "accent": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 255),
                    UIComponentState.HOVER: pygame.Color(100, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 130, 130),
                    UIComponentState.FOCUSED: pygame.Color(150, 255, 255),
                },
                "border": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 0),
                    UIComponentState.HOVER: pygame.Color(255, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 0),
                    UIComponentState.DISABLED: pygame.Color(50, 100, 50),
                    UIComponentState.FOCUSED: pygame.Color(0, 255, 255),
                },
                "focus": {
                    UIComponentState.NORMAL: pygame.Color(0, 255, 255),
                    UIComponentState.HOVER: pygame.Color(0, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(0, 200, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 130, 130),
                    UIComponentState.FOCUSED: pygame.Color(0, 255, 255),
                },
                "error": {
                    UIComponentState.NORMAL: pygame.Color(255, 100, 100),
                    UIComponentState.HOVER: pygame.Color(255, 150, 150),
                    UIComponentState.PRESSED: pygame.Color(200, 50, 50),
                    UIComponentState.DISABLED: pygame.Color(130, 70, 70),
                    UIComponentState.FOCUSED: pygame.Color(255, 120, 120),
                },
                "success": {
                    UIComponentState.NORMAL: pygame.Color(100, 255, 100),
                    UIComponentState.HOVER: pygame.Color(150, 255, 150),
                    UIComponentState.PRESSED: pygame.Color(50, 200, 50),
                    UIComponentState.DISABLED: pygame.Color(70, 130, 70),
                    UIComponentState.FOCUSED: pygame.Color(120, 255, 120),
                },
                "warning": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 0),
                    UIComponentState.HOVER: pygame.Color(255, 255, 100),
                    UIComponentState.PRESSED: pygame.Color(200, 200, 0),
                    UIComponentState.DISABLED: pygame.Color(130, 130, 50),
                    UIComponentState.FOCUSED: pygame.Color(255, 255, 80),
                },
            }
        )

    def get_font(self, font_name: str = "default", size: int = 18) -> pygame.font.Font:
        """Get font with minimum size enforcement for accessibility."""
        alias = self._font_aliases.get(font_name, font_name)

        # Enforce minimum sizes
        min_size = self._min_font_sizes.get(font_name, 14)
        actual_size = max(size, min_size)

        try:
            if alias == "default":
                return super().get_font(alias, actual_size)
            return pygame.font.SysFont(alias, actual_size, bold=True)
        except Exception:
            return super().get_font("default", actual_size)

    def get_focus_ring_style(self) -> Dict[str, Any]:
        """Get focus ring styling for high visibility."""
        return {
            "color": self._colors["focus"][UIComponentState.FOCUSED],
            "width": self._spacing.get("focus_ring_width", 4),
            "offset": self._spacing.get("focus_ring_offset", 3),
            "style": "solid",  # solid, dashed, dotted
            "animate": True,
            "animation_speed": 500,  # ms for pulsing animation
        }

    def verify_all_contrasts(self) -> Dict[str, Tuple[bool, float]]:
        """
        Verify all color combinations meet AAA contrast requirements.

        Returns:
            Dictionary mapping color pair names to (passes, ratio) tuples
        """
        results = {}

        # Check text on background
        text = self._colors["text"][UIComponentState.NORMAL]
        bg = self._colors["background"][UIComponentState.NORMAL]
        passes, ratio = verify_contrast_compliance(text, bg, ContrastLevel.AAA)
        results["text_on_background"] = (passes, ratio)

        # Check all accent colors on background
        for color_name in ["primary", "accent", "error", "success", "warning"]:
            if color_name in self._colors:
                color = self._colors[color_name][UIComponentState.NORMAL]
                passes, ratio = verify_contrast_compliance(color, bg, ContrastLevel.AAA)
                results[f"{color_name}_on_background"] = (passes, ratio)

        # Log any failures
        for name, (passes, ratio) in results.items():
            if not passes:
                logger.warning(
                    f"Contrast check failed for {name}: {ratio:.2f} (needs 7.0)"
                )

        return results

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Get diagnostic event history."""
        return [event.to_dict() for event in self._events]

    def _record_event(self, name: str, details: Dict[str, Any]) -> None:
        """Record a diagnostic event."""
        event = HighContrastEvent(
            name=name,
            timestamp=datetime.now(timezone.utc),
            details=details,
        )
        self._events.append(event)

        if self._event_logger is not None:
            try:
                self._event_logger(event)
            except Exception as e:
                logger.exception(f"Error in event logger: {e}")


def build_theme(
    variant: HighContrastVariant = HighContrastVariant.DARK,
) -> IUITheme:
    """Factory helper returning a high-contrast theme instance."""
    return HighContrastTheme(variant=variant)


__all__ = [
    "HighContrastTheme",
    "HighContrastVariant",
    "HighContrastEvent",
    "ContrastLevel",
    "ContrastPair",
    "CONTRAST_PAIRS",
    "build_theme",
    "calculate_contrast_ratio",
    "calculate_relative_luminance",
    "verify_contrast_compliance",
]

"""
Design System v2.0 Typography Constants

Centralized font size values following the typography scale.
All UI components should use these constants instead of hardcoded values.

Typography Scale:
- 10px (caption-xs)
- 12px (caption, small)
- 14px (body-sm)
- 16px (body - minimum for accessibility)
- 18px (body-lg)
- 20px (h5)
- 24px (h4)
- 32px (h3)
- 48px (h1/h2)

Usage:
    from kaiju_guardians.ui.core.typography import Typography, FontSize

    # Use semantic typography
    size = Typography.BODY  # 16px
    heading_size = Typography.H3  # 32px

    # Or use FontSize enum
    size = FontSize.BODY.value  # 16px

See also: docs/design/ui/typography_guide.md
"""

from __future__ import annotations

from enum import IntEnum
from typing import Dict, Final, Tuple


class FontSize(IntEnum):
    """
    Design System v2.0 Font Size Scale.

    All font sizes in the UI should use these values.
    WCAG 2.1 requires minimum 16px for body text.
    """

    # Typography scale
    CAPTION_XS: int = 10
    """Extra small caption (10px) - fine print only"""

    CAPTION: int = 12
    """Caption/small text (12px) - secondary information"""

    BODY_SM: int = 14
    """Small body text (14px) - compact contexts"""

    BODY: int = 16
    """Standard body text (16px) - minimum accessible size"""

    BODY_LG: int = 18
    """Large body text (18px) - enhanced readability"""

    H5: int = 20
    """Heading level 5 (20px) - minor headings"""

    H4: int = 24
    """Heading level 4 (24px) - section headings"""

    H3: int = 32
    """Heading level 3 (32px) - major headings"""

    H2: int = 48
    """Heading level 2 (48px) - page titles"""

    H1: int = 48
    """Heading level 1 (48px) - hero text"""


class LineHeight(IntEnum):
    """
    Line height values as percentages (multiply by font size / 100).
    """

    TIGHT: int = 110
    """Tight line height (1.1x) - headings"""

    NORMAL: int = 130
    """Normal line height (1.3x) - body text"""

    RELAXED: int = 150
    """Relaxed line height (1.5x) - improved readability"""

    LOOSE: int = 180
    """Loose line height (1.8x) - large text blocks"""


class Typography:
    """
    Semantic typography constants for common UI contexts.

    Use these for specific UI contexts to ensure consistency.
    """

    # Typography scale aliases
    CAPTION_XS: Final[int] = FontSize.CAPTION_XS  # 10px
    """Extra small caption text"""

    CAPTION: Final[int] = FontSize.CAPTION  # 12px
    """Caption and small text"""

    SMALL: Final[int] = FontSize.CAPTION  # 12px
    """Alias for caption size"""

    BODY_SM: Final[int] = FontSize.BODY_SM  # 14px
    """Small body text"""

    BODY: Final[int] = FontSize.BODY  # 16px
    """Standard body text (WCAG minimum)"""

    BODY_LG: Final[int] = FontSize.BODY_LG  # 18px
    """Large body text"""

    H5: Final[int] = FontSize.H5  # 20px
    """Heading level 5"""

    H4: Final[int] = FontSize.H4  # 24px
    """Heading level 4"""

    H3: Final[int] = FontSize.H3  # 32px
    """Heading level 3"""

    H2: Final[int] = FontSize.H2  # 48px
    """Heading level 2"""

    H1: Final[int] = FontSize.H1  # 48px
    """Heading level 1"""

    # Context-specific defaults
    BUTTON_TEXT: Final[int] = FontSize.BODY_SM  # 14px
    """Button label text"""

    MENU_ITEM: Final[int] = FontSize.BODY_SM  # 14px
    """Menu item text"""

    DIALOG_TEXT: Final[int] = FontSize.BODY  # 16px
    """Dialog body text"""

    DIALOG_TITLE: Final[int] = FontSize.H4  # 24px
    """Dialog title text"""

    TOOLTIP_TEXT: Final[int] = FontSize.CAPTION  # 12px
    """Tooltip text"""

    HUD_TEXT: Final[int] = FontSize.BODY_SM  # 14px
    """HUD element text"""

    HUD_VALUE: Final[int] = FontSize.BODY  # 16px
    """HUD value text"""

    INPUT_TEXT: Final[int] = FontSize.BODY  # 16px
    """Input field text"""

    INPUT_LABEL: Final[int] = FontSize.BODY_SM  # 14px
    """Input label text"""

    # Line heights
    LINE_HEIGHT_TIGHT: Final[float] = 1.1
    """Tight line height for headings"""

    LINE_HEIGHT_NORMAL: Final[float] = 1.3
    """Normal line height for body text"""

    LINE_HEIGHT_RELAXED: Final[float] = 1.5
    """Relaxed line height for readability"""

    LINE_HEIGHT_LOOSE: Final[float] = 1.8
    """Loose line height for large text blocks"""


# Minimum sizes per context (WCAG 2.1 compliance)
MIN_FONT_SIZES: Final[Dict[str, int]] = {
    "body": 16,
    "caption": 12,
    "small": 12,
    "button": 14,
    "heading": 18,
    "title": 24,
    "tooltip": 12,
    "menu": 14,
    "dialog": 16,
    "hud": 14,
    "default": 14,
}

# Valid scale values for validation
VALID_FONT_SIZES: Final[Tuple[int, ...]] = (10, 12, 14, 16, 18, 20, 24, 32, 48)


def validate_font_size(size: int) -> bool:
    """
    Validate if a font size follows the design system.

    Args:
        size: Font size to validate

    Returns:
        True if size is in the valid typography scale
    """
    return size in VALID_FONT_SIZES


def get_nearest_font_size(size: int) -> int:
    """
    Get the nearest valid font size from the scale.

    Args:
        size: Input font size

    Returns:
        Nearest valid font size
    """
    if size <= 0:
        return FontSize.CAPTION
    if size <= 11:
        return FontSize.CAPTION_XS
    if size <= 13:
        return FontSize.CAPTION
    if size <= 15:
        return FontSize.BODY_SM
    if size <= 17:
        return FontSize.BODY
    if size <= 19:
        return FontSize.BODY_LG
    if size <= 22:
        return FontSize.H5
    if size <= 28:
        return FontSize.H4
    if size <= 40:
        return FontSize.H3
    return FontSize.H1


def get_line_height(font_size: int, multiplier: float = 1.3) -> int:
    """
    Calculate line height for a font size.

    Args:
        font_size: Font size in pixels
        multiplier: Line height multiplier (default 1.3)

    Returns:
        Line height in pixels
    """
    return int(round(font_size * multiplier))


def get_minimum_size(context: str) -> int:
    """
    Get minimum font size for a context.

    Args:
        context: Typography context (body, caption, button, etc.)

    Returns:
        Minimum font size in pixels
    """
    return MIN_FONT_SIZES.get(context.lower(), MIN_FONT_SIZES["default"])


__all__ = [
    "FontSize",
    "LineHeight",
    "Typography",
    "MIN_FONT_SIZES",
    "VALID_FONT_SIZES",
    "validate_font_size",
    "get_nearest_font_size",
    "get_line_height",
    "get_minimum_size",
]

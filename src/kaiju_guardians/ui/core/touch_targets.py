"""
Design System v2.0 Touch Target Constants

Centralized touch target sizes for accessibility compliance.
All interactive UI components should use these constants.

WCAG Guidelines:
- 2.5.5 Target Size (Level AAA): 48x48px minimum
- 2.5.8 Target Size (Level AA): 44x44px minimum (or 24px spacing)

Usage:
    from kaiju_guardians.ui.core.touch_targets import TouchTargetSize

    # Use semantic constants
    button_height = TouchTargetSize.PRIMARY  # 48px
    menu_item_height = TouchTargetSize.STANDARD  # 44px
    compact_button = TouchTargetSize.COMPACT  # 36px (with adequate spacing)

See also: docs/design/ui/touch_target_guide.md
"""

from __future__ import annotations

from enum import IntEnum
from typing import Final, Tuple


class TouchTargetSize(IntEnum):
    """
    Design System v2.0 Touch Target Size Scale.

    WCAG 2.5.5 (Level AAA) recommends 48x48px for touch targets.
    WCAG 2.5.8 (Level AA) requires 44x44px minimum.
    """

    # Primary touch targets (48px - WCAG AAA)
    PRIMARY: int = 48
    """Primary buttons, main CTAs, important actions"""

    # Standard touch targets (44px - WCAG AA)
    STANDARD: int = 44
    """Standard buttons, menu items, interactive elements"""

    # Compact touch targets (36px - requires adequate spacing)
    COMPACT: int = 36
    """Compact elements with at least 24px spacing between targets"""

    # Minimum touch targets (24px - edge case only)
    MINIMUM: int = 24
    """Icon-only buttons with significant spacing - use sparingly"""


class TouchTargetSpacing(IntEnum):
    """
    Spacing between touch targets.

    When using smaller touch targets, adequate spacing is required
    to meet WCAG 2.5.8 requirements.
    """

    # Spacing for compact targets
    COMPACT_SPACING: int = 24
    """Minimum spacing when using COMPACT (36px) targets"""

    # Standard spacing
    STANDARD_SPACING: int = 12
    """Standard spacing between STANDARD (44px) targets"""

    # Comfortable spacing
    COMFORTABLE_SPACING: int = 16
    """Comfortable spacing for PRIMARY (48px) targets"""


class TouchTarget:
    """
    Semantic touch target constants for common UI patterns.

    Use these for specific UI contexts to ensure consistency.
    """

    # Button sizes
    BUTTON_PRIMARY: Final[int] = TouchTargetSize.PRIMARY  # 48px
    """Primary action buttons (main CTAs)"""

    BUTTON_STANDARD: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Standard buttons"""

    BUTTON_COMPACT: Final[int] = TouchTargetSize.COMPACT  # 36px
    """Compact buttons (with spacing)"""

    # Menu items
    MENU_ITEM: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Menu item height"""

    MENU_ITEM_TOUCH: Final[int] = TouchTargetSize.PRIMARY  # 48px
    """Menu item height for touch devices"""

    # Tab navigation
    TAB_HEIGHT: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Tab button height"""

    TAB_WIDTH_MIN: Final[int] = 80
    """Minimum tab button width"""

    # Form elements
    CHECKBOX_SIZE: Final[int] = TouchTargetSize.COMPACT  # 36px
    """Checkbox/radio button size (actual visible may be smaller)"""

    TOGGLE_SIZE: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Toggle switch size"""

    SLIDER_THUMB: Final[int] = TouchTargetSize.COMPACT  # 36px
    """Slider thumb size"""

    # Dropdown and select
    DROPDOWN_HEIGHT: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Dropdown trigger height"""

    SELECT_ITEM: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Select list item height"""

    # Icon buttons
    ICON_BUTTON: Final[int] = TouchTargetSize.STANDARD  # 44px
    """Icon button (close, settings, etc.)"""

    ICON_BUTTON_SMALL: Final[int] = TouchTargetSize.COMPACT  # 36px
    """Small icon button (with spacing)"""

    # Dialog buttons
    DIALOG_BUTTON: Final[int] = TouchTargetSize.PRIMARY  # 48px
    """Dialog action buttons"""

    # HUD elements (can be smaller due to game context)
    HUD_BUTTON: Final[int] = TouchTargetSize.COMPACT  # 36px
    """HUD interactive elements"""


# Common size tuples for convenience
BUTTON_SIZE_PRIMARY: Final[Tuple[int, int]] = (120, TouchTargetSize.PRIMARY)  # 120x48
BUTTON_SIZE_STANDARD: Final[Tuple[int, int]] = (100, TouchTargetSize.STANDARD)  # 100x44
ICON_BUTTON_SIZE: Final[Tuple[int, int]] = (
    TouchTargetSize.STANDARD,
    TouchTargetSize.STANDARD,
)  # 44x44


def get_touch_safe_size(
    current_width: int,
    current_height: int,
    min_size: int = TouchTargetSize.STANDARD,
) -> Tuple[int, int]:
    """
    Ensure a size meets minimum touch target requirements.

    Args:
        current_width: Current element width
        current_height: Current element height
        min_size: Minimum touch target size (default STANDARD 44px)

    Returns:
        Tuple of (width, height) meeting minimum requirements
    """
    return (max(current_width, min_size), max(current_height, min_size))


def validate_touch_target(width: int, height: int) -> bool:
    """
    Validate if dimensions meet WCAG 2.5.8 Level AA requirements.

    Args:
        width: Element width
        height: Element height

    Returns:
        True if both dimensions are at least 44px
    """
    return width >= TouchTargetSize.STANDARD and height >= TouchTargetSize.STANDARD


def validate_touch_target_aaa(width: int, height: int) -> bool:
    """
    Validate if dimensions meet WCAG 2.5.5 Level AAA requirements.

    Args:
        width: Element width
        height: Element height

    Returns:
        True if both dimensions are at least 48px
    """
    return width >= TouchTargetSize.PRIMARY and height >= TouchTargetSize.PRIMARY


__all__ = [
    "TouchTargetSize",
    "TouchTargetSpacing",
    "TouchTarget",
    "BUTTON_SIZE_PRIMARY",
    "BUTTON_SIZE_STANDARD",
    "ICON_BUTTON_SIZE",
    "get_touch_safe_size",
    "validate_touch_target",
    "validate_touch_target_aaa",
]

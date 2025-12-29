"""
Design System v2.0 Spacing Constants

Centralized spacing values following the 4px base unit grid system.
All UI components should use these constants instead of hardcoded values.

Usage:
    from kaiju_guardians.ui.core.spacing import Spacing, SpacingScale

    # Use semantic spacing
    padding = Spacing.ELEMENT_PADDING  # 12px
    margin = Spacing.SECTION_GAP  # 24px

    # Or use scale directly
    gap = SpacingScale.SM  # 8px

See also: docs/design/ui/spacing_guide.md
"""

from __future__ import annotations

from enum import IntEnum
from typing import Final, Tuple


class SpacingScale(IntEnum):
    """
    Design System v2.0 Spacing Scale.

    Based on a 4px base unit for consistent visual rhythm.
    All spacing in the UI should use these values.
    """

    # Core scale
    NONE: int = 0
    """No spacing (0px)"""

    XXS: int = 2
    """Extra extra small - half base unit (2px) - fine adjustments only"""

    XS: int = 4
    """Extra small (4px) - icon gaps, tight spacing"""

    SM: int = 8
    """Small (8px) - compact element spacing, small padding"""

    MD: int = 12
    """Medium (12px) - default element spacing"""

    LG: int = 16
    """Large (16px) - standard padding, element gaps"""

    XL: int = 24
    """Extra large (24px) - section spacing"""

    XXL: int = 32
    """Extra extra large (32px) - large section gaps"""

    XXXL: int = 48
    """Triple extra large (48px) - page-level spacing"""

    # Extended scale for larger layouts
    HUGE: int = 64
    """Huge spacing (64px) - major section dividers"""

    MASSIVE: int = 80
    """Massive spacing (80px) - large container margins"""

    GIANT: int = 96
    """Giant spacing (96px) - extra large margins"""


class Spacing:
    """
    Semantic spacing constants for common UI patterns.

    Use these for specific UI contexts to ensure consistency.
    """

    # Component internal spacing
    ICON_GAP: Final[int] = SpacingScale.XS  # 4px
    """Gap between icons or icon and text"""

    COMPACT_PADDING: Final[int] = SpacingScale.SM  # 8px
    """Padding for compact/dense UI elements"""

    ELEMENT_PADDING: Final[int] = SpacingScale.MD  # 12px
    """Standard padding inside elements (buttons, cards)"""

    STANDARD_PADDING: Final[int] = SpacingScale.LG  # 16px
    """Standard padding for panels and containers"""

    LARGE_PADDING: Final[int] = SpacingScale.XL  # 24px
    """Large padding for dialogs and modals"""

    # Component external spacing (margins)
    TIGHT_MARGIN: Final[int] = SpacingScale.XS  # 4px
    """Tight margin between related elements"""

    ELEMENT_MARGIN: Final[int] = SpacingScale.SM  # 8px
    """Standard margin between elements"""

    SECTION_GAP: Final[int] = SpacingScale.XL  # 24px
    """Gap between sections"""

    PANEL_GAP: Final[int] = SpacingScale.XXL  # 32px
    """Gap between major panels"""

    # Button spacing
    BUTTON_SPACING: Final[int] = SpacingScale.MD  # 12px
    """Horizontal spacing between buttons in a group"""

    BUTTON_ROW_GAP: Final[int] = SpacingScale.SM  # 8px
    """Vertical gap between button rows"""

    # Form spacing
    FORM_FIELD_GAP: Final[int] = SpacingScale.LG  # 16px
    """Gap between form fields"""

    FORM_SECTION_GAP: Final[int] = SpacingScale.XL  # 24px
    """Gap between form sections"""

    LABEL_INPUT_GAP: Final[int] = SpacingScale.SM  # 8px
    """Gap between label and input"""

    # List spacing
    LIST_ITEM_GAP: Final[int] = SpacingScale.SM  # 8px
    """Gap between list items"""

    LIST_GROUP_GAP: Final[int] = SpacingScale.LG  # 16px
    """Gap between list groups"""

    # HUD spacing
    HUD_ELEMENT_GAP: Final[int] = SpacingScale.SM  # 8px
    """Gap between HUD elements"""

    HUD_SECTION_GAP: Final[int] = SpacingScale.LG  # 16px
    """Gap between HUD sections"""

    HUD_EDGE_MARGIN: Final[int] = SpacingScale.LG  # 16px
    """Margin from screen edges for HUD elements"""

    # Overlay spacing
    OVERLAY_PADDING: Final[int] = SpacingScale.LG  # 16px
    """Padding inside overlays"""

    OVERLAY_EDGE_MARGIN: Final[int] = SpacingScale.LG  # 16px
    """Margin from edges for overlay positioning"""

    # Dialog spacing
    DIALOG_PADDING: Final[int] = SpacingScale.XL  # 24px
    """Internal padding for dialogs"""

    DIALOG_BUTTON_GAP: Final[int] = SpacingScale.MD  # 12px
    """Gap between dialog buttons"""

    # Menu spacing
    MENU_ITEM_HEIGHT: Final[int] = SpacingScale.XXXL  # 48px
    """Standard menu item height (includes padding)"""

    MENU_ITEM_PADDING: Final[int] = SpacingScale.MD  # 12px
    """Padding inside menu items"""

    MENU_SECTION_GAP: Final[int] = SpacingScale.LG  # 16px
    """Gap between menu sections"""

    # Text spacing
    TEXT_LINE_GAP: Final[int] = SpacingScale.XS  # 4px
    """Additional gap between text lines (add to line-height)"""

    PARAGRAPH_GAP: Final[int] = SpacingScale.LG  # 16px
    """Gap between paragraphs"""

    HEADING_GAP: Final[int] = SpacingScale.XL  # 24px
    """Gap after headings"""


def get_responsive_spacing(
    base: int,
    ui_scale: float,
) -> int:
    """
    Calculate responsive spacing based on UI scale.

    Args:
        base: Base spacing value in pixels
        ui_scale: UI scale factor (1.0 = 100%)

    Returns:
        Scaled spacing value rounded to nearest valid scale value
    """
    scaled = int(base * ui_scale)
    # Round to nearest 4px grid
    return round(scaled / 4) * 4


def get_touch_safe_spacing(
    base: int,
    min_touch_target: int = 48,
) -> int:
    """
    Get touch-safe spacing that ensures minimum touch target sizes.

    Args:
        base: Base spacing value
        min_touch_target: Minimum touch target size (default 48px for WCAG)

    Returns:
        Spacing value that ensures touch target requirements
    """
    return max(base, min_touch_target // 2)


def validate_spacing(value: int) -> bool:
    """
    Validate if a spacing value follows the design system.

    Args:
        value: Spacing value to validate

    Returns:
        True if value is in the valid spacing scale
    """
    return value in {s.value for s in SpacingScale}


def get_nearest_spacing(value: int) -> int:
    """
    Get the nearest valid spacing scale value.

    Args:
        value: Input spacing value

    Returns:
        Nearest valid spacing value from the scale
    """
    if value <= 0:
        return SpacingScale.NONE
    if value <= 3:
        return SpacingScale.XXS
    if value <= 6:
        return SpacingScale.XS
    if value <= 10:
        return SpacingScale.SM
    if value <= 14:
        return SpacingScale.MD
    if value <= 20:
        return SpacingScale.LG
    if value <= 28:
        return SpacingScale.XL
    if value <= 40:
        return SpacingScale.XXL
    if value <= 56:
        return SpacingScale.XXXL
    if value <= 72:
        return SpacingScale.HUGE
    if value <= 88:
        return SpacingScale.MASSIVE
    return SpacingScale.GIANT


# Convenience tuples for common position patterns
STANDARD_POSITION: Final[Tuple[int, int]] = (
    SpacingScale.LG,
    SpacingScale.LG,
)  # (16, 16)
"""Standard position offset from edges"""

COMPACT_POSITION: Final[Tuple[int, int]] = (
    SpacingScale.SM,
    SpacingScale.SM,
)  # (8, 8)
"""Compact position offset from edges"""

DIALOG_POSITION: Final[Tuple[int, int]] = (
    SpacingScale.XL,
    SpacingScale.XL,
)  # (24, 24)
"""Dialog content position offset"""


__all__ = [
    "SpacingScale",
    "Spacing",
    "get_responsive_spacing",
    "get_touch_safe_spacing",
    "validate_spacing",
    "get_nearest_spacing",
    "STANDARD_POSITION",
    "COMPACT_POSITION",
    "DIALOG_POSITION",
]

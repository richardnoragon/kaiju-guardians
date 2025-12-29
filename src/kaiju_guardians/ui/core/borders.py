"""
Design System v2.0 Border Constants

Centralized border radius and width values for visual consistency.
All UI components should use these constants instead of hardcoded values.

Design System v2.0 Border Radius Tiers:
- 3px (sm) - Small elements, inputs, progress bars
- 6px (md) - Buttons, cards, list items
- 9px (lg) - Panels, modals, large containers
- 10px (xl) - Dialogs, popups, tooltips

Border Width Guidelines:
- 1px - Subtle borders, dividers
- 2px - Default borders, inputs
- 3px - Emphasized borders, focused states
- 4-5px - High contrast/accessibility modes

Usage:
    from kaiju_guardians.ui.core.borders import BorderRadius, BorderWidth

    # Use semantic border radius
    radius = BorderRadius.BUTTON  # 6px
    panel_radius = BorderRadius.PANEL  # 9px

    # Or use scale directly
    radius = BorderRadiusScale.MD  # 6px

See also: docs/design/ui/border_style_guide.md
"""

from __future__ import annotations

from enum import IntEnum
from typing import Final, Tuple


class BorderRadiusScale(IntEnum):
    """
    Design System v2.0 Border Radius Scale.

    Four-tier system for consistent rounded corners across all UI components.
    """

    # Core scale
    NONE: int = 0
    """No border radius (0px) - Sharp corners"""

    XS: int = 2
    """Extra small (2px) - Fine elements, progress bar fills"""

    SM: int = 3
    """Small (3px) - Small elements, inputs, health bars"""

    MD: int = 6
    """Medium (6px) - Buttons, cards, list items"""

    LG: int = 9
    """Large (9px) - Panels, modals, large containers"""

    XL: int = 10
    """Extra large (10px) - Dialogs, popups, tooltips"""

    # Extended for special cases
    XXL: int = 12
    """Extra extra large (12px) - Dialogue boxes, special containers"""

    PILL: int = 9999
    """Pill shape - Fully rounded ends (use element height / 2)"""


class BorderRadius:
    """
    Semantic border radius constants for common UI components.

    Use these for specific UI contexts to ensure consistency.
    """

    # Small elements (3px - SM)
    INPUT: Final[int] = BorderRadiusScale.SM  # 3px
    """Text inputs, small form fields"""

    PROGRESS_BAR: Final[int] = BorderRadiusScale.SM  # 3px
    """Progress bars, health bars, loading indicators"""

    CHECKBOX: Final[int] = BorderRadiusScale.SM  # 3px
    """Checkboxes and small interactive elements"""

    TAG: Final[int] = BorderRadiusScale.SM  # 3px
    """Tags, badges, small labels"""

    MINI_ICON: Final[int] = BorderRadiusScale.SM  # 3px
    """Mini icon backgrounds, status indicators"""

    # Medium elements (6px - MD)
    BUTTON: Final[int] = BorderRadiusScale.MD  # 6px
    """Standard buttons"""

    CARD: Final[int] = BorderRadiusScale.MD  # 6px
    """Cards, list items"""

    DROPDOWN: Final[int] = BorderRadiusScale.MD  # 6px
    """Dropdown menus, select boxes"""

    TOOLTIP_SMALL: Final[int] = BorderRadiusScale.MD  # 6px
    """Small tooltips"""

    MENU_ITEM: Final[int] = BorderRadiusScale.MD  # 6px
    """Menu items, selection highlights"""

    ICON_CONTAINER: Final[int] = BorderRadiusScale.MD  # 6px
    """Icon containers, ability icons"""

    # Large elements (9px - LG)
    PANEL: Final[int] = BorderRadiusScale.LG  # 9px
    """Panels, sidebars"""

    MODAL: Final[int] = BorderRadiusScale.LG  # 9px
    """Modal windows, overlays"""

    TAB_PANEL: Final[int] = BorderRadiusScale.LG  # 9px
    """Tab content panels"""

    CONTAINER: Final[int] = BorderRadiusScale.LG  # 9px
    """Large containers"""

    HUD_ELEMENT: Final[int] = BorderRadiusScale.LG  # 9px
    """HUD containers and panels"""

    # Extra large elements (10px - XL)
    DIALOG: Final[int] = BorderRadiusScale.XL  # 10px
    """Dialog boxes, confirmation prompts"""

    POPUP: Final[int] = BorderRadiusScale.XL  # 10px
    """Popups, floating elements"""

    TOOLTIP_LARGE: Final[int] = BorderRadiusScale.XL  # 10px
    """Large tooltips, info boxes"""

    # Special containers (12px - XXL)
    DIALOGUE_BOX: Final[int] = BorderRadiusScale.XXL  # 12px
    """Dialogue/narrative boxes"""

    CHOICE_PANEL: Final[int] = BorderRadiusScale.XXL  # 12px
    """Choice selection panels"""


class BorderWidthScale(IntEnum):
    """
    Design System v2.0 Border Width Scale.

    Consistent border widths for visual hierarchy.
    """

    NONE: int = 0
    """No border"""

    HAIRLINE: int = 1
    """Subtle borders, dividers"""

    DEFAULT: int = 2
    """Standard borders, inputs"""

    EMPHASIS: int = 3
    """Emphasized borders, focus states"""

    BOLD: int = 4
    """High contrast borders"""

    EXTRA_BOLD: int = 5
    """Accessibility high contrast mode"""


class BorderWidth:
    """
    Semantic border width constants for common UI states.
    """

    # Component defaults
    INPUT: Final[int] = BorderWidthScale.DEFAULT  # 2px
    """Text inputs default border"""

    BUTTON: Final[int] = BorderWidthScale.DEFAULT  # 2px
    """Button default border"""

    CARD: Final[int] = BorderWidthScale.HAIRLINE  # 1px
    """Card default border"""

    PANEL: Final[int] = BorderWidthScale.HAIRLINE  # 1px
    """Panel default border"""

    # State-specific
    FOCUS: Final[int] = BorderWidthScale.EMPHASIS  # 3px
    """Focus state border"""

    HOVER: Final[int] = BorderWidthScale.DEFAULT  # 2px
    """Hover state border"""

    ACTIVE: Final[int] = BorderWidthScale.EMPHASIS  # 3px
    """Active/pressed state border"""

    DISABLED: Final[int] = BorderWidthScale.HAIRLINE  # 1px
    """Disabled state border"""

    # Accessibility
    HIGH_CONTRAST: Final[int] = BorderWidthScale.BOLD  # 4px
    """High contrast mode border"""

    HIGH_CONTRAST_FOCUS: Final[int] = BorderWidthScale.EXTRA_BOLD  # 5px
    """High contrast focus border"""


class FocusRingStyle:
    """
    Focus ring styling constants for accessibility.

    WCAG 2.4.7 requires visible focus indicators.
    """

    # Ring appearance
    WIDTH: Final[int] = 3
    """Focus ring width (3px)"""

    OFFSET: Final[int] = 2
    """Gap between element and focus ring (2px)"""

    # Colors (defaults - themes should override)
    COLOR_DARK: Final[Tuple[int, int, int]] = (0, 168, 232)  # #00A8E8 - Cyan
    """Focus ring color on dark backgrounds"""

    COLOR_LIGHT: Final[Tuple[int, int, int]] = (0, 78, 100)  # #004E64 - Dark cyan
    """Focus ring color on light backgrounds"""

    COLOR_HIGH_CONTRAST: Final[Tuple[int, int, int]] = (0, 255, 255)  # Cyan
    """Focus ring color in high contrast mode"""


def get_border_radius_for_size(
    width: int,
    height: int,
    max_ratio: float = 0.5,
) -> int:
    """
    Calculate appropriate border radius based on element size.

    Args:
        width: Element width in pixels
        height: Element height in pixels
        max_ratio: Maximum ratio of radius to smallest dimension

    Returns:
        Appropriate border radius from the scale
    """
    min_dim = min(width, height)
    max_radius = int(min_dim * max_ratio)

    # Find nearest scale value that doesn't exceed max
    for scale_val in reversed(list(BorderRadiusScale)):
        if scale_val != BorderRadiusScale.PILL and scale_val <= max_radius:
            return scale_val

    return BorderRadiusScale.NONE


def validate_border_radius(value: int) -> bool:
    """
    Validate if a border radius value follows the design system.

    Args:
        value: Border radius value to validate

    Returns:
        True if value is in the valid border radius scale
    """
    return value in {r.value for r in BorderRadiusScale}


def get_nearest_border_radius(value: int) -> int:
    """
    Get the nearest valid border radius scale value.

    Args:
        value: Input border radius value

    Returns:
        Nearest valid border radius value from the scale
    """
    if value <= 0:
        return BorderRadiusScale.NONE
    if value <= 2:
        return BorderRadiusScale.XS
    if value <= 4:
        return BorderRadiusScale.SM
    if value <= 7:
        return BorderRadiusScale.MD
    if value <= 9:
        return BorderRadiusScale.LG
    if value <= 11:
        return BorderRadiusScale.XL
    if value <= 20:
        return BorderRadiusScale.XXL
    return BorderRadiusScale.PILL


def validate_border_width(value: int) -> bool:
    """
    Validate if a border width value follows the design system.

    Args:
        value: Border width value to validate

    Returns:
        True if value is in the valid border width scale
    """
    return value in {w.value for w in BorderWidthScale}


# Mapping from non-standard to standard values for migration
RADIUS_MIGRATION_MAP: Final[dict] = {
    1: BorderRadiusScale.XS,  # 1 -> 2
    2: BorderRadiusScale.XS,  # 2 -> 2 (unchanged)
    3: BorderRadiusScale.SM,  # 3 -> 3 (unchanged)
    4: BorderRadiusScale.SM,  # 4 -> 3
    5: BorderRadiusScale.MD,  # 5 -> 6
    6: BorderRadiusScale.MD,  # 6 -> 6 (unchanged)
    7: BorderRadiusScale.MD,  # 7 -> 6
    8: BorderRadiusScale.LG,  # 8 -> 9
    9: BorderRadiusScale.LG,  # 9 -> 9 (unchanged)
    10: BorderRadiusScale.XL,  # 10 -> 10 (unchanged)
    11: BorderRadiusScale.XXL,  # 11 -> 12
    12: BorderRadiusScale.XXL,  # 12 -> 12 (unchanged)
}


__all__ = [
    "BorderRadiusScale",
    "BorderRadius",
    "BorderWidthScale",
    "BorderWidth",
    "FocusRingStyle",
    "get_border_radius_for_size",
    "validate_border_radius",
    "get_nearest_border_radius",
    "validate_border_width",
    "RADIUS_MIGRATION_MAP",
]

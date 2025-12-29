"""
Default UI Theme

Provides default styling for all UI components including colors, fonts,
spacing, and component-specific styling.
"""

from typing import Dict

import pygame

from kaiju_guardians.ui.interfaces import IUITheme, UIComponentState


class DefaultTheme(IUITheme):
    """
    Default theme providing consistent styling across all UI components.

    Includes:
    - Color palette for different component states
    - Font definitions for various text sizes
    - Spacing values (padding, margins)
    - Border styles (width, radius)
    - Component-specific styling
    """

    def __init__(self):
        """Initialize default theme"""
        # Initialize pygame font system
        pygame.font.init()

        # Color palette
        self._colors = {
            # Primary colors
            "primary": {
                UIComponentState.NORMAL: pygame.Color(70, 130, 180),
                UIComponentState.HOVER: pygame.Color(100, 160, 210),
                UIComponentState.PRESSED: pygame.Color(50, 110, 160),
                UIComponentState.DISABLED: pygame.Color(150, 150, 150),
                UIComponentState.FOCUSED: pygame.Color(90, 150, 200),
            },
            # Background colors
            "background": {
                UIComponentState.NORMAL: pygame.Color(45, 45, 48),
                UIComponentState.HOVER: pygame.Color(55, 55, 58),
                UIComponentState.PRESSED: pygame.Color(35, 35, 38),
                UIComponentState.DISABLED: pygame.Color(60, 60, 63),
                UIComponentState.FOCUSED: pygame.Color(50, 50, 53),
            },
            # Text colors
            "text": {
                UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                UIComponentState.HOVER: pygame.Color(255, 255, 255),
                UIComponentState.PRESSED: pygame.Color(240, 240, 240),
                UIComponentState.DISABLED: pygame.Color(150, 150, 150),
                UIComponentState.FOCUSED: pygame.Color(255, 255, 255),
            },
            # Border colors
            "border": {
                UIComponentState.NORMAL: pygame.Color(100, 100, 100),
                UIComponentState.HOVER: pygame.Color(120, 120, 120),
                UIComponentState.PRESSED: pygame.Color(80, 80, 80),
                UIComponentState.DISABLED: pygame.Color(70, 70, 70),
                UIComponentState.FOCUSED: pygame.Color(70, 130, 180),
            },
            # Health bar colors
            "health": {
                UIComponentState.NORMAL: pygame.Color(76, 175, 80),
            },
            "health_background": {
                UIComponentState.NORMAL: pygame.Color(50, 50, 50),
            },
            # Energy bar colors
            "energy": {
                UIComponentState.NORMAL: pygame.Color(33, 150, 243),
            },
            # Warning/error colors
            "warning": {
                UIComponentState.NORMAL: pygame.Color(255, 193, 7),
            },
            "error": {
                UIComponentState.NORMAL: pygame.Color(244, 67, 54),
            },
            # Success color
            "success": {
                UIComponentState.NORMAL: pygame.Color(76, 175, 80),
            },
        }

        # Spacing values - Design System v2.0 compliant
        # All values follow the 4px base unit grid
        self._spacing = {
            # Core spacing
            "xs": 4,  # SpacingScale.XS
            "sm": 8,  # SpacingScale.SM
            "md": 12,  # SpacingScale.MD
            "lg": 16,  # SpacingScale.LG
            "xl": 24,  # SpacingScale.XL
            "2xl": 32,  # SpacingScale.XXL
            "3xl": 48,  # SpacingScale.XXXL
            # Semantic aliases
            "padding": 12,  # Element padding (md)
            "padding_small": 8,  # Compact padding (sm)
            "padding_large": 24,  # Large padding (xl)
            "margin": 8,  # Element margin (sm)
            "margin_small": 4,  # Tight margin (xs)
            "margin_large": 16,  # Large margin (lg)
            # Component-specific
            "button_gap": 12,  # Button spacing (md)
            "section_gap": 24,  # Section spacing (xl)
            "hud_margin": 16,  # HUD edge margin (lg)
            # Focus ring (WCAG 2.4.7 compliance)
            "focus_ring_width": 3,  # Focus ring width (3px)
            "focus_ring_offset": 2,  # Gap between element and focus ring (2px)
        }

        # Border widths
        self._border_widths = {
            "button": {
                UIComponentState.NORMAL: 2,
                UIComponentState.HOVER: 2,
                UIComponentState.PRESSED: 2,
                UIComponentState.DISABLED: 1,
                UIComponentState.FOCUSED: 3,
            },
            "panel": {
                UIComponentState.NORMAL: 1,
            },
            "textinput": {
                UIComponentState.NORMAL: 2,
                UIComponentState.FOCUSED: 3,
            },
        }

        # Border radii - Design System v2.0
        # SM (3px) - small elements, inputs
        # MD (6px) - buttons, cards
        # LG (9px) - panels, modals
        # XL (10px) - dialogs, popups
        self._border_radii = {
            "button": 6,  # MD - buttons, cards
            "panel": 9,  # LG - panels, modals
            "textinput": 3,  # SM - small elements, inputs
            "dialog": 10,  # XL - dialogs, popups
        }

        # Font cache
        self._font_cache: Dict[tuple, pygame.font.Font] = {}

    def get_color(
        self,
        color_name: str,
        state: UIComponentState = UIComponentState.NORMAL,
    ) -> pygame.Color:
        """
        Get a color from the theme.

        Args:
            color_name: Name of the color (e.g., 'primary', 'background')
            state: Component state to get color for

        Returns:
            pygame Color object
        """
        if color_name not in self._colors:
            return pygame.Color(255, 0, 255)  # Magenta for missing colors

        color_states = self._colors[color_name]
        if state in color_states:
            return color_states[state]

        # Fall back to NORMAL state
        return color_states.get(UIComponentState.NORMAL, pygame.Color(255, 0, 255))

    def get_font(self, font_name: str = "default", size: int = 16) -> pygame.font.Font:
        """
        Get a font from the theme.

        Args:
            font_name: Name of the font
            size: Font size in points

        Returns:
            pygame Font object
        """
        cache_key = (font_name, size)
        if cache_key in self._font_cache:
            return self._font_cache[cache_key]

        # Create font
        if font_name == "default":
            font = pygame.font.Font(None, size)
        else:
            try:
                font = pygame.font.SysFont(font_name, size)
            except Exception:
                font = pygame.font.Font(None, size)

        self._font_cache[cache_key] = font
        return font

    def get_spacing(self, spacing_name: str) -> int:
        """
        Get a spacing value from the theme.

        Args:
            spacing_name: Name of the spacing (e.g., 'padding', 'margin')

        Returns:
            Spacing value in pixels
        """
        return self._spacing.get(spacing_name, 10)

    def get_border_width(
        self,
        component_type: str,
        state: UIComponentState = UIComponentState.NORMAL,
    ) -> int:
        """
        Get border width for a component type.

        Args:
            component_type: Type of component (e.g., 'button', 'panel')
            state: Component state

        Returns:
            Border width in pixels
        """
        if component_type not in self._border_widths:
            return 2

        widths = self._border_widths[component_type]
        if state in widths:
            return widths[state]

        return widths.get(UIComponentState.NORMAL, 2)

    def get_border_radius(self, component_type: str) -> int:
        """
        Get border radius for a component type.

        Args:
            component_type: Type of component

        Returns:
            Border radius in pixels
        """
        return self._border_radii.get(component_type, 5)

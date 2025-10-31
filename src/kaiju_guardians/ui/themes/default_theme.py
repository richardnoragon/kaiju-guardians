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

        # Spacing values
        self._spacing = {
            "padding": 10,
            "margin": 5,
            "padding_small": 5,
            "padding_large": 20,
            "margin_small": 3,
            "margin_large": 10,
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

        # Border radii
        self._border_radii = {
            "button": 5,
            "panel": 3,
            "textinput": 3,
            "dialog": 8,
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

"""Beta UI theme tuned for accessibility and readability."""

from __future__ import annotations

from typing import Dict

import pygame

from kaiju_guardians.ui.interfaces import IUITheme, UIComponentState
from kaiju_guardians.ui.themes.default_theme import DefaultTheme


class BetaTheme(DefaultTheme):
    """Design system theme prepared for the UX beta milestone."""

    def __init__(self) -> None:
        super().__init__()
        pygame.font.init()

        # Mutate base palette with higher contrast colour pairs.
        self._colors.update(
            {
                "primary": {
                    UIComponentState.NORMAL: pygame.Color(30, 90, 180),
                    UIComponentState.HOVER: pygame.Color(40, 110, 210),
                    UIComponentState.PRESSED: pygame.Color(20, 70, 150),
                    UIComponentState.DISABLED: pygame.Color(120, 140, 160),
                    UIComponentState.FOCUSED: pygame.Color(50, 130, 230),
                },
                "background": {
                    UIComponentState.NORMAL: pygame.Color(16, 24, 32),
                    UIComponentState.HOVER: pygame.Color(24, 34, 42),
                    UIComponentState.PRESSED: pygame.Color(8, 16, 24),
                    UIComponentState.DISABLED: pygame.Color(35, 43, 51),
                    UIComponentState.FOCUSED: pygame.Color(20, 30, 38),
                },
                "accent": {
                    UIComponentState.NORMAL: pygame.Color(240, 180, 40),
                    UIComponentState.HOVER: pygame.Color(250, 190, 60),
                    UIComponentState.PRESSED: pygame.Color(210, 150, 10),
                    UIComponentState.DISABLED: pygame.Color(140, 120, 90),
                    UIComponentState.FOCUSED: pygame.Color(245, 200, 80),
                },
                "success": {
                    UIComponentState.NORMAL: pygame.Color(0, 170, 120),
                    UIComponentState.FOCUSED: pygame.Color(20, 198, 150),
                },
                "error": {
                    UIComponentState.NORMAL: pygame.Color(210, 60, 60),
                    UIComponentState.FOCUSED: pygame.Color(235, 90, 90),
                },
            }
        )

        # Expanded spacing set for touch-friendly hit areas.
        # Design System v2.0 compliant - all values on 4px grid
        self._spacing.update(
            {
                # Override base padding for touch targets (rounded to nearest 4px)
                "padding": 12,  # md (was 14, normalized to 12)
                "padding_small": 8,  # sm
                "padding_large": 24,  # xl
                "margin": 8,  # sm
                "margin_small": 4,  # xs
                "margin_large": 16,  # lg
                # Touch-specific spacing
                "touch_padding": 16,  # lg - minimum for touch targets
                "touch_margin": 8,  # sm
                # Focus ring (WCAG 2.4.7 compliance) - slightly larger for beta
                "focus_ring_width": 4,  # Larger focus ring for beta visibility
                "focus_ring_offset": 2,  # Gap between element and focus ring
            }
        )

        self._border_widths["button"].update(
            {
                UIComponentState.NORMAL: 3,
                UIComponentState.HOVER: 3,
                UIComponentState.FOCUSED: 4,
            }
        )

        # Border radii - Design System v2.0 aligned
        self._border_radii.update(
            {
                "button": 6,  # MD - buttons, cards
                "panel": 9,  # LG - panels, modals
                "dialog": 10,  # XL - dialogs, popups
            }
        )

        # Cache fonts for consistent typography across components.
        self._font_aliases: Dict[str, str] = {
            "display": "bahnschrift",
            "body": "verdana",
            "caption": "verdana",
        }

    def get_font(
        self,
        font_name: str = "default",
        size: int = 18,
    ) -> pygame.font.Font:
        alias = self._font_aliases.get(font_name, font_name)
        try:
            if alias == "default":
                return super().get_font(alias, size)
            return pygame.font.SysFont(alias, size)
        except Exception:
            return super().get_font("default", size)

    def get_spacing(self, spacing_name: str) -> int:
        return self._spacing.get(spacing_name, 12)


def build_theme() -> IUITheme:
    """Factory helper used by menus when selecting the beta palette."""

    return BetaTheme()

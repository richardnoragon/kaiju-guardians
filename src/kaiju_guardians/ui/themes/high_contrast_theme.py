"""High-contrast UI theme meeting WCAG AA targets."""

from __future__ import annotations

from typing import Dict

import pygame

from kaiju_guardians.ui.interfaces import IUITheme, UIComponentState
from kaiju_guardians.ui.themes.beta_theme import BetaTheme


class HighContrastTheme(BetaTheme):
    """High-contrast palette ensuring WCAG AA compliance."""

    def __init__(self) -> None:
        super().__init__()
        pygame.font.init()

        # These values were selected to achieve ≥7:1 contrast for primary text
        # against the background while retaining accessible accent colours.
        self._colors.update(
            {
                "background": {
                    UIComponentState.NORMAL: pygame.Color(10, 10, 10),
                    UIComponentState.HOVER: pygame.Color(20, 20, 20),
                    UIComponentState.PRESSED: pygame.Color(0, 0, 0),
                    UIComponentState.DISABLED: pygame.Color(30, 30, 30),
                    UIComponentState.FOCUSED: pygame.Color(15, 15, 15),
                },
                "text": {
                    UIComponentState.NORMAL: pygame.Color(255, 255, 255),
                    UIComponentState.HOVER: pygame.Color(255, 255, 255),
                    UIComponentState.PRESSED: pygame.Color(240, 240, 240),
                    UIComponentState.DISABLED: pygame.Color(180, 180, 180),
                    UIComponentState.FOCUSED: pygame.Color(255, 255, 255),
                },
                "primary": {
                    UIComponentState.NORMAL: pygame.Color(255, 200, 0),
                    UIComponentState.HOVER: pygame.Color(255, 215, 40),
                    UIComponentState.PRESSED: pygame.Color(210, 160, 0),
                    UIComponentState.DISABLED: pygame.Color(140, 120, 60),
                    UIComponentState.FOCUSED: pygame.Color(255, 220, 60),
                },
                "accent": {
                    UIComponentState.NORMAL: pygame.Color(80, 190, 255),
                    UIComponentState.HOVER: pygame.Color(110, 220, 255),
                    UIComponentState.PRESSED: pygame.Color(40, 140, 200),
                    UIComponentState.DISABLED: pygame.Color(60, 120, 160),
                    UIComponentState.FOCUSED: pygame.Color(120, 230, 255),
                },
            }
        )

        self._border_widths["button"].update(
            {
                UIComponentState.NORMAL: 3,
                UIComponentState.HOVER: 4,
                UIComponentState.FOCUSED: 5,
            }
        )

        self._spacing.update(
            {
                "padding": 16,
                "padding_large": 28,
                "margin": 10,
                "margin_large": 18,
            }
        )

        self._font_aliases: Dict[str, str] = {
            "display": "arial",
            "body": "arial",
            "caption": "arial",
        }

    def get_font(self, font_name: str = "default", size: int = 18) -> pygame.font.Font:
        alias = self._font_aliases.get(font_name, font_name)
        try:
            if alias == "default":
                return super().get_font(alias, size)
            return pygame.font.SysFont(alias, size, bold=True)
        except Exception:
            return super().get_font("default", size)


def build_theme() -> IUITheme:
    """Factory helper returning the high-contrast theme instance."""

    return HighContrastTheme()

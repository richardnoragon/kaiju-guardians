#!/usr/bin/env python3
"""Unit tests for the beta UI theme."""

from __future__ import annotations

import pygame

from kaiju_guardians.ui.interfaces import UIComponentState
from kaiju_guardians.ui.themes.beta_theme import BetaTheme, build_theme

pygame.init()


def test_beta_theme_provides_accessible_primary_palette() -> None:
    theme = BetaTheme()

    primary_normal = theme.get_color("primary", UIComponentState.NORMAL)
    primary_focused = theme.get_color("primary", UIComponentState.FOCUSED)
    background = theme.get_color("background", UIComponentState.NORMAL)

    assert isinstance(primary_normal, pygame.Color)
    assert isinstance(background, pygame.Color)
    assert primary_normal != background
    assert primary_focused != primary_normal


def test_beta_theme_supplies_font_aliases() -> None:
    theme = BetaTheme()

    font = theme.get_font("body", size=20)

    assert isinstance(font, pygame.font.Font)
    assert font.size("Kaiju")


def test_build_theme_factory_returns_beta_theme() -> None:
    theme = build_theme()

    assert isinstance(theme, BetaTheme)
    assert theme.get_spacing("padding") >= 12

#!/usr/bin/env python3
"""Validate UI theme contrast ratios against WCAG 2.1 AA targets."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from typing import Dict, Iterable, List, Sequence

import pygame

from kaiju_guardians.ui.interfaces import UIComponentState
from kaiju_guardians.ui.themes.beta_theme import BetaTheme
from kaiju_guardians.ui.themes.high_contrast_theme import HighContrastTheme


@dataclass(frozen=True)
class ContrastCheck:
    """Descriptor for a foreground/background contrast threshold."""

    label: str
    foreground: str
    background: str
    foreground_state: UIComponentState
    background_state: UIComponentState
    threshold: float


THEME_FACTORIES: Dict[str, type] = {
    "beta": BetaTheme,
    "high-contrast": HighContrastTheme,
}

BASE_CHECKS: Sequence[ContrastCheck] = (
    ContrastCheck(
        label="Body text vs background",
        foreground="text",
        background="background",
        foreground_state=UIComponentState.NORMAL,
        background_state=UIComponentState.NORMAL,
        threshold=4.5,
    ),
    ContrastCheck(
        label="Disabled text vs background",
        foreground="text",
        background="background",
        foreground_state=UIComponentState.DISABLED,
        background_state=UIComponentState.NORMAL,
        threshold=3.0,
    ),
    ContrastCheck(
        label="Primary button vs background",
        foreground="primary",
        background="background",
        foreground_state=UIComponentState.NORMAL,
        background_state=UIComponentState.NORMAL,
        threshold=3.0,
    ),
    ContrastCheck(
        label="Accent vs background",
        foreground="accent",
        background="background",
        foreground_state=UIComponentState.NORMAL,
        background_state=UIComponentState.NORMAL,
        threshold=3.0,
    ),
)


def _relative_luminance(color: pygame.Color) -> float:
    def _channel(value: int) -> float:
        channel = value / 255.0
        if channel <= 0.03928:
            return channel / 12.92
        return ((channel + 0.055) / 1.055) ** 2.4

    red = _channel(color.r)
    green = _channel(color.g)
    blue = _channel(color.b)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def _contrast_ratio(
    foreground: pygame.Color,
    background: pygame.Color,
) -> float:
    lum_foreground = _relative_luminance(foreground)
    lum_background = _relative_luminance(background)
    lighter = max(lum_foreground, lum_background)
    darker = min(lum_foreground, lum_background)
    return (lighter + 0.05) / (darker + 0.05)


def _checks_for_theme(theme_key: str) -> Iterable[ContrastCheck]:
    checks: List[ContrastCheck] = list(BASE_CHECKS)
    if theme_key == "high-contrast":
        checks[0] = ContrastCheck(
            label="Body text vs background",
            foreground="text",
            background="background",
            foreground_state=UIComponentState.NORMAL,
            background_state=UIComponentState.NORMAL,
            threshold=7.0,
        )
        checks.append(
            ContrastCheck(
                label="Focused button vs background",
                foreground="primary",
                background="background",
                foreground_state=UIComponentState.FOCUSED,
                background_state=UIComponentState.NORMAL,
                threshold=4.5,
            )
        )
    return checks


def _evaluate_theme(theme_key: str) -> bool:
    theme_factory = THEME_FACTORIES[theme_key]
    theme = theme_factory()
    print(f"\n🎨 Evaluating theme '{theme_key}'")
    success = True
    for check in _checks_for_theme(theme_key):
        foreground = theme.get_color(
            check.foreground,
            check.foreground_state,
        )
        background = theme.get_color(
            check.background,
            check.background_state,
        )
        ratio = _contrast_ratio(foreground, background)
        passed = ratio >= check.threshold
        status = "PASS" if passed else "FAIL"
        print(
            "  • "
            f"{check.label:<32} ratio={ratio:.2f} "
            f"threshold={check.threshold:.2f} -> {status}"
        )
        if not passed:
            success = False
    return success


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--theme",
        dest="themes",
        action="append",
        choices=sorted(THEME_FACTORIES.keys()),
        help="Theme(s) to validate; defaults to all registered themes.",
    )
    args = parser.parse_args()

    themes = args.themes or sorted(THEME_FACTORIES.keys())

    pygame.font.init()

    overall_success = True
    print("🔎 Running WCAG contrast validation...")
    for theme_key in themes:
        overall_success = _evaluate_theme(theme_key) and overall_success

    if overall_success:
        print("\n✅ All requested themes meet the configured WCAG AA thresholds.")
        return 0

    print("\n❌ One or more themes failed the WCAG AA contrast thresholds.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

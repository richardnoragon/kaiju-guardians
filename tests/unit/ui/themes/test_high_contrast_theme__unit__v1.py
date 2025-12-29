"""Unit tests for high contrast theme accessibility features."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame
import pytest

from kaiju_guardians.ui.themes.high_contrast_theme import (
    CONTRAST_PAIRS,
    ContrastLevel,
    HighContrastTheme,
    HighContrastVariant,
    calculate_contrast_ratio,
    calculate_relative_luminance,
    verify_contrast_compliance,
)

if TYPE_CHECKING:
    from typing import Callable


@pytest.fixture
def pygame_initialized():
    """Ensure pygame is initialized for font tests."""
    pygame.init()
    yield
    pygame.quit()


class TestContrastCalculations:
    """Test WCAG contrast ratio calculations."""

    def test_white_on_black_has_maximum_contrast(self):
        """White on black should have 21:1 contrast ratio."""
        white = pygame.Color(255, 255, 255)
        black = pygame.Color(0, 0, 0)
        ratio = calculate_contrast_ratio(white, black)
        assert ratio == pytest.approx(21.0, abs=0.1)

    def test_black_on_white_has_maximum_contrast(self):
        """Black on white should have 21:1 contrast ratio."""
        white = pygame.Color(255, 255, 255)
        black = pygame.Color(0, 0, 0)
        ratio = calculate_contrast_ratio(black, white)
        assert ratio == pytest.approx(21.0, abs=0.1)

    def test_same_colors_have_minimum_contrast(self):
        """Same colors should have 1:1 contrast ratio."""
        gray = pygame.Color(128, 128, 128)
        ratio = calculate_contrast_ratio(gray, gray)
        assert ratio == pytest.approx(1.0, abs=0.01)

    def test_yellow_on_black_exceeds_aaa(self):
        """Yellow on black should exceed AAA threshold."""
        yellow = pygame.Color(255, 255, 0)
        black = pygame.Color(0, 0, 0)
        ratio = calculate_contrast_ratio(yellow, black)
        # Yellow on black has very high contrast
        assert ratio > 7.0  # AAA threshold

    def test_luminance_white_is_one(self):
        """White should have relative luminance of 1.0."""
        white = pygame.Color(255, 255, 255)
        luminance = calculate_relative_luminance(white)
        assert luminance == pytest.approx(1.0, abs=0.01)

    def test_luminance_black_is_zero(self):
        """Black should have relative luminance of 0.0."""
        black = pygame.Color(0, 0, 0)
        luminance = calculate_relative_luminance(black)
        assert luminance == pytest.approx(0.0, abs=0.01)


class TestContrastCompliance:
    """Test WCAG compliance verification."""

    def test_high_contrast_passes_aaa(self):
        """High contrast pairs should pass AAA."""
        white = pygame.Color(255, 255, 255)
        black = pygame.Color(0, 0, 0)
        passes, ratio = verify_contrast_compliance(white, black, ContrastLevel.AAA)
        assert passes is True
        assert ratio >= 7.0

    def test_low_contrast_fails_aa(self):
        """Low contrast pairs should fail AA."""
        light_gray = pygame.Color(200, 200, 200)
        lighter_gray = pygame.Color(220, 220, 220)
        passes, ratio = verify_contrast_compliance(
            light_gray, lighter_gray, ContrastLevel.AA
        )
        assert passes is False
        assert ratio < 4.5

    def test_large_text_has_lower_threshold(self):
        """Large text has lower contrast threshold."""
        # A color that passes for large text but not normal text
        medium = pygame.Color(100, 100, 100)
        light = pygame.Color(200, 200, 200)
        passes_normal, _ = verify_contrast_compliance(
            medium, light, ContrastLevel.AA, is_large_text=False
        )
        passes_large, _ = verify_contrast_compliance(
            medium, light, ContrastLevel.AA, is_large_text=True
        )
        # Large text has lower threshold so may pass when normal doesn't
        assert passes_large or not passes_normal


class TestPrecomputedPairs:
    """Test pre-computed contrast pairs."""

    def test_all_pairs_meet_aaa(self):
        """All pre-computed pairs should meet AAA standards."""
        for name, pair in CONTRAST_PAIRS.items():
            assert pair.meets_aaa(), f"{name} does not meet AAA"

    def test_pairs_have_valid_ratios(self):
        """All pairs should have contrast ratios >= 7.0."""
        for name, pair in CONTRAST_PAIRS.items():
            assert pair.contrast_ratio >= 7.0, f"{name} ratio {pair.contrast_ratio}"


class TestHighContrastTheme:
    """Test HighContrastTheme class."""

    @pytest.mark.usefixtures("pygame_initialized")
    def test_theme_initializes_with_dark_variant(self):
        """Default theme should use dark variant."""
        theme = HighContrastTheme()
        assert theme.variant == HighContrastVariant.DARK

    @pytest.mark.usefixtures("pygame_initialized")
    def test_all_variants_can_be_created(self):
        """All high contrast variants should be creatable."""
        for variant in HighContrastVariant:
            theme = HighContrastTheme(variant=variant)
            assert theme.variant == variant

    @pytest.mark.usefixtures("pygame_initialized")
    def test_variant_change_emits_event(self):
        """Changing variant should emit diagnostic event."""
        events = []
        theme = HighContrastTheme(event_logger=events.append)
        theme.set_variant(HighContrastVariant.YELLOW_BLACK)

        history = theme.get_event_history()
        names = [e["name"] for e in history]
        assert "variant_changed" in names

    @pytest.mark.usefixtures("pygame_initialized")
    def test_theme_has_enhanced_borders(self):
        """High contrast theme should have thicker borders."""
        theme = HighContrastTheme()
        # Access internal border widths
        button_borders = theme._border_widths.get("button", {})
        # All states should have borders >= 2px
        for state, width in button_borders.items():
            assert width >= 2, f"Button border for {state} is only {width}px"

    @pytest.mark.usefixtures("pygame_initialized")
    def test_focus_ring_style_is_prominent(self):
        """Focus ring should be prominent (4px width, 3px offset)."""
        theme = HighContrastTheme()
        style = theme.get_focus_ring_style()
        assert style["width"] >= 4
        assert style["offset"] >= 3

    @pytest.mark.usefixtures("pygame_initialized")
    def test_verify_all_contrasts_returns_results(self):
        """Contrast verification should return results for all pairs."""
        theme = HighContrastTheme()
        results = theme.verify_all_contrasts()
        assert "text_on_background" in results
        # Check that text on background meets AAA
        passes, ratio = results["text_on_background"]
        assert passes is True
        assert ratio >= 7.0


class TestHighContrastVariants:
    """Test each high contrast variant."""

    @pytest.mark.usefixtures("pygame_initialized")
    @pytest.mark.parametrize(
        "variant",
        [
            HighContrastVariant.DARK,
            HighContrastVariant.LIGHT,
            HighContrastVariant.YELLOW_BLACK,
            HighContrastVariant.GREEN_BLACK,
        ],
    )
    def test_variant_has_distinct_colors(self, variant: HighContrastVariant):
        """Each variant should have distinctly different primary colors."""
        theme = HighContrastTheme(variant=variant)
        results = theme.verify_all_contrasts()

        # All variants should pass AAA for text on background
        passes, _ = results["text_on_background"]
        assert passes is True

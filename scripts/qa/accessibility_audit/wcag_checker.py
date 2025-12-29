#!/usr/bin/env python3
"""WCAG 2.1 Compliance Checker.

Implements automated checks for Web Content Accessibility Guidelines 2.1
adapted for game UI contexts.

Reference: https://www.w3.org/WAI/WCAG21/quickref/
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class WCAGLevel(Enum):
    """WCAG conformance levels."""

    A = "A"  # Minimum level
    AA = "AA"  # Standard target for most applications
    AAA = "AAA"  # Highest level


class WCAGPrinciple(Enum):
    """WCAG POUR principles."""

    PERCEIVABLE = ("perceivable", "Information must be presentable to users")
    OPERABLE = ("operable", "Interface components must be operable")
    UNDERSTANDABLE = (
        "understandable",
        "Information and UI operation must be understandable",
    )
    ROBUST = ("robust", "Content must be robust enough for assistive technologies")

    @property
    def code(self) -> str:
        return self.value[0]

    @property
    def description(self) -> str:
        return self.value[1]


class CheckStatus(Enum):
    """Status of an accessibility check."""

    PASS = "pass"
    FAIL = "fail"
    PARTIAL = "partial"
    NOT_APPLICABLE = "not_applicable"
    MANUAL_REVIEW = "manual_review"


@dataclass
class WCAGCriterion:
    """Definition of a WCAG success criterion."""

    criterion_id: str  # e.g., "1.1.1"
    name: str
    level: WCAGLevel
    principle: WCAGPrinciple
    description: str
    game_relevance: str  # How this applies to games
    check_method: str  # How to verify

    def to_dict(self) -> Dict[str, Any]:
        return {
            "criterion_id": self.criterion_id,
            "name": self.name,
            "level": self.level.value,
            "principle": self.principle.code,
            "description": self.description,
            "game_relevance": self.game_relevance,
            "check_method": self.check_method,
        }


@dataclass
class WCAGResult:
    """Result of a WCAG criterion check."""

    criterion: WCAGCriterion
    status: CheckStatus
    findings: str
    evidence: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    severity: str = "medium"  # low, medium, high, critical
    remediation_effort: str = "medium"  # low, medium, high

    @property
    def passed(self) -> bool:
        return self.status in (CheckStatus.PASS, CheckStatus.NOT_APPLICABLE)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "criterion": self.criterion.to_dict(),
            "status": self.status.value,
            "findings": self.findings,
            "evidence": self.evidence,
            "recommendations": self.recommendations,
            "severity": self.severity,
            "remediation_effort": self.remediation_effort,
            "passed": self.passed,
        }


# Game-relevant WCAG 2.1 criteria
GAME_WCAG_CRITERIA: Tuple[WCAGCriterion, ...] = (
    # Perceivable
    WCAGCriterion(
        criterion_id="1.1.1",
        name="Non-text Content",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Provide text alternatives for non-text content",
        game_relevance="UI icons, HUD elements, and game graphics need text alternatives for screen readers",
        check_method="Verify all icons have alt text, check screen reader compatibility",
    ),
    WCAGCriterion(
        criterion_id="1.3.1",
        name="Info and Relationships",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Structure, relationships conveyed through presentation are programmatically determinable",
        game_relevance="Menu hierarchies, HUD layout, and UI groupings must be logically structured",
        check_method="Review UI component hierarchy, check focus order logic",
    ),
    WCAGCriterion(
        criterion_id="1.3.3",
        name="Sensory Characteristics",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Instructions don't rely solely on sensory characteristics",
        game_relevance="Tutorial and objective instructions should not rely only on color, shape, or sound",
        check_method="Review all instructions for multi-modal communication",
    ),
    WCAGCriterion(
        criterion_id="1.4.1",
        name="Use of Color",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Color is not the only visual means of conveying information",
        game_relevance="Health bars, status effects, and team indicators need non-color cues",
        check_method="Test with grayscale filter, verify colorblind modes",
    ),
    WCAGCriterion(
        criterion_id="1.4.3",
        name="Contrast (Minimum)",
        level=WCAGLevel.AA,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Text has contrast ratio of at least 4.5:1 (3:1 for large text)",
        game_relevance="All UI text must meet contrast requirements against game backgrounds",
        check_method="Measure contrast ratios for all text elements",
    ),
    WCAGCriterion(
        criterion_id="1.4.4",
        name="Resize Text",
        level=WCAGLevel.AA,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Text can be resized up to 200% without loss of functionality",
        game_relevance="Text scaling must work from 100% to 200% without truncation",
        check_method="Test all UI at 100%, 150%, and 200% text scaling",
    ),
    WCAGCriterion(
        criterion_id="1.4.6",
        name="Contrast (Enhanced)",
        level=WCAGLevel.AAA,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Text has contrast ratio of at least 7:1 (4.5:1 for large text)",
        game_relevance="High contrast mode should meet AAA requirements",
        check_method="Verify high contrast theme meets 7:1 ratio",
    ),
    WCAGCriterion(
        criterion_id="1.4.10",
        name="Reflow",
        level=WCAGLevel.AA,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="Content can be presented without loss of information or functionality at different viewport sizes",
        game_relevance="UI must adapt to different resolutions without horizontal scrolling",
        check_method="Test responsive layouts at all supported resolutions",
    ),
    WCAGCriterion(
        criterion_id="1.4.12",
        name="Text Spacing",
        level=WCAGLevel.AA,
        principle=WCAGPrinciple.PERCEIVABLE,
        description="No loss of content when text spacing is adjusted",
        game_relevance="UI should handle increased line height and letter spacing",
        check_method="Test with modified text spacing parameters",
    ),
    # Operable
    WCAGCriterion(
        criterion_id="2.1.1",
        name="Keyboard",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="All functionality available via keyboard",
        game_relevance="Complete game must be playable with keyboard only",
        check_method="Complete playthrough using only keyboard, no mouse",
    ),
    WCAGCriterion(
        criterion_id="2.1.2",
        name="No Keyboard Trap",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="Keyboard focus is never trapped",
        game_relevance="User can always navigate away from any UI element",
        check_method="Verify Escape key works, check for focus traps",
    ),
    WCAGCriterion(
        criterion_id="2.3.1",
        name="Three Flashes or Below Threshold",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="No content flashes more than 3 times per second",
        game_relevance="Combat effects, screen transitions must not cause seizures",
        check_method="Analyze animation frame rates, check flash frequency",
    ),
    WCAGCriterion(
        criterion_id="2.4.1",
        name="Bypass Blocks",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="Mechanism to bypass repeated content",
        game_relevance="Skip options for tutorials, cutscenes, and repetitive sequences",
        check_method="Verify skip functionality for all skippable content",
    ),
    WCAGCriterion(
        criterion_id="2.4.3",
        name="Focus Order",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="Focusable components receive focus in meaningful sequence",
        game_relevance="Menu navigation follows logical reading order",
        check_method="Tab through all menus, verify logical sequence",
    ),
    WCAGCriterion(
        criterion_id="2.4.7",
        name="Focus Visible",
        level=WCAGLevel.AA,
        principle=WCAGPrinciple.OPERABLE,
        description="Keyboard focus indicator is visible",
        game_relevance="Currently selected menu item is clearly highlighted",
        check_method="Verify focus indicator contrast and visibility",
    ),
    WCAGCriterion(
        criterion_id="2.5.1",
        name="Pointer Gestures",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="Functions using multipoint gestures can be operated with single pointer",
        game_relevance="Controller stick/d-pad alternatives for all actions",
        check_method="Test all actions with single-button alternatives",
    ),
    WCAGCriterion(
        criterion_id="2.5.4",
        name="Motion Actuation",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.OPERABLE,
        description="Motion-triggered functions can be disabled",
        game_relevance="Motion reduction settings for camera shake, screen effects",
        check_method="Verify motion reduction toggle disables all motion effects",
    ),
    # Understandable
    WCAGCriterion(
        criterion_id="3.1.1",
        name="Language of Page",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.UNDERSTANDABLE,
        description="Default language can be programmatically determined",
        game_relevance="Game language setting is properly declared",
        check_method="Verify language metadata in settings",
    ),
    WCAGCriterion(
        criterion_id="3.2.1",
        name="On Focus",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.UNDERSTANDABLE,
        description="Focus doesn't trigger unexpected context changes",
        game_relevance="Hovering over menu items doesn't trigger actions",
        check_method="Test focus behavior on all interactive elements",
    ),
    WCAGCriterion(
        criterion_id="3.2.2",
        name="On Input",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.UNDERSTANDABLE,
        description="Input doesn't trigger unexpected context changes without warning",
        game_relevance="Settings changes don't immediately alter gameplay unexpectedly",
        check_method="Verify confirmation dialogs for significant changes",
    ),
    WCAGCriterion(
        criterion_id="3.3.1",
        name="Error Identification",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.UNDERSTANDABLE,
        description="Input errors are identified and described",
        game_relevance="Invalid inputs in menus show clear error messages",
        check_method="Test error handling for all input fields",
    ),
    WCAGCriterion(
        criterion_id="3.3.2",
        name="Labels or Instructions",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.UNDERSTANDABLE,
        description="Labels or instructions provided for user input",
        game_relevance="All game controls have visible labels or tooltips",
        check_method="Verify all interactive elements have labels",
    ),
    # Robust
    WCAGCriterion(
        criterion_id="4.1.1",
        name="Parsing",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.ROBUST,
        description="Content follows specification rules for well-formed markup",
        game_relevance="UI data structures are valid and consistent",
        check_method="Validate UI schema against specifications",
    ),
    WCAGCriterion(
        criterion_id="4.1.2",
        name="Name, Role, Value",
        level=WCAGLevel.A,
        principle=WCAGPrinciple.ROBUST,
        description="UI components have accessible name, role, and state",
        game_relevance="Screen readers can identify all UI elements",
        check_method="Test with screen reader, verify announcements",
    ),
)


class WCAGChecker:
    """Checker for WCAG 2.1 compliance."""

    def __init__(
        self,
        target_level: WCAGLevel = WCAGLevel.AA,
        criteria: Optional[Tuple[WCAGCriterion, ...]] = None,
    ):
        self.target_level = target_level
        self.criteria = criteria or GAME_WCAG_CRITERIA
        self._results: List[WCAGResult] = []

    def get_applicable_criteria(self) -> List[WCAGCriterion]:
        """Get criteria applicable to target level."""
        level_order = [WCAGLevel.A, WCAGLevel.AA, WCAGLevel.AAA]
        target_idx = level_order.index(self.target_level)

        return [c for c in self.criteria if level_order.index(c.level) <= target_idx]

    def record_result(self, result: WCAGResult) -> None:
        """Record a check result."""
        self._results.append(result)

    def check_contrast_ratio(
        self,
        foreground: Tuple[int, int, int],
        background: Tuple[int, int, int],
    ) -> float:
        """
        Calculate contrast ratio between two colors.

        Uses WCAG 2.1 relative luminance formula.
        """

        def relative_luminance(rgb: Tuple[int, int, int]) -> float:
            def channel(c: int) -> float:
                c_srgb = c / 255
                if c_srgb <= 0.03928:
                    return c_srgb / 12.92
                return ((c_srgb + 0.055) / 1.055) ** 2.4

            r, g, b = rgb
            return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)

        l1 = relative_luminance(foreground)
        l2 = relative_luminance(background)

        lighter = max(l1, l2)
        darker = min(l1, l2)

        return (lighter + 0.05) / (darker + 0.05)

    def check_contrast_compliance(
        self,
        foreground: Tuple[int, int, int],
        background: Tuple[int, int, int],
        is_large_text: bool = False,
        target_level: Optional[WCAGLevel] = None,
    ) -> Tuple[bool, float]:
        """
        Check if contrast meets requirements.

        Returns (passes, actual_ratio).
        """
        ratio = self.check_contrast_ratio(foreground, background)
        level = target_level or self.target_level

        if level == WCAGLevel.AAA:
            threshold = 4.5 if is_large_text else 7.0
        else:
            threshold = 3.0 if is_large_text else 4.5

        return ratio >= threshold, ratio

    def analyze_color_for_colorblind(
        self,
        color: Tuple[int, int, int],
        colorblind_type: str = "deuteranopia",
    ) -> Tuple[int, int, int]:
        """
        Simulate how a color appears to colorblind users.

        Supports: protanopia, deuteranopia, tritanopia.
        """
        # Simplified simulation matrices
        # In production, use proper colorblind simulation
        r, g, b = color

        if colorblind_type == "protanopia":
            # Red-blind
            new_r = int(0.567 * r + 0.433 * g)
            new_g = int(0.558 * r + 0.442 * g)
            new_b = int(0.242 * g + 0.758 * b)
        elif colorblind_type == "deuteranopia":
            # Green-blind
            new_r = int(0.625 * r + 0.375 * g)
            new_g = int(0.700 * r + 0.300 * g)
            new_b = int(0.300 * g + 0.700 * b)
        elif colorblind_type == "tritanopia":
            # Blue-blind
            new_r = int(0.950 * r + 0.050 * g)
            new_g = int(0.433 * g + 0.567 * b)
            new_b = int(0.475 * g + 0.525 * b)
        else:
            return color

        return (
            max(0, min(255, new_r)),
            max(0, min(255, new_g)),
            max(0, min(255, new_b)),
        )

    def generate_report(
        self,
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate WCAG compliance report."""
        applicable = self.get_applicable_criteria()

        # Categorize results
        passed = [r for r in self._results if r.status == CheckStatus.PASS]
        failed = [r for r in self._results if r.status == CheckStatus.FAIL]
        partial = [r for r in self._results if r.status == CheckStatus.PARTIAL]
        manual = [r for r in self._results if r.status == CheckStatus.MANUAL_REVIEW]
        na = [r for r in self._results if r.status == CheckStatus.NOT_APPLICABLE]

        # Calculate compliance percentage
        checked = passed + failed + partial
        if checked:
            compliance_pct = (len(passed) / len(checked)) * 100
        else:
            compliance_pct = 0.0

        # Group by principle
        by_principle: Dict[str, List[WCAGResult]] = {}
        for result in self._results:
            principle = result.criterion.principle.code
            if principle not in by_principle:
                by_principle[principle] = []
            by_principle[principle].append(result)

        # Priority recommendations
        priority_recs = sorted(
            [r for r in failed if r.severity in ("critical", "high")],
            key=lambda x: 0 if x.severity == "critical" else 1,
        )[:5]

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "target_level": self.target_level.value,
            "summary": {
                "total_criteria": len(applicable),
                "checked": len(checked),
                "passed": len(passed),
                "failed": len(failed),
                "partial": len(partial),
                "manual_review": len(manual),
                "not_applicable": len(na),
                "compliance_percentage": compliance_pct,
                "meets_target": compliance_pct >= 100.0,
            },
            "by_principle": {
                principle: {
                    "total": len(results),
                    "passed": len([r for r in results if r.passed]),
                    "failed": len([r for r in results if not r.passed]),
                }
                for principle, results in by_principle.items()
            },
            "failures": [r.to_dict() for r in failed],
            "partial_compliance": [r.to_dict() for r in partial],
            "manual_review_needed": [r.to_dict() for r in manual],
            "priority_recommendations": [
                {
                    "criterion_id": r.criterion.criterion_id,
                    "name": r.criterion.name,
                    "severity": r.severity,
                    "findings": r.findings,
                    "recommendations": r.recommendations,
                }
                for r in priority_recs
            ],
            "all_results": [r.to_dict() for r in self._results],
        }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, default=str),
                encoding="utf-8",
            )

        return report


def get_wcag_checklist() -> List[Dict[str, Any]]:
    """Get WCAG criteria as a checklist for manual review."""
    return [c.to_dict() for c in GAME_WCAG_CRITERIA]

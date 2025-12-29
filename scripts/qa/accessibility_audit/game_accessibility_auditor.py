#!/usr/bin/env python3
"""Game Accessibility Auditor.

Implements comprehensive game accessibility auditing based on:
- Game Accessibility Guidelines (gameaccessibilityguidelines.com)
- Xbox Accessibility Guidelines
- AbleGamers Foundation best practices
- PlayStation Accessibility Guidelines
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class AccessibilityDomain(Enum):
    """Domains of game accessibility."""

    MOTOR = "motor"
    COGNITIVE = "cognitive"
    VISION = "vision"
    HEARING = "hearing"
    SPEECH = "speech"
    GENERAL = "general"


class AuditPriority(Enum):
    """Priority levels based on player impact."""

    BASIC = "basic"  # Should be addressed for any release
    INTERMEDIATE = "intermediate"  # Recommended for broad accessibility
    ADVANCED = "advanced"  # Best-in-class accessibility


class AuditStatus(Enum):
    """Status of an audit item."""

    IMPLEMENTED = "implemented"
    PARTIAL = "partial"
    NOT_IMPLEMENTED = "not_implemented"
    NOT_APPLICABLE = "not_applicable"
    NEEDS_REVIEW = "needs_review"


@dataclass
class AuditCriterion:
    """Definition of an accessibility audit criterion."""

    criterion_id: str
    name: str
    domain: AccessibilityDomain
    priority: AuditPriority
    description: str
    implementation_notes: str
    verification_method: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "criterion_id": self.criterion_id,
            "name": self.name,
            "domain": self.domain.value,
            "priority": self.priority.value,
            "description": self.description,
            "implementation_notes": self.implementation_notes,
            "verification_method": self.verification_method,
        }


@dataclass
class AuditResult:
    """Result of an accessibility audit check."""

    criterion: AuditCriterion
    status: AuditStatus
    findings: str
    evidence: List[str] = field(default_factory=list)
    implementation_quality: str = "good"  # poor, acceptable, good, excellent
    recommendations: List[str] = field(default_factory=list)
    player_impact: str = "medium"  # low, medium, high, critical

    @property
    def passed(self) -> bool:
        return self.status in (AuditStatus.IMPLEMENTED, AuditStatus.NOT_APPLICABLE)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "criterion": self.criterion.to_dict(),
            "status": self.status.value,
            "findings": self.findings,
            "evidence": self.evidence,
            "implementation_quality": self.implementation_quality,
            "recommendations": self.recommendations,
            "player_impact": self.player_impact,
            "passed": self.passed,
        }


# Comprehensive game accessibility criteria
GAME_ACCESSIBILITY_CRITERIA: Tuple[AuditCriterion, ...] = (
    # Motor Accessibility
    AuditCriterion(
        criterion_id="MOT-01",
        name="Remappable Controls",
        domain=AccessibilityDomain.MOTOR,
        priority=AuditPriority.BASIC,
        description="All controls can be remapped by the player",
        implementation_notes="Include both keyboard and controller remapping",
        verification_method="Verify all game actions can be rebound",
    ),
    AuditCriterion(
        criterion_id="MOT-02",
        name="Alternative Input Support",
        domain=AccessibilityDomain.MOTOR,
        priority=AuditPriority.INTERMEDIATE,
        description="Support for alternative input devices",
        implementation_notes="Xbox Adaptive Controller, switch access, etc.",
        verification_method="Test with alternative controllers",
    ),
    AuditCriterion(
        criterion_id="MOT-03",
        name="One-Handed Play",
        domain=AccessibilityDomain.MOTOR,
        priority=AuditPriority.INTERMEDIATE,
        description="Game can be played with one hand",
        implementation_notes="Left-hand and right-hand control schemes",
        verification_method="Complete game using only left/right controls",
    ),
    AuditCriterion(
        criterion_id="MOT-04",
        name="No Rapid Button Pressing",
        domain=AccessibilityDomain.MOTOR,
        priority=AuditPriority.BASIC,
        description="Avoid or provide alternatives to rapid button pressing",
        implementation_notes="Hold or single press alternatives for mashing",
        verification_method="Identify and test all QTE and mashing sequences",
    ),
    AuditCriterion(
        criterion_id="MOT-05",
        name="Timing Assistance",
        domain=AccessibilityDomain.MOTOR,
        priority=AuditPriority.INTERMEDIATE,
        description="Adjustable timing for timed events",
        implementation_notes="Extend time limits, larger timing windows",
        verification_method="Verify timing adjustments in difficulty settings",
    ),
    AuditCriterion(
        criterion_id="MOT-06",
        name="Auto-Aim/Aim Assist",
        domain=AccessibilityDomain.MOTOR,
        priority=AuditPriority.INTERMEDIATE,
        description="Aim assistance for players with motor impairments",
        implementation_notes="Configurable aim assist strength",
        verification_method="Test aim assist across all combat scenarios",
    ),
    # Cognitive Accessibility
    AuditCriterion(
        criterion_id="COG-01",
        name="Clear Objectives",
        domain=AccessibilityDomain.COGNITIVE,
        priority=AuditPriority.BASIC,
        description="Current objectives always clearly communicated",
        implementation_notes="Objective tracker, waypoints, and reminders",
        verification_method="Verify objective clarity at all game stages",
    ),
    AuditCriterion(
        criterion_id="COG-02",
        name="Tutorial System",
        domain=AccessibilityDomain.COGNITIVE,
        priority=AuditPriority.BASIC,
        description="Comprehensive, replayable tutorial",
        implementation_notes="Step-by-step with skip and replay options",
        verification_method="Test tutorial completeness and accessibility",
    ),
    AuditCriterion(
        criterion_id="COG-03",
        name="Difficulty Options",
        domain=AccessibilityDomain.COGNITIVE,
        priority=AuditPriority.BASIC,
        description="Multiple difficulty levels with clear descriptions",
        implementation_notes="Story mode, adjustable parameters",
        verification_method="Verify difficulty descriptions and gameplay impact",
    ),
    AuditCriterion(
        criterion_id="COG-04",
        name="Pause Anywhere",
        domain=AccessibilityDomain.COGNITIVE,
        priority=AuditPriority.BASIC,
        description="Game can be paused at any time",
        implementation_notes="Pause in combat, cutscenes, etc.",
        verification_method="Test pause in all game contexts",
    ),
    AuditCriterion(
        criterion_id="COG-05",
        name="Save System",
        domain=AccessibilityDomain.COGNITIVE,
        priority=AuditPriority.BASIC,
        description="Frequent save opportunities",
        implementation_notes="Auto-save, manual save, checkpoint frequency",
        verification_method="Verify save frequency and reliability",
    ),
    AuditCriterion(
        criterion_id="COG-06",
        name="Consistent UI",
        domain=AccessibilityDomain.COGNITIVE,
        priority=AuditPriority.INTERMEDIATE,
        description="Consistent interface patterns throughout",
        implementation_notes="Same buttons for same actions",
        verification_method="Audit UI consistency across all menus",
    ),
    # Vision Accessibility
    AuditCriterion(
        criterion_id="VIS-01",
        name="Colorblind Modes",
        domain=AccessibilityDomain.VISION,
        priority=AuditPriority.BASIC,
        description="Colorblind-friendly modes available",
        implementation_notes="Protanopia, deuteranopia, tritanopia support",
        verification_method="Test all colorblind modes for effectiveness",
    ),
    AuditCriterion(
        criterion_id="VIS-02",
        name="High Contrast Mode",
        domain=AccessibilityDomain.VISION,
        priority=AuditPriority.INTERMEDIATE,
        description="High contrast display option",
        implementation_notes="WCAG AAA contrast ratios",
        verification_method="Measure contrast ratios in high contrast mode",
    ),
    AuditCriterion(
        criterion_id="VIS-03",
        name="Text Scaling",
        domain=AccessibilityDomain.VISION,
        priority=AuditPriority.BASIC,
        description="Adjustable text size",
        implementation_notes="100% to 200% scaling minimum",
        verification_method="Test UI at all scaling levels",
    ),
    AuditCriterion(
        criterion_id="VIS-04",
        name="Screen Reader Support",
        domain=AccessibilityDomain.VISION,
        priority=AuditPriority.ADVANCED,
        description="Compatible with screen readers",
        implementation_notes="Menu narration, UI element announcements",
        verification_method="Test with NVDA/JAWS/VoiceOver",
    ),
    AuditCriterion(
        criterion_id="VIS-05",
        name="Visual Cue Alternatives",
        domain=AccessibilityDomain.VISION,
        priority=AuditPriority.INTERMEDIATE,
        description="Audio/haptic alternatives to visual cues",
        implementation_notes="Sound effects for visual-only indicators",
        verification_method="Play significant sections audio-only",
    ),
    AuditCriterion(
        criterion_id="VIS-06",
        name="Motion Reduction",
        domain=AccessibilityDomain.VISION,
        priority=AuditPriority.INTERMEDIATE,
        description="Option to reduce motion effects",
        implementation_notes="Screen shake, camera bob, particle effects",
        verification_method="Verify motion reduction settings work",
    ),
    # Hearing Accessibility
    AuditCriterion(
        criterion_id="AUD-01",
        name="Subtitles",
        domain=AccessibilityDomain.HEARING,
        priority=AuditPriority.BASIC,
        description="Full subtitles for all dialogue",
        implementation_notes="Speaker identification, customizable appearance",
        verification_method="Verify all dialogue has subtitles",
    ),
    AuditCriterion(
        criterion_id="AUD-02",
        name="Closed Captions",
        domain=AccessibilityDomain.HEARING,
        priority=AuditPriority.INTERMEDIATE,
        description="Captions for non-dialogue audio",
        implementation_notes="Sound effects, ambient audio, music cues",
        verification_method="Verify important audio is captioned",
    ),
    AuditCriterion(
        criterion_id="AUD-03",
        name="Visual Sound Indicators",
        domain=AccessibilityDomain.HEARING,
        priority=AuditPriority.INTERMEDIATE,
        description="Visual representation of important sounds",
        implementation_notes="Directional indicators, sound radar",
        verification_method="Test gameplay audio-free",
    ),
    AuditCriterion(
        criterion_id="AUD-04",
        name="Separate Volume Controls",
        domain=AccessibilityDomain.HEARING,
        priority=AuditPriority.BASIC,
        description="Independent volume for different audio types",
        implementation_notes="Music, SFX, voice, ambient volumes",
        verification_method="Verify all volume controls work independently",
    ),
    AuditCriterion(
        criterion_id="AUD-05",
        name="Visual Cue for Audio Events",
        domain=AccessibilityDomain.HEARING,
        priority=AuditPriority.INTERMEDIATE,
        description="Critical audio events have visual indicators",
        implementation_notes="Enemy sounds, item pickups, damage taken",
        verification_method="Play key sections with audio muted",
    ),
    # Speech Accessibility
    AuditCriterion(
        criterion_id="SPE-01",
        name="No Voice Required",
        domain=AccessibilityDomain.SPEECH,
        priority=AuditPriority.BASIC,
        description="Voice input not required for gameplay",
        implementation_notes="Alternative to voice commands",
        verification_method="Complete game without voice input",
    ),
    AuditCriterion(
        criterion_id="SPE-02",
        name="Text Chat Options",
        domain=AccessibilityDomain.SPEECH,
        priority=AuditPriority.BASIC,
        description="Text chat available in multiplayer",
        implementation_notes="Accessible text chat with presets",
        verification_method="Test multiplayer without voice",
    ),
    # General Accessibility
    AuditCriterion(
        criterion_id="GEN-01",
        name="Accessibility Menu",
        domain=AccessibilityDomain.GENERAL,
        priority=AuditPriority.BASIC,
        description="Dedicated accessibility settings menu",
        implementation_notes="Easy to find from main menu",
        verification_method="Locate accessibility menu from start",
    ),
    AuditCriterion(
        criterion_id="GEN-02",
        name="Settings Persistence",
        domain=AccessibilityDomain.GENERAL,
        priority=AuditPriority.BASIC,
        description="Accessibility settings persist across sessions",
        implementation_notes="Settings saved and loaded automatically",
        verification_method="Verify settings persist after restart",
    ),
    AuditCriterion(
        criterion_id="GEN-03",
        name="Skip Content",
        domain=AccessibilityDomain.GENERAL,
        priority=AuditPriority.INTERMEDIATE,
        description="Option to skip difficult or repetitive content",
        implementation_notes="Skip button for challenges, cutscenes",
        verification_method="Verify skip options are available",
    ),
    AuditCriterion(
        criterion_id="GEN-04",
        name="Accessibility Documentation",
        domain=AccessibilityDomain.GENERAL,
        priority=AuditPriority.BASIC,
        description="Clear documentation of accessibility features",
        implementation_notes="In-game and external documentation",
        verification_method="Review accessibility documentation",
    ),
)


class GameAccessibilityAuditor:
    """Auditor for comprehensive game accessibility."""

    def __init__(
        self,
        target_priority: AuditPriority = AuditPriority.INTERMEDIATE,
        criteria: Optional[Tuple[AuditCriterion, ...]] = None,
    ):
        self.target_priority = target_priority
        self.criteria = criteria or GAME_ACCESSIBILITY_CRITERIA
        self._results: List[AuditResult] = []

    def get_applicable_criteria(self) -> List[AuditCriterion]:
        """Get criteria applicable to target priority."""
        priority_order = [
            AuditPriority.BASIC,
            AuditPriority.INTERMEDIATE,
            AuditPriority.ADVANCED,
        ]
        target_idx = priority_order.index(self.target_priority)

        return [
            c for c in self.criteria if priority_order.index(c.priority) <= target_idx
        ]

    def get_criteria_by_domain(
        self,
        domain: AccessibilityDomain,
    ) -> List[AuditCriterion]:
        """Get criteria for a specific domain."""
        return [c for c in self.criteria if c.domain == domain]

    def record_result(self, result: AuditResult) -> None:
        """Record an audit result."""
        self._results.append(result)

    def generate_report(
        self,
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate comprehensive accessibility audit report."""
        applicable = self.get_applicable_criteria()

        # Categorize results
        implemented = [r for r in self._results if r.status == AuditStatus.IMPLEMENTED]
        partial = [r for r in self._results if r.status == AuditStatus.PARTIAL]
        not_implemented = [
            r for r in self._results if r.status == AuditStatus.NOT_IMPLEMENTED
        ]
        needs_review = [
            r for r in self._results if r.status == AuditStatus.NEEDS_REVIEW
        ]
        na = [r for r in self._results if r.status == AuditStatus.NOT_APPLICABLE]

        # Calculate scores
        checked = implemented + partial + not_implemented
        if checked:
            full_score = len(implemented) * 1.0
            partial_score = len(partial) * 0.5
            total_score = ((full_score + partial_score) / len(checked)) * 100
        else:
            total_score = 0.0

        # Domain analysis
        domain_analysis = {}
        for domain in AccessibilityDomain:
            domain_results = [r for r in self._results if r.criterion.domain == domain]
            if domain_results:
                domain_impl = len([r for r in domain_results if r.passed])
                domain_analysis[domain.value] = {
                    "total": len(domain_results),
                    "implemented": domain_impl,
                    "score": (domain_impl / len(domain_results)) * 100,
                }

        # Priority analysis
        priority_analysis = {}
        for priority in AuditPriority:
            priority_results = [
                r for r in self._results if r.criterion.priority == priority
            ]
            if priority_results:
                priority_impl = len([r for r in priority_results if r.passed])
                priority_analysis[priority.value] = {
                    "total": len(priority_results),
                    "implemented": priority_impl,
                    "score": (priority_impl / len(priority_results)) * 100,
                }

        # Generate prioritized recommendations
        recommendations = self._generate_recommendations()

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "target_priority": self.target_priority.value,
            "summary": {
                "total_criteria": len(applicable),
                "checked": len(checked),
                "implemented": len(implemented),
                "partial": len(partial),
                "not_implemented": len(not_implemented),
                "needs_review": len(needs_review),
                "not_applicable": len(na),
                "overall_score": total_score,
                "grade": self._score_to_grade(total_score),
            },
            "domain_analysis": domain_analysis,
            "priority_analysis": priority_analysis,
            "not_implemented": [r.to_dict() for r in not_implemented],
            "partial_implementation": [r.to_dict() for r in partial],
            "needs_review": [r.to_dict() for r in needs_review],
            "recommendations": recommendations,
            "all_results": [r.to_dict() for r in self._results],
            "certification_readiness": self._assess_certification_readiness(),
        }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, default=str),
                encoding="utf-8",
            )

        return report

    def _score_to_grade(self, score: float) -> str:
        """Convert score to letter grade."""
        if score >= 90:
            return "A"
        elif score >= 80:
            return "B"
        elif score >= 70:
            return "C"
        elif score >= 60:
            return "D"
        else:
            return "F"

    def _generate_recommendations(self) -> List[Dict[str, Any]]:
        """Generate prioritized recommendations."""
        recommendations = []

        # P0: Basic items not implemented
        for result in self._results:
            if (
                result.criterion.priority == AuditPriority.BASIC
                and result.status == AuditStatus.NOT_IMPLEMENTED
            ):
                recommendations.append(
                    {
                        "priority": "P0",
                        "criterion_id": result.criterion.criterion_id,
                        "name": result.criterion.name,
                        "domain": result.criterion.domain.value,
                        "impact": result.player_impact,
                        "findings": result.findings,
                        "recommendations": result.recommendations,
                    }
                )

        # P1: High impact items
        for result in self._results:
            if (
                result.player_impact in ("high", "critical")
                and result.status in (AuditStatus.NOT_IMPLEMENTED, AuditStatus.PARTIAL)
                and result.criterion.priority != AuditPriority.BASIC
            ):
                recommendations.append(
                    {
                        "priority": "P1",
                        "criterion_id": result.criterion.criterion_id,
                        "name": result.criterion.name,
                        "domain": result.criterion.domain.value,
                        "impact": result.player_impact,
                        "findings": result.findings,
                        "recommendations": result.recommendations,
                    }
                )

        # P2: Other improvements
        for result in self._results:
            if result.status == AuditStatus.PARTIAL and result.player_impact not in (
                "high",
                "critical",
            ):
                recommendations.append(
                    {
                        "priority": "P2",
                        "criterion_id": result.criterion.criterion_id,
                        "name": result.criterion.name,
                        "domain": result.criterion.domain.value,
                        "impact": result.player_impact,
                        "findings": result.findings,
                        "recommendations": result.recommendations,
                    }
                )

        return sorted(recommendations, key=lambda x: x["priority"])

    def _assess_certification_readiness(self) -> Dict[str, Any]:
        """Assess readiness for accessibility certifications."""
        basic_results = [
            r for r in self._results if r.criterion.priority == AuditPriority.BASIC
        ]
        basic_passed = [r for r in basic_results if r.passed]

        intermediate_results = [
            r
            for r in self._results
            if r.criterion.priority == AuditPriority.INTERMEDIATE
        ]
        intermediate_passed = [r for r in intermediate_results if r.passed]

        # AbleGamers APX certification approximation
        able_gamers_score = 0
        if basic_results:
            basic_pct = (len(basic_passed) / len(basic_results)) * 100
            able_gamers_score += basic_pct * 0.6  # Basic weighted 60%
        if intermediate_results:
            inter_pct = (len(intermediate_passed) / len(intermediate_results)) * 100
            able_gamers_score += inter_pct * 0.4  # Intermediate weighted 40%

        return {
            "able_gamers_apx_estimated_score": able_gamers_score,
            "able_gamers_apx_ready": able_gamers_score >= 70,
            "xbox_accessibility_ready": basic_pct >= 80 if basic_results else False,
            "basic_tier_complete": (
                len(basic_passed) == len(basic_results) if basic_results else True
            ),
            "intermediate_tier_complete": (
                len(intermediate_passed) == len(intermediate_results)
                if intermediate_results
                else True
            ),
            "recommendations_for_certification": [
                r.criterion.name for r in basic_results if not r.passed
            ][:5],
        }


def get_accessibility_checklist() -> List[Dict[str, Any]]:
    """Get accessibility criteria as a checklist."""
    return [c.to_dict() for c in GAME_ACCESSIBILITY_CRITERIA]


def get_criteria_by_domain() -> Dict[str, List[Dict[str, Any]]]:
    """Get accessibility criteria grouped by domain."""
    result: Dict[str, List[Dict[str, Any]]] = {}

    for domain in AccessibilityDomain:
        criteria = [
            c.to_dict() for c in GAME_ACCESSIBILITY_CRITERIA if c.domain == domain
        ]
        if criteria:
            result[domain.value] = criteria

    return result

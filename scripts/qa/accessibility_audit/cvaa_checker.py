#!/usr/bin/env python3
"""CVAA Compliance Checker.

Implements compliance checks for the 21st Century Communications and Video
Accessibility Act (CVAA) as it applies to video games.

The CVAA requires video game software that has communication features
(chat, voice communication) to be accessible to people with disabilities.

Reference: https://www.fcc.gov/consumers/guides/21st-century-communications-and-video-accessibility-act-cvaa
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class CVAACategory(Enum):
    """Categories of CVAA requirements."""

    TEXT_COMMUNICATION = "text_communication"
    VOICE_COMMUNICATION = "voice_communication"
    VIDEO_COMMUNICATION = "video_communication"
    ADVANCED_SERVICES = "advanced_services"
    EQUIPMENT = "equipment"


class CVAAStatus(Enum):
    """Status of a CVAA check."""

    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"
    PARTIAL = "partial"
    NOT_APPLICABLE = "not_applicable"
    WAIVER_ELIGIBLE = "waiver_eligible"  # May qualify for achievability waiver


@dataclass
class CVAARequirement:
    """Definition of a CVAA requirement."""

    requirement_id: str
    name: str
    category: CVAACategory
    description: str
    game_application: str  # How this applies to games
    check_method: str
    is_mandatory: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "requirement_id": self.requirement_id,
            "name": self.name,
            "category": self.category.value,
            "description": self.description,
            "game_application": self.game_application,
            "check_method": self.check_method,
            "is_mandatory": self.is_mandatory,
        }


@dataclass
class CVAAResult:
    """Result of a CVAA requirement check."""

    requirement: CVAARequirement
    status: CVAAStatus
    findings: str
    evidence: List[str] = field(default_factory=list)
    accessibility_features: List[str] = field(default_factory=list)
    remediation_notes: str = ""
    estimated_effort: str = "medium"  # low, medium, high

    @property
    def compliant(self) -> bool:
        return self.status in (CVAAStatus.COMPLIANT, CVAAStatus.NOT_APPLICABLE)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "requirement": self.requirement.to_dict(),
            "status": self.status.value,
            "findings": self.findings,
            "evidence": self.evidence,
            "accessibility_features": self.accessibility_features,
            "remediation_notes": self.remediation_notes,
            "estimated_effort": self.estimated_effort,
            "compliant": self.compliant,
        }


# CVAA requirements applicable to games
GAME_CVAA_REQUIREMENTS: Tuple[CVAARequirement, ...] = (
    # Text Communication
    CVAARequirement(
        requirement_id="CVAA-T01",
        name="Text Chat Accessibility",
        category=CVAACategory.TEXT_COMMUNICATION,
        description="Text chat must be accessible to users with vision disabilities",
        game_application="In-game text chat must support screen readers and text scaling",
        check_method="Test text chat with screen reader, verify text scaling works",
    ),
    CVAARequirement(
        requirement_id="CVAA-T02",
        name="Text Input Alternatives",
        category=CVAACategory.TEXT_COMMUNICATION,
        description="Alternative methods for text input for users with motor disabilities",
        game_application="Speech-to-text or predictive text for chat functionality",
        check_method="Verify alternative input methods are available",
    ),
    CVAARequirement(
        requirement_id="CVAA-T03",
        name="Text Display Options",
        category=CVAACategory.TEXT_COMMUNICATION,
        description="Customizable text display for readability",
        game_application="Adjustable font size, color, and contrast for chat text",
        check_method="Test chat display customization options",
    ),
    # Voice Communication
    CVAARequirement(
        requirement_id="CVAA-V01",
        name="Voice Chat Accessibility",
        category=CVAACategory.VOICE_COMMUNICATION,
        description="Voice chat accessible to users with hearing disabilities",
        game_application="Real-time speech-to-text captions for voice chat",
        check_method="Test voice-to-text captioning accuracy and latency",
    ),
    CVAARequirement(
        requirement_id="CVAA-V02",
        name="Text-to-Speech for Voice",
        category=CVAACategory.VOICE_COMMUNICATION,
        description="Text-to-speech for users who cannot use voice",
        game_application="TTS option to convert typed messages to voice output",
        check_method="Verify TTS converts messages clearly and promptly",
    ),
    CVAARequirement(
        requirement_id="CVAA-V03",
        name="Volume Controls",
        category=CVAACategory.VOICE_COMMUNICATION,
        description="Individual volume controls for voice communication",
        game_application="Per-player volume adjustment and master voice volume",
        check_method="Test volume control granularity and range",
    ),
    # Video Communication
    CVAARequirement(
        requirement_id="CVAA-VD01",
        name="Video Quality Options",
        category=CVAACategory.VIDEO_COMMUNICATION,
        description="Video quality adjustable for bandwidth considerations",
        game_application="Adjustable video quality for video chat if present",
        check_method="Verify video quality settings are accessible",
        is_mandatory=False,  # Only if video chat is present
    ),
    # Advanced Communication Services
    CVAARequirement(
        requirement_id="CVAA-A01",
        name="Emergency Communication",
        category=CVAACategory.ADVANCED_SERVICES,
        description="Access to emergency services must be accessible",
        game_application="If game includes emergency features, they must be accessible",
        check_method="Verify emergency communication accessibility",
        is_mandatory=False,  # Only if emergency features present
    ),
    CVAARequirement(
        requirement_id="CVAA-A02",
        name="Notification Accessibility",
        category=CVAACategory.ADVANCED_SERVICES,
        description="System notifications accessible to all users",
        game_application="Game notifications available in visual, audio, and haptic forms",
        check_method="Test notification accessibility across modalities",
    ),
    # Equipment/Interface
    CVAARequirement(
        requirement_id="CVAA-E01",
        name="Input Device Compatibility",
        category=CVAACategory.EQUIPMENT,
        description="Compatible with assistive technology input devices",
        game_application="Support for alternative controllers and input devices",
        check_method="Test with alternative controllers and accessibility devices",
    ),
    CVAARequirement(
        requirement_id="CVAA-E02",
        name="Output Device Compatibility",
        category=CVAACategory.EQUIPMENT,
        description="Compatible with assistive technology output devices",
        game_application="Compatible with screen readers and braille displays",
        check_method="Test output to assistive technology devices",
    ),
)


class CVAAChecker:
    """Checker for CVAA compliance."""

    def __init__(
        self,
        has_text_chat: bool = True,
        has_voice_chat: bool = False,
        has_video_chat: bool = False,
    ):
        self.has_text_chat = has_text_chat
        self.has_voice_chat = has_voice_chat
        self.has_video_chat = has_video_chat
        self._results: List[CVAAResult] = []

    def get_applicable_requirements(self) -> List[CVAARequirement]:
        """Get requirements applicable to this game's features."""
        applicable = []

        for req in GAME_CVAA_REQUIREMENTS:
            # Check category applicability
            if (
                req.category == CVAACategory.TEXT_COMMUNICATION
                and not self.has_text_chat
            ):
                continue
            if (
                req.category == CVAACategory.VOICE_COMMUNICATION
                and not self.has_voice_chat
            ):
                continue
            if (
                req.category == CVAACategory.VIDEO_COMMUNICATION
                and not self.has_video_chat
            ):
                continue

            applicable.append(req)

        return applicable

    def record_result(self, result: CVAAResult) -> None:
        """Record a compliance check result."""
        self._results.append(result)

    def check_text_chat_accessibility(
        self,
        has_screen_reader_support: bool,
        min_font_size: int,
        max_font_size: int,
        has_high_contrast: bool,
        has_speech_to_text: bool,
    ) -> CVAAResult:
        """Check text chat accessibility compliance."""
        req = next(r for r in GAME_CVAA_REQUIREMENTS if r.requirement_id == "CVAA-T01")

        features = []
        issues = []

        if has_screen_reader_support:
            features.append("Screen reader support")
        else:
            issues.append("Missing screen reader support")

        if max_font_size >= min_font_size * 2:
            features.append(f"Text scaling {min_font_size}px to {max_font_size}px")
        else:
            issues.append("Insufficient text scaling range")

        if has_high_contrast:
            features.append("High contrast mode")
        else:
            issues.append("Missing high contrast option")

        if has_speech_to_text:
            features.append("Speech-to-text input")

        if not issues:
            status = CVAAStatus.COMPLIANT
            findings = "All text communication accessibility requirements met"
        elif len(features) > len(issues):
            status = CVAAStatus.PARTIAL
            findings = f"Partial compliance: {', '.join(issues)}"
        else:
            status = CVAAStatus.NON_COMPLIANT
            findings = f"Non-compliant: {', '.join(issues)}"

        return CVAAResult(
            requirement=req,
            status=status,
            findings=findings,
            accessibility_features=features,
            evidence=issues if issues else ["All checks passed"],
        )

    def check_voice_chat_accessibility(
        self,
        has_voice_to_text: bool,
        has_text_to_speech: bool,
        has_volume_control: bool,
        has_per_user_volume: bool,
    ) -> CVAAResult:
        """Check voice chat accessibility compliance."""
        req = next(r for r in GAME_CVAA_REQUIREMENTS if r.requirement_id == "CVAA-V01")

        features = []
        issues = []

        if has_voice_to_text:
            features.append("Voice-to-text captioning")
        else:
            issues.append("Missing voice-to-text captions")

        if has_text_to_speech:
            features.append("Text-to-speech output")
        else:
            issues.append("Missing text-to-speech")

        if has_volume_control:
            features.append("Volume control")
        else:
            issues.append("Missing volume control")

        if has_per_user_volume:
            features.append("Per-user volume adjustment")

        if not issues:
            status = CVAAStatus.COMPLIANT
            findings = "All voice communication accessibility requirements met"
        elif len(features) >= len(issues):
            status = CVAAStatus.PARTIAL
            findings = f"Partial compliance: {', '.join(issues)}"
        else:
            status = CVAAStatus.NON_COMPLIANT
            findings = f"Non-compliant: {', '.join(issues)}"

        return CVAAResult(
            requirement=req,
            status=status,
            findings=findings,
            accessibility_features=features,
            evidence=issues if issues else ["All checks passed"],
        )

    def generate_report(
        self,
        output_path: Optional[Path] = None,
    ) -> Dict[str, Any]:
        """Generate CVAA compliance report."""
        applicable = self.get_applicable_requirements()

        compliant = [r for r in self._results if r.status == CVAAStatus.COMPLIANT]
        non_compliant = [
            r for r in self._results if r.status == CVAAStatus.NON_COMPLIANT
        ]
        partial = [r for r in self._results if r.status == CVAAStatus.PARTIAL]
        na = [r for r in self._results if r.status == CVAAStatus.NOT_APPLICABLE]
        waiver = [r for r in self._results if r.status == CVAAStatus.WAIVER_ELIGIBLE]

        # Calculate compliance
        checked = compliant + non_compliant + partial
        if checked:
            compliance_pct = (len(compliant) / len(checked)) * 100
        else:
            compliance_pct = 0.0

        # Mandatory requirements
        mandatory = [r for r in applicable if r.is_mandatory]
        mandatory_results = [
            res for res in self._results if res.requirement.is_mandatory
        ]
        mandatory_compliant = [
            r for r in mandatory_results if r.status == CVAAStatus.COMPLIANT
        ]

        report = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "game_features": {
                "has_text_chat": self.has_text_chat,
                "has_voice_chat": self.has_voice_chat,
                "has_video_chat": self.has_video_chat,
            },
            "summary": {
                "applicable_requirements": len(applicable),
                "checked": len(checked),
                "compliant": len(compliant),
                "non_compliant": len(non_compliant),
                "partial": len(partial),
                "not_applicable": len(na),
                "waiver_eligible": len(waiver),
                "compliance_percentage": compliance_pct,
                "mandatory_compliance": (
                    len(mandatory_compliant) / len(mandatory_results) * 100
                    if mandatory_results
                    else 100.0
                ),
            },
            "by_category": self._group_by_category(),
            "non_compliant_items": [r.to_dict() for r in non_compliant],
            "partial_compliance": [r.to_dict() for r in partial],
            "waiver_considerations": [r.to_dict() for r in waiver],
            "remediation_plan": self._generate_remediation_plan(non_compliant, partial),
            "all_results": [r.to_dict() for r in self._results],
        }

        if output_path:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(
                json.dumps(report, indent=2, default=str),
                encoding="utf-8",
            )

        return report

    def _group_by_category(self) -> Dict[str, Dict[str, int]]:
        """Group results by CVAA category."""
        categories: Dict[str, Dict[str, int]] = {}

        for result in self._results:
            cat = result.requirement.category.value
            if cat not in categories:
                categories[cat] = {"compliant": 0, "non_compliant": 0, "partial": 0}

            if result.status == CVAAStatus.COMPLIANT:
                categories[cat]["compliant"] += 1
            elif result.status == CVAAStatus.NON_COMPLIANT:
                categories[cat]["non_compliant"] += 1
            elif result.status == CVAAStatus.PARTIAL:
                categories[cat]["partial"] += 1

        return categories

    def _generate_remediation_plan(
        self,
        non_compliant: List[CVAAResult],
        partial: List[CVAAResult],
    ) -> List[Dict[str, Any]]:
        """Generate prioritized remediation plan."""
        plan = []

        # Priority 1: Mandatory non-compliant items
        for result in non_compliant:
            if result.requirement.is_mandatory:
                plan.append(
                    {
                        "priority": "P0",
                        "requirement_id": result.requirement.requirement_id,
                        "name": result.requirement.name,
                        "status": "non_compliant",
                        "findings": result.findings,
                        "remediation": result.remediation_notes
                        or "Address all identified gaps",
                        "effort": result.estimated_effort,
                    }
                )

        # Priority 2: Other non-compliant items
        for result in non_compliant:
            if not result.requirement.is_mandatory:
                plan.append(
                    {
                        "priority": "P1",
                        "requirement_id": result.requirement.requirement_id,
                        "name": result.requirement.name,
                        "status": "non_compliant",
                        "findings": result.findings,
                        "remediation": result.remediation_notes
                        or "Address identified gaps",
                        "effort": result.estimated_effort,
                    }
                )

        # Priority 3: Partial compliance
        for result in partial:
            plan.append(
                {
                    "priority": "P2",
                    "requirement_id": result.requirement.requirement_id,
                    "name": result.requirement.name,
                    "status": "partial",
                    "findings": result.findings,
                    "remediation": result.remediation_notes
                    or "Complete missing features",
                    "effort": result.estimated_effort,
                }
            )

        return plan


def get_cvaa_checklist() -> List[Dict[str, Any]]:
    """Get CVAA requirements as a checklist."""
    return [r.to_dict() for r in GAME_CVAA_REQUIREMENTS]

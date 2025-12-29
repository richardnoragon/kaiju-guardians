"""Feedback form models and validation for beta testing documentation.

This module provides dataclasses and validation for structured feedback
forms used in the beta testing program.

Created: 2025-12-23
Phase: 6.2 Beta Testing Documentation
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4


class FeedbackType(str, Enum):
    """Types of feedback submissions."""

    BUG_REPORT = "bug_report"
    UX_UI_FEEDBACK = "ux_ui_feedback"
    ACCESSIBILITY_ISSUE = "accessibility_issue"
    FEATURE_REQUEST = "feature_request"
    GENERAL_IMPRESSIONS = "general_impressions"
    SESSION_SUMMARY = "session_summary"


class Severity(str, Enum):
    """Bug/issue severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class BugCategory(str, Enum):
    """Bug report categories."""

    CRASH_FREEZE = "crash_freeze"
    PERFORMANCE = "performance"
    GAMEPLAY = "gameplay"
    UI_MENUS = "ui_menus"
    AUDIO = "audio"
    VISUAL_GRAPHICS = "visual_graphics"
    SAVE_LOAD = "save_load"
    MULTIPLAYER = "multiplayer"
    OTHER = "other"


class UXFeedbackType(str, Enum):
    """UX/UI feedback types."""

    NAVIGATION = "navigation"
    CLARITY = "clarity"
    VISUAL_DESIGN = "visual_design"
    RESPONSIVENESS = "responsiveness"
    CONSISTENCY = "consistency"
    ACCESSIBILITY = "accessibility"
    SUGGESTION = "suggestion"


class GameArea(str, Enum):
    """Game areas for feedback targeting."""

    MAIN_MENU = "main_menu"
    SETTINGS_MENU = "settings_menu"
    HUD = "hud"
    PAUSE_MENU = "pause_menu"
    INVENTORY = "inventory"
    MAP_OBJECTIVES = "map_objectives"
    DIALOGUE_SUBTITLES = "dialogue_subtitles"
    TUTORIAL = "tutorial"
    LOADING_SCREENS = "loading_screens"
    OTHER = "other"


class AccessibilityCategory(str, Enum):
    """Accessibility issue categories."""

    VISION = "vision"
    AUDIO = "audio"
    MOTOR = "motor"
    COGNITIVE = "cognitive"
    SCREEN_READER = "screen_reader"
    MULTIPLE = "multiple"


class UsabilityImpact(str, Enum):
    """Impact on accessibility/usability."""

    CANNOT_PLAY = "cannot_play"
    SIGNIFICANT_DIFFICULTY = "significant_difficulty"
    REQUIRES_WORKAROUND = "requires_workaround"
    MINOR_INCONVENIENCE = "minor_inconvenience"


class Sentiment(str, Enum):
    """User sentiment ratings."""

    LOVED_IT = "loved_it"
    LIKED_IT = "liked_it"
    NEUTRAL = "neutral"
    HAD_ISSUES = "had_issues"
    DISAPPOINTED = "disappointed"


class FeaturePriority(str, Enum):
    """Feature request priority (user opinion)."""

    ESSENTIAL = "essential"
    IMPORTANT = "important"
    NICE_TO_HAVE = "nice_to_have"
    OPTIONAL = "optional"


@dataclass
class Attachment:
    """File attachment metadata."""

    type: str  # screenshot, video, log, save, crash_dump, etc.
    filename: str
    size_bytes: Optional[int] = None
    url: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        result: Dict[str, Any] = {
            "type": self.type,
            "filename": self.filename,
        }
        if self.size_bytes is not None:
            result["size_bytes"] = self.size_bytes
        if self.url is not None:
            result["url"] = self.url
        return result


@dataclass
class SystemSpecs:
    """System specification details."""

    cpu: Optional[str] = None
    gpu: Optional[str] = None
    ram_gb: Optional[float] = None
    storage_type: Optional[str] = None
    os_version: Optional[str] = None
    gpu_driver_version: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            k: v
            for k, v in {
                "cpu": self.cpu,
                "gpu": self.gpu,
                "ram_gb": self.ram_gb,
                "storage_type": self.storage_type,
                "os_version": self.os_version,
                "gpu_driver_version": self.gpu_driver_version,
            }.items()
            if v is not None
        }


@dataclass
class EnvironmentDetails:
    """Game environment/settings details."""

    resolution: Optional[str] = None
    display_mode: Optional[str] = None
    graphics_settings: Optional[str] = None
    controller_type: Optional[str] = None
    accessibility_features: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        result: Dict[str, Any] = {}
        if self.resolution:
            result["resolution"] = self.resolution
        if self.display_mode:
            result["display_mode"] = self.display_mode
        if self.graphics_settings:
            result["graphics_settings"] = self.graphics_settings
        if self.controller_type:
            result["controller_type"] = self.controller_type
        if self.accessibility_features:
            result["accessibility_features"] = self.accessibility_features
        return result


@dataclass
class AccessibilitySettings:
    """Current accessibility settings state."""

    colorblind_mode: str = "off"
    high_contrast: str = "off"
    text_scale: str = "100"
    motion_reduction: str = "off"
    subtitles_enabled: bool = False
    screen_reader: str = "none"
    other_settings: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary."""
        return {
            "colorblind_mode": self.colorblind_mode,
            "high_contrast": self.high_contrast,
            "text_scale": self.text_scale,
            "motion_reduction": self.motion_reduction,
            "subtitles_enabled": self.subtitles_enabled,
            "screen_reader": self.screen_reader,
            "other_settings": self.other_settings,
        }


@dataclass
class BaseFeedback:
    """Base class for all feedback types."""

    feedback_id: UUID = field(default_factory=uuid4)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    build_version: str = ""
    tester_id: Optional[UUID] = None
    additional_notes: Optional[str] = None

    def _base_dict(self) -> Dict[str, Any]:
        """Return base fields as dictionary."""
        return {
            "feedback_id": str(self.feedback_id),
            "timestamp": self.timestamp.isoformat(),
            "build_version": self.build_version,
            "tester_id": str(self.tester_id) if self.tester_id else None,
            "additional_notes": self.additional_notes,
        }


@dataclass
class BugReport(BaseFeedback):
    """Bug report feedback submission."""

    platform: str = ""
    summary: str = ""
    severity: Severity = Severity.MEDIUM
    category: BugCategory = BugCategory.OTHER
    steps_to_reproduce: List[str] = field(default_factory=list)
    expected_behavior: str = ""
    actual_behavior: str = ""
    frequency: str = "sometimes"
    environment: EnvironmentDetails = field(default_factory=EnvironmentDetails)
    system_specs: SystemSpecs = field(default_factory=SystemSpecs)
    attachments: List[Attachment] = field(default_factory=list)
    telemetry_session_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON storage."""
        result = self._base_dict()
        result.update(
            {
                "report_id": result.pop("feedback_id"),
                "platform": self.platform,
                "summary": self.summary,
                "severity": self.severity.value,
                "category": self.category.value,
                "steps_to_reproduce": self.steps_to_reproduce,
                "expected_behavior": self.expected_behavior,
                "actual_behavior": self.actual_behavior,
                "frequency": self.frequency,
                "environment": self.environment.to_dict(),
                "system_specs": self.system_specs.to_dict(),
                "attachments": [a.to_dict() for a in self.attachments],
            }
        )
        if self.telemetry_session_id:
            result["telemetry_session_id"] = self.telemetry_session_id
        return result

    def validate(self) -> List[str]:
        """Validate required fields, return list of errors."""
        errors = []
        if not self.summary or len(self.summary) < 10:
            errors.append("Summary must be at least 10 characters")
        if not self.steps_to_reproduce:
            errors.append("At least one reproduction step required")
        if not self.expected_behavior:
            errors.append("Expected behavior is required")
        if not self.actual_behavior:
            errors.append("Actual behavior is required")
        if not self.platform:
            errors.append("Platform is required")
        return errors


@dataclass
class UXUIFeedback(BaseFeedback):
    """UX/UI feedback submission."""

    summary: str = ""
    feedback_type: UXFeedbackType = UXFeedbackType.SUGGESTION
    game_area: GameArea = GameArea.OTHER
    description: str = ""
    current_experience: Optional[str] = None
    desired_experience: Optional[str] = None
    impact: str = "moderate"
    user_context: Dict[str, str] = field(default_factory=dict)
    comparison: Optional[str] = None
    attachments: List[Attachment] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON storage."""
        result = self._base_dict()
        result.update(
            {
                "summary": self.summary,
                "feedback_type": self.feedback_type.value,
                "game_area": self.game_area.value,
                "description": self.description,
                "current_experience": self.current_experience,
                "desired_experience": self.desired_experience,
                "impact": self.impact,
                "user_context": self.user_context,
                "comparison": self.comparison,
                "attachments": [a.to_dict() for a in self.attachments],
            }
        )
        return result

    def validate(self) -> List[str]:
        """Validate required fields, return list of errors."""
        errors = []
        if not self.summary or len(self.summary) < 10:
            errors.append("Summary must be at least 10 characters")
        if not self.description or len(self.description) < 20:
            errors.append("Description must be at least 20 characters")
        return errors


@dataclass
class AccessibilityIssue(BaseFeedback):
    """Accessibility issue report."""

    summary: str = ""
    category: AccessibilityCategory = AccessibilityCategory.VISION
    severity: Severity = Severity.MEDIUM
    accessibility_settings: AccessibilitySettings = field(
        default_factory=AccessibilitySettings
    )
    location: str = ""
    description: str = ""
    expected_behavior: Optional[str] = None
    usability_impact: UsabilityImpact = UsabilityImpact.MINOR_INCONVENIENCE
    assistive_technology: Dict[str, str] = field(default_factory=dict)
    wcag_reference: Optional[str] = None
    workaround: Optional[str] = None
    attachments: List[Attachment] = field(default_factory=list)
    personal_context: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON storage."""
        result = self._base_dict()
        result.update(
            {
                "issue_id": result.pop("feedback_id"),
                "summary": self.summary,
                "category": self.category.value,
                "severity": self.severity.value,
                "accessibility_settings": self.accessibility_settings.to_dict(),
                "location": self.location,
                "description": self.description,
                "expected_behavior": self.expected_behavior,
                "usability_impact": self.usability_impact.value,
                "assistive_technology": self.assistive_technology,
                "wcag_reference": self.wcag_reference,
                "workaround": self.workaround,
                "attachments": [a.to_dict() for a in self.attachments],
                "personal_context": self.personal_context,
            }
        )
        return result

    def validate(self) -> List[str]:
        """Validate required fields, return list of errors."""
        errors = []
        if not self.summary or len(self.summary) < 10:
            errors.append("Summary must be at least 10 characters")
        if not self.location or len(self.location) < 5:
            errors.append("Location must be at least 5 characters")
        if not self.description or len(self.description) < 20:
            errors.append("Description must be at least 20 characters")
        return errors


@dataclass
class FeatureRequest(BaseFeedback):
    """Feature request submission."""

    summary: str = ""
    category: str = "other"
    priority: FeaturePriority = FeaturePriority.NICE_TO_HAVE
    description: str = ""
    problem_solved: Optional[str] = None
    proposed_implementation: Optional[str] = None
    user_stories: List[Dict[str, str]] = field(default_factory=list)
    similar_features: Optional[str] = None
    potential_downsides: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON storage."""
        result = self._base_dict()
        result.update(
            {
                "request_id": result.pop("feedback_id"),
                "summary": self.summary,
                "category": self.category,
                "priority": self.priority.value,
                "description": self.description,
                "problem_solved": self.problem_solved,
                "proposed_implementation": self.proposed_implementation,
                "user_stories": self.user_stories,
                "similar_features": self.similar_features,
                "potential_downsides": self.potential_downsides,
            }
        )
        return result

    def validate(self) -> List[str]:
        """Validate required fields, return list of errors."""
        errors = []
        if not self.summary or len(self.summary) < 10:
            errors.append("Summary must be at least 10 characters")
        if not self.description or len(self.description) < 20:
            errors.append("Description must be at least 20 characters")
        return errors


@dataclass
class GeneralImpressions(BaseFeedback):
    """General impressions feedback submission."""

    total_play_time_hours: float = 0.0
    overall_rating: int = 5
    sentiment: Sentiment = Sentiment.NEUTRAL
    enjoyed_most: List[str] = field(default_factory=list)
    could_be_improved: List[str] = field(default_factory=list)
    memorable_moment: Optional[str] = None
    areas_experienced: List[str] = field(default_factory=list)
    comparison_to_expectations: str = "met"
    nps_score: int = 5
    target_audience_fit: str = "mostly_appropriate"
    target_audience_concerns: Optional[str] = None
    likelihood_to_play: str = "wait_for_reviews"
    free_form_feedback: str = ""
    testimonial_consent: bool = False
    testimonial_quote: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for JSON storage."""
        result = self._base_dict()
        result.update(
            {
                "impression_id": result.pop("feedback_id"),
                "total_play_time_hours": self.total_play_time_hours,
                "overall_rating": self.overall_rating,
                "sentiment": self.sentiment.value,
                "enjoyed_most": self.enjoyed_most,
                "could_be_improved": self.could_be_improved,
                "memorable_moment": self.memorable_moment,
                "areas_experienced": self.areas_experienced,
                "comparison_to_expectations": self.comparison_to_expectations,
                "nps_score": self.nps_score,
                "target_audience_fit": self.target_audience_fit,
                "target_audience_concerns": self.target_audience_concerns,
                "likelihood_to_play": self.likelihood_to_play,
                "free_form_feedback": self.free_form_feedback,
                "testimonial_consent": self.testimonial_consent,
                "testimonial_quote": self.testimonial_quote,
            }
        )
        return result

    def validate(self) -> List[str]:
        """Validate required fields, return list of errors."""
        errors = []
        if self.overall_rating < 1 or self.overall_rating > 10:
            errors.append("Overall rating must be between 1 and 10")
        if not self.enjoyed_most:
            errors.append("At least one thing enjoyed is required")
        if not self.could_be_improved:
            errors.append("At least one improvement suggestion is required")
        if not self.free_form_feedback or len(self.free_form_feedback) < 20:
            errors.append("Free form feedback must be at least 20 characters")
        return errors


class FeedbackFormValidator:
    """Validator for feedback form submissions using JSON schemas."""

    SCHEMA_DIR = (
        Path(__file__).parent.parent.parent.parent / "config" / "schemas" / "feedback"
    )

    SCHEMA_FILES = {
        FeedbackType.BUG_REPORT: "bug_report_schema.json",
        FeedbackType.UX_UI_FEEDBACK: "ux_ui_feedback_schema.json",
        FeedbackType.ACCESSIBILITY_ISSUE: "accessibility_issue_schema.json",
        FeedbackType.FEATURE_REQUEST: "feature_request_schema.json",
        FeedbackType.GENERAL_IMPRESSIONS: "general_impressions_schema.json",
    }

    def __init__(self) -> None:
        """Initialize the validator."""
        self._schemas: Dict[FeedbackType, Dict[str, Any]] = {}

    def _load_schema(self, feedback_type: FeedbackType) -> Dict[str, Any]:
        """Load a JSON schema for the given feedback type."""
        if feedback_type in self._schemas:
            return self._schemas[feedback_type]

        schema_file = self.SCHEMA_DIR / self.SCHEMA_FILES.get(feedback_type, "")

        if not schema_file.exists():
            return {}

        with open(schema_file, "r", encoding="utf-8") as f:
            schema = json.load(f)

        self._schemas[feedback_type] = schema
        return schema

    def validate(self, feedback_type: FeedbackType, data: Dict[str, Any]) -> List[str]:
        """
        Validate feedback data against the schema.

        Args:
            feedback_type: The type of feedback being validated
            data: The feedback data as a dictionary

        Returns:
            List of validation error messages (empty if valid)
        """
        schema = self._load_schema(feedback_type)
        if not schema:
            return ["No schema found for feedback type"]

        errors = []

        # Check required fields
        required = schema.get("required", [])
        for field_name in required:
            if field_name not in data or data[field_name] is None:
                errors.append(f"Missing required field: {field_name}")
            elif isinstance(data[field_name], str) and not data[field_name].strip():
                errors.append(f"Required field is empty: {field_name}")

        # Check enum values
        properties = schema.get("properties", {})
        for field_name, field_schema in properties.items():
            if field_name in data and "enum" in field_schema:
                if data[field_name] not in field_schema["enum"]:
                    errors.append(
                        f"Invalid value for {field_name}: {data[field_name]}. "
                        f"Must be one of: {field_schema['enum']}"
                    )

        # Check string lengths
        for field_name, field_schema in properties.items():
            if field_name in data and field_schema.get("type") == "string":
                value = data[field_name]
                if value is not None:
                    min_len = field_schema.get("minLength", 0)
                    max_len = field_schema.get("maxLength", float("inf"))
                    if len(value) < min_len:
                        errors.append(
                            f"{field_name} must be at least {min_len} characters"
                        )
                    if len(value) > max_len:
                        errors.append(
                            f"{field_name} must be at most {max_len} characters"
                        )

        return errors

    def get_required_fields(self, feedback_type: FeedbackType) -> List[str]:
        """Get list of required fields for a feedback type."""
        schema = self._load_schema(feedback_type)
        return schema.get("required", [])

    def get_enum_values(
        self, feedback_type: FeedbackType, field_name: str
    ) -> List[str]:
        """Get allowed enum values for a field."""
        schema = self._load_schema(feedback_type)
        properties = schema.get("properties", {})
        field_schema = properties.get(field_name, {})
        return field_schema.get("enum", [])


def create_bug_report(
    summary: str,
    severity: str,
    category: str,
    steps: List[str],
    expected: str,
    actual: str,
    platform: str = "windows",
    build_version: str = "0.9.0-beta.1",
    tester_id: Optional[str] = None,
) -> BugReport:
    """Factory function to create a bug report."""
    return BugReport(
        build_version=build_version,
        tester_id=UUID(tester_id) if tester_id else None,
        platform=platform,
        summary=summary,
        severity=Severity(severity),
        category=BugCategory(category),
        steps_to_reproduce=steps,
        expected_behavior=expected,
        actual_behavior=actual,
    )


def create_accessibility_issue(
    summary: str,
    category: str,
    severity: str,
    location: str,
    description: str,
    usability_impact: str,
    accessibility_settings: Optional[Dict[str, Any]] = None,
    build_version: str = "0.9.0-beta.1",
    tester_id: Optional[str] = None,
) -> AccessibilityIssue:
    """Factory function to create an accessibility issue report."""
    settings = AccessibilitySettings()
    if accessibility_settings:
        settings.colorblind_mode = accessibility_settings.get("colorblind_mode", "off")
        settings.high_contrast = accessibility_settings.get("high_contrast", "off")
        settings.text_scale = accessibility_settings.get("text_scale", "100")
        settings.motion_reduction = accessibility_settings.get(
            "motion_reduction", "off"
        )
        settings.subtitles_enabled = accessibility_settings.get(
            "subtitles_enabled", False
        )
        settings.screen_reader = accessibility_settings.get("screen_reader", "none")

    return AccessibilityIssue(
        build_version=build_version,
        tester_id=UUID(tester_id) if tester_id else None,
        summary=summary,
        category=AccessibilityCategory(category),
        severity=Severity(severity),
        accessibility_settings=settings,
        location=location,
        description=description,
        usability_impact=UsabilityImpact(usability_impact),
    )

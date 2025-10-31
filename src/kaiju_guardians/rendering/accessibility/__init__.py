"""Accessibility rendering helpers and profile management."""

from .colorblind_shaders import (
    ColorblindShader,
    ColorblindShaderEvent,
    apply_color_transform,
    apply_palette_transform,
)
from .colorblind_shaders import get_matrix as get_colorblind_matrix
from .conflict_resolver import (
    AccessibilityConflictResolver,
    ConflictResolutionResult,
    ConflictResolverEvent,
)
from .models import (
    AccessibilityProfile,
    AccessibilityProfileValidationError,
    InputModality,
    MotionReductionLevel,
    ProfileDict,
    TextScale,
    profile_from_dict,
    profile_to_dict,
    profile_to_snapshot,
    validate_profile,
)
from .profile_service import (
    AccessibilityProfileService,
    ProfileServiceEvent,
)

__all__ = [
    "ColorblindShader",
    "ColorblindShaderEvent",
    "apply_color_transform",
    "apply_palette_transform",
    "get_colorblind_matrix",
    "AccessibilityProfile",
    "AccessibilityProfileService",
    "AccessibilityProfileValidationError",
    "AccessibilityConflictResolver",
    "ProfileDict",
    "ProfileServiceEvent",
    "ConflictResolutionResult",
    "ConflictResolverEvent",
    "InputModality",
    "MotionReductionLevel",
    "TextScale",
    "profile_to_snapshot",
    "profile_from_dict",
    "profile_to_dict",
    "validate_profile",
]

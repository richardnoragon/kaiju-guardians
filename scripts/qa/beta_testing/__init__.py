"""Beta Testing Management Package.

Provides tools for managing beta tester recruitment, registration,
demographics tracking, and testing panel coordination.
"""

from .beta_tester_registry import (
    AccessibilityNeed,
    AgeGroup,
    BetaTester,
    BetaTesterRegistry,
    GeographicRegion,
    IncentiveType,
    RecruitmentChannel,
    TesterStatus,
)
from .demographics_analyzer import (
    DemographicsAnalyzer,
    DemographicsReport,
)
from .recruitment_manager import (
    RecruitmentCampaign,
    RecruitmentManager,
    RecruitmentTarget,
)

__all__ = [
    "BetaTesterRegistry",
    "BetaTester",
    "TesterStatus",
    "AgeGroup",
    "AccessibilityNeed",
    "GeographicRegion",
    "RecruitmentChannel",
    "IncentiveType",
    "RecruitmentManager",
    "RecruitmentCampaign",
    "RecruitmentTarget",
    "DemographicsAnalyzer",
    "DemographicsReport",
]

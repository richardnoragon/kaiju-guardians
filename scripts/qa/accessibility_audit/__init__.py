"""Accessibility Compliance Audit Tools.

Provides infrastructure for:
- WCAG 2.1 compliance checking
- CVAA compliance verification
- Game accessibility best practices audit
- Automated accessibility testing
"""

from .compliance_report import (
    ComplianceReport,
    ComplianceSection,
    ComplianceStandard,
    OverallCompliance,
    UnifiedComplianceReporter,
    create_quick_report,
)
from .cvaa_checker import (
    GAME_CVAA_REQUIREMENTS,
    CVAACategory,
    CVAAChecker,
    CVAARequirement,
    CVAAResult,
    CVAAStatus,
)
from .game_accessibility_auditor import (
    GAME_ACCESSIBILITY_CRITERIA,
    AccessibilityDomain,
    AuditCriterion,
    AuditPriority,
    AuditResult,
    AuditStatus,
    GameAccessibilityAuditor,
    get_accessibility_checklist,
    get_criteria_by_domain,
)
from .wcag_checker import (
    GAME_WCAG_CRITERIA,
    CheckStatus,
    WCAGChecker,
    WCAGCriterion,
    WCAGLevel,
    WCAGPrinciple,
    WCAGResult,
)

__all__ = [
    # WCAG
    "WCAGChecker",
    "WCAGCriterion",
    "WCAGResult",
    "WCAGLevel",
    "WCAGPrinciple",
    "CheckStatus",
    "GAME_WCAG_CRITERIA",
    # CVAA
    "CVAAChecker",
    "CVAARequirement",
    "CVAAResult",
    "CVAACategory",
    "CVAAStatus",
    "GAME_CVAA_REQUIREMENTS",
    # Game Accessibility
    "GameAccessibilityAuditor",
    "AuditCriterion",
    "AuditResult",
    "AuditStatus",
    "AuditPriority",
    "AccessibilityDomain",
    "GAME_ACCESSIBILITY_CRITERIA",
    "get_accessibility_checklist",
    "get_criteria_by_domain",
    # Unified Reporting
    "UnifiedComplianceReporter",
    "ComplianceReport",
    "ComplianceSection",
    "ComplianceStandard",
    "OverallCompliance",
    "create_quick_report",
]

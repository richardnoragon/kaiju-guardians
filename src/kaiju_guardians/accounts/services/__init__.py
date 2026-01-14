"""
Service layer for the Accounts module.

This package contains business logic implementations for:
- Permission checking and role-based access control
- User registration and authentication
- Profile management
- Session management and login/logout
- Achievement unlocking and tracking
- Guardian consent workflows
- Account settings management
"""

from .account_service import AccountCreationResult, AccountService, AccountUpdateResult
from .achievement_service import (
    AchievementConditionNotMetError,
    AchievementInactiveError,
    AchievementNotFoundError,
    AchievementObserver,
    AchievementProgressResult,
    AchievementService,
    AchievementUnlockResult,
    IAchievementObserver,
    UserAchievementStats,
)
from .audit_service import (
    AuditLogError,
    AuditQueryResult,
    AuditService,
    AuditServiceError,
    AuditStatistics,
    UserActivitySummary,
)
from .feature_flag_service import (
    CachedFeatureFlags,
    FeatureAccessResult,
    FeatureDisabledError,
    FeatureFlagService,
    FeatureFlagServiceError,
    FeatureFlagStatistics,
    FeatureNotFoundError,
    FeatureToggleResult,
)
from .permission_service import CachedPermissions, PermissionService
from .session_manager import (
    AccountInactiveError,
    AlreadyLoggedInError,
    LoginResult,
    LogoutResult,
    NotLoggedInError,
    SessionError,
    SessionExpiredError,
    SessionManager,
)

__all__ = [
    # Permission Service
    "PermissionService",
    "CachedPermissions",
    # Account Service
    "AccountService",
    "AccountCreationResult",
    "AccountUpdateResult",
    # Session Manager
    "SessionManager",
    "LoginResult",
    "LogoutResult",
    "SessionError",
    "NotLoggedInError",
    "AlreadyLoggedInError",
    "SessionExpiredError",
    "AccountInactiveError",
    # Achievement Service
    "AchievementService",
    "AchievementUnlockResult",
    "AchievementProgressResult",
    "UserAchievementStats",
    "AchievementObserver",
    "IAchievementObserver",
    "AchievementNotFoundError",
    "AchievementInactiveError",
    "AchievementConditionNotMetError",
    # Audit Service
    "AuditService",
    "AuditQueryResult",
    "AuditStatistics",
    "UserActivitySummary",
    "AuditServiceError",
    "AuditLogError",
    # Feature Flag Service
    "FeatureFlagService",
    "FeatureToggleResult",
    "FeatureAccessResult",
    "FeatureFlagStatistics",
    "CachedFeatureFlags",
    "FeatureFlagServiceError",
    "FeatureNotFoundError",
    "FeatureDisabledError",
]

"""Admin tools module for the Accounts system.

This package provides admin-specific functionality including:
- Admin panel for user management
- Role assignment and management
- Feature flag toggles
- Audit log viewing
- Role simulation for testing
"""

from .panel import (  # Exceptions; Enums; Data Classes; Main Class; Factory Functions
    AdminPanel,
    AdminPanelConfig,
    AdminPanelError,
    AdminPanelState,
    AdminPanelStatistics,
    AdminPanelTab,
    AdminPermissionDeniedError,
    AuditLogFilter,
    AuditLogItem,
    AuditLogResult,
    FeatureFlagItem,
    FeatureFlagNotFoundError,
    FeatureFlagToggleResult,
    RoleAssignmentError,
    RoleAssignmentRequest,
    RoleAssignmentResult,
    RoleNotFoundError,
    RoleSimulationContext,
    RoleSimulationError,
    RoleSimulationResult,
    SortOrder,
    UserListFilter,
    UserListItem,
    UserListResult,
    UserNotFoundError,
    create_admin_panel,
)

__all__ = [
    # Exceptions
    "AdminPanelError",
    "AdminPermissionDeniedError",
    "UserNotFoundError",
    "RoleNotFoundError",
    "FeatureFlagNotFoundError",
    "RoleAssignmentError",
    "RoleSimulationError",
    # Enums
    "AdminPanelState",
    "AdminPanelTab",
    "SortOrder",
    # Data Classes
    "AdminPanelConfig",
    "UserListFilter",
    "UserListItem",
    "UserListResult",
    "RoleAssignmentRequest",
    "RoleAssignmentResult",
    "FeatureFlagItem",
    "FeatureFlagToggleResult",
    "AuditLogFilter",
    "AuditLogItem",
    "AuditLogResult",
    "RoleSimulationContext",
    "RoleSimulationResult",
    "AdminPanelStatistics",
    # Main Class
    "AdminPanel",
    # Factory Functions
    "create_admin_panel",
]

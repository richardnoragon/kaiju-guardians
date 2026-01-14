"""Admin Panel for the Accounts system.

This module provides the AdminPanel class for managing users, roles,
feature flags, and viewing audit logs in the Kaiju Guardians system.

The AdminPanel provides:
- User list view with filtering and pagination
- Role assignment and removal UI
- Feature flag toggle management
- Audit log viewer with filtering
- Role simulation for testing
- Permission-based access control
- Pygame-gui rendering integration

Design Decision (UC-008):
    Account UI uses a **Dedicated Manager Screen** pattern - a single
    AccountManagerScreen handles all account-related sub-screens internally.
    The AdminPanel is part of this pattern, providing admin-specific
    functionality within the account management system.

Implementation Notes (2025-12-29):
    - Uses dependency injection for service integration
    - All operations require appropriate permissions
    - Role simulation allows admins to test as different roles
    - Audit logging for all administrative actions
    - Optional pygame-gui rendering support
"""

import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Protocol,
    Set,
    Tuple,
    Type,
    TypeVar,
    Union,
)

# Optional pygame import for type hints and rendering
try:
    import pygame

    PYGAME_AVAILABLE = True
except ImportError:
    pygame = None  # type: ignore
    PYGAME_AVAILABLE = False

# Optional pygame_gui import for UI rendering
try:
    import pygame_gui

    PYGAME_GUI_AVAILABLE = True
except ImportError:
    pygame_gui = None  # type: ignore
    PYGAME_GUI_AVAILABLE = False

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time with timezone info.

    Returns:
        Current datetime in UTC timezone.

    Note:
        This helper function replaces deprecated datetime.utcnow()
        with datetime.now(timezone.utc) for Python 3.12+ compatibility.
    """
    return datetime.now(timezone.utc)


# =============================================================================
# Exceptions
# =============================================================================


class AdminPanelError(Exception):
    """Base exception for admin panel-related errors."""

    pass


class AdminPermissionDeniedError(AdminPanelError):
    """Raised when a user lacks admin privileges."""

    def __init__(
        self,
        user_id: Optional[str] = None,
        required_permission: Optional[str] = None,
        message: Optional[str] = None,
    ):
        self.user_id = user_id
        self.required_permission = required_permission
        error_msg = message or "Admin permission denied"
        if required_permission:
            error_msg = f"Permission denied: requires '{required_permission}'"
        super().__init__(error_msg)


class UserNotFoundError(AdminPanelError):
    """Raised when a user cannot be found."""

    def __init__(self, user_id: str, message: Optional[str] = None):
        self.user_id = user_id
        error_msg = message or f"User not found: {user_id}"
        super().__init__(error_msg)


class RoleNotFoundError(AdminPanelError):
    """Raised when a role cannot be found."""

    def __init__(self, role_id: str, message: Optional[str] = None):
        self.role_id = role_id
        error_msg = message or f"Role not found: {role_id}"
        super().__init__(error_msg)


class FeatureFlagNotFoundError(AdminPanelError):
    """Raised when a feature flag cannot be found."""

    def __init__(self, flag_id: str, message: Optional[str] = None):
        self.flag_id = flag_id
        error_msg = message or f"Feature flag not found: {flag_id}"
        super().__init__(error_msg)


class RoleAssignmentError(AdminPanelError):
    """Raised when a role assignment fails."""

    def __init__(
        self,
        user_id: str,
        role_id: str,
        reason: str,
        message: Optional[str] = None,
    ):
        self.user_id = user_id
        self.role_id = role_id
        self.reason = reason
        error_msg = (
            message
            or f"Failed to assign role '{role_id}' to user '{user_id}': {reason}"
        )
        super().__init__(error_msg)


class RoleSimulationError(AdminPanelError):
    """Raised when role simulation fails."""

    def __init__(
        self,
        role_id: str,
        reason: str,
        message: Optional[str] = None,
    ):
        self.role_id = role_id
        self.reason = reason
        error_msg = message or f"Role simulation failed for '{role_id}': {reason}"
        super().__init__(error_msg)


# =============================================================================
# Enums
# =============================================================================


class AdminPanelState(Enum):
    """Admin panel state constants."""

    CLOSED = auto()
    OPEN = auto()
    LOADING = auto()
    ERROR = auto()


class AdminPanelTab(Enum):
    """Admin panel tab constants."""

    USERS = auto()
    ROLES = auto()
    FEATURES = auto()
    AUDIT_LOG = auto()
    SIMULATION = auto()


class SortOrder(Enum):
    """Sort order for list views."""

    ASCENDING = "asc"
    DESCENDING = "desc"


# =============================================================================
# Data Classes
# =============================================================================


@dataclass
class AdminPanelConfig:
    """Configuration for the Admin Panel.

    Attributes:
        title: Panel window title.
        width: Panel width in pixels.
        height: Panel height in pixels.
        items_per_page: Number of items per page in list views.
        max_audit_entries: Maximum audit log entries to display.
        enable_role_simulation: Whether role simulation is enabled.
        require_confirmation_for_destructive: Require confirmation for destructive actions.
        auto_refresh_interval: Auto-refresh interval in seconds (0 to disable).
        theme_colors: Custom theme colors.
        font_size: Base font size for UI elements.
        show_timestamps: Whether to show timestamps in lists.
        date_format: Date format string for display.
    """

    title: str = "Admin Panel"
    width: int = 800
    height: int = 600
    items_per_page: int = 20
    max_audit_entries: int = 100
    enable_role_simulation: bool = True
    require_confirmation_for_destructive: bool = True
    auto_refresh_interval: float = 0.0  # 0 = disabled
    theme_colors: Dict[str, Tuple[int, int, int]] = field(
        default_factory=lambda: {
            "background": (30, 30, 40),
            "panel": (45, 45, 60),
            "text": (220, 220, 220),
            "accent": (100, 150, 255),
            "success": (100, 200, 100),
            "warning": (255, 200, 100),
            "error": (255, 100, 100),
            "border": (80, 80, 100),
        }
    )
    font_size: int = 14
    show_timestamps: bool = True
    date_format: str = "%Y-%m-%d %H:%M:%S"


@dataclass
class UserListFilter:
    """Filter criteria for user list.

    Attributes:
        search_query: Search string for username.
        role_filter: Filter by specific role ID.
        is_active: Filter by active status.
        sort_by: Field to sort by.
        sort_order: Sort order (ascending/descending).
        page: Current page number (1-indexed).
        page_size: Number of items per page.
    """

    search_query: str = ""
    role_filter: Optional[str] = None
    is_active: Optional[bool] = None
    sort_by: str = "username"
    sort_order: SortOrder = SortOrder.ASCENDING
    page: int = 1
    page_size: int = 20


@dataclass
class UserListItem:
    """User item for list display.

    Attributes:
        user_id: User's unique identifier.
        username: User's display name.
        roles: List of role names assigned to the user.
        is_active: Whether the user is currently active.
        last_login: Timestamp of last login.
        created_at: Timestamp of account creation.
        level: User's account level.
    """

    user_id: str
    username: str
    roles: List[str] = field(default_factory=list)
    is_active: bool = True
    last_login: Optional[datetime] = None
    created_at: Optional[datetime] = None
    level: int = 1


@dataclass
class UserListResult:
    """Result of user list query.

    Attributes:
        users: List of user items.
        total_count: Total number of users matching filter.
        page: Current page number.
        page_size: Number of items per page.
        total_pages: Total number of pages.
        filter_applied: The filter that was applied.
    """

    users: List[UserListItem] = field(default_factory=list)
    total_count: int = 0
    page: int = 1
    page_size: int = 20
    total_pages: int = 0
    filter_applied: Optional[UserListFilter] = None


@dataclass
class RoleAssignmentRequest:
    """Request to assign or remove a role.

    Attributes:
        user_id: Target user's ID.
        role_id: Role to assign or remove.
        action: "assign" or "remove".
        assigned_by: Admin user making the change.
        reason: Optional reason for the change.
    """

    user_id: str
    role_id: str
    action: str = "assign"  # "assign" or "remove"
    assigned_by: Optional[str] = None
    reason: Optional[str] = None


@dataclass
class RoleAssignmentResult:
    """Result of a role assignment operation.

    Attributes:
        success: Whether the operation succeeded.
        user_id: Target user's ID.
        role_id: Role that was assigned or removed.
        action: Action that was performed.
        message: Success or error message.
        audit_entry_id: ID of the audit log entry.
        timestamp: When the operation occurred.
    """

    success: bool
    user_id: str
    role_id: str
    action: str
    message: str = ""
    audit_entry_id: Optional[str] = None
    timestamp: datetime = field(default_factory=_utcnow)


@dataclass
class FeatureFlagItem:
    """Feature flag item for list display.

    Attributes:
        flag_id: Flag's unique identifier.
        name: Flag's display name.
        description: Flag description.
        is_enabled: Whether the flag is currently enabled.
        role_override: Role that can bypass the flag.
        modified_by: User who last modified the flag.
        updated_at: When the flag was last updated.
    """

    flag_id: str
    name: str
    description: str = ""
    is_enabled: bool = False
    role_override: Optional[str] = None
    modified_by: Optional[str] = None
    updated_at: Optional[datetime] = None


@dataclass
class FeatureFlagToggleResult:
    """Result of a feature flag toggle operation.

    Attributes:
        success: Whether the operation succeeded.
        flag_id: Flag that was toggled.
        new_state: New enabled state.
        message: Success or error message.
        audit_entry_id: ID of the audit log entry.
        timestamp: When the operation occurred.
    """

    success: bool
    flag_id: str
    new_state: bool
    message: str = ""
    audit_entry_id: Optional[str] = None
    timestamp: datetime = field(default_factory=_utcnow)


@dataclass
class AuditLogFilter:
    """Filter criteria for audit log.

    Attributes:
        actor_id: Filter by actor (user who performed action).
        target_id: Filter by target entity.
        event_type: Filter by event type.
        action: Filter by action type.
        start_date: Filter from this date.
        end_date: Filter until this date.
        page: Current page number.
        page_size: Number of items per page.
    """

    actor_id: Optional[str] = None
    target_id: Optional[str] = None
    event_type: Optional[str] = None
    action: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    page: int = 1
    page_size: int = 50


@dataclass
class AuditLogItem:
    """Audit log item for display.

    Attributes:
        entry_id: Entry's unique identifier.
        timestamp: When the event occurred.
        event_type: Type of event.
        action: Action performed.
        actor_id: User who performed the action.
        actor_name: Display name of actor.
        target_id: ID of affected entity.
        target_type: Type of affected entity.
        details: Additional event details.
    """

    entry_id: str
    timestamp: datetime
    event_type: str
    action: str
    actor_id: Optional[str] = None
    actor_name: Optional[str] = None
    target_id: Optional[str] = None
    target_type: Optional[str] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditLogResult:
    """Result of audit log query.

    Attributes:
        entries: List of audit log items.
        total_count: Total number of entries matching filter.
        page: Current page number.
        page_size: Number of items per page.
        total_pages: Total number of pages.
        filter_applied: The filter that was applied.
    """

    entries: List[AuditLogItem] = field(default_factory=list)
    total_count: int = 0
    page: int = 1
    page_size: int = 50
    total_pages: int = 0
    filter_applied: Optional[AuditLogFilter] = None


@dataclass
class RoleSimulationContext:
    """Context for role simulation.

    Attributes:
        simulation_id: Unique simulation session ID.
        original_user_id: Admin's original user ID.
        simulated_role_id: Role being simulated.
        simulated_role_name: Display name of simulated role.
        started_at: When simulation started.
        is_active: Whether simulation is currently active.
        original_permissions: Admin's original permissions.
        simulated_permissions: Permissions of simulated role.
    """

    simulation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    original_user_id: str = ""
    simulated_role_id: str = ""
    simulated_role_name: str = ""
    started_at: datetime = field(default_factory=_utcnow)
    is_active: bool = False
    original_permissions: Set[str] = field(default_factory=set)
    simulated_permissions: Set[str] = field(default_factory=set)


@dataclass
class RoleSimulationResult:
    """Result of role simulation operation.

    Attributes:
        success: Whether the operation succeeded.
        context: Simulation context if successful.
        message: Success or error message.
        audit_entry_id: ID of the audit log entry.
    """

    success: bool
    context: Optional[RoleSimulationContext] = None
    message: str = ""
    audit_entry_id: Optional[str] = None


@dataclass
class AdminPanelStatistics:
    """Statistics about admin panel usage.

    Attributes:
        total_users: Total number of users in system.
        active_users: Number of currently active users.
        total_roles: Total number of roles defined.
        total_feature_flags: Total number of feature flags.
        enabled_flags: Number of enabled feature flags.
        total_audit_entries: Total number of audit log entries.
        operations_performed: Number of operations performed this session.
        last_refresh: When statistics were last refreshed.
    """

    total_users: int = 0
    active_users: int = 0
    total_roles: int = 0
    total_feature_flags: int = 0
    enabled_flags: int = 0
    total_audit_entries: int = 0
    operations_performed: int = 0
    last_refresh: datetime = field(default_factory=_utcnow)


# =============================================================================
# Protocol Interfaces (for type hints without circular imports)
# =============================================================================


class IAccountService(Protocol):
    """Protocol for account service interface."""

    async def get_account(self, user_id: str) -> Optional[Any]:
        """Get account by ID."""
        ...

    async def list_accounts(self) -> List[Any]:
        """List all accounts."""
        ...

    async def update_account(self, user_id: str, **updates: Any) -> Any:
        """Update an account."""
        ...


class IPermissionService(Protocol):
    """Protocol for permission service interface."""

    async def has_permission(
        self, user_id: str, permission: str, use_cache: bool = True
    ) -> bool:
        """Check if user has a permission."""
        ...

    async def get_user_permissions(
        self, user_id: str, use_cache: bool = True
    ) -> Set[str]:
        """Get all permissions for a user."""
        ...


class IRoleRepository(Protocol):
    """Protocol for role repository interface."""

    async def get_by_id(self, role_id: str) -> Optional[Any]:
        """Get role by ID."""
        ...

    async def list_all(self) -> List[Any]:
        """List all roles."""
        ...


class IUserRoleRepository(Protocol):
    """Protocol for user-role repository interface."""

    async def assign_role(
        self, user_id: str, role_id: str, assigned_by: Optional[str] = None
    ) -> Any:
        """Assign a role to a user."""
        ...

    async def remove_role(self, user_id: str, role_id: str) -> bool:
        """Remove a role from a user."""
        ...

    async def get_user_roles(self, user_id: str) -> List[Any]:
        """Get all roles for a user."""
        ...


class IFeatureFlagRepository(Protocol):
    """Protocol for feature flag repository interface."""

    async def get_by_id(self, flag_id: str) -> Optional[Any]:
        """Get feature flag by ID."""
        ...

    async def list_all(self) -> List[Any]:
        """List all feature flags."""
        ...

    async def toggle(
        self, flag_id: str, modified_by: Optional[str] = None
    ) -> Optional[Any]:
        """Toggle a feature flag."""
        ...


class IAuditRepository(Protocol):
    """Protocol for audit repository interface."""

    async def log_event(self, entry: Any) -> Any:
        """Log an audit event."""
        ...

    async def get_entries(
        self, filters: Optional[Dict[str, Any]] = None, limit: int = 100
    ) -> List[Any]:
        """Get audit entries with optional filters."""
        ...

    async def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Get total number of audit entries."""
        ...


class IUserRepository(Protocol):
    """Protocol for user repository interface."""

    async def get_by_id(self, user_id: str) -> Optional[Any]:
        """Get user by ID."""
        ...

    async def list_all(self) -> List[Any]:
        """List all users."""
        ...

    async def search(self, query: str) -> List[Any]:
        """Search users by username."""
        ...

    async def count(self) -> int:
        """Get total number of users."""
        ...


# =============================================================================
# Permission Constants
# =============================================================================


class AdminPermission:
    """Permission constants for admin panel access."""

    VIEW_ALL_USERS = "view_all_users"
    MANAGE_ROLES = "manage_roles"
    TOGGLE_FEATURES = "toggle_features"
    VIEW_AUDIT_LOG = "view_audit_log"
    SIMULATE_ROLES = "simulate_roles"


# =============================================================================
# Main Admin Panel Class
# =============================================================================


class AdminPanel:
    """Admin Panel for user and system management.

    The AdminPanel provides a comprehensive interface for administrators
    to manage users, roles, feature flags, and view audit logs. It supports
    permission-based access control and optional pygame-gui rendering.

    Attributes:
        _config: Panel configuration.
        _account_service: Service for account operations.
        _permission_service: Service for permission checks.
        _role_repository: Repository for role data.
        _user_role_repository: Repository for user-role assignments.
        _feature_flag_repository: Repository for feature flags.
        _audit_repository: Repository for audit logging.
        _user_repository: Repository for user data.
        _state: Current panel state.
        _current_tab: Currently selected tab.
        _admin_user_id: ID of the admin using the panel.
        _simulation_context: Active role simulation context.
        _statistics: Current panel statistics.

    Example:
        ```python
        panel = AdminPanel(
            account_service=account_service,
            permission_service=permission_service,
            role_repository=role_repo,
            user_role_repository=user_role_repo,
            feature_flag_repository=flag_repo,
            audit_repository=audit_repo,
            user_repository=user_repo,
        )

        # Set admin context
        await panel.set_admin_context("admin_user_001")

        # Get user list
        result = await panel.get_user_list(UserListFilter(search_query="john"))

        # Assign role
        result = await panel.assign_role(
            RoleAssignmentRequest(
                user_id="user_001",
                role_id="moderator",
                action="assign",
            )
        )
        ```
    """

    def __init__(
        self,
        config: Optional[AdminPanelConfig] = None,
        account_service: Optional[IAccountService] = None,
        permission_service: Optional[IPermissionService] = None,
        role_repository: Optional[IRoleRepository] = None,
        user_role_repository: Optional[IUserRoleRepository] = None,
        feature_flag_repository: Optional[IFeatureFlagRepository] = None,
        audit_repository: Optional[IAuditRepository] = None,
        user_repository: Optional[IUserRepository] = None,
    ):
        """Initialize the admin panel.

        Args:
            config: Panel configuration. Uses defaults if not provided.
            account_service: Service for account operations.
            permission_service: Service for permission checks.
            role_repository: Repository for role data.
            user_role_repository: Repository for user-role assignments.
            feature_flag_repository: Repository for feature flags.
            audit_repository: Repository for audit logging.
            user_repository: Repository for user data.
        """
        self._config = config or AdminPanelConfig()
        self._account_service = account_service
        self._permission_service = permission_service
        self._role_repository = role_repository
        self._user_role_repository = user_role_repository
        self._feature_flag_repository = feature_flag_repository
        self._audit_repository = audit_repository
        self._user_repository = user_repository

        # State management
        self._state: AdminPanelState = AdminPanelState.CLOSED
        self._current_tab: AdminPanelTab = AdminPanelTab.USERS
        self._admin_user_id: Optional[str] = None
        self._is_admin: bool = False

        # Role simulation
        self._simulation_context: Optional[RoleSimulationContext] = None

        # Statistics
        self._statistics = AdminPanelStatistics()
        self._operations_count: int = 0

        # UI state (for pygame-gui rendering)
        self._visible: bool = False
        self._ui_manager: Optional[Any] = None
        self._ui_elements: Dict[str, Any] = {}

        # Cache for performance
        self._user_cache: Dict[str, UserListItem] = {}
        self._role_cache: Dict[str, Any] = {}
        self._cache_valid: bool = False

        logger.debug("AdminPanel initialized with config: %s", self._config.title)

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def config(self) -> AdminPanelConfig:
        """Get panel configuration."""
        return self._config

    @property
    def state(self) -> AdminPanelState:
        """Get current panel state."""
        return self._state

    @property
    def current_tab(self) -> AdminPanelTab:
        """Get current tab."""
        return self._current_tab

    @property
    def is_visible(self) -> bool:
        """Check if panel is visible."""
        return self._visible

    @property
    def admin_user_id(self) -> Optional[str]:
        """Get admin user ID."""
        return self._admin_user_id

    @property
    def is_simulating_role(self) -> bool:
        """Check if currently simulating a role."""
        return (
            self._simulation_context is not None and self._simulation_context.is_active
        )

    @property
    def simulation_context(self) -> Optional[RoleSimulationContext]:
        """Get current simulation context."""
        return self._simulation_context

    @property
    def statistics(self) -> AdminPanelStatistics:
        """Get panel statistics."""
        return self._statistics

    # =========================================================================
    # Admin Context Management
    # =========================================================================

    async def set_admin_context(self, user_id: str) -> bool:
        """Set the admin user context.

        Args:
            user_id: ID of the admin user.

        Returns:
            True if user has admin privileges, False otherwise.

        Raises:
            AdminPermissionDeniedError: If user lacks admin privileges.
        """
        self._admin_user_id = user_id

        # Check admin permissions
        if self._permission_service:
            has_admin = await self._permission_service.has_permission(
                user_id, AdminPermission.VIEW_ALL_USERS
            )
            if not has_admin:
                self._admin_user_id = None
                self._is_admin = False
                raise AdminPermissionDeniedError(
                    user_id=user_id,
                    required_permission=AdminPermission.VIEW_ALL_USERS,
                )
            self._is_admin = True
        else:
            # Without permission service, assume admin
            self._is_admin = True

        logger.info("Admin context set for user: %s", user_id)
        return True

    def clear_admin_context(self) -> None:
        """Clear the admin user context."""
        # End any active simulation first
        if self._simulation_context and self._simulation_context.is_active:
            self._simulation_context.is_active = False
            self._simulation_context = None

        self._admin_user_id = None
        self._is_admin = False
        self._state = AdminPanelState.CLOSED
        self._visible = False
        logger.info("Admin context cleared")

    async def _check_permission(self, permission: str) -> bool:
        """Check if current admin has a specific permission.

        Args:
            permission: Permission to check.

        Returns:
            True if admin has the permission.

        Raises:
            AdminPermissionDeniedError: If admin lacks the permission.
        """
        if not self._admin_user_id:
            raise AdminPermissionDeniedError(message="No admin context set")

        if self._permission_service:
            has_perm = await self._permission_service.has_permission(
                self._admin_user_id, permission
            )
            if not has_perm:
                raise AdminPermissionDeniedError(
                    user_id=self._admin_user_id,
                    required_permission=permission,
                )
        return True

    # =========================================================================
    # Visibility and State Control
    # =========================================================================

    def show(self) -> None:
        """Show the admin panel."""
        if not self._admin_user_id:
            raise AdminPermissionDeniedError(message="No admin context set")
        self._visible = True
        self._state = AdminPanelState.OPEN
        logger.debug("Admin panel shown")

    def hide(self) -> None:
        """Hide the admin panel."""
        self._visible = False
        self._state = AdminPanelState.CLOSED
        logger.debug("Admin panel hidden")

    def toggle_visibility(self) -> bool:
        """Toggle panel visibility.

        Returns:
            New visibility state.
        """
        if self._visible:
            self.hide()
        else:
            self.show()
        return self._visible

    def set_tab(self, tab: AdminPanelTab) -> None:
        """Set the current tab.

        Args:
            tab: Tab to switch to.
        """
        self._current_tab = tab
        self._cache_valid = False
        logger.debug("Switched to tab: %s", tab.name)

    # =========================================================================
    # User List View (6.1.6)
    # =========================================================================

    async def get_user_list(
        self, filter_: Optional[UserListFilter] = None
    ) -> UserListResult:
        """Get list of users with optional filtering.

        Args:
            filter_: Filter criteria for the user list.

        Returns:
            UserListResult with filtered users and pagination info.

        Raises:
            AdminPermissionDeniedError: If admin lacks VIEW_ALL_USERS permission.
        """
        await self._check_permission(AdminPermission.VIEW_ALL_USERS)

        filter_ = filter_ or UserListFilter()
        result = UserListResult(
            page=filter_.page,
            page_size=filter_.page_size,
            filter_applied=filter_,
        )

        if not self._user_repository:
            return result

        # Get all users
        all_users = await self._user_repository.list_all()

        # Apply search filter
        if filter_.search_query:
            query_lower = filter_.search_query.lower()
            all_users = [
                u
                for u in all_users
                if hasattr(u, "username") and query_lower in u.username.lower()
            ]

        # Apply active filter
        if filter_.is_active is not None:
            all_users = [
                u
                for u in all_users
                if hasattr(u, "is_active") and u.is_active == filter_.is_active
            ]

        # Get role information for each user
        user_items: List[UserListItem] = []
        for user in all_users:
            roles: List[str] = []
            if self._user_role_repository:
                user_roles = await self._user_role_repository.get_user_roles(
                    user.id if hasattr(user, "id") else str(user)
                )
                roles = [r.name if hasattr(r, "name") else str(r) for r in user_roles]

            # Apply role filter
            if filter_.role_filter and filter_.role_filter not in [
                r.id if hasattr(r, "id") else r for r in roles
            ]:
                continue

            user_item = UserListItem(
                user_id=user.id if hasattr(user, "id") else str(user),
                username=user.username if hasattr(user, "username") else str(user),
                roles=roles,
                is_active=user.is_active if hasattr(user, "is_active") else True,
                last_login=(
                    user.last_login_at if hasattr(user, "last_login_at") else None
                ),
                created_at=user.created_at if hasattr(user, "created_at") else None,
                level=user.level if hasattr(user, "level") else 1,
            )
            user_items.append(user_item)

        # Sort users
        reverse = filter_.sort_order == SortOrder.DESCENDING
        if filter_.sort_by == "username":
            user_items.sort(key=lambda u: u.username.lower(), reverse=reverse)
        elif filter_.sort_by == "level":
            user_items.sort(key=lambda u: u.level, reverse=reverse)
        elif filter_.sort_by == "created_at":
            user_items.sort(
                key=lambda u: u.created_at or _utcnow(),
                reverse=reverse,
            )

        # Apply pagination
        result.total_count = len(user_items)
        result.total_pages = max(
            1, (result.total_count + filter_.page_size - 1) // filter_.page_size
        )

        start_idx = (filter_.page - 1) * filter_.page_size
        end_idx = start_idx + filter_.page_size
        result.users = user_items[start_idx:end_idx]

        self._operations_count += 1
        return result

    async def get_user_details(self, user_id: str) -> Optional[UserListItem]:
        """Get detailed information about a specific user.

        Args:
            user_id: User's unique identifier.

        Returns:
            UserListItem with user details, or None if not found.

        Raises:
            AdminPermissionDeniedError: If admin lacks VIEW_ALL_USERS permission.
            UserNotFoundError: If user is not found.
        """
        await self._check_permission(AdminPermission.VIEW_ALL_USERS)

        if not self._user_repository:
            raise UserNotFoundError(user_id)

        user = await self._user_repository.get_by_id(user_id)
        if not user:
            raise UserNotFoundError(user_id)

        roles: List[str] = []
        if self._user_role_repository:
            user_roles = await self._user_role_repository.get_user_roles(user_id)
            roles = [r.name if hasattr(r, "name") else str(r) for r in user_roles]

        return UserListItem(
            user_id=user.id if hasattr(user, "id") else user_id,
            username=user.username if hasattr(user, "username") else str(user),
            roles=roles,
            is_active=user.is_active if hasattr(user, "is_active") else True,
            last_login=user.last_login_at if hasattr(user, "last_login_at") else None,
            created_at=user.created_at if hasattr(user, "created_at") else None,
            level=user.level if hasattr(user, "level") else 1,
        )

    # =========================================================================
    # Role Assignment (6.1.7)
    # =========================================================================

    async def get_available_roles(self) -> List[Dict[str, Any]]:
        """Get list of available roles for assignment.

        Returns:
            List of role dictionaries with id, name, description.

        Raises:
            AdminPermissionDeniedError: If admin lacks MANAGE_ROLES permission.
        """
        await self._check_permission(AdminPermission.MANAGE_ROLES)

        if not self._role_repository:
            return []

        roles = await self._role_repository.list_all()
        return [
            {
                "id": r.id if hasattr(r, "id") else str(r),
                "name": r.name if hasattr(r, "name") else str(r),
                "description": r.description if hasattr(r, "description") else "",
                "priority": r.priority if hasattr(r, "priority") else 0,
                "is_system_role": (
                    r.is_system_role if hasattr(r, "is_system_role") else False
                ),
            }
            for r in roles
        ]

    async def assign_role(self, request: RoleAssignmentRequest) -> RoleAssignmentResult:
        """Assign or remove a role from a user.

        Args:
            request: Role assignment request with user_id, role_id, and action.

        Returns:
            RoleAssignmentResult with operation status.

        Raises:
            AdminPermissionDeniedError: If admin lacks MANAGE_ROLES permission.
            UserNotFoundError: If user is not found.
            RoleNotFoundError: If role is not found.
            RoleAssignmentError: If assignment fails.
        """
        await self._check_permission(AdminPermission.MANAGE_ROLES)

        # Validate user exists
        if self._user_repository:
            user = await self._user_repository.get_by_id(request.user_id)
            if not user:
                raise UserNotFoundError(request.user_id)

        # Validate role exists
        if self._role_repository:
            role = await self._role_repository.get_by_id(request.role_id)
            if not role:
                raise RoleNotFoundError(request.role_id)

        result = RoleAssignmentResult(
            success=False,
            user_id=request.user_id,
            role_id=request.role_id,
            action=request.action,
        )

        if not self._user_role_repository:
            result.message = "User role repository not available"
            return result

        try:
            if request.action == "assign":
                await self._user_role_repository.assign_role(
                    user_id=request.user_id,
                    role_id=request.role_id,
                    assigned_by=request.assigned_by or self._admin_user_id,
                )
                result.success = True
                result.message = (
                    f"Role '{request.role_id}' assigned to user '{request.user_id}'"
                )

            elif request.action == "remove":
                removed = await self._user_role_repository.remove_role(
                    user_id=request.user_id,
                    role_id=request.role_id,
                )
                if removed:
                    result.success = True
                    result.message = f"Role '{request.role_id}' removed from user '{request.user_id}'"
                else:
                    result.message = f"User '{request.user_id}' did not have role '{request.role_id}'"

            else:
                raise RoleAssignmentError(
                    request.user_id,
                    request.role_id,
                    f"Invalid action: {request.action}",
                )

            # Log to audit
            if self._audit_repository and result.success:
                from kaiju_guardians.accounts.models import (
                    AuditAction,
                    AuditEntry,
                    AuditEventType,
                )

                event_type = (
                    AuditEventType.ROLE_ASSIGNED
                    if request.action == "assign"
                    else AuditEventType.ROLE_REMOVED
                )
                audit_entry = AuditEntry.create(
                    event_type=event_type.value,
                    action=(
                        AuditAction.ASSIGN.value
                        if request.action == "assign"
                        else AuditAction.REVOKE.value
                    ),
                    actor_id=self._admin_user_id,
                    target_id=request.user_id,
                    target_type="user",
                    details={
                        "role_id": request.role_id,
                        "reason": request.reason,
                    },
                )
                logged = await self._audit_repository.log_event(audit_entry)
                result.audit_entry_id = logged.id if hasattr(logged, "id") else None

            self._operations_count += 1
            self._cache_valid = False

        except Exception as e:
            if isinstance(
                e,
                (
                    AdminPermissionDeniedError,
                    UserNotFoundError,
                    RoleNotFoundError,
                    RoleAssignmentError,
                ),
            ):
                raise
            raise RoleAssignmentError(
                request.user_id,
                request.role_id,
                str(e),
            ) from e

        return result

    # =========================================================================
    # Feature Flag Toggles (6.1.8)
    # =========================================================================

    async def get_feature_flags(self) -> List[FeatureFlagItem]:
        """Get list of all feature flags.

        Returns:
            List of FeatureFlagItem objects.

        Raises:
            AdminPermissionDeniedError: If admin lacks TOGGLE_FEATURES permission.
        """
        await self._check_permission(AdminPermission.TOGGLE_FEATURES)

        if not self._feature_flag_repository:
            return []

        flags = await self._feature_flag_repository.list_all()
        return [
            FeatureFlagItem(
                flag_id=f.id if hasattr(f, "id") else str(f),
                name=f.name if hasattr(f, "name") else str(f),
                description=f.description if hasattr(f, "description") else "",
                is_enabled=f.is_enabled if hasattr(f, "is_enabled") else False,
                role_override=f.role_override if hasattr(f, "role_override") else None,
                modified_by=f.modified_by if hasattr(f, "modified_by") else None,
                updated_at=f.updated_at if hasattr(f, "updated_at") else None,
            )
            for f in flags
        ]

    async def toggle_feature_flag(self, flag_id: str) -> FeatureFlagToggleResult:
        """Toggle a feature flag.

        Args:
            flag_id: ID of the flag to toggle.

        Returns:
            FeatureFlagToggleResult with operation status.

        Raises:
            AdminPermissionDeniedError: If admin lacks TOGGLE_FEATURES permission.
            FeatureFlagNotFoundError: If flag is not found.
        """
        await self._check_permission(AdminPermission.TOGGLE_FEATURES)

        result = FeatureFlagToggleResult(
            success=False,
            flag_id=flag_id,
            new_state=False,
        )

        if not self._feature_flag_repository:
            result.message = "Feature flag repository not available"
            return result

        # Toggle the flag
        flag = await self._feature_flag_repository.toggle(
            flag_id=flag_id,
            modified_by=self._admin_user_id,
        )

        if not flag:
            raise FeatureFlagNotFoundError(flag_id)

        result.success = True
        result.new_state = flag.is_enabled if hasattr(flag, "is_enabled") else False
        result.message = (
            f"Feature flag '{flag_id}' {'enabled' if result.new_state else 'disabled'}"
        )

        # Log to audit
        if self._audit_repository:
            from kaiju_guardians.accounts.models import (
                AuditAction,
                AuditEntry,
                AuditEventType,
            )

            audit_entry = AuditEntry.create(
                event_type=AuditEventType.FEATURE_TOGGLED.value,
                action=(
                    AuditAction.ENABLE.value
                    if result.new_state
                    else AuditAction.DISABLE.value
                ),
                actor_id=self._admin_user_id,
                target_id=flag_id,
                target_type="feature_flag",
                details={
                    "new_state": result.new_state,
                    "flag_name": flag.name if hasattr(flag, "name") else flag_id,
                },
            )
            logged = await self._audit_repository.log_event(audit_entry)
            result.audit_entry_id = logged.id if hasattr(logged, "id") else None

        self._operations_count += 1
        return result

    # =========================================================================
    # Audit Log Viewer (6.1.9)
    # =========================================================================

    async def get_audit_log(
        self, filter_: Optional[AuditLogFilter] = None
    ) -> AuditLogResult:
        """Get audit log entries with optional filtering.

        Args:
            filter_: Filter criteria for the audit log.

        Returns:
            AuditLogResult with filtered entries and pagination info.

        Raises:
            AdminPermissionDeniedError: If admin lacks VIEW_AUDIT_LOG permission.
        """
        await self._check_permission(AdminPermission.VIEW_AUDIT_LOG)

        filter_ = filter_ or AuditLogFilter()
        result = AuditLogResult(
            page=filter_.page,
            page_size=filter_.page_size,
            filter_applied=filter_,
        )

        if not self._audit_repository:
            return result

        # Build repository filters
        repo_filters: Dict[str, Any] = {}
        if filter_.actor_id:
            repo_filters["actor_id"] = filter_.actor_id
        if filter_.target_id:
            repo_filters["target_id"] = filter_.target_id
        if filter_.event_type:
            repo_filters["event_type"] = filter_.event_type
        if filter_.action:
            repo_filters["action"] = filter_.action

        # Get entries
        entries = await self._audit_repository.get_entries(
            filters=repo_filters if repo_filters else None,
            limit=self._config.max_audit_entries,
        )

        # Apply date filter
        if filter_.start_date or filter_.end_date:
            filtered_entries = []
            for entry in entries:
                entry_time = entry.timestamp if hasattr(entry, "timestamp") else None
                if entry_time:
                    if filter_.start_date and entry_time < filter_.start_date:
                        continue
                    if filter_.end_date and entry_time > filter_.end_date:
                        continue
                filtered_entries.append(entry)
            entries = filtered_entries

        # Convert to AuditLogItem
        log_items: List[AuditLogItem] = []
        for entry in entries:
            # Try to get actor name
            actor_name = None
            if self._user_repository and hasattr(entry, "actor_id") and entry.actor_id:
                try:
                    actor = await self._user_repository.get_by_id(entry.actor_id)
                    if actor:
                        actor_name = (
                            actor.username if hasattr(actor, "username") else None
                        )
                except Exception:
                    pass

            log_item = AuditLogItem(
                entry_id=entry.id if hasattr(entry, "id") else str(uuid.uuid4()),
                timestamp=entry.timestamp if hasattr(entry, "timestamp") else _utcnow(),
                event_type=(
                    str(entry.event_type) if hasattr(entry, "event_type") else "UNKNOWN"
                ),
                action=str(entry.action) if hasattr(entry, "action") else "unknown",
                actor_id=entry.actor_id if hasattr(entry, "actor_id") else None,
                actor_name=actor_name,
                target_id=entry.target_id if hasattr(entry, "target_id") else None,
                target_type=(
                    entry.target_type if hasattr(entry, "target_type") else None
                ),
                details=entry.details if hasattr(entry, "details") else {},
            )
            log_items.append(log_item)

        # Sort by timestamp (newest first)
        log_items.sort(key=lambda e: e.timestamp, reverse=True)

        # Apply pagination
        result.total_count = len(log_items)
        result.total_pages = max(
            1, (result.total_count + filter_.page_size - 1) // filter_.page_size
        )

        start_idx = (filter_.page - 1) * filter_.page_size
        end_idx = start_idx + filter_.page_size
        result.entries = log_items[start_idx:end_idx]

        self._operations_count += 1
        return result

    # =========================================================================
    # Role Simulation (6.1.10)
    # =========================================================================

    async def start_role_simulation(self, role_id: str) -> RoleSimulationResult:
        """Start simulating a role.

        Args:
            role_id: Role to simulate.

        Returns:
            RoleSimulationResult with simulation context.

        Raises:
            AdminPermissionDeniedError: If admin lacks SIMULATE_ROLES permission.
            RoleNotFoundError: If role is not found.
            RoleSimulationError: If simulation cannot be started.
        """
        await self._check_permission(AdminPermission.SIMULATE_ROLES)

        if not self._config.enable_role_simulation:
            raise RoleSimulationError(role_id, "Role simulation is disabled")

        if self._simulation_context and self._simulation_context.is_active:
            raise RoleSimulationError(role_id, "Another simulation is already active")

        # Get role details
        role = None
        if self._role_repository:
            role = await self._role_repository.get_by_id(role_id)
            if not role:
                raise RoleNotFoundError(role_id)

        # Get original permissions
        original_permissions: Set[str] = set()
        simulated_permissions: Set[str] = set()
        if self._permission_service and self._admin_user_id:
            original_permissions = await self._permission_service.get_user_permissions(
                self._admin_user_id
            )

        # Get simulated role permissions
        if role and hasattr(role, "permissions"):
            simulated_permissions = set(role.permissions)

        # Create simulation context
        self._simulation_context = RoleSimulationContext(
            original_user_id=self._admin_user_id or "",
            simulated_role_id=role_id,
            simulated_role_name=(
                role.name if role and hasattr(role, "name") else role_id
            ),
            is_active=True,
            original_permissions=original_permissions,
            simulated_permissions=simulated_permissions,
        )

        result = RoleSimulationResult(
            success=True,
            context=self._simulation_context,
            message=f"Now simulating role: {self._simulation_context.simulated_role_name}",
        )

        # Log to audit
        if self._audit_repository:
            from kaiju_guardians.accounts.models import (
                AuditAction,
                AuditEntry,
                AuditEventType,
            )

            audit_entry = AuditEntry.create(
                event_type=AuditEventType.ADMIN_ACTION.value,
                action=AuditAction.EXECUTE.value,
                actor_id=self._admin_user_id,
                target_id=role_id,
                target_type="role",
                details={
                    "action": "start_simulation",
                    "simulation_id": self._simulation_context.simulation_id,
                },
            )
            logged = await self._audit_repository.log_event(audit_entry)
            result.audit_entry_id = logged.id if hasattr(logged, "id") else None

        self._operations_count += 1
        logger.info(
            "Role simulation started: %s (user: %s)",
            role_id,
            self._admin_user_id,
        )
        return result

    async def end_role_simulation(self) -> RoleSimulationResult:
        """End the current role simulation.

        Returns:
            RoleSimulationResult with operation status.

        Raises:
            RoleSimulationError: If no simulation is active.
        """
        if not self._simulation_context or not self._simulation_context.is_active:
            raise RoleSimulationError("none", "No active simulation to end")

        simulation_id = self._simulation_context.simulation_id
        role_id = self._simulation_context.simulated_role_id

        self._simulation_context.is_active = False
        self._simulation_context = None

        result = RoleSimulationResult(
            success=True,
            message="Role simulation ended",
        )

        # Log to audit
        if self._audit_repository:
            from kaiju_guardians.accounts.models import (
                AuditAction,
                AuditEntry,
                AuditEventType,
            )

            audit_entry = AuditEntry.create(
                event_type=AuditEventType.ADMIN_ACTION.value,
                action=AuditAction.EXECUTE.value,
                actor_id=self._admin_user_id,
                target_id=role_id,
                target_type="role",
                details={
                    "action": "end_simulation",
                    "simulation_id": simulation_id,
                },
            )
            logged = await self._audit_repository.log_event(audit_entry)
            result.audit_entry_id = logged.id if hasattr(logged, "id") else None

        self._operations_count += 1
        logger.info("Role simulation ended (user: %s)", self._admin_user_id)
        return result

    def get_effective_permissions(self) -> Set[str]:
        """Get effective permissions (considering simulation).

        Returns:
            Set of permission strings.
        """
        if self._simulation_context and self._simulation_context.is_active:
            return self._simulation_context.simulated_permissions.copy()
        if self._simulation_context:
            return self._simulation_context.original_permissions.copy()
        return set()

    # =========================================================================
    # Permission Checks (6.1.11)
    # =========================================================================

    async def check_admin_permission(self, permission: str) -> bool:
        """Check if current admin has a specific permission.

        Args:
            permission: Permission to check.

        Returns:
            True if admin has the permission, False otherwise.
        """
        if not self._admin_user_id:
            return False

        if self._permission_service:
            return await self._permission_service.has_permission(
                self._admin_user_id, permission
            )
        return self._is_admin

    async def get_admin_permissions(self) -> Set[str]:
        """Get all permissions for the current admin.

        Returns:
            Set of permission strings.
        """
        if not self._admin_user_id:
            return set()

        if self._permission_service:
            return await self._permission_service.get_user_permissions(
                self._admin_user_id
            )
        return set()

    # =========================================================================
    # Statistics
    # =========================================================================

    async def refresh_statistics(self) -> AdminPanelStatistics:
        """Refresh panel statistics.

        Returns:
            Updated AdminPanelStatistics.
        """
        stats = AdminPanelStatistics(
            operations_performed=self._operations_count,
            last_refresh=_utcnow(),
        )

        if self._user_repository:
            stats.total_users = await self._user_repository.count()
            # Count active users (simplified - would need repository support)
            stats.active_users = stats.total_users

        if self._role_repository:
            roles = await self._role_repository.list_all()
            stats.total_roles = len(roles)

        if self._feature_flag_repository:
            flags = await self._feature_flag_repository.list_all()
            stats.total_feature_flags = len(flags)
            stats.enabled_flags = sum(
                1 for f in flags if hasattr(f, "is_enabled") and f.is_enabled
            )

        if self._audit_repository:
            stats.total_audit_entries = await self._audit_repository.count()

        self._statistics = stats
        return stats

    def get_statistics(self) -> AdminPanelStatistics:
        """Get current statistics (without refresh).

        Returns:
            Current AdminPanelStatistics.
        """
        self._statistics.operations_performed = self._operations_count
        return self._statistics

    # =========================================================================
    # Rendering (6.1.12)
    # =========================================================================

    def render(self, surface: Any) -> None:
        """Render the admin panel.

        Args:
            surface: Pygame surface to render on.

        Note:
            This is a placeholder for pygame-gui integration.
            Full implementation would create UI elements for each tab.
        """
        if not self._visible or not PYGAME_AVAILABLE:
            return

        if not pygame:
            return

        # Draw panel background
        panel_rect = pygame.Rect(
            50,  # x offset
            50,  # y offset
            self._config.width,
            self._config.height,
        )

        # Draw background
        bg_color = self._config.theme_colors.get("background", (30, 30, 40))
        pygame.draw.rect(surface, bg_color, panel_rect)

        # Draw border
        border_color = self._config.theme_colors.get("border", (80, 80, 100))
        pygame.draw.rect(surface, border_color, panel_rect, 2)

        # Draw title bar
        title_rect = pygame.Rect(
            panel_rect.x,
            panel_rect.y,
            panel_rect.width,
            30,
        )
        panel_color = self._config.theme_colors.get("panel", (45, 45, 60))
        pygame.draw.rect(surface, panel_color, title_rect)

        # Note: Full implementation would use pygame_gui for proper UI elements

    def update(self, time_delta: float) -> None:
        """Update the admin panel.

        Args:
            time_delta: Time since last update in seconds.

        Note:
            This is a placeholder for pygame-gui integration.
        """
        if not self._visible:
            return

        # Update UI manager if available
        if self._ui_manager:
            self._ui_manager.update(time_delta)

    def handle_event(self, event: Any) -> bool:
        """Handle a pygame event.

        Args:
            event: Pygame event to handle.

        Returns:
            True if event was consumed, False otherwise.

        Note:
            This is a placeholder for pygame-gui integration.
        """
        if not self._visible:
            return False

        # Pass to UI manager if available
        if self._ui_manager:
            return self._ui_manager.process_events(event)

        return False

    # =========================================================================
    # Cleanup
    # =========================================================================

    def cleanup(self) -> None:
        """Cleanup panel resources."""
        self._simulation_context = None
        self._user_cache.clear()
        self._role_cache.clear()
        self._ui_elements.clear()
        self._visible = False
        self._state = AdminPanelState.CLOSED
        logger.debug("AdminPanel cleaned up")


# =============================================================================
# Factory Functions
# =============================================================================


def create_admin_panel(
    config: Optional[AdminPanelConfig] = None,
    account_service: Optional[IAccountService] = None,
    permission_service: Optional[IPermissionService] = None,
    role_repository: Optional[IRoleRepository] = None,
    user_role_repository: Optional[IUserRoleRepository] = None,
    feature_flag_repository: Optional[IFeatureFlagRepository] = None,
    audit_repository: Optional[IAuditRepository] = None,
    user_repository: Optional[IUserRepository] = None,
) -> AdminPanel:
    """Factory function to create an AdminPanel instance.

    Args:
        config: Panel configuration. Uses defaults if not provided.
        account_service: Service for account operations.
        permission_service: Service for permission checks.
        role_repository: Repository for role data.
        user_role_repository: Repository for user-role assignments.
        feature_flag_repository: Repository for feature flags.
        audit_repository: Repository for audit logging.
        user_repository: Repository for user data.

    Returns:
        Configured AdminPanel instance.

    Example:
        ```python
        panel = create_admin_panel(
            config=AdminPanelConfig(title="My Admin Panel"),
            permission_service=permission_service,
            user_repository=user_repo,
        )
        ```
    """
    return AdminPanel(
        config=config,
        account_service=account_service,
        permission_service=permission_service,
        role_repository=role_repository,
        user_role_repository=user_role_repository,
        feature_flag_repository=feature_flag_repository,
        audit_repository=audit_repository,
        user_repository=user_repository,
    )

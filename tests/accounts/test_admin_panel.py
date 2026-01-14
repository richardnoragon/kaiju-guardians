"""Unit tests for AdminPanel.

This module provides comprehensive unit tests for the AdminPanel,
including tests for:
- Panel initialization and configuration
- Admin context management
- Visibility and state control
- User list view with filtering
- Role assignment and removal
- Feature flag toggles
- Audit log viewing
- Role simulation
- Permission checks
- Statistics tracking
- Error handling

Test Coverage:
    - AdminPanelConfig dataclass
    - AdminPanel initialization
    - Admin context set/clear
    - Permission checking
    - User list with filters
    - Role assignment operations
    - Feature flag toggles
    - Audit log queries
    - Role simulation start/end
    - Statistics refresh
    - Edge cases and error handling
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.admin.panel import (
    AdminPanel,
    AdminPanelConfig,
    AdminPanelError,
    AdminPanelState,
    AdminPanelStatistics,
    AdminPanelTab,
    AdminPermission,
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
    _utcnow,
    create_admin_panel,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def config():
    """Create a default admin panel configuration."""
    return AdminPanelConfig()


@pytest.fixture
def panel(config):
    """Create an AdminPanel instance with default configuration."""
    return AdminPanel(config=config)


@pytest.fixture
def mock_user():
    """Create a mock user object."""
    user = MagicMock()
    user.id = "user_001"
    user.username = "testuser"
    user.is_active = True
    user.level = 5
    user.created_at = _utcnow()
    user.last_login_at = _utcnow()
    return user


@pytest.fixture
def mock_role():
    """Create a mock role object."""
    role = MagicMock()
    role.id = "admin"
    role.name = "Administrator"
    role.description = "Admin role"
    role.priority = 100
    role.is_system_role = True
    role.permissions = ["view_all_users", "manage_roles"]
    return role


@pytest.fixture
def mock_feature_flag():
    """Create a mock feature flag object."""
    flag = MagicMock()
    flag.id = str(uuid.uuid4())
    flag.name = "test_feature"
    flag.description = "A test feature"
    flag.is_enabled = False
    flag.role_override = None
    flag.modified_by = None
    flag.updated_at = _utcnow()
    return flag


@pytest.fixture
def mock_audit_entry():
    """Create a mock audit entry object."""
    entry = MagicMock()
    entry.id = str(uuid.uuid4())
    entry.timestamp = _utcnow()
    entry.event_type = "USER_CREATED"
    entry.action = "create"
    entry.actor_id = "admin_001"
    entry.target_id = "user_001"
    entry.target_type = "user"
    entry.details = {}
    return entry


@pytest.fixture
def mock_user_repository(mock_user):
    """Create a mock user repository."""
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_user
    repo.list_all.return_value = [mock_user]
    repo.search.return_value = [mock_user]
    repo.count.return_value = 1
    return repo


@pytest.fixture
def mock_role_repository(mock_role):
    """Create a mock role repository."""
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_role
    repo.list_all.return_value = [mock_role]
    return repo


@pytest.fixture
def mock_user_role_repository(mock_role):
    """Create a mock user-role repository."""
    repo = AsyncMock()
    repo.get_user_roles.return_value = [mock_role]
    repo.assign_role.return_value = MagicMock()
    repo.remove_role.return_value = True
    return repo


@pytest.fixture
def mock_feature_flag_repository(mock_feature_flag):
    """Create a mock feature flag repository."""
    repo = AsyncMock()
    repo.get_by_id.return_value = mock_feature_flag
    repo.list_all.return_value = [mock_feature_flag]
    toggled_flag = MagicMock()
    toggled_flag.id = mock_feature_flag.id
    toggled_flag.name = mock_feature_flag.name
    toggled_flag.is_enabled = True
    repo.toggle.return_value = toggled_flag
    return repo


@pytest.fixture
def mock_audit_repository(mock_audit_entry):
    """Create a mock audit repository."""
    repo = AsyncMock()
    repo.get_entries.return_value = [mock_audit_entry]
    repo.log_event.return_value = mock_audit_entry
    repo.count.return_value = 1
    return repo


@pytest.fixture
def mock_permission_service():
    """Create a mock permission service."""
    service = AsyncMock()
    service.has_permission.return_value = True
    service.get_user_permissions.return_value = {
        "view_all_users",
        "manage_roles",
        "toggle_features",
        "view_audit_log",
        "simulate_roles",
    }
    return service


@pytest.fixture
def panel_with_services(
    config,
    mock_user_repository,
    mock_role_repository,
    mock_user_role_repository,
    mock_feature_flag_repository,
    mock_audit_repository,
    mock_permission_service,
):
    """Create an AdminPanel with all mock services."""
    return AdminPanel(
        config=config,
        user_repository=mock_user_repository,
        role_repository=mock_role_repository,
        user_role_repository=mock_user_role_repository,
        feature_flag_repository=mock_feature_flag_repository,
        audit_repository=mock_audit_repository,
        permission_service=mock_permission_service,
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcnow:
    """Tests for _utcnow helper function."""

    def test_returns_datetime(self):
        """Test that _utcnow returns a datetime."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_has_timezone_info(self):
        """Test that result has timezone info."""
        result = _utcnow()
        assert result.tzinfo is not None

    def test_is_utc_timezone(self):
        """Test that timezone is UTC."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc


# =============================================================================
# Test Exception Classes
# =============================================================================


class TestAdminPanelError:
    """Tests for AdminPanelError exception."""

    def test_base_exception(self):
        """Test base exception creation."""
        error = AdminPanelError("Test error")
        assert str(error) == "Test error"

    def test_is_exception(self):
        """Test that it's an Exception subclass."""
        assert issubclass(AdminPanelError, Exception)


class TestAdminPermissionDeniedError:
    """Tests for AdminPermissionDeniedError exception."""

    def test_default_message(self):
        """Test default error message."""
        error = AdminPermissionDeniedError()
        assert "permission denied" in str(error).lower()

    def test_with_user_id(self):
        """Test error with user ID."""
        error = AdminPermissionDeniedError(user_id="user_001")
        assert error.user_id == "user_001"

    def test_with_required_permission(self):
        """Test error with required permission."""
        error = AdminPermissionDeniedError(required_permission="manage_roles")
        assert error.required_permission == "manage_roles"
        assert "manage_roles" in str(error)

    def test_custom_message(self):
        """Test custom error message."""
        error = AdminPermissionDeniedError(message="Custom denied message")
        assert str(error) == "Custom denied message"


class TestUserNotFoundError:
    """Tests for UserNotFoundError exception."""

    def test_with_user_id(self):
        """Test error with user ID."""
        error = UserNotFoundError("user_001")
        assert error.user_id == "user_001"
        assert "user_001" in str(error)

    def test_custom_message(self):
        """Test custom error message."""
        error = UserNotFoundError("user_001", message="User vanished")
        assert str(error) == "User vanished"


class TestRoleNotFoundError:
    """Tests for RoleNotFoundError exception."""

    def test_with_role_id(self):
        """Test error with role ID."""
        error = RoleNotFoundError("admin")
        assert error.role_id == "admin"
        assert "admin" in str(error)


class TestFeatureFlagNotFoundError:
    """Tests for FeatureFlagNotFoundError exception."""

    def test_with_flag_id(self):
        """Test error with flag ID."""
        error = FeatureFlagNotFoundError("test_flag")
        assert error.flag_id == "test_flag"
        assert "test_flag" in str(error)


class TestRoleAssignmentError:
    """Tests for RoleAssignmentError exception."""

    def test_with_ids_and_reason(self):
        """Test error with user ID, role ID, and reason."""
        error = RoleAssignmentError("user_001", "admin", "Role conflict")
        assert error.user_id == "user_001"
        assert error.role_id == "admin"
        assert error.reason == "Role conflict"
        assert "user_001" in str(error)
        assert "admin" in str(error)


class TestRoleSimulationError:
    """Tests for RoleSimulationError exception."""

    def test_with_role_and_reason(self):
        """Test error with role ID and reason."""
        error = RoleSimulationError("player", "Already simulating")
        assert error.role_id == "player"
        assert error.reason == "Already simulating"


# =============================================================================
# Test Enums
# =============================================================================


class TestAdminPanelState:
    """Tests for AdminPanelState enum."""

    def test_has_closed_state(self):
        """Test CLOSED state exists."""
        assert AdminPanelState.CLOSED is not None

    def test_has_open_state(self):
        """Test OPEN state exists."""
        assert AdminPanelState.OPEN is not None

    def test_has_loading_state(self):
        """Test LOADING state exists."""
        assert AdminPanelState.LOADING is not None

    def test_has_error_state(self):
        """Test ERROR state exists."""
        assert AdminPanelState.ERROR is not None


class TestAdminPanelTab:
    """Tests for AdminPanelTab enum."""

    def test_has_users_tab(self):
        """Test USERS tab exists."""
        assert AdminPanelTab.USERS is not None

    def test_has_roles_tab(self):
        """Test ROLES tab exists."""
        assert AdminPanelTab.ROLES is not None

    def test_has_features_tab(self):
        """Test FEATURES tab exists."""
        assert AdminPanelTab.FEATURES is not None

    def test_has_audit_log_tab(self):
        """Test AUDIT_LOG tab exists."""
        assert AdminPanelTab.AUDIT_LOG is not None

    def test_has_simulation_tab(self):
        """Test SIMULATION tab exists."""
        assert AdminPanelTab.SIMULATION is not None


class TestSortOrder:
    """Tests for SortOrder enum."""

    def test_ascending_value(self):
        """Test ASCENDING has correct value."""
        assert SortOrder.ASCENDING.value == "asc"

    def test_descending_value(self):
        """Test DESCENDING has correct value."""
        assert SortOrder.DESCENDING.value == "desc"


# =============================================================================
# Test Data Classes
# =============================================================================


class TestAdminPanelConfig:
    """Tests for AdminPanelConfig dataclass."""

    def test_default_values(self):
        """Test default configuration values."""
        config = AdminPanelConfig()
        assert config.title == "Admin Panel"
        assert config.width == 800
        assert config.height == 600
        assert config.items_per_page == 20
        assert config.max_audit_entries == 100
        assert config.enable_role_simulation is True
        assert config.require_confirmation_for_destructive is True
        assert config.auto_refresh_interval == 0.0
        assert config.font_size == 14
        assert config.show_timestamps is True

    def test_custom_values(self):
        """Test custom configuration values."""
        config = AdminPanelConfig(
            title="Custom Panel",
            width=1024,
            height=768,
            items_per_page=50,
        )
        assert config.title == "Custom Panel"
        assert config.width == 1024
        assert config.height == 768
        assert config.items_per_page == 50

    def test_theme_colors_default(self):
        """Test default theme colors."""
        config = AdminPanelConfig()
        assert "background" in config.theme_colors
        assert "text" in config.theme_colors
        assert "accent" in config.theme_colors


class TestUserListFilter:
    """Tests for UserListFilter dataclass."""

    def test_default_values(self):
        """Test default filter values."""
        filter_ = UserListFilter()
        assert filter_.search_query == ""
        assert filter_.role_filter is None
        assert filter_.is_active is None
        assert filter_.sort_by == "username"
        assert filter_.sort_order == SortOrder.ASCENDING
        assert filter_.page == 1
        assert filter_.page_size == 20

    def test_custom_values(self):
        """Test custom filter values."""
        filter_ = UserListFilter(
            search_query="john",
            role_filter="admin",
            is_active=True,
            sort_order=SortOrder.DESCENDING,
        )
        assert filter_.search_query == "john"
        assert filter_.role_filter == "admin"
        assert filter_.is_active is True
        assert filter_.sort_order == SortOrder.DESCENDING


class TestUserListItem:
    """Tests for UserListItem dataclass."""

    def test_default_values(self):
        """Test default item values."""
        item = UserListItem(user_id="u1", username="test")
        assert item.user_id == "u1"
        assert item.username == "test"
        assert item.roles == []
        assert item.is_active is True
        assert item.last_login is None
        assert item.created_at is None
        assert item.level == 1

    def test_with_roles(self):
        """Test item with roles."""
        item = UserListItem(
            user_id="u1",
            username="test",
            roles=["admin", "player"],
        )
        assert len(item.roles) == 2
        assert "admin" in item.roles


class TestUserListResult:
    """Tests for UserListResult dataclass."""

    def test_default_values(self):
        """Test default result values."""
        result = UserListResult()
        assert result.users == []
        assert result.total_count == 0
        assert result.page == 1
        assert result.page_size == 20
        assert result.total_pages == 0

    def test_with_users(self):
        """Test result with users."""
        user = UserListItem(user_id="u1", username="test")
        result = UserListResult(users=[user], total_count=1, total_pages=1)
        assert len(result.users) == 1
        assert result.total_count == 1


class TestRoleAssignmentRequest:
    """Tests for RoleAssignmentRequest dataclass."""

    def test_default_action(self):
        """Test default action is 'assign'."""
        request = RoleAssignmentRequest(user_id="u1", role_id="admin")
        assert request.action == "assign"
        assert request.assigned_by is None
        assert request.reason is None

    def test_remove_action(self):
        """Test remove action."""
        request = RoleAssignmentRequest(
            user_id="u1",
            role_id="admin",
            action="remove",
        )
        assert request.action == "remove"


class TestRoleAssignmentResult:
    """Tests for RoleAssignmentResult dataclass."""

    def test_creation(self):
        """Test result creation."""
        result = RoleAssignmentResult(
            success=True,
            user_id="u1",
            role_id="admin",
            action="assign",
        )
        assert result.success is True
        assert result.user_id == "u1"
        assert result.role_id == "admin"
        assert result.message == ""
        assert isinstance(result.timestamp, datetime)


class TestFeatureFlagItem:
    """Tests for FeatureFlagItem dataclass."""

    def test_creation(self):
        """Test item creation."""
        item = FeatureFlagItem(flag_id="f1", name="Test Flag")
        assert item.flag_id == "f1"
        assert item.name == "Test Flag"
        assert item.is_enabled is False
        assert item.role_override is None


class TestFeatureFlagToggleResult:
    """Tests for FeatureFlagToggleResult dataclass."""

    def test_creation(self):
        """Test result creation."""
        result = FeatureFlagToggleResult(
            success=True,
            flag_id="f1",
            new_state=True,
        )
        assert result.success is True
        assert result.new_state is True


class TestAuditLogFilter:
    """Tests for AuditLogFilter dataclass."""

    def test_default_values(self):
        """Test default filter values."""
        filter_ = AuditLogFilter()
        assert filter_.actor_id is None
        assert filter_.target_id is None
        assert filter_.event_type is None
        assert filter_.page == 1
        assert filter_.page_size == 50


class TestAuditLogItem:
    """Tests for AuditLogItem dataclass."""

    def test_creation(self):
        """Test item creation."""
        item = AuditLogItem(
            entry_id="e1",
            timestamp=_utcnow(),
            event_type="USER_CREATED",
            action="create",
        )
        assert item.entry_id == "e1"
        assert item.event_type == "USER_CREATED"
        assert item.details == {}


class TestRoleSimulationContext:
    """Tests for RoleSimulationContext dataclass."""

    def test_default_values(self):
        """Test default context values."""
        context = RoleSimulationContext()
        assert context.simulation_id != ""
        assert context.is_active is False
        assert context.original_permissions == set()
        assert context.simulated_permissions == set()


class TestRoleSimulationResult:
    """Tests for RoleSimulationResult dataclass."""

    def test_creation(self):
        """Test result creation."""
        result = RoleSimulationResult(success=True)
        assert result.success is True
        assert result.context is None
        assert result.message == ""


class TestAdminPanelStatistics:
    """Tests for AdminPanelStatistics dataclass."""

    def test_default_values(self):
        """Test default statistics values."""
        stats = AdminPanelStatistics()
        assert stats.total_users == 0
        assert stats.active_users == 0
        assert stats.total_roles == 0
        assert stats.total_feature_flags == 0
        assert stats.enabled_flags == 0
        assert stats.operations_performed == 0


# =============================================================================
# Test AdminPanel Initialization
# =============================================================================


class TestAdminPanelInit:
    """Tests for AdminPanel initialization."""

    def test_default_initialization(self):
        """Test initialization with defaults."""
        panel = AdminPanel()
        assert panel.config is not None
        assert panel.state == AdminPanelState.CLOSED
        assert panel.current_tab == AdminPanelTab.USERS
        assert panel.admin_user_id is None
        assert panel.is_visible is False

    def test_with_config(self, config):
        """Test initialization with custom config."""
        panel = AdminPanel(config=config)
        assert panel.config == config

    def test_with_services(self, panel_with_services):
        """Test initialization with services."""
        assert panel_with_services._user_repository is not None
        assert panel_with_services._role_repository is not None
        assert panel_with_services._permission_service is not None


# =============================================================================
# Test Admin Context Management
# =============================================================================


class TestAdminContext:
    """Tests for admin context management."""

    @pytest.mark.asyncio
    async def test_set_admin_context_without_permission_service(self, panel):
        """Test setting admin context without permission service."""
        result = await panel.set_admin_context("admin_001")
        assert result is True
        assert panel.admin_user_id == "admin_001"

    @pytest.mark.asyncio
    async def test_set_admin_context_with_permission_service(self, panel_with_services):
        """Test setting admin context with permission service."""
        result = await panel_with_services.set_admin_context("admin_001")
        assert result is True
        assert panel_with_services.admin_user_id == "admin_001"

    @pytest.mark.asyncio
    async def test_set_admin_context_denied(self, mock_permission_service):
        """Test admin context denied."""
        mock_permission_service.has_permission.return_value = False
        panel = AdminPanel(permission_service=mock_permission_service)

        with pytest.raises(AdminPermissionDeniedError):
            await panel.set_admin_context("regular_user")

    def test_clear_admin_context(self, panel):
        """Test clearing admin context."""
        panel._admin_user_id = "admin_001"
        panel._is_admin = True
        panel.clear_admin_context()
        assert panel.admin_user_id is None
        assert panel._is_admin is False


# =============================================================================
# Test Visibility and State Control
# =============================================================================


class TestVisibilityControl:
    """Tests for visibility control."""

    @pytest.mark.asyncio
    async def test_show_panel(self, panel_with_services):
        """Test showing the panel."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services.show()
        assert panel_with_services.is_visible is True
        assert panel_with_services.state == AdminPanelState.OPEN

    def test_show_panel_without_context(self, panel):
        """Test showing panel without admin context."""
        with pytest.raises(AdminPermissionDeniedError):
            panel.show()

    @pytest.mark.asyncio
    async def test_hide_panel(self, panel_with_services):
        """Test hiding the panel."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services.show()
        panel_with_services.hide()
        assert panel_with_services.is_visible is False
        assert panel_with_services.state == AdminPanelState.CLOSED

    @pytest.mark.asyncio
    async def test_toggle_visibility(self, panel_with_services):
        """Test toggling visibility."""
        await panel_with_services.set_admin_context("admin_001")

        result = panel_with_services.toggle_visibility()
        assert result is True

        result = panel_with_services.toggle_visibility()
        assert result is False

    def test_set_tab(self, panel):
        """Test setting current tab."""
        panel.set_tab(AdminPanelTab.ROLES)
        assert panel.current_tab == AdminPanelTab.ROLES


# =============================================================================
# Test User List View
# =============================================================================


class TestUserListView:
    """Tests for user list view functionality."""

    @pytest.mark.asyncio
    async def test_get_user_list_without_context(self, panel):
        """Test getting user list without admin context."""
        with pytest.raises(AdminPermissionDeniedError):
            await panel.get_user_list()

    @pytest.mark.asyncio
    async def test_get_user_list(self, panel_with_services):
        """Test getting user list."""
        await panel_with_services.set_admin_context("admin_001")
        result = await panel_with_services.get_user_list()

        assert isinstance(result, UserListResult)
        assert result.total_count >= 0

    @pytest.mark.asyncio
    async def test_get_user_list_with_filter(self, panel_with_services):
        """Test getting user list with filter."""
        await panel_with_services.set_admin_context("admin_001")
        filter_ = UserListFilter(search_query="test")
        result = await panel_with_services.get_user_list(filter_)

        assert result.filter_applied == filter_

    @pytest.mark.asyncio
    async def test_get_user_list_pagination(self, panel_with_services):
        """Test user list pagination."""
        await panel_with_services.set_admin_context("admin_001")
        filter_ = UserListFilter(page=1, page_size=10)
        result = await panel_with_services.get_user_list(filter_)

        assert result.page == 1
        assert result.page_size == 10

    @pytest.mark.asyncio
    async def test_get_user_details(self, panel_with_services):
        """Test getting user details."""
        await panel_with_services.set_admin_context("admin_001")
        result = await panel_with_services.get_user_details("user_001")

        assert isinstance(result, UserListItem)
        assert result.user_id == "user_001"

    @pytest.mark.asyncio
    async def test_get_user_details_not_found(self, panel_with_services):
        """Test getting details for non-existent user."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services._user_repository.get_by_id.return_value = None

        with pytest.raises(UserNotFoundError):
            await panel_with_services.get_user_details("nonexistent")


# =============================================================================
# Test Role Assignment
# =============================================================================


class TestRoleAssignment:
    """Tests for role assignment functionality."""

    @pytest.mark.asyncio
    async def test_get_available_roles(self, panel_with_services):
        """Test getting available roles."""
        await panel_with_services.set_admin_context("admin_001")
        roles = await panel_with_services.get_available_roles()

        assert isinstance(roles, list)
        assert len(roles) > 0
        assert "id" in roles[0]
        assert "name" in roles[0]

    @pytest.mark.asyncio
    async def test_assign_role(self, panel_with_services):
        """Test assigning a role."""
        await panel_with_services.set_admin_context("admin_001")
        request = RoleAssignmentRequest(
            user_id="user_001",
            role_id="admin",
            action="assign",
        )
        result = await panel_with_services.assign_role(request)

        assert result.success is True
        assert result.action == "assign"

    @pytest.mark.asyncio
    async def test_remove_role(self, panel_with_services):
        """Test removing a role."""
        await panel_with_services.set_admin_context("admin_001")
        request = RoleAssignmentRequest(
            user_id="user_001",
            role_id="admin",
            action="remove",
        )
        result = await panel_with_services.assign_role(request)

        assert result.success is True
        assert result.action == "remove"

    @pytest.mark.asyncio
    async def test_assign_role_user_not_found(self, panel_with_services):
        """Test assigning role to non-existent user."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services._user_repository.get_by_id.return_value = None

        request = RoleAssignmentRequest(
            user_id="nonexistent",
            role_id="admin",
            action="assign",
        )

        with pytest.raises(UserNotFoundError):
            await panel_with_services.assign_role(request)

    @pytest.mark.asyncio
    async def test_assign_role_role_not_found(self, panel_with_services):
        """Test assigning non-existent role."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services._role_repository.get_by_id.return_value = None

        request = RoleAssignmentRequest(
            user_id="user_001",
            role_id="nonexistent",
            action="assign",
        )

        with pytest.raises(RoleNotFoundError):
            await panel_with_services.assign_role(request)

    @pytest.mark.asyncio
    async def test_assign_role_invalid_action(self, panel_with_services):
        """Test role assignment with invalid action."""
        await panel_with_services.set_admin_context("admin_001")

        request = RoleAssignmentRequest(
            user_id="user_001",
            role_id="admin",
            action="invalid_action",
        )

        with pytest.raises(RoleAssignmentError):
            await panel_with_services.assign_role(request)


# =============================================================================
# Test Feature Flag Toggles
# =============================================================================


class TestFeatureFlagToggles:
    """Tests for feature flag toggle functionality."""

    @pytest.mark.asyncio
    async def test_get_feature_flags(self, panel_with_services):
        """Test getting feature flags."""
        await panel_with_services.set_admin_context("admin_001")
        flags = await panel_with_services.get_feature_flags()

        assert isinstance(flags, list)
        assert len(flags) > 0
        assert isinstance(flags[0], FeatureFlagItem)

    @pytest.mark.asyncio
    async def test_toggle_feature_flag(self, panel_with_services):
        """Test toggling a feature flag."""
        await panel_with_services.set_admin_context("admin_001")

        flag_id = str(uuid.uuid4())
        result = await panel_with_services.toggle_feature_flag(flag_id)

        assert isinstance(result, FeatureFlagToggleResult)
        assert result.success is True
        assert result.new_state is True

    @pytest.mark.asyncio
    async def test_toggle_feature_flag_not_found(self, panel_with_services):
        """Test toggling non-existent flag."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services._feature_flag_repository.toggle.return_value = None

        with pytest.raises(FeatureFlagNotFoundError):
            await panel_with_services.toggle_feature_flag("nonexistent")


# =============================================================================
# Test Audit Log Viewer
# =============================================================================


class TestAuditLogViewer:
    """Tests for audit log viewer functionality."""

    @pytest.mark.asyncio
    async def test_get_audit_log(self, panel_with_services):
        """Test getting audit log."""
        await panel_with_services.set_admin_context("admin_001")
        result = await panel_with_services.get_audit_log()

        assert isinstance(result, AuditLogResult)
        assert result.total_count >= 0

    @pytest.mark.asyncio
    async def test_get_audit_log_with_filter(self, panel_with_services):
        """Test getting audit log with filter."""
        await panel_with_services.set_admin_context("admin_001")
        filter_ = AuditLogFilter(actor_id="admin_001")
        result = await panel_with_services.get_audit_log(filter_)

        assert result.filter_applied == filter_

    @pytest.mark.asyncio
    async def test_get_audit_log_pagination(self, panel_with_services):
        """Test audit log pagination."""
        await panel_with_services.set_admin_context("admin_001")
        filter_ = AuditLogFilter(page=1, page_size=25)
        result = await panel_with_services.get_audit_log(filter_)

        assert result.page == 1
        assert result.page_size == 25


# =============================================================================
# Test Role Simulation
# =============================================================================


class TestRoleSimulation:
    """Tests for role simulation functionality."""

    @pytest.mark.asyncio
    async def test_start_role_simulation(self, panel_with_services):
        """Test starting role simulation."""
        await panel_with_services.set_admin_context("admin_001")
        result = await panel_with_services.start_role_simulation("player")

        assert result.success is True
        assert result.context is not None
        assert result.context.is_active is True
        assert panel_with_services.is_simulating_role is True

    @pytest.mark.asyncio
    async def test_end_role_simulation(self, panel_with_services):
        """Test ending role simulation."""
        await panel_with_services.set_admin_context("admin_001")
        await panel_with_services.start_role_simulation("player")

        result = await panel_with_services.end_role_simulation()

        assert result.success is True
        assert panel_with_services.is_simulating_role is False

    @pytest.mark.asyncio
    async def test_end_simulation_without_active(self, panel_with_services):
        """Test ending simulation when none is active."""
        await panel_with_services.set_admin_context("admin_001")

        with pytest.raises(RoleSimulationError):
            await panel_with_services.end_role_simulation()

    @pytest.mark.asyncio
    async def test_start_simulation_when_already_active(self, panel_with_services):
        """Test starting simulation when one is already active."""
        await panel_with_services.set_admin_context("admin_001")
        await panel_with_services.start_role_simulation("player")

        with pytest.raises(RoleSimulationError):
            await panel_with_services.start_role_simulation("admin")

    @pytest.mark.asyncio
    async def test_simulation_disabled(self, panel_with_services):
        """Test simulation when disabled in config."""
        panel_with_services._config.enable_role_simulation = False
        await panel_with_services.set_admin_context("admin_001")

        with pytest.raises(RoleSimulationError):
            await panel_with_services.start_role_simulation("player")

    @pytest.mark.asyncio
    async def test_simulate_nonexistent_role(self, panel_with_services):
        """Test simulating non-existent role."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services._role_repository.get_by_id.return_value = None

        with pytest.raises(RoleNotFoundError):
            await panel_with_services.start_role_simulation("nonexistent")

    @pytest.mark.asyncio
    async def test_get_effective_permissions_during_simulation(
        self, panel_with_services
    ):
        """Test getting effective permissions during simulation."""
        await panel_with_services.set_admin_context("admin_001")
        await panel_with_services.start_role_simulation("player")

        permissions = panel_with_services.get_effective_permissions()
        assert isinstance(permissions, set)


# =============================================================================
# Test Permission Checks
# =============================================================================


class TestPermissionChecks:
    """Tests for permission checking functionality."""

    @pytest.mark.asyncio
    async def test_check_admin_permission(self, panel_with_services):
        """Test checking admin permission."""
        await panel_with_services.set_admin_context("admin_001")
        result = await panel_with_services.check_admin_permission("view_all_users")
        assert result is True

    @pytest.mark.asyncio
    async def test_get_admin_permissions(self, panel_with_services):
        """Test getting all admin permissions."""
        await panel_with_services.set_admin_context("admin_001")
        permissions = await panel_with_services.get_admin_permissions()

        assert isinstance(permissions, set)
        assert len(permissions) > 0

    @pytest.mark.asyncio
    async def test_check_permission_without_context(self, panel_with_services):
        """Test permission check without admin context."""
        result = await panel_with_services.check_admin_permission("view_all_users")
        assert result is False


# =============================================================================
# Test Statistics
# =============================================================================


class TestStatistics:
    """Tests for statistics functionality."""

    @pytest.mark.asyncio
    async def test_refresh_statistics(self, panel_with_services):
        """Test refreshing statistics."""
        await panel_with_services.set_admin_context("admin_001")
        stats = await panel_with_services.refresh_statistics()

        assert isinstance(stats, AdminPanelStatistics)
        assert stats.total_users == 1
        assert stats.total_roles == 1
        assert stats.total_feature_flags == 1

    def test_get_statistics(self, panel):
        """Test getting current statistics."""
        stats = panel.get_statistics()
        assert isinstance(stats, AdminPanelStatistics)

    @pytest.mark.asyncio
    async def test_operations_count_increments(self, panel_with_services):
        """Test that operations count increments."""
        await panel_with_services.set_admin_context("admin_001")

        initial_count = panel_with_services._operations_count
        await panel_with_services.get_user_list()

        assert panel_with_services._operations_count == initial_count + 1


# =============================================================================
# Test Rendering
# =============================================================================


class TestRendering:
    """Tests for rendering functionality."""

    def test_render_when_not_visible(self, panel):
        """Test render when panel is not visible."""
        mock_surface = MagicMock()
        panel.render(mock_surface)
        # Should not raise

    def test_update_when_not_visible(self, panel):
        """Test update when panel is not visible."""
        panel.update(0.016)  # ~60 FPS delta
        # Should not raise

    def test_handle_event_when_not_visible(self, panel):
        """Test event handling when not visible."""
        mock_event = MagicMock()
        result = panel.handle_event(mock_event)
        assert result is False


# =============================================================================
# Test Cleanup
# =============================================================================


class TestCleanup:
    """Tests for cleanup functionality."""

    @pytest.mark.asyncio
    async def test_cleanup(self, panel_with_services):
        """Test panel cleanup."""
        await panel_with_services.set_admin_context("admin_001")
        panel_with_services.show()
        await panel_with_services.start_role_simulation("player")

        panel_with_services.cleanup()

        assert panel_with_services.is_visible is False
        assert panel_with_services.state == AdminPanelState.CLOSED
        assert panel_with_services._simulation_context is None


# =============================================================================
# Test Factory Function
# =============================================================================


class TestFactoryFunction:
    """Tests for create_admin_panel factory function."""

    def test_create_with_defaults(self):
        """Test creating panel with defaults."""
        panel = create_admin_panel()
        assert isinstance(panel, AdminPanel)

    def test_create_with_config(self):
        """Test creating panel with custom config."""
        config = AdminPanelConfig(title="Custom Panel")
        panel = create_admin_panel(config=config)
        assert panel.config.title == "Custom Panel"

    def test_create_with_services(
        self,
        mock_user_repository,
        mock_permission_service,
    ):
        """Test creating panel with services."""
        panel = create_admin_panel(
            user_repository=mock_user_repository,
            permission_service=mock_permission_service,
        )
        assert panel._user_repository is not None
        assert panel._permission_service is not None


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_empty_user_repository(self, panel_with_services):
        """Test with empty user repository."""
        panel_with_services._user_repository.list_all.return_value = []
        await panel_with_services.set_admin_context("admin_001")

        result = await panel_with_services.get_user_list()
        assert result.total_count == 0
        assert result.users == []

    @pytest.mark.asyncio
    async def test_no_repositories(self, panel):
        """Test panel with no repositories."""
        panel._admin_user_id = "admin_001"
        panel._is_admin = True

        result = await panel.get_user_list()
        assert result.users == []

    @pytest.mark.asyncio
    async def test_get_available_roles_no_repository(self, panel):
        """Test getting roles with no repository."""
        panel._admin_user_id = "admin_001"
        panel._is_admin = True

        roles = await panel.get_available_roles()
        assert roles == []

    @pytest.mark.asyncio
    async def test_get_feature_flags_no_repository(self, panel):
        """Test getting flags with no repository."""
        panel._admin_user_id = "admin_001"
        panel._is_admin = True

        flags = await panel.get_feature_flags()
        assert flags == []

    @pytest.mark.asyncio
    async def test_get_audit_log_no_repository(self, panel):
        """Test getting audit log with no repository."""
        panel._admin_user_id = "admin_001"
        panel._is_admin = True

        result = await panel.get_audit_log()
        assert result.entries == []

    def test_simulation_context_property_when_none(self, panel):
        """Test simulation context when none exists."""
        assert panel.simulation_context is None

    def test_is_simulating_role_when_none(self, panel):
        """Test is_simulating_role when no simulation."""
        assert panel.is_simulating_role is False


# =============================================================================
# Test AdminPermission Constants
# =============================================================================


class TestAdminPermissionConstants:
    """Tests for AdminPermission constants."""

    def test_view_all_users(self):
        """Test VIEW_ALL_USERS constant."""
        assert AdminPermission.VIEW_ALL_USERS == "view_all_users"

    def test_manage_roles(self):
        """Test MANAGE_ROLES constant."""
        assert AdminPermission.MANAGE_ROLES == "manage_roles"

    def test_toggle_features(self):
        """Test TOGGLE_FEATURES constant."""
        assert AdminPermission.TOGGLE_FEATURES == "toggle_features"

    def test_view_audit_log(self):
        """Test VIEW_AUDIT_LOG constant."""
        assert AdminPermission.VIEW_AUDIT_LOG == "view_audit_log"

    def test_simulate_roles(self):
        """Test SIMULATE_ROLES constant."""
        assert AdminPermission.SIMULATE_ROLES == "simulate_roles"


# =============================================================================
# Integration Tests
# =============================================================================


class TestIntegration:
    """Integration tests for AdminPanel."""

    @pytest.mark.asyncio
    async def test_full_user_management_workflow(self, panel_with_services):
        """Test complete user management workflow."""
        # Set admin context
        await panel_with_services.set_admin_context("admin_001")

        # Show panel
        panel_with_services.show()
        assert panel_with_services.is_visible

        # Get user list
        users = await panel_with_services.get_user_list()
        assert users.total_count > 0

        # Get user details
        user_id = users.users[0].user_id
        details = await panel_with_services.get_user_details(user_id)
        assert details is not None

        # Assign role
        request = RoleAssignmentRequest(
            user_id=user_id,
            role_id="admin",
            action="assign",
        )
        result = await panel_with_services.assign_role(request)
        assert result.success

        # Hide panel
        panel_with_services.hide()
        assert not panel_with_services.is_visible

    @pytest.mark.asyncio
    async def test_full_simulation_workflow(self, panel_with_services):
        """Test complete role simulation workflow."""
        await panel_with_services.set_admin_context("admin_001")

        # Start simulation
        result = await panel_with_services.start_role_simulation("player")
        assert result.success
        assert panel_with_services.is_simulating_role

        # Check effective permissions
        permissions = panel_with_services.get_effective_permissions()
        assert isinstance(permissions, set)

        # End simulation
        result = await panel_with_services.end_role_simulation()
        assert result.success
        assert not panel_with_services.is_simulating_role

    @pytest.mark.asyncio
    async def test_audit_integration(self, panel_with_services):
        """Test that operations create audit entries."""
        await panel_with_services.set_admin_context("admin_001")

        # Toggle feature flag
        result = await panel_with_services.toggle_feature_flag("test_flag")
        assert result.success
        assert result.audit_entry_id is not None

        # Verify audit repo was called
        panel_with_services._audit_repository.log_event.assert_called()

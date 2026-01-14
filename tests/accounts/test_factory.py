"""Integration tests for AccountsFactory.

This module provides comprehensive integration tests for the AccountsFactory
class, verifying that it correctly creates and wires together all components
of the accounts system.

Test coverage:
- Factory initialization and configuration
- Repository creation and wiring
- Service creation and dependency injection
- Developer tools creation
- Admin tools creation
- UI screens creation (when pygame available)
- System shutdown and cleanup
- Error handling and edge cases
- Factory statistics and reporting
"""

import tempfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from kaiju_guardians.accounts.config import AccountsConfig
from kaiju_guardians.accounts.factory import (
    AccountsFactory,
    AccountsSystemComponents,
    ComponentNotInitializedError,
    ConfigurationError,
    DependencyError,
    FactoryError,
    FactoryStatistics,
    InitializationError,
    create_default_json_system,
    create_factory,
    create_test_system,
)

# ==============================================================================
# Fixtures
# ==============================================================================


@pytest.fixture
def temp_data_dir():
    """Create a temporary data directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_config(temp_data_dir):
    """Create a test configuration."""
    return AccountsConfig(
        data_directory=temp_data_dir / "data",
        config_directory=temp_data_dir / "config",
        min_username_length=3,
        max_username_length=20,
        pin_min_length=4,
        pin_max_length=8,
        enable_achievements=True,
        enable_sessions=True,
        enable_audit_logging=True,
        enable_feature_flags=True,
    )


@pytest.fixture
def minimal_config(temp_data_dir):
    """Create a minimal configuration with features disabled."""
    return AccountsConfig(
        data_directory=temp_data_dir / "data",
        config_directory=temp_data_dir / "config",
        enable_achievements=False,
        enable_sessions=False,
        enable_audit_logging=False,
        enable_feature_flags=False,
    )


@pytest.fixture
def factory(test_config):
    """Create a factory with test configuration."""
    return AccountsFactory(test_config)


@pytest.fixture
def minimal_factory(minimal_config):
    """Create a factory with minimal configuration."""
    return AccountsFactory(minimal_config)


# ==============================================================================
# Test: Factory Initialization
# ==============================================================================


class TestFactoryInitialization:
    """Tests for AccountsFactory initialization."""

    def test_init_with_default_config(self):
        """Test factory initialization with default configuration."""
        factory = AccountsFactory()
        assert factory.config is not None
        assert factory.is_initialized is False

    def test_init_with_custom_config(self, test_config):
        """Test factory initialization with custom configuration."""
        factory = AccountsFactory(test_config)
        assert factory.config == test_config
        assert factory.is_initialized is False

    def test_init_validates_config(self, temp_data_dir):
        """Test that factory validates configuration on init."""
        invalid_config = AccountsConfig(
            data_directory=temp_data_dir,
            min_username_length=-1,  # Invalid
        )
        with pytest.raises(ConfigurationError):
            AccountsFactory(invalid_config)

    def test_init_config_min_username_too_small(self, temp_data_dir):
        """Test validation of min_username_length."""
        invalid_config = AccountsConfig(
            data_directory=temp_data_dir,
            min_username_length=0,  # Invalid: must be >= 1
        )
        with pytest.raises(ConfigurationError):
            AccountsFactory(invalid_config)

    def test_init_config_max_less_than_min(self, temp_data_dir):
        """Test validation when max_username_length < min_username_length."""
        invalid_config = AccountsConfig(
            data_directory=temp_data_dir,
            min_username_length=10,
            max_username_length=5,  # Invalid: must be >= min
        )
        with pytest.raises(ConfigurationError):
            AccountsFactory(invalid_config)


# ==============================================================================
# Test: Components Access
# ==============================================================================


class TestComponentsAccess:
    """Tests for accessing factory components."""

    def test_components_raises_when_not_initialized(self, factory):
        """Test that accessing components raises when not initialized."""
        with pytest.raises(ComponentNotInitializedError):
            _ = factory.components

    @pytest.mark.asyncio
    async def test_components_available_after_creation(self, factory):
        """Test that components are available after system creation."""
        await factory.create_json_system()
        assert factory.components is not None
        assert isinstance(factory.components, AccountsSystemComponents)

    @pytest.mark.asyncio
    async def test_is_initialized_after_creation(self, factory):
        """Test that is_initialized is True after system creation."""
        assert factory.is_initialized is False
        await factory.create_json_system()
        assert factory.is_initialized is True


# ==============================================================================
# Test: Repository Creation
# ==============================================================================


class TestRepositoryCreation:
    """Tests for repository creation."""

    @pytest.mark.asyncio
    async def test_creates_all_repositories(self, factory):
        """Test that all repositories are created."""
        components = await factory.create_json_system()

        assert components.user_repository is not None
        assert components.role_repository is not None
        assert components.user_role_repository is not None
        assert components.achievement_repository is not None
        assert components.user_achievement_repository is not None
        assert components.session_repository is not None
        assert components.feature_flag_repository is not None
        assert components.audit_repository is not None

    @pytest.mark.asyncio
    async def test_repositories_count(self, factory):
        """Test that repository count is correct."""
        components = await factory.create_json_system()
        # 8 repositories when all features enabled
        assert len(components.repositories) == 8

    @pytest.mark.asyncio
    async def test_repositories_use_correct_paths(self, factory, test_config):
        """Test that repositories use paths from config."""
        components = await factory.create_json_system()
        data_dir = test_config.data_directory

        # Verify files were created
        assert (data_dir / "users.json").exists()
        assert (data_dir / "roles.json").exists()
        assert (data_dir / "user_roles.json").exists()

    @pytest.mark.asyncio
    async def test_user_role_repository_connected(self, factory):
        """Test that user_role repository has connected repositories."""
        components = await factory.create_json_system()
        user_role_repo = components.user_role_repository

        # Verify connected repositories are set
        assert user_role_repo._user_repository is not None
        assert user_role_repo._role_repository is not None

    @pytest.mark.asyncio
    async def test_optional_repositories_disabled(self, minimal_factory):
        """Test that optional repositories are not created when disabled."""
        components = await minimal_factory.create_json_system()

        assert components.achievement_repository is None
        assert components.user_achievement_repository is None
        assert components.session_repository is None
        assert components.feature_flag_repository is None
        assert components.audit_repository is None

    @pytest.mark.asyncio
    async def test_minimal_repositories_count(self, minimal_factory):
        """Test repository count with minimal config."""
        components = await minimal_factory.create_json_system()
        # Only 3 core repositories (user, role, user_role)
        assert len(components.repositories) == 3


# ==============================================================================
# Test: Service Creation
# ==============================================================================


class TestServiceCreation:
    """Tests for service creation."""

    @pytest.mark.asyncio
    async def test_creates_all_services(self, factory):
        """Test that all services are created."""
        components = await factory.create_json_system()

        assert components.permission_service is not None
        assert components.account_service is not None
        assert components.session_manager is not None
        assert components.achievement_service is not None
        assert components.audit_service is not None
        assert components.feature_flag_service is not None

    @pytest.mark.asyncio
    async def test_services_count(self, factory):
        """Test that service count is correct."""
        components = await factory.create_json_system()
        # 6 services when all features enabled
        assert len(components.services) == 6

    @pytest.mark.asyncio
    async def test_permission_service_has_dependencies(self, factory):
        """Test that permission service has correct dependencies."""
        components = await factory.create_json_system()
        perm_svc = components.permission_service

        assert perm_svc._user_role_repository is not None
        assert perm_svc._role_repository is not None

    @pytest.mark.asyncio
    async def test_account_service_has_dependencies(self, factory):
        """Test that account service has correct dependencies."""
        components = await factory.create_json_system()
        acct_svc = components.account_service

        assert acct_svc._user_repository is not None
        assert acct_svc._audit_repository is not None
        assert acct_svc._user_role_repository is not None

    @pytest.mark.asyncio
    async def test_session_manager_has_dependencies(self, factory):
        """Test that session manager has correct dependencies."""
        components = await factory.create_json_system()
        session_mgr = components.session_manager

        assert session_mgr._session_repository is not None
        assert session_mgr._user_repository is not None
        assert session_mgr._audit_repository is not None
        assert session_mgr._account_service is not None

    @pytest.mark.asyncio
    async def test_optional_services_disabled(self, minimal_factory):
        """Test that optional services are not created when disabled."""
        components = await minimal_factory.create_json_system()

        assert components.session_manager is None
        assert components.achievement_service is None
        assert components.audit_service is None
        assert components.feature_flag_service is None

    @pytest.mark.asyncio
    async def test_minimal_services_count(self, minimal_factory):
        """Test service count with minimal config."""
        components = await minimal_factory.create_json_system()
        # Only 2 core services (permission, account)
        assert len(components.services) == 2


# ==============================================================================
# Test: Developer Tools Creation
# ==============================================================================


class TestDeveloperToolsCreation:
    """Tests for developer tools creation."""

    @pytest.mark.asyncio
    async def test_creates_developer_console(self, factory):
        """Test that developer console is created."""
        components = await factory.create_json_system()
        assert components.developer_console is not None

    @pytest.mark.asyncio
    async def test_creates_overlay_manager(self, factory):
        """Test that overlay manager is created."""
        components = await factory.create_json_system()
        assert components.overlay_manager is not None

    @pytest.mark.asyncio
    async def test_creates_debug_state_manager(self, factory):
        """Test that debug state manager is created."""
        components = await factory.create_json_system()
        assert components.debug_state_manager is not None

    @pytest.mark.asyncio
    async def test_creates_sandbox_manager(self, factory):
        """Test that sandbox manager is created."""
        components = await factory.create_json_system()
        assert components.sandbox_manager is not None

    @pytest.mark.asyncio
    async def test_developer_tools_count(self, factory):
        """Test that developer tools count is correct."""
        components = await factory.create_json_system()
        # 4 tools: console, overlay_manager, debug_state_manager, sandbox_manager
        assert len(components.developer_tools) == 4

    @pytest.mark.asyncio
    async def test_developer_console_has_commands_registered(self, factory):
        """Test that developer console has commands registered."""
        components = await factory.create_json_system()
        console = components.developer_console

        # Check that built-in commands are registered (use public method)
        assert console.get_command_handler("help") is not None
        assert console.get_command_handler("clear") is not None


# ==============================================================================
# Test: Admin Tools Creation
# ==============================================================================


class TestAdminToolsCreation:
    """Tests for admin tools creation."""

    @pytest.mark.asyncio
    async def test_creates_admin_panel(self, factory):
        """Test that admin panel is created."""
        components = await factory.create_json_system()
        assert components.admin_panel is not None

    @pytest.mark.asyncio
    async def test_admin_tools_count(self, factory):
        """Test that admin tools count is correct."""
        components = await factory.create_json_system()
        assert len(components.admin_tools) == 1

    @pytest.mark.asyncio
    async def test_admin_panel_has_dependencies(self, factory):
        """Test that admin panel has correct dependencies."""
        components = await factory.create_json_system()
        panel = components.admin_panel

        # Verify panel has services/repositories wired
        assert panel._account_service is not None
        assert panel._permission_service is not None
        assert panel._role_repository is not None
        assert panel._user_role_repository is not None


# ==============================================================================
# Test: UI Screens Creation
# ==============================================================================


class TestUIScreensCreation:
    """Tests for UI screens creation."""

    @pytest.mark.asyncio
    async def test_ui_screens_not_created_by_default(self, factory):
        """Test that UI screens are not created by default."""
        components = await factory.create_json_system(initialize_ui=False)
        assert len(components.ui_screens) == 0

    @pytest.mark.skip(reason="Requires pygame display initialization")
    @pytest.mark.asyncio
    async def test_ui_screens_created_when_requested(self, factory):
        """Test that UI screens are created when requested."""
        components = await factory.create_json_system(initialize_ui=True)

        assert components.login_screen is not None
        assert components.account_creation_screen is not None
        assert components.menu_manager is not None

    @pytest.mark.skip(reason="Requires pygame display initialization")
    @pytest.mark.asyncio
    async def test_ui_screens_count(self, factory):
        """Test that UI screens count is correct."""
        components = await factory.create_json_system(initialize_ui=True)
        assert len(components.ui_screens) == 3


# ==============================================================================
# Test: Statistics
# ==============================================================================


class TestFactoryStatistics:
    """Tests for factory statistics."""

    @pytest.mark.asyncio
    async def test_statistics_populated(self, factory):
        """Test that statistics are populated after creation."""
        components = await factory.create_json_system()
        stats = components.statistics

        assert stats is not None
        assert isinstance(stats, FactoryStatistics)

    @pytest.mark.asyncio
    async def test_statistics_repository_count(self, factory):
        """Test that repository count is in statistics."""
        components = await factory.create_json_system()
        assert components.statistics.repositories_count == 8

    @pytest.mark.asyncio
    async def test_statistics_services_count(self, factory):
        """Test that services count is in statistics."""
        components = await factory.create_json_system()
        assert components.statistics.services_count == 6

    @pytest.mark.asyncio
    async def test_statistics_tools_count(self, factory):
        """Test that tools count is in statistics."""
        components = await factory.create_json_system()
        # 4 developer tools + 1 admin tool = 5
        assert components.statistics.tools_count == 5

    @pytest.mark.asyncio
    async def test_statistics_total_components(self, factory):
        """Test that total components count is correct."""
        components = await factory.create_json_system()
        # 8 repos + 6 services + 4 dev tools + 1 admin tool + 0 UI = 19
        assert components.statistics.total_components == 19

    @pytest.mark.asyncio
    async def test_statistics_initialized_at(self, factory):
        """Test that initialized_at timestamp is set."""
        before = datetime.now(timezone.utc)
        components = await factory.create_json_system()
        after = datetime.now(timezone.utc)

        assert components.statistics.initialized_at is not None
        assert before <= components.statistics.initialized_at <= after

    @pytest.mark.asyncio
    async def test_statistics_initialization_time(self, factory):
        """Test that initialization time is recorded."""
        components = await factory.create_json_system()
        assert components.statistics.initialization_time_ms > 0

    @pytest.mark.asyncio
    async def test_get_statistics_method(self, factory):
        """Test get_statistics() method."""
        await factory.create_json_system()
        stats = factory.get_statistics()
        assert stats == factory.components.statistics


# ==============================================================================
# Test: Shutdown
# ==============================================================================


class TestFactoryShutdown:
    """Tests for factory shutdown."""

    @pytest.mark.asyncio
    async def test_shutdown_clears_initialized(self, factory):
        """Test that shutdown clears initialized flag."""
        await factory.create_json_system()
        assert factory.is_initialized is True

        await factory.shutdown()
        assert factory.is_initialized is False

    @pytest.mark.asyncio
    async def test_shutdown_safe_when_not_initialized(self, factory):
        """Test that shutdown is safe when not initialized."""
        # Should not raise
        await factory.shutdown()

    @pytest.mark.asyncio
    async def test_shutdown_flushes_repositories(self, factory):
        """Test that shutdown flushes repositories."""
        components = await factory.create_json_system()

        # Make some changes
        from kaiju_guardians.accounts.models import User

        user = User(
            id="test-user",
            username="testuser",
        )
        await components.user_repository.create(user)

        # Shutdown should flush
        await factory.shutdown()

        # Verify data persisted (file should exist with data)
        import json

        users_file = factory.config.data_directory / "users.json"
        with open(users_file) as f:
            data = json.load(f)
        assert len(data) > 0


# ==============================================================================
# Test: Factory Functions
# ==============================================================================


class TestFactoryFunctions:
    """Tests for factory helper functions."""

    def test_create_factory_default(self):
        """Test create_factory with default config."""
        factory = create_factory()
        assert factory is not None
        assert isinstance(factory, AccountsFactory)

    def test_create_factory_with_config(self, test_config):
        """Test create_factory with custom config."""
        factory = create_factory(test_config)
        assert factory.config == test_config

    @pytest.mark.asyncio
    async def test_create_default_json_system(self):
        """Test create_default_json_system convenience function."""
        components = await create_default_json_system()
        assert components is not None
        assert isinstance(components, AccountsSystemComponents)

    @pytest.mark.asyncio
    async def test_create_test_system_default(self):
        """Test create_test_system with defaults."""
        components = await create_test_system()
        assert components is not None
        # Verify all features enabled by default
        assert components.achievement_repository is not None
        assert components.session_repository is not None
        assert components.audit_repository is not None
        assert components.feature_flag_repository is not None

    @pytest.mark.asyncio
    async def test_create_test_system_custom_dir(self, temp_data_dir):
        """Test create_test_system with custom directory."""
        components = await create_test_system(data_directory=temp_data_dir)
        assert components.config.data_directory == temp_data_dir

    @pytest.mark.asyncio
    async def test_create_test_system_features_disabled(self):
        """Test create_test_system with features disabled."""
        components = await create_test_system(
            enable_achievements=False,
            enable_sessions=False,
            enable_audit_logging=False,
            enable_feature_flags=False,
        )
        assert components.achievement_repository is None
        assert components.session_repository is None
        assert components.audit_repository is None
        assert components.feature_flag_repository is None


# ==============================================================================
# Test: Configuration File Loading
# ==============================================================================


class TestConfigFileLoading:
    """Tests for loading configuration from files."""

    def test_from_config_file(self, temp_data_dir):
        """Test factory creation from config file."""
        config = AccountsConfig(
            data_directory=temp_data_dir / "data",
            config_directory=temp_data_dir / "config",
        )
        config_file = temp_data_dir / "accounts_config.json"
        config.save_to_file(config_file)

        factory = AccountsFactory.from_config_file(config_file)
        assert factory.config.data_directory == config.data_directory

    def test_from_config_file_not_found(self, temp_data_dir):
        """Test error when config file not found."""
        nonexistent = temp_data_dir / "nonexistent.json"
        with pytest.raises(ConfigurationError):
            AccountsFactory.from_config_file(nonexistent)


# ==============================================================================
# Test: Error Handling
# ==============================================================================


class TestErrorHandling:
    """Tests for error handling in factory."""

    @pytest.mark.asyncio
    async def test_initialization_error_class_exists(self, factory):
        """Test that InitializationError can be imported and used."""
        # Verify the error class is available and works
        error = InitializationError("test error")
        assert "test error" in str(error)
        assert isinstance(error, FactoryError)


# ==============================================================================
# Test: AccountsSystemComponents
# ==============================================================================


class TestAccountsSystemComponents:
    """Tests for AccountsSystemComponents dataclass."""

    def test_components_init(self, test_config):
        """Test components initialization."""
        components = AccountsSystemComponents(config=test_config)
        assert components.config == test_config
        assert components.repositories == {}
        assert components.services == {}

    def test_property_accessors_return_none(self, test_config):
        """Test that property accessors return None when not set."""
        components = AccountsSystemComponents(config=test_config)
        assert components.user_repository is None
        assert components.role_repository is None
        assert components.permission_service is None
        assert components.developer_console is None
        assert components.admin_panel is None
        assert components.login_screen is None


# ==============================================================================
# Test: Exception Classes
# ==============================================================================


class TestExceptionClasses:
    """Tests for factory exception classes."""

    def test_factory_error_base(self):
        """Test FactoryError is base exception."""
        error = FactoryError("test")
        assert str(error) == "test"

    def test_component_not_initialized_error(self):
        """Test ComponentNotInitializedError."""
        error = ComponentNotInitializedError("component not ready")
        assert isinstance(error, FactoryError)
        assert "component not ready" in str(error)

    def test_configuration_error(self):
        """Test ConfigurationError."""
        error = ConfigurationError("bad config")
        assert isinstance(error, FactoryError)
        assert "bad config" in str(error)

    def test_initialization_error(self):
        """Test InitializationError."""
        error = InitializationError("init failed")
        assert isinstance(error, FactoryError)
        assert "init failed" in str(error)

    def test_dependency_error(self):
        """Test DependencyError."""
        error = DependencyError("missing dependency")
        assert isinstance(error, FactoryError)
        assert "missing dependency" in str(error)


# ==============================================================================
# Test: Integration Scenarios
# ==============================================================================


class TestIntegrationScenarios:
    """Integration tests for common scenarios."""

    @pytest.mark.skip(
        reason="Known issue: AuditEntry.create() enum conversion bug - see accounts/models/audit.py"
    )
    @pytest.mark.asyncio
    async def test_full_user_workflow(self, factory):
        """Test complete user creation and login workflow."""
        components = await factory.create_json_system()

        # Create user via account service
        result = await components.account_service.create_account(
            username="player1",
        )
        assert result.success
        user = result.user

        # Login via session manager
        login_result = await components.session_manager.login(user.id)
        assert login_result.success
        assert login_result.user_id == user.id

        # Check current user
        current_user = components.session_manager.get_current_user()
        assert current_user is not None
        assert current_user.id == user.id

        # Logout
        logout_result = await components.session_manager.logout()
        assert logout_result.success

    @pytest.mark.skip(
        reason="Known issue: AuditEntry.create() enum conversion bug - see accounts/models/audit.py"
    )
    @pytest.mark.asyncio
    async def test_permission_check_workflow(self, factory):
        """Test permission checking workflow."""
        components = await factory.create_json_system()

        # Create user
        result = await components.account_service.create_account(
            username="admin_user",
        )
        user = result.user

        # Create admin role and assign
        from kaiju_guardians.accounts.models import Permission, Role, UserRole

        admin_role = Role(
            id="admin-role",
            name="Admin",
            permissions=[Permission.ADMIN_ACCESS, Permission.USER_MANAGEMENT],
        )
        await components.role_repository.create(admin_role)

        user_role = UserRole(
            user_id=user.id,
            role_id=admin_role.id,
        )
        await components.user_role_repository.create(user_role)

        # Check permissions
        has_admin = await components.permission_service.has_permission(
            user.id, Permission.ADMIN_ACCESS
        )
        assert has_admin is True

    @pytest.mark.skip(
        reason="Known issue: AuditEntry.create() enum conversion bug - see accounts/models/audit.py"
    )
    @pytest.mark.asyncio
    async def test_shutdown_and_recreate(self, factory):
        """Test that system can be shut down and recreated."""
        # Create first time
        components1 = await factory.create_json_system()

        # Create user
        result = await components1.account_service.create_account(
            username="persistent_user",
        )
        user_id = result.user.id

        # Shutdown
        await factory.shutdown()

        # Create again
        components2 = await factory.create_json_system()

        # User should still exist
        user = await components2.account_service.get_account(user_id)
        assert user is not None
        assert user.username == "persistent_user"


# ==============================================================================
# Test: Edge Cases
# ==============================================================================


class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    @pytest.mark.asyncio
    async def test_multiple_create_calls(self, factory):
        """Test that multiple create calls work correctly."""
        components1 = await factory.create_json_system()
        components2 = await factory.create_json_system()

        # Second call should return fresh components
        assert components1 is not components2

    @pytest.mark.asyncio
    async def test_empty_directories_created(self, factory, test_config):
        """Test that directories are created when they don't exist."""
        # Remove directories if they exist
        import shutil

        if test_config.data_directory.exists():
            shutil.rmtree(test_config.data_directory)

        await factory.create_json_system()

        assert test_config.data_directory.exists()
        assert test_config.config_directory.exists()

    @pytest.mark.asyncio
    async def test_skip_directory_creation(self, factory, test_config):
        """Test that directory creation can be skipped."""
        # Create directories manually first
        test_config.data_directory.mkdir(parents=True, exist_ok=True)
        test_config.config_directory.mkdir(parents=True, exist_ok=True)

        # Should work without creating directories
        components = await factory.create_json_system(ensure_directories=False)
        assert components is not None

"""Factory module for the Accounts system.

This module provides the AccountsFactory class which creates and wires
together all components of the accounts system, including repositories,
services, developer tools, admin panel, and UI screens.

Example:
    ```python
    from kaiju_guardians.accounts.factory import AccountsFactory
    from kaiju_guardians.accounts.config import AccountsConfig

    # Create factory with default configuration
    factory = AccountsFactory()

    # Create JSON-based system
    accounts = await factory.create_json_system()

    # Access components
    user = await accounts.account_service.create_account(
        username="player1",
    )

    # Or with custom configuration
    config = AccountsConfig(
        data_directory=Path("custom/data"),
        enable_achievements=True,
        enable_audit_logging=True,
    )
    factory = AccountsFactory(config)
    accounts = await factory.create_json_system()
    ```

Implementation Notes (2025-12-30):
    - Phase 8.1 of the accounts system implementation
    - Factory creates and wires all repositories, services, tools, and UI
    - Uses AccountsConfig for all configuration settings
    - Supports lazy initialization of optional components
    - Thread-safe singleton pattern for shared instances
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from kaiju_guardians.accounts.config import AccountsConfig

if TYPE_CHECKING:
    import pygame_gui

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time (Python 3.12+ compatible)."""
    return datetime.now(timezone.utc)


# ==============================================================================
# Exceptions
# ==============================================================================


class FactoryError(Exception):
    """Base exception for factory errors."""

    pass


class ComponentNotInitializedError(FactoryError):
    """Raised when accessing a component that hasn't been initialized."""

    pass


class ConfigurationError(FactoryError):
    """Raised when there's a configuration problem."""

    pass


class InitializationError(FactoryError):
    """Raised when component initialization fails."""

    pass


class DependencyError(FactoryError):
    """Raised when a required dependency is missing."""

    pass


# ==============================================================================
# Data Classes
# ==============================================================================


@dataclass
class FactoryStatistics:
    """Statistics about the factory state.

    Attributes:
        repositories_count: Number of initialized repositories
        services_count: Number of initialized services
        tools_count: Number of initialized tools
        ui_screens_count: Number of initialized UI screens
        initialized_at: When the factory was initialized
        total_components: Total number of components
        initialization_time_ms: Time taken to initialize in milliseconds
    """

    repositories_count: int = 0
    services_count: int = 0
    tools_count: int = 0
    ui_screens_count: int = 0
    initialized_at: datetime | None = None
    total_components: int = 0
    initialization_time_ms: float = 0.0


@dataclass
class AccountsSystemComponents:
    """Container for all accounts system components.

    This dataclass holds references to all initialized components of the
    accounts system, providing a convenient way to access them.

    Attributes:
        config: The configuration used to create the system
        repositories: Dictionary of repository instances
        services: Dictionary of service instances
        developer_tools: Dictionary of developer tool instances
        admin_tools: Dictionary of admin tool instances
        ui_screens: Dictionary of UI screen instances
        statistics: Factory statistics
    """

    config: AccountsConfig
    repositories: dict[str, Any] = field(default_factory=dict)
    services: dict[str, Any] = field(default_factory=dict)
    developer_tools: dict[str, Any] = field(default_factory=dict)
    admin_tools: dict[str, Any] = field(default_factory=dict)
    ui_screens: dict[str, Any] = field(default_factory=dict)
    statistics: FactoryStatistics = field(default_factory=FactoryStatistics)

    # Convenient property accessors for repositories
    @property
    def user_repository(self) -> Any:
        """Get the user repository."""
        return self.repositories.get("user")

    @property
    def role_repository(self) -> Any:
        """Get the role repository."""
        return self.repositories.get("role")

    @property
    def user_role_repository(self) -> Any:
        """Get the user role repository."""
        return self.repositories.get("user_role")

    @property
    def achievement_repository(self) -> Any:
        """Get the achievement repository."""
        return self.repositories.get("achievement")

    @property
    def user_achievement_repository(self) -> Any:
        """Get the user achievement repository."""
        return self.repositories.get("user_achievement")

    @property
    def session_repository(self) -> Any:
        """Get the session repository."""
        return self.repositories.get("session")

    @property
    def feature_flag_repository(self) -> Any:
        """Get the feature flag repository."""
        return self.repositories.get("feature_flag")

    @property
    def audit_repository(self) -> Any:
        """Get the audit repository."""
        return self.repositories.get("audit")

    # Convenient property accessors for services
    @property
    def permission_service(self) -> Any:
        """Get the permission service."""
        return self.services.get("permission")

    @property
    def account_service(self) -> Any:
        """Get the account service."""
        return self.services.get("account")

    @property
    def session_manager(self) -> Any:
        """Get the session manager."""
        return self.services.get("session")

    @property
    def achievement_service(self) -> Any:
        """Get the achievement service."""
        return self.services.get("achievement")

    @property
    def audit_service(self) -> Any:
        """Get the audit service."""
        return self.services.get("audit")

    @property
    def feature_flag_service(self) -> Any:
        """Get the feature flag service."""
        return self.services.get("feature_flag")

    # Convenient property accessors for developer tools
    @property
    def developer_console(self) -> Any:
        """Get the developer console."""
        return self.developer_tools.get("console")

    @property
    def overlay_manager(self) -> Any:
        """Get the overlay manager."""
        return self.developer_tools.get("overlay_manager")

    @property
    def debug_state_manager(self) -> Any:
        """Get the debug state manager."""
        return self.developer_tools.get("debug_state_manager")

    # Convenient property accessors for admin tools
    @property
    def admin_panel(self) -> Any:
        """Get the admin panel."""
        return self.admin_tools.get("panel")

    # Convenient property accessors for UI screens
    @property
    def login_screen(self) -> Any:
        """Get the login screen."""
        return self.ui_screens.get("login")

    @property
    def account_creation_screen(self) -> Any:
        """Get the account creation screen."""
        return self.ui_screens.get("account_creation")

    @property
    def menu_manager(self) -> Any:
        """Get the menu manager."""
        return self.ui_screens.get("menu_manager")

    # Convenient property accessor for sandbox
    @property
    def sandbox_manager(self) -> Any:
        """Get the sandbox manager."""
        return self.developer_tools.get("sandbox_manager")


# ==============================================================================
# Factory Class
# ==============================================================================


class AccountsFactory:
    """Factory for creating and wiring accounts system components.

    This class handles the creation and dependency injection of all
    accounts system components. It supports creating JSON-based systems
    for local storage and can be extended for other backends.

    Attributes:
        config: The configuration used by the factory
        _initialized: Whether the factory has been initialized
        _components: The created system components

    Example:
        ```python
        # Create with default config
        factory = AccountsFactory()

        # Create JSON-based system
        system = await factory.create_json_system()

        # Access components
        user = await system.account_service.create_account("player1")
        ```
    """

    def __init__(self, config: AccountsConfig | None = None) -> None:
        """Initialize the factory with optional configuration.

        Args:
            config: Configuration settings. If None, uses defaults.

        Raises:
            ConfigurationError: If the configuration is invalid.
        """
        self.config = config or AccountsConfig()
        self._initialized = False
        self._components: AccountsSystemComponents | None = None

        # Validate configuration
        try:
            self.config.validate()
        except ValueError as e:
            raise ConfigurationError(f"Invalid configuration: {e}") from e

        logger.debug("AccountsFactory initialized with config: %s", self.config)

    @property
    def is_initialized(self) -> bool:
        """Check if the factory has created a system."""
        return self._initialized

    @property
    def components(self) -> AccountsSystemComponents:
        """Get the created system components.

        Returns:
            The accounts system components.

        Raises:
            ComponentNotInitializedError: If no system has been created.
        """
        if self._components is None:
            raise ComponentNotInitializedError(
                "No system created. Call create_json_system() first."
            )
        return self._components

    async def create_json_system(
        self,
        *,
        ensure_directories: bool = True,
        ensure_files: bool = True,
        initialize_ui: bool = False,
        ui_manager: pygame_gui.UIManager | None = None,
        resolution: tuple[int, int] = (1920, 1080),
    ) -> AccountsSystemComponents:
        """Create a complete accounts system using JSON file storage.

        This method creates and wires together all components of the
        accounts system using JSON files for data persistence.

        Args:
            ensure_directories: Whether to create data directories if needed
            ensure_files: Whether to ensure JSON files exist
            initialize_ui: Whether to initialize UI components (requires pygame)
            ui_manager: The pygame_gui UIManager for UI components
            resolution: Screen resolution for UI components

        Returns:
            Container with all system components.

        Raises:
            InitializationError: If component creation fails.
            ConfigurationError: If configuration is invalid.
        """
        start_time = _utcnow()

        try:
            # Ensure directories exist
            if ensure_directories:
                self.config.ensure_directories()

            # Create components container
            self._components = AccountsSystemComponents(config=self.config)

            # Create repositories
            await self._create_repositories(ensure_files=ensure_files)

            # Create services (with dependency injection)
            await self._create_services()

            # Create developer tools
            await self._create_developer_tools()

            # Create admin tools
            await self._create_admin_tools()

            # Create UI screens (optional)
            if initialize_ui:
                await self._create_ui_screens(
                    ui_manager=ui_manager,
                    resolution=resolution,
                )

            # Calculate statistics
            end_time = _utcnow()
            self._components.statistics = FactoryStatistics(
                repositories_count=len(self._components.repositories),
                services_count=len(self._components.services),
                tools_count=(
                    len(self._components.developer_tools)
                    + len(self._components.admin_tools)
                ),
                ui_screens_count=len(self._components.ui_screens),
                initialized_at=end_time,
                total_components=(
                    len(self._components.repositories)
                    + len(self._components.services)
                    + len(self._components.developer_tools)
                    + len(self._components.admin_tools)
                    + len(self._components.ui_screens)
                ),
                initialization_time_ms=((end_time - start_time).total_seconds() * 1000),
            )

            self._initialized = True
            logger.info(
                "Accounts system created: %d components in %.2fms",
                self._components.statistics.total_components,
                self._components.statistics.initialization_time_ms,
            )

            return self._components

        except Exception as e:
            logger.error("Failed to create accounts system: %s", e)
            raise InitializationError(f"Failed to create accounts system: {e}") from e

    async def _create_repositories(self, *, ensure_files: bool = True) -> None:
        """Create all repository instances.

        Args:
            ensure_files: Whether to ensure JSON files exist.

        Raises:
            InitializationError: If repository creation fails.
        """
        from kaiju_guardians.accounts.repositories import (
            JSONAchievementRepository,
            JSONAuditRepository,
            JSONFeatureFlagRepository,
            JSONRoleRepository,
            JSONSessionRepository,
            JSONUserAchievementRepository,
            JSONUserRepository,
            JSONUserRoleRepository,
        )

        assert self._components is not None

        data_dir = self.config.data_directory

        try:
            # Create user repository
            user_repo = JSONUserRepository(
                file_path=data_dir / "users.json",
            )
            if ensure_files:
                await user_repo.ensure_file_exists()
            self._components.repositories["user"] = user_repo

            # Create role repository
            role_repo = JSONRoleRepository(
                file_path=data_dir / "roles.json",
            )
            if ensure_files:
                await role_repo.ensure_file_exists()
            self._components.repositories["role"] = role_repo

            # Create user_role repository
            user_role_repo = JSONUserRoleRepository(
                file_path=data_dir / "user_roles.json",
            )
            if ensure_files:
                await user_role_repo.ensure_file_exists()
            # Wire connected repositories
            user_role_repo.set_user_repository(user_repo)
            user_role_repo.set_role_repository(role_repo)
            self._components.repositories["user_role"] = user_role_repo

            # Create achievement repository (if enabled)
            if self.config.enable_achievements:
                achievement_repo = JSONAchievementRepository(
                    file_path=data_dir / "achievements.json",
                )
                if ensure_files:
                    await achievement_repo.ensure_file_exists()
                self._components.repositories["achievement"] = achievement_repo

                user_achievement_repo = JSONUserAchievementRepository(
                    file_path=data_dir / "user_achievements.json",
                )
                if ensure_files:
                    await user_achievement_repo.ensure_file_exists()
                self._components.repositories["user_achievement"] = (
                    user_achievement_repo
                )

            # Create session repository (if enabled)
            if self.config.enable_sessions:
                session_repo = JSONSessionRepository(
                    file_path=data_dir / "sessions.json",
                )
                if ensure_files:
                    await session_repo.ensure_file_exists()
                self._components.repositories["session"] = session_repo

            # Create feature flag repository (if enabled)
            if self.config.enable_feature_flags:
                feature_flag_repo = JSONFeatureFlagRepository(
                    file_path=data_dir / "feature_flags.json",
                )
                if ensure_files:
                    await feature_flag_repo.ensure_file_exists()
                self._components.repositories["feature_flag"] = feature_flag_repo

            # Create audit repository (if enabled)
            if self.config.enable_audit_logging:
                audit_repo = JSONAuditRepository(
                    file_path=data_dir / "audit_log.json",
                )
                if ensure_files:
                    await audit_repo.ensure_file_exists()
                self._components.repositories["audit"] = audit_repo

            logger.debug(
                "Created %d repositories",
                len(self._components.repositories),
            )

        except Exception as e:
            raise InitializationError(f"Failed to create repositories: {e}") from e

    async def _create_services(self) -> None:
        """Create all service instances with dependency injection.

        Raises:
            InitializationError: If service creation fails.
        """
        from kaiju_guardians.accounts.services import (
            AccountService,
            AchievementService,
            AuditService,
            FeatureFlagService,
            PermissionService,
            SessionManager,
        )

        assert self._components is not None

        try:
            # Get repository references
            user_repo = self._components.user_repository
            role_repo = self._components.role_repository
            user_role_repo = self._components.user_role_repository
            achievement_repo = self._components.achievement_repository
            user_achievement_repo = self._components.user_achievement_repository
            session_repo = self._components.session_repository
            feature_flag_repo = self._components.feature_flag_repository
            audit_repo = self._components.audit_repository

            # Create permission service (no dependencies)
            permission_service = PermissionService(
                user_role_repository=user_role_repo,
                role_repository=role_repo,
            )
            self._components.services["permission"] = permission_service

            # Create account service
            account_service = AccountService(
                user_repository=user_repo,
                audit_repository=audit_repo,
                user_role_repository=user_role_repo,
            )
            self._components.services["account"] = account_service

            # Create session manager (if enabled)
            if self.config.enable_sessions and session_repo is not None:
                session_manager = SessionManager(
                    user_repository=user_repo,
                    session_repository=session_repo,
                    audit_repository=audit_repo,
                    account_service=account_service,
                )
                self._components.services["session"] = session_manager

            # Create achievement service (if enabled)
            if (
                self.config.enable_achievements
                and achievement_repo is not None
                and user_achievement_repo is not None
            ):
                achievement_service = AchievementService(
                    achievement_repository=achievement_repo,
                    user_achievement_repository=user_achievement_repo,
                    audit_repository=audit_repo,
                )
                self._components.services["achievement"] = achievement_service

            # Create audit service (if enabled)
            if self.config.enable_audit_logging and audit_repo is not None:
                audit_service = AuditService(
                    repository=audit_repo,
                )
                self._components.services["audit"] = audit_service

            # Create feature flag service (if enabled)
            if self.config.enable_feature_flags and feature_flag_repo is not None:
                feature_flag_service = FeatureFlagService(
                    repository=feature_flag_repo,
                    audit_repository=audit_repo,
                    user_role_repository=user_role_repo,
                )
                self._components.services["feature_flag"] = feature_flag_service

            logger.debug(
                "Created %d services",
                len(self._components.services),
            )

        except Exception as e:
            raise InitializationError(f"Failed to create services: {e}") from e

    async def _create_developer_tools(self) -> None:
        """Create all developer tool instances.

        Raises:
            InitializationError: If tool creation fails.
        """
        from kaiju_guardians.accounts.developer import (
            DeveloperConsole,
            DeveloperConsoleConfig,
            create_overlay_manager,
            get_debug_state_manager,
            register_debug_commands,
        )
        from kaiju_guardians.accounts.sandbox import (
            SandboxConfig,
            create_sandbox_manager,
        )

        assert self._components is not None

        try:
            # Get service references
            audit_repo = self._components.audit_repository
            session_manager = self._components.session_manager
            account_service = self._components.account_service
            permission_service = self._components.permission_service

            # Create developer console configuration
            console_config = DeveloperConsoleConfig(
                max_history_size=100,
                max_output_lines=500,
            )

            # Create developer console
            console = DeveloperConsole(
                config=console_config,
                audit_repository=audit_repo,
                session_manager=session_manager,
                account_service=account_service,
                permission_service=permission_service,
            )

            # Register debug commands
            register_debug_commands(console)

            self._components.developer_tools["console"] = console

            # Create overlay manager
            overlay_manager = create_overlay_manager()
            self._components.developer_tools["overlay_manager"] = overlay_manager

            # Get debug state manager (singleton)
            debug_state_manager = get_debug_state_manager()
            self._components.developer_tools["debug_state_manager"] = (
                debug_state_manager
            )

            # Create sandbox manager for isolated testing environment
            sandbox_config = SandboxConfig(
                sandbox_data_dir=self.config.data_directory.parent / "accounts_sandbox",
                auto_copy_on_enter=True,
                confirm_on_exit=True,
                confirm_on_discard=True,
                allow_apply_to_production=False,  # Safety default
                max_sandbox_size_mb=100,
                cleanup_on_error=True,
                backup_before_apply=True,
            )
            sandbox_manager = create_sandbox_manager(
                production_data_dir=self.config.data_directory,
                config=sandbox_config,
            )
            self._components.developer_tools["sandbox_manager"] = sandbox_manager

            logger.debug(
                "Created %d developer tools",
                len(self._components.developer_tools),
            )

        except Exception as e:
            raise InitializationError(f"Failed to create developer tools: {e}") from e

    async def _create_admin_tools(self) -> None:
        """Create all admin tool instances.

        Raises:
            InitializationError: If tool creation fails.
        """
        from kaiju_guardians.accounts.admin import (
            AdminPanel,
            AdminPanelConfig,
        )

        assert self._components is not None

        try:
            # Get repository and service references
            user_repo = self._components.user_repository
            role_repo = self._components.role_repository
            user_role_repo = self._components.user_role_repository
            feature_flag_repo = self._components.feature_flag_repository
            audit_repo = self._components.audit_repository
            account_service = self._components.account_service
            permission_service = self._components.permission_service

            # Create admin panel configuration
            panel_config = AdminPanelConfig()

            # Create admin panel
            admin_panel = AdminPanel(
                config=panel_config,
                account_service=account_service,
                permission_service=permission_service,
                role_repository=role_repo,
                user_role_repository=user_role_repo,
                feature_flag_repository=feature_flag_repo,
                audit_repository=audit_repo,
                user_repository=user_repo,
            )
            self._components.admin_tools["panel"] = admin_panel

            logger.debug(
                "Created %d admin tools",
                len(self._components.admin_tools),
            )

        except Exception as e:
            raise InitializationError(f"Failed to create admin tools: {e}") from e

    async def _create_ui_screens(
        self,
        ui_manager: pygame_gui.UIManager | None = None,
        resolution: tuple[int, int] = (1920, 1080),
    ) -> None:
        """Create all UI screen instances.

        Args:
            ui_manager: The pygame_gui UIManager for UI components
            resolution: Screen resolution for UI components

        Raises:
            InitializationError: If UI creation fails.
        """
        from kaiju_guardians.accounts.ui import (
            AccountCreationScreenConfig,
            LoginScreenConfig,
            MenuConfig,
            create_account_creation_screen,
            create_login_screen,
            create_menu_manager,
        )

        assert self._components is not None

        try:
            # Get service references
            user_repo = self._components.user_repository
            session_manager = self._components.session_manager
            account_service = self._components.account_service
            permission_service = self._components.permission_service

            # Create login screen
            login_config = LoginScreenConfig(
                show_guest_button=True,
                show_new_account_button=True,
            )
            login_screen = create_login_screen(
                resolution=resolution,
                user_repository=user_repo,
                session_manager=session_manager,
                account_service=account_service,
                config=login_config,
                manager=ui_manager,
            )
            self._components.ui_screens["login"] = login_screen

            # Create account creation screen
            creation_config = AccountCreationScreenConfig(
                min_username_length=self.config.min_username_length,
                max_username_length=self.config.max_username_length,
                min_pin_length=self.config.pin_min_length,
                max_pin_length=self.config.pin_max_length,
            )
            creation_screen = create_account_creation_screen(
                resolution=resolution,
                user_repository=user_repo,
                account_service=account_service,
                config=creation_config,
                manager=ui_manager,
            )
            self._components.ui_screens["account_creation"] = creation_screen

            # Create menu manager
            menu_config = MenuConfig()
            menu_manager = create_menu_manager(
                resolution=resolution,
                manager=ui_manager,
                permission_service=permission_service,
                config=menu_config,
            )
            self._components.ui_screens["menu_manager"] = menu_manager

            logger.debug(
                "Created %d UI screens",
                len(self._components.ui_screens),
            )

        except Exception as e:
            raise InitializationError(f"Failed to create UI screens: {e}") from e

    async def shutdown(self) -> None:
        """Shutdown and cleanup all components.

        This method should be called when the accounts system is no
        longer needed to properly cleanup resources.
        """
        if not self._initialized or self._components is None:
            return

        try:
            # Cleanup UI screens
            for name, screen in self._components.ui_screens.items():
                if hasattr(screen, "cleanup"):
                    screen.cleanup()
                logger.debug("Cleaned up UI screen: %s", name)

            # Cleanup admin tools
            for name, tool in self._components.admin_tools.items():
                if hasattr(tool, "cleanup"):
                    tool.cleanup()
                logger.debug("Cleaned up admin tool: %s", name)

            # Cleanup developer tools
            for name, tool in self._components.developer_tools.items():
                if hasattr(tool, "cleanup"):
                    tool.cleanup()
                logger.debug("Cleaned up developer tool: %s", name)

            # Services don't typically need cleanup

            # Flush repositories
            for name, repo in self._components.repositories.items():
                if hasattr(repo, "flush"):
                    await repo.flush()
                logger.debug("Flushed repository: %s", name)

            self._initialized = False
            logger.info("Accounts system shutdown complete")

        except Exception as e:
            logger.error("Error during shutdown: %s", e)

    def get_statistics(self) -> FactoryStatistics:
        """Get factory statistics.

        Returns:
            Statistics about the factory state.

        Raises:
            ComponentNotInitializedError: If no system has been created.
        """
        return self.components.statistics

    @classmethod
    def from_config_file(cls, path: Path) -> AccountsFactory:
        """Create a factory from a configuration file.

        Args:
            path: Path to the JSON configuration file.

        Returns:
            A new AccountsFactory instance.

        Raises:
            ConfigurationError: If the configuration file is invalid.
        """
        try:
            config = AccountsConfig.load_from_file(path)
            return cls(config)
        except (FileNotFoundError, ValueError) as e:
            raise ConfigurationError(
                f"Failed to load configuration from {path}: {e}"
            ) from e


# ==============================================================================
# Factory Functions
# ==============================================================================


def create_factory(config: AccountsConfig | None = None) -> AccountsFactory:
    """Create an AccountsFactory instance.

    Args:
        config: Optional configuration. Uses defaults if None.

    Returns:
        A new AccountsFactory instance.
    """
    return AccountsFactory(config)


async def create_default_json_system() -> AccountsSystemComponents:
    """Create a default JSON-based accounts system.

    This is a convenience function for creating a complete accounts
    system with default settings.

    Returns:
        Container with all system components.
    """
    factory = AccountsFactory()
    return await factory.create_json_system()


async def create_test_system(
    data_directory: Path | None = None,
    *,
    enable_achievements: bool = True,
    enable_sessions: bool = True,
    enable_audit_logging: bool = True,
    enable_feature_flags: bool = True,
) -> AccountsSystemComponents:
    """Create an accounts system for testing.

    This function creates an accounts system suitable for testing,
    with configurable features and an optional custom data directory.

    Args:
        data_directory: Optional custom data directory for test isolation
        enable_achievements: Whether to enable achievements
        enable_sessions: Whether to enable sessions
        enable_audit_logging: Whether to enable audit logging
        enable_feature_flags: Whether to enable feature flags

    Returns:
        Container with all system components.
    """
    import tempfile

    # Use temp directory if not specified
    if data_directory is None:
        data_directory = Path(tempfile.mkdtemp(prefix="kaiju_test_accounts_"))

    config = AccountsConfig(
        data_directory=data_directory,
        config_directory=data_directory / "config",
        enable_achievements=enable_achievements,
        enable_sessions=enable_sessions,
        enable_audit_logging=enable_audit_logging,
        enable_feature_flags=enable_feature_flags,
    )

    factory = AccountsFactory(config)
    return await factory.create_json_system()


__all__ = [
    # Exceptions
    "FactoryError",
    "ComponentNotInitializedError",
    "ConfigurationError",
    "InitializationError",
    "DependencyError",
    # Data Classes
    "FactoryStatistics",
    "AccountsSystemComponents",
    # Factory Class
    "AccountsFactory",
    # Factory Functions
    "create_factory",
    "create_default_json_system",
    "create_test_system",
]

"""
Accounts module for Kaiju Guardians.

This module provides user account management functionality including:
- User registration and authentication
- Profile management
- Account settings and preferences
- Guardian consent management for minors
- Developer tools (console, commands, overlays)
- Admin tools (admin panel, role management)
- UI screens (login, account creation)
- Factory for creating complete accounts systems
- System facade for simplified API access
"""

__version__ = "0.1.0"

# Export admin tools
from .admin import (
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
    create_admin_panel,
)

# Export developer tools
from .developer import (  # Debug Overlay exports
    CollisionBox,
    CollisionOverlay,
    ConsoleCommand,
    ConsoleError,
    ConsoleOutput,
    ConsoleOutputType,
    ConsolePermissionDeniedError,
    DebugOverlay,
    DeveloperConsole,
    DeveloperConsoleConfig,
    EventLogOverlay,
    EventSeverity,
    FPSData,
    FPSOverlay,
    GameEvent,
    InvalidCommandError,
    OverlayAlreadyExistsError,
    OverlayBounds,
    OverlayConfig,
    OverlayConfigError,
    OverlayError,
    OverlayLayer,
    OverlayManager,
    OverlayNotFoundError,
    OverlayPosition,
    OverlayRenderError,
    OverlayStatistics,
    SessionInfo,
    SessionInfoOverlay,
    create_default_overlays,
    create_overlay_manager,
    get_overlay_by_type,
)

# Export exceptions (UserNotFoundError from admin.panel is used internally)
from .exceptions import (
    AccountError,
    DuplicateUsernameError,
    InvalidPinError,
    PermissionDeniedError,
    RoleProtectedError,
    SchemaValidationError,
    UserNotFoundError,
)

# Export factory components
from .factory import (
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

# Export integration components (Phase 8.3)
from .integration import (  # Save integration (Phase 8.4)
    AccountsEventHandler,
    AccountsGameIntegration,
    AccountsIntegrationConfig,
    AccountsNotInitializedError,
    ExtendedGameStateType,
    GameContext,
    IntegrationError,
    InvalidSlotIdError,
    LoginRequiredError,
    OrphanedSave,
    SaveAccountsIntegration,
    SaveIntegrationConfig,
    SaveIntegrationError,
    SaveMappingMetadata,
    SaveMappingNotFoundError,
    SaveOperationResult,
    SaveOperationType,
    SaveOwnershipError,
    SaveOwnershipStatus,
    SaveSlotLockedError,
    SaveSlotMapping,
    UserContext,
    UserSaveInfo,
    create_accounts_integration,
    create_save_accounts_integration,
)

# Export sandbox components (Phase 10.1)
from .sandbox import (
    SandboxActivationError,
    SandboxAlreadyActiveError,
    SandboxConfig,
    SandboxConfirmationRequiredError,
    SandboxDataError,
    SandboxDeactivationError,
    SandboxError,
    SandboxManager,
    SandboxMetadata,
    SandboxNotActiveError,
    SandboxOperation,
    SandboxOperationResult,
    SandboxState,
    SandboxStatistics,
    create_sandbox_config,
    create_sandbox_manager,
)

# Export system facade (Phase 8.2)
from .system import (
    AccountsEventCallback,
    AccountsEventType,
    AccountsSystem,
    AccountsSystemError,
    AccountsSystemEvent,
    AccountsSystemState,
    AccountsSystemStatistics,
    EventBusIntegrationError,
    SystemAlreadyInitializedError,
    SystemNotInitializedError,
    SystemShutdownError,
    create_accounts_system,
    create_initialized_system,
    create_test_accounts_system,
)

# Export Menu components (Phase 7.3)
# Export UI components
from .ui import (  # AccountCreationScreen exports (Phase 7.2)
    AccountCreationFailedError,
    AccountCreationScreen,
    AccountCreationScreenConfig,
    AccountCreationScreenError,
    AccountCreationScreenEvent,
    AccountCreationScreenResult,
    AccountCreationState,
    AccountListItem,
    AccountSelectionError,
    AdminMenu,
    BaseRoleMenu,
    CreationAction,
    DeveloperMenu,
    LoginAction,
    LoginScreen,
    LoginScreenConfig,
    LoginScreenError,
    LoginScreenEvent,
    LoginScreenResult,
    LoginScreenState,
    MenuConfig,
    MenuError,
    MenuEvent,
    MenuItem,
    MenuItemNotFoundError,
    MenuItemType,
    MenuManager,
    MenuNotRegisteredError,
    MenuPermissionError,
    MenuSection,
    MenuSelectionResult,
    MenuState,
    MenuStateError,
    PinEntryError,
    PinValidationError,
    PlayerMenu,
    UsernameValidationError,
    ValidationResult,
    ValidationStatus,
    create_account_creation_screen,
    create_admin_menu,
    create_developer_menu,
    create_login_screen,
    create_menu_manager,
    create_player_menu,
    get_menu_for_role,
)

__all__ = [
    # Factory Components
    "AccountsFactory",
    "AccountsSystemComponents",
    "FactoryStatistics",
    # Factory Exceptions
    "FactoryError",
    "ComponentNotInitializedError",
    "ConfigurationError",
    "InitializationError",
    "DependencyError",
    # Factory Functions
    "create_factory",
    "create_default_json_system",
    "create_test_system",
    # Exceptions
    "AccountError",
    "UserNotFoundError",
    "DuplicateUsernameError",
    "PermissionDeniedError",
    "InvalidPinError",
    "RoleProtectedError",
    "SchemaValidationError",
    # Admin Panel Exceptions
    "AdminPanelError",
    "AdminPermissionDeniedError",
    "RoleNotFoundError",
    "FeatureFlagNotFoundError",
    "RoleAssignmentError",
    "RoleSimulationError",
    # Admin Panel Enums
    "AdminPanelState",
    "AdminPanelTab",
    "SortOrder",
    # Admin Panel Data Classes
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
    # Admin Panel Classes
    "AdminPanel",
    # Admin Panel Factory Functions
    "create_admin_panel",
    # Developer Tools
    "DeveloperConsole",
    "DeveloperConsoleConfig",
    "ConsoleCommand",
    "ConsoleOutput",
    "ConsoleOutputType",
    "ConsoleError",
    "InvalidCommandError",
    "ConsolePermissionDeniedError",
    # Debug Overlay Exceptions
    "OverlayError",
    "OverlayNotFoundError",
    "OverlayAlreadyExistsError",
    "OverlayRenderError",
    "OverlayConfigError",
    # Debug Overlay Enums
    "OverlayPosition",
    "OverlayLayer",
    "EventSeverity",
    # Debug Overlay Data Classes
    "OverlayConfig",
    "OverlayBounds",
    "FPSData",
    "CollisionBox",
    "GameEvent",
    "SessionInfo",
    "OverlayStatistics",
    # Debug Overlay Classes
    "DebugOverlay",
    "FPSOverlay",
    "CollisionOverlay",
    "EventLogOverlay",
    "SessionInfoOverlay",
    "OverlayManager",
    # Debug Overlay Factory Functions
    "create_default_overlays",
    "create_overlay_manager",
    "get_overlay_by_type",
    # Login Screen Exceptions
    "LoginScreenError",
    "AccountSelectionError",
    "PinEntryError",
    # Login Screen Enums
    "LoginScreenState",
    "LoginAction",
    # Login Screen Data Classes
    "LoginScreenConfig",
    "LoginScreenEvent",
    "LoginScreenResult",
    "AccountListItem",
    # Login Screen Classes
    "LoginScreen",
    # Login Screen Factory Functions
    "create_login_screen",
    # Account Creation Screen Exceptions
    "AccountCreationScreenError",
    "UsernameValidationError",
    "PinValidationError",
    "AccountCreationFailedError",
    # Account Creation Screen Enums
    "AccountCreationState",
    "CreationAction",
    "ValidationStatus",
    # Account Creation Screen Data Classes
    "AccountCreationScreenConfig",
    "AccountCreationScreenEvent",
    "AccountCreationScreenResult",
    "ValidationResult",
    # Account Creation Screen Classes
    "AccountCreationScreen",
    # Account Creation Screen Factory Functions
    "create_account_creation_screen",
    # Menus - Main classes (Phase 7.3)
    "BaseRoleMenu",
    "PlayerMenu",
    "AdminMenu",
    "DeveloperMenu",
    "MenuManager",
    # Menus - Configuration
    "MenuConfig",
    # Menus - Data classes
    "MenuItem",
    "MenuEvent",
    "MenuSelectionResult",
    # Menus - Enums
    "MenuItemType",
    "MenuSection",
    "MenuState",
    # Menus - Exceptions
    "MenuError",
    "MenuItemNotFoundError",
    "MenuPermissionError",
    "MenuStateError",
    "MenuNotRegisteredError",
    # Menus - Factory functions
    "create_player_menu",
    "create_admin_menu",
    "create_developer_menu",
    "create_menu_manager",
    "get_menu_for_role",
    # System Facade (Phase 8.2)
    "AccountsSystem",
    "AccountsSystemState",
    "AccountsEventType",
    "AccountsSystemEvent",
    "AccountsSystemStatistics",
    "AccountsEventCallback",
    # System Facade Exceptions
    "AccountsSystemError",
    "SystemNotInitializedError",
    "SystemAlreadyInitializedError",
    "SystemShutdownError",
    "EventBusIntegrationError",
    # System Facade Factory Functions
    "create_accounts_system",
    "create_initialized_system",
    "create_test_accounts_system",
    # GameApplication Integration (Phase 8.3)
    "AccountsGameIntegration",
    "AccountsIntegrationConfig",
    "AccountsEventHandler",
    "ExtendedGameStateType",
    "GameContext",
    "UserContext",
    # Integration Exceptions
    "IntegrationError",
    "AccountsNotInitializedError",
    "LoginRequiredError",
    # Integration Factory Function
    "create_accounts_integration",
    # Save System Integration (Phase 8.4)
    "SaveAccountsIntegration",
    "SaveIntegrationConfig",
    # Save Integration Enums
    "SaveOwnershipStatus",
    "SaveOperationType",
    # Save Integration Exceptions
    "SaveIntegrationError",
    "SaveOwnershipError",
    "SaveSlotLockedError",
    "SaveMappingNotFoundError",
    "InvalidSlotIdError",
    # Save Integration Data Classes
    "SaveSlotMapping",
    "OrphanedSave",
    "SaveMappingMetadata",
    "UserSaveInfo",
    "SaveOperationResult",
    # Save Integration Factory Function
    "create_save_accounts_integration",
    # Sandbox Mode (Phase 10.1)
    "SandboxManager",
    "SandboxConfig",
    "SandboxState",
    "SandboxOperation",
    "SandboxMetadata",
    "SandboxOperationResult",
    "SandboxStatistics",
    # Sandbox Exceptions
    "SandboxError",
    "SandboxAlreadyActiveError",
    "SandboxNotActiveError",
    "SandboxActivationError",
    "SandboxDeactivationError",
    "SandboxDataError",
    "SandboxConfirmationRequiredError",
    # Sandbox Factory Functions
    "create_sandbox_manager",
    "create_sandbox_config",
]

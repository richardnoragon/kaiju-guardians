"""UI components for the accounts system.

This module provides user interface components for account management,
including login screens, account creation dialogs, role-based menus,
and settings panels.

Components:
    LoginScreen: Main login and account selection screen.
    LoginScreenConfig: Configuration for the login screen.
    LoginScreenEvent: Event data class for login screen activity.
    LoginScreenResult: Result of login screen interactions.
    LoginScreenState: State enumeration for the login screen.
    LoginAction: Action enumeration for login screen interactions.
    AccountListItem: Data class for account list display.

    AccountCreationScreen: Account creation screen for new user registration.
    AccountCreationScreenConfig: Configuration for the account creation screen.
    AccountCreationScreenEvent: Event data class for creation screen activity.
    AccountCreationScreenResult: Result of account creation screen interactions.
    AccountCreationState: State enumeration for the account creation screen.
    CreationAction: Action enumeration for creation screen interactions.
    ValidationResult: Data class for field validation results.
    ValidationStatus: Status enumeration for field validation.

    BaseRoleMenu: Abstract base class for role-based menus.
    PlayerMenu: Standard player menu implementation.
    AdminMenu: Administrator menu with admin-specific items.
    DeveloperMenu: Developer menu with debug/dev tools.
    MenuManager: Central manager for role-based menu selection.
    MenuItem: Data class for menu item configuration.
    MenuConfig: Configuration for menu appearance and behavior.
    MenuEvent: Event data class for menu activity.
    MenuSelectionResult: Result of menu item selection.
    MenuItemType: Enum for menu item types (button, separator, etc.).
    MenuSection: Enum for menu sections (main, admin, developer, etc.).
    MenuState: Enum for menu states (hidden, idle, animating, etc.).

Factory Functions:
    create_login_screen: Create a configured LoginScreen instance.
    create_account_creation_screen: Create a configured AccountCreationScreen instance.
    create_player_menu: Create a configured PlayerMenu instance.
    create_admin_menu: Create a configured AdminMenu instance.
    create_developer_menu: Create a configured DeveloperMenu instance.
    create_menu_manager: Create a configured MenuManager instance.
    get_menu_for_role: Get the appropriate menu class for a role.

Example:
    ```python
    from kaiju_guardians.accounts.ui import LoginScreen, LoginScreenConfig

    config = LoginScreenConfig(
        show_guest_button=True,
        show_new_account_button=True,
    )

    screen = LoginScreen(
        resolution=(1920, 1080),
        user_repository=user_repo,
        session_manager=session_mgr,
        account_service=account_svc,
        config=config,
        on_login_success=handle_login,
        on_create_account=show_create_account,
        on_back=return_to_main_menu,
    )

    # In game loop
    screen.show()
    while running:
        for event in pygame.event.get():
            screen.handle_event(event)
        screen.update(delta_time)
        screen.render(surface)
    ```

    ```python
    from kaiju_guardians.accounts.ui import (
        AccountCreationScreen,
        AccountCreationScreenConfig,
    )

    config = AccountCreationScreenConfig(
        require_pin=False,
        validate_on_type=True,
    )

    screen = AccountCreationScreen(
        resolution=(1920, 1080),
        user_repository=user_repo,
        account_service=account_svc,
        config=config,
        on_account_created=handle_account_created,
        on_cancel=return_to_login,
    )
    ```

    ```python
    from kaiju_guardians.accounts.ui import (
        MenuManager,
        create_menu_manager,
        get_menu_for_role,
    )

    # Create a menu manager
    menu_manager = create_menu_manager(
        resolution=(1920, 1080),
        manager=ui_manager,
        permission_service=permission_service,
    )

    # Get menu for authenticated user
    menu = await menu_manager.get_menu_for_user(user_id="user123")

    # Or get menu by role directly
    menu = get_menu_for_role(
        role_id="player",
        resolution=(1920, 1080),
        permissions=user_permissions,
    )

    # Show menu
    menu_manager.show_menu("player", user_id="user123")
    ```

Implementation Notes (2025-12-30):
    - Phase 7.1 of the accounts system implementation
    - Phase 7.2 adds AccountCreationScreen for new user registration
    - Phase 7.3 adds role-based menus (BaseRoleMenu, PlayerMenu, AdminMenu, DeveloperMenu)
    - Uses pygame_gui for all UI components
    - Follows project UI patterns from MainMenuV2
"""

from kaiju_guardians.accounts.ui.account_creation import (
    AccountCreationFailedError,
    AccountCreationScreen,
    AccountCreationScreenConfig,
    AccountCreationScreenError,
    AccountCreationScreenEvent,
    AccountCreationScreenResult,
    AccountCreationState,
    CreationAction,
    PinValidationError,
    UsernameValidationError,
    ValidationResult,
    ValidationStatus,
    create_account_creation_screen,
)
from kaiju_guardians.accounts.ui.login_screen import (
    AccountListItem,
    AccountSelectionError,
    LoginAction,
    LoginScreen,
    LoginScreenConfig,
    LoginScreenError,
    LoginScreenEvent,
    LoginScreenResult,
    LoginScreenState,
    PinEntryError,
    create_login_screen,
)
from kaiju_guardians.accounts.ui.menus import (
    AdminMenu,
    BaseRoleMenu,
    DeveloperMenu,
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
    PlayerMenu,
    create_admin_menu,
    create_developer_menu,
    create_menu_manager,
    create_player_menu,
    get_menu_for_role,
)

__all__ = [
    # LoginScreen - Main class
    "LoginScreen",
    # LoginScreen - Configuration
    "LoginScreenConfig",
    # LoginScreen - Data classes
    "LoginScreenEvent",
    "LoginScreenResult",
    "AccountListItem",
    # LoginScreen - Enums
    "LoginScreenState",
    "LoginAction",
    # LoginScreen - Exceptions
    "LoginScreenError",
    "AccountSelectionError",
    "PinEntryError",
    # LoginScreen - Factory functions
    "create_login_screen",
    # AccountCreationScreen - Main class
    "AccountCreationScreen",
    # AccountCreationScreen - Configuration
    "AccountCreationScreenConfig",
    # AccountCreationScreen - Data classes
    "AccountCreationScreenEvent",
    "AccountCreationScreenResult",
    "ValidationResult",
    # AccountCreationScreen - Enums
    "AccountCreationState",
    "CreationAction",
    "ValidationStatus",
    # AccountCreationScreen - Exceptions
    "AccountCreationScreenError",
    "UsernameValidationError",
    "PinValidationError",
    "AccountCreationFailedError",
    # AccountCreationScreen - Factory functions
    "create_account_creation_screen",
    # Menus - Main classes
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
]

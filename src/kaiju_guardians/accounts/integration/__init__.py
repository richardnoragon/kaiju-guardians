"""Accounts system integration module.

This module provides integration components for connecting the accounts
system to the game application, including:
- GameApplication integration mixin
- Game state extensions for login flow
- Event handlers for account events
- Developer console key binding
- Save system integration with ownership tracking
"""

from .game_application_integration import (  # Main integration class; Extended game state type; Configuration; Event handlers; Exceptions; Context; Factory function
    AccountsEventHandler,
    AccountsGameIntegration,
    AccountsIntegrationConfig,
    AccountsNotInitializedError,
    ExtendedGameStateType,
    GameContext,
    IntegrationError,
    LoginRequiredError,
    UserContext,
    create_accounts_integration,
)
from .save_accounts_integration import (  # Save integration class; Enums; Exceptions; Data classes; Factory function
    InvalidSlotIdError,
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
    UserSaveInfo,
    create_save_accounts_integration,
)

__all__ = [
    # Main integration class
    "AccountsGameIntegration",
    # Extended game state type
    "ExtendedGameStateType",
    # Configuration
    "AccountsIntegrationConfig",
    # Event handlers
    "AccountsEventHandler",
    # Exceptions
    "IntegrationError",
    "AccountsNotInitializedError",
    "LoginRequiredError",
    # Context
    "GameContext",
    "UserContext",
    # Factory function
    "create_accounts_integration",
    # Save integration class (Phase 8.4)
    "SaveAccountsIntegration",
    # Save integration configuration
    "SaveIntegrationConfig",
    # Save integration enums
    "SaveOwnershipStatus",
    "SaveOperationType",
    # Save integration exceptions
    "SaveIntegrationError",
    "SaveOwnershipError",
    "SaveSlotLockedError",
    "SaveMappingNotFoundError",
    "InvalidSlotIdError",
    # Save integration data classes
    "SaveSlotMapping",
    "OrphanedSave",
    "SaveMappingMetadata",
    "UserSaveInfo",
    "SaveOperationResult",
    # Save integration factory function
    "create_save_accounts_integration",
]

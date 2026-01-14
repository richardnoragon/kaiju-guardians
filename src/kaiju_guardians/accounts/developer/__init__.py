"""Developer tools module for the Accounts system.

This package provides developer-specific functionality including:
- Developer console for command execution
- Debug commands for testing and development
- Debug overlays for visual debugging
"""

from .commands import (  # Exceptions; Data Classes; Commands; Registry Functions
    CommandExecutionStats,
    DebugCommandError,
    DebugFlagCommand,
    DebugState,
    DebugStateManager,
    DumpDbCommand,
    ForceRoleCommand,
    GodModeCommand,
    GrantCommand,
    InvalidArgumentError,
    ListUsersCommand,
    ResetUserCommand,
    RevokeCommand,
    RoleNotFoundCommandError,
    SetLevelCommand,
    SkipLevelsCommand,
    SpawnCommand,
    TeleportCommand,
    TimeScaleCommand,
    UnlockAllCommand,
    UserInfoCommand,
    UserNotFoundCommandError,
    get_all_debug_commands,
    get_debug_state_manager,
    register_debug_commands,
)
from .console import (
    ConsoleCommand,
    ConsoleError,
    ConsoleOutput,
    ConsoleOutputType,
    DeveloperConsole,
    DeveloperConsoleConfig,
    InvalidCommandError,
)
from .console import PermissionDeniedError as ConsolePermissionDeniedError
from .overlays import (  # Exceptions; Enums; Data Classes; Overlay Classes; Factory Functions
    CollisionBox,
    CollisionOverlay,
    DebugOverlay,
    EventLogOverlay,
    EventSeverity,
    FPSData,
    FPSOverlay,
    GameEvent,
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

__all__ = [
    # Developer Console
    "DeveloperConsole",
    "DeveloperConsoleConfig",
    "ConsoleCommand",
    "ConsoleOutput",
    "ConsoleOutputType",
    # Console Exceptions
    "ConsoleError",
    "InvalidCommandError",
    "ConsolePermissionDeniedError",
    # Debug Command Exceptions
    "DebugCommandError",
    "UserNotFoundCommandError",
    "RoleNotFoundCommandError",
    "InvalidArgumentError",
    # Debug State Management
    "DebugState",
    "DebugStateManager",
    "CommandExecutionStats",
    "get_debug_state_manager",
    # Debug Commands
    "SetLevelCommand",
    "UnlockAllCommand",
    "ForceRoleCommand",
    "DumpDbCommand",
    "GodModeCommand",
    "SkipLevelsCommand",
    "ListUsersCommand",
    "UserInfoCommand",
    "ResetUserCommand",
    "TeleportCommand",
    "SpawnCommand",
    "DebugFlagCommand",
    "GrantCommand",
    "RevokeCommand",
    "TimeScaleCommand",
    # Registry Functions
    "get_all_debug_commands",
    "register_debug_commands",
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
]

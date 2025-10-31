"""
Multiplayer/Co-op System for Kaiju Guardians.

This package provides comprehensive multiplayer functionality including:
- Network communication (UDP-based with reliability)
- State synchronization (full and delta modes)
- Session management (create, join, leave)
- Lobby system (chat, character selection, ready status)
- Connection management and error handling

Example usage:
    ```python
    from kaiju_guardians.multiplayer import (
        MultiplayerManager,
        MultiplayerConfig
    )

    # Initialize multiplayer
    mp_manager = MultiplayerManager()
    config = MultiplayerConfig.default()
    await mp_manager.initialize("PlayerName", config.to_dict())

    # Create session
    session = await mp_manager.create_and_host_session(
        "My Game",
        max_players=4
    )

    # Or join existing session
    await mp_manager.join_existing_session(session_id)

    # In game loop
    await mp_manager.update(delta_time)

    # Shutdown
    await mp_manager.shutdown()
    ```
"""

# Configuration
from .config import (
    LobbyConfig,
    MultiplayerConfig,
    NetworkConfig,
    SessionConfig,
    SyncConfig,
)

# Core interfaces
from .interfaces import (  # Exceptions; Enums; Data classes; Interfaces
    ConnectionError,
    ConnectionInfo,
    ILobbyManager,
    IMultiplayerManager,
    INetworkTransport,
    ISessionManager,
    IStateSynchronizer,
    MessageType,
    NetworkError,
    NetworkMessage,
    NetworkRole,
    PlayerInfo,
    SessionError,
    SessionInfo,
    SessionState,
    SyncError,
    SyncMode,
)
from .multiplayer_manager import MultiplayerManager

# Implementations
from .network_transport import NetworkTransport
from .session_manager import LobbyManager, SessionManager
from .state_synchronizer import StateSynchronizer

__all__ = [
    # Exceptions
    "NetworkError",
    "ConnectionError",
    "SyncError",
    "SessionError",
    # Enums
    "NetworkRole",
    "SessionState",
    "MessageType",
    "SyncMode",
    # Data classes
    "NetworkMessage",
    "PlayerInfo",
    "SessionInfo",
    "ConnectionInfo",
    # Interfaces
    "INetworkTransport",
    "IStateSynchronizer",
    "ISessionManager",
    "ILobbyManager",
    "IMultiplayerManager",
    # Configuration
    "NetworkConfig",
    "SyncConfig",
    "SessionConfig",
    "LobbyConfig",
    "MultiplayerConfig",
    # Implementations
    "NetworkTransport",
    "StateSynchronizer",
    "SessionManager",
    "LobbyManager",
    "MultiplayerManager",
]

__version__ = "1.0.0"
__author__ = "Kaiju Guardians Development Team"

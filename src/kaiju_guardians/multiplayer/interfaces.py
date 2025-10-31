"""
Core interfaces for the multiplayer/co-op system.

This module defines all the interfaces and data classes used throughout
the multiplayer system for type safety and architectural consistency.
"""

import asyncio
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple


class NetworkError(Exception):
    """Base exception for network operations."""

    pass


class ConnectionError(NetworkError):
    """Exception for connection-related errors."""

    pass


class SyncError(NetworkError):
    """Exception for synchronization errors."""

    pass


class SessionError(NetworkError):
    """Exception for session management errors."""

    pass


class NetworkRole(Enum):
    """Network role for a client."""

    SERVER = "server"
    CLIENT = "client"
    PEER = "peer"


class SessionState(Enum):
    """State of a multiplayer session."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    LOBBY = "lobby"
    IN_GAME = "in_game"
    PAUSED = "paused"
    ENDING = "ending"


class MessageType(Enum):
    """Types of network messages."""

    # Connection management
    CONNECT_REQUEST = "connect_request"
    CONNECT_ACCEPT = "connect_accept"
    CONNECT_REJECT = "connect_reject"
    DISCONNECT = "disconnect"
    HEARTBEAT = "heartbeat"

    # Session management
    SESSION_CREATE = "session_create"
    SESSION_JOIN = "session_join"
    SESSION_LEAVE = "session_leave"
    SESSION_START = "session_start"
    SESSION_END = "session_end"
    SESSION_UPDATE = "session_update"

    # State synchronization
    STATE_FULL = "state_full"
    STATE_DELTA = "state_delta"
    STATE_REQUEST = "state_request"

    # Player actions
    PLAYER_INPUT = "player_input"
    PLAYER_POSITION = "player_position"
    PLAYER_ACTION = "player_action"
    PLAYER_CHAT = "player_chat"

    # Game events
    GAME_EVENT = "game_event"
    COMBAT_EVENT = "combat_event"
    PUZZLE_EVENT = "puzzle_event"
    ZONE_EVENT = "zone_event"


class SyncMode(Enum):
    """Synchronization modes for multiplayer."""

    FULL_STATE = "full_state"  # Send complete state
    DELTA_STATE = "delta_state"  # Send only changes
    EVENT_BASED = "event_based"  # Send events only


@dataclass
class NetworkMessage:
    """Base network message structure."""

    message_type: MessageType
    sender_id: str
    timestamp: float
    sequence: int
    data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return {
            "message_type": self.message_type.value,
            "sender_id": self.sender_id,
            "timestamp": self.timestamp,
            "sequence": self.sequence,
            "data": self.data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NetworkMessage":
        """Create message from dictionary."""
        return cls(
            message_type=MessageType(data["message_type"]),
            sender_id=data["sender_id"],
            timestamp=data["timestamp"],
            sequence=data["sequence"],
            data=data.get("data", {}),
        )


@dataclass
class PlayerInfo:
    """Information about a player in the session."""

    player_id: str
    player_name: str
    character_id: Optional[str] = None
    is_ready: bool = False
    ping_ms: float = 0.0
    joined_at: Optional[datetime] = None
    custom_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "player_id": self.player_id,
            "player_name": self.player_name,
            "character_id": self.character_id,
            "is_ready": self.is_ready,
            "ping_ms": self.ping_ms,
            "joined_at": self.joined_at.isoformat() if self.joined_at else None,
            "custom_data": self.custom_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "PlayerInfo":
        """Create from dictionary."""
        return cls(
            player_id=data["player_id"],
            player_name=data["player_name"],
            character_id=data.get("character_id"),
            is_ready=data.get("is_ready", False),
            ping_ms=data.get("ping_ms", 0.0),
            joined_at=(
                datetime.fromisoformat(data["joined_at"])
                if data.get("joined_at")
                else None
            ),
            custom_data=data.get("custom_data", {}),
        )


@dataclass
class SessionInfo:
    """Information about a multiplayer session."""

    session_id: str
    session_name: str
    host_id: str
    max_players: int
    current_players: int
    state: SessionState
    is_password_protected: bool
    created_at: datetime
    game_mode: str = "co-op"
    zone_name: Optional[str] = None
    difficulty: str = "normal"
    custom_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "session_id": self.session_id,
            "session_name": self.session_name,
            "host_id": self.host_id,
            "max_players": self.max_players,
            "current_players": self.current_players,
            "state": self.state.value,
            "is_password_protected": self.is_password_protected,
            "created_at": self.created_at.isoformat(),
            "game_mode": self.game_mode,
            "zone_name": self.zone_name,
            "difficulty": self.difficulty,
            "custom_data": self.custom_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SessionInfo":
        """Create from dictionary."""
        return cls(
            session_id=data["session_id"],
            session_name=data["session_name"],
            host_id=data["host_id"],
            max_players=data["max_players"],
            current_players=data["current_players"],
            state=SessionState(data["state"]),
            is_password_protected=data["is_password_protected"],
            created_at=datetime.fromisoformat(data["created_at"]),
            game_mode=data.get("game_mode", "co-op"),
            zone_name=data.get("zone_name"),
            difficulty=data.get("difficulty", "normal"),
            custom_data=data.get("custom_data", {}),
        )


@dataclass
class ConnectionInfo:
    """Connection information for a peer."""

    peer_id: str
    address: Tuple[str, int]
    connected_at: datetime
    last_heartbeat: float
    latency_ms: float = 0.0
    packet_loss: float = 0.0
    is_active: bool = True


MessageHandler = Callable[[NetworkMessage], None]


class INetworkTransport(ABC):
    """Interface for network transport layer."""

    @abstractmethod
    async def initialize(self, host: str, port: int) -> None:
        """
        Initialize the network transport.

        Args:
            host: Host address to bind to
            port: Port number to use
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Shutdown the network transport."""
        pass

    @abstractmethod
    async def send_message(self, peer_id: str, message: NetworkMessage) -> bool:
        """
        Send a message to a specific peer.

        Args:
            peer_id: Target peer ID
            message: Message to send

        Returns:
            True if message sent successfully
        """
        pass

    @abstractmethod
    async def broadcast_message(
        self, message: NetworkMessage, exclude: List[str] = None
    ) -> int:
        """
        Broadcast a message to all connected peers.

        Args:
            message: Message to broadcast
            exclude: List of peer IDs to exclude

        Returns:
            Number of peers message was sent to
        """
        pass

    @abstractmethod
    async def receive_message(self, timeout: float = 0.0) -> Optional[NetworkMessage]:
        """
        Receive a message from the network.

        Args:
            timeout: Timeout in seconds (0 = non-blocking)

        Returns:
            Received message or None if timeout
        """
        pass

    @abstractmethod
    def register_message_handler(
        self, message_type: MessageType, handler: MessageHandler
    ) -> None:
        """
        Register a handler for a specific message type.

        Args:
            message_type: Type of message to handle
            handler: Handler function
        """
        pass

    @abstractmethod
    def get_connection_info(self, peer_id: str) -> Optional[ConnectionInfo]:
        """
        Get connection information for a peer.

        Args:
            peer_id: Peer ID

        Returns:
            ConnectionInfo or None if not connected
        """
        pass

    @abstractmethod
    def get_connected_peers(self) -> List[str]:
        """
        Get list of connected peer IDs.

        Returns:
            List of peer IDs
        """
        pass


class IStateSynchronizer(ABC):
    """Interface for game state synchronization."""

    @abstractmethod
    async def synchronize_state(
        self, state_data: Dict[str, Any], mode: SyncMode
    ) -> None:
        """
        Synchronize game state with peers.

        Args:
            state_data: State data to synchronize
            mode: Synchronization mode
        """
        pass

    @abstractmethod
    async def request_state_sync(self, peer_id: str) -> Dict[str, Any]:
        """
        Request full state synchronization from a peer.

        Args:
            peer_id: Peer to request state from

        Returns:
            Synchronized state data
        """
        pass

    @abstractmethod
    def get_state_delta(
        self, previous_state: Dict[str, Any], current_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Calculate state delta between two states.

        Args:
            previous_state: Previous state
            current_state: Current state

        Returns:
            Delta state data
        """
        pass

    @abstractmethod
    def apply_state_delta(
        self, current_state: Dict[str, Any], delta: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply state delta to current state.

        Args:
            current_state: Current state
            delta: Delta to apply

        Returns:
            Updated state
        """
        pass

    @abstractmethod
    def set_sync_rate(self, rate_hz: float) -> None:
        """
        Set synchronization rate.

        Args:
            rate_hz: Synchronization rate in Hz
        """
        pass


class ISessionManager(ABC):
    """Interface for session management."""

    @abstractmethod
    async def create_session(
        self,
        session_name: str,
        max_players: int = 4,
        password: Optional[str] = None,
        **kwargs,
    ) -> SessionInfo:
        """
        Create a new multiplayer session.

        Args:
            session_name: Name of the session
            max_players: Maximum number of players
            password: Optional password protection
            **kwargs: Additional session parameters

        Returns:
            SessionInfo for created session
        """
        pass

    @abstractmethod
    async def join_session(
        self, session_id: str, password: Optional[str] = None
    ) -> bool:
        """
        Join an existing session.

        Args:
            session_id: Session to join
            password: Password if session is protected

        Returns:
            True if joined successfully
        """
        pass

    @abstractmethod
    async def leave_session(self) -> None:
        """Leave the current session."""
        pass

    @abstractmethod
    async def start_session(self) -> bool:
        """
        Start the game session (host only).

        Returns:
            True if started successfully
        """
        pass

    @abstractmethod
    async def end_session(self) -> None:
        """End the current session."""
        pass

    @abstractmethod
    def get_session_info(self) -> Optional[SessionInfo]:
        """
        Get current session information.

        Returns:
            SessionInfo or None if not in a session
        """
        pass

    @abstractmethod
    def get_players(self) -> List[PlayerInfo]:
        """
        Get list of players in current session.

        Returns:
            List of PlayerInfo
        """
        pass

    @abstractmethod
    def get_player_info(self, player_id: str) -> Optional[PlayerInfo]:
        """
        Get information about a specific player.

        Args:
            player_id: Player ID

        Returns:
            PlayerInfo or None
        """
        pass

    @abstractmethod
    async def list_available_sessions(self) -> List[SessionInfo]:
        """
        List all available sessions.

        Returns:
            List of SessionInfo
        """
        pass


class ILobbyManager(ABC):
    """Interface for lobby management."""

    @abstractmethod
    async def set_ready_status(self, is_ready: bool) -> None:
        """
        Set player ready status.

        Args:
            is_ready: Ready status
        """
        pass

    @abstractmethod
    async def select_character(self, character_id: str) -> bool:
        """
        Select a character for the player.

        Args:
            character_id: Character to select

        Returns:
            True if selection successful
        """
        pass

    @abstractmethod
    def get_available_characters(self) -> List[str]:
        """
        Get list of available characters.

        Returns:
            List of character IDs
        """
        pass

    @abstractmethod
    async def send_chat_message(self, message: str) -> None:
        """
        Send a chat message to the lobby.

        Args:
            message: Chat message
        """
        pass

    @abstractmethod
    def register_chat_handler(self, handler: Callable[[str, str], None]) -> None:
        """
        Register a handler for chat messages.

        Args:
            handler: Handler function (player_id, message)
        """
        pass


class IMultiplayerManager(ABC):
    """Main interface for multiplayer system coordination."""

    @abstractmethod
    async def initialize(self, player_name: str, config: Dict[str, Any]) -> None:
        """
        Initialize the multiplayer system.

        Args:
            player_name: Local player name
            config: Configuration dictionary
        """
        pass

    @abstractmethod
    async def shutdown(self) -> None:
        """Shutdown the multiplayer system."""
        pass

    @property
    @abstractmethod
    def transport(self) -> INetworkTransport:
        """Get network transport."""
        pass

    @property
    @abstractmethod
    def synchronizer(self) -> IStateSynchronizer:
        """Get state synchronizer."""
        pass

    @property
    @abstractmethod
    def session_manager(self) -> ISessionManager:
        """Get session manager."""
        pass

    @property
    @abstractmethod
    def lobby_manager(self) -> ILobbyManager:
        """Get lobby manager."""
        pass

    @abstractmethod
    def get_local_player_id(self) -> str:
        """Get local player ID."""
        pass

    @abstractmethod
    def is_host(self) -> bool:
        """Check if local player is session host."""
        pass

    @abstractmethod
    def get_network_role(self) -> NetworkRole:
        """Get network role (server/client/peer)."""
        pass

    @abstractmethod
    async def update(self, delta_time: float) -> None:
        """
        Update multiplayer system.

        Args:
            delta_time: Time elapsed since last update
        """
        pass

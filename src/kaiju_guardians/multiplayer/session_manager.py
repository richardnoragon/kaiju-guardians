"""
Session and lobby management for multiplayer.

This module handles session creation, joining, player management,
and lobby functionality including chat and character selection.
"""

import asyncio
import logging
import time
import uuid
from datetime import datetime
from typing import Callable, Dict, List, Optional, Tuple

from .config import LobbyConfig, SessionConfig
from .interfaces import (
    ILobbyManager,
    ISessionManager,
    MessageType,
    NetworkMessage,
    PlayerInfo,
    SessionError,
    SessionInfo,
    SessionState,
)
from .network_transport import NetworkTransport

logger = logging.getLogger(__name__)


class SessionManager(ISessionManager):
    """
    Manages multiplayer sessions including creation, joining,
    and player management.
    """

    def __init__(
        self,
        config: SessionConfig,
        transport: NetworkTransport,
        local_player_id: str,
        local_player_name: str,
    ):
        """
        Initialize session manager.

        Args:
            config: Session configuration
            transport: Network transport
            local_player_id: Local player ID
            local_player_name: Local player name
        """
        self.config = config
        self.transport = transport
        self.local_player_id = local_player_id
        self.local_player_name = local_player_name

        # Session state
        self._current_session: Optional[SessionInfo] = None
        self._players: Dict[str, PlayerInfo] = {}
        self._is_host = False

        # Available sessions (for discovery)
        self._available_sessions: Dict[str, SessionInfo] = {}

        logger.info("SessionManager initialized")

    async def create_session(
        self,
        session_name: str,
        max_players: int = 4,
        password: Optional[str] = None,
        **kwargs,
    ) -> SessionInfo:
        """Create a new multiplayer session."""
        if self._current_session:
            raise SessionError("Already in a session")

        if max_players > self.config.max_players_max:
            max_players = self.config.max_players_max

        # Create session info
        session_id = str(uuid.uuid4())
        self._current_session = SessionInfo(
            session_id=session_id,
            session_name=session_name,
            host_id=self.local_player_id,
            max_players=max_players,
            current_players=1,
            state=SessionState.LOBBY,
            is_password_protected=password is not None,
            created_at=datetime.now(),
            **kwargs,
        )

        # Add local player
        self._players[self.local_player_id] = PlayerInfo(
            player_id=self.local_player_id,
            player_name=self.local_player_name,
            joined_at=datetime.now(),
        )

        self._is_host = True

        logger.info(f"Created session: {session_name} ({session_id})")

        return self._current_session

    async def join_session(
        self, session_id: str, password: Optional[str] = None
    ) -> bool:
        """Join an existing session."""
        if self._current_session:
            raise SessionError("Already in a session")

        # Get session info
        session = self._available_sessions.get(session_id)
        if not session:
            raise SessionError(f"Session not found: {session_id}")

        if session.current_players >= session.max_players:
            raise SessionError("Session is full")

        # Send join request
        join_message = NetworkMessage(
            message_type=MessageType.SESSION_JOIN,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={
                "session_id": session_id,
                "player_name": self.local_player_name,
                "password": password,
            },
        )

        # Send to host
        await self.transport.send_message(session.host_id, join_message)

        # Wait for acceptance (simplified - in production use proper
        # request/response pattern)
        await asyncio.sleep(0.5)

        # Add local player
        self._players[self.local_player_id] = PlayerInfo(
            player_id=self.local_player_id,
            player_name=self.local_player_name,
            joined_at=datetime.now(),
        )

        self._current_session = session
        self._is_host = False

        logger.info(f"Joined session: {session_id}")

        return True

    async def leave_session(self) -> None:
        """Leave the current session."""
        if not self._current_session:
            return

        # Send leave message
        leave_message = NetworkMessage(
            message_type=MessageType.SESSION_LEAVE,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={"session_id": self._current_session.session_id},
        )

        await self.transport.broadcast_message(leave_message)

        # Clean up
        self._current_session = None
        self._players.clear()
        self._is_host = False

        logger.info("Left session")

    async def start_session(self) -> bool:
        """Start the game session (host only)."""
        if not self._current_session:
            raise SessionError("Not in a session")

        if not self._is_host:
            raise SessionError("Only host can start session")

        if self._current_session.state != SessionState.LOBBY:
            raise SessionError(
                f"Cannot start from state: " f"{self._current_session.state}"
            )

        # Update session state
        self._current_session.state = SessionState.IN_GAME

        # Notify all players
        start_message = NetworkMessage(
            message_type=MessageType.SESSION_START,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={"session_id": self._current_session.session_id},
        )

        await self.transport.broadcast_message(start_message)

        logger.info("Session started")

        return True

    async def end_session(self) -> None:
        """End the current session."""
        if not self._current_session:
            return

        # Update state
        self._current_session.state = SessionState.ENDING

        # Notify all players
        end_message = NetworkMessage(
            message_type=MessageType.SESSION_END,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={"session_id": self._current_session.session_id},
        )

        await self.transport.broadcast_message(end_message)

        # Clean up
        self._current_session = None
        self._players.clear()

        logger.info("Session ended")

    def get_session_info(self) -> Optional[SessionInfo]:
        """Get current session information."""
        return self._current_session

    def get_players(self) -> List[PlayerInfo]:
        """Get list of players in current session."""
        return list(self._players.values())

    def get_player_info(self, player_id: str) -> Optional[PlayerInfo]:
        """Get information about a specific player."""
        return self._players.get(player_id)

    async def list_available_sessions(self) -> List[SessionInfo]:
        """List all available sessions."""
        return list(self._available_sessions.values())

    def add_player(self, player_info: PlayerInfo) -> None:
        """Add a player to the current session."""
        if self._current_session:
            self._players[player_info.player_id] = player_info
            self._current_session.current_players = len(self._players)

            logger.info(f"Player joined: {player_info.player_name}")

    def remove_player(self, player_id: str) -> None:
        """Remove a player from the current session."""
        if player_id in self._players:
            player = self._players.pop(player_id)

            if self._current_session:
                self._current_session.current_players = len(self._players)

            logger.info(f"Player left: {player.player_name}")

    def is_host(self) -> bool:
        """Check if local player is session host."""
        return self._is_host


class LobbyManager(ILobbyManager):
    """
    Manages lobby functionality including character selection,
    ready status, and chat.
    """

    def __init__(
        self,
        config: LobbyConfig,
        transport: NetworkTransport,
        session_manager: SessionManager,
        local_player_id: str,
    ):
        """
        Initialize lobby manager.

        Args:
            config: Lobby configuration
            transport: Network transport
            session_manager: Session manager
            local_player_id: Local player ID
        """
        self.config = config
        self.transport = transport
        self.session_manager = session_manager
        self.local_player_id = local_player_id

        # Chat
        self._chat_history: List[Tuple[str, str, float]] = []
        self._chat_handlers: List[Callable[[str, str], None]] = []

        # Available characters
        self._available_characters = [
            "godzilla",
            "kong",
            "suko",
        ]

        logger.info("LobbyManager initialized")

    async def set_ready_status(self, is_ready: bool) -> None:
        """Set player ready status."""
        player = self.session_manager.get_player_info(self.local_player_id)
        if not player:
            raise SessionError("Not in a session")

        player.is_ready = is_ready

        # Broadcast update
        ready_message = NetworkMessage(
            message_type=MessageType.SESSION_UPDATE,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={
                "player_id": self.local_player_id,
                "is_ready": is_ready,
            },
        )

        await self.transport.broadcast_message(ready_message)

        logger.info(f"Ready status set to: {is_ready}")

    async def select_character(self, character_id: str) -> bool:
        """Select a character for the player."""
        if character_id not in self._available_characters:
            raise ValueError(f"Invalid character: {character_id}")

        # Check if character already selected (if duplicates not
        # allowed)
        if not self.config.allow_duplicate_characters:
            players = self.session_manager.get_players()
            for player in players:
                if (
                    player.character_id == character_id
                    and player.player_id != self.local_player_id
                ):
                    return False

        # Update local player
        player = self.session_manager.get_player_info(self.local_player_id)
        if player:
            player.character_id = character_id

        # Broadcast selection
        select_message = NetworkMessage(
            message_type=MessageType.SESSION_UPDATE,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={
                "player_id": self.local_player_id,
                "character_id": character_id,
            },
        )

        await self.transport.broadcast_message(select_message)

        logger.info(f"Character selected: {character_id}")

        return True

    def get_available_characters(self) -> List[str]:
        """Get list of available characters."""
        if not self.config.allow_duplicate_characters:
            # Filter out already selected characters
            players = self.session_manager.get_players()
            selected = {
                p.character_id
                for p in players
                if p.character_id and p.player_id != self.local_player_id
            }
            return [c for c in self._available_characters if c not in selected]

        return self._available_characters.copy()

    async def send_chat_message(self, message: str) -> None:
        """Send a chat message to the lobby."""
        if len(message) > self.config.max_chat_message_length:
            message = message[: self.config.max_chat_message_length]

        # Add to history
        timestamp = time.time()
        self._chat_history.append((self.local_player_id, message, timestamp))
        self._trim_chat_history()

        # Broadcast message
        chat_message = NetworkMessage(
            message_type=MessageType.PLAYER_CHAT,
            sender_id=self.local_player_id,
            timestamp=timestamp,
            sequence=self.transport._get_next_sequence(),
            data={"message": message},
        )

        await self.transport.broadcast_message(chat_message)

        # Call handlers
        for handler in self._chat_handlers:
            try:
                handler(self.local_player_id, message)
            except Exception as e:
                logger.error(f"Chat handler error: {e}")

    def register_chat_handler(self, handler: Callable[[str, str], None]) -> None:
        """Register a handler for chat messages."""
        self._chat_handlers.append(handler)

    def _trim_chat_history(self) -> None:
        """Trim chat history to max size."""
        max_size = self.config.chat_history_size
        if len(self._chat_history) > max_size:
            self._chat_history = self._chat_history[-max_size:]

    def get_chat_history(self) -> List[Tuple[str, str, float]]:
        """Get chat history (player_id, message, timestamp)."""
        return self._chat_history.copy()

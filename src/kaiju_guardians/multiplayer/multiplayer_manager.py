"""
Main multiplayer manager coordinating all multiplayer systems.

This module provides the main interface for multiplayer functionality,
coordinating network transport, state sync, session management, and
lobby systems.
"""

import logging
import uuid
from typing import Any, Dict, Optional, Union

from .config import MultiplayerConfig
from .interfaces import (
    ILobbyManager,
    IMultiplayerManager,
    INetworkTransport,
    ISessionManager,
    IStateSynchronizer,
    NetworkError,
    NetworkRole,
)
from .network_transport import NetworkTransport
from .profile import MultiplayerConfigurationProfile
from .session_manager import LobbyManager, SessionManager
from .state_synchronizer import StateSynchronizer
from .validators import (
    MultiplayerConfigValidationError,
    MultiplayerConfigValidator,
)

logger = logging.getLogger(__name__)


class MultiplayerManager(IMultiplayerManager):
    """
    Main multiplayer system coordinator.

    Manages all multiplayer subsystems and provides a unified
    interface for multiplayer functionality.
    """

    def __init__(self):
        """Initialize multiplayer manager."""
        # Configuration
        self._config: Optional[MultiplayerConfig] = None

        # Player identification
        self._local_player_id = str(uuid.uuid4())
        self._local_player_name = "Player"

        # Subsystems
        self._transport: Optional[NetworkTransport] = None
        self._synchronizer: Optional[StateSynchronizer] = None
        self._session_manager: Optional[SessionManager] = None
        self._lobby_manager: Optional[LobbyManager] = None

        # State
        self._initialized = False
        self._network_role = NetworkRole.CLIENT
        self._profile: Optional[MultiplayerConfigurationProfile] = None

        logger.info(
            "MultiplayerManager created with ID: %s",
            self._local_player_id,
        )

    async def initialize(
        self,
        player_name: str,
        config: Union[
            Dict[str, Any],
            MultiplayerConfig,
            MultiplayerConfigurationProfile,
        ],
    ) -> None:
        """Initialize the multiplayer system."""
        if self._initialized:
            raise NetworkError("Already initialized")

        self._local_player_name = player_name

        profile = self._normalize_profile(config)
        self._profile = profile
        self._config = profile.config

        # Initialize network transport
        self._transport = NetworkTransport(self._config.network)

        # Determine host and port from profile
        host, port, protocol = profile.resolve_endpoint()

        if protocol != "udp":
            logger.warning(
                "Protocol override %s requested but not fully supported; "
                "falling back to UDP transport.",
                protocol,
            )

        await self._transport.initialize(host, port)

        # Initialize state synchronizer
        self._synchronizer = StateSynchronizer(
            self._config.sync, self._transport, self._local_player_id
        )
        await self._synchronizer.start()

        # Initialize session manager
        self._session_manager = SessionManager(
            self._config.session,
            self._transport,
            self._local_player_id,
            self._local_player_name,
        )

        # Initialize lobby manager
        self._lobby_manager = LobbyManager(
            self._config.lobby,
            self._transport,
            self._session_manager,
            self._local_player_id,
        )

        self._initialized = True

        logger.info(
            "Multiplayer system initialized for player: %s",
            player_name,
        )

    async def shutdown(self) -> None:
        """Shutdown the multiplayer system."""
        if not self._initialized:
            return

        logger.info("Shutting down multiplayer system...")

        # Leave any active session
        if self._session_manager:
            await self._session_manager.leave_session()

        # Stop subsystems
        if self._synchronizer:
            await self._synchronizer.stop()

        if self._transport:
            await self._transport.shutdown()

        self._initialized = False
        self._profile = None

        logger.info("Multiplayer system shutdown complete")

    @property
    def transport(self) -> INetworkTransport:
        """Get network transport."""
        if not self._transport:
            raise NetworkError("Transport not initialized")
        return self._transport

    @property
    def synchronizer(self) -> IStateSynchronizer:
        """Get state synchronizer."""
        if not self._synchronizer:
            raise NetworkError("Synchronizer not initialized")
        return self._synchronizer

    @property
    def session_manager(self) -> ISessionManager:
        """Get session manager."""
        if not self._session_manager:
            raise NetworkError("Session manager not initialized")
        return self._session_manager

    @property
    def lobby_manager(self) -> ILobbyManager:
        """Get lobby manager."""
        if not self._lobby_manager:
            raise NetworkError("Lobby manager not initialized")
        return self._lobby_manager

    def get_local_player_id(self) -> str:
        """Get local player ID."""
        return self._local_player_id

    def is_host(self) -> bool:
        """Check if local player is session host."""
        if not self._session_manager:
            return False
        return self._session_manager.is_host()

    def get_network_role(self) -> NetworkRole:
        """Get network role (server/client/peer)."""
        if self.is_host():
            return NetworkRole.SERVER
        return NetworkRole.CLIENT

    async def update(self, delta_time: float) -> None:
        """
        Update multiplayer system.

        Should be called every frame from the game loop.

        Args:
            delta_time: Time elapsed since last update
        """
        if not self._initialized:
            return

        # Process any pending network messages
        # (Handled automatically by transport layer)

        # Update session timeouts if host
        if self.is_host():
            await self._update_session_timeouts(delta_time)

    async def _update_session_timeouts(self, delta_time: float) -> None:
        """Update session-related timeouts (host only)."""
        # Placeholder for timeout logic
        # In production, this would check for inactive players,
        # session duration limits, etc.
        pass

    async def create_and_host_session(
        self, session_name: str, max_players: int = 4, **kwargs
    ):
        """
        Convenience method to create and host a session.

        Args:
            session_name: Name for the session
            max_players: Maximum number of players
            **kwargs: Additional session parameters

        Returns:
            SessionInfo for created session
        """
        if not self._initialized:
            raise NetworkError("Not initialized")

        session = await self._session_manager.create_session(
            session_name=session_name, max_players=max_players, **kwargs
        )

        self._network_role = NetworkRole.SERVER

        logger.info(f"Created and hosting session: {session_name}")

        return session

    async def join_existing_session(
        self, session_id: str, password: Optional[str] = None
    ) -> bool:
        """
        Convenience method to join an existing session.

        Args:
            session_id: Session to join
            password: Optional password

        Returns:
            True if joined successfully
        """
        if not self._initialized:
            raise NetworkError("Not initialized")

        success = await self._session_manager.join_session(
            session_id=session_id, password=password
        )

        if success:
            self._network_role = NetworkRole.CLIENT
            logger.info(f"Joined session: {session_id}")

        return success

    def get_config(self) -> MultiplayerConfig:
        """Get current multiplayer configuration."""
        if not self._config:
            raise NetworkError("Not initialized")
        return self._config

    def get_profile(self) -> MultiplayerConfigurationProfile:
        """Get the normalized configuration profile."""

        if not self._profile:
            raise NetworkError("Not initialized")
        return self._profile

    def is_initialized(self) -> bool:
        """Check if system is initialized."""
        return self._initialized

    def is_in_session(self) -> bool:
        """Check if currently in a multiplayer session."""
        if not self._session_manager:
            return False
        return self._session_manager.get_session_info() is not None

    def _normalize_profile(
        self,
        config: Union[
            Dict[str, Any],
            MultiplayerConfig,
            MultiplayerConfigurationProfile,
        ],
    ) -> MultiplayerConfigurationProfile:
        """Normalize incoming configuration into a profile."""

        if isinstance(config, MultiplayerConfigurationProfile):
            return config

        if isinstance(config, MultiplayerConfig):
            return MultiplayerConfigurationProfile.from_config(config)

        validator = MultiplayerConfigValidator()

        try:
            profile, _ = validator.validate(config)
            return profile
        except MultiplayerConfigValidationError as exc:  # pragma: no cover
            raise NetworkError(str(exc)) from exc

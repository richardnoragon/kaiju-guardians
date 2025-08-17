#!/usr/bin/env python3
"""
Event Bridge Interface
Interface for cross-language event communication bridges.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-16
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Awaitable, Callable, Dict, List, Optional

from .i_event import IEvent


class BridgeProtocol(Enum):
    """Available bridge protocols."""

    WEBSOCKET = "websocket"
    REST_API = "rest_api"
    TCP_SOCKET = "tcp_socket"


class BridgeState(Enum):
    """Bridge connection states."""

    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    ERROR = "error"


class BridgeConfig:
    """Configuration for event bridges."""

    def __init__(
        self,
        protocol: BridgeProtocol = BridgeProtocol.WEBSOCKET,
        host: str = "localhost",
        port: int = 8765,
        path: str = "/events",
        ssl_enabled: bool = False,
        max_connections: int = 100,
        connection_timeout: float = 30.0,
        reconnect_interval: float = 5.0,
        max_reconnect_attempts: int = 5,
        heartbeat_interval: float = 30.0,
        message_queue_size: int = 1000,
        compression_enabled: bool = True,
        binary_mode: bool = True,
    ):
        """
        Initialize bridge configuration.

        Args:
            protocol: Bridge protocol to use
            host: Server host address
            port: Server port
            path: WebSocket path or REST API endpoint
            ssl_enabled: Whether to use SSL/TLS
            max_connections: Maximum concurrent connections
            connection_timeout: Connection timeout in seconds
            reconnect_interval: Interval between reconnection attempts
            max_reconnect_attempts: Maximum reconnection attempts
            heartbeat_interval: Heartbeat interval in seconds
            message_queue_size: Maximum queued messages
            compression_enabled: Whether to enable message compression
            binary_mode: Whether to use binary protocol
        """
        self.protocol = protocol
        self.host = host
        self.port = port
        self.path = path
        self.ssl_enabled = ssl_enabled
        self.max_connections = max_connections
        self.connection_timeout = connection_timeout
        self.reconnect_interval = reconnect_interval
        self.max_reconnect_attempts = max_reconnect_attempts
        self.heartbeat_interval = heartbeat_interval
        self.message_queue_size = message_queue_size
        self.compression_enabled = compression_enabled
        self.binary_mode = binary_mode

    @property
    def url(self) -> str:
        """Get the full URL for the bridge."""
        scheme = (
            "wss"
            if self.ssl_enabled and self.protocol == BridgeProtocol.WEBSOCKET
            else "ws"
        )
        if self.protocol == BridgeProtocol.REST_API:
            scheme = "https" if self.ssl_enabled else "http"
        elif self.protocol == BridgeProtocol.TCP_SOCKET:
            scheme = "tcp"

        if self.protocol == BridgeProtocol.TCP_SOCKET:
            return f"{scheme}://{self.host}:{self.port}"
        else:
            return f"{scheme}://{self.host}:{self.port}{self.path}"

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        return {
            "protocol": self.protocol.value,
            "host": self.host,
            "port": self.port,
            "path": self.path,
            "ssl_enabled": self.ssl_enabled,
            "max_connections": self.max_connections,
            "connection_timeout": self.connection_timeout,
            "reconnect_interval": self.reconnect_interval,
            "max_reconnect_attempts": self.max_reconnect_attempts,
            "heartbeat_interval": self.heartbeat_interval,
            "message_queue_size": self.message_queue_size,
            "compression_enabled": self.compression_enabled,
            "binary_mode": self.binary_mode,
            "url": self.url,
        }


class IEventBridge(ABC):
    """
    Interface for event bridges that enable cross-language communication.

    Event bridges provide reliable communication between different language
    runtimes (e.g., Python to TypeScript) using various protocols.
    """

    @abstractmethod
    async def start_bridge(self, config: BridgeConfig) -> bool:
        """
        Start the event bridge with the given configuration.

        Args:
            config: Bridge configuration

        Returns:
            True if bridge started successfully
        """
        pass

    @abstractmethod
    async def stop_bridge(self) -> bool:
        """
        Stop the event bridge and cleanup resources.

        Returns:
            True if bridge stopped successfully
        """
        pass

    @abstractmethod
    def get_state(self) -> BridgeState:
        """
        Get the current bridge state.

        Returns:
            Current bridge state
        """
        pass

    @abstractmethod
    async def send_event(self, event: IEvent, target: str) -> bool:
        """
        Send an event across the bridge to a target.

        Args:
            event: Event to send
            target: Target identifier (e.g., "typescript", "client_123")

        Returns:
            True if event was sent successfully
        """
        pass

    @abstractmethod
    async def broadcast_event(
        self, event: IEvent, exclude_targets: Optional[List[str]] = None
    ) -> int:
        """
        Broadcast an event to all connected targets.

        Args:
            event: Event to broadcast
            exclude_targets: List of targets to exclude from broadcast

        Returns:
            Number of targets that received the event
        """
        pass

    @abstractmethod
    def subscribe_to_events(
        self, event_types: List[str], handler: Callable[[IEvent, str], Awaitable[bool]]
    ) -> str:
        """
        Subscribe to events from the bridge.

        Args:
            event_types: List of event types to subscribe to
            handler: Async handler function that receives (event, source)

        Returns:
            Subscription ID for unsubscribing
        """
        pass

    @abstractmethod
    def unsubscribe_from_events(self, subscription_id: str) -> bool:
        """
        Unsubscribe from events.

        Args:
            subscription_id: Subscription ID from subscribe_to_events

        Returns:
            True if unsubscribed successfully
        """
        pass

    @abstractmethod
    def get_connected_targets(self) -> List[str]:
        """
        Get list of currently connected targets.

        Returns:
            List of connected target identifiers
        """
        pass

    @abstractmethod
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get bridge statistics and performance metrics.

        Returns:
            Dictionary containing bridge statistics
        """
        pass

    @abstractmethod
    async def ping_target(self, target: str) -> bool:
        """
        Send a ping to a specific target to check connectivity.

        Args:
            target: Target identifier to ping

        Returns:
            True if target responded to ping
        """
        pass


class IBridgeMessageSerializer(ABC):
    """Interface for serializing and deserializing bridge messages."""

    @abstractmethod
    def serialize_event(self, event: IEvent) -> bytes:
        """
        Serialize an event to bytes for transmission.

        Args:
            event: Event to serialize

        Returns:
            Serialized event data
        """
        pass

    @abstractmethod
    def deserialize_event(self, data: bytes) -> IEvent:
        """
        Deserialize bytes back to an event.

        Args:
            data: Serialized event data

        Returns:
            Deserialized event
        """
        pass

    @abstractmethod
    def serialize_message(self, message_type: str, data: Dict[str, Any]) -> bytes:
        """
        Serialize a bridge control message.

        Args:
            message_type: Type of message (e.g., "ping", "subscribe")
            data: Message data

        Returns:
            Serialized message data
        """
        pass

    @abstractmethod
    def deserialize_message(self, data: bytes) -> tuple[str, Dict[str, Any]]:
        """
        Deserialize a bridge control message.

        Args:
            data: Serialized message data

        Returns:
            Tuple of (message_type, data)
        """
        pass


class IBridgeEventFilter(ABC):
    """Interface for filtering events before bridge transmission."""

    @abstractmethod
    def should_bridge_event(self, event: IEvent, target: str) -> bool:
        """
        Determine if an event should be sent across the bridge.

        Args:
            event: Event to check
            target: Target identifier

        Returns:
            True if event should be bridged
        """
        pass

    @abstractmethod
    def transform_event_for_target(self, event: IEvent, target: str) -> IEvent:
        """
        Transform an event for a specific target.

        Args:
            event: Original event
            target: Target identifier

        Returns:
            Transformed event (may be the same instance)
        """
        pass

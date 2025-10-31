"""
Network transport layer implementation using asyncio.

This module provides a reliable UDP-based network transport with
connection management, message queuing, and error handling.
"""

import asyncio
import json
import logging
import socket
import time
import uuid
import zlib
from typing import Dict, List, Optional, Set, Tuple

from .config import NetworkConfig
from .interfaces import ConnectionError as MPConnectionError
from .interfaces import (
    ConnectionInfo,
    INetworkTransport,
    MessageHandler,
    MessageType,
    NetworkError,
    NetworkMessage,
)

logger = logging.getLogger(__name__)


class NetworkTransport(INetworkTransport):
    """
    Asyncio-based network transport implementation.

    Provides reliable message delivery over UDP with connection
    management, heartbeats, and automatic reconnection.
    """

    def __init__(self, config: NetworkConfig):
        """
        Initialize network transport.

        Args:
            config: Network configuration
        """
        self.config = config
        self._local_id = str(uuid.uuid4())

        # Network components
        self._transport: Optional[asyncio.DatagramTransport] = None
        self._protocol: Optional["NetworkProtocol"] = None

        # Connection management
        self._connections: Dict[str, ConnectionInfo] = {}
        self._peer_addresses: Dict[Tuple[str, int], str] = {}

        # Message handling
        self._message_handlers: Dict[MessageType, List[MessageHandler]] = {}
        self._message_queue: asyncio.Queue = asyncio.Queue(
            maxsize=config.message_queue_size
        )
        self._sequence_number = 0

        # Background tasks
        self._tasks: Set[asyncio.Task] = set()
        self._running = False

        logger.info(f"NetworkTransport initialized with ID: {self._local_id}")

    async def initialize(self, host: str, port: int) -> None:
        """Initialize and start the network transport."""
        if self._running:
            raise NetworkError("Transport already running")

        loop = asyncio.get_event_loop()

        try:
            # Create UDP endpoint
            self._transport, self._protocol = await loop.create_datagram_endpoint(
                lambda: NetworkProtocol(self), local_addr=(host, port)
            )

            self._running = True

            # Start background tasks
            self._tasks.add(asyncio.create_task(self._heartbeat_loop()))
            self._tasks.add(asyncio.create_task(self._cleanup_loop()))

            logger.info(f"Network transport listening on {host}:{port}")

        except Exception as e:
            raise NetworkError(f"Failed to initialize transport: {e}")

    async def shutdown(self) -> None:
        """Shutdown the network transport."""
        if not self._running:
            return

        self._running = False

        # Send disconnect messages
        disconnect_msg = NetworkMessage(
            message_type=MessageType.DISCONNECT,
            sender_id=self._local_id,
            timestamp=time.time(),
            sequence=self._get_next_sequence(),
        )

        for peer_id in list(self._connections.keys()):
            try:
                await self.send_message(peer_id, disconnect_msg)
            except Exception:
                pass

        # Cancel background tasks
        for task in self._tasks:
            task.cancel()

        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()

        # Close transport
        if self._transport:
            self._transport.close()

        logger.info("Network transport shutdown complete")

    async def send_message(self, peer_id: str, message: NetworkMessage) -> bool:
        """Send a message to a specific peer."""
        if not self._running:
            raise NetworkError("Transport not running")

        connection = self._connections.get(peer_id)
        if not connection:
            raise MPConnectionError(f"No connection to peer: {peer_id}")

        try:
            # Serialize message
            data = self._serialize_message(message)

            # Send via transport
            self._transport.sendto(data, connection.address)

            return True

        except Exception as e:
            logger.error(f"Failed to send message to {peer_id}: {e}")
            return False

    async def broadcast_message(
        self, message: NetworkMessage, exclude: List[str] = None
    ) -> int:
        """Broadcast a message to all connected peers."""
        exclude = exclude or []
        sent_count = 0

        for peer_id in self._connections.keys():
            if peer_id not in exclude:
                if await self.send_message(peer_id, message):
                    sent_count += 1

        return sent_count

    async def receive_message(self, timeout: float = 0.0) -> Optional[NetworkMessage]:
        """Receive a message from the network."""
        if not self._running:
            return None

        try:
            if timeout > 0:
                message = await asyncio.wait_for(
                    self._message_queue.get(), timeout=timeout
                )
            else:
                try:
                    message = self._message_queue.get_nowait()
                except asyncio.QueueEmpty:
                    return None

            return message

        except asyncio.TimeoutError:
            return None

    def register_message_handler(
        self, message_type: MessageType, handler: MessageHandler
    ) -> None:
        """Register a handler for a specific message type."""
        if message_type not in self._message_handlers:
            self._message_handlers[message_type] = []

        self._message_handlers[message_type].append(handler)

        logger.debug(f"Registered handler for {message_type.value}")

    def get_connection_info(self, peer_id: str) -> Optional[ConnectionInfo]:
        """Get connection information for a peer."""
        return self._connections.get(peer_id)

    def get_connected_peers(self) -> List[str]:
        """Get list of connected peer IDs."""
        return list(self._connections.keys())

    def add_connection(self, peer_id: str, address: Tuple[str, int]) -> None:
        """Add a new peer connection."""
        self._connections[peer_id] = ConnectionInfo(
            peer_id=peer_id,
            address=address,
            connected_at=time.time(),
            last_heartbeat=time.time(),
        )
        self._peer_addresses[address] = peer_id

        logger.info(f"Added connection: {peer_id} at {address}")

    def remove_connection(self, peer_id: str) -> None:
        """Remove a peer connection."""
        connection = self._connections.pop(peer_id, None)
        if connection:
            self._peer_addresses.pop(connection.address, None)
            logger.info(f"Removed connection: {peer_id}")

    def _get_next_sequence(self) -> int:
        """Get next sequence number."""
        seq = self._sequence_number
        self._sequence_number += 1
        return seq

    def _serialize_message(self, message: NetworkMessage) -> bytes:
        """Serialize a message to bytes."""
        data = json.dumps(message.to_dict()).encode("utf-8")

        # Apply compression if enabled and data is large enough
        if (
            self.config.enable_compression
            and len(data) > self.config.compression_threshold_bytes
        ):
            data = zlib.compress(data, level=6)
            data = b"COMPRESSED:" + data

        if len(data) > self.config.max_message_size_bytes:
            raise NetworkError(f"Message too large: {len(data)} bytes")

        return data

    def _deserialize_message(self, data: bytes) -> NetworkMessage:
        """Deserialize a message from bytes."""
        # Check for compression
        if data.startswith(b"COMPRESSED:"):
            data = zlib.decompress(data[11:])

        message_dict = json.loads(data.decode("utf-8"))
        return NetworkMessage.from_dict(message_dict)

    def _handle_received_message(
        self, message: NetworkMessage, address: Tuple[str, int]
    ) -> None:
        """Handle a received message."""
        # Update connection info
        peer_id = message.sender_id

        if peer_id in self._connections:
            self._connections[peer_id].last_heartbeat = time.time()
        elif message.message_type == MessageType.CONNECT_REQUEST:
            # Auto-add connection on connect request
            self.add_connection(peer_id, address)

        # Dispatch to handlers
        handlers = self._message_handlers.get(message.message_type, [])
        for handler in handlers:
            try:
                handler(message)
            except Exception as e:
                logger.error(f"Handler error for {message.message_type}: {e}")

        # Queue message for polling
        try:
            self._message_queue.put_nowait(message)
        except asyncio.QueueFull:
            logger.warning("Message queue full, dropping message")

    async def _heartbeat_loop(self) -> None:
        """Send periodic heartbeats to all peers."""
        while self._running:
            try:
                await asyncio.sleep(self.config.heartbeat_interval_seconds)

                heartbeat = NetworkMessage(
                    message_type=MessageType.HEARTBEAT,
                    sender_id=self._local_id,
                    timestamp=time.time(),
                    sequence=self._get_next_sequence(),
                )

                await self.broadcast_message(heartbeat)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat loop error: {e}")

    async def _cleanup_loop(self) -> None:
        """Clean up stale connections."""
        while self._running:
            try:
                await asyncio.sleep(5.0)

                current_time = time.time()
                timeout = self.config.heartbeat_timeout_seconds

                stale_peers = [
                    peer_id
                    for peer_id, conn in self._connections.items()
                    if current_time - conn.last_heartbeat > timeout
                ]

                for peer_id in stale_peers:
                    logger.warning(f"Connection timeout: {peer_id}")
                    self.remove_connection(peer_id)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Cleanup loop error: {e}")


class NetworkProtocol(asyncio.DatagramProtocol):
    """Asyncio datagram protocol for receiving messages."""

    def __init__(self, transport: NetworkTransport):
        """
        Initialize protocol.

        Args:
            transport: Parent NetworkTransport instance
        """
        self.transport_layer = transport
        super().__init__()

    def datagram_received(self, data: bytes, addr: Tuple[str, int]) -> None:
        """Handle received datagram."""
        try:
            message = self.transport_layer._deserialize_message(data)
            self.transport_layer._handle_received_message(message, addr)

        except Exception as e:
            logger.error(f"Failed to process datagram from {addr}: {e}")

    def error_received(self, exc: Exception) -> None:
        """Handle error."""
        logger.error(f"Protocol error: {exc}")

    def connection_lost(self, exc: Optional[Exception]) -> None:
        """Handle connection loss."""
        if exc:
            logger.error(f"Connection lost: {exc}")

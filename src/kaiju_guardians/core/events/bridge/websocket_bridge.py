#!/usr/bin/env python3
"""
WebSocket Event Bridge
Bridge component for cross-language event communication via WebSocket.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import asyncio
import inspect
import json
import logging
import warnings
from typing import Any, Dict, Optional, Set

import websockets
from websockets.server import WebSocketServerProtocol

from ..interfaces.i_event import IEvent
from ..interfaces.i_event_dispatcher import IEventDispatcher
from ..interfaces.i_schema_mapper import ISchemaMapper

logger = logging.getLogger(__name__)

warnings.filterwarnings(
    "ignore",
    category=DeprecationWarning,
    message="websockets.server.WebSocketServerProtocol is deprecated",
)
warnings.filterwarnings(
    "ignore",
    category=DeprecationWarning,
    message="websockets.legacy is deprecated",
)


class WebSocketEventBridge:
    """
    WebSocket bridge for cross-language event communication.

    Enables communication between Python event system and TypeScript/JavaScript
    event systems through WebSocket connections.
    """

    def __init__(
        self,
        event_dispatcher: IEventDispatcher,
        schema_mapper: ISchemaMapper,
        host: str = "localhost",
        port: int = 8765,
    ):
        """
        Initialize WebSocket event bridge.

        Args:
            event_dispatcher: Event dispatcher instance
            schema_mapper: Schema mapper for event conversion
            host: WebSocket server host
            port: WebSocket server port
        """
        self._event_dispatcher = event_dispatcher
        self._schema_mapper = schema_mapper
        self._host = host
        self._port = port

        self._server = None
        self._clients: Set[WebSocketServerProtocol] = set()
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._running = False

        # Subscribe to events to forward to clients
        self._setup_event_forwarding()

    def _setup_event_forwarding(self) -> None:
        """Setup forwarding of Python events to WebSocket clients."""

        def forward_to_clients(event: IEvent) -> bool:
            """Forward event to all connected WebSocket clients."""
            if not self._clients:
                return True

            universal_schema = self._schema_mapper.to_universal(event)
            message = json.dumps(universal_schema)

            # Send to all connected clients
            disconnected_clients = set()
            for client in self._clients:
                try:
                    try:
                        loop = asyncio.get_running_loop()
                        loop.create_task(client.send(message))
                    except RuntimeError:
                        if not self._loop or not self._loop.is_running():
                            raise

                        asyncio.run_coroutine_threadsafe(
                            client.send(message),
                            self._loop,
                        )
                except Exception as exc:  # pragma: no cover - defensive
                    logger.warning("Failed to send to client: %s", exc)
                    disconnected_clients.add(client)

            # Remove disconnected clients
            self._clients -= disconnected_clients
            return not disconnected_clients

        # Subscribe to all event types for forwarding
        # Note: This is a simplified approach - in production you might
        # want to be more selective about which events to forward
        self._event_dispatcher.subscribe_function(
            "*",
            forward_to_clients,
            handler_name="websocket_bridge_forwarder",
        )

    async def start(self) -> bool:
        """
        Start the WebSocket server.

        Returns:
            True if server started successfully
        """
        try:
            if self._running:
                logger.warning("WebSocket bridge already running")
                return True

            self._server = await websockets.serve(
                self._handle_client,
                self._host,
                self._port,
            )
            self._loop = asyncio.get_running_loop()

            self._running = True
            logger.info(
                "WebSocket bridge started on %s:%s",
                self._host,
                self._port,
            )
            return True

        except Exception as e:
            logger.error(f"Failed to start WebSocket bridge: {e}")
            return False

    async def stop(self) -> bool:
        """
        Stop the WebSocket server.

        Returns:
            True if server stopped successfully
        """
        try:
            if not self._running:
                return True

            if self._server:
                close_result = self._server.close()
                if inspect.isawaitable(close_result):
                    await close_result
                await self._server.wait_closed()

            # Close all client connections
            for client in self._clients:
                await client.close()

            self._clients.clear()
            self._loop = None
            self._running = False

            logger.info("WebSocket bridge stopped")
            return True

        except Exception as e:
            logger.error(f"Failed to stop WebSocket bridge: {e}")
            return False

    async def _handle_client(
        self, websocket: WebSocketServerProtocol, path: Optional[str] = None
    ) -> None:
        """
        Handle new WebSocket client connection.

        Args:
            websocket: WebSocket connection
            path: Connection path (optional in newer websockets versions)
        """
        self._clients.add(websocket)
        client_address = websocket.remote_address
        logger.info(f"Client connected: {client_address}")

        try:
            async for message in websocket:
                await self._handle_message(websocket, message)

        except websockets.exceptions.ConnectionClosed:
            logger.info(f"Client disconnected: {client_address}")
        except Exception as e:
            logger.error(f"Error handling client {client_address}: {e}")
        finally:
            self._clients.discard(websocket)

    async def _handle_message(
        self, websocket: WebSocketServerProtocol, message: str
    ) -> None:
        """
        Handle incoming message from WebSocket client.

        Args:
            websocket: WebSocket connection
            message: Received message
        """
        try:
            # Parse message as JSON
            data = json.loads(message)

            # Convert from universal schema to Python event
            event = self._schema_mapper.from_universal(data)

            # Dispatch event in Python system
            dispatch_result = self._event_dispatcher.dispatch(event)
            if inspect.isawaitable(dispatch_result):
                dispatch_result = await dispatch_result

            logger.debug(f"Processed event from client: {event.event_type}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON from client: {e}")
            await self._send_error(websocket, "Invalid JSON format")
        except Exception as e:
            logger.error(f"Error processing message: {e}")
            await self._send_error(websocket, "Error processing message")

    async def _send_error(
        self, websocket: WebSocketServerProtocol, error_message: str
    ) -> None:
        """
        Send error message to client.

        Args:
            websocket: WebSocket connection
            error_message: Error message to send
        """
        try:
            error_response = {
                "type": "error",
                "message": error_message,
                "timestamp": asyncio.get_event_loop().time(),
            }
            await websocket.send(json.dumps(error_response))
        except Exception as e:
            logger.error(f"Failed to send error message: {e}")

    @property
    def is_running(self) -> bool:
        """Check if the bridge is running."""
        return self._running

    @property
    def client_count(self) -> int:
        """Get number of connected clients."""
        return len(self._clients)

    def get_status(self) -> Dict[str, Any]:
        """
        Get bridge status information.

        Returns:
            Status dictionary
        """
        return {
            "running": self._running,
            "host": self._host,
            "port": self._port,
            "client_count": len(self._clients),
            "clients": [str(client.remote_address) for client in self._clients],
        }


class WebSocketEventBridgeFactory:
    """Factory for creating WebSocket event bridges."""

    @staticmethod
    def create_bridge(
        event_dispatcher: IEventDispatcher,
        schema_mapper: ISchemaMapper,
        config: Optional[Dict[str, Any]] = None,
    ) -> WebSocketEventBridge:
        """
        Create WebSocket event bridge with configuration.

        Args:
            event_dispatcher: Event dispatcher instance
            schema_mapper: Schema mapper instance
            config: Optional configuration

        Returns:
            Configured WebSocket bridge
        """
        config = config or {}

        host = config.get("host", "localhost")
        port = config.get("port", 8765)

        return WebSocketEventBridge(
            event_dispatcher=event_dispatcher,
            schema_mapper=schema_mapper,
            host=host,
            port=port,
        )

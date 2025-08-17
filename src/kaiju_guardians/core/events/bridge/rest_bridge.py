#!/usr/bin/env python3
"""
REST API Event Bridge
REST API bridge component for cross-language event communication.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

try:
    from aiohttp import web

    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    web = None

from ..interfaces.i_event import IEvent
from ..interfaces.i_event_dispatcher import IEventDispatcher
from ..interfaces.i_schema_mapper import ISchemaMapper

logger = logging.getLogger(__name__)


class RestEventBridge:
    """
    REST API bridge for cross-language event communication.

    Provides HTTP/REST endpoints for event dispatch and subscription
    management between Python and TypeScript/JavaScript systems.
    """

    def __init__(
        self,
        event_dispatcher: IEventDispatcher,
        schema_mapper: ISchemaMapper,
        host: str = "localhost",
        port: int = 8000,
        cors_origins: Optional[List[str]] = None,
    ):
        """
        Initialize REST API event bridge.

        Args:
            event_dispatcher: Event dispatcher instance
            schema_mapper: Schema mapper for event conversion
            host: REST API server host
            port: REST API server port
            cors_origins: List of allowed CORS origins
        """
        self._event_dispatcher = event_dispatcher
        self._schema_mapper = schema_mapper
        self._host = host
        self._port = port
        self._cors_origins = cors_origins or ["*"]

        self._app = None
        self._runner = None
        self._site = None
        self._running = False

        # Event statistics
        self._event_stats = {
            "events_received": 0,
            "events_processed": 0,
            "events_failed": 0,
            "api_requests": 0,
        }

    async def start(self) -> bool:
        """
        Start the REST API server.

        Returns:
            True if server started successfully
        """
        try:
            if self._running:
                logger.warning("REST bridge already running")
                return True

            # Create aiohttp application
            self._app = web.Application()
            self._setup_routes()
            self._setup_middleware()

            # Start the server
            self._runner = web.AppRunner(self._app)
            await self._runner.setup()

            self._site = web.TCPSite(self._runner, self._host, self._port)
            await self._site.start()

            self._running = True
            logger.info(f"REST bridge started on {self._host}:{self._port}")
            return True

        except Exception as e:
            logger.error(f"Failed to start REST bridge: {e}")
            return False

    async def stop(self) -> bool:
        """
        Stop the REST API server.

        Returns:
            True if server stopped successfully
        """
        try:
            if not self._running:
                return True

            if self._site:
                await self._site.stop()

            if self._runner:
                await self._runner.cleanup()

            self._app = None
            self._runner = None
            self._site = None
            self._running = False

            logger.info("REST bridge stopped")
            return True

        except Exception as e:
            logger.error(f"Failed to stop REST bridge: {e}")
            return False

    def _setup_routes(self) -> None:
        """Setup REST API routes."""
        self._app.router.add_post("/events/dispatch", self._handle_dispatch_event)
        self._app.router.add_post("/events/batch", self._handle_batch_dispatch)
        self._app.router.add_get("/events/types", self._handle_get_event_types)
        self._app.router.add_get("/events/handlers", self._handle_get_handlers)
        self._app.router.add_get("/health", self._handle_health_check)
        self._app.router.add_get("/stats", self._handle_get_statistics)
        self._app.router.add_get("/status", self._handle_get_status)

    def _setup_middleware(self) -> None:
        """Setup middleware for CORS and error handling."""

        @web.middleware
        async def cors_handler(request: web.Request, handler):
            """Handle CORS headers."""
            self._event_stats["api_requests"] += 1

            # Handle preflight requests
            if request.method == "OPTIONS":
                response = web.Response()
            else:
                response = await handler(request)

            # Add CORS headers
            response.headers["Access-Control-Allow-Origin"] = "*"
            response.headers["Access-Control-Allow-Methods"] = (
                "GET, POST, PUT, DELETE, OPTIONS"
            )
            response.headers["Access-Control-Allow-Headers"] = (
                "Content-Type, Authorization, X-Event-Type, X-Event-Priority"
            )

            return response

        @web.middleware
        async def error_handler(request: web.Request, handler):
            """Handle errors and return JSON responses."""
            try:
                return await handler(request)
            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error: {e}")
                return web.json_response(
                    {"error": "Invalid JSON", "message": str(e)}, status=400
                )
            except Exception as e:
                logger.error(f"Unhandled error in REST API: {e}")
                return web.json_response(
                    {"error": "Internal server error", "message": str(e)}, status=500
                )

        self._app.middlewares.append(cors_handler)
        self._app.middlewares.append(error_handler)

    async def _handle_dispatch_event(self, request: web.Request) -> web.Response:
        """
        Handle single event dispatch.

        Args:
            request: HTTP request

        Returns:
            JSON response
        """
        try:
            # Parse JSON payload
            data = await request.json()
            self._event_stats["events_received"] += 1

            # Convert from universal schema to Python event
            event = self._schema_mapper.from_universal(data)

            # Dispatch event
            success = await self._event_dispatcher.dispatch_async(event)

            if success:
                self._event_stats["events_processed"] += 1
                return web.json_response(
                    {
                        "success": True,
                        "event_id": event.event_id,
                        "message": "Event dispatched successfully",
                    }
                )
            else:
                self._event_stats["events_failed"] += 1
                return web.json_response(
                    {
                        "success": False,
                        "event_id": event.event_id,
                        "message": "No handlers processed the event",
                    },
                    status=202,  # Accepted but not processed
                )

        except Exception as e:
            self._event_stats["events_failed"] += 1
            logger.error(f"Error dispatching event: {e}")
            return web.json_response({"success": False, "error": str(e)}, status=500)

    async def _handle_batch_dispatch(self, request: web.Request) -> web.Response:
        """
        Handle batch event dispatch.

        Args:
            request: HTTP request

        Returns:
            JSON response
        """
        try:
            # Parse JSON payload
            data = await request.json()
            events_data = data.get("events", [])

            if not isinstance(events_data, list):
                return web.json_response(
                    {"error": "Events must be an array"}, status=400
                )

            results = []
            processed_count = 0
            failed_count = 0

            # Process each event
            for event_data in events_data:
                try:
                    self._event_stats["events_received"] += 1

                    # Convert from universal schema to Python event
                    event = self._schema_mapper.from_universal(event_data)

                    # Dispatch event
                    success = await self._event_dispatcher.dispatch_async(event)

                    result = {
                        "event_id": event.event_id,
                        "success": success,
                        "message": (
                            "Event dispatched successfully"
                            if success
                            else "No handlers processed the event"
                        ),
                    }
                    results.append(result)

                    if success:
                        processed_count += 1
                        self._event_stats["events_processed"] += 1
                    else:
                        failed_count += 1
                        self._event_stats["events_failed"] += 1

                except Exception as e:
                    failed_count += 1
                    self._event_stats["events_failed"] += 1
                    results.append(
                        {
                            "event_id": None,
                            "success": False,
                            "error": str(e),
                        }
                    )

            return web.json_response(
                {
                    "success": failed_count == 0,
                    "total": len(events_data),
                    "processed": processed_count,
                    "failed": failed_count,
                    "results": results,
                }
            )

        except Exception as e:
            logger.error(f"Error in batch dispatch: {e}")
            return web.json_response({"success": False, "error": str(e)}, status=500)

    async def _handle_get_event_types(self, request: web.Request) -> web.Response:
        """
        Get all subscribed event types.

        Args:
            request: HTTP request

        Returns:
            JSON response with event types
        """
        try:
            event_types = self._event_dispatcher.get_subscribed_types()
            return web.json_response({"event_types": event_types})

        except Exception as e:
            logger.error(f"Error getting event types: {e}")
            return web.json_response({"success": False, "error": str(e)}, status=500)

    async def _handle_get_handlers(self, request: web.Request) -> web.Response:
        """
        Get handlers for an event type.

        Args:
            request: HTTP request

        Returns:
            JSON response with handlers
        """
        try:
            event_type = request.query.get("type")
            if not event_type:
                return web.json_response(
                    {"error": "Event type parameter required"}, status=400
                )

            handlers = self._event_dispatcher.get_handlers(event_type)
            handler_info = [
                {
                    "name": handler.handler_name,
                    "types": handler.handled_types,
                    "is_async": handler.is_async,
                }
                for handler in handlers
            ]

            return web.json_response(
                {"event_type": event_type, "handlers": handler_info}
            )

        except Exception as e:
            logger.error(f"Error getting handlers: {e}")
            return web.json_response({"success": False, "error": str(e)}, status=500)

    async def _handle_health_check(self, request: web.Request) -> web.Response:
        """
        Health check endpoint.

        Args:
            request: HTTP request

        Returns:
            JSON response with health status
        """
        health_status = {
            "status": "healthy" if self._event_dispatcher.is_running() else "unhealthy",
            "event_dispatcher_running": self._event_dispatcher.is_running(),
            "rest_bridge_running": self._running,
            "timestamp": asyncio.get_event_loop().time(),
        }

        status_code = 200 if health_status["status"] == "healthy" else 503
        return web.json_response(health_status, status=status_code)

    async def _handle_get_statistics(self, request: web.Request) -> web.Response:
        """
        Get bridge and dispatcher statistics.

        Args:
            request: HTTP request

        Returns:
            JSON response with statistics
        """
        try:
            dispatcher_stats = self._event_dispatcher.get_statistics()
            bridge_stats = self._event_stats.copy()

            combined_stats = {
                "bridge": bridge_stats,
                "event_dispatcher": dispatcher_stats,
                "timestamp": asyncio.get_event_loop().time(),
            }

            return web.json_response(combined_stats)

        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return web.json_response({"success": False, "error": str(e)}, status=500)

    async def _handle_get_status(self, request: web.Request) -> web.Response:
        """
        Get bridge status information.

        Args:
            request: HTTP request

        Returns:
            JSON response with status
        """
        status = {
            "running": self._running,
            "host": self._host,
            "port": self._port,
            "cors_origins": self._cors_origins,
            "endpoints": [
                "/events/dispatch",
                "/events/batch",
                "/events/types",
                "/events/handlers",
                "/health",
                "/stats",
                "/status",
            ],
        }

        return web.json_response(status)

    @property
    def is_running(self) -> bool:
        """Check if the bridge is running."""
        return self._running

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get bridge statistics.

        Returns:
            Statistics dictionary
        """
        return {
            "running": self._running,
            "host": self._host,
            "port": self._port,
            "cors_origins": self._cors_origins,
            "event_stats": self._event_stats.copy(),
        }


class RestEventBridgeFactory:
    """Factory for creating REST event bridges."""

    @staticmethod
    def create_bridge(
        event_dispatcher: IEventDispatcher,
        schema_mapper: ISchemaMapper,
        config: Optional[Dict[str, Any]] = None,
    ) -> RestEventBridge:
        """
        Create REST event bridge with configuration.

        Args:
            event_dispatcher: Event dispatcher instance
            schema_mapper: Schema mapper instance
            config: Optional configuration

        Returns:
            Configured REST bridge
        """
        config = config or {}

        host = config.get("host", "localhost")
        port = config.get("port", 8000)
        cors_origins = config.get("cors_origins")

        return RestEventBridge(
            event_dispatcher=event_dispatcher,
            schema_mapper=schema_mapper,
            host=host,
            port=port,
            cors_origins=cors_origins,
        )

#!/usr/bin/env python3
"""
Event Bridge Package
Cross-language event communication bridges.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-16
"""

from .event_serializer import BridgeMessageSerializer
from .schema_mapper import SchemaMapper, TypeConverter

try:
    from .websocket_bridge import WebSocketEventBridge

    WEBSOCKET_AVAILABLE = True
except ImportError:
    WEBSOCKET_AVAILABLE = False
    WebSocketEventBridge = None

try:
    from .rest_bridge import RestEventBridge

    REST_AVAILABLE = True
except ImportError:
    REST_AVAILABLE = False
    RestEventBridge = None

__all__ = [
    "SchemaMapper",
    "TypeConverter",
    "BridgeMessageSerializer",
    "WebSocketEventBridge",
    "RestEventBridge",
    "WEBSOCKET_AVAILABLE",
    "REST_AVAILABLE",
]

#!/usr/bin/env python3
"""
Bridge Message Serializer Implementation
Serializes and deserializes events for bridge communication.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-16
"""

import json
import logging
import zlib
from typing import Any, Dict, Tuple

from ..game_events import GameEvent
from ..interfaces.i_event import IEvent
from ..interfaces.i_event_bridge import IBridgeMessageSerializer
from ..interfaces.i_schema_mapper import UniversalEventSchema

logger = logging.getLogger(__name__)


class BridgeMessageSerializer(IBridgeMessageSerializer):
    """
    Implementation for serializing and deserializing bridge messages.

    Features:
    - JSON and binary serialization
    - Optional compression
    - Message integrity validation
    - Performance optimization
    """

    def __init__(self, compression_enabled: bool = True, compression_level: int = 6):
        """
        Initialize bridge message serializer.

        Args:
            compression_enabled: Whether to enable compression
            compression_level: Compression level (1-9, 6 is default)
        """
        self._compression_enabled = compression_enabled
        self._compression_level = compression_level

        # Message type constants
        self._MESSAGE_TYPES = {
            "event": 1,
            "ping": 2,
            "pong": 3,
            "handshake": 4,
            "handshake_ack": 5,
            "subscribe": 6,
            "unsubscribe": 7,
            "error": 8,
        }

        self._TYPE_TO_MESSAGE = {v: k for k, v in self._MESSAGE_TYPES.items()}

        logger.info("BridgeMessageSerializer initialized")

    def serialize_event(self, event: IEvent) -> bytes:
        """
        Serialize an event to bytes for transmission.

        Args:
            event: Event to serialize

        Returns:
            Serialized event data
        """
        try:
            # Convert event to universal schema
            if hasattr(event, "to_dict"):
                event_dict = event.to_dict()
            else:
                # Fallback for basic events
                event_dict = {
                    "id": event.event_id,
                    "type": event.event_type,
                    "timestamp": event.timestamp,
                    "priority": (
                        event.priority.name
                        if hasattr(event.priority, "name")
                        else str(event.priority)
                    ),
                    "data": getattr(event, "data", {}),
                    "metadata": {
                        "schema_version": "1.0",
                        "python_class": event.__class__.__name__,
                    },
                }

            # Create message envelope
            message = {
                "version": "1.0",
                "type": "event",
                "payload": event_dict,
                "compressed": False,
            }

            # Serialize to JSON
            json_data = json.dumps(message, separators=(",", ":"))
            data_bytes = json_data.encode("utf-8")

            # Apply compression if enabled
            if (
                self._compression_enabled and len(data_bytes) > 1024
            ):  # Only compress large messages
                compressed_data = zlib.compress(data_bytes, self._compression_level)
                if len(compressed_data) < len(
                    data_bytes
                ):  # Only use if actually smaller
                    message["compressed"] = True
                    json_data = json.dumps(message, separators=(",", ":"))
                    header_bytes = json_data.encode("utf-8")
                    # Store original payload as compressed bytes
                    return header_bytes + b"\x00" + compressed_data

            return data_bytes

        except Exception as e:
            logger.error(f"Failed to serialize event {event.event_id}: {e}")
            raise

    def deserialize_event(self, data: bytes) -> IEvent:
        """
        Deserialize bytes back to an event.

        Args:
            data: Serialized event data

        Returns:
            Deserialized event
        """
        try:
            # Check for compressed data format
            if b"\x00" in data:
                header_end = data.find(b"\x00")
                header_bytes = data[:header_end]
                compressed_payload = data[header_end + 1 :]

                # Parse header
                header_json = header_bytes.decode("utf-8")
                header = json.loads(header_json)

                if header.get("compressed", False):
                    # Decompress payload
                    payload_bytes = zlib.decompress(compressed_payload)
                    payload_json = payload_bytes.decode("utf-8")
                    payload = json.loads(payload_json)
                    header["payload"] = payload

                message = header
            else:
                # Parse uncompressed message
                json_data = data.decode("utf-8")
                message = json.loads(json_data)

            # Extract event data
            payload = message.get("payload", {})

            # Create event instance
            if payload.get("type"):
                # Create GameEvent from payload
                event = GameEvent(
                    event_type=payload["type"],
                    source=payload.get("metadata", {}).get("source", "bridge"),
                    data=payload.get("data", {}),
                )

                # Restore event properties
                if "id" in payload:
                    event._event_id = payload["id"]
                if "timestamp" in payload:
                    event._timestamp = payload["timestamp"]

                return event
            else:
                raise ValueError("Invalid event payload: missing type")

        except Exception as e:
            logger.error(f"Failed to deserialize event data: {e}")
            raise

    def serialize_message(self, message_type: str, data: Dict[str, Any]) -> bytes:
        """
        Serialize a bridge control message.

        Args:
            message_type: Type of message
            data: Message data

        Returns:
            Serialized message data
        """
        try:
            # Create message envelope
            message = {
                "version": "1.0",
                "type": message_type,
                "payload": data,
                "timestamp": data.get("timestamp"),
                "compressed": False,
            }

            # Serialize to JSON
            json_data = json.dumps(message, separators=(",", ":"))
            data_bytes = json_data.encode("utf-8")

            # Apply compression for large control messages
            if self._compression_enabled and len(data_bytes) > 2048:
                compressed_data = zlib.compress(data_bytes, self._compression_level)
                if len(compressed_data) < len(data_bytes):
                    message["compressed"] = True
                    json_data = json.dumps(message, separators=(",", ":"))
                    header_bytes = json_data.encode("utf-8")
                    return header_bytes + b"\x00" + compressed_data

            return data_bytes

        except Exception as e:
            logger.error(f"Failed to serialize {message_type} message: {e}")
            raise

    def deserialize_message(self, data: bytes) -> Tuple[str, Dict[str, Any]]:
        """
        Deserialize a bridge control message.

        Args:
            data: Serialized message data

        Returns:
            Tuple of (message_type, data)
        """
        try:
            # Handle compressed messages
            if b"\x00" in data:
                header_end = data.find(b"\x00")
                header_bytes = data[:header_end]
                compressed_payload = data[header_end + 1 :]

                header_json = header_bytes.decode("utf-8")
                header = json.loads(header_json)

                if header.get("compressed", False):
                    payload_bytes = zlib.decompress(compressed_payload)
                    payload_json = payload_bytes.decode("utf-8")
                    full_message = json.loads(payload_json)
                else:
                    full_message = header
            else:
                json_data = data.decode("utf-8")
                full_message = json.loads(json_data)

            message_type = full_message.get("type", "unknown")
            payload = full_message.get("payload", {})

            return message_type, payload

        except Exception as e:
            logger.error(f"Failed to deserialize message data: {e}")
            raise

    def get_compression_stats(self) -> Dict[str, Any]:
        """Get compression statistics."""
        return {
            "compression_enabled": self._compression_enabled,
            "compression_level": self._compression_level,
            "supported_types": list(self._MESSAGE_TYPES.keys()),
        }


class JsonMessageSerializer(IBridgeMessageSerializer):
    """
    Simple JSON-only serializer for development and debugging.
    """

    def serialize_event(self, event: IEvent) -> bytes:
        """Serialize event as JSON."""
        try:
            if hasattr(event, "to_dict"):
                event_dict = event.to_dict()
            else:
                event_dict = {
                    "id": event.event_id,
                    "type": event.event_type,
                    "timestamp": event.timestamp,
                    "priority": (
                        event.priority.name
                        if hasattr(event.priority, "name")
                        else str(event.priority)
                    ),
                    "data": getattr(event, "data", {}),
                }

            json_data = json.dumps(event_dict, indent=2)
            return json_data.encode("utf-8")

        except Exception as e:
            logger.error(f"Failed to serialize event as JSON: {e}")
            raise

    def deserialize_event(self, data: bytes) -> IEvent:
        """Deserialize JSON event."""
        try:
            json_data = data.decode("utf-8")
            event_dict = json.loads(json_data)

            event = GameEvent(
                event_type=event_dict["type"],
                source=event_dict.get("source", "json"),
                data=event_dict.get("data", {}),
            )

            if "id" in event_dict:
                event._event_id = event_dict["id"]
            if "timestamp" in event_dict:
                event._timestamp = event_dict["timestamp"]

            return event

        except Exception as e:
            logger.error(f"Failed to deserialize JSON event: {e}")
            raise

    def serialize_message(self, message_type: str, data: Dict[str, Any]) -> bytes:
        """Serialize message as JSON."""
        try:
            message = {
                "type": message_type,
                "data": data,
            }
            json_data = json.dumps(message, indent=2)
            return json_data.encode("utf-8")

        except Exception as e:
            logger.error(f"Failed to serialize JSON message: {e}")
            raise

    def deserialize_message(self, data: bytes) -> Tuple[str, Dict[str, Any]]:
        """Deserialize JSON message."""
        try:
            json_data = data.decode("utf-8")
            message = json.loads(json_data)

            message_type = message.get("type", "unknown")
            message_data = message.get("data", {})

            return message_type, message_data

        except Exception as e:
            logger.error(f"Failed to deserialize JSON message: {e}")
            raise

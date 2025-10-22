#!/usr/bin/env python3
"""
Schema Mapper Implementation
Converts events between Python and universal schemas.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-16
"""

import logging
import time
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from ..game_events import GameEvent
from ..interfaces.i_event import EventPriority, IEvent
from ..interfaces.i_schema_mapper import (
    ISchemaMapper,
    ITypeConverter,
    SchemaConversionError,
    SchemaValidationError,
    UniversalEventSchema,
)

logger = logging.getLogger(__name__)


class TypeConverter(ITypeConverter):
    """Implementation for converting data types between languages."""

    def __init__(self):
        """Initialize type converter with default mappings."""
        self._type_mappings: Dict[str, str] = {
            "str": "string",
            "int": "number",
            "float": "number",
            "bool": "boolean",
            "dict": "object",
            "list": "array",
            "tuple": "array",
            "NoneType": "null",
            "datetime": "string",  # ISO format
            "uuid.UUID": "string",
            "Enum": "string",
        }

        self._converters: Dict[str, Callable[[Any], Any]] = {}

    def python_to_json_safe(self, value: Any) -> Any:
        """
        Convert Python value to JSON-safe representation.

        Args:
            value: Python value to convert

        Returns:
            JSON-safe value
        """
        if value is None:
            return None
        elif isinstance(value, (str, int, float, bool)):
            return value
        elif isinstance(value, dict):
            return {k: self.python_to_json_safe(v) for k, v in value.items()}
        elif isinstance(value, (list, tuple)):
            return [self.python_to_json_safe(item) for item in value]
        elif isinstance(value, Enum):
            return value.value
        elif hasattr(value, "isoformat"):  # datetime objects
            return value.isoformat()
        elif hasattr(value, "__dict__"):  # Custom objects
            return self.python_to_json_safe(value.__dict__)
        else:
            return str(value)

    def json_to_python_typed(self, value: Any, target_type: str) -> Any:
        """
        Convert JSON value to typed Python value.

        Args:
            value: JSON value
            target_type: Target Python type name

        Returns:
            Typed Python value
        """
        if value is None:
            return None

        # Use custom converter if available
        if target_type in self._converters:
            return self._converters[target_type](value)

        # Built-in type conversions
        if target_type == "str":
            return str(value)
        elif target_type == "int":
            return int(value)
        elif target_type == "float":
            return float(value)
        elif target_type == "bool":
            return bool(value)
        elif target_type in ("dict", "object"):
            return dict(value) if isinstance(value, dict) else value
        elif target_type in ("list", "array"):
            return list(value) if isinstance(value, list) else value
        else:
            return value

    def get_type_mapping(self, python_type: str) -> Optional[str]:
        """Get TypeScript type mapping for Python type."""
        return self._type_mappings.get(python_type)

    def register_type_mapping(
        self,
        python_type: str,
        typescript_type: str,
        converter_func: Optional[Callable[[Any], Any]] = None,
    ) -> bool:
        """Register a type mapping between Python and TypeScript."""
        try:
            self._type_mappings[python_type] = typescript_type
            if converter_func:
                self._converters[python_type] = converter_func

            logger.debug(f"Registered type mapping: {python_type} -> {typescript_type}")
            return True
        except Exception as e:
            logger.error(f"Failed to register type mapping: {e}")
            return False


class SchemaMapper(ISchemaMapper):
    """
    Implementation for mapping events between Python and universal schemas.
    """

    def __init__(self, type_converter: Optional[ITypeConverter] = None):
        """
        Initialize schema mapper.

        Args:
            type_converter: Type converter instance
        """
        self._type_converter = type_converter or TypeConverter()
        self._event_mappings: Dict[str, Dict[str, str]] = {}
        self._supported_types: List[str] = []

        # Register default event type mappings
        self._register_default_mappings()

        logger.info("SchemaMapper initialized")

    def _normalize_event_payload(self, payload: Any) -> Dict[str, Any]:
        """Flatten nested payload sections such as stats for transport."""
        if not isinstance(payload, dict):
            return payload

        normalized = dict(payload)
        stats_section = normalized.get("stats")
        if isinstance(stats_section, dict):
            for key, value in stats_section.items():
                normalized.setdefault(key, value)

        return normalized

    def _restore_nested_payload(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Restore nested payload sections that were flattened."""
        restored = dict(payload)
        stats_section = restored.get("stats")
        if isinstance(stats_section, dict):
            for key in stats_section:
                if key in restored and restored[key] == stats_section[key]:
                    del restored[key]

        return restored

    def python_to_universal(self, event: IEvent) -> UniversalEventSchema:
        """
        Convert a Python IEvent to universal schema.

        Args:
            event: Python event to convert

        Returns:
            Universal event schema

        Raises:
            SchemaConversionError: If conversion fails
        """
        try:
            # Convert priority enum to string
            priority_str = (
                event.priority.name
                if hasattr(event.priority, "name")
                else str(event.priority)
            )

            # Convert event data to JSON-safe format
            safe_data = self._type_converter.python_to_json_safe(event.data)
            normalized_data = self._normalize_event_payload(safe_data)

            # Build metadata
            metadata = {
                "schema_version": "1.0",
                "bridge_version": "1.0",
                "python_class": event.__class__.__name__,
                "conversion_timestamp": time.time(),
            }

            # Add original metadata if present
            if hasattr(event, "metadata") and event.metadata:
                original_metadata = self._type_converter.python_to_json_safe(
                    event.metadata.__dict__
                    if hasattr(event.metadata, "__dict__")
                    else event.metadata
                )
                metadata.update(original_metadata)

            # Get TypeScript interface mapping if available
            event_mapping = self._event_mappings.get(event.event_type, {})
            if event_mapping.get("typescript_interface"):
                metadata["typescript_interface"] = event_mapping["typescript_interface"]

            # Create universal schema
            universal_event = UniversalEventSchema(
                id=event.event_id,
                type=event.event_type,
                timestamp=event.timestamp,
                priority=priority_str,
                source=getattr(event, "source", None),
                target=getattr(event, "target", None),
                data=normalized_data,
                metadata=metadata,
            )

            # Validate the schema
            universal_event.validate()

            logger.debug(f"Converted Python event {event.event_id} to universal schema")
            return universal_event

        except Exception as e:
            raise SchemaConversionError(
                f"Failed to convert Python event to universal schema: {e}"
            )

    def universal_to_python(self, schema: UniversalEventSchema) -> IEvent:
        """
        Convert universal schema to Python IEvent.

        Args:
            schema: Universal event schema

        Returns:
            Python IEvent object

        Raises:
            SchemaConversionError: If conversion fails
        """
        try:
            # Validate schema first
            schema.validate()

            # Convert priority string to enum
            try:
                priority = EventPriority[schema.priority]
            except KeyError:
                priority = EventPriority.NORMAL
                logger.warning(f"Unknown priority '{schema.priority}', using NORMAL")

            payload = self._restore_nested_payload(schema.data)

            # Get event mapping
            event_mapping = self._event_mappings.get(schema.type, {})
            python_class = event_mapping.get("python_class", "GameEvent")

            # Create appropriate event instance
            if python_class == "GameEvent" or not event_mapping:
                # Create generic GameEvent
                event = GameEvent(
                    event_type=schema.type,
                    source=schema.source or "unknown",
                    data=payload,
                    priority=priority,
                )
            else:
                # Try to create specific event class
                try:
                    # This would need proper class loading in a real implementation
                    event = GameEvent(
                        event_type=schema.type,
                        source=schema.source or "unknown",
                        data=payload,
                        priority=priority,
                    )
                except Exception as e:
                    logger.warning(
                        f"Failed to create {python_class}, using GameEvent: {e}"
                    )
                    event = GameEvent(
                        event_type=schema.type,
                        source=schema.source or "unknown",
                        data=payload,
                        priority=priority,
                    )

            # Set additional properties
            event._event_id = schema.id
            event._timestamp = schema.timestamp

            # Restore metadata if present
            if schema.metadata:
                for key, value in schema.metadata.items():
                    if key not in [
                        "schema_version",
                        "bridge_version",
                        "python_class",
                        "typescript_interface",
                        "conversion_timestamp",
                    ]:
                        if hasattr(event.metadata, key):
                            setattr(event.metadata, key, value)

            logger.debug(f"Converted universal schema to Python event {event.event_id}")
            return event

        except SchemaValidationError:
            raise
        except Exception as e:
            raise SchemaConversionError(
                f"Failed to convert universal schema to Python event: {e}"
            )

    def validate_universal_schema(self, schema: UniversalEventSchema) -> bool:
        """
        Validate a universal event schema.

        Args:
            schema: Schema to validate

        Returns:
            True if schema is valid

        Raises:
            SchemaValidationError: If validation fails
        """
        return schema.validate()

    def get_supported_event_types(self) -> List[str]:
        """Get list of supported event types for conversion."""
        return self._supported_types.copy()

    def register_event_type_mapping(
        self,
        event_type: str,
        python_class: str,
        typescript_interface: Optional[str] = None,
    ) -> bool:
        """
        Register a mapping between event types and their implementations.

        Args:
            event_type: Event type string
            python_class: Fully qualified Python class name
            typescript_interface: TypeScript interface name (optional)

        Returns:
            True if mapping was registered successfully
        """
        try:
            mapping = {
                "python_class": python_class,
            }

            if typescript_interface:
                mapping["typescript_interface"] = typescript_interface

            self._event_mappings[event_type] = mapping

            if event_type not in self._supported_types:
                self._supported_types.append(event_type)

            logger.debug(f"Registered event type mapping: {event_type} -> {mapping}")
            return True

        except Exception as e:
            logger.error(f"Failed to register event type mapping: {e}")
            return False

    def get_event_type_mapping(self, event_type: str) -> Optional[Dict[str, str]]:
        """Get the language mappings for an event type."""
        return self._event_mappings.get(event_type)

    def to_universal(self, event: IEvent) -> Dict[str, Any]:
        """
        Convert a Python IEvent to universal schema dictionary.

        Convenience method that returns dict representation.

        Args:
            event: Python event to convert

        Returns:
            Universal event schema as dictionary

        Raises:
            SchemaConversionError: If conversion fails
        """
        universal_schema = self.python_to_universal(event)
        payload = universal_schema.to_dict()

        payload.setdefault("event_type", payload.get("type"))
        payload.setdefault("event_id", payload.get("id"))

        return payload

    def from_universal(self, data: Dict[str, Any]) -> IEvent:
        """
        Convert universal schema dictionary to Python IEvent.

        Convenience method that accepts dict representation.

        Args:
            data: Universal event schema as dictionary

        Returns:
            Python IEvent object

        Raises:
            SchemaConversionError: If conversion fails
        """
        universal_schema = UniversalEventSchema.from_dict(data)
        return self.universal_to_python(universal_schema)

    def _register_default_mappings(self):
        """Register default event type mappings."""
        # Character events
        self.register_event_type_mapping(
            "character.spawned", "CharacterEvent", "ICharacterSpawnedEvent"
        )
        self.register_event_type_mapping(
            "character.moved", "CharacterEvent", "ICharacterMovedEvent"
        )
        self.register_event_type_mapping(
            "character.ability_used", "CharacterEvent", "ICharacterAbilityUsedEvent"
        )
        self.register_event_type_mapping(
            "character.health_changed", "CharacterEvent", "ICharacterHealthChangedEvent"
        )

        # Puzzle events
        self.register_event_type_mapping(
            "puzzle.started", "PuzzleEvent", "IPuzzleStartedEvent"
        )
        self.register_event_type_mapping(
            "puzzle.completed", "PuzzleEvent", "IPuzzleCompletedEvent"
        )
        self.register_event_type_mapping(
            "puzzle.piece_moved", "PuzzleEvent", "IPuzzlePieceMovedEvent"
        )

        # Combat events
        self.register_event_type_mapping(
            "combat.started", "CombatEvent", "ICombatStartedEvent"
        )
        self.register_event_type_mapping(
            "combat.attack", "CombatEvent", "ICombatAttackEvent"
        )
        self.register_event_type_mapping(
            "combat.damage_dealt", "CombatEvent", "ICombatDamageDealtEvent"
        )

        # UI events
        self.register_event_type_mapping(
            "ui.button_clicked", "UIEvent", "IUIButtonClickedEvent"
        )
        self.register_event_type_mapping(
            "ui.menu_opened", "UIEvent", "IUIMenuOpenedEvent"
        )

        # System events
        self.register_event_type_mapping(
            "game.started", "GameEvent", "IGameStartedEvent"
        )
        self.register_event_type_mapping("game.paused", "GameEvent", "IGamePausedEvent")

        logger.info("Registered default event type mappings")

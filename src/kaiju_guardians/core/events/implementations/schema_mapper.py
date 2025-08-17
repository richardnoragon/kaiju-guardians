#!/usr/bin/env python3
"""
Schema Mapper Implementation
Concrete implementation for mapping events between different language schemas.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-17
"""

import logging
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Type
from uuid import UUID

from ..game_events import (
    AudioEvent,
    CharacterEvent,
    CombatEvent,
    EventTypes,
    GameEvent,
    PuzzleEvent,
    UIEvent,
)
from ..interfaces.i_event import EventPriority, IEvent
from ..interfaces.i_schema_mapper import (
    IEventSchemaRegistry,
    ISchemaMapper,
    ITypeConverter,
    SchemaConversionError,
    SchemaLanguage,
    SchemaValidationError,
    UniversalEventSchema,
)

logger = logging.getLogger(__name__)


class TypeConverter(ITypeConverter):
    """Type converter for Python and JSON/TypeScript."""

    def __init__(self) -> None:
        """Initialize type converter with mappings."""
        # Python type to TypeScript type mappings
        self._type_mappings = {
            "str": "string",
            "int": "number",
            "float": "number",
            "bool": "boolean",
            "list": "Array",
            "dict": "Record<string, any>",
            "NoneType": "null",
            "datetime": "string",  # ISO string
            "UUID": "string",
            "bytes": "string",  # Base64 encoded
        }

        # Custom converter functions
        self._converter_functions: Dict[str, Callable[[Any], Any]] = {
            "datetime": lambda dt: dt.isoformat() if dt else None,
            "UUID": lambda uuid_obj: str(uuid_obj) if uuid_obj else None,
            "bytes": lambda b: (b.decode("utf-8") if isinstance(b, bytes) else str(b)),
        }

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

        value_type = type(value).__name__

        # Use custom converter if available
        if value_type in self._converter_functions:
            return self._converter_functions[value_type](value)

        # Handle basic types
        if isinstance(value, (str, int, float, bool)):
            return value

        # Handle datetime objects
        if isinstance(value, datetime):
            return value.isoformat()

        # Handle UUID objects
        if isinstance(value, UUID):
            return str(value)

        # Handle lists
        if isinstance(value, (list, tuple)):
            return [self.python_to_json_safe(item) for item in value]

        # Handle dictionaries
        if isinstance(value, dict):
            return {
                str(key): self.python_to_json_safe(val) for key, val in value.items()
            }

        # Handle objects with __dict__
        if hasattr(value, "__dict__"):
            return {
                key: self.python_to_json_safe(val)
                for key, val in value.__dict__.items()
                if not key.startswith("_")
            }

        # Handle objects with to_dict method
        if hasattr(value, "to_dict"):
            return self.python_to_json_safe(value.to_dict())

        # Fallback to string representation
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

        # Basic type conversions
        if target_type == "str":
            return str(value)
        elif target_type == "int":
            # Handle potential float to int conversion
            return int(float(value))
        elif target_type == "float":
            return float(value)
        elif target_type == "bool":
            if isinstance(value, bool):
                return value
            if isinstance(value, str):
                return value.lower() in ("true", "1", "yes", "on")
            return bool(value)
        elif target_type == "datetime":
            if isinstance(value, str):
                try:
                    return datetime.fromisoformat(value.replace("Z", "+00:00"))
                except ValueError:
                    return datetime.fromtimestamp(float(value))
            return datetime.fromtimestamp(float(value))
        elif target_type == "UUID":
            return UUID(str(value))

        # Collection types
        if target_type == "list" and isinstance(value, list):
            return value
        elif target_type == "dict" and isinstance(value, dict):
            return value

        # Return as-is for unknown types
        return value

    def get_type_mapping(self, python_type: str) -> Optional[str]:
        """
        Get TypeScript type mapping for Python type.

        Args:
            python_type: Python type name

        Returns:
            TypeScript type name or None if no mapping
        """
        return self._type_mappings.get(python_type)

    def register_type_mapping(
        self,
        python_type: str,
        typescript_type: str,
        converter_func: Optional[Callable[[Any], Any]] = None,
    ) -> bool:
        """
        Register a type mapping between Python and TypeScript.

        Args:
            python_type: Python type name
            typescript_type: TypeScript type name
            converter_func: Optional custom converter function

        Returns:
            True if mapping was registered successfully
        """
        try:
            self._type_mappings[python_type] = typescript_type

            if converter_func:
                self._converter_functions[python_type] = converter_func

            logger.debug(f"Registered type mapping: {python_type} -> {typescript_type}")
            return True
        except Exception as e:
            logger.error(f"Failed to register type mapping: {e}")
            return False


class EventSchemaRegistry(IEventSchemaRegistry):
    """Registry for managing event schema definitions."""

    def __init__(self) -> None:
        """Initialize event schema registry."""
        self._schemas: Dict[str, Dict[SchemaLanguage, Dict[str, Any]]] = {}

    def register_schema(
        self,
        event_type: str,
        schema_definition: Dict[str, Any],
        language: SchemaLanguage,
    ) -> bool:
        """
        Register an event schema definition.

        Args:
            event_type: Event type identifier
            schema_definition: Schema definition (JSON Schema format)
            language: Target language for the schema

        Returns:
            True if schema was registered successfully
        """
        try:
            if event_type not in self._schemas:
                self._schemas[event_type] = {}

            self._schemas[event_type][language] = schema_definition
            logger.debug(f"Registered schema for {event_type} in {language.value}")
            return True
        except Exception as e:
            logger.error(f"Failed to register schema for {event_type}: {e}")
            return False

    def get_schema(
        self, event_type: str, language: SchemaLanguage
    ) -> Optional[Dict[str, Any]]:
        """
        Get schema definition for an event type and language.

        Args:
            event_type: Event type to lookup
            language: Target language

        Returns:
            Schema definition or None if not found
        """
        return self._schemas.get(event_type, {}).get(language)

    def validate_event_against_schema(
        self,
        event_data: Dict[str, Any],
        event_type: str,
        language: SchemaLanguage,
    ) -> bool:
        """
        Validate event data against registered schema.

        Args:
            event_data: Event data to validate
            event_type: Event type
            language: Schema language

        Returns:
            True if validation passes

        Raises:
            SchemaValidationError: If validation fails
        """
        schema = self.get_schema(event_type, language)
        if not schema:
            raise SchemaValidationError(
                f"No schema found for {event_type} in {language.value}"
            )

        # Basic validation - check required fields
        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in event_data:
                raise SchemaValidationError(f"Missing required field: {field}")

        # Validate field types
        properties = schema.get("properties", {})
        for field, value in event_data.items():
            if field in properties:
                expected_type = properties[field].get("type")
                if expected_type:
                    actual_type = type(value).__name__
                    if not self._is_compatible_type(actual_type, expected_type):
                        raise SchemaValidationError(
                            f"Field {field} has type {actual_type}, "
                            f"expected {expected_type}"
                        )

        return True

    def get_all_schemas(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        """
        Get all registered schemas.

        Returns:
            Dictionary mapping event_type -> language -> schema_definition
        """
        result = {}
        for event_type, language_schemas in self._schemas.items():
            result[event_type] = {}
            for language, schema in language_schemas.items():
                result[event_type][language.value] = schema
        return result

    def _is_compatible_type(self, actual_type: str, expected_type: str) -> bool:
        """Check if actual type is compatible with expected type."""
        type_compatibility = {
            "str": ["string"],
            "int": ["number", "integer"],
            "float": ["number"],
            "bool": ["boolean"],
            "list": ["array"],
            "dict": ["object"],
            "NoneType": ["null"],
        }

        compatible_types = type_compatibility.get(actual_type, [])
        return expected_type in compatible_types or actual_type == expected_type


class SchemaMapper(ISchemaMapper):
    """Concrete implementation of schema mapper for cross-language conversion."""

    def __init__(self, type_converter: Optional[ITypeConverter] = None):
        """
        Initialize schema mapper.

        Args:
            type_converter: Type converter instance (uses default if None)
        """
        self._type_converter = type_converter or TypeConverter()
        self._event_registry = EventSchemaRegistry()

        # Event type mappings: event_type -> {'python_class': str,
        # 'typescript_interface': str}
        self._event_type_mappings: Dict[str, Dict[str, str]] = {}

        # Event class registry: class_name -> class_type
        self._event_classes: Dict[str, Type[IEvent]] = {}

        # Initialize default event mappings
        self._initialize_default_mappings()

    def _initialize_default_mappings(self) -> None:
        """Initialize default event type mappings."""
        # Register base event classes for each category
        self._register_event_class("CharacterEvent", CharacterEvent, "ICharacterEvent")
        self._register_event_class("PuzzleEvent", PuzzleEvent, "IPuzzleEvent")
        self._register_event_class("CombatEvent", CombatEvent, "ICombatEvent")
        self._register_event_class("UIEvent", UIEvent, "IUIEvent")
        self._register_event_class("AudioEvent", AudioEvent, "IAudioEvent")
        self._register_event_class("GameEvent", GameEvent, "IGameEvent")

        # Register event type mappings for common event types
        event_type_mappings = [
            (EventTypes.CHARACTER_MOVED, "CharacterEvent", "ICharacterEvent"),
            (
                EventTypes.CHARACTER_ABILITY_USED,
                "CharacterEvent",
                "ICharacterEvent",
            ),
            (
                EventTypes.CHARACTER_HEALTH_CHANGED,
                "CharacterEvent",
                "ICharacterEvent",
            ),
            (EventTypes.PUZZLE_STARTED, "PuzzleEvent", "IPuzzleEvent"),
            (EventTypes.PUZZLE_COMPLETED, "PuzzleEvent", "IPuzzleEvent"),
            (EventTypes.PUZZLE_FAILED, "PuzzleEvent", "IPuzzleEvent"),
            (EventTypes.COMBAT_STARTED, "CombatEvent", "ICombatEvent"),
            (EventTypes.COMBAT_ENDED, "CombatEvent", "ICombatEvent"),
            (EventTypes.COMBAT_DAMAGE_DEALT, "CombatEvent", "ICombatEvent"),
            (EventTypes.UI_BUTTON_CLICKED, "UIEvent", "IUIEvent"),
            (EventTypes.UI_MENU_OPENED, "UIEvent", "IUIEvent"),
            (EventTypes.AUDIO_PLAY, "AudioEvent", "IAudioEvent"),
            (EventTypes.AUDIO_STOP, "AudioEvent", "IAudioEvent"),
        ]

        for event_type, python_class, ts_interface in event_type_mappings:
            self.register_event_type_mapping(event_type, python_class, ts_interface)

    def _register_event_class(
        self,
        event_type: str,
        event_class: Type[IEvent],
        typescript_interface: str,
    ) -> None:
        """Register an event class with type mappings."""
        self._event_classes[event_type] = event_class
        self._event_type_mappings[event_type] = {
            "python_class": f"{event_class.__module__}.{event_class.__name__}",
            "typescript_interface": typescript_interface,
        }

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
            # Extract event data
            event_data = {}

            # Get all attributes from the event
            for attr_name in dir(event):
                if not attr_name.startswith("_") and not callable(
                    getattr(event, attr_name)
                ):
                    attr_value = getattr(event, attr_name)
                    event_data[attr_name] = self._type_converter.python_to_json_safe(
                        attr_value
                    )

            # Remove standard IEvent properties to avoid duplication
            standard_props = {
                "event_id",
                "event_type",
                "timestamp",
                "priority",
                "source",
                "processed_at",
                "processing_errors",
            }
            event_specific_data = {
                k: v for k, v in event_data.items() if k not in standard_props
            }

            # Create universal schema
            universal_event = UniversalEventSchema(
                id=event.event_id,
                type=event.event_type,
                timestamp=event.timestamp,
                priority=event.priority.name,
                source=getattr(event, "source", None),
                target=None,  # Will be set by bridge
                data=event_specific_data,
                metadata={
                    "python_class": (
                        f"{event.__class__.__module__}." f"{event.__class__.__name__}"
                    ),
                    "conversion_timestamp": time.time(),
                    "schema_version": "1.0",
                },
            )

            # Validate the universal schema
            universal_event.validate()

            logger.debug(f"Converted Python event {event.event_id} to universal schema")
            return universal_event

        except Exception as e:
            error_msg = f"Failed to convert Python event to universal schema: {e}"
            logger.error(error_msg)
            raise SchemaConversionError(error_msg) from e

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
            # Validate the universal schema
            schema.validate()

            # Get event class for this event type
            event_type = schema.type
            event_class = self._get_event_class_for_type(event_type)

            if not event_class:
                error_msg = f"Unknown event type: {event_type}"
                raise SchemaConversionError(error_msg)

            # Convert priority back to EventPriority enum
            try:
                priority = EventPriority[schema.priority]
            except (KeyError, ValueError):
                priority = EventPriority.NORMAL

            # Prepare event data based on event class type
            if issubclass(event_class, CharacterEvent):
                # For CharacterEvent, we need character_id and optionally other data
                character_id = schema.data.get("character_id", "unknown")
                event = event_class(
                    event_type=event_type,
                    character_id=character_id,
                    source=schema.source or "bridge",
                    data=schema.data,
                    priority=priority,
                )
            elif issubclass(event_class, PuzzleEvent):
                # For PuzzleEvent, we need puzzle_id
                puzzle_id = schema.data.get("puzzle_id", "unknown")
                event = event_class(
                    event_type=event_type,
                    puzzle_id=puzzle_id,
                    source=schema.source or "bridge",
                    data=schema.data,
                    priority=priority,
                )
            elif issubclass(event_class, CombatEvent):
                # For CombatEvent, we need attacker_id
                attacker_id = schema.data.get("attacker_id", "unknown")
                target_id = schema.data.get("target_id")
                event = event_class(
                    event_type=event_type,
                    attacker_id=attacker_id,
                    target_id=target_id,
                    source=schema.source or "bridge",
                    data=schema.data,
                    priority=priority,
                )
            elif issubclass(event_class, UIEvent):
                # For UIEvent, we need ui_element
                ui_element = schema.data.get("ui_element", "unknown")
                event = event_class(
                    event_type=event_type,
                    ui_element=ui_element,
                    source=schema.source or "bridge",
                    data=schema.data,
                    priority=priority,
                )
            elif issubclass(event_class, AudioEvent):
                # For AudioEvent, we need audio_id
                audio_id = schema.data.get("audio_id", "unknown")
                event = event_class(
                    event_type=event_type,
                    audio_id=audio_id,
                    source=schema.source or "bridge",
                    data=schema.data,
                    priority=priority,
                )
            else:
                # For GameEvent, basic initialization
                event = event_class(
                    event_type=event_type,
                    source=schema.source or "bridge",
                    data=schema.data,
                    priority=priority,
                )

            # Set the event ID and timestamp from schema
            event._event_id = schema.id
            event._timestamp = schema.timestamp

            logger.debug(f"Converted universal schema to Python event {event.event_id}")
            return event

        except Exception as e:
            error_msg = f"Failed to convert universal schema to Python event: {e}"
            logger.error(error_msg)
            raise SchemaConversionError(error_msg) from e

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
        """
        Get list of supported event types for conversion.

        Returns:
            List of supported event type strings
        """
        return list(self._event_type_mappings.keys())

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
                "typescript_interface": (typescript_interface or f"I{event_type}Event"),
            }
            self._event_type_mappings[event_type] = mapping
            logger.debug(f"Registered event type mapping: {event_type}")
            return True
        except Exception as e:
            logger.error(f"Failed to register event type mapping: {e}")
            return False

    def _get_event_class_for_type(self, event_type: str) -> Optional[Type[IEvent]]:
        """
        Get appropriate event class for an event type.

        Args:
            event_type: Event type string

        Returns:
            Event class or None if not found
        """
        # Check if we have a direct mapping
        if event_type in self._event_classes:
            return self._event_classes[event_type]

        # Try to determine class based on event type prefix
        if event_type.startswith("character."):
            return CharacterEvent
        elif event_type.startswith("puzzle."):
            return PuzzleEvent
        elif event_type.startswith("combat."):
            return CombatEvent
        elif event_type.startswith("ui."):
            return UIEvent
        elif event_type.startswith("audio."):
            return AudioEvent
        else:
            return GameEvent

    def get_event_type_mapping(self, event_type: str) -> Optional[Dict[str, str]]:
        """
        Get the language mappings for an event type.

        Args:
            event_type: Event type to lookup

        Returns:
            Dictionary with language mappings or None if not found
        """
        return self._event_type_mappings.get(event_type)

    def get_event_registry(self) -> IEventSchemaRegistry:
        """Get the event schema registry."""
        return self._event_registry

    def get_type_converter(self) -> ITypeConverter:
        """Get the type converter."""
        return self._type_converter

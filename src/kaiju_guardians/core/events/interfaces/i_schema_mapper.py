#!/usr/bin/env python3
"""
Schema Mapper Interface
Interface for mapping events between different language schemas.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-16
"""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from .i_event import IEvent


class SchemaLanguage(Enum):
    """Supported schema languages."""

    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    JSON = "json"


class SchemaValidationError(Exception):
    """Raised when schema validation fails."""

    pass


class SchemaConversionError(Exception):
    """Raised when schema conversion fails."""

    pass


class UniversalEventSchema:
    """
    Universal event schema for cross-language compatibility.
    """

    def __init__(
        self,
        id: str,
        type: str,
        timestamp: float,
        priority: str,
        source: Optional[str] = None,
        target: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ):
        """
        Initialize universal event schema.

        Args:
            id: Unique event identifier
            type: Event type string
            timestamp: Event timestamp (Unix timestamp)
            priority: Event priority ('CRITICAL', 'HIGH', 'NORMAL', 'LOW')
            source: Source component identifier
            target: Target component identifier
            data: Event-specific data payload
            metadata: Additional metadata
        """
        self.id = id
        self.type = type
        self.timestamp = timestamp
        self.priority = priority
        self.source = source
        self.target = target
        self.data = data or {}
        self.metadata = metadata or {}

        # Add schema versioning
        self.metadata.setdefault("schema_version", "1.0")
        self.metadata.setdefault("bridge_version", "1.0")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "id": self.id,
            "type": self.type,
            "timestamp": self.timestamp,
            "priority": self.priority,
            "source": self.source,
            "target": self.target,
            "data": self.data,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UniversalEventSchema":
        """Create from dictionary representation."""
        identifier = data.get("id") or data.get("event_id") or data.get("eventId")
        if identifier is None:
            raise KeyError("id")

        event_type = data.get("type") or data.get("event_type") or data.get("eventType")
        if event_type is None:
            raise KeyError("type")

        timestamp = data.get("timestamp") or data.get("time") or data.get("created_at")
        if timestamp is None:
            raise KeyError("timestamp")

        priority_value = data.get("priority") or data.get("priority_level")
        if isinstance(priority_value, str):
            priority_value = priority_value.upper()
        elif isinstance(priority_value, Enum):
            priority_value = priority_value.name
        elif priority_value is None:
            priority_value = "NORMAL"

        return cls(
            id=identifier,
            type=event_type,
            timestamp=timestamp,
            priority=priority_value,
            source=data.get("source") or data.get("origin"),
            target=data.get("target") or data.get("destination"),
            data=data.get("data", {}),
            metadata=data.get("metadata", {}),
        )

    def validate(self) -> bool:
        """
        Validate the universal event schema.

        Returns:
            True if schema is valid

        Raises:
            SchemaValidationError: If validation fails
        """
        errors = []

        if not self.id or not isinstance(self.id, str):
            errors.append("Event ID must be a non-empty string")

        if not self.type or not isinstance(self.type, str):
            errors.append("Event type must be a non-empty string")

        if not isinstance(self.timestamp, (int, float)) or self.timestamp <= 0:
            errors.append("Timestamp must be a positive number")

        valid_priorities = ["CRITICAL", "HIGH", "NORMAL", "LOW"]
        if self.priority not in valid_priorities:
            errors.append(f"Priority must be one of: {valid_priorities}")

        if not isinstance(self.data, dict):
            errors.append("Data must be a dictionary")

        if not isinstance(self.metadata, dict):
            errors.append("Metadata must be a dictionary")

        if errors:
            raise SchemaValidationError(f"Schema validation failed: {errors}")

        return True


class ISchemaMapper(ABC):
    """
    Interface for mapping events between different language schemas.

    Handles conversion between Python IEvent objects and universal
    schemas that can be transmitted across language boundaries.
    """

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def get_supported_event_types(self) -> List[str]:
        """
        Get list of supported event types for conversion.

        Returns:
            List of supported event type strings
        """
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def get_event_type_mapping(self, event_type: str) -> Optional[Dict[str, str]]:
        """
        Get the language mappings for an event type.

        Args:
            event_type: Event type to lookup

        Returns:
            Dictionary with language mappings or None if not found
        """
        pass


class ITypeConverter(ABC):
    """Interface for converting data types between languages."""

    @abstractmethod
    def python_to_json_safe(self, value: Any) -> Any:
        """
        Convert Python value to JSON-safe representation.

        Args:
            value: Python value to convert

        Returns:
            JSON-safe value
        """
        pass

    @abstractmethod
    def json_to_python_typed(self, value: Any, target_type: str) -> Any:
        """
        Convert JSON value to typed Python value.

        Args:
            value: JSON value
            target_type: Target Python type name

        Returns:
            Typed Python value
        """
        pass

    @abstractmethod
    def get_type_mapping(self, python_type: str) -> Optional[str]:
        """
        Get TypeScript type mapping for Python type.

        Args:
            python_type: Python type name

        Returns:
            TypeScript type name or None if no mapping
        """
        pass

    @abstractmethod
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
        pass


class IEventSchemaRegistry(ABC):
    """Interface for managing event schema registrations."""

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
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
        pass

    @abstractmethod
    def get_all_schemas(self) -> Dict[str, Dict[str, Dict[str, Any]]]:
        """
        Get all registered schemas.

        Returns:
            Dictionary mapping event_type -> language -> schema_definition
        """
        pass

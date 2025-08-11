#!/usr/bin/env python3
"""
State Serializer Interface
Interface for state serialization operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from enum import Enum


class SerializationFormat(Enum):
    """Supported serialization formats."""

    JSON = "json"
    BINARY = "binary"
    COMPRESSED_JSON = "compressed_json"
    COMPRESSED_BINARY = "compressed_binary"
    MSGPACK = "msgpack"
    PICKLE = "pickle"


class IStateSerializer(ABC):
    """Interface for state serialization operations."""

    @abstractmethod
    async def serialize(
        self,
        state_data: Dict[str, Any],
        format: SerializationFormat = SerializationFormat.JSON,
    ) -> bytes:
        """
        Serialize state data to bytes.

        Args:
            state_data: State data dictionary to serialize
            format: Serialization format to use

        Returns:
            Serialized data as bytes

        Raises:
            StateSerializationException: If serialization fails
        """
        pass

    @abstractmethod
    async def deserialize(
        self, data: bytes, format: SerializationFormat = SerializationFormat.JSON
    ) -> Dict[str, Any]:
        """
        Deserialize bytes to state data.

        Args:
            data: Serialized data as bytes
            format: Serialization format used

        Returns:
            Deserialized state data dictionary

        Raises:
            StateSerializationException: If deserialization fails
        """
        pass

    @abstractmethod
    def get_supported_formats(self) -> List[SerializationFormat]:
        """
        Get list of supported serialization formats.

        Returns:
            List of supported formats
        """
        pass

    @abstractmethod
    async def validate_format(self, data: bytes, format: SerializationFormat) -> bool:
        """
        Validate that data matches the specified format.

        Args:
            data: Data to validate
            format: Expected format

        Returns:
            True if data matches format, False otherwise
        """
        pass

    @abstractmethod
    def detect_format(self, data: bytes) -> SerializationFormat:
        """
        Detect the serialization format of data.

        Args:
            data: Data to analyze

        Returns:
            Detected format

        Raises:
            StateSerializationException: If format cannot be detected
        """
        pass

    @abstractmethod
    def get_format_info(self, format: SerializationFormat) -> Dict[str, Any]:
        """
        Get information about a serialization format.

        Args:
            format: Format to get info for

        Returns:
            Dictionary with format information
        """
        pass

    @abstractmethod
    async def estimate_size(
        self, state_data: Dict[str, Any], format: SerializationFormat
    ) -> int:
        """
        Estimate the serialized size without actually serializing.

        Args:
            state_data: State data to estimate size for
            format: Serialization format

        Returns:
            Estimated size in bytes
        """
        pass

    @abstractmethod
    def get_compression_ratio(self, original_size: int, compressed_size: int) -> float:
        """
        Calculate compression ratio.

        Args:
            original_size: Original data size
            compressed_size: Compressed data size

        Returns:
            Compression ratio (0.0 to 1.0)
        """
        pass

    @abstractmethod
    def get_serialization_statistics(self) -> Dict[str, Any]:
        """
        Get serialization performance statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    # Properties
    @property
    @abstractmethod
    def default_format(self) -> SerializationFormat:
        """Get the default serialization format."""
        pass

    @property
    @abstractmethod
    def supports_compression(self) -> bool:
        """Check if compression is supported."""
        pass

    @property
    @abstractmethod
    def supports_streaming(self) -> bool:
        """Check if streaming serialization is supported."""
        pass

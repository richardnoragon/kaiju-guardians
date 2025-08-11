#!/usr/bin/env python3
"""
State Serializer Implementation
Concrete implementation of state serialization operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import json
import pickle
import gzip
import time
import logging
from typing import Dict, Any, List
from dataclasses import asdict

from ..interfaces.i_state_serializer import IStateSerializer, SerializationFormat
from ..exceptions.state_exceptions import StateSerializationException
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@injectable
class StateSerializer(IStateSerializer):
    """
    Concrete implementation of state serialization.

    Supports multiple serialization formats including JSON, Binary,
    and compressed variants with performance optimization.
    """

    def __init__(self):
        """Initialize the state serializer."""
        self._default_format = SerializationFormat.JSON
        self._supports_compression = True
        self._supports_streaming = False

        # Performance statistics
        self._serialization_count = 0
        self._deserialization_count = 0
        self._total_serialize_time = 0.0
        self._total_deserialize_time = 0.0
        self._total_bytes_serialized = 0
        self._total_bytes_deserialized = 0

        logger.debug("StateSerializer initialized")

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
        start_time = time.perf_counter()

        try:
            # Prepare data for serialization
            serializable_data = self._prepare_for_serialization(state_data)

            # Serialize based on format
            if format == SerializationFormat.JSON:
                result = self._serialize_json(serializable_data)
            elif format == SerializationFormat.BINARY:
                result = self._serialize_binary(serializable_data)
            elif format == SerializationFormat.COMPRESSED_JSON:
                json_data = self._serialize_json(serializable_data)
                result = self._compress_data(json_data)
            elif format == SerializationFormat.COMPRESSED_BINARY:
                binary_data = self._serialize_binary(serializable_data)
                result = self._compress_data(binary_data)
            elif format == SerializationFormat.PICKLE:
                result = self._serialize_pickle(serializable_data)
            else:
                raise StateSerializationException(
                    "serialize", format.value, f"Unsupported format: {format.value}"
                )

            # Update statistics
            serialize_time = (time.perf_counter() - start_time) * 1000
            self._serialization_count += 1
            self._total_serialize_time += serialize_time
            self._total_bytes_serialized += len(result)

            logger.debug(
                f"Serialized {len(state_data)} fields to {len(result)} bytes "
                f"using {format.value} in {serialize_time:.2f}ms"
            )

            return result

        except Exception as e:
            serialize_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Serialization failed after {serialize_time:.2f}ms: {e}")
            raise StateSerializationException(
                "serialize", format.value, str(e), len(str(state_data))
            )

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
        start_time = time.perf_counter()

        try:
            # Deserialize based on format
            if format == SerializationFormat.JSON:
                result = self._deserialize_json(data)
            elif format == SerializationFormat.BINARY:
                result = self._deserialize_binary(data)
            elif format == SerializationFormat.COMPRESSED_JSON:
                decompressed_data = self._decompress_data(data)
                result = self._deserialize_json(decompressed_data)
            elif format == SerializationFormat.COMPRESSED_BINARY:
                decompressed_data = self._decompress_data(data)
                result = self._deserialize_binary(decompressed_data)
            elif format == SerializationFormat.PICKLE:
                result = self._deserialize_pickle(data)
            else:
                raise StateSerializationException(
                    "deserialize", format.value, f"Unsupported format: {format.value}"
                )

            # Post-process deserialized data
            processed_result = self._process_after_deserialization(result)

            # Update statistics
            deserialize_time = (time.perf_counter() - start_time) * 1000
            self._deserialization_count += 1
            self._total_deserialize_time += deserialize_time
            self._total_bytes_deserialized += len(data)

            logger.debug(
                f"Deserialized {len(data)} bytes to {len(processed_result)} fields "
                f"using {format.value} in {deserialize_time:.2f}ms"
            )

            return processed_result

        except Exception as e:
            deserialize_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Deserialization failed after {deserialize_time:.2f}ms: {e}")
            raise StateSerializationException(
                "deserialize", format.value, str(e), len(data)
            )

    def get_supported_formats(self) -> List[SerializationFormat]:
        """
        Get list of supported serialization formats.

        Returns:
            List of supported formats
        """
        return [
            SerializationFormat.JSON,
            SerializationFormat.BINARY,
            SerializationFormat.COMPRESSED_JSON,
            SerializationFormat.COMPRESSED_BINARY,
            SerializationFormat.PICKLE,
        ]

    async def validate_format(self, data: bytes, format: SerializationFormat) -> bool:
        """
        Validate that data matches the specified format.

        Args:
            data: Data to validate
            format: Expected format

        Returns:
            True if data matches format, False otherwise
        """
        try:
            await self.deserialize(data, format)
            return True
        except StateSerializationException:
            return False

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
        # Try to detect based on data characteristics
        if len(data) == 0:
            raise StateSerializationException(
                "detect_format", "unknown", "Empty data cannot be analyzed"
            )

        # Check for compressed data (starts with gzip magic number)
        if data[:2] == b"\x1f\x8b":
            # Try to decompress and detect inner format
            try:
                decompressed = self._decompress_data(data)
                inner_format = self.detect_format(decompressed)
                if inner_format == SerializationFormat.JSON:
                    return SerializationFormat.COMPRESSED_JSON
                elif inner_format == SerializationFormat.BINARY:
                    return SerializationFormat.COMPRESSED_BINARY
            except:
                pass

        # Check for JSON (starts with { or [)
        if data[0:1] in [b"{", b"["]:
            return SerializationFormat.JSON

        # Check for pickle (starts with pickle protocol)
        if data[0:1] in [b"\x80", b"\x81", b"\x82", b"\x83", b"\x84"]:
            return SerializationFormat.PICKLE

        # Default to binary
        return SerializationFormat.BINARY

    def get_format_info(self, format: SerializationFormat) -> Dict[str, Any]:
        """
        Get information about a serialization format.

        Args:
            format: Format to get info for

        Returns:
            Dictionary with format information
        """
        format_info = {
            SerializationFormat.JSON: {
                "name": "JSON",
                "description": "Human-readable JSON format",
                "compression": False,
                "speed": "medium",
                "size": "large",
                "human_readable": True,
            },
            SerializationFormat.BINARY: {
                "name": "Binary",
                "description": "Compact binary format using pickle",
                "compression": False,
                "speed": "fast",
                "size": "medium",
                "human_readable": False,
            },
            SerializationFormat.COMPRESSED_JSON: {
                "name": "Compressed JSON",
                "description": "GZIP compressed JSON format",
                "compression": True,
                "speed": "slow",
                "size": "small",
                "human_readable": False,
            },
            SerializationFormat.COMPRESSED_BINARY: {
                "name": "Compressed Binary",
                "description": "GZIP compressed binary format",
                "compression": True,
                "speed": "medium",
                "size": "smallest",
                "human_readable": False,
            },
            SerializationFormat.PICKLE: {
                "name": "Pickle",
                "description": "Python pickle format",
                "compression": False,
                "speed": "fastest",
                "size": "medium",
                "human_readable": False,
            },
        }

        return format_info.get(
            format, {"name": "Unknown", "description": "Unknown format"}
        )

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
        # For accurate estimation, we need to serialize a sample
        # This is a simplified estimation based on data structure

        if format in [SerializationFormat.JSON, SerializationFormat.COMPRESSED_JSON]:
            # JSON estimation based on string representation
            json_str = json.dumps(state_data, default=str)
            base_size = len(json_str.encode("utf-8"))
        else:
            # Binary estimation based on pickle
            base_size = len(pickle.dumps(state_data))

        # Apply compression ratio estimation
        if format in [
            SerializationFormat.COMPRESSED_JSON,
            SerializationFormat.COMPRESSED_BINARY,
        ]:
            # Typical compression ratio for game state data
            return int(base_size * 0.3)  # ~70% compression

        return base_size

    def get_compression_ratio(self, original_size: int, compressed_size: int) -> float:
        """
        Calculate compression ratio.

        Args:
            original_size: Original data size
            compressed_size: Compressed data size

        Returns:
            Compression ratio (0.0 to 1.0)
        """
        if original_size == 0:
            return 0.0
        return 1.0 - (compressed_size / original_size)

    def get_serialization_statistics(self) -> Dict[str, Any]:
        """
        Get serialization performance statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_serialize_time = (
            self._total_serialize_time / self._serialization_count
            if self._serialization_count > 0
            else 0.0
        )
        avg_deserialize_time = (
            self._total_deserialize_time / self._deserialization_count
            if self._deserialization_count > 0
            else 0.0
        )

        return {
            "serialization_count": self._serialization_count,
            "deserialization_count": self._deserialization_count,
            "total_serialize_time_ms": self._total_serialize_time,
            "total_deserialize_time_ms": self._total_deserialize_time,
            "avg_serialize_time_ms": avg_serialize_time,
            "avg_deserialize_time_ms": avg_deserialize_time,
            "total_bytes_serialized": self._total_bytes_serialized,
            "total_bytes_deserialized": self._total_bytes_deserialized,
            "supported_formats": [f.value for f in self.get_supported_formats()],
        }

    # Properties
    @property
    def default_format(self) -> SerializationFormat:
        """Get the default serialization format."""
        return self._default_format

    @property
    def supports_compression(self) -> bool:
        """Check if compression is supported."""
        return self._supports_compression

    @property
    def supports_streaming(self) -> bool:
        """Check if streaming serialization is supported."""
        return self._supports_streaming

    # Private helper methods
    def _prepare_for_serialization(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Prepare data for serialization by converting complex types."""
        result = {}

        for key, value in data.items():
            if hasattr(value, "__dict__"):
                # Convert dataclass or object to dict
                if hasattr(value, "__dataclass_fields__"):
                    result[key] = asdict(value)
                else:
                    result[key] = value.__dict__
            elif isinstance(value, (list, tuple)):
                result[key] = [
                    asdict(item) if hasattr(item, "__dataclass_fields__") else item
                    for item in value
                ]
            elif isinstance(value, dict):
                result[key] = self._prepare_for_serialization(value)
            else:
                result[key] = value

        return result

    def _process_after_deserialization(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Process data after deserialization to restore complex types."""
        # For now, return as-is. In a full implementation, this would
        # reconstruct dataclass instances and other complex types
        return data

    def _serialize_json(self, data: Dict[str, Any]) -> bytes:
        """Serialize data to JSON bytes."""
        json_str = json.dumps(data, default=str, separators=(",", ":"))
        return json_str.encode("utf-8")

    def _deserialize_json(self, data: bytes) -> Dict[str, Any]:
        """Deserialize JSON bytes to data."""
        json_str = data.decode("utf-8")
        return json.loads(json_str)

    def _serialize_binary(self, data: Dict[str, Any]) -> bytes:
        """Serialize data to binary bytes using pickle."""
        return pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL)

    def _deserialize_binary(self, data: bytes) -> Dict[str, Any]:
        """Deserialize binary bytes to data using pickle."""
        return pickle.loads(data)

    def _serialize_pickle(self, data: Dict[str, Any]) -> bytes:
        """Serialize data using pickle."""
        return pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL)

    def _deserialize_pickle(self, data: bytes) -> Dict[str, Any]:
        """Deserialize pickle data."""
        return pickle.loads(data)

    def _compress_data(self, data: bytes) -> bytes:
        """Compress data using gzip."""
        return gzip.compress(data, compresslevel=6)

    def _decompress_data(self, data: bytes) -> bytes:
        """Decompress gzip data."""
        return gzip.decompress(data)

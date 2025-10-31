"""
Save file format handlers.

This module provides different save file format implementations:
- JSON: Human-readable text format
- Binary: Compact binary format using pickle
- Compressed: Binary format with gzip compression
"""

import gzip
import json
import pickle
from pathlib import Path
from typing import Any, Dict

from ..interfaces import ISaveFormat, LoadError, SaveError


class JSONFormat(ISaveFormat):
    """JSON save file format handler."""

    def __init__(self, indent: int = 2, sort_keys: bool = True):
        """
        Initialize JSON format handler.

        Args:
            indent: Indentation level for pretty printing
            sort_keys: Whether to sort dictionary keys
        """
        self.indent = indent
        self.sort_keys = sort_keys

    async def serialize(self, data: Dict[str, Any], file_path: Path) -> None:
        """Serialize data to JSON file."""
        try:
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=self.indent, sort_keys=self.sort_keys)
        except Exception as e:
            raise SaveError(f"Failed to serialize JSON: {e}") from e

    async def deserialize(self, file_path: Path) -> Dict[str, Any]:
        """Deserialize data from JSON file."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            raise LoadError(f"Failed to deserialize JSON: {e}") from e

    def get_file_extension(self) -> str:
        """Get file extension."""
        return ".json"

    def get_format_name(self) -> str:
        """Get format name."""
        return "JSON"


class BinaryFormat(ISaveFormat):
    """Binary save file format handler using pickle."""

    def __init__(self, protocol: int = pickle.HIGHEST_PROTOCOL):
        """
        Initialize binary format handler.

        Args:
            protocol: Pickle protocol version
        """
        self.protocol = protocol

    async def serialize(self, data: Dict[str, Any], file_path: Path) -> None:
        """Serialize data to binary file."""
        try:
            with open(file_path, "wb") as f:
                pickle.dump(data, f, protocol=self.protocol)
        except Exception as e:
            raise SaveError(f"Failed to serialize binary: {e}") from e

    async def deserialize(self, file_path: Path) -> Dict[str, Any]:
        """Deserialize data from binary file."""
        try:
            with open(file_path, "rb") as f:
                return pickle.load(f)
        except Exception as e:
            raise LoadError(f"Failed to deserialize binary: {e}") from e

    def get_file_extension(self) -> str:
        """Get file extension."""
        return ".sav"

    def get_format_name(self) -> str:
        """Get format name."""
        return "Binary"


class CompressedFormat(ISaveFormat):
    """Compressed save file format handler using gzip."""

    def __init__(self, compression_level: int = 6):
        """
        Initialize compressed format handler.

        Args:
            compression_level: Compression level (1-9, higher = better)
        """
        self.compression_level = max(1, min(9, compression_level))

    async def serialize(self, data: Dict[str, Any], file_path: Path) -> None:
        """Serialize data to compressed file."""
        try:
            # First pickle the data
            pickled_data = pickle.dumps(data, protocol=pickle.HIGHEST_PROTOCOL)
            # Then compress it
            with gzip.open(file_path, "wb", compresslevel=self.compression_level) as f:
                f.write(pickled_data)
        except Exception as e:
            raise SaveError(f"Failed to serialize compressed: {e}") from e

    async def deserialize(self, file_path: Path) -> Dict[str, Any]:
        """Deserialize data from compressed file."""
        try:
            with gzip.open(file_path, "rb") as f:
                pickled_data = f.read()
            return pickle.loads(pickled_data)
        except Exception as e:
            raise LoadError(f"Failed to deserialize compressed: {e}") from e

    def get_file_extension(self) -> str:
        """Get file extension."""
        return ".sav.gz"

    def get_format_name(self) -> str:
        """Get format name."""
        return "Compressed"

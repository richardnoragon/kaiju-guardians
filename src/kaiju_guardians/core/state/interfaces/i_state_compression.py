#!/usr/bin/env python3
"""
State Compression Interface
Interface for state compression operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List
from enum import Enum


class CompressionAlgorithm(Enum):
    """Supported compression algorithms."""

    GZIP = "gzip"
    LZ4 = "lz4"
    ZSTD = "zstd"
    BZIP2 = "bzip2"
    LZMA = "lzma"


class IStateCompression(ABC):
    """Interface for state compression operations."""

    @abstractmethod
    async def compress(
        self,
        data: bytes,
        algorithm: CompressionAlgorithm = CompressionAlgorithm.GZIP,
        level: int = 6,
    ) -> bytes:
        """
        Compress data.

        Args:
            data: Data to compress
            algorithm: Compression algorithm to use
            level: Compression level (1-9)

        Returns:
            Compressed data
        """
        pass

    @abstractmethod
    async def decompress(
        self,
        compressed_data: bytes,
        algorithm: CompressionAlgorithm = CompressionAlgorithm.GZIP,
    ) -> bytes:
        """
        Decompress data.

        Args:
            compressed_data: Compressed data
            algorithm: Algorithm used for compression

        Returns:
            Decompressed data
        """
        pass

    @abstractmethod
    def get_supported_algorithms(self) -> List[CompressionAlgorithm]:
        """
        Get list of supported compression algorithms.

        Returns:
            List of supported algorithms
        """
        pass

    @abstractmethod
    def calculate_compression_ratio(
        self, original_size: int, compressed_size: int
    ) -> float:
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
    def get_algorithm_info(self, algorithm: CompressionAlgorithm) -> Dict[str, Any]:
        """
        Get information about a compression algorithm.

        Args:
            algorithm: Algorithm to get info for

        Returns:
            Dictionary with algorithm information
        """
        pass

    @abstractmethod
    def get_compression_statistics(self) -> Dict[str, Any]:
        """
        Get compression performance statistics.

        Returns:
            Dictionary containing statistics
        """
        pass

    # Properties
    @property
    @abstractmethod
    def default_algorithm(self) -> CompressionAlgorithm:
        """Get the default compression algorithm."""
        pass

    @property
    @abstractmethod
    def default_level(self) -> int:
        """Get the default compression level."""
        pass

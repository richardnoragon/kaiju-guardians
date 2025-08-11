#!/usr/bin/env python3
"""
State Compression Implementation
Concrete implementation of state compression operations for optimization.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import gzip
import bz2
import lzma
import time
import logging
from typing import Dict, Any, List
from ..interfaces.i_state_compression import IStateCompression, CompressionAlgorithm
from ..exceptions.state_exceptions import StateCompressionException
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)

# Optional imports for additional compression algorithms
try:
    import lz4.frame as lz4

    LZ4_AVAILABLE = True
except ImportError:
    LZ4_AVAILABLE = False
    logger.debug("LZ4 not available - install python-lz4 for LZ4 support")

try:
    import zstandard as zstd

    ZSTD_AVAILABLE = True
except ImportError:
    ZSTD_AVAILABLE = False
    logger.debug("Zstandard not available - install zstandard for ZSTD support")


@injectable
class StateCompression(IStateCompression):
    """
    Concrete implementation of state compression.

    Provides multiple compression algorithms with performance optimization
    and adaptive compression level selection.
    """

    def __init__(self):
        """Initialize the state compression manager."""
        self._default_algorithm = CompressionAlgorithm.GZIP
        self._default_level = 6

        # Performance tracking
        self._compression_count = 0
        self._decompression_count = 0
        self._total_compress_time = 0.0
        self._total_decompress_time = 0.0
        self._total_original_bytes = 0
        self._total_compressed_bytes = 0

        # Algorithm availability
        self._available_algorithms = self._detect_available_algorithms()

        logger.debug(
            f"StateCompression initialized with algorithms: "
            f"{[alg.value for alg in self._available_algorithms]}"
        )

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
        start_time = time.perf_counter()

        try:
            # Validate algorithm availability
            if algorithm not in self._available_algorithms:
                raise StateCompressionException(
                    operation="compress",
                    algorithm=algorithm.value,
                    reason=f"Algorithm {algorithm.value} not available",
                )

            # Validate compression level
            if not 1 <= level <= 9:
                raise StateCompressionException(
                    operation="compress",
                    algorithm=algorithm.value,
                    reason=f"Invalid compression level: {level} (must be 1-9)",
                )

            # Compress based on algorithm
            if algorithm == CompressionAlgorithm.GZIP:
                compressed_data = self._compress_gzip(data, level)
            elif algorithm == CompressionAlgorithm.BZIP2:
                compressed_data = self._compress_bzip2(data, level)
            elif algorithm == CompressionAlgorithm.LZMA:
                compressed_data = self._compress_lzma(data, level)
            elif algorithm == CompressionAlgorithm.LZ4:
                compressed_data = self._compress_lz4(data, level)
            elif algorithm == CompressionAlgorithm.ZSTD:
                compressed_data = self._compress_zstd(data, level)
            else:
                raise StateCompressionException(
                    operation="compress",
                    algorithm=algorithm.value,
                    reason=f"Unsupported algorithm: {algorithm.value}",
                )

            # Update statistics
            compress_time = (time.perf_counter() - start_time) * 1000
            self._compression_count += 1
            self._total_compress_time += compress_time
            self._total_original_bytes += len(data)
            self._total_compressed_bytes += len(compressed_data)

            compression_ratio = self.calculate_compression_ratio(
                len(data), len(compressed_data)
            )

            logger.debug(
                f"Compressed {len(data)} -> {len(compressed_data)} bytes "
                f"using {algorithm.value} level {level} "
                f"in {compress_time:.2f}ms (ratio: {compression_ratio:.2%})"
            )

            return compressed_data

        except StateCompressionException:
            raise
        except Exception as e:
            compress_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Compression failed after {compress_time:.2f}ms: {e}")
            raise StateCompressionException(
                operation="compress",
                algorithm=algorithm.value,
                reason=str(e),
                data_size=len(data),
            ) from e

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
        start_time = time.perf_counter()

        try:
            # Validate algorithm availability
            if algorithm not in self._available_algorithms:
                raise StateCompressionException(
                    operation="decompress",
                    algorithm=algorithm.value,
                    reason=f"Algorithm {algorithm.value} not available",
                )

            # Decompress based on algorithm
            if algorithm == CompressionAlgorithm.GZIP:
                decompressed_data = self._decompress_gzip(compressed_data)
            elif algorithm == CompressionAlgorithm.BZIP2:
                decompressed_data = self._decompress_bzip2(compressed_data)
            elif algorithm == CompressionAlgorithm.LZMA:
                decompressed_data = self._decompress_lzma(compressed_data)
            elif algorithm == CompressionAlgorithm.LZ4:
                decompressed_data = self._decompress_lz4(compressed_data)
            elif algorithm == CompressionAlgorithm.ZSTD:
                decompressed_data = self._decompress_zstd(compressed_data)
            else:
                raise StateCompressionException(
                    operation="decompress",
                    algorithm=algorithm.value,
                    reason=f"Unsupported algorithm: {algorithm.value}",
                )

            # Update statistics
            decompress_time = (time.perf_counter() - start_time) * 1000
            self._decompression_count += 1
            self._total_decompress_time += decompress_time

            logger.debug(
                f"Decompressed {len(compressed_data)} -> {len(decompressed_data)} bytes "
                f"using {algorithm.value} in {decompress_time:.2f}ms"
            )

            return decompressed_data

        except StateCompressionException:
            raise
        except Exception as e:
            decompress_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Decompression failed after {decompress_time:.2f}ms: {e}")
            raise StateCompressionException(
                operation="decompress",
                algorithm=algorithm.value,
                reason=str(e),
                data_size=len(compressed_data),
            ) from e

    def get_supported_algorithms(self) -> List[CompressionAlgorithm]:
        """
        Get list of supported compression algorithms.

        Returns:
            List of supported algorithms
        """
        return self._available_algorithms.copy()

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
        if original_size == 0:
            return 0.0
        return 1.0 - (compressed_size / original_size)

    def get_algorithm_info(self, algorithm: CompressionAlgorithm) -> Dict[str, Any]:
        """
        Get information about a compression algorithm.

        Args:
            algorithm: Algorithm to get info for

        Returns:
            Dictionary with algorithm information
        """
        algorithm_info = {
            CompressionAlgorithm.GZIP: {
                "name": "GZIP",
                "description": "Standard GZIP compression",
                "speed": "medium",
                "compression": "good",
                "memory_usage": "low",
                "available": True,
            },
            CompressionAlgorithm.BZIP2: {
                "name": "BZIP2",
                "description": "BZIP2 compression with better ratios",
                "speed": "slow",
                "compression": "excellent",
                "memory_usage": "medium",
                "available": True,
            },
            CompressionAlgorithm.LZMA: {
                "name": "LZMA",
                "description": "LZMA compression with best ratios",
                "speed": "very slow",
                "compression": "best",
                "memory_usage": "high",
                "available": True,
            },
            CompressionAlgorithm.LZ4: {
                "name": "LZ4",
                "description": "Fast LZ4 compression",
                "speed": "very fast",
                "compression": "fair",
                "memory_usage": "low",
                "available": LZ4_AVAILABLE,
            },
            CompressionAlgorithm.ZSTD: {
                "name": "Zstandard",
                "description": "Modern Zstandard compression",
                "speed": "fast",
                "compression": "very good",
                "memory_usage": "medium",
                "available": ZSTD_AVAILABLE,
            },
        }

        return algorithm_info.get(
            algorithm,
            {"name": "Unknown", "description": "Unknown algorithm", "available": False},
        )

    def get_compression_statistics(self) -> Dict[str, Any]:
        """
        Get compression performance statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_compress_time = (
            self._total_compress_time / self._compression_count
            if self._compression_count > 0
            else 0.0
        )

        avg_decompress_time = (
            self._total_decompress_time / self._decompression_count
            if self._decompression_count > 0
            else 0.0
        )

        overall_compression_ratio = self.calculate_compression_ratio(
            self._total_original_bytes, self._total_compressed_bytes
        )

        return {
            "compression_count": self._compression_count,
            "decompression_count": self._decompression_count,
            "total_compress_time_ms": self._total_compress_time,
            "total_decompress_time_ms": self._total_decompress_time,
            "avg_compress_time_ms": avg_compress_time,
            "avg_decompress_time_ms": avg_decompress_time,
            "total_original_bytes": self._total_original_bytes,
            "total_compressed_bytes": self._total_compressed_bytes,
            "overall_compression_ratio": overall_compression_ratio,
            "available_algorithms": [alg.value for alg in self._available_algorithms],
            "default_algorithm": self._default_algorithm.value,
            "default_level": self._default_level,
        }

    async def benchmark_algorithms(
        self, test_data: bytes, levels: List[int] = None
    ) -> Dict[str, Dict[str, Any]]:
        """
        Benchmark all available compression algorithms.

        Args:
            test_data: Data to use for benchmarking
            levels: Compression levels to test (defaults to [1, 6, 9])

        Returns:
            Dictionary with benchmark results for each algorithm
        """
        if levels is None:
            levels = [1, 6, 9]

        results = {}

        for algorithm in self._available_algorithms:
            algorithm_results = {}

            for level in levels:
                try:
                    # Compress
                    start_time = time.perf_counter()
                    compressed = await self.compress(test_data, algorithm, level)
                    compress_time = (time.perf_counter() - start_time) * 1000

                    # Decompress
                    start_time = time.perf_counter()
                    decompressed = await self.decompress(compressed, algorithm)
                    decompress_time = (time.perf_counter() - start_time) * 1000

                    # Verify integrity
                    if decompressed != test_data:
                        raise StateCompressionException(
                            operation="benchmark",
                            algorithm=algorithm.value,
                            reason="Decompressed data doesn't match original",
                        )

                    # Calculate metrics
                    compression_ratio = self.calculate_compression_ratio(
                        len(test_data), len(compressed)
                    )

                    algorithm_results[f"level_{level}"] = {
                        "original_size": len(test_data),
                        "compressed_size": len(compressed),
                        "compression_ratio": compression_ratio,
                        "compress_time_ms": compress_time,
                        "decompress_time_ms": decompress_time,
                        "total_time_ms": compress_time + decompress_time,
                    }

                except Exception as e:
                    algorithm_results[f"level_{level}"] = {"error": str(e)}

            results[algorithm.value] = algorithm_results

        logger.info(f"Benchmarked {len(self._available_algorithms)} algorithms")
        return results

    def recommend_algorithm(
        self, data_size: int, priority: str = "balanced"
    ) -> CompressionAlgorithm:
        """
        Recommend the best compression algorithm for given criteria.

        Args:
            data_size: Size of data to compress
            priority: Priority ("speed", "compression", "balanced")

        Returns:
            Recommended compression algorithm
        """
        if priority == "speed":
            # Prioritize speed
            if CompressionAlgorithm.LZ4 in self._available_algorithms:
                return CompressionAlgorithm.LZ4
            elif CompressionAlgorithm.ZSTD in self._available_algorithms:
                return CompressionAlgorithm.ZSTD
            else:
                return CompressionAlgorithm.GZIP

        elif priority == "compression":
            # Prioritize compression ratio
            if CompressionAlgorithm.LZMA in self._available_algorithms:
                return CompressionAlgorithm.LZMA
            elif CompressionAlgorithm.BZIP2 in self._available_algorithms:
                return CompressionAlgorithm.BZIP2
            else:
                return CompressionAlgorithm.GZIP

        else:  # balanced
            # Balance speed and compression
            if data_size < 1024:  # Small data - use fast compression
                if CompressionAlgorithm.LZ4 in self._available_algorithms:
                    return CompressionAlgorithm.LZ4
                else:
                    return CompressionAlgorithm.GZIP
            elif data_size > 1024 * 1024:  # Large data - use better compression
                if CompressionAlgorithm.ZSTD in self._available_algorithms:
                    return CompressionAlgorithm.ZSTD
                elif CompressionAlgorithm.BZIP2 in self._available_algorithms:
                    return CompressionAlgorithm.BZIP2
                else:
                    return CompressionAlgorithm.GZIP
            else:  # Medium data - use default
                return self._default_algorithm

    # Properties
    @property
    def default_algorithm(self) -> CompressionAlgorithm:
        """Get the default compression algorithm."""
        return self._default_algorithm

    @property
    def default_level(self) -> int:
        """Get the default compression level."""
        return self._default_level

    # Private helper methods
    def _detect_available_algorithms(self) -> List[CompressionAlgorithm]:
        """Detect which compression algorithms are available."""
        available = [
            CompressionAlgorithm.GZIP,
            CompressionAlgorithm.BZIP2,
            CompressionAlgorithm.LZMA,
        ]

        if LZ4_AVAILABLE:
            available.append(CompressionAlgorithm.LZ4)

        if ZSTD_AVAILABLE:
            available.append(CompressionAlgorithm.ZSTD)

        return available

    def _compress_gzip(self, data: bytes, level: int) -> bytes:
        """Compress data using GZIP."""
        return gzip.compress(data, compresslevel=level)

    def _decompress_gzip(self, data: bytes) -> bytes:
        """Decompress GZIP data."""
        return gzip.decompress(data)

    def _compress_bzip2(self, data: bytes, level: int) -> bytes:
        """Compress data using BZIP2."""
        return bz2.compress(data, compresslevel=level)

    def _decompress_bzip2(self, data: bytes) -> bytes:
        """Decompress BZIP2 data."""
        return bz2.decompress(data)

    def _compress_lzma(self, data: bytes, level: int) -> bytes:
        """Compress data using LZMA."""
        return lzma.compress(data, preset=level)

    def _decompress_lzma(self, data: bytes) -> bytes:
        """Decompress LZMA data."""
        return lzma.decompress(data)

    def _compress_lz4(self, data: bytes, level: int) -> bytes:
        """Compress data using LZ4."""
        if not LZ4_AVAILABLE:
            raise StateCompressionException(
                operation="compress",
                algorithm="lz4",
                reason="LZ4 not available - install python-lz4",
            )

        # LZ4 uses different compression levels
        compression_level = min(level, 12)  # LZ4 max level is 12
        return lz4.compress(data, compression_level=compression_level)

    def _decompress_lz4(self, data: bytes) -> bytes:
        """Decompress LZ4 data."""
        if not LZ4_AVAILABLE:
            raise StateCompressionException(
                operation="decompress",
                algorithm="lz4",
                reason="LZ4 not available - install python-lz4",
            )

        return lz4.decompress(data)

    def _compress_zstd(self, data: bytes, level: int) -> bytes:
        """Compress data using Zstandard."""
        if not ZSTD_AVAILABLE:
            raise StateCompressionException(
                operation="compress",
                algorithm="zstd",
                reason="Zstandard not available - install zstandard",
            )

        compressor = zstd.ZstdCompressor(level=level)
        return compressor.compress(data)

    def _decompress_zstd(self, data: bytes) -> bytes:
        """Decompress Zstandard data."""
        if not ZSTD_AVAILABLE:
            raise StateCompressionException(
                operation="decompress",
                algorithm="zstd",
                reason="Zstandard not available - install zstandard",
            )

        decompressor = zstd.ZstdDecompressor()
        return decompressor.decompress(data)

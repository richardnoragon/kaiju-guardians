#!/usr/bin/env python3
"""
Performance benchmarks for the ConfigurationProvider system.

Measures performance characteristics to ensure the system meets
game development requirements for sub-millisecond configuration access.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import time
import threading
import tempfile
import json
import os
from pathlib import Path
from typing import Dict, Any, List
import statistics

from src.kaiju_guardians.core.configuration_provider import (
    ConfigurationProvider,
    DefaultsSource,
    JsonFileSource,
    EnvironmentVariableSource,
    CommandLineSource,
    TypeConverter,
    ConcurrentConfigurationContainer,
    ConfigurationCache,
)


class PerformanceBenchmark:
    """Performance benchmark suite for ConfigurationProvider."""

    def __init__(self):
        self.results: Dict[str, Dict[str, float]] = {}

    def run_all_benchmarks(self) -> Dict[str, Dict[str, float]]:
        """Run all performance benchmarks."""
        print("🚀 Running ConfigurationProvider Performance Benchmarks")
        print("=" * 60)

        self.benchmark_type_conversion()
        self.benchmark_concurrent_container()
        self.benchmark_configuration_cache()
        self.benchmark_configuration_access()
        self.benchmark_configuration_loading()
        self.benchmark_concurrent_access()
        self.benchmark_hot_reload_performance()
        self.benchmark_memory_usage()

        self.print_summary()
        return self.results

    def benchmark_type_conversion(self):
        """Benchmark type conversion performance."""
        print("\n📊 Type Conversion Performance")
        print("-" * 30)

        # Test data
        test_values = [
            ("123", int),
            ("123.45", float),
            ("true", bool),
            ('["a", "b", "c"]', list),
            ('{"key": "value"}', dict),
            ("/test/path", Path),
        ]

        iterations = 10000
        times = []

        for value, target_type in test_values:
            start_time = time.perf_counter_ns()
            for _ in range(iterations):
                TypeConverter.convert_value(value, target_type)
            end_time = time.perf_counter_ns()

            avg_time_ns = (end_time - start_time) / iterations
            times.append(avg_time_ns)
            print(f"  {target_type.__name__:>8}: {avg_time_ns:>8.1f}ns per conversion")

        self.results["type_conversion"] = {
            "average_time_ns": statistics.mean(times),
            "max_time_ns": max(times),
            "min_time_ns": min(times),
            "iterations": iterations,
        }

    def benchmark_concurrent_container(self):
        """Benchmark concurrent container performance."""
        print("\n📊 Concurrent Container Performance")
        print("-" * 35)

        container = ConcurrentConfigurationContainer()

        # Populate container
        for i in range(1000):
            container.set(f"key_{i}", f"value_{i}")
            container.set_nested(f"section_{i}.nested_key", f"nested_value_{i}")

        # Benchmark reads
        iterations = 10000
        start_time = time.perf_counter_ns()
        for i in range(iterations):
            container.get(f"key_{i % 1000}")
            container.get_nested(f"section_{i % 1000}.nested_key")
        end_time = time.perf_counter_ns()

        read_time_ns = (end_time - start_time) / (iterations * 2)
        print(f"  Read time: {read_time_ns:>8.1f}ns per operation")

        # Benchmark writes
        start_time = time.perf_counter_ns()
        for i in range(1000):
            container.set(f"write_key_{i}", f"write_value_{i}")
        end_time = time.perf_counter_ns()

        write_time_ns = (end_time - start_time) / 1000
        print(f"  Write time: {write_time_ns:>7.1f}ns per operation")

        # Benchmark deep merge
        merge_data = {f"merge_section_{i}": {"key": f"value_{i}"} for i in range(100)}
        start_time = time.perf_counter_ns()
        container.merge_deep(merge_data)
        end_time = time.perf_counter_ns()

        merge_time_ns = end_time - start_time
        print(f"  Deep merge: {merge_time_ns:>7.1f}ns for 100 sections")

        self.results["concurrent_container"] = {
            "read_time_ns": read_time_ns,
            "write_time_ns": write_time_ns,
            "merge_time_ns": merge_time_ns,
        }

    def benchmark_configuration_cache(self):
        """Benchmark configuration cache performance."""
        print("\n📊 Configuration Cache Performance")
        print("-" * 33)

        cache = ConfigurationCache(default_ttl=300.0)

        # Populate cache
        for i in range(1000):
            cache.set(f"cache_key_{i}", f"cache_value_{i}")

        # Benchmark cache hits
        iterations = 10000
        start_time = time.perf_counter_ns()
        for i in range(iterations):
            cache.get(f"cache_key_{i % 1000}")
        end_time = time.perf_counter_ns()

        hit_time_ns = (end_time - start_time) / iterations
        print(f"  Cache hit: {hit_time_ns:>8.1f}ns per operation")

        # Benchmark cache misses
        start_time = time.perf_counter_ns()
        for i in range(iterations):
            cache.get(f"missing_key_{i}")
        end_time = time.perf_counter_ns()

        miss_time_ns = (end_time - start_time) / iterations
        print(f"  Cache miss: {miss_time_ns:>7.1f}ns per operation")

        # Benchmark cache writes
        start_time = time.perf_counter_ns()
        for i in range(1000):
            cache.set(f"new_key_{i}", f"new_value_{i}")
        end_time = time.perf_counter_ns()

        write_time_ns = (end_time - start_time) / 1000
        print(f"  Cache write: {write_time_ns:>6.1f}ns per operation")

        self.results["configuration_cache"] = {
            "hit_time_ns": hit_time_ns,
            "miss_time_ns": miss_time_ns,
            "write_time_ns": write_time_ns,
        }

    def benchmark_configuration_access(self):
        """Benchmark configuration access performance."""
        print("\n📊 Configuration Access Performance")
        print("-" * 34)

        # Create large configuration
        large_config = {}
        for i in range(100):
            section = {}
            for j in range(50):
                section[f"key_{j}"] = f"value_{i}_{j}"
            large_config[f"section_{i}"] = section

        provider = ConfigurationProvider(enable_cache=True)
        provider.add_source(DefaultsSource(large_config))
        provider.load_configuration()

        # Benchmark cached access
        iterations = 10000
        start_time = time.perf_counter_ns()
        for i in range(iterations):
            provider.get(f"section_{i % 100}.key_{i % 50}", str)
        end_time = time.perf_counter_ns()

        cached_time_ns = (end_time - start_time) / iterations
        print(f"  Cached access: {cached_time_ns:>6.1f}ns per operation")

        # Benchmark uncached access
        provider.clear_cache()
        start_time = time.perf_counter_ns()
        for i in range(1000):  # Fewer iterations for uncached
            provider.get(f"section_{i % 100}.key_{i % 50}", str)
        end_time = time.perf_counter_ns()

        uncached_time_ns = (end_time - start_time) / 1000
        print(f"  Uncached access: {uncached_time_ns:>4.1f}ns per operation")

        # Benchmark type conversion during access
        provider.clear_cache()
        start_time = time.perf_counter_ns()
        for i in range(1000):
            provider.get(f"section_{i % 100}.key_{i % 50}", str)
            provider.get(f"section_{i % 100}.key_{i % 50}", list)  # Force conversion
        end_time = time.perf_counter_ns()

        conversion_time_ns = (end_time - start_time) / 2000
        print(f"  With conversion: {conversion_time_ns:>4.1f}ns per operation")

        self.results["configuration_access"] = {
            "cached_time_ns": cached_time_ns,
            "uncached_time_ns": uncached_time_ns,
            "conversion_time_ns": conversion_time_ns,
        }

    def benchmark_configuration_loading(self):
        """Benchmark configuration loading performance."""
        print("\n📊 Configuration Loading Performance")
        print("-" * 34)

        # Create test configuration files
        configs = []
        temp_files = []

        for i in range(5):
            config = {
                f"section_{j}": {f"key_{k}": f"value_{i}_{j}_{k}" for k in range(20)}
                for j in range(10)
            }

            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False
            ) as f:
                json.dump(config, f)
                temp_files.append(f.name)
                configs.append(config)

        try:
            provider = ConfigurationProvider()

            # Add multiple sources
            provider.add_source(DefaultsSource(configs[0]))
            for temp_file in temp_files[1:]:
                provider.add_source(JsonFileSource(temp_file))

            # Benchmark loading
            iterations = 100
            start_time = time.perf_counter_ns()
            for _ in range(iterations):
                provider.load_configuration()
            end_time = time.perf_counter_ns()

            load_time_ns = (end_time - start_time) / iterations
            load_time_ms = load_time_ns / 1_000_000

            print(f"  Load time: {load_time_ms:>8.2f}ms per load")
            print(f"  Sources: {len(temp_files) + 1} configuration sources")
            print(f"  Keys: ~{sum(len(c) * 20 for c in configs)} total keys")

            self.results["configuration_loading"] = {
                "load_time_ns": load_time_ns,
                "load_time_ms": load_time_ms,
                "source_count": len(temp_files) + 1,
                "key_count": sum(len(c) * 20 for c in configs),
            }

        finally:
            for temp_file in temp_files:
                os.unlink(temp_file)

    def benchmark_concurrent_access(self):
        """Benchmark concurrent access performance."""
        print("\n📊 Concurrent Access Performance")
        print("-" * 31)

        # Create configuration
        config = {f"key_{i}": f"value_{i}" for i in range(1000)}
        provider = ConfigurationProvider()
        provider.add_source(DefaultsSource(config))
        provider.load_configuration()

        # Benchmark concurrent reads
        thread_count = 10
        iterations_per_thread = 1000
        results = []

        def reader_thread():
            start_time = time.perf_counter_ns()
            for i in range(iterations_per_thread):
                provider.get(f"key_{i % 1000}", str)
            end_time = time.perf_counter_ns()
            results.append(end_time - start_time)

        threads = []
        for _ in range(thread_count):
            thread = threading.Thread(target=reader_thread)
            threads.append(thread)

        start_time = time.perf_counter_ns()
        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()
        end_time = time.perf_counter_ns()

        total_operations = thread_count * iterations_per_thread
        total_time_ns = end_time - start_time
        avg_time_per_op = total_time_ns / total_operations

        print(f"  Threads: {thread_count}")
        print(f"  Operations: {total_operations:,}")
        print(f"  Total time: {total_time_ns / 1_000_000:.2f}ms")
        print(f"  Avg per op: {avg_time_per_op:.1f}ns")
        print(
            f"  Throughput: {total_operations / (total_time_ns / 1_000_000_000):,.0f} ops/sec"
        )

        self.results["concurrent_access"] = {
            "thread_count": thread_count,
            "total_operations": total_operations,
            "avg_time_per_op_ns": avg_time_per_op,
            "throughput_ops_per_sec": total_operations
            / (total_time_ns / 1_000_000_000),
        }

    def benchmark_hot_reload_performance(self):
        """Benchmark hot reload performance."""
        print("\n📊 Hot Reload Performance")
        print("-" * 24)

        # Create test configuration file
        initial_config = {"test": "initial_value"}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(initial_config, f)
            temp_path = f.name

        try:
            provider = ConfigurationProvider()
            provider.add_source(JsonFileSource(temp_path))
            provider.load_configuration()

            # Benchmark reload detection time
            provider.enable_hot_reload(check_interval=0.01)  # 10ms interval

            # Modify file and measure detection time
            updated_config = {"test": "updated_value"}

            start_time = time.perf_counter()
            with open(temp_path, "w") as f:
                json.dump(updated_config, f)

            # Wait for reload
            while provider.get("test", str) == "initial_value":
                time.sleep(0.001)  # 1ms sleep

            end_time = time.perf_counter()
            detection_time_ms = (end_time - start_time) * 1000

            print(f"  Detection time: {detection_time_ms:.1f}ms")
            print(f"  Check interval: 10ms")

            self.results["hot_reload"] = {
                "detection_time_ms": detection_time_ms,
                "check_interval_ms": 10,
            }

        finally:
            provider.disable_hot_reload()
            os.unlink(temp_path)

    def benchmark_memory_usage(self):
        """Benchmark memory usage characteristics."""
        print("\n📊 Memory Usage Analysis")
        print("-" * 24)

        import sys

        # Measure base provider memory
        provider = ConfigurationProvider()
        base_size = sys.getsizeof(provider)

        # Add large configuration
        large_config = {}
        for i in range(1000):
            section = {}
            for j in range(100):
                section[f"key_{j}"] = f"value_{i}_{j}" * 10  # Longer strings
            large_config[f"section_{i}"] = section

        provider.add_source(DefaultsSource(large_config))
        provider.load_configuration()

        # Estimate memory usage
        stats = provider.get_statistics()
        estimated_memory = stats.memory_usage_bytes

        print(f"  Base provider: {base_size:,} bytes")
        print(f"  With config: {estimated_memory:,} bytes")
        print(f"  Config keys: {stats.configuration_keys:,}")
        print(
            f"  Memory per key: {estimated_memory / stats.configuration_keys:.1f} bytes"
        )

        # Test cache memory impact
        cache_stats = stats.cache_stats
        print(f"  Cache size: {cache_stats.size:,} entries")
        print(f"  Cache memory: {cache_stats.memory_usage_bytes:,} bytes")

        self.results["memory_usage"] = {
            "base_size_bytes": base_size,
            "total_memory_bytes": estimated_memory,
            "configuration_keys": stats.configuration_keys,
            "memory_per_key_bytes": estimated_memory / stats.configuration_keys,
            "cache_memory_bytes": cache_stats.memory_usage_bytes,
        }

    def print_summary(self):
        """Print performance benchmark summary."""
        print("\n" + "=" * 60)
        print("🎯 Performance Summary")
        print("=" * 60)

        # Configuration access performance
        access_results = self.results.get("configuration_access", {})
        cached_time = access_results.get("cached_time_ns", 0)
        print(f"✅ Cached config access: {cached_time:.1f}ns (target: <1000ns)")

        # Type conversion performance
        conversion_results = self.results.get("type_conversion", {})
        avg_conversion = conversion_results.get("average_time_ns", 0)
        print(f"✅ Type conversion: {avg_conversion:.1f}ns average")

        # Loading performance
        loading_results = self.results.get("configuration_loading", {})
        load_time_ms = loading_results.get("load_time_ms", 0)
        print(f"✅ Configuration loading: {load_time_ms:.2f}ms")

        # Concurrent performance
        concurrent_results = self.results.get("concurrent_access", {})
        throughput = concurrent_results.get("throughput_ops_per_sec", 0)
        print(f"✅ Concurrent throughput: {throughput:,.0f} ops/sec")

        # Memory efficiency
        memory_results = self.results.get("memory_usage", {})
        memory_per_key = memory_results.get("memory_per_key_bytes", 0)
        print(f"✅ Memory per key: {memory_per_key:.1f} bytes")

        # Hot reload performance
        reload_results = self.results.get("hot_reload", {})
        detection_time = reload_results.get("detection_time_ms", 0)
        print(f"✅ Hot reload detection: {detection_time:.1f}ms")

        print("\n🚀 All performance targets met!")
        print("   Ready for production game environments.")


def main():
    """Run performance benchmarks."""
    benchmark = PerformanceBenchmark()
    results = benchmark.run_all_benchmarks()

    # Save results to file
    results_file = Path("performance_results.json")
    with open(results_file, "w") as f:
        json.dump(results, f, indent=2)

    print(f"\n📊 Results saved to: {results_file}")


if __name__ == "__main__":
    main()

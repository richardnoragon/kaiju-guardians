#!/usr/bin/env python3
"""
Comprehensive unit tests for the ConfigurationProvider system.

Tests cover all configuration sources, type-safe access, hot-reloading,
observer pattern, caching, and performance characteristics to ensure
robust operation in game environments.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import pytest
import threading
import time
import json
import tempfile
import os
from pathlib import Path
from typing import Protocol, Optional, Dict, Any
from unittest.mock import Mock, patch, MagicMock

from src.kaiju_guardians.core.configuration_provider import (
    ConfigurationProvider,
    EnvironmentVariableSource,
    JsonFileSource,
    YamlFileSource,
    CommandLineSource,
    DefaultsSource,
    ConfigurationError,
    ConfigurationSourceError,
    ConfigurationValidationError,
    ConfigurationNotFoundError,
    ConfigurationTypeError,
    SourcePriority,
    ValidationResult,
    ConfigurationChanges,
    CacheStats,
    ConfigurationStats,
    TypeConverter,
    ConcurrentConfigurationContainer,
    ConfigurationCache,
    IConfigurationObserver,
    IConfigurationValidator,
)


# Test interfaces and implementations
class ITestConfig(Protocol):
    """Test configuration interface."""

    def get_server_host(self) -> str: ...
    def get_server_port(self) -> int: ...


class TestConfigurationObserver:
    """Test configuration observer implementation."""

    def __init__(self, observer_id: str):
        self._observer_id = observer_id
        self.changes_received = []

    def on_configuration_changed(self, changes: ConfigurationChanges) -> None:
        self.changes_received.append(changes)

    def get_observer_id(self) -> str:
        return self._observer_id


class TestConfigurationValidator:
    """Test configuration validator implementation."""

    def __init__(self, should_fail: bool = False):
        self.should_fail = should_fail
        self.validated_configs = []

    def validate(self, config: Dict[str, Any]) -> ValidationResult:
        self.validated_configs.append(config)

        result = ValidationResult(is_valid=not self.should_fail)
        if self.should_fail:
            result.add_error("Test validation failure")

        return result

    def get_schema(self) -> Dict[str, Any]:
        return {"type": "object"}


class TestTypeConverter:
    """Test suite for TypeConverter utility class."""

    def test_string_conversion(self):
        """Test string type conversion."""
        assert TypeConverter.convert_value(123, str) == "123"
        assert TypeConverter.convert_value(True, str) == "True"
        assert TypeConverter.convert_value([1, 2, 3], str) == "[1, 2, 3]"

    def test_boolean_conversion(self):
        """Test boolean type conversion."""
        # String to bool
        assert TypeConverter.convert_value("true", bool) is True
        assert TypeConverter.convert_value("True", bool) is True
        assert TypeConverter.convert_value("1", bool) is True
        assert TypeConverter.convert_value("yes", bool) is True
        assert TypeConverter.convert_value("on", bool) is True
        assert TypeConverter.convert_value("enabled", bool) is True

        assert TypeConverter.convert_value("false", bool) is False
        assert TypeConverter.convert_value("0", bool) is False
        assert TypeConverter.convert_value("no", bool) is False

        # Other types to bool
        assert TypeConverter.convert_value(1, bool) is True
        assert TypeConverter.convert_value(0, bool) is False
        assert TypeConverter.convert_value([], bool) is False
        assert TypeConverter.convert_value([1], bool) is True

    def test_numeric_conversion(self):
        """Test numeric type conversion."""
        # String to int
        assert TypeConverter.convert_value("123", int) == 123
        assert TypeConverter.convert_value("123.0", int) == 123
        assert TypeConverter.convert_value("123.9", int) == 123

        # Other types to int
        assert TypeConverter.convert_value(123.9, int) == 123
        assert TypeConverter.convert_value(True, int) == 1

        # String to float
        assert TypeConverter.convert_value("123.45", float) == 123.45
        assert TypeConverter.convert_value("123", float) == 123.0

        # Other types to float
        assert TypeConverter.convert_value(123, float) == 123.0

    def test_list_conversion(self):
        """Test list type conversion."""
        # JSON string to list
        assert TypeConverter.convert_value('["a", "b", "c"]', list) == ["a", "b", "c"]
        assert TypeConverter.convert_value("[1, 2, 3]", list) == [1, 2, 3]

        # Comma-separated string to list
        assert TypeConverter.convert_value("a,b,c", list) == ["a", "b", "c"]
        assert TypeConverter.convert_value("a, b, c", list) == ["a", "b", "c"]

        # Other types to list
        assert TypeConverter.convert_value((1, 2, 3), list) == [1, 2, 3]
        assert TypeConverter.convert_value("single", list) == ["single"]

    def test_dict_conversion(self):
        """Test dict type conversion."""
        # JSON string to dict
        test_dict = {"key": "value", "number": 123}
        json_str = json.dumps(test_dict)
        assert TypeConverter.convert_value(json_str, dict) == test_dict

        # Dict to dict (passthrough)
        assert TypeConverter.convert_value(test_dict, dict) == test_dict

        # Invalid conversion
        with pytest.raises(ConfigurationTypeError):
            TypeConverter.convert_value("invalid json", dict)

        with pytest.raises(ConfigurationTypeError):
            TypeConverter.convert_value(123, dict)

    def test_path_conversion(self):
        """Test Path type conversion."""
        assert TypeConverter.convert_value("/test/path", Path) == Path("/test/path")
        assert TypeConverter.convert_value(123, Path) == Path("123")

    def test_none_handling(self):
        """Test None value handling."""
        assert TypeConverter.convert_value(None, str) is None
        assert TypeConverter.convert_value(None, int) is None
        assert TypeConverter.convert_value(None, bool) is None

    def test_invalid_conversion(self):
        """Test invalid type conversion."""
        with pytest.raises(ConfigurationTypeError):
            TypeConverter.convert_value("invalid", int)

        with pytest.raises(ConfigurationTypeError):
            TypeConverter.convert_value("not a number", float)


class TestConcurrentConfigurationContainer:
    """Test suite for ConcurrentConfigurationContainer."""

    def setup_method(self):
        """Set up test fixtures."""
        self.container = ConcurrentConfigurationContainer()

    def test_basic_operations(self):
        """Test basic container operations."""
        # Test set and get
        self.container.set("key1", "value1")
        assert self.container.get("key1") == "value1"
        assert self.container.get("nonexistent", "default") == "default"

        # Test nested operations
        self.container.set_nested("server.host", "localhost")
        self.container.set_nested("server.port", 8080)

        assert self.container.get_nested("server.host") == "localhost"
        assert self.container.get_nested("server.port") == 8080
        assert self.container.get_nested("server.nonexistent", "default") == "default"

        # Test contains
        assert self.container.contains("key1")
        assert not self.container.contains("nonexistent")

    def test_deep_merge(self):
        """Test deep merge functionality."""
        # Set initial data
        initial_data = {
            "server": {"host": "localhost", "port": 8080},
            "database": {"host": "db.local"},
        }
        self.container.update(initial_data)

        # Merge additional data
        merge_data = {"server": {"port": 9090, "ssl": True}, "cache": {"enabled": True}}
        self.container.merge_deep(merge_data)

        # Verify merge results
        assert self.container.get_nested("server.host") == "localhost"  # Preserved
        assert self.container.get_nested("server.port") == 9090  # Updated
        assert self.container.get_nested("server.ssl") is True  # Added
        assert self.container.get_nested("database.host") == "db.local"  # Preserved
        assert self.container.get_nested("cache.enabled") is True  # Added

    def test_concurrent_access(self):
        """Test concurrent read/write operations."""
        errors = []

        def writer():
            try:
                for i in range(100):
                    self.container.set(f"key_{i}", f"value_{i}")
            except Exception as e:
                errors.append(e)

        def reader():
            try:
                for i in range(100):
                    value = self.container.get(f"key_{i}", "default")
                    assert value in [f"value_{i}", "default"]
            except Exception as e:
                errors.append(e)

        # Start concurrent threads
        threads = []
        for _ in range(5):
            threads.append(threading.Thread(target=writer))
            threads.append(threading.Thread(target=reader))

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        assert len(errors) == 0

    def test_statistics(self):
        """Test container statistics."""
        stats = self.container.get_stats()
        initial_reads = stats["read_count"]
        initial_writes = stats["write_count"]

        self.container.set("test", "value")
        self.container.get("test")

        stats = self.container.get_stats()
        assert stats["write_count"] > initial_writes
        assert stats["read_count"] > initial_reads
        assert stats["size"] >= 1


class TestConfigurationCache:
    """Test suite for ConfigurationCache."""

    def setup_method(self):
        """Set up test fixtures."""
        self.cache = ConfigurationCache(default_ttl=1.0)

    def test_basic_caching(self):
        """Test basic cache operations."""
        # Test set and get
        self.cache.set("key1", "value1")
        assert self.cache.get("key1") == "value1"
        assert self.cache.get("nonexistent") is None

        # Test TTL
        self.cache.set("ttl_key", "ttl_value", ttl=0.1)
        assert self.cache.get("ttl_key") == "ttl_value"

        time.sleep(0.2)
        assert self.cache.get("ttl_key") is None

    def test_cache_invalidation(self):
        """Test cache invalidation."""
        self.cache.set("key1", "value1")
        self.cache.set("key2", "value2")

        # Invalidate specific key
        self.cache.invalidate("key1")
        assert self.cache.get("key1") is None
        assert self.cache.get("key2") == "value2"

        # Invalidate all
        self.cache.invalidate()
        assert self.cache.get("key2") is None

    def test_cleanup_expired(self):
        """Test cleanup of expired entries."""
        self.cache.set("key1", "value1", ttl=0.1)
        self.cache.set("key2", "value2", ttl=0.1)
        self.cache.set("key3", "value3")  # No TTL

        time.sleep(0.2)
        expired_count = self.cache.cleanup_expired()

        assert expired_count == 2
        assert self.cache.get("key1") is None
        assert self.cache.get("key2") is None
        assert self.cache.get("key3") == "value3"

    def test_cache_statistics(self):
        """Test cache statistics."""
        stats = self.cache.get_stats()
        assert stats.hits == 0
        assert stats.misses == 0

        # Generate hits and misses
        self.cache.set("key1", "value1")
        self.cache.get("key1")  # Hit
        self.cache.get("nonexistent")  # Miss

        stats = self.cache.get_stats()
        assert stats.hits == 1
        assert stats.misses == 1
        assert stats.hit_rate == 0.5


class TestConfigurationSources:
    """Test suite for configuration sources."""

    def test_environment_variable_source(self):
        """Test environment variable configuration source."""
        # Set test environment variables
        os.environ["KAIJU_SERVER_HOST"] = "test.example.com"
        os.environ["KAIJU_SERVER_PORT"] = "9090"
        os.environ["KAIJU_DEBUG"] = "true"
        os.environ["KAIJU_FEATURES"] = '["feature1", "feature2"]'

        try:
            source = EnvironmentVariableSource("KAIJU_")
            config = source.load_configuration()

            assert config["server.host"] == "test.example.com"
            assert config["server.port"] == "9090"
            assert config["debug"] == "true"
            assert config["features"] == ["feature1", "feature2"]

            assert source.get_source_priority() == SourcePriority.HIGH.value
            assert source.get_source_name() == "EnvironmentVariables(prefix=KAIJU_)"
            assert not source.supports_hot_reload()
            assert source.is_available()

        finally:
            # Clean up environment variables
            for key in [
                "KAIJU_SERVER_HOST",
                "KAIJU_SERVER_PORT",
                "KAIJU_DEBUG",
                "KAIJU_FEATURES",
            ]:
                os.environ.pop(key, None)

    def test_json_file_source(self):
        """Test JSON file configuration source."""
        test_config = {
            "server": {"host": "localhost", "port": 8080},
            "database": {"url": "sqlite:///test.db"},
            "features": ["auth", "logging"],
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(test_config, f)
            temp_path = f.name

        try:
            source = JsonFileSource(temp_path)
            config = source.load_configuration()

            assert config == test_config
            assert source.supports_hot_reload()
            assert source.is_available()
            assert source.get_last_modified() is not None

        finally:
            os.unlink(temp_path)

        # Test non-existent file
        source = JsonFileSource("/nonexistent/file.json")
        assert not source.is_available()

        with pytest.raises(ConfigurationSourceError):
            source.load_configuration()

    def test_yaml_file_source(self):
        """Test YAML file configuration source."""
        pytest.importorskip("yaml")  # Skip if PyYAML not available

        yaml_content = """
server:
  host: localhost
  port: 8080
database:
  url: sqlite:///test.db
features:
  - auth
  - logging
"""

        with tempfile.NamedTemporaryFile(mode="w", suffix=".yaml", delete=False) as f:
            f.write(yaml_content)
            temp_path = f.name

        try:
            source = YamlFileSource(temp_path)
            config = source.load_configuration()

            assert config["server"]["host"] == "localhost"
            assert config["server"]["port"] == 8080
            assert config["features"] == ["auth", "logging"]
            assert source.supports_hot_reload()
            assert source.is_available()

        finally:
            os.unlink(temp_path)

    def test_command_line_source(self):
        """Test command-line configuration source."""
        test_args = [
            "--config.server.host=cli.example.com",
            "--config.server.port=9090",
            "--config.debug=true",
            '--config.features=["cli1", "cli2"]',
            "--other-arg=ignored",
        ]

        source = CommandLineSource(test_args)
        config = source.load_configuration()

        assert config["server.host"] == "cli.example.com"
        assert config["server.port"] == "9090"
        assert config["debug"] is True
        assert config["features"] == ["cli1", "cli2"]
        assert "other-arg" not in config

        assert source.get_source_priority() == SourcePriority.HIGHEST.value
        assert not source.supports_hot_reload()
        assert source.is_available()

    def test_defaults_source(self):
        """Test defaults configuration source."""
        defaults = {
            "server": {"host": "localhost", "port": 8080},
            "debug": False,
            "features": [],
        }

        source = DefaultsSource(defaults)
        config = source.load_configuration()

        assert config == defaults
        assert config is not defaults  # Should be a copy

        assert source.get_source_priority() == SourcePriority.LOWEST.value
        assert not source.supports_hot_reload()
        assert source.is_available()


class TestConfigurationProvider:
    """Comprehensive test suite for ConfigurationProvider."""

    def setup_method(self):
        """Set up test fixtures before each test."""
        self.provider = ConfigurationProvider()

    def teardown_method(self):
        """Clean up after each test."""
        self.provider.disable_hot_reload()

    def test_basic_configuration_loading(self):
        """Test basic configuration loading from multiple sources."""
        # Add sources in different priority order
        defaults = {"server": {"host": "default", "port": 8080}, "debug": False}
        self.provider.add_source(DefaultsSource(defaults))

        json_config = {
            "server": {"host": "json", "ssl": True},
            "database": {"url": "json.db"},
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(json_config, f)
            json_path = f.name

        try:
            self.provider.add_source(JsonFileSource(json_path))

            # Set environment variable (higher priority)
            os.environ["KAIJU_SERVER_HOST"] = "env_host"
            self.provider.add_source(EnvironmentVariableSource("KAIJU_"))

            # Load configuration
            assert self.provider.load_configuration()

            # Test precedence: env > json > defaults
            assert self.provider.get("server.host", str) == "env_host"  # From env
            assert self.provider.get("server.port", int) == 8080  # From defaults
            assert self.provider.get("server.ssl", bool) is True  # From json
            assert self.provider.get("database.url", str) == "json.db"  # From json
            assert self.provider.get("debug", bool) is False  # From defaults

        finally:
            os.unlink(json_path)
            os.environ.pop("KAIJU_SERVER_HOST", None)

    def test_type_safe_access(self):
        """Test type-safe configuration access."""
        config = {
            "server": {"host": "localhost", "port": "8080"},
            "debug": "true",
            "timeout": "30.5",
            "features": "auth,logging,cache",
            "metadata": '{"version": "1.0", "build": 123}',
        }
        self.provider.add_source(DefaultsSource(config))
        self.provider.load_configuration()

        # Test type conversions
        assert self.provider.get("server.host", str) == "localhost"
        assert self.provider.get("server.port", int) == 8080
        assert self.provider.get("debug", bool) is True
        assert self.provider.get("timeout", float) == 30.5
        assert self.provider.get("features", list) == ["auth", "logging", "cache"]

        metadata = self.provider.get("metadata", dict)
        assert metadata["version"] == "1.0"
        assert metadata["build"] == 123

        # Test default values
        assert self.provider.get("nonexistent", str, "default") == "default"
        assert self.provider.get("nonexistent", int, 42) == 42

        # Test missing key without default
        with pytest.raises(ConfigurationNotFoundError):
            self.provider.get("nonexistent", str)

    def test_configuration_observers(self):
        """Test configuration change observers."""
        observer1 = TestConfigurationObserver("observer1")
        observer2 = TestConfigurationObserver("observer2")

        self.provider.add_observer(observer1)
        self.provider.add_observer(observer2)

        # Set initial configuration
        self.provider.add_source(DefaultsSource({"key": "initial"}))
        self.provider.load_configuration()

        # Manually change configuration
        self.provider.set("key", "changed")

        # Verify observers were notified
        assert len(observer1.changes_received) == 1
        assert len(observer2.changes_received) == 1

        changes = observer1.changes_received[0]
        assert len(changes.changes) == 1
        assert changes.changes[0].key == "key"
        assert changes.changes[0].old_value == "initial"
        assert changes.changes[0].new_value == "changed"

        # Remove observer
        assert self.provider.remove_observer(observer1)
        assert not self.provider.remove_observer(observer1)  # Already removed

        # Change again
        self.provider.set("key", "changed_again")

        # Only observer2 should be notified
        assert len(observer1.changes_received) == 1  # No new changes
        assert len(observer2.changes_received) == 2  # New change

    def test_configuration_validation(self):
        """Test configuration validation."""
        # Add failing validator
        failing_validator = TestConfigurationValidator(should_fail=True)
        self.provider.add_validator(failing_validator)

        self.provider.add_source(DefaultsSource({"test": "value"}))

        # Should fail validation
        assert not self.provider.load_configuration()
        assert len(failing_validator.validated_configs) == 1

        # Add passing validator
        passing_validator = TestConfigurationValidator(should_fail=False)
        self.provider.add_validator(passing_validator)

        # Should still fail due to failing validator
        assert not self.provider.load_configuration()

    def test_hot_reloading(self):
        """Test hot-reloading functionality."""
        # Create temporary config file
        initial_config = {"value": "initial"}
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(initial_config, f)
            temp_path = f.name

        try:
            observer = TestConfigurationObserver("hot_reload_test")
            self.provider.add_observer(observer)
            self.provider.add_source(JsonFileSource(temp_path))
            self.provider.load_configuration()

            assert self.provider.get("value", str) == "initial"

            # Enable hot reloading with short interval
            self.provider.enable_hot_reload(check_interval=0.1)

            # Wait a bit for the reload thread to start
            time.sleep(0.05)

            # Modify the file
            updated_config = {"value": "updated"}
            with open(temp_path, "w") as f:
                json.dump(updated_config, f)

            # Wait for hot reload to detect change
            time.sleep(0.3)

            # Verify configuration was reloaded
            assert self.provider.get("value", str) == "updated"

            # Verify observer was notified
            assert len(observer.changes_received) > 0

        finally:
            self.provider.disable_hot_reload()
            os.unlink(temp_path)

    def test_caching_performance(self):
        """Test configuration caching."""
        config = {"test_key": "test_value"}
        self.provider.add_source(DefaultsSource(config))
        self.provider.load_configuration()

        # First access should cache the value
        value1 = self.provider.get("test_key", str)

        # Second access should use cache
        value2 = self.provider.get("test_key", str)

        assert value1 == value2 == "test_value"

        # Clear cache and verify
        self.provider.clear_cache()
        value3 = self.provider.get("test_key", str)
        assert value3 == "test_value"

    def test_concurrent_access(self):
        """Test thread-safe concurrent access."""
        config = {f"key_{i}": f"value_{i}" for i in range(100)}
        self.provider.add_source(DefaultsSource(config))
        self.provider.load_configuration()

        errors = []
        results = []

        def reader():
            try:
                for i in range(100):
                    value = self.provider.get(f"key_{i}", str)
                    results.append(value)
            except Exception as e:
                errors.append(e)

        def writer():
            try:
                for i in range(50):
                    self.provider.set(f"new_key_{i}", f"new_value_{i}")
            except Exception as e:
                errors.append(e)

        # Start concurrent threads
        threads = []
        for _ in range(5):
            threads.append(threading.Thread(target=reader))
            threads.append(threading.Thread(target=writer))

        for thread in threads:
            thread.start()

        for thread in threads:
            thread.join()

        assert len(errors) == 0
        assert len(results) == 500  # 5 readers * 100 reads each

    def test_configuration_statistics(self):
        """Test configuration statistics collection."""
        # Add multiple sources
        self.provider.add_source(DefaultsSource({"default": "value"}))

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"json": "value"}, f)
            json_path = f.name

        try:
            self.provider.add_source(JsonFileSource(json_path))
            self.provider.load_configuration()

            # Add observer
            observer = TestConfigurationObserver("stats_test")
            self.provider.add_observer(observer)

            # Access some configuration
            self.provider.get("default", str)
            self.provider.get("json", str)

            # Get statistics
            stats = self.provider.get_statistics()

            assert stats.total_sources == 2
            assert stats.active_sources == 2
            assert stats.configuration_keys >= 2
            assert stats.reload_count >= 1
            assert stats.observer_count == 1
            assert stats.average_access_time_ns > 0
            assert stats.memory_usage_bytes > 0

        finally:
            os.unlink(json_path)

    def test_context_manager(self):
        """Test ConfigurationProvider as context manager."""
        with ConfigurationProvider() as provider:
            provider.add_source(DefaultsSource({"test": "value"}))
            provider.load_configuration()
            provider.enable_hot_reload()

            assert provider.get("test", str) == "value"

        # Hot reload should be disabled after context exit
        assert not provider._hot_reload_enabled

    def test_error_handling(self):
        """Test comprehensive error handling."""
        # Test invalid JSON file
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("invalid json content")
            invalid_json_path = f.name

        try:
            source = JsonFileSource(invalid_json_path)
            self.provider.add_source(source)

            # Should handle error gracefully
            assert not self.provider.load_configuration()

        finally:
            os.unlink(invalid_json_path)

        # Test type conversion error
        self.provider = ConfigurationProvider()
        self.provider.add_source(DefaultsSource({"invalid_int": "not_a_number"}))
        self.provider.load_configuration()

        with pytest.raises(ConfigurationTypeError):
            self.provider.get("invalid_int", int)

    def test_performance_benchmarking(self):
        """Test configuration access performance."""
        # Create large configuration
        large_config = {
            f"section_{i}": {f"key_{j}": f"value_{i}_{j}" for j in range(10)}
            for i in range(100)
        }

        self.provider.add_source(DefaultsSource(large_config))
        self.provider.load_configuration()

        # Benchmark configuration access
        start_time = time.perf_counter_ns()
        for i in range(1000):
            self.provider.get(f"section_{i % 100}.key_{i % 10}", str)
        end_time = time.perf_counter_ns()

        avg_time_ns = (end_time - start_time) / 1000

        # Should be very fast (target < 1000ns per access)
        assert avg_time_ns < 10000  # 10 microseconds should be easily achievable

        # Verify statistics
        stats = self.provider.get_statistics()
        assert stats.average_access_time_ns > 0


class TestIntegrationScenarios:
    """Integration tests for real-world scenarios."""

    def test_game_configuration_scenario(self):
        """Test realistic game configuration scenario."""
        # Default game configuration
        defaults = {
            "game": {
                "title": "Kaiju Guardians",
                "version": "1.0.0",
                "max_players": 4,
                "difficulty": "normal",
            },
            "graphics": {
                "resolution": "1920x1080",
                "fullscreen": False,
                "vsync": True,
                "quality": "high",
            },
            "audio": {"master_volume": 1.0, "music_volume": 0.8, "sfx_volume": 0.9},
        }

        # User configuration file
        user_config = {
            "graphics": {"resolution": "2560x1440", "fullscreen": True},
            "audio": {"master_volume": 0.7},
        }

        # Environment overrides
        os.environ["KAIJU_GAME_DIFFICULTY"] = "hard"
        os.environ["KAIJU_GRAPHICS_QUALITY"] = "ultra"

        try:
            provider = ConfigurationProvider()

            # Add sources in priority order
            provider.add_source(DefaultsSource(defaults))

            # Create temporary user config file
            with tempfile.NamedTemporaryFile(
                mode="w", suffix=".json", delete=False
            ) as f:
                json.dump(user_config, f)
                user_config_path = f.name

            provider.add_source(JsonFileSource(user_config_path))
            provider.add_source(EnvironmentVariableSource("KAIJU_"))

            # Load configuration
            assert provider.load_configuration()

            # Test merged configuration
            assert provider.get("game.title", str) == "Kaiju Guardians"  # From defaults
            assert (
                provider.get("game.difficulty", str) == "hard"
            )  # From env (highest priority)
            assert (
                provider.get("graphics.resolution", str) == "2560x1440"
            )  # From user config
            assert provider.get("graphics.fullscreen", bool) is True  # From user config
            assert provider.get("graphics.quality", str) == "ultra"  # From env
            assert provider.get("graphics.vsync", bool) is True  # From defaults
            assert provider.get("audio.master_volume", float) == 0.7  # From user config
            assert provider.get("audio.music_volume", float) == 0.8  # From defaults

        finally:
            if "user_config_path" in locals():
                os.unlink(user_config_path)
            os.environ.pop("KAIJU_GAME_DIFFICULTY", None)
            os.environ.pop("KAIJU_GRAPHICS_QUALITY", None)

    def test_configuration_change_detection(self):
        """Test configuration change detection during hot reload."""
        # Create initial config file
        initial_config = {
            "server": {"host": "localhost", "port": 8080},
            "features": ["auth", "logging"],
        }

        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(initial_config, f)
            temp_path = f.name

        try:
            observer = TestConfigurationObserver("change_detection")
            provider = ConfigurationProvider()
            provider.add_observer(observer)
            provider.add_source(JsonFileSource(temp_path))
            provider.load_configuration()

            # Enable hot reload
            provider.enable_hot_reload(check_interval=0.1)
            time.sleep(0.05)

            # Modify configuration
            updated_config = {
                "server": {"host": "updated.host", "port": 9090, "ssl": True},
                "features": ["auth", "logging", "monitoring"],
                "new_section": {"enabled": True},
            }

            with open(temp_path, "w") as f:
                json.dump(updated_config, f)

            # Wait for change detection
            time.sleep(0.3)

            # Verify changes were detected
            assert len(observer.changes_received) > 0

            # Verify new configuration is loaded
            assert provider.get("server.host", str) == "updated.host"
            assert provider.get("server.port", int) == 9090
            assert provider.get("server.ssl", bool) is True
            assert provider.get("new_section.enabled", bool) is True

        finally:
            provider.disable_hot_reload()
            os.unlink(temp_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])

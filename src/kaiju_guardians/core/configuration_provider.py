#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Configuration Provider System
Comprehensive configuration management with multiple sources, hot-reloading, and type-safe access.

This module provides a high-performance configuration system with:
- Multiple configuration sources (environment variables, JSON, YAML, CLI args)
- Hierarchical configuration merging with configurable precedence
- Type-safe configuration access with validation
- Caching mechanisms for performance optimization
- Hot-reloading of configuration changes
- Observer pattern for configuration change notifications
- Thread-safe operations optimized for game performance

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import json
import logging
import os
import sys
import threading
import time
from copy import deepcopy
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from threading import RLock, local
from typing import (
    Any,
    Dict,
    List,
    Optional,
    Protocol,
    Type,
    TypeVar,
    Union,
    get_args,
    get_origin,
)

# Optional YAML support
try:
    import yaml

    YAML_AVAILABLE = True
except ImportError:
    YAML_AVAILABLE = False

# Type variables for generic type support
T = TypeVar("T")
ConfigValue = TypeVar("ConfigValue")

# Configure logging for configuration system
logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Base exception for configuration-related errors."""

    pass


class ConfigurationSourceError(ConfigurationError):
    """Raised when a configuration source fails to load."""

    pass


class ConfigurationValidationError(ConfigurationError):
    """Raised when configuration validation fails."""

    pass


class ConfigurationNotFoundError(ConfigurationError):
    """Raised when a requested configuration key is not found."""

    pass


class ConfigurationTypeError(ConfigurationError):
    """Raised when configuration type conversion fails."""

    pass


class SourcePriority(Enum):
    """Configuration source priority levels."""

    LOWEST = 0
    LOW = 10
    NORMAL = 50
    HIGH = 100
    HIGHEST = 1000


@dataclass
class ValidationResult:
    """Result of configuration validation."""

    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    def add_error(self, error: str) -> None:
        """Add a validation error."""
        self.errors.append(error)
        self.is_valid = False

    def add_warning(self, warning: str) -> None:
        """Add a validation warning."""
        self.warnings.append(warning)


@dataclass
class ConfigurationChange:
    """Represents a configuration change."""

    key: str
    old_value: Any
    new_value: Any
    source: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class ConfigurationChanges:
    """Collection of configuration changes."""

    changes: List[ConfigurationChange] = field(default_factory=list)
    source: str = ""
    timestamp: float = field(default_factory=time.time)

    def add_change(self, key: str, old_value: Any, new_value: Any, source: str) -> None:
        """Add a configuration change."""
        change = ConfigurationChange(key, old_value, new_value, source)
        self.changes.append(change)


@dataclass
class CacheStats:
    """Configuration cache statistics."""

    hits: int = 0
    misses: int = 0
    size: int = 0
    memory_usage_bytes: int = 0

    @property
    def hit_rate(self) -> float:
        """Calculate cache hit rate."""
        total = self.hits + self.misses
        return self.hits / total if total > 0 else 0.0


@dataclass
class ConfigurationStats:
    """Configuration provider statistics."""

    total_sources: int = 0
    active_sources: int = 0
    configuration_keys: int = 0
    cache_stats: CacheStats = field(default_factory=CacheStats)
    reload_count: int = 0
    observer_count: int = 0
    average_access_time_ns: float = 0.0
    memory_usage_bytes: int = 0


class IConfigurationSource(Protocol):
    """Interface for configuration sources."""

    def load_configuration(self) -> Dict[str, Any]:
        """Load configuration from this source."""
        ...

    def get_source_priority(self) -> int:
        """Get the priority of this source (higher = more important)."""
        ...

    def get_source_name(self) -> str:
        """Get the name of this source."""
        ...

    def supports_hot_reload(self) -> bool:
        """Check if this source supports hot reloading."""
        ...

    def get_last_modified(self) -> Optional[float]:
        """Get the last modification time of this source."""
        ...

    def is_available(self) -> bool:
        """Check if this source is available."""
        ...


class IConfigurationValidator(Protocol):
    """Interface for configuration validation."""

    def validate(self, config: Dict[str, Any]) -> ValidationResult:
        """Validate configuration."""
        ...

    def get_schema(self) -> Dict[str, Any]:
        """Get the validation schema."""
        ...


class IConfigurationObserver(Protocol):
    """Interface for configuration change observers."""

    def on_configuration_changed(self, changes: ConfigurationChanges) -> None:
        """Handle configuration changes."""
        ...

    def get_observer_id(self) -> str:
        """Get unique observer identifier."""
        ...


class IConfigurationCache(Protocol):
    """Interface for configuration caching."""

    def get(self, key: str) -> Optional[Any]:
        """Get cached value."""
        ...

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set cached value with optional TTL."""
        ...

    def invalidate(self, key: Optional[str] = None) -> None:
        """Invalidate cache entry or entire cache."""
        ...

    def get_stats(self) -> CacheStats:
        """Get cache statistics."""
        ...


class ConcurrentConfigurationContainer:
    """
    High-performance concurrent container for configuration storage.

    Implements lock-free read operations with atomic updates for optimal
    performance in multi-threaded game environments.
    """

    def __init__(self):
        """Initialize the concurrent container."""
        self._data: Dict[str, Any] = {}
        self._lock = RLock()
        self._read_count = 0
        self._write_count = 0

    def get(self, key: str, default: Any = None) -> Any:
        """Thread-safe get operation with lock-free reads."""
        current_data = self._data
        self._read_count += 1
        return current_data.get(key, default)

    def get_nested(
        self, key_path: str, default: Any = None, separator: str = "."
    ) -> Any:
        """Get nested configuration value using dot notation."""
        current_data = self._data
        self._read_count += 1

        keys = key_path.split(separator)
        value = current_data

        try:
            for key in keys:
                if isinstance(value, dict):
                    value = value[key]
                else:
                    return default
            return value
        except (KeyError, TypeError):
            return default

    def set(self, key: str, value: Any) -> None:
        """Thread-safe set operation with copy-on-write semantics."""
        with self._lock:
            new_data = self._data.copy()
            new_data[key] = value
            self._data = new_data
            self._write_count += 1

    def set_nested(self, key_path: str, value: Any, separator: str = ".") -> None:
        """Set nested configuration value using dot notation."""
        with self._lock:
            new_data = deepcopy(self._data)
            keys = key_path.split(separator)
            current = new_data

            # Navigate to the parent of the target key
            for key in keys[:-1]:
                if key not in current:
                    current[key] = {}
                elif not isinstance(current[key], dict):
                    current[key] = {}
                current = current[key]

            # Set the final value
            current[keys[-1]] = value
            self._data = new_data
            self._write_count += 1

    def update(self, data: Dict[str, Any]) -> None:
        """Update multiple values atomically."""
        with self._lock:
            new_data = self._data.copy()
            new_data.update(data)
            self._data = new_data
            self._write_count += 1

    def merge_deep(self, data: Dict[str, Any]) -> None:
        """Deep merge configuration data."""
        with self._lock:
            new_data = deepcopy(self._data)
            self._deep_merge_dict(new_data, data)
            self._data = new_data
            self._write_count += 1

    def _deep_merge_dict(self, target: Dict[str, Any], source: Dict[str, Any]) -> None:
        """Recursively merge dictionaries, supporting dotted keys."""
        for key, value in source.items():
            if isinstance(key, str) and "." in key:
                self._merge_dotted_key(target, key, value)
                continue

            if (
                key in target
                and isinstance(target[key], dict)
                and isinstance(value, dict)
            ):
                self._deep_merge_dict(target[key], value)
            else:
                target[key] = deepcopy(value)

    def _merge_dotted_key(
        self, target: Dict[str, Any], dotted_key: str, value: Any
    ) -> None:
        """Merge a dotted key path into the target."""

        segments = dotted_key.split(".")
        current = target

        for segment in segments[:-1]:
            existing = current.get(segment)
            if not isinstance(existing, dict):
                current[segment] = {}
            current = current[segment]

        leaf = segments[-1]
        if isinstance(value, dict):
            existing_leaf = current.get(leaf)
            if not isinstance(existing_leaf, dict):
                existing_leaf = {}
            current[leaf] = deepcopy(existing_leaf)
            self._deep_merge_dict(current[leaf], value)
        else:
            current[leaf] = deepcopy(value)

    def contains(self, key: str) -> bool:
        """Check if key exists."""
        current_data = self._data
        return key in current_data

    def keys(self) -> List[str]:
        """Get all keys."""
        current_data = self._data
        return list(current_data.keys())

    def to_dict(self) -> Dict[str, Any]:
        """Get a copy of all data."""
        current_data = self._data
        return deepcopy(current_data)

    def clear(self) -> None:
        """Clear all data."""
        with self._lock:
            self._data = {}

    def get_stats(self) -> Dict[str, int]:
        """Get performance statistics."""
        return {
            "read_count": self._read_count,
            "write_count": self._write_count,
            "size": len(self._data),
        }


class ConfigurationCache:
    """High-performance configuration cache with TTL support."""

    def __init__(self, default_ttl: Optional[float] = None):
        """Initialize cache with optional default TTL."""
        self._cache: Dict[str, Any] = {}
        self._ttl_cache: Dict[str, float] = {}
        self._default_ttl = default_ttl
        self._lock = RLock()
        self._stats = CacheStats()

    def get(self, key: str) -> Optional[Any]:
        """Get cached value with TTL check."""
        current_time = time.time()

        # Check TTL first (lock-free read)
        if key in self._ttl_cache and current_time > self._ttl_cache[key]:
            with self._lock:
                # Double-check after acquiring lock
                if key in self._ttl_cache and current_time > self._ttl_cache[key]:
                    self._cache.pop(key, None)
                    self._ttl_cache.pop(key, None)
                    self._stats.misses += 1
                    return None

        # Get value (lock-free read)
        if key in self._cache:
            self._stats.hits += 1
            return self._cache[key]
        else:
            self._stats.misses += 1
            return None

    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set cached value with optional TTL."""
        with self._lock:
            self._cache[key] = value

            # Set TTL if provided or use default
            if ttl is not None or self._default_ttl is not None:
                effective_ttl = ttl if ttl is not None else self._default_ttl
                if effective_ttl is not None:
                    expiry_time = time.time() + effective_ttl
                    self._ttl_cache[key] = expiry_time
            elif key in self._ttl_cache:
                # Remove TTL if not specified and no default
                del self._ttl_cache[key]

            self._stats.size = len(self._cache)

    def invalidate(self, key: Optional[str] = None) -> None:
        """Invalidate cache entry or entire cache."""
        with self._lock:
            if key is None:
                self._cache.clear()
                self._ttl_cache.clear()
            else:
                self._cache.pop(key, None)
                self._ttl_cache.pop(key, None)

            self._stats.size = len(self._cache)

    def cleanup_expired(self) -> int:
        """Remove expired entries and return count removed."""
        current_time = time.time()
        expired_keys = []

        with self._lock:
            for key, expiry_time in self._ttl_cache.items():
                if current_time > expiry_time:
                    expired_keys.append(key)

            for key in expired_keys:
                self._cache.pop(key, None)
                self._ttl_cache.pop(key, None)

            self._stats.size = len(self._cache)

        return len(expired_keys)

    def get_stats(self) -> CacheStats:
        """Get cache statistics."""
        with self._lock:
            self._stats.size = len(self._cache)
            # Estimate memory usage (rough calculation)
            self._stats.memory_usage_bytes = sys.getsizeof(self._cache) + sys.getsizeof(
                self._ttl_cache
            )

        return self._stats


class TypeConverter:
    """Utility class for type-safe configuration value conversion."""

    @staticmethod
    def convert_value(value: Any, target_type: Type[T]) -> T:
        """Convert value to target type with comprehensive type support."""
        if value is None:
            return None  # type: ignore

        # Handle Optional types
        origin = get_origin(target_type)
        if origin is Union:
            args = get_args(target_type)
            # Check if it's Optional (Union with None)
            if len(args) == 2 and type(None) in args:
                non_none_type = args[0] if args[1] is type(None) else args[1]
                return TypeConverter.convert_value(value, non_none_type)

        # Direct type match
        if isinstance(value, target_type):
            return value

        # String conversions
        if target_type == str:
            return str(value)  # type: ignore

        # Boolean conversions
        if target_type == bool:
            if isinstance(value, str):
                return value.lower() in ("true", "1", "yes", "on", "enabled")  # type: ignore
            return bool(value)  # type: ignore

        # Numeric conversions
        if target_type == int:
            try:
                if isinstance(value, str):
                    return int(float(value))  # type: ignore  # Handle 1.0 -> 1
                return int(value)  # type: ignore
            except (TypeError, ValueError) as exc:
                message = "Cannot convert {} (type: {}) to int: {}".format(
                    value,
                    type(value),
                    exc,
                )
                raise ConfigurationTypeError(message)

        if target_type == float:
            try:
                return float(value)  # type: ignore
            except (TypeError, ValueError) as exc:
                message = "Cannot convert {} (type: {}) to float: {}".format(
                    value,
                    type(value),
                    exc,
                )
                raise ConfigurationTypeError(message)

        # List conversions
        if target_type == list or (origin and origin == list):
            if isinstance(value, str):
                # Try to parse as JSON array
                try:
                    parsed = json.loads(value)
                    if isinstance(parsed, list):
                        return parsed  # type: ignore
                except json.JSONDecodeError:
                    # Split by comma as fallback
                    return [item.strip() for item in value.split(",") if item.strip()]  # type: ignore
            elif isinstance(value, (list, tuple)):
                return list(value)  # type: ignore
            else:
                return [value]  # type: ignore

        # Dict conversions
        if target_type == dict or (origin and origin == dict):
            if isinstance(value, str):
                try:
                    return json.loads(value)
                except json.JSONDecodeError:
                    raise ConfigurationTypeError(
                        f"Cannot convert string to dict: {value}"
                    )
            elif isinstance(value, dict):
                return value  # type: ignore
            else:
                raise ConfigurationTypeError(f"Cannot convert {type(value)} to dict")

        # Path conversions
        if target_type == Path:
            return Path(str(value))  # type: ignore

        # Fallback: try direct conversion
        try:
            return target_type(value)  # type: ignore
        except (ValueError, TypeError) as e:
            raise ConfigurationTypeError(
                f"Cannot convert {value} (type: {type(value)}) to {target_type}: {e}"
            )


class EnvironmentVariableSource:
    """Configuration source that reads from environment variables."""

    def __init__(
        self, prefix: str = "KAIJU_", priority: int = SourcePriority.HIGH.value
    ):
        """
        Initialize environment variable source.

        Args:
            prefix: Prefix for environment variables to include
            priority: Source priority level
        """
        self.prefix = prefix
        self.priority = priority
        self._last_check = 0.0
        self._cached_config: Optional[Dict[str, Any]] = None

    def load_configuration(self) -> Dict[str, Any]:
        """Load configuration from environment variables."""
        config = {}

        for key, value in os.environ.items():
            if key.startswith(self.prefix):
                # Remove prefix and convert to lowercase with dots
                config_key = key[len(self.prefix) :].lower().replace("_", ".")

                config[config_key] = self._parse_env_value(value)

        self._cached_config = config
        self._last_check = time.time()
        return config

    def get_source_priority(self) -> int:
        """Get source priority."""
        return self.priority

    def get_source_name(self) -> str:
        """Get source name."""
        return f"EnvironmentVariables(prefix={self.prefix})"

    def supports_hot_reload(self) -> bool:
        """Environment variables don't support hot reload."""
        return False

    def get_last_modified(self) -> Optional[float]:
        """Get last check time."""
        return self._last_check

    def is_available(self) -> bool:
        """Environment variables are always available."""
        return True

    @staticmethod
    def _parse_env_value(raw_value: str) -> Any:
        """Parse environment variable values, preserving simple scalars."""

        stripped = raw_value.strip()
        if not stripped:
            return raw_value

        if stripped[0] in "[{":
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError:
                return raw_value

            if isinstance(parsed, (list, dict)):
                return parsed

        return raw_value


class JsonFileSource:
    """Configuration source that reads from JSON files."""

    def __init__(
        self, file_path: Union[str, Path], priority: int = SourcePriority.NORMAL.value
    ):
        """
        Initialize JSON file source.

        Args:
            file_path: Path to JSON configuration file
            priority: Source priority level
        """
        self.file_path = Path(file_path)
        self.priority = priority
        self._last_modified: Optional[float] = None
        self._cached_config: Optional[Dict[str, Any]] = None

    def load_configuration(self) -> Dict[str, Any]:
        """Load configuration from JSON file."""
        if not self.file_path.exists():
            raise ConfigurationSourceError(f"JSON file not found: {self.file_path}")

        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                config = json.load(f)

            self._last_modified = self.file_path.stat().st_mtime
            self._cached_config = config
            return config

        except json.JSONDecodeError as e:
            raise ConfigurationSourceError(f"Invalid JSON in {self.file_path}: {e}")
        except Exception as e:
            raise ConfigurationSourceError(f"Error reading {self.file_path}: {e}")

    def get_source_priority(self) -> int:
        """Get source priority."""
        return self.priority

    def get_source_name(self) -> str:
        """Get source name."""
        return f"JsonFile({self.file_path})"

    def supports_hot_reload(self) -> bool:
        """JSON files support hot reload."""
        return True

    def get_last_modified(self) -> Optional[float]:
        """Get file modification time."""
        try:
            return self.file_path.stat().st_mtime
        except OSError:
            return None

    def is_available(self) -> bool:
        """Check if file exists and is readable."""
        return self.file_path.exists() and self.file_path.is_file()


class YamlFileSource:
    """Configuration source that reads from YAML files."""

    def __init__(
        self, file_path: Union[str, Path], priority: int = SourcePriority.NORMAL.value
    ):
        """
        Initialize YAML file source.

        Args:
            file_path: Path to YAML configuration file
            priority: Source priority level
        """
        if not YAML_AVAILABLE:
            raise ConfigurationSourceError("PyYAML is required for YAML file support")

        self.file_path = Path(file_path)
        self.priority = priority
        self._last_modified: Optional[float] = None
        self._cached_config: Optional[Dict[str, Any]] = None

    def load_configuration(self) -> Dict[str, Any]:
        """Load configuration from YAML file."""
        if not self.file_path.exists():
            raise ConfigurationSourceError(f"YAML file not found: {self.file_path}")

        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                import yaml as yaml_module

                config = yaml_module.safe_load(f) or {}

            self._last_modified = self.file_path.stat().st_mtime
            self._cached_config = config
            return config

        except Exception as e:
            if "yaml" in str(type(e)).lower():
                raise ConfigurationSourceError(f"Invalid YAML in {self.file_path}: {e}")
            else:
                raise ConfigurationSourceError(f"Error reading {self.file_path}: {e}")

    def get_source_priority(self) -> int:
        """Get source priority."""
        return self.priority

    def get_source_name(self) -> str:
        """Get source name."""
        return f"YamlFile({self.file_path})"

    def supports_hot_reload(self) -> bool:
        """YAML files support hot reload."""
        return True

    def get_last_modified(self) -> Optional[float]:
        """Get file modification time."""
        try:
            return self.file_path.stat().st_mtime
        except OSError:
            return None

    def is_available(self) -> bool:
        """Check if file exists and is readable."""
        return self.file_path.exists() and self.file_path.is_file()


class CommandLineSource:
    """Configuration source that reads from command-line arguments."""

    def __init__(
        self,
        args: Optional[List[str]] = None,
        priority: int = SourcePriority.HIGHEST.value,
    ):
        """
        Initialize command-line source.

        Args:
            args: Command-line arguments (defaults to sys.argv)
            priority: Source priority level
        """
        self.args = args or sys.argv[1:]
        self.priority = priority
        self._cached_config: Optional[Dict[str, Any]] = None

    def load_configuration(self) -> Dict[str, Any]:
        """Load configuration from command-line arguments."""
        config = {}

        # Parse arguments in the format --config.key=value
        for arg in self.args:
            if arg.startswith("--config."):
                try:
                    # Remove --config. prefix
                    key_value = arg[9:]
                    if "=" in key_value:
                        key, value = key_value.split("=", 1)
                        config[key] = self._parse_argument_value(value)
                except Exception as e:
                    logger.warning(f"Failed to parse command-line argument {arg}: {e}")

        self._cached_config = config
        return config

    def get_source_priority(self) -> int:
        """Get source priority."""
        return self.priority

    def get_source_name(self) -> str:
        """Get source name."""
        return "CommandLine"

    def supports_hot_reload(self) -> bool:
        """Command-line arguments don't support hot reload."""
        return False

    def get_last_modified(self) -> Optional[float]:
        """Command-line arguments don't have modification time."""
        return None

    def is_available(self) -> bool:
        """Command-line arguments are always available."""
        return True

    @staticmethod
    def _parse_argument_value(value: str) -> Any:
        """Parse command-line values with minimal coercion."""

        stripped = value.strip()
        lower = stripped.lower()

        if lower in {"true", "false"}:
            return lower == "true"

        if stripped and stripped[0] in "[{":
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError:
                return stripped

            if isinstance(parsed, (list, dict, bool)):
                return parsed

        return stripped


class DefaultsSource:
    """Configuration source that provides default values."""

    def __init__(
        self, defaults: Dict[str, Any], priority: int = SourcePriority.LOWEST.value
    ):
        """
        Initialize defaults source.

        Args:
            defaults: Default configuration values
            priority: Source priority level
        """
        self.defaults = deepcopy(defaults)
        self.priority = priority

    def load_configuration(self) -> Dict[str, Any]:
        """Load default configuration."""
        return deepcopy(self.defaults)

    def get_source_priority(self) -> int:
        """Get source priority."""
        return self.priority

    def get_source_name(self) -> str:
        """Get source name."""
        return "Defaults"

    def supports_hot_reload(self) -> bool:
        """Defaults don't support hot reload."""
        return False

    def get_last_modified(self) -> Optional[float]:
        """Defaults don't have modification time."""
        return None

    def is_available(self) -> bool:
        """Defaults are always available."""
        return True


# Thread-local storage for configuration context
_thread_local = local()


def get_current_configuration_context() -> Optional[str]:
    """Get the current configuration context for this thread."""
    return getattr(_thread_local, "config_context", None)


def set_current_configuration_context(context: Optional[str]) -> None:
    """Set the current configuration context for this thread."""
    _thread_local.config_context = context


class ConfigurationProvider:
    """
    High-performance configuration provider with multiple sources and hot-reloading.

    Provides comprehensive configuration management with:
    - Multiple configuration sources with configurable precedence
    - Type-safe configuration access with automatic conversion
    - Hierarchical configuration merging
    - Hot-reloading of file-based configuration sources
    - Observer pattern for configuration change notifications
    - High-performance caching with TTL support
    - Thread-safe operations optimized for game environments

    Example:
        >>> provider = ConfigurationProvider()
        >>> provider.add_source(JsonFileSource("config/game.json"))
        >>> provider.add_source(EnvironmentVariableSource("KAIJU_"))
        >>> provider.load_configuration()
        >>>
        >>> # Type-safe access
        >>> max_players = provider.get("game.max_players", int, default=4)
        >>> server_host = provider.get("server.host", str, default="localhost")
    """

    def __init__(self, enable_cache: bool = True, cache_ttl: Optional[float] = 300.0):
        """
        Initialize configuration provider.

        Args:
            enable_cache: Enable configuration caching
            cache_ttl: Default cache TTL in seconds
        """
        # Core configuration storage
        self._config_container = ConcurrentConfigurationContainer()

        # Configuration sources
        self._sources: List[IConfigurationSource] = []
        self._sources_lock = RLock()

        # Caching system
        self._cache_enabled = enable_cache
        self._cache = ConfigurationCache(cache_ttl) if enable_cache else None

        # Observer system
        self._observers: Dict[str, IConfigurationObserver] = {}
        self._observers_lock = RLock()

        # Hot-reloading system
        self._hot_reload_enabled = False
        self._file_watchers: Dict[str, float] = {}  # file_path -> last_modified
        self._reload_thread: Optional[threading.Thread] = None
        self._reload_stop_event = threading.Event()

        # Performance monitoring
        self._access_count = 0
        self._access_times: List[float] = []
        self._reload_count = 0
        self._stats_lock = RLock()

        # Configuration validation
        self._validators: List[IConfigurationValidator] = []

        logger.info("ConfigurationProvider initialized")

    def add_source(self, source: IConfigurationSource) -> None:
        """
        Add a configuration source.

        Args:
            source: Configuration source to add
        """
        with self._sources_lock:
            self._sources.append(source)
            # Sort sources by priority (highest first)
            self._sources.sort(key=lambda s: s.get_source_priority(), reverse=True)

        logger.debug(f"Added configuration source: {source.get_source_name()}")

    def remove_source(self, source: IConfigurationSource) -> bool:
        """
        Remove a configuration source.

        Args:
            source: Configuration source to remove

        Returns:
            True if source was removed, False if not found
        """
        with self._sources_lock:
            try:
                self._sources.remove(source)
                logger.debug(
                    f"Removed configuration source: {source.get_source_name()}"
                )
                return True
            except ValueError:
                return False

    def add_validator(self, validator: IConfigurationValidator) -> None:
        """Add a configuration validator."""
        self._validators.append(validator)
        logger.debug(f"Added configuration validator: {type(validator).__name__}")

    def load_configuration(self, force_reload: bool = False) -> bool:
        """
        Load configuration from all sources.

        Args:
            force_reload: Force reload even if sources haven't changed

        Returns:
            True if configuration was loaded successfully
        """
        start_time = time.perf_counter_ns()

        load_errors: List[str] = []

        try:
            # Clear existing configuration
            self._config_container.clear()

            # Load from all sources in priority order (lowest to highest)
            sources_to_load = []
            with self._sources_lock:
                sources_to_load = sorted(
                    self._sources, key=lambda s: s.get_source_priority()
                )

            merged_config = {}
            loaded_sources = []

            for source in sources_to_load:
                if not source.is_available():
                    logger.warning(
                        f"Configuration source not available: {source.get_source_name()}"
                    )
                    continue

                try:
                    source_config = source.load_configuration()
                    if source_config:
                        # Deep merge configuration
                        self._deep_merge_dict(merged_config, source_config)
                        loaded_sources.append(source.get_source_name())
                        logger.debug(
                            f"Loaded configuration from: {source.get_source_name()}"
                        )

                except Exception as e:
                    logger.error(
                        f"Failed to load configuration from {source.get_source_name()}: {e}"
                    )
                    if isinstance(e, ConfigurationSourceError):
                        load_errors.append(source.get_source_name())
                    continue

            if load_errors and not loaded_sources:
                logger.error(
                    "Configuration load aborted; failed sources: %s",
                    ", ".join(load_errors),
                )
                return False

            # Validate merged configuration
            validation_result = self._validate_configuration(merged_config)
            if not validation_result.is_valid:
                logger.error(
                    f"Configuration validation failed: {validation_result.errors}"
                )
                return False

            # Update configuration container
            self._config_container.merge_deep(merged_config)

            # Clear cache if enabled
            if self._cache_enabled and self._cache:
                self._cache.invalidate()

            # Update performance statistics
            load_time = time.perf_counter_ns() - start_time
            with self._stats_lock:
                self._reload_count += 1

            logger.info(
                f"Configuration loaded successfully from {len(loaded_sources)} sources in {load_time / 1_000_000:.2f}ms"
            )
            return True

        except Exception as e:
            logger.error(f"Failed to load configuration: {e}")
            return False

    def _deep_merge_dict(self, target: Dict[str, Any], source: Dict[str, Any]) -> None:
        """Recursively merge dictionaries, expanding dotted keys."""
        for key, value in source.items():
            if isinstance(key, str) and "." in key:
                self._merge_dotted_key(target, key, value)
                continue

            if (
                key in target
                and isinstance(target[key], dict)
                and isinstance(value, dict)
            ):
                self._deep_merge_dict(target[key], value)
            else:
                target[key] = deepcopy(value)

    def _merge_dotted_key(
        self, target: Dict[str, Any], dotted_key: str, value: Any
    ) -> None:
        """Expand and merge dotted keys into nested dictionaries."""

        segments = dotted_key.split(".")
        current = target

        for segment in segments[:-1]:
            existing = current.get(segment)
            if not isinstance(existing, dict):
                current[segment] = {}
            current = current[segment]

        leaf = segments[-1]
        if isinstance(value, dict):
            existing_leaf = current.get(leaf)
            if not isinstance(existing_leaf, dict):
                existing_leaf = {}
            current[leaf] = deepcopy(existing_leaf)
            self._deep_merge_dict(current[leaf], value)
        else:
            current[leaf] = deepcopy(value)

    def _validate_configuration(self, config: Dict[str, Any]) -> ValidationResult:
        """Validate configuration using all registered validators."""
        result = ValidationResult(is_valid=True)

        for validator in self._validators:
            try:
                validator_result = validator.validate(config)
                if not validator_result.is_valid:
                    result.is_valid = False
                    result.errors.extend(validator_result.errors)
                result.warnings.extend(validator_result.warnings)
            except Exception as e:
                result.add_error(f"Validator {type(validator).__name__} failed: {e}")

        return result

    def get(
        self, key: str, target_type: Type[T] = str, default: Optional[T] = None
    ) -> T:
        """
        Get configuration value with type-safe conversion.

        Args:
            key: Configuration key (supports dot notation)
            target_type: Target type for conversion
            default: Default value if key not found

        Returns:
            Configuration value converted to target type

        Raises:
            ConfigurationNotFoundError: If key not found and no default
            ConfigurationTypeError: If type conversion fails
        """
        start_time = time.perf_counter_ns()

        try:
            # Check cache first
            cache_key = f"{key}:{target_type.__name__}"
            if self._cache_enabled and self._cache:
                cached_value = self._cache.get(cache_key)
                if cached_value is not None:
                    return cached_value

            # Get raw value from configuration
            raw_value = self._config_container.get_nested(key)

            if raw_value is None:
                if default is not None:
                    return default
                raise ConfigurationNotFoundError(f"Configuration key '{key}' not found")

            # Convert to target type
            converted_value = TypeConverter.convert_value(raw_value, target_type)

            # Cache the converted value
            if self._cache_enabled and self._cache:
                self._cache.set(cache_key, converted_value)

            # Update performance statistics
            access_time = time.perf_counter_ns() - start_time
            with self._stats_lock:
                self._access_count += 1
                self._access_times.append(access_time)
                if len(self._access_times) > 1000:
                    self._access_times.pop(0)

            return converted_value

        except Exception as e:
            logger.error(f"Failed to get configuration '{key}': {e}")
            if default is not None:
                return default
            raise

    def set(self, key: str, value: Any) -> None:
        """
        Set configuration value.

        Args:
            key: Configuration key (supports dot notation)
            value: Value to set
        """
        old_value = self._config_container.get_nested(key)
        self._config_container.set_nested(key, value)

        # Invalidate cache
        if self._cache_enabled and self._cache:
            self._cache.invalidate()

        # Notify observers
        self._notify_observers(key, old_value, value, "manual")

        logger.debug(f"Set configuration '{key}' = {value}")

    def has(self, key: str) -> bool:
        """
        Check if configuration key exists.

        Args:
            key: Configuration key (supports dot notation)

        Returns:
            True if key exists, False otherwise
        """
        return self._config_container.get_nested(key) is not None

    def get_all(self) -> Dict[str, Any]:
        """Get all configuration as a dictionary."""
        return self._config_container.to_dict()

    def add_observer(self, observer: IConfigurationObserver) -> None:
        """
        Add configuration change observer.

        Args:
            observer: Observer to add
        """
        with self._observers_lock:
            self._observers[observer.get_observer_id()] = observer

        logger.debug(f"Added configuration observer: {observer.get_observer_id()}")

    def remove_observer(self, observer: IConfigurationObserver) -> bool:
        """
        Remove configuration change observer.

        Args:
            observer: Observer to remove

        Returns:
            True if observer was removed, False if not found
        """
        with self._observers_lock:
            observer_id = observer.get_observer_id()
            if observer_id in self._observers:
                del self._observers[observer_id]
                logger.debug(f"Removed configuration observer: {observer_id}")
                return True
            return False

    def _notify_observers(
        self, key: str, old_value: Any, new_value: Any, source: str
    ) -> None:
        """Notify all observers of configuration changes."""
        if old_value == new_value:
            return

        changes = ConfigurationChanges(source=source)
        changes.add_change(key, old_value, new_value, source)

        with self._observers_lock:
            for observer in self._observers.values():
                try:
                    observer.on_configuration_changed(changes)
                except Exception as e:
                    logger.error(f"Observer {observer.get_observer_id()} failed: {e}")

    def enable_hot_reload(self, check_interval: float = 1.0) -> None:
        """
        Enable hot-reloading of file-based configuration sources.

        Args:
            check_interval: Interval in seconds between file checks
        """
        if self._hot_reload_enabled:
            return

        self._hot_reload_enabled = True
        self._reload_stop_event.clear()

        def reload_worker():
            while not self._reload_stop_event.wait(check_interval):
                try:
                    self._check_and_reload_sources()
                except Exception as e:
                    logger.error(f"Hot reload check failed: {e}")

        self._reload_thread = threading.Thread(target=reload_worker, daemon=True)
        self._reload_thread.start()

        logger.info(f"Hot-reloading enabled with {check_interval}s interval")

    def disable_hot_reload(self) -> None:
        """Disable hot-reloading."""
        if not self._hot_reload_enabled:
            return

        self._hot_reload_enabled = False
        self._reload_stop_event.set()

        if self._reload_thread and self._reload_thread.is_alive():
            self._reload_thread.join(timeout=5.0)

        logger.info("Hot-reloading disabled")

    def _check_and_reload_sources(self) -> None:
        """Check file sources for changes and reload if necessary."""
        sources_to_reload = []

        with self._sources_lock:
            for source in self._sources:
                if not source.supports_hot_reload():
                    continue

                source_name = source.get_source_name()
                current_modified = source.get_last_modified()

                if current_modified is None:
                    continue

                last_known = self._file_watchers.get(source_name)

                if last_known is None or current_modified > last_known:
                    sources_to_reload.append(source)
                    self._file_watchers[source_name] = current_modified

        if sources_to_reload:
            logger.info(
                f"Reloading {len(sources_to_reload)} changed configuration sources"
            )
            old_config = self._config_container.to_dict()

            # Reload configuration
            if self.load_configuration(force_reload=True):
                new_config = self._config_container.to_dict()
                self._detect_and_notify_changes(old_config, new_config)

    def _detect_and_notify_changes(
        self, old_config: Dict[str, Any], new_config: Dict[str, Any]
    ) -> None:
        """Detect changes between configurations and notify observers."""
        changes = ConfigurationChanges(source="hot_reload")

        # Find all keys in both configurations
        all_keys = set()
        self._collect_keys(old_config, all_keys)
        self._collect_keys(new_config, all_keys)

        for key in all_keys:
            old_value = self._get_nested_value(old_config, key)
            new_value = self._get_nested_value(new_config, key)

            if old_value != new_value:
                changes.add_change(key, old_value, new_value, "hot_reload")

        if changes.changes:
            with self._observers_lock:
                for observer in self._observers.values():
                    try:
                        observer.on_configuration_changed(changes)
                    except Exception as e:
                        logger.error(
                            f"Observer {observer.get_observer_id()} failed: {e}"
                        )

    def _collect_keys(
        self, config: Dict[str, Any], keys: set, prefix: str = ""
    ) -> None:
        """Recursively collect all configuration keys."""
        for key, value in config.items():
            full_key = f"{prefix}.{key}" if prefix else key
            keys.add(full_key)

            if isinstance(value, dict):
                self._collect_keys(value, keys, full_key)

    def _get_nested_value(self, config: Dict[str, Any], key: str) -> Any:
        """Get nested value from configuration dictionary."""
        keys = key.split(".")
        value = config

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return None

    def get_statistics(self) -> ConfigurationStats:
        """
        Get comprehensive configuration statistics.

        Returns:
            ConfigurationStats with performance and usage metrics
        """
        with self._stats_lock:
            avg_access_time = (
                sum(self._access_times) / len(self._access_times)
                if self._access_times
                else 0.0
            )

            active_sources = 0
            with self._sources_lock:
                active_sources = sum(1 for s in self._sources if s.is_available())

            cache_stats = CacheStats()
            if self._cache_enabled and self._cache:
                cache_stats = self._cache.get_stats()

            return ConfigurationStats(
                total_sources=len(self._sources),
                active_sources=active_sources,
                configuration_keys=len(self._config_container.keys()),
                cache_stats=cache_stats,
                reload_count=self._reload_count,
                observer_count=len(self._observers),
                average_access_time_ns=avg_access_time,
                memory_usage_bytes=self._estimate_memory_usage(),
            )

    def _estimate_memory_usage(self) -> int:
        """Estimate memory usage of the configuration provider."""
        base_size = 2048  # Base provider overhead
        config_size = sys.getsizeof(self._config_container.to_dict())
        cache_size = 0

        if self._cache_enabled and self._cache:
            cache_stats = self._cache.get_stats()
            cache_size = cache_stats.memory_usage_bytes

        return base_size + config_size + cache_size

    def reload(self) -> bool:
        """
        Manually reload configuration from all sources.

        Returns:
            True if reload was successful
        """
        return self.load_configuration(force_reload=True)

    def clear_cache(self) -> None:
        """Clear the configuration cache."""
        if self._cache_enabled and self._cache:
            self._cache.invalidate()
            logger.debug("Configuration cache cleared")

    @staticmethod
    def _coerce_bool_toggle(value: Any, default: bool) -> bool:
        """Coerce a configuration toggle into a boolean with sane defaults."""

        if isinstance(value, bool):
            return value

        if isinstance(value, (int, float)):
            return bool(value)

        if isinstance(value, str):
            normalized = value.strip().lower()
            if not normalized:
                return default

            true_tokens = {"1", "true", "yes", "on", "enabled"}
            false_tokens = {"0", "false", "no", "off", "disabled"}

            if normalized in true_tokens:
                return True
            if normalized in false_tokens:
                return False

        return default

    def get_boolean_toggle(
        self,
        *,
        env_var: str,
        config_key: Optional[str] = None,
        default: bool = False,
    ) -> bool:
        """Resolve a boolean toggle using configuration sources and environment."""

        # Configuration value wins if present and coercible.
        if config_key:
            try:
                value = self.get(config_key)
                coerced = self._coerce_bool_toggle(value, default)
                return coerced
            except (ConfigurationNotFoundError, ConfigurationTypeError):
                logger.debug(
                    "Boolean toggle '%s' not present or invalid; falling back to env '%s'",
                    config_key,
                    env_var,
                )
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning(
                    "Unexpected error resolving toggle '%s': %s", config_key, exc
                )

        # Support overrides mapped to the environment variable name.
        if self.has(env_var):
            try:
                value = self.get(env_var)
                return self._coerce_bool_toggle(value, default)
            except (ConfigurationNotFoundError, ConfigurationTypeError):
                logger.debug(
                    "Toggle override '%s' invalid; using environment fallback",
                    env_var,
                )
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning(
                    "Unexpected error resolving toggle override '%s': %s",
                    env_var,
                    exc,
                )

        env_value = os.environ.get(env_var)
        if env_value is not None:
            return self._coerce_bool_toggle(env_value, default)

        return default

    def get_legacy_adapter_diagnostics_enabled(self, default: bool = True) -> bool:
        """Return whether legacy adapter diagnostics should be active."""

        return self.get_boolean_toggle(
            env_var="KJ_DIAG_ENABLE",
            config_key="diagnostics.legacy_adapter.enabled",
            default=default,
        )

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit with cleanup."""
        self.disable_hot_reload()

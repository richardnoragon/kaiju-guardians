# ConfigurationProvider API Documentation

## Kaiju Guardians: Earth's Protectors - Configuration Management System

> **Version**: 1.0.0  
> **Date**: 2025-08-10  
> **Status**: Production Ready

---

## 📋 Overview

The ConfigurationProvider system provides comprehensive configuration management for the Kaiju Guardians game with:

- **Multiple Configuration Sources**: Environment variables, JSON files, YAML files, command-line arguments, and defaults
- **Hierarchical Merging**: Configurable precedence rules for source priority
- **Type-Safe Access**: Automatic type conversion with validation
- **High Performance**: Sub-millisecond configuration access with caching
- **Hot-Reloading**: Automatic detection and reloading of configuration changes
- **Observer Pattern**: Configuration change notifications
- **Thread-Safety**: Optimized for concurrent game environments

---

## 🚀 Quick Start

### Basic Usage

```python
from src.kaiju_guardians.core.configuration_provider import (
    ConfigurationProvider,
    DefaultsSource,
    JsonFileSource,
    EnvironmentVariableSource
)

# Create provider
provider = ConfigurationProvider()

# Add configuration sources (in priority order)
provider.add_source(DefaultsSource({
    "game": {"title": "Kaiju Guardians", "max_players": 4},
    "graphics": {"resolution": "1920x1080", "fullscreen": False}
}))
provider.add_source(JsonFileSource("config/game.json"))
provider.add_source(EnvironmentVariableSource("KAIJU_"))

# Load configuration
provider.load_configuration()

# Type-safe access
max_players = provider.get("game.max_players", int)
resolution = provider.get("graphics.resolution", str)
debug_mode = provider.get("debug", bool, default=False)
```

### With Hot-Reloading

```python
# Enable hot-reloading for file-based sources
provider.enable_hot_reload(check_interval=1.0)

# Configuration will automatically reload when files change
# Use context manager for automatic cleanup
with provider:
    # Your game logic here
    while game_running:
        current_resolution = provider.get("graphics.resolution", str)
        # Hot-reloading will update this automatically
```

---

## 🏗️ Core Classes

### ConfigurationProvider

The main configuration management class.

#### Constructor

```python
def __init__(self, enable_cache: bool = True, cache_ttl: Optional[float] = 300.0)
```

**Parameters:**
- `enable_cache`: Enable configuration value caching (default: True)
- `cache_ttl`: Default cache TTL in seconds (default: 300.0)

#### Methods

##### Configuration Management

```python
def add_source(self, source: IConfigurationSource) -> None
```
Add a configuration source. Sources are automatically sorted by priority.

```python
def load_configuration(self, force_reload: bool = False) -> bool
```
Load configuration from all sources. Returns True if successful.

```python
def reload() -> bool
```
Manually reload configuration from all sources.

##### Configuration Access

```python
def get(self, key: str, target_type: Type[T] = str, default: Optional[T] = None) -> T
```
Get configuration value with type-safe conversion.

**Parameters:**
- `key`: Configuration key (supports dot notation, e.g., "server.host")
- `target_type`: Target type for conversion (str, int, float, bool, list, dict, Path)
- `default`: Default value if key not found

**Returns:** Configuration value converted to target type

**Raises:**
- `ConfigurationNotFoundError`: If key not found and no default provided
- `ConfigurationTypeError`: If type conversion fails

```python
def set(self, key: str, value: Any) -> None
```
Set configuration value manually.

```python
def has(self, key: str) -> bool
```
Check if configuration key exists.

```python
def get_all() -> Dict[str, Any]
```
Get all configuration as a dictionary.

##### Hot-Reloading

```python
def enable_hot_reload(self, check_interval: float = 1.0) -> None
```
Enable hot-reloading of file-based configuration sources.

```python
def disable_hot_reload() -> None
```
Disable hot-reloading.

##### Observers

```python
def add_observer(self, observer: IConfigurationObserver) -> None
```
Add configuration change observer.

```python
def remove_observer(self, observer: IConfigurationObserver) -> bool
```
Remove configuration change observer.

##### Validation

```python
def add_validator(self, validator: IConfigurationValidator) -> None
```
Add configuration validator.

##### Statistics

```python
def get_statistics() -> ConfigurationStats
```
Get comprehensive configuration statistics.

```python
def clear_cache() -> None
```
Clear the configuration cache.

---

## 📦 Configuration Sources

### DefaultsSource

Provides default configuration values.

```python
from src.kaiju_guardians.core.configuration_provider import DefaultsSource, SourcePriority

defaults = {
    "server": {"host": "localhost", "port": 8080},
    "debug": False
}

source = DefaultsSource(defaults, priority=SourcePriority.LOWEST.value)
```

### JsonFileSource

Reads configuration from JSON files.

```python
from src.kaiju_guardians.core.configuration_provider import JsonFileSource

source = JsonFileSource("config/game.json")
# Supports hot-reloading automatically
```

### YamlFileSource

Reads configuration from YAML files (requires PyYAML).

```python
from src.kaiju_guardians.core.configuration_provider import YamlFileSource

source = YamlFileSource("config/game.yaml")
# Supports hot-reloading automatically
```

### EnvironmentVariableSource

Reads configuration from environment variables.

```python
from src.kaiju_guardians.core.configuration_provider import EnvironmentVariableSource

# Reads variables with KAIJU_ prefix
# KAIJU_SERVER_HOST -> server.host
# KAIJU_DEBUG -> debug
source = EnvironmentVariableSource("KAIJU_")
```

### CommandLineSource

Reads configuration from command-line arguments.

```python
from src.kaiju_guardians.core.configuration_provider import CommandLineSource

# Parses arguments like: --config.server.host=localhost --config.debug=true
source = CommandLineSource()
```

---

## 🔧 Type Conversion

The system automatically converts configuration values to the requested type:

### Supported Types

```python
# String conversion
host = provider.get("server.host", str)  # Any value -> string

# Numeric conversion
port = provider.get("server.port", int)  # "8080" -> 8080
timeout = provider.get("timeout", float)  # "30.5" -> 30.5

# Boolean conversion
debug = provider.get("debug", bool)  # "true", "1", "yes" -> True

# List conversion
features = provider.get("features", list)  # "auth,logging" -> ["auth", "logging"]
# Or JSON: '["auth", "logging"]' -> ["auth", "logging"]

# Dict conversion
metadata = provider.get("metadata", dict)  # '{"key": "value"}' -> {"key": "value"}

# Path conversion
config_dir = provider.get("config.dir", Path)  # "/path/to/config" -> Path("/path/to/config")
```

### Custom Type Conversion

```python
from src.kaiju_guardians.core.configuration_provider import TypeConverter

# Extend TypeConverter for custom types
class CustomTypeConverter(TypeConverter):
    @staticmethod
    def convert_value(value: Any, target_type: Type[T]) -> T:
        if target_type == MyCustomType:
            return MyCustomType.from_string(str(value))
        return TypeConverter.convert_value(value, target_type)
```

---

## 👀 Configuration Observers

Implement the `IConfigurationObserver` interface to receive configuration change notifications:

```python
from src.kaiju_guardians.core.configuration_provider import IConfigurationObserver, ConfigurationChanges

class GameConfigObserver:
    def __init__(self, game_engine):
        self.game_engine = game_engine
    
    def on_configuration_changed(self, changes: ConfigurationChanges) -> None:
        for change in changes.changes:
            if change.key.startswith("graphics."):
                self.game_engine.update_graphics_settings()
            elif change.key.startswith("audio."):
                self.game_engine.update_audio_settings()
    
    def get_observer_id(self) -> str:
        return "game_config_observer"

# Register observer
observer = GameConfigObserver(game_engine)
provider.add_observer(observer)
```

---

## ✅ Configuration Validation

Implement the `IConfigurationValidator` interface for custom validation:

```python
from src.kaiju_guardians.core.configuration_provider import IConfigurationValidator, ValidationResult

class GameConfigValidator:
    def validate(self, config: Dict[str, Any]) -> ValidationResult:
        result = ValidationResult(is_valid=True)
        
        # Validate max players
        max_players = config.get("game", {}).get("max_players", 4)
        if not isinstance(max_players, int) or max_players < 1 or max_players > 8:
            result.add_error("game.max_players must be between 1 and 8")
        
        # Validate resolution
        resolution = config.get("graphics", {}).get("resolution", "")
        if not re.match(r'^\d+x\d+$', resolution):
            result.add_warning("graphics.resolution should be in format 'WIDTHxHEIGHT'")
        
        return result
    
    def get_schema(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "game": {
                    "type": "object",
                    "properties": {
                        "max_players": {"type": "integer", "minimum": 1, "maximum": 8}
                    }
                }
            }
        }

# Register validator
validator = GameConfigValidator()
provider.add_validator(validator)
```

---

## 📊 Performance Characteristics

### Target Performance Metrics

- **Configuration Access**: < 1000ns (cached values)
- **Configuration Reload**: < 100ms (typical configuration)
- **Memory Overhead**: < 2MB (typical game configuration)
- **Hot-Reload Detection**: < 1 second (file-based sources)

### Optimization Tips

1. **Enable Caching**: Keep caching enabled for frequently accessed values
2. **Minimize Sources**: Use only necessary configuration sources
3. **Batch Access**: Access related configuration values together
4. **Use Appropriate Types**: Request the correct type to avoid conversion overhead

```python
# Good: Direct type access
max_players = provider.get("game.max_players", int)

# Less efficient: String conversion then manual parsing
max_players_str = provider.get("game.max_players", str)
max_players = int(max_players_str)
```

---

## 🔒 Thread Safety

The ConfigurationProvider is fully thread-safe and optimized for concurrent access:

```python
import threading

def game_thread():
    while running:
        # Safe to access from multiple threads
        current_difficulty = provider.get("game.difficulty", str)
        process_game_logic(current_difficulty)

def ui_thread():
    while running:
        # Safe concurrent access
        resolution = provider.get("graphics.resolution", str)
        update_ui_resolution(resolution)

# Start multiple threads
threading.Thread(target=game_thread).start()
threading.Thread(target=ui_thread).start()
```

---

## 🚨 Error Handling

### Exception Types

```python
from src.kaiju_guardians.core.configuration_provider import (
    ConfigurationError,           # Base exception
    ConfigurationSourceError,     # Source loading failed
    ConfigurationNotFoundError,   # Key not found
    ConfigurationTypeError,       # Type conversion failed
    ConfigurationValidationError  # Validation failed
)

try:
    value = provider.get("missing.key", int)
except ConfigurationNotFoundError:
    # Handle missing configuration
    value = default_value
except ConfigurationTypeError as e:
    # Handle type conversion error
    logger.error(f"Invalid configuration type: {e}")
    value = fallback_value
```

### Best Practices

1. **Always Provide Defaults**: Use default values for optional configuration
2. **Validate Early**: Add validators to catch configuration errors at startup
3. **Handle Gracefully**: Don't let configuration errors crash the game
4. **Log Appropriately**: Log configuration issues for debugging

```python
# Good: Defensive configuration access
def get_max_players() -> int:
    try:
        return provider.get("game.max_players", int, default=4)
    except ConfigurationTypeError:
        logger.warning("Invalid max_players configuration, using default")
        return 4

# Good: Validation at startup
if not provider.load_configuration():
    logger.error("Failed to load configuration, using defaults")
    # Continue with default configuration
```

---

## 🎮 Game Integration Examples

### Complete Game Configuration Setup

```python
from src.kaiju_guardians.core.configuration_provider import *

def setup_game_configuration():
    """Set up complete game configuration system."""
    
    # Create provider
    provider = ConfigurationProvider(enable_cache=True, cache_ttl=300.0)
    
    # Add sources in priority order (lowest to highest)
    
    # 1. Defaults (lowest priority)
    defaults = {
        "game": {
            "title": "Kaiju Guardians: Earth's Protectors",
            "version": "1.0.0",
            "max_players": 4,
            "difficulty": "normal",
            "auto_save": True
        },
        "graphics": {
            "resolution": "1920x1080",
            "fullscreen": False,
            "vsync": True,
            "quality": "high",
            "fps_limit": 60
        },
        "audio": {
            "master_volume": 1.0,
            "music_volume": 0.8,
            "sfx_volume": 0.9,
            "voice_volume": 1.0
        },
        "controls": {
            "mouse_sensitivity": 1.0,
            "invert_y": False,
            "key_bindings": {
                "move_forward": "W",
                "move_backward": "S",
                "move_left": "A",
                "move_right": "D",
                "jump": "SPACE",
                "attack": "MOUSE_LEFT"
            }
        }
    }
    provider.add_source(DefaultsSource(defaults))
    
    # 2. System configuration file
    provider.add_source(JsonFileSource("config/system.json"))
    
    # 3. User configuration file
    user_config_path = Path.home() / ".kaiju_guardians" / "config.json"
    if user_config_path.exists():
        provider.add_source(JsonFileSource(user_config_path))
    
    # 4. Environment variables (higher priority)
    provider.add_source(EnvironmentVariableSource("KAIJU_"))
    
    # 5. Command line arguments (highest priority)
    provider.add_source(CommandLineSource())
    
    # Add validation
    provider.add_validator(GameConfigValidator())
    
    # Load configuration
    if not provider.load_configuration():
        raise RuntimeError("Failed to load game configuration")
    
    # Enable hot-reloading for development
    if provider.get("debug", bool, default=False):
        provider.enable_hot_reload(check_interval=1.0)
    
    return provider

# Usage in game initialization
def initialize_game():
    config = setup_game_configuration()
    
    # Initialize game systems with configuration
    graphics_engine = GraphicsEngine(
        resolution=config.get("graphics.resolution", str),
        fullscreen=config.get("graphics.fullscreen", bool),
        quality=config.get("graphics.quality", str)
    )
    
    audio_engine = AudioEngine(
        master_volume=config.get("audio.master_volume", float),
        music_volume=config.get("audio.music_volume", float)
    )
    
    game_engine = GameEngine(
        max_players=config.get("game.max_players", int),
        difficulty=config.get("game.difficulty", str)
    )
    
    return Game(config, graphics_engine, audio_engine, game_engine)
```

### Dynamic Configuration Updates

```python
class GameSettingsManager:
    """Manages dynamic game settings updates."""
    
    def __init__(self, config_provider: ConfigurationProvider):
        self.config = config_provider
        self.config.add_observer(self)
    
    def on_configuration_changed(self, changes: ConfigurationChanges) -> None:
        """Handle configuration changes."""
        for change in changes.changes:
            self.handle_setting_change(change.key, change.new_value)
    
    def handle_setting_change(self, key: str, value: Any) -> None:
        """Handle individual setting changes."""
        if key == "graphics.resolution":
            self.update_resolution(value)
        elif key == "graphics.fullscreen":
            self.update_fullscreen(value)
        elif key.startswith("audio."):
            self.update_audio_setting(key, value)
        elif key.startswith("controls."):
            self.update_control_setting(key, value)
    
    def update_resolution(self, resolution: str) -> None:
        """Update graphics resolution."""
        width, height = map(int, resolution.split('x'))
        graphics_engine.set_resolution(width, height)
    
    def update_fullscreen(self, fullscreen: bool) -> None:
        """Update fullscreen mode."""
        graphics_engine.set_fullscreen(fullscreen)
    
    def get_observer_id(self) -> str:
        return "game_settings_manager"
```

---

## 📈 Monitoring and Diagnostics

### Configuration Statistics

```python
def print_configuration_stats(provider: ConfigurationProvider):
    """Print detailed configuration statistics."""
    stats = provider.get_statistics()
    
    print(f"Configuration Statistics:")
    print(f"  Total Sources: {stats.total_sources}")
    print(f"  Active Sources: {stats.active_sources}")
    print(f"  Configuration Keys: {stats.configuration_keys}")
    print(f"  Reload Count: {stats.reload_count}")
    print(f"  Observer Count: {stats.observer_count}")
    print(f"  Average Access Time: {stats.average_access_time_ns:.1f}ns")
    print(f"  Memory Usage: {stats.memory_usage_bytes / 1024:.1f}KB")
    
    # Cache statistics
    cache_stats = stats.cache_stats
    print(f"  Cache Hit Rate: {cache_stats.hit_rate:.1%}")
    print(f"  Cache Size: {cache_stats.size} entries")
```

### Performance Monitoring

```python
import time

class ConfigurationPerformanceMonitor:
    """Monitor configuration access performance."""
    
    def __init__(self, provider: ConfigurationProvider):
        self.provider = provider
        self.access_times = []
    
    def monitored_get(self, key: str, target_type: Type[T], default: T = None) -> T:
        """Get configuration value with performance monitoring."""
        start_time = time.perf_counter_ns()
        try:
            value = self.provider.get(key, target_type, default)
            return value
        finally:
            end_time = time.perf_counter_ns()
            access_time = end_time - start_time
            self.access_times.append(access_time)
            
            # Log slow access
            if access_time > 1_000_000:  # > 1ms
                logger.warning(f"Slow config access: {key} took {access_time/1_000_000:.2f}ms")
    
    def get_performance_summary(self) -> Dict[str, float]:
        """Get performance summary."""
        if not self.access_times:
            return {}
        
        return {
            "average_ns": sum(self.access_times) / len(self.access_times),
            "max_ns": max(self.access_times),
            "min_ns": min(self.access_times),
            "total_accesses": len(self.access_times)
        }
```

---

This comprehensive API documentation provides everything needed to effectively use the ConfigurationProvider system in the Kaiju Guardians game project.
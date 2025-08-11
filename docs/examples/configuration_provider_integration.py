#!/usr/bin/env python3
"""
ConfigurationProvider Integration Examples
Comprehensive examples showing how to integrate the ConfigurationProvider
into the Kaiju Guardians game project.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional

from src.kaiju_guardians.core.configuration_provider import (
    ConfigurationProvider,
    DefaultsSource,
    JsonFileSource,
    YamlFileSource,
    EnvironmentVariableSource,
    CommandLineSource,
    IConfigurationObserver,
    IConfigurationValidator,
    ConfigurationChanges,
    ValidationResult,
    SourcePriority,
)


# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class GameConfigurationManager:
    """
    Complete game configuration management system.

    This class demonstrates how to set up and use the ConfigurationProvider
    for a complete game project with all features enabled.
    """

    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize the game configuration manager.

        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = config_dir or Path("config")
        self.provider = ConfigurationProvider(enable_cache=True, cache_ttl=300.0)
        self.observers = []

        # Set up configuration sources
        self._setup_configuration_sources()

        # Add validation
        self._setup_validation()

        # Load initial configuration
        self._load_initial_configuration()

    def _setup_configuration_sources(self):
        """Set up all configuration sources in priority order."""

        # 1. Default configuration (lowest priority)
        defaults = self._get_default_configuration()
        self.provider.add_source(DefaultsSource(defaults, SourcePriority.LOWEST.value))

        # 2. System configuration file
        system_config = self.config_dir / "system.json"
        if system_config.exists():
            self.provider.add_source(
                JsonFileSource(system_config, SourcePriority.LOW.value)
            )

        # 3. Game configuration file
        game_config = self.config_dir / "game.yaml"
        if game_config.exists():
            try:
                self.provider.add_source(
                    YamlFileSource(game_config, SourcePriority.NORMAL.value)
                )
            except Exception as e:
                logger.warning(f"Failed to load YAML config: {e}")

        # 4. User configuration file
        user_config = Path.home() / ".kaiju_guardians" / "config.json"
        if user_config.exists():
            self.provider.add_source(
                JsonFileSource(user_config, SourcePriority.HIGH.value)
            )

        # 5. Environment variables (higher priority)
        self.provider.add_source(
            EnvironmentVariableSource("KAIJU_", SourcePriority.HIGH.value)
        )

        # 6. Command line arguments (highest priority)
        self.provider.add_source(
            CommandLineSource(priority=SourcePriority.HIGHEST.value)
        )

    def _get_default_configuration(self) -> Dict[str, Any]:
        """Get the default game configuration."""
        return {
            "game": {
                "title": "Kaiju Guardians: Earth's Protectors",
                "version": "1.0.0",
                "max_players": 4,
                "difficulty": "normal",
                "auto_save": True,
                "save_interval": 300,  # seconds
                "language": "en",
                "region": "global",
            },
            "graphics": {
                "resolution": "1920x1080",
                "fullscreen": False,
                "vsync": True,
                "quality": "high",
                "fps_limit": 60,
                "anti_aliasing": "msaa_4x",
                "texture_quality": "high",
                "shadow_quality": "medium",
                "effects_quality": "high",
            },
            "audio": {
                "master_volume": 1.0,
                "music_volume": 0.8,
                "sfx_volume": 0.9,
                "voice_volume": 1.0,
                "ambient_volume": 0.7,
                "ui_volume": 0.8,
                "audio_device": "default",
                "sample_rate": 44100,
                "buffer_size": 1024,
            },
            "controls": {
                "mouse_sensitivity": 1.0,
                "invert_y": False,
                "controller_vibration": True,
                "key_bindings": {
                    "move_forward": "W",
                    "move_backward": "S",
                    "move_left": "A",
                    "move_right": "D",
                    "jump": "SPACE",
                    "attack": "MOUSE_LEFT",
                    "special_attack": "MOUSE_RIGHT",
                    "pause": "ESCAPE",
                    "inventory": "TAB",
                    "map": "M",
                },
            },
            "network": {
                "server_host": "localhost",
                "server_port": 7777,
                "timeout": 30,
                "max_retries": 3,
                "compression": True,
                "encryption": True,
            },
            "debug": {
                "enabled": False,
                "log_level": "INFO",
                "show_fps": False,
                "show_debug_info": False,
                "enable_console": False,
                "profiling": False,
            },
        }

    def _setup_validation(self):
        """Set up configuration validation."""
        validator = GameConfigValidator()
        self.provider.add_validator(validator)

    def _load_initial_configuration(self):
        """Load the initial configuration."""
        if not self.provider.load_configuration():
            raise RuntimeError("Failed to load game configuration")

        logger.info("Game configuration loaded successfully")

        # Enable hot-reloading in debug mode
        if self.get_debug_enabled():
            self.provider.enable_hot_reload(check_interval=1.0)
            logger.info("Hot-reloading enabled for debug mode")

    def add_observer(self, observer: IConfigurationObserver):
        """Add a configuration change observer."""
        self.provider.add_observer(observer)
        self.observers.append(observer)

    def get_debug_enabled(self) -> bool:
        """Check if debug mode is enabled."""
        return self.provider.get("debug.enabled", bool, default=False)

    def get_game_title(self) -> str:
        """Get the game title."""
        return self.provider.get("game.title", str)

    def get_max_players(self) -> int:
        """Get maximum number of players."""
        return self.provider.get("game.max_players", int)

    def get_graphics_settings(self) -> Dict[str, Any]:
        """Get all graphics settings."""
        return {
            "resolution": self.provider.get("graphics.resolution", str),
            "fullscreen": self.provider.get("graphics.fullscreen", bool),
            "vsync": self.provider.get("graphics.vsync", bool),
            "quality": self.provider.get("graphics.quality", str),
            "fps_limit": self.provider.get("graphics.fps_limit", int),
            "anti_aliasing": self.provider.get("graphics.anti_aliasing", str),
            "texture_quality": self.provider.get("graphics.texture_quality", str),
            "shadow_quality": self.provider.get("graphics.shadow_quality", str),
            "effects_quality": self.provider.get("graphics.effects_quality", str),
        }

    def get_audio_settings(self) -> Dict[str, Any]:
        """Get all audio settings."""
        return {
            "master_volume": self.provider.get("audio.master_volume", float),
            "music_volume": self.provider.get("audio.music_volume", float),
            "sfx_volume": self.provider.get("audio.sfx_volume", float),
            "voice_volume": self.provider.get("audio.voice_volume", float),
            "ambient_volume": self.provider.get("audio.ambient_volume", float),
            "ui_volume": self.provider.get("audio.ui_volume", float),
            "audio_device": self.provider.get("audio.audio_device", str),
            "sample_rate": self.provider.get("audio.sample_rate", int),
            "buffer_size": self.provider.get("audio.buffer_size", int),
        }

    def get_network_settings(self) -> Dict[str, Any]:
        """Get network settings."""
        return {
            "server_host": self.provider.get("network.server_host", str),
            "server_port": self.provider.get("network.server_port", int),
            "timeout": self.provider.get("network.timeout", int),
            "max_retries": self.provider.get("network.max_retries", int),
            "compression": self.provider.get("network.compression", bool),
            "encryption": self.provider.get("network.encryption", bool),
        }

    def update_setting(self, key: str, value: Any):
        """Update a configuration setting."""
        self.provider.set(key, value)
        logger.info(f"Updated setting: {key} = {value}")

    def save_user_configuration(self):
        """Save current configuration to user config file."""
        user_config_dir = Path.home() / ".kaiju_guardians"
        user_config_dir.mkdir(exist_ok=True)

        user_config_file = user_config_dir / "config.json"

        # Get current configuration
        current_config = self.provider.get_all()

        # Save to file
        with open(user_config_file, "w") as f:
            json.dump(current_config, f, indent=2)

        logger.info(f"User configuration saved to: {user_config_file}")

    def get_statistics(self):
        """Get configuration statistics."""
        return self.provider.get_statistics()

    def cleanup(self):
        """Clean up resources."""
        self.provider.disable_hot_reload()
        for observer in self.observers:
            self.provider.remove_observer(observer)


class GameConfigValidator(IConfigurationValidator):
    """Validator for game configuration."""

    def validate(self, config: Dict[str, Any]) -> ValidationResult:
        """Validate the game configuration."""
        result = ValidationResult(is_valid=True)

        # Validate game settings
        self._validate_game_settings(config.get("game", {}), result)

        # Validate graphics settings
        self._validate_graphics_settings(config.get("graphics", {}), result)

        # Validate audio settings
        self._validate_audio_settings(config.get("audio", {}), result)

        # Validate network settings
        self._validate_network_settings(config.get("network", {}), result)

        return result

    def _validate_game_settings(
        self, game_config: Dict[str, Any], result: ValidationResult
    ):
        """Validate game-specific settings."""
        max_players = game_config.get("max_players", 4)
        if not isinstance(max_players, int) or max_players < 1 or max_players > 8:
            result.add_error("game.max_players must be between 1 and 8")

        difficulty = game_config.get("difficulty", "normal")
        valid_difficulties = ["easy", "normal", "hard", "nightmare"]
        if difficulty not in valid_difficulties:
            result.add_error(f"game.difficulty must be one of: {valid_difficulties}")

        save_interval = game_config.get("save_interval", 300)
        if not isinstance(save_interval, int) or save_interval < 60:
            result.add_warning("game.save_interval should be at least 60 seconds")

    def _validate_graphics_settings(
        self, graphics_config: Dict[str, Any], result: ValidationResult
    ):
        """Validate graphics settings."""
        resolution = graphics_config.get("resolution", "1920x1080")
        if not isinstance(resolution, str) or "x" not in resolution:
            result.add_error("graphics.resolution must be in format 'WIDTHxHEIGHT'")
        else:
            try:
                width, height = map(int, resolution.split("x"))
                if width < 800 or height < 600:
                    result.add_warning("graphics.resolution should be at least 800x600")
            except ValueError:
                result.add_error("graphics.resolution must contain valid numbers")

        fps_limit = graphics_config.get("fps_limit", 60)
        if not isinstance(fps_limit, int) or fps_limit < 30 or fps_limit > 240:
            result.add_warning("graphics.fps_limit should be between 30 and 240")

        quality = graphics_config.get("quality", "high")
        valid_qualities = ["low", "medium", "high", "ultra"]
        if quality not in valid_qualities:
            result.add_error(f"graphics.quality must be one of: {valid_qualities}")

    def _validate_audio_settings(
        self, audio_config: Dict[str, Any], result: ValidationResult
    ):
        """Validate audio settings."""
        volume_settings = [
            "master_volume",
            "music_volume",
            "sfx_volume",
            "voice_volume",
            "ambient_volume",
            "ui_volume",
        ]

        for setting in volume_settings:
            volume = audio_config.get(setting, 1.0)
            if not isinstance(volume, (int, float)) or volume < 0.0 or volume > 1.0:
                result.add_error(f"audio.{setting} must be between 0.0 and 1.0")

        sample_rate = audio_config.get("sample_rate", 44100)
        valid_rates = [22050, 44100, 48000, 96000]
        if sample_rate not in valid_rates:
            result.add_warning(f"audio.sample_rate should be one of: {valid_rates}")

    def _validate_network_settings(
        self, network_config: Dict[str, Any], result: ValidationResult
    ):
        """Validate network settings."""
        port = network_config.get("server_port", 7777)
        if not isinstance(port, int) or port < 1024 or port > 65535:
            result.add_error("network.server_port must be between 1024 and 65535")

        timeout = network_config.get("timeout", 30)
        if not isinstance(timeout, int) or timeout < 5 or timeout > 300:
            result.add_warning("network.timeout should be between 5 and 300 seconds")

    def get_schema(self) -> Dict[str, Any]:
        """Get the configuration schema."""
        return {
            "type": "object",
            "properties": {
                "game": {
                    "type": "object",
                    "properties": {
                        "max_players": {"type": "integer", "minimum": 1, "maximum": 8},
                        "difficulty": {
                            "type": "string",
                            "enum": ["easy", "normal", "hard", "nightmare"],
                        },
                        "save_interval": {"type": "integer", "minimum": 60},
                    },
                },
                "graphics": {
                    "type": "object",
                    "properties": {
                        "resolution": {"type": "string", "pattern": r"^\d+x\d+$"},
                        "fps_limit": {"type": "integer", "minimum": 30, "maximum": 240},
                        "quality": {
                            "type": "string",
                            "enum": ["low", "medium", "high", "ultra"],
                        },
                    },
                },
                "audio": {
                    "type": "object",
                    "properties": {
                        "master_volume": {
                            "type": "number",
                            "minimum": 0.0,
                            "maximum": 1.0,
                        },
                        "sample_rate": {
                            "type": "integer",
                            "enum": [22050, 44100, 48000, 96000],
                        },
                    },
                },
                "network": {
                    "type": "object",
                    "properties": {
                        "server_port": {
                            "type": "integer",
                            "minimum": 1024,
                            "maximum": 65535,
                        },
                        "timeout": {"type": "integer", "minimum": 5, "maximum": 300},
                    },
                },
            },
        }


class GameSystemObserver(IConfigurationObserver):
    """Observer that updates game systems when configuration changes."""

    def __init__(self, game_engine):
        """
        Initialize the observer.

        Args:
            game_engine: The main game engine instance
        """
        self.game_engine = game_engine
        self.observer_id = "game_system_observer"

    def on_configuration_changed(self, changes: ConfigurationChanges) -> None:
        """Handle configuration changes."""
        logger.info(f"Configuration changed from source: {changes.source}")

        for change in changes.changes:
            self._handle_setting_change(change.key, change.old_value, change.new_value)

    def _handle_setting_change(self, key: str, old_value: Any, new_value: Any):
        """Handle individual setting changes."""
        logger.info(f"Setting changed: {key} = {old_value} -> {new_value}")

        if key.startswith("graphics."):
            self._handle_graphics_change(key, new_value)
        elif key.startswith("audio."):
            self._handle_audio_change(key, new_value)
        elif key.startswith("controls."):
            self._handle_controls_change(key, new_value)
        elif key.startswith("network."):
            self._handle_network_change(key, new_value)

    def _handle_graphics_change(self, key: str, value: Any):
        """Handle graphics setting changes."""
        if key == "graphics.resolution":
            width, height = map(int, value.split("x"))
            self.game_engine.graphics.set_resolution(width, height)
        elif key == "graphics.fullscreen":
            self.game_engine.graphics.set_fullscreen(value)
        elif key == "graphics.vsync":
            self.game_engine.graphics.set_vsync(value)
        elif key == "graphics.quality":
            self.game_engine.graphics.set_quality_preset(value)
        elif key == "graphics.fps_limit":
            self.game_engine.graphics.set_fps_limit(value)

    def _handle_audio_change(self, key: str, value: Any):
        """Handle audio setting changes."""
        if key == "audio.master_volume":
            self.game_engine.audio.set_master_volume(value)
        elif key == "audio.music_volume":
            self.game_engine.audio.set_music_volume(value)
        elif key == "audio.sfx_volume":
            self.game_engine.audio.set_sfx_volume(value)
        elif key == "audio.voice_volume":
            self.game_engine.audio.set_voice_volume(value)

    def _handle_controls_change(self, key: str, value: Any):
        """Handle control setting changes."""
        if key == "controls.mouse_sensitivity":
            self.game_engine.input.set_mouse_sensitivity(value)
        elif key == "controls.invert_y":
            self.game_engine.input.set_invert_y(value)
        elif key.startswith("controls.key_bindings."):
            action = key.split(".")[-1]
            self.game_engine.input.set_key_binding(action, value)

    def _handle_network_change(self, key: str, value: Any):
        """Handle network setting changes."""
        if key == "network.server_host":
            self.game_engine.network.set_server_host(value)
        elif key == "network.server_port":
            self.game_engine.network.set_server_port(value)
        elif key == "network.timeout":
            self.game_engine.network.set_timeout(value)

    def get_observer_id(self) -> str:
        """Get the observer ID."""
        return self.observer_id


def create_sample_configuration_files():
    """Create sample configuration files for testing."""
    config_dir = Path("config")
    config_dir.mkdir(exist_ok=True)

    # System configuration
    system_config = {
        "game": {"title": "Kaiju Guardians: Earth's Protectors", "version": "1.0.0"},
        "graphics": {"quality": "high", "anti_aliasing": "msaa_4x"},
        "debug": {"log_level": "INFO"},
    }

    with open(config_dir / "system.json", "w") as f:
        json.dump(system_config, f, indent=2)

    # Game configuration (YAML)
    game_config_yaml = """
game:
  max_players: 4
  difficulty: normal
  auto_save: true

graphics:
  resolution: "1920x1080"
  fullscreen: false
  vsync: true
  fps_limit: 60

audio:
  master_volume: 1.0
  music_volume: 0.8
  sfx_volume: 0.9

network:
  server_host: localhost
  server_port: 7777
"""

    with open(config_dir / "game.yaml", "w") as f:
        f.write(game_config_yaml)

    logger.info("Sample configuration files created")


def example_basic_usage():
    """Example of basic ConfigurationProvider usage."""
    print("\n=== Basic Usage Example ===")

    # Create provider
    provider = ConfigurationProvider()

    # Add default configuration
    defaults = {
        "server": {"host": "localhost", "port": 8080},
        "debug": False,
        "features": ["auth", "logging"],
    }
    provider.add_source(DefaultsSource(defaults))

    # Load configuration
    provider.load_configuration()

    # Access configuration with type safety
    host = provider.get("server.host", str)
    port = provider.get("server.port", int)
    debug = provider.get("debug", bool)
    features = provider.get("features", list)

    print(f"Server: {host}:{port}")
    print(f"Debug: {debug}")
    print(f"Features: {features}")


def example_complete_game_setup():
    """Example of complete game configuration setup."""
    print("\n=== Complete Game Setup Example ===")

    # Create sample configuration files
    create_sample_configuration_files()

    # Initialize configuration manager
    config_manager = GameConfigurationManager()

    # Mock game engine for demonstration
    class MockGameEngine:
        def __init__(self):
            self.graphics = MockGraphicsEngine()
            self.audio = MockAudioEngine()
            self.input = MockInputEngine()
            self.network = MockNetworkEngine()

    class MockGraphicsEngine:
        def set_resolution(self, width, height):
            print(f"Graphics: Set resolution to {width}x{height}")

        def set_fullscreen(self, fullscreen):
            print(f"Graphics: Set fullscreen to {fullscreen}")

        def set_vsync(self, vsync):
            print(f"Graphics: Set vsync to {vsync}")

        def set_quality_preset(self, quality):
            print(f"Graphics: Set quality to {quality}")

        def set_fps_limit(self, fps):
            print(f"Graphics: Set FPS limit to {fps}")

    class MockAudioEngine:
        def set_master_volume(self, volume):
            print(f"Audio: Set master volume to {volume}")

        def set_music_volume(self, volume):
            print(f"Audio: Set music volume to {volume}")

        def set_sfx_volume(self, volume):
            print(f"Audio: Set SFX volume to {volume}")

        def set_voice_volume(self, volume):
            print(f"Audio: Set voice volume to {volume}")

    class MockInputEngine:
        def set_mouse_sensitivity(self, sensitivity):
            print(f"Input: Set mouse sensitivity to {sensitivity}")

        def set_invert_y(self, invert):
            print(f"Input: Set invert Y to {invert}")

        def set_key_binding(self, action, key):
            print(f"Input: Set {action} to {key}")

    class MockNetworkEngine:
        def set_server_host(self, host):
            print(f"Network: Set server host to {host}")

        def set_server_port(self, port):
            print(f"Network: Set server port to {port}")

        def set_timeout(self, timeout):
            print(f"Network: Set timeout to {timeout}")

    # Create mock game engine
    game_engine = MockGameEngine()

    # Add observer
    observer = GameSystemObserver(game_engine)
    config_manager.add_observer(observer)

    # Display current configuration
    print(f"Game Title: {config_manager.get_game_title()}")
    print(f"Max Players: {config_manager.get_max_players()}")
    print(f"Graphics Settings: {config_manager.get_graphics_settings()}")
    print(f"Audio Settings: {config_manager.get_audio_settings()}")

    # Update a setting (will trigger observer)
    print("\nUpdating graphics resolution...")
    config_manager.update_setting("graphics.resolution", "2560x1440")

    # Display statistics
    stats = config_manager.get_statistics()
    print(f"\nConfiguration Statistics:")
    print(f"  Total Sources: {stats.total_sources}")
    print(f"  Configuration Keys: {stats.configuration_keys}")
    print(f"  Cache Hit Rate: {stats.cache_stats.hit_rate:.1%}")

    # Cleanup
    config_manager.cleanup()


def example_environment_override():
    """Example of environment variable override."""
    print("\n=== Environment Override Example ===")

    # Set environment variables
    os.environ["KAIJU_GRAPHICS_QUALITY"] = "ultra"
    os.environ["KAIJU_DEBUG_ENABLED"] = "true"
    os.environ["KAIJU_NETWORK_SERVER_PORT"] = "9999"

    try:
        # Create provider with environment source
        provider = ConfigurationProvider()

        # Add defaults
        defaults = {
            "graphics": {"quality": "medium"},
            "debug": {"enabled": False},
            "network": {"server_port": 7777},
        }
        provider.add_source(DefaultsSource(defaults))

        # Add environment variables (higher priority)
        provider.add_source(EnvironmentVariableSource("KAIJU_"))

        # Load configuration
        provider.load_configuration()

        # Show overridden values
        print(
            f"Graphics Quality: {provider.get('graphics.quality', str)}"
        )  # ultra (from env)
        print(
            f"Debug Enabled: {provider.get('debug.enabled', bool)}"
        )  # True (from env)
        print(
            f"Server Port: {provider.get('network.server_port', int)}"
        )  # 9999 (from env)

    finally:
        # Clean up environment variables
        for key in [
            "KAIJU_GRAPHICS_QUALITY",
            "KAIJU_DEBUG_ENABLED",
            "KAIJU_NETWORK_SERVER_PORT",
        ]:
            os.environ.pop(key, None)


def main():
    """Run all configuration examples."""
    print("🎮 Kaiju Guardians Configuration Provider Examples")
    print("=" * 60)

    example_basic_usage()
    example_environment_override()
    example_complete_game_setup()

    print("\n✅ All examples completed successfully!")


if __name__ == "__main__":
    main()

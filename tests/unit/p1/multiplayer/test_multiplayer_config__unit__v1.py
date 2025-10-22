"""
Unit tests for configuration classes.
"""

import pytest

from kaiju_guardians.multiplayer.config import (
    LobbyConfig,
    MultiplayerConfig,
    NetworkConfig,
    SessionConfig,
    SyncConfig,
)
from kaiju_guardians.multiplayer.validators import (
    MultiplayerConfigValidationError,
    MultiplayerConfigValidator,
)
from tests.unit.p1.multiplayer.fixtures.override_profiles import build_profile


class TestNetworkConfig:
    """Test NetworkConfig class."""

    def test_default_config(self):
        """Test default network configuration."""
        config = NetworkConfig()

        assert config.default_port == 7777
        assert config.connection_timeout_seconds == 10.0
        assert config.heartbeat_interval_seconds == 5.0
        assert config.max_message_size_bytes == 65536
        assert config.max_connections == 8
        assert config.enable_encryption is False
        assert config.enable_compression is True


class TestSyncConfig:
    """Test SyncConfig class."""

    def test_default_config(self):
        """Test default sync configuration."""
        config = SyncConfig()

        assert config.full_sync_rate_hz == 1.0
        assert config.delta_sync_rate_hz == 20.0
        assert config.position_sync_rate_hz == 30.0
        assert config.enable_interpolation is True
        assert config.enable_client_prediction is True


class TestSessionConfig:
    """Test SessionConfig class."""

    def test_default_config(self):
        """Test default session configuration."""
        config = SessionConfig()

        assert config.max_players_default == 4
        assert config.max_players_max == 8
        assert config.enable_lan_discovery is True
        assert config.save_session_state is True


class TestLobbyConfig:
    """Test LobbyConfig class."""

    def test_default_config(self):
        """Test default lobby configuration."""
        config = LobbyConfig()

        assert config.max_chat_message_length == 256
        assert config.chat_history_size == 100
        assert config.allow_duplicate_characters is False
        assert config.require_all_ready is True


class TestMultiplayerConfig:
    """Test MultiplayerConfig class."""

    def test_default_config(self):
        """Test default multiplayer configuration."""
        config = MultiplayerConfig.default()

        assert isinstance(config.network, NetworkConfig)
        assert isinstance(config.sync, SyncConfig)
        assert isinstance(config.session, SessionConfig)
        assert isinstance(config.lobby, LobbyConfig)

    def test_lan_optimized_config(self):
        """Test LAN-optimized configuration."""
        config = MultiplayerConfig.lan_optimized()

        assert config.network.heartbeat_interval_seconds == 2.0
        assert config.sync.full_sync_rate_hz == 2.0
        assert config.sync.delta_sync_rate_hz == 30.0
        assert config.sync.interpolation_delay_ms == 50.0

    def test_internet_optimized_config(self):
        """Test internet-optimized configuration."""
        config = MultiplayerConfig.internet_optimized()

        assert config.network.heartbeat_interval_seconds == 10.0
        assert config.network.enable_compression is True
        assert config.sync.full_sync_rate_hz == 0.5
        assert config.sync.delta_sync_rate_hz == 10.0
        assert config.sync.interpolation_delay_ms == 200.0

    def test_config_to_dict(self):
        """Test converting configuration to dictionary."""
        config = MultiplayerConfig.default()
        config_dict = config.to_dict()

        assert "network" in config_dict
        assert "sync" in config_dict
        assert "session" in config_dict
        assert "lobby" in config_dict

        assert config_dict["network"]["default_port"] == 7777
        assert config_dict["sync"]["full_sync_rate_hz"] == 1.0
        assert config_dict["session"]["max_players_default"] == 4
        assert config_dict["lobby"]["max_chat_message_length"] == 256
        assert config_dict["host_override"] is None
        assert config_dict["port_override"] is None
        assert config_dict["protocol_override"] is None

    def test_resolve_methods_with_overrides(self):
        """Transport resolution should prefer explicit overrides."""

        config = MultiplayerConfig.default()
        config.host_override = "192.168.1.10"
        config.port_override = 8123
        config.protocol_override = "tcp"

        assert config.resolve_host() == "192.168.1.10"
        assert config.resolve_port() == 8123
        assert config.resolve_protocol() == "tcp"

    def test_invalid_protocol_raises_error(self):
        """Unsupported protocol overrides should raise a ValueError."""

        payload = MultiplayerConfig.default().to_dict()
        payload["protocol_override"] = "icmp"

        with pytest.raises(ValueError):
            MultiplayerConfig(**payload)


class TestMultiplayerConfigValidator:
    """Test suite for the multiplayer configuration validator."""

    def test_validator_accepts_profile_payload(self):
        """Validator should accept a profile-derived payload."""

        profile = build_profile(host="10.0.0.5", port=7790, protocol="udp")
        validator = MultiplayerConfigValidator()

        validated_profile, runtime_payload = validator.validate(
            profile.config.to_dict()
        )

        assert validated_profile.resolve_endpoint()[0] == "10.0.0.5"
        assert runtime_payload["host"] == "10.0.0.5"
        assert runtime_payload["port"] == 7790
        assert runtime_payload["protocol"] == "udp"

    def test_validator_rejects_invalid_port(self):
        """Validator should surface actionable errors for invalid ports."""

        config = MultiplayerConfig.default().to_dict()
        config["port_override"] = 70000

        validator = MultiplayerConfigValidator()

        with pytest.raises(MultiplayerConfigValidationError) as exc:
            validator.validate(config)

        assert "port_override" in str(exc.value)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

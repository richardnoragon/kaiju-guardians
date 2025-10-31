"""Configuration data structures for the multiplayer system."""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

ALLOWED_PROTOCOLS = {"udp", "tcp"}
DEFAULT_BIND_HOST = "0.0.0.0"


@dataclass
class NetworkConfig:
    """Network transport configuration."""

    # Connection settings
    default_port: int = 7777
    connection_timeout_seconds: float = 10.0
    heartbeat_interval_seconds: float = 5.0
    heartbeat_timeout_seconds: float = 15.0

    # Message settings
    max_message_size_bytes: int = 65536  # 64 KB
    message_queue_size: int = 1000
    retry_attempts: int = 3
    retry_delay_seconds: float = 0.5

    # Performance settings
    send_buffer_size: int = 262144  # 256 KB
    receive_buffer_size: int = 262144  # 256 KB
    max_connections: int = 8

    # Security settings
    enable_encryption: bool = False
    enable_compression: bool = True
    compression_threshold_bytes: int = 1024  # 1 KB


@dataclass
class SyncConfig:
    """State synchronization configuration."""

    # Sync rates
    full_sync_rate_hz: float = 1.0  # Full state sync once per second
    delta_sync_rate_hz: float = 20.0  # Delta sync 20 times per second
    position_sync_rate_hz: float = 30.0  # Position sync 30 times per second

    # Interpolation
    enable_interpolation: bool = True
    interpolation_delay_ms: float = 100.0
    extrapolation_limit_ms: float = 200.0

    # Prediction
    enable_client_prediction: bool = True
    reconciliation_threshold: float = 0.5  # 0.5 units

    # Delta compression
    delta_compression_enabled: bool = True
    state_history_size: int = 10


@dataclass
class SessionConfig:
    """Session management configuration."""

    # Session limits
    max_players_default: int = 4
    max_players_max: int = 8
    session_timeout_minutes: int = 30

    # Discovery
    enable_lan_discovery: bool = True
    discovery_broadcast_interval_seconds: float = 5.0
    discovery_port: int = 7778

    # Lobby
    lobby_ready_timeout_seconds: float = 60.0
    character_selection_timeout_seconds: float = 30.0

    # Session persistence
    save_session_state: bool = True
    auto_save_interval_seconds: float = 60.0


@dataclass
class LobbyConfig:
    """Lobby management configuration."""

    # Chat settings
    max_chat_message_length: int = 256
    chat_history_size: int = 100
    chat_spam_threshold_messages_per_minute: int = 20

    # Character selection
    allow_duplicate_characters: bool = False
    require_character_selection: bool = True

    # Ready system
    require_all_ready: bool = True
    host_can_force_start: bool = True


@dataclass
class MultiplayerConfig:
    """Complete multiplayer system configuration."""

    network: NetworkConfig = field(default_factory=NetworkConfig)
    sync: SyncConfig = field(default_factory=SyncConfig)
    session: SessionConfig = field(default_factory=SessionConfig)
    lobby: LobbyConfig = field(default_factory=LobbyConfig)

    # Custom settings
    custom_settings: Dict[str, Any] = field(default_factory=dict)

    # Optional transport overrides provided by automation fixtures
    host_override: Optional[str] = None
    port_override: Optional[int] = None
    protocol_override: Optional[str] = None

    # Source fixture or factory name responsible for this configuration
    source_fixture: Optional[str] = None

    def __post_init__(self) -> None:
        """Normalize nested dataclasses and overrides."""

        if isinstance(self.network, dict):
            self.network = NetworkConfig(**self.network)

        if isinstance(self.sync, dict):
            self.sync = SyncConfig(**self.sync)

        if isinstance(self.session, dict):
            self.session = SessionConfig(**self.session)

        if isinstance(self.lobby, dict):
            self.lobby = LobbyConfig(**self.lobby)

        if not isinstance(self.custom_settings, dict):
            self.custom_settings = dict(self.custom_settings or {})

        if self.host_override is not None:
            self.host_override = self.host_override.strip() or None

        if self.protocol_override is not None:
            normalized_protocol = self.protocol_override.lower().strip()
            if normalized_protocol not in ALLOWED_PROTOCOLS:
                raise ValueError(
                    f"Unsupported protocol override: {self.protocol_override}"
                )
            self.protocol_override = normalized_protocol

        if self.port_override is not None:
            self.port_override = int(self.port_override)
            if not 1 <= self.port_override <= 65535:
                raise ValueError("Port override must be between 1 and 65535 inclusive.")

        if self.source_fixture is not None:
            self.source_fixture = self.source_fixture.strip() or None

    @classmethod
    def default(cls) -> "MultiplayerConfig":
        """Create default configuration."""
        return cls()

    @classmethod
    def lan_optimized(cls) -> "MultiplayerConfig":
        """Create LAN-optimized configuration."""
        config = cls()
        config.network.heartbeat_interval_seconds = 2.0
        config.sync.full_sync_rate_hz = 2.0
        config.sync.delta_sync_rate_hz = 30.0
        config.sync.interpolation_delay_ms = 50.0
        return config

    @classmethod
    def internet_optimized(cls) -> "MultiplayerConfig":
        """Create internet-optimized configuration."""
        config = cls()
        config.network.heartbeat_interval_seconds = 10.0
        config.network.enable_compression = True
        config.sync.full_sync_rate_hz = 0.5
        config.sync.delta_sync_rate_hz = 10.0
        config.sync.interpolation_delay_ms = 200.0
        return config

    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary."""
        payload: Dict[str, Any] = {
            "network": {
                "default_port": self.network.default_port,
                "connection_timeout_seconds": self.network.connection_timeout_seconds,
                "heartbeat_interval_seconds": self.network.heartbeat_interval_seconds,
                "heartbeat_timeout_seconds": (self.network.heartbeat_timeout_seconds),
                "max_message_size_bytes": self.network.max_message_size_bytes,
                "message_queue_size": self.network.message_queue_size,
                "retry_attempts": self.network.retry_attempts,
                "retry_delay_seconds": self.network.retry_delay_seconds,
                "send_buffer_size": self.network.send_buffer_size,
                "receive_buffer_size": self.network.receive_buffer_size,
                "max_connections": self.network.max_connections,
                "enable_encryption": self.network.enable_encryption,
                "enable_compression": self.network.enable_compression,
                "compression_threshold_bytes": (
                    self.network.compression_threshold_bytes
                ),
            },
            "sync": {
                "full_sync_rate_hz": self.sync.full_sync_rate_hz,
                "delta_sync_rate_hz": self.sync.delta_sync_rate_hz,
                "position_sync_rate_hz": self.sync.position_sync_rate_hz,
                "enable_interpolation": self.sync.enable_interpolation,
                "interpolation_delay_ms": self.sync.interpolation_delay_ms,
                "enable_client_prediction": self.sync.enable_client_prediction,
                "extrapolation_limit_ms": self.sync.extrapolation_limit_ms,
                "reconciliation_threshold": self.sync.reconciliation_threshold,
                "delta_compression_enabled": (self.sync.delta_compression_enabled),
                "state_history_size": self.sync.state_history_size,
            },
            "session": {
                "max_players_default": self.session.max_players_default,
                "max_players_max": self.session.max_players_max,
                "session_timeout_minutes": (self.session.session_timeout_minutes),
                "enable_lan_discovery": self.session.enable_lan_discovery,
                "discovery_broadcast_interval_seconds": (
                    self.session.discovery_broadcast_interval_seconds
                ),
                "discovery_port": self.session.discovery_port,
                "lobby_ready_timeout_seconds": (
                    self.session.lobby_ready_timeout_seconds
                ),
                "character_selection_timeout_seconds": (
                    self.session.character_selection_timeout_seconds
                ),
                "save_session_state": self.session.save_session_state,
                "auto_save_interval_seconds": (self.session.auto_save_interval_seconds),
            },
            "lobby": {
                "max_chat_message_length": self.lobby.max_chat_message_length,
                "chat_history_size": self.lobby.chat_history_size,
                "chat_spam_threshold_messages_per_minute": (
                    self.lobby.chat_spam_threshold_messages_per_minute
                ),
                "allow_duplicate_characters": (self.lobby.allow_duplicate_characters),
                "require_character_selection": (self.lobby.require_character_selection),
                "require_all_ready": self.lobby.require_all_ready,
                "host_can_force_start": self.lobby.host_can_force_start,
            },
            "custom_settings": self.custom_settings,
        }

        # Surface overrides and fixture metadata when present
        payload["host_override"] = self.host_override
        payload["port_override"] = self.port_override
        payload["protocol_override"] = self.protocol_override
        payload["source_fixture"] = self.source_fixture

        if any(
            value is not None
            for value in (
                self.host_override,
                self.port_override,
                self.protocol_override,
            )
        ):
            payload["overrides"] = {
                key: value
                for key, value in (
                    ("host", self.host_override),
                    ("port", self.port_override),
                    ("protocol", self.protocol_override),
                )
                if value is not None
            }

        return payload

    def resolve_host(self) -> str:
        """Determine the effective bind host for the transport layer."""

        return self.host_override or DEFAULT_BIND_HOST

    def resolve_port(self) -> int:
        """Determine the effective bind port for the transport layer."""

        return self.port_override or self.network.default_port

    def resolve_protocol(self) -> str:
        """Determine the effective transport protocol."""

        return self.protocol_override or "udp"

    def to_runtime_payload(self) -> Dict[str, Any]:
        """Build a runtime payload with resolved overrides."""

        payload = self.to_dict()
        payload["host"] = self.resolve_host()
        payload["port"] = self.resolve_port()
        payload["protocol"] = self.resolve_protocol()
        return payload

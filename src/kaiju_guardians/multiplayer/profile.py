"""Normalization helpers for multiplayer configuration profiles."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Dict, Optional, Tuple
from uuid import UUID, uuid4

from .config import MultiplayerConfig

_DEFAULT_SOURCE_FIXTURE = "manual.runtime"


@dataclass(frozen=True)
class MultiplayerConfigurationProfile:
    """Represents a normalized multiplayer configuration profile."""

    session_id: UUID
    config: MultiplayerConfig
    host_override: Optional[str]
    port_override: Optional[int]
    protocol_override: Optional[str]
    source_fixture: str

    @classmethod
    def from_config(
        cls,
        config: MultiplayerConfig,
        *,
        session_id: Optional[UUID] = None,
        source_fixture: Optional[str] = None,
        host_override: Optional[str] = None,
        port_override: Optional[int] = None,
        protocol_override: Optional[str] = None,
    ) -> "MultiplayerConfigurationProfile":
        """Create a normalized profile from a multiplayer configuration."""

        if host_override is not None:
            effective_host = host_override
        else:
            effective_host = config.host_override

        if port_override is not None:
            effective_port = port_override
        else:
            effective_port = config.port_override

        if protocol_override is not None:
            effective_protocol = protocol_override
        else:
            effective_protocol = config.protocol_override
        effective_fixture = (
            source_fixture
            if source_fixture is not None
            else (
                config.source_fixture
                if config.source_fixture is not None
                else _DEFAULT_SOURCE_FIXTURE
            )
        )

        normalized_config = replace(
            config,
            host_override=effective_host,
            port_override=effective_port,
            protocol_override=effective_protocol,
            source_fixture=effective_fixture,
        )

        return cls(
            session_id=session_id or uuid4(),
            config=normalized_config,
            host_override=normalized_config.host_override,
            port_override=normalized_config.port_override,
            protocol_override=normalized_config.protocol_override,
            source_fixture=(
                normalized_config.source_fixture or _DEFAULT_SOURCE_FIXTURE
            ),
        )

    def resolve_endpoint(self) -> Tuple[str, int, str]:
        """Resolve the transport endpoint tuple (host, port, protocol)."""

        return (
            self.config.resolve_host(),
            self.config.resolve_port(),
            self.config.resolve_protocol(),
        )

    def to_runtime_payload(self) -> Dict[str, object]:
        """Build a runtime dictionary with resolved overrides."""

        payload = self.config.to_runtime_payload()
        payload["session_id"] = str(self.session_id)
        payload["source_fixture"] = self.source_fixture
        return payload

    def to_snapshot(self) -> Dict[str, object]:
        """Generate a serializable snapshot for artifact publication."""

        host, port, protocol = self.resolve_endpoint()
        snapshot = {
            "sessionId": str(self.session_id),
            "sourceFixture": self.source_fixture,
            "transport": {
                "host": host,
                "port": port,
                "protocol": protocol,
            },
            "config": self.config.to_dict(),
        }
        return snapshot

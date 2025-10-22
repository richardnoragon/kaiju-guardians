"""Fixture helpers for multiplayer configuration override scenarios."""

from __future__ import annotations

from dataclasses import replace
from typing import Dict
from uuid import uuid4

from kaiju_guardians.multiplayer.config import MultiplayerConfig
from kaiju_guardians.multiplayer.profile import MultiplayerConfigurationProfile

_DEFAULT_SOURCE = "tests.unit.p1.multiplayer.fixtures.override_profiles"


def build_profile(
    *,
    host: str | None = "127.0.0.1",
    port: int | None = 7788,
    protocol: str | None = "udp",
    source_fixture: str = _DEFAULT_SOURCE,
) -> MultiplayerConfigurationProfile:
    """Create a profile with the supplied overrides for synchronous tests."""

    base_config = MultiplayerConfig.default()
    config_with_source = replace(base_config, source_fixture=source_fixture)
    return MultiplayerConfigurationProfile.from_config(
        config_with_source,
        session_id=uuid4(),
        host_override=host,
        port_override=port,
        protocol_override=protocol,
        source_fixture=source_fixture,
    )


async def build_async_profile(
    *,
    host: str | None = "127.0.0.1",
    port: int | None = 7789,
    protocol: str | None = "udp",
    source_fixture: str = f"{_DEFAULT_SOURCE}.async",
) -> MultiplayerConfigurationProfile:
    """Async-compatible profile builder used by multiplayer manager tests."""

    return build_profile(
        host=host,
        port=port,
        protocol=protocol,
        source_fixture=source_fixture,
    )


def build_payload(**overrides: object) -> Dict[str, object]:
    """Generate a runtime payload dictionary for validation tests."""

    profile = build_profile(**overrides)
    return profile.to_runtime_payload()

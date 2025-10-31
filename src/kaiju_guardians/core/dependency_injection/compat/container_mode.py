#!/usr/bin/env python3
"""Helpers for resolving dependency injection container modes."""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from enum import Enum
from typing import Mapping, Optional

from ...configuration_provider import (  # type: ignore[import]
    ConfigurationNotFoundError,
    ConfigurationProvider,
    ConfigurationTypeError,
)

logger = logging.getLogger(__name__)


class ContainerMode(str, Enum):
    """Supported container execution modes for the remediation plan."""

    ADAPTER = "adapter"
    MASTER = "master"


_DEFAULT_MODE = ContainerMode.ADAPTER
_VALID_MODES = {mode.value: mode for mode in ContainerMode}
_CONFIG_KEY = "dependency_injection.container_mode"
_ENV_VAR = "KJ_DI_CONTAINER_MODE"


@dataclass
class ContainerModeResolver:
    """Resolve the preferred container mode for dependency injection."""

    provider: Optional[ConfigurationProvider] = None
    environment: Optional[Mapping[str, str]] = None
    default_mode: ContainerMode = _DEFAULT_MODE

    def resolve(self) -> ContainerMode:
        """Return the configured container mode."""

        cfg_provider = self.provider or ConfigurationProvider()
        value = _read_configuration_value(cfg_provider)

        env = self.environment or os.environ
        if value is None:
            value = env.get(_ENV_VAR)

        return self._normalize(value)

    def _normalize(self, raw: Optional[str]) -> ContainerMode:
        if raw is None:
            return self.default_mode

        normalized = raw.strip().lower()
        if normalized in _VALID_MODES:
            return _VALID_MODES[normalized]

        logger.warning(
            "Unknown container mode '%s'; falling back to %s",
            raw,
            self.default_mode.value,
        )
        return self.default_mode


def resolve_container_mode(
    provider: Optional[ConfigurationProvider] = None,
) -> ContainerMode:
    """Resolve the container mode using configuration and environment."""

    resolver = ContainerModeResolver(provider=provider)
    return resolver.resolve()


def _read_configuration_value(
    provider: ConfigurationProvider,
) -> Optional[str]:
    try:
        if not provider.has(_CONFIG_KEY):
            return None
        return provider.get(_CONFIG_KEY, str)
    except (ConfigurationNotFoundError, ConfigurationTypeError):
        return None
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.debug("Failed to read container mode from provider: %s", exc)
        return None


__all__ = [
    "ContainerMode",
    "resolve_container_mode",
    "ContainerModeResolver",
]

#!/usr/bin/env python3
"""Helpers for resolving dependency injection container modes."""

from __future__ import annotations

import logging
import os
from enum import Enum
from typing import Optional

from ...configuration_provider import (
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


def resolve_container_mode(
    provider: Optional[ConfigurationProvider] = None,
) -> ContainerMode:
    """Resolve the container mode using configuration and environment."""

    cfg_provider = provider or ConfigurationProvider()
    value = _read_configuration_value(cfg_provider)

    if value is None:
        value = os.environ.get(_ENV_VAR)

    if value is None:
        return _DEFAULT_MODE

    normalized = value.strip().lower()
    if normalized in _VALID_MODES:
        return _VALID_MODES[normalized]

    logger.warning(
        "Unknown container mode '%s'; falling back to %s",
        value,
        _DEFAULT_MODE.value,
    )
    return _DEFAULT_MODE


def _read_configuration_value(
    provider: ConfigurationProvider,
) -> Optional[str]:
    try:
        return provider.get(_CONFIG_KEY, str)
    except (ConfigurationNotFoundError, ConfigurationTypeError):
        return None
    except Exception as exc:  # pragma: no cover - defensive logging
        logger.debug("Failed to read container mode from provider: %s", exc)
        return None


__all__ = [
    "ContainerMode",
    "resolve_container_mode",
]

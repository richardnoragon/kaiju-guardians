"""Compatibility helpers for mixing pygame and pygame-ce features."""

from __future__ import annotations

from importlib import metadata as importlib_metadata
from types import ModuleType
from typing import Any, Optional

try:  # Prefer pygame-ce when available for fuller API coverage.
    import pygame_ce as pygame_module  # type: ignore[import-not-found]
except ImportError:  # pragma: no cover - executed when pygame-ce is missing.
    import pygame as pygame_module

pygame: ModuleType | Any = pygame_module

DIRECTION_LTR_DEFAULT = 0
DIRECTION_RTL_DEFAULT = 1


def ensure_direction_constants() -> None:
    """Backfill pygame_gui expectations when running with vanilla pygame."""
    if not hasattr(pygame, "DIRECTION_LTR"):
        setattr(pygame, "DIRECTION_LTR", DIRECTION_LTR_DEFAULT)
    if not hasattr(pygame, "DIRECTION_RTL"):
        setattr(pygame, "DIRECTION_RTL", DIRECTION_RTL_DEFAULT)
    if not hasattr(pygame, "FRect") and hasattr(pygame, "Rect"):
        setattr(pygame, "FRect", getattr(pygame, "Rect"))
    if not hasattr(pygame, "Event") and hasattr(pygame, "event"):
        event_module = getattr(pygame, "event")
        event_ctor = getattr(event_module, "Event", None)
        if event_ctor:
            setattr(pygame, "Event", event_ctor)
    if not hasattr(pygame, "font"):
        return
    font_module = getattr(pygame, "font")
    font_class = getattr(font_module, "Font", None)
    if font_class and not hasattr(font_class, "set_point_size"):
        _raise_missing_ce_error()


def _raise_missing_ce_error() -> None:
    ce_version = _discover_pygame_ce_version()
    active_version = getattr(getattr(pygame, "version", None), "ver", None)
    if ce_version:
        raise RuntimeError(
            (
                "pygame-ce is installed (version {}) but the active 'pygame' "
                "module reports version {}. Uninstall the 'pygame' wheel and "
                "reinstall pygame-ce to ensure the CE module is imported."
            ).format(ce_version, active_version or "unknown")
        )
    raise RuntimeError("pygame-ce is required: install it via 'pip install pygame-ce'")


def _discover_pygame_ce_version() -> Optional[str]:
    try:
        return importlib_metadata.version("pygame-ce")
    except importlib_metadata.PackageNotFoundError:  # pragma: no cover
        return None

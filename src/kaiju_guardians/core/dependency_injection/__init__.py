#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Dependency Injection System
Comprehensive dependency injection framework with MasterContainer and ServiceRegistry.

This module provides a complete dependency injection system with:
- MasterContainer for centralized service management
- ServiceRegistry for high-performance service resolution
- Fluent registration API with lifetime management
- Hierarchical container support for game systems
- Performance optimizations and diagnostics

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

# Legacy module compatibility
import sys as _sys
from importlib import util as _importlib_util
from pathlib import Path as _Path

# Builders
from .builders.registration_builder import RegistrationBuilder

# Decorators
from .decorators import inject_method, inject_property, injectable

# Exceptions
from .exceptions import (
    CircularDependencyException,
    DIException,
    InvalidRegistrationException,
    LifetimeException,
    ServiceNotFoundException,
)

# Game system containers
from .game_systems import (
    CharacterContainer,
    CombatContainer,
    GameSystemComponentBase,
    GameSystemContainer,
    IGameSystemComponent,
    PuzzleContainer,
)

# Interfaces
from .interfaces.i_container import IContainer, Lifetime
from .interfaces.i_lifetime_manager import ILifetimeManager
from .interfaces.i_registration_builder import IRegistrationBuilder

# Lifetime management
from .lifetime.lifetime_manager import LifetimeManager
from .lifetime.lifetime_scope import LifetimeScope

# Core components
from .master_container import MasterContainer

# Performance components
from .performance.lazy_proxy import Lazy, LazyProxy
from .performance.performance_monitor import PerformanceMonitor

_legacy_path = _Path(__file__).resolve().parent.parent / "dependency_injection.py"
_legacy_spec = _importlib_util.spec_from_file_location(
    "kaiju_guardians.core._dependency_injection_legacy",
    _legacy_path,
)
if _legacy_spec is None or _legacy_spec.loader is None:
    raise ImportError("Legacy dependency_injection module could not be loaded")
_legacy_module = _importlib_util.module_from_spec(_legacy_spec)
_sys.modules[_legacy_spec.name] = _legacy_module
_legacy_spec.loader.exec_module(_legacy_module)

ServiceRegistry = _legacy_module.ServiceRegistry
ServiceLifetime = _legacy_module.ServiceLifetime
ServiceDescriptor = _legacy_module.ServiceDescriptor
ServiceRegistrationError = _legacy_module.ServiceRegistrationError
ServiceResolutionError = _legacy_module.ServiceResolutionError
CircularDependencyError = _legacy_module.CircularDependencyError
ConcurrentServiceContainer = _legacy_module.ConcurrentServiceContainer
get_current_scope = _legacy_module.get_current_scope
set_current_scope = _legacy_module.set_current_scope

__all__ = [
    # Core components
    "MasterContainer",
    "ServiceRegistry",
    # Interfaces
    "IContainer",
    "IRegistrationBuilder",
    "ILifetimeManager",
    "Lifetime",
    # Builders
    "RegistrationBuilder",
    # Lifetime management
    "LifetimeManager",
    "LifetimeScope",
    # Performance components
    "LazyProxy",
    "Lazy",
    "PerformanceMonitor",
    # Game system containers
    "GameSystemContainer",
    "IGameSystemComponent",
    "GameSystemComponentBase",
    "CharacterContainer",
    "PuzzleContainer",
    "CombatContainer",
    # Legacy module exports
    "ServiceLifetime",
    "ServiceDescriptor",
    "ServiceRegistrationError",
    "ServiceResolutionError",
    "CircularDependencyError",
    "ConcurrentServiceContainer",
    "get_current_scope",
    "set_current_scope",
    # Exceptions
    "DIException",
    "ServiceNotFoundException",
    "CircularDependencyException",
    "InvalidRegistrationException",
    "LifetimeException",
    # Decorators
    "injectable",
    "inject_property",
    "inject_method",
]

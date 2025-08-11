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

# Core components
from .master_container import MasterContainer
from .dependency_injection import ServiceRegistry, ServiceLifetime, ServiceDescriptor

# Interfaces
from .interfaces.i_container import IContainer, Lifetime
from .interfaces.i_registration_builder import IRegistrationBuilder
from .interfaces.i_lifetime_manager import ILifetimeManager

# Builders
from .builders.registration_builder import RegistrationBuilder

# Lifetime management
from .lifetime.lifetime_manager import LifetimeManager
from .lifetime.lifetime_scope import LifetimeScope

# Performance components
from .performance.lazy_proxy import LazyProxy, Lazy
from .performance.performance_monitor import PerformanceMonitor

# Game system containers
from .game_systems import (
    GameSystemContainer,
    CharacterContainer,
    PuzzleContainer,
    CombatContainer,
    IGameSystemComponent,
    GameSystemComponentBase,
)

# Exceptions
from .exceptions import (
    DIException,
    ServiceNotFoundException,
    CircularDependencyException,
    InvalidRegistrationException,
    LifetimeException,
)

# Decorators
from .decorators import injectable, inject_property, inject_method

__all__ = [
    # Core components
    "MasterContainer",
    "ServiceRegistry",
    "ServiceLifetime",
    "ServiceDescriptor",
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

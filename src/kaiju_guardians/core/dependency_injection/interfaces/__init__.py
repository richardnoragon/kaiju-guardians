#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - DI Interfaces
Core interfaces for the dependency injection system.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from .i_container import IContainer, Lifetime
from .i_registration_builder import IRegistrationBuilder
from .i_lifetime_manager import ILifetimeManager, ILifetimeScope

__all__ = [
    "IContainer",
    "IRegistrationBuilder",
    "ILifetimeManager",
    "ILifetimeScope",
    "Lifetime",
]

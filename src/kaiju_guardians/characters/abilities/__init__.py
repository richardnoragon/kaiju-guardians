#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Ability System
Character ability system with modular composition.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-10
"""

from .base_ability import BaseAbility, AbilityMetadata
from ..interfaces.i_ability import IAbility, AbilityType, AbilityTarget

__all__ = ["BaseAbility", "AbilityMetadata", "IAbility", "AbilityType", "AbilityTarget"]

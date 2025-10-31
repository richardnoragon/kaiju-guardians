#!/usr/bin/env python3
"""
Kaiju Guardians: Earth's Protectors - Combat Enemies Module
Enemy implementations for combat encounters.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-10-04
"""

from .ancient_construct import AncientConstruct
from .crystal_beast import CrystalBeast
from .enemy_base import EnemyBase, EnemyStats, EnemyType
from .shadow_guardian import ShadowGuardian

__all__ = [
    "EnemyBase",
    "EnemyStats",
    "EnemyType",
    "CrystalBeast",
    "ShadowGuardian",
    "AncientConstruct",
]

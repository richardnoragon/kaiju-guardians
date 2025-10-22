"""
Zone system for Kaiju Guardians.

This module provides comprehensive zone management including environmental design,
interactive elements, navigation, and player progression tracking.
"""

from .coastal_city import CoastalCity
from .crystal_caverns import CrystalCaverns
from .elements import (
    Collectible,
    InteractiveObject,
    NavigationNode,
    SpawnPoint,
    ZoneTrigger,
)
from .interfaces import (
    ElementType,
    IZone,
    IZoneElement,
    IZoneManager,
    ZoneState,
    ZoneTransitionType,
)
from .sky_rift import SkyRift
from .sukos_tunnel_run import SukosTunnelRun

# Zone Implementations
from .temple_of_titans import TempleOfTitans
from .titan_arena import TitanArena
from .volcanic_ridge import VolcanicRidge
from .zone_base import ZoneBase
from .zone_manager import ZoneManager

__all__ = [
    # Interfaces
    "IZone",
    "IZoneElement",
    "IZoneManager",
    "ZoneState",
    "ElementType",
    "ZoneTransitionType",
    # Base Classes
    "ZoneBase",
    "ZoneManager",
    # Elements
    "SpawnPoint",
    "Collectible",
    "InteractiveObject",
    "NavigationNode",
    "ZoneTrigger",
    # Zone Implementations
    "TempleOfTitans",
    "CrystalCaverns",
    "SukosTunnelRun",
    "CoastalCity",
    "VolcanicRidge",
    "TitanArena",
    "SkyRift",
]

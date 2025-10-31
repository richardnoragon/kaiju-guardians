"""
Data models for saveable game state.
"""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class CharacterSaveData:
    """Save data for a character."""

    character_id: str
    name: str
    level: int
    experience: int
    health: float
    max_health: float
    energy: float
    max_energy: float
    position_x: float
    position_y: float
    zone_id: str
    abilities: List[str] = field(default_factory=list)
    equipment: Dict[str, str] = field(default_factory=dict)
    stats: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "character_id": self.character_id,
            "name": self.name,
            "level": self.level,
            "experience": self.experience,
            "health": self.health,
            "max_health": self.max_health,
            "energy": self.energy,
            "max_energy": self.max_energy,
            "position_x": self.position_x,
            "position_y": self.position_y,
            "zone_id": self.zone_id,
            "abilities": self.abilities,
            "equipment": self.equipment,
            "stats": self.stats,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CharacterSaveData":
        """Create from dictionary."""
        return cls(
            character_id=data["character_id"],
            name=data["name"],
            level=data["level"],
            experience=data["experience"],
            health=data["health"],
            max_health=data["max_health"],
            energy=data["energy"],
            max_energy=data["max_energy"],
            position_x=data["position_x"],
            position_y=data["position_y"],
            zone_id=data["zone_id"],
            abilities=data.get("abilities", []),
            equipment=data.get("equipment", {}),
            stats=data.get("stats", {}),
        )

    def validate(self) -> bool:
        """Validate character data."""
        return (
            self.level >= 1
            and self.health >= 0
            and self.health <= self.max_health
            and self.energy >= 0
            and self.energy <= self.max_energy
        )


@dataclass
class ZoneSaveData:
    """Save data for a zone."""

    zone_id: str
    visited: bool = False
    completed: bool = False
    completion_percentage: float = 0.0
    puzzles_completed: List[str] = field(default_factory=list)
    collectibles_found: List[str] = field(default_factory=list)
    npcs_met: List[str] = field(default_factory=list)
    time_spent_seconds: float = 0.0
    visit_count: int = 0
    custom_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "zone_id": self.zone_id,
            "visited": self.visited,
            "completed": self.completed,
            "completion_percentage": self.completion_percentage,
            "puzzles_completed": self.puzzles_completed,
            "collectibles_found": self.collectibles_found,
            "npcs_met": self.npcs_met,
            "time_spent_seconds": self.time_spent_seconds,
            "visit_count": self.visit_count,
            "custom_data": self.custom_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ZoneSaveData":
        """Create from dictionary."""
        return cls(
            zone_id=data["zone_id"],
            visited=data.get("visited", False),
            completed=data.get("completed", False),
            completion_percentage=data.get("completion_percentage", 0.0),
            puzzles_completed=data.get("puzzles_completed", []),
            collectibles_found=data.get("collectibles_found", []),
            npcs_met=data.get("npcs_met", []),
            time_spent_seconds=data.get("time_spent_seconds", 0.0),
            visit_count=data.get("visit_count", 0),
            custom_data=data.get("custom_data", {}),
        )

    def validate(self) -> bool:
        """Validate zone data."""
        return (
            0.0 <= self.completion_percentage <= 100.0
            and self.time_spent_seconds >= 0
            and self.visit_count >= 0
        )


@dataclass
class InventorySaveData:
    """Save data for inventory."""

    items: Dict[str, int] = field(default_factory=dict)
    capacity: int = 100
    currency: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "items": self.items,
            "capacity": self.capacity,
            "currency": self.currency,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "InventorySaveData":
        """Create from dictionary."""
        return cls(
            items=data.get("items", {}),
            capacity=data.get("capacity", 100),
            currency=data.get("currency", 0),
        )

    def validate(self) -> bool:
        """Validate inventory data."""
        return (
            self.capacity > 0
            and self.currency >= 0
            and all(count >= 0 for count in self.items.values())
        )


@dataclass
class SettingsSaveData:
    """Save data for game settings."""

    master_volume: float = 0.8
    music_volume: float = 0.7
    sfx_volume: float = 0.8
    fullscreen: bool = False
    resolution_width: int = 1280
    resolution_height: int = 720
    vsync: bool = True
    language: str = "en"
    difficulty: str = "normal"

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "master_volume": self.master_volume,
            "music_volume": self.music_volume,
            "sfx_volume": self.sfx_volume,
            "fullscreen": self.fullscreen,
            "resolution_width": self.resolution_width,
            "resolution_height": self.resolution_height,
            "vsync": self.vsync,
            "language": self.language,
            "difficulty": self.difficulty,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SettingsSaveData":
        """Create from dictionary."""
        return cls(
            master_volume=data.get("master_volume", 0.8),
            music_volume=data.get("music_volume", 0.7),
            sfx_volume=data.get("sfx_volume", 0.8),
            fullscreen=data.get("fullscreen", False),
            resolution_width=data.get("resolution_width", 1280),
            resolution_height=data.get("resolution_height", 720),
            vsync=data.get("vsync", True),
            language=data.get("language", "en"),
            difficulty=data.get("difficulty", "normal"),
        )

    def validate(self) -> bool:
        """Validate settings data."""
        return (
            0.0 <= self.master_volume <= 1.0
            and 0.0 <= self.music_volume <= 1.0
            and 0.0 <= self.sfx_volume <= 1.0
            and self.resolution_width > 0
            and self.resolution_height > 0
        )


@dataclass
class GameSaveData:
    """Complete game save data."""

    version: str
    character: CharacterSaveData
    zones: Dict[str, ZoneSaveData] = field(default_factory=dict)
    inventory: InventorySaveData = field(default_factory=InventorySaveData)
    settings: SettingsSaveData = field(default_factory=SettingsSaveData)
    playtime_seconds: float = 0.0
    achievements: List[str] = field(default_factory=list)
    flags: Dict[str, bool] = field(default_factory=dict)
    custom_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "version": self.version,
            "character": self.character.to_dict(),
            "zones": {zone_id: zone.to_dict() for zone_id, zone in self.zones.items()},
            "inventory": self.inventory.to_dict(),
            "settings": self.settings.to_dict(),
            "playtime_seconds": self.playtime_seconds,
            "achievements": self.achievements,
            "flags": self.flags,
            "custom_data": self.custom_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GameSaveData":
        """Create from dictionary."""
        return cls(
            version=data["version"],
            character=CharacterSaveData.from_dict(data["character"]),
            zones={
                zone_id: ZoneSaveData.from_dict(zone_data)
                for zone_id, zone_data in data.get("zones", {}).items()
            },
            inventory=InventorySaveData.from_dict(data.get("inventory", {})),
            settings=SettingsSaveData.from_dict(data.get("settings", {})),
            playtime_seconds=data.get("playtime_seconds", 0.0),
            achievements=data.get("achievements", []),
            flags=data.get("flags", {}),
            custom_data=data.get("custom_data", {}),
        )

    def validate(self) -> bool:
        """Validate all game data."""
        return (
            self.character.validate()
            and self.inventory.validate()
            and self.settings.validate()
            and all(zone.validate() for zone in self.zones.values())
            and self.playtime_seconds >= 0.0
        )

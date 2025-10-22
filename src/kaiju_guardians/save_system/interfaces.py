"""
Core interfaces for the save/load system.

This module defines all the interfaces and data classes used throughout
the save/load system for type safety and architectural consistency.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Protocol


class SaveError(Exception):
    """Base exception for save operations."""

    pass


class LoadError(Exception):
    """Base exception for load operations."""

    pass


class SaveFormat(Enum):
    """Supported save file formats."""

    JSON = "json"
    BINARY = "binary"
    COMPRESSED = "compressed"


class CompressionLevel(Enum):
    """Compression levels for save files."""

    NONE = 0
    FAST = 1
    BALANCED = 6
    MAX = 9


@dataclass
class SaveMetadata:
    """Metadata associated with a save file."""

    slot_id: int
    description: str
    timestamp: datetime
    version: str
    format: SaveFormat
    size_bytes: int
    playtime_seconds: float
    character_name: Optional[str] = None
    character_level: Optional[int] = None
    zone_name: Optional[str] = None
    completion_percentage: float = 0.0
    screenshot_path: Optional[Path] = None
    custom_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert metadata to dictionary."""
        return {
            "slot_id": self.slot_id,
            "description": self.description,
            "timestamp": self.timestamp.isoformat(),
            "version": self.version,
            "format": self.format.value,
            "size_bytes": self.size_bytes,
            "playtime_seconds": self.playtime_seconds,
            "character_name": self.character_name,
            "character_level": self.character_level,
            "zone_name": self.zone_name,
            "completion_percentage": self.completion_percentage,
            "screenshot_path": (
                str(self.screenshot_path) if self.screenshot_path else None
            ),
            "custom_data": self.custom_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SaveMetadata":
        """Create metadata from dictionary."""
        return cls(
            slot_id=data["slot_id"],
            description=data["description"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            version=data["version"],
            format=SaveFormat(data["format"]),
            size_bytes=data["size_bytes"],
            playtime_seconds=data["playtime_seconds"],
            character_name=data.get("character_name"),
            character_level=data.get("character_level"),
            zone_name=data.get("zone_name"),
            completion_percentage=data.get("completion_percentage", 0.0),
            screenshot_path=(
                Path(data["screenshot_path"]) if data.get("screenshot_path") else None
            ),
            custom_data=data.get("custom_data", {}),
        )


@dataclass
class SaveResult:
    """Result of a save operation."""

    success: bool
    slot_id: int
    file_path: Optional[Path] = None
    metadata: Optional[SaveMetadata] = None
    error: Optional[str] = None
    duration_ms: float = 0.0


@dataclass
class LoadResult:
    """Result of a load operation."""

    success: bool
    slot_id: int
    data: Optional[Any] = None
    metadata: Optional[SaveMetadata] = None
    error: Optional[str] = None
    duration_ms: float = 0.0


class ISaveData(Protocol):
    """Interface for saveable data objects."""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize data to dictionary."""
        ...

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ISaveData":
        """Deserialize data from dictionary."""
        ...

    def validate(self) -> bool:
        """Validate data integrity."""
        ...


class ISaveFormat(ABC):
    """Interface for save file format handlers."""

    @abstractmethod
    async def serialize(self, data: Dict[str, Any], file_path: Path) -> None:
        """
        Serialize data to file.

        Args:
            data: Data to serialize
            file_path: Target file path

        Raises:
            SaveError: If serialization fails
        """
        pass

    @abstractmethod
    async def deserialize(self, file_path: Path) -> Dict[str, Any]:
        """
        Deserialize data from file.

        Args:
            file_path: Source file path

        Returns:
            Deserialized data dictionary

        Raises:
            LoadError: If deserialization fails
        """
        pass

    @abstractmethod
    def get_file_extension(self) -> str:
        """Get file extension for this format."""
        pass

    @abstractmethod
    def get_format_name(self) -> str:
        """Get human-readable format name."""
        pass


class ISaveSlot(Protocol):
    """Interface for a save slot."""

    slot_id: int
    is_used: bool
    metadata: Optional[SaveMetadata]

    def get_file_path(self) -> Path:
        """Get the file path for this slot."""
        ...

    def is_empty(self) -> bool:
        """Check if slot is empty."""
        ...


ProgressCallback = Callable[[float, str], None]


class ISaveManager(ABC):
    """Interface for the save manager."""

    @abstractmethod
    async def save_game(
        self,
        slot_id: int,
        data: ISaveData,
        description: str = "",
        progress_callback: Optional[ProgressCallback] = None,
    ) -> SaveResult:
        """
        Save game data to a slot.

        Args:
            slot_id: Save slot ID (1-based)
            data: Game data to save
            description: Optional save description
            progress_callback: Optional callback for progress updates

        Returns:
            SaveResult with operation status
        """
        pass

    @abstractmethod
    async def load_game(
        self,
        slot_id: int,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> LoadResult:
        """
        Load game data from a slot.

        Args:
            slot_id: Save slot ID (1-based)
            progress_callback: Optional callback for progress updates

        Returns:
            LoadResult with loaded data or error
        """
        pass

    @abstractmethod
    async def auto_save(
        self,
        data: ISaveData,
        checkpoint_name: str = "",
    ) -> SaveResult:
        """
        Perform an auto-save operation.

        Args:
            data: Game data to save
            checkpoint_name: Optional checkpoint identifier

        Returns:
            SaveResult with operation status
        """
        pass

    @abstractmethod
    async def delete_save(self, slot_id: int) -> bool:
        """
        Delete a save file.

        Args:
            slot_id: Save slot ID to delete

        Returns:
            True if deletion successful
        """
        pass

    @abstractmethod
    def get_slot_metadata(self, slot_id: int) -> Optional[SaveMetadata]:
        """
        Get metadata for a save slot.

        Args:
            slot_id: Save slot ID

        Returns:
            SaveMetadata if slot exists, None otherwise
        """
        pass

    @abstractmethod
    def list_saves(self) -> List[SaveMetadata]:
        """
        List all available saves.

        Returns:
            List of save metadata, sorted by timestamp
        """
        pass

    @abstractmethod
    def get_available_slots(self) -> List[int]:
        """
        Get list of available (empty) save slots.

        Returns:
            List of empty slot IDs
        """
        pass

    @abstractmethod
    async def migrate_save(
        self,
        slot_id: int,
        target_version: str,
    ) -> bool:
        """
        Migrate a save file to a different version.

        Args:
            slot_id: Save slot ID to migrate
            target_version: Target version string

        Returns:
            True if migration successful
        """
        pass

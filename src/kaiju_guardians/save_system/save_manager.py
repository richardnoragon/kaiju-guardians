"""
Main save manager implementation.
"""

import asyncio
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .config import SaveConfig
from .formats import BinaryFormat, CompressedFormat, JSONFormat
from .interfaces import (
    ISaveData,
    ISaveFormat,
    ISaveManager,
    LoadError,
    LoadResult,
    ProgressCallback,
    SaveError,
    SaveFormat,
    SaveMetadata,
    SaveResult,
)
from .models import GameSaveData

__version__ = "1.0.0"


class SaveManager(ISaveManager):
    """Main save manager for handling all save/load operations."""

    def __init__(self, config: Optional[SaveConfig] = None):
        """
        Initialize save manager.

        Args:
            config: Save configuration (uses defaults if None)
        """
        self.config = config or SaveConfig()
        self.config.ensure_directories()

        # Format handlers
        self._formats: Dict[SaveFormat, ISaveFormat] = {
            SaveFormat.JSON: JSONFormat(),
            SaveFormat.BINARY: BinaryFormat(),
            SaveFormat.COMPRESSED: CompressedFormat(
                compression_level=self.config.compression_level.value
            ),
        }

        # Auto-save state
        self._auto_save_counter = 0
        self._last_auto_save_time = 0.0

    def _get_save_path(self, slot_id: int) -> Path:
        """Get file path for a save slot."""
        format_handler = self._formats[self.config.default_format]
        extension = format_handler.get_file_extension()
        return self.config.save_directory / f"save_slot_{slot_id}{extension}"

    def _get_auto_save_path(self, checkpoint: str = "") -> Path:
        """Get file path for an auto-save."""
        format_handler = self._formats[self.config.default_format]
        extension = format_handler.get_file_extension()
        if checkpoint:
            filename = f"auto_save_{checkpoint}{extension}"
        else:
            self._auto_save_counter += 1
            counter = self._auto_save_counter % self.config.max_auto_saves
            filename = f"auto_save_{counter}{extension}"
        return self.config.auto_save_directory / filename

    def _get_backup_path(self, slot_id: int) -> Path:
        """Get backup file path for a save slot."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        format_handler = self._formats[self.config.default_format]
        extension = format_handler.get_file_extension()
        return self.config.backup_directory / f"backup_{slot_id}_{timestamp}{extension}"

    def _create_metadata(
        self,
        slot_id: int,
        data: GameSaveData,
        file_path: Path,
        description: str = "",
    ) -> SaveMetadata:
        """Create metadata for a save."""
        return SaveMetadata(
            slot_id=slot_id,
            description=description,
            timestamp=datetime.now(),
            version=data.version,
            format=self.config.default_format,
            size_bytes=file_path.stat().st_size if file_path.exists() else 0,
            playtime_seconds=data.playtime_seconds,
            character_name=data.character.name,
            character_level=data.character.level,
            zone_name=data.character.zone_id,
            completion_percentage=self._calculate_completion(data),
        )

    def _calculate_completion(self, data: GameSaveData) -> float:
        """Calculate game completion percentage."""
        if not data.zones:
            return 0.0

        completed = sum(1 for zone in data.zones.values() if zone.completed)
        return (completed / len(data.zones)) * 100.0

    async def save_game(
        self,
        slot_id: int,
        data: ISaveData,
        description: str = "",
        progress_callback: Optional[ProgressCallback] = None,
    ) -> SaveResult:
        """Save game data to a slot."""
        start_time = time.time()

        try:
            # Validate slot ID
            if not 1 <= slot_id <= self.config.max_slots:
                raise SaveError(
                    f"Invalid slot ID: {slot_id} "
                    f"(must be 1-{self.config.max_slots})"
                )

            # Validate data
            if self.config.validate_on_save and not data.validate():
                raise SaveError("Save data validation failed")

            if progress_callback:
                progress_callback(0.1, "Preparing save data...")

            # Convert data to dict
            save_dict = data.to_dict()

            if progress_callback:
                progress_callback(0.3, "Creating backup...")

            # Create backup if enabled and save exists
            file_path = self._get_save_path(slot_id)
            if self.config.create_backup_on_save and file_path.exists():
                backup_path = self._get_backup_path(slot_id)
                shutil.copy2(file_path, backup_path)

                # Clean old backups
                self._cleanup_old_backups(slot_id)

            if progress_callback:
                progress_callback(0.5, "Writing save file...")

            # Write save file
            format_handler = self._formats[self.config.default_format]
            await format_handler.serialize(save_dict, file_path)

            if progress_callback:
                progress_callback(0.9, "Creating metadata...")

            # Create metadata
            if isinstance(data, GameSaveData):
                metadata = self._create_metadata(slot_id, data, file_path, description)
            else:
                metadata = None

            if progress_callback:
                progress_callback(1.0, "Save complete!")

            duration_ms = (time.time() - start_time) * 1000

            return SaveResult(
                success=True,
                slot_id=slot_id,
                file_path=file_path,
                metadata=metadata,
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return SaveResult(
                success=False,
                slot_id=slot_id,
                error=str(e),
                duration_ms=duration_ms,
            )

    async def load_game(
        self,
        slot_id: int,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> LoadResult:
        """Load game data from a slot."""
        start_time = time.time()

        try:
            # Validate slot ID
            if not 1 <= slot_id <= self.config.max_slots:
                raise LoadError(
                    f"Invalid slot ID: {slot_id} "
                    f"(must be 1-{self.config.max_slots})"
                )

            if progress_callback:
                progress_callback(0.1, "Locating save file...")

            # Check if save exists
            file_path = self._get_save_path(slot_id)
            if not file_path.exists():
                raise LoadError(f"Save slot {slot_id} is empty")

            if progress_callback:
                progress_callback(0.3, "Reading save file...")

            # Load save file
            format_handler = self._formats[self.config.default_format]
            save_dict = await format_handler.deserialize(file_path)

            if progress_callback:
                progress_callback(0.7, "Parsing save data...")

            # Convert to GameSaveData
            data = GameSaveData.from_dict(save_dict)

            # Validate data
            if self.config.validate_on_load and not data.validate():
                raise LoadError("Loaded data validation failed")

            if progress_callback:
                progress_callback(0.9, "Creating metadata...")

            # Create metadata
            metadata = self._create_metadata(slot_id, data, file_path)

            if progress_callback:
                progress_callback(1.0, "Load complete!")

            duration_ms = (time.time() - start_time) * 1000

            return LoadResult(
                success=True,
                slot_id=slot_id,
                data=data,
                metadata=metadata,
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return LoadResult(
                success=False,
                slot_id=slot_id,
                error=str(e),
                duration_ms=duration_ms,
            )

    async def auto_save(
        self,
        data: ISaveData,
        checkpoint_name: str = "",
    ) -> SaveResult:
        """Perform an auto-save operation."""
        if not self.config.auto_save_enabled:
            return SaveResult(
                success=False,
                slot_id=-1,
                error="Auto-save is disabled",
            )

        start_time = time.time()

        try:
            # Validate data
            if self.config.validate_on_save and not data.validate():
                raise SaveError("Auto-save data validation failed")

            # Convert data to dict
            save_dict = data.to_dict()

            # Get auto-save path
            file_path = self._get_auto_save_path(checkpoint_name)

            # Write save file
            format_handler = self._formats[self.config.default_format]
            await format_handler.serialize(save_dict, file_path)

            # Clean old auto-saves
            self._cleanup_old_auto_saves()

            # Update last auto-save time
            self._last_auto_save_time = time.time()

            duration_ms = (time.time() - start_time) * 1000

            return SaveResult(
                success=True,
                slot_id=-1,
                file_path=file_path,
                duration_ms=duration_ms,
            )

        except Exception as e:
            duration_ms = (time.time() - start_time) * 1000
            return SaveResult(
                success=False,
                slot_id=-1,
                error=str(e),
                duration_ms=duration_ms,
            )

    async def delete_save(self, slot_id: int) -> bool:
        """Delete a save file."""
        try:
            file_path = self._get_save_path(slot_id)
            if file_path.exists():
                file_path.unlink()
                return True
            return False
        except Exception:
            return False

    def get_slot_metadata(self, slot_id: int) -> Optional[SaveMetadata]:
        """Get metadata for a save slot."""
        try:
            file_path = self._get_save_path(slot_id)
            if not file_path.exists():
                return None

            # For now, return basic metadata
            # In production, metadata would be stored separately
            return SaveMetadata(
                slot_id=slot_id,
                description="",
                timestamp=datetime.fromtimestamp(file_path.stat().st_mtime),
                version=__version__,
                format=self.config.default_format,
                size_bytes=file_path.stat().st_size,
                playtime_seconds=0.0,
            )
        except Exception:
            return None

    def list_saves(self) -> List[SaveMetadata]:
        """List all available saves."""
        saves = []
        for slot_id in range(1, self.config.max_slots + 1):
            metadata = self.get_slot_metadata(slot_id)
            if metadata:
                saves.append(metadata)

        # Sort by timestamp (newest first)
        saves.sort(key=lambda x: x.timestamp, reverse=True)
        return saves

    def get_available_slots(self) -> List[int]:
        """Get list of available (empty) save slots."""
        available = []
        for slot_id in range(1, self.config.max_slots + 1):
            if not self._get_save_path(slot_id).exists():
                available.append(slot_id)
        return available

    async def migrate_save(
        self,
        slot_id: int,
        target_version: str,
    ) -> bool:
        """Migrate a save file to a different version."""
        # Placeholder for migration logic
        # In production, this would use version-specific migrators
        return False

    def _cleanup_old_backups(self, slot_id: int) -> None:
        """Remove old backups beyond max_backups limit."""
        pattern = f"backup_{slot_id}_*.sav*"
        backups = sorted(
            self.config.backup_directory.glob(pattern),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        # Remove old backups
        for backup in backups[self.config.max_backups :]:
            backup.unlink()

    def _cleanup_old_auto_saves(self) -> None:
        """Remove old auto-saves beyond max_auto_saves limit."""
        pattern = "auto_save_*"
        auto_saves = sorted(
            self.config.auto_save_directory.glob(pattern),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )

        # Remove old auto-saves
        for auto_save in auto_saves[self.config.max_auto_saves :]:
            auto_save.unlink()

    def should_auto_save(self) -> bool:
        """Check if enough time has passed for an auto-save."""
        if not self.config.auto_save_enabled:
            return False

        current_time = time.time()
        elapsed = current_time - self._last_auto_save_time
        return elapsed >= self.config.auto_save_interval_seconds

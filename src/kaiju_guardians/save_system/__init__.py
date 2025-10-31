"""
Save/Load System for Kaiju Guardians.

This module provides comprehensive save/load functionality with support for:
- Multiple save slots
- Auto-save and checkpoints
- Multiple file formats (JSON, binary, compressed)
- Progress indicators
- Version management and migration
- Error handling and validation
- Backward compatibility

Example:
    >>> from kaiju_guardians.save_system import SaveManager, SaveConfig
    >>> manager = SaveManager(SaveConfig(save_directory="./saves"))
    >>> await manager.save_game(slot=1, description="Temple entrance")
    >>> game_state = await manager.load_game(slot=1)
"""

from .config import CompressionLevel, SaveConfig, SaveFormat
from .interfaces import (
    ISaveData,
    ISaveFormat,
    ISaveManager,
    ISaveSlot,
    LoadError,
    LoadResult,
    SaveError,
    SaveMetadata,
    SaveResult,
)
from .models import (
    CharacterSaveData,
    GameSaveData,
    InventorySaveData,
    SettingsSaveData,
    ZoneSaveData,
)
from .save_manager import SaveManager

__all__ = [
    # Interfaces
    "ISaveManager",
    "ISaveData",
    "ISaveFormat",
    "ISaveSlot",
    "SaveMetadata",
    "SaveResult",
    "LoadResult",
    "SaveError",
    "LoadError",
    # Core
    "SaveManager",
    "SaveConfig",
    "SaveFormat",
    "CompressionLevel",
    # Models
    "GameSaveData",
    "CharacterSaveData",
    "ZoneSaveData",
    "InventorySaveData",
    "SettingsSaveData",
]

__version__ = "1.0.0"

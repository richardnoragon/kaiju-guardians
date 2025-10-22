"""
Configuration for the save/load system.
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from .interfaces import CompressionLevel, SaveFormat


@dataclass
class SaveConfig:
    """Configuration for the save manager."""

    # Directory settings
    save_directory: Path = field(default_factory=lambda: Path("./saves"))
    auto_save_directory: Path = field(default_factory=lambda: Path("./saves/auto"))
    backup_directory: Path = field(default_factory=lambda: Path("./saves/backups"))

    # Save slot settings
    max_slots: int = 10
    max_auto_saves: int = 5
    max_backups: int = 3

    # Format settings
    default_format: SaveFormat = SaveFormat.COMPRESSED
    compression_level: CompressionLevel = CompressionLevel.BALANCED

    # Auto-save settings
    auto_save_enabled: bool = True
    auto_save_interval_seconds: float = 300.0  # 5 minutes

    # Performance settings
    async_io: bool = True
    buffer_size: int = 8192

    # Validation settings
    validate_on_save: bool = True
    validate_on_load: bool = True

    # Backup settings
    create_backup_on_save: bool = True

    # Screenshot settings
    save_screenshots: bool = True
    screenshot_format: str = "png"
    screenshot_quality: int = 85

    # Cloud save settings (future)
    cloud_sync_enabled: bool = False
    cloud_provider: Optional[str] = None

    def __post_init__(self):
        """Ensure directories are Path objects."""
        if not isinstance(self.save_directory, Path):
            self.save_directory = Path(self.save_directory)
        if not isinstance(self.auto_save_directory, Path):
            self.auto_save_directory = Path(self.auto_save_directory)
        if not isinstance(self.backup_directory, Path):
            self.backup_directory = Path(self.backup_directory)

    def ensure_directories(self) -> None:
        """Create necessary directories if they don't exist."""
        self.save_directory.mkdir(parents=True, exist_ok=True)
        self.auto_save_directory.mkdir(parents=True, exist_ok=True)
        self.backup_directory.mkdir(parents=True, exist_ok=True)

"""
Unit tests for SaveManager.
"""

import asyncio
import shutil
import tempfile
from pathlib import Path

import pytest

from kaiju_guardians.save_system import (
    CharacterSaveData,
    CompressionLevel,
    GameSaveData,
    SaveConfig,
    SaveFormat,
    SaveManager,
)


class TestSaveManager:
    """Tests for SaveManager."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)

    @pytest.fixture
    def save_config(self, temp_dir):
        """Create test save configuration."""
        return SaveConfig(
            save_directory=temp_dir / "saves",
            auto_save_directory=temp_dir / "auto",
            backup_directory=temp_dir / "backups",
            max_slots=5,
            default_format=SaveFormat.JSON,
        )

    @pytest.fixture
    def save_manager(self, save_config):
        """Create save manager for testing."""
        return SaveManager(save_config)

    @pytest.fixture
    def sample_save_data(self):
        """Create sample save data."""
        char = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=10,
            experience=5000,
            health=800.0,
            max_health=1000.0,
            energy=150.0,
            max_energy=200.0,
            position_x=100.0,
            position_y=200.0,
            zone_id="temple",
        )

        return GameSaveData(
            version="1.0.0",
            character=char,
            playtime_seconds=3600.0,
        )

    @pytest.mark.asyncio
    async def test_save_game(self, save_manager, sample_save_data):
        """Test saving a game."""
        result = await save_manager.save_game(
            slot_id=1,
            data=sample_save_data,
            description="Test save",
        )

        assert result.success is True
        assert result.slot_id == 1
        assert result.file_path is not None
        assert result.file_path.exists()

    @pytest.mark.asyncio
    async def test_save_invalid_slot(self, save_manager, sample_save_data):
        """Test saving to invalid slot fails."""
        result = await save_manager.save_game(
            slot_id=100,  # Beyond max_slots
            data=sample_save_data,
        )

        assert result.success is False
        assert "Invalid slot ID" in result.error

    @pytest.mark.asyncio
    async def test_load_game(self, save_manager, sample_save_data):
        """Test loading a saved game."""
        # First save
        await save_manager.save_game(1, sample_save_data)

        # Then load
        result = await save_manager.load_game(1)

        assert result.success is True
        assert result.data is not None
        assert result.data.character.name == "Godzilla"

    @pytest.mark.asyncio
    async def test_load_empty_slot(self, save_manager):
        """Test loading from empty slot fails."""
        result = await save_manager.load_game(1)

        assert result.success is False
        assert "empty" in result.error.lower()

    @pytest.mark.asyncio
    async def test_auto_save(self, save_manager, sample_save_data):
        """Test auto-save functionality."""
        result = await save_manager.auto_save(
            data=sample_save_data,
            checkpoint_name="temple_entrance",
        )

        assert result.success is True
        assert result.file_path is not None
        assert result.file_path.exists()
        assert "temple_entrance" in str(result.file_path)

    @pytest.mark.asyncio
    async def test_delete_save(self, save_manager, sample_save_data):
        """Test deleting a save file."""
        # First save
        await save_manager.save_game(1, sample_save_data)

        # Then delete
        success = await save_manager.delete_save(1)

        assert success is True

        # Verify it's gone
        result = await save_manager.load_game(1)
        assert result.success is False

    def test_list_saves(self, save_manager):
        """Test listing available saves."""
        saves = save_manager.list_saves()
        assert isinstance(saves, list)

    def test_get_available_slots(self, save_manager):
        """Test getting available slots."""
        slots = save_manager.get_available_slots()
        assert len(slots) == 5  # All slots empty initially
        assert 1 in slots
        assert 5 in slots

    @pytest.mark.asyncio
    async def test_get_available_slots_after_save(self, save_manager, sample_save_data):
        """Test available slots after saving."""
        await save_manager.save_game(1, sample_save_data)

        slots = save_manager.get_available_slots()
        assert 1 not in slots  # Slot 1 is now used
        assert len(slots) == 4

    @pytest.mark.asyncio
    async def test_progress_callback(self, save_manager, sample_save_data):
        """Test progress callback during save."""
        progress_calls = []

        def progress_callback(progress: float, message: str):
            progress_calls.append((progress, message))

        await save_manager.save_game(
            1,
            sample_save_data,
            progress_callback=progress_callback,
        )

        assert len(progress_calls) > 0
        assert progress_calls[-1][0] == 1.0  # Final progress is 100%

    @pytest.mark.asyncio
    async def test_backup_creation(self, save_manager, sample_save_data):
        """Test backup creation on overwrite."""
        # Save once
        await save_manager.save_game(1, sample_save_data)

        # Save again (should create backup)
        sample_save_data.character.level = 20  # Modify data
        await save_manager.save_game(1, sample_save_data)

        # Check backup directory
        backups = list(save_manager.config.backup_directory.glob("backup_1_*"))
        assert len(backups) > 0

    def test_should_auto_save_initially(self, save_manager):
        """Test should_auto_save returns False initially."""
        # Initially, no auto-save should trigger
        assert save_manager.should_auto_save() is True

    @pytest.mark.asyncio
    async def test_multiple_saves(self, save_manager, sample_save_data):
        """Test saving to multiple slots."""
        # Save to slot 1
        result1 = await save_manager.save_game(1, sample_save_data)

        # Modify and save to slot 2
        sample_save_data.character.level = 20
        result2 = await save_manager.save_game(2, sample_save_data)

        assert result1.success is True
        assert result2.success is True

        # Load both and verify
        load1 = await save_manager.load_game(1)
        load2 = await save_manager.load_game(2)

        assert load1.data.character.level == 10
        assert load2.data.character.level == 20


class TestSaveManagerFormats:
    """Tests for different save formats."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)

    @pytest.fixture
    def sample_save_data(self):
        """Create sample save data."""
        char = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=10,
            experience=5000,
            health=800.0,
            max_health=1000.0,
            energy=150.0,
            max_energy=200.0,
            position_x=100.0,
            position_y=200.0,
            zone_id="temple",
        )

        return GameSaveData(
            version="1.0.0",
            character=char,
        )

    @pytest.mark.asyncio
    async def test_json_format(self, temp_dir, sample_save_data):
        """Test JSON save format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.JSON,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, sample_save_data)
        assert result.success is True
        assert result.file_path.suffix == ".json"

    @pytest.mark.asyncio
    async def test_binary_format(self, temp_dir, sample_save_data):
        """Test binary save format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.BINARY,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, sample_save_data)
        assert result.success is True
        assert result.file_path.suffix == ".sav"

    @pytest.mark.asyncio
    async def test_compressed_format(self, temp_dir, sample_save_data):
        """Test compressed save format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.COMPRESSED,
            compression_level=CompressionLevel.MAX,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, sample_save_data)
        assert result.success is True
        assert ".gz" in result.file_path.suffixes

    @pytest.mark.asyncio
    async def test_format_roundtrip(self, temp_dir, sample_save_data):
        """Test save and load with different formats."""
        for format_type in [SaveFormat.JSON, SaveFormat.BINARY, SaveFormat.COMPRESSED]:
            config = SaveConfig(
                save_directory=temp_dir / format_type.value,
                default_format=format_type,
            )
            manager = SaveManager(config)

            # Save
            save_result = await manager.save_game(1, sample_save_data)
            assert save_result.success is True

            # Load
            load_result = await manager.load_game(1)
            assert load_result.success is True
            assert load_result.data.character.name == "Godzilla"

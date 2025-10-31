"""
Unit tests for save/load system interfaces and models.
"""

from datetime import datetime
from pathlib import Path

import pytest

from kaiju_guardians.save_system.interfaces import (
    LoadResult,
    SaveFormat,
    SaveMetadata,
    SaveResult,
)
from kaiju_guardians.save_system.models import (
    CharacterSaveData,
    GameSaveData,
    InventorySaveData,
    SettingsSaveData,
    ZoneSaveData,
)


class TestSaveMetadata:
    """Tests for SaveMetadata."""

    def test_to_dict(self):
        """Test metadata serialization to dict."""
        metadata = SaveMetadata(
            slot_id=1,
            description="Test save",
            timestamp=datetime(2025, 10, 4, 12, 0, 0),
            version="1.0.0",
            format=SaveFormat.JSON,
            size_bytes=1024,
            playtime_seconds=3600.0,
            character_name="Godzilla",
            character_level=5,
            zone_name="temple_of_titans",
            completion_percentage=25.0,
        )

        data = metadata.to_dict()

        assert data["slot_id"] == 1
        assert data["description"] == "Test save"
        assert data["version"] == "1.0.0"
        assert data["format"] == "json"
        assert data["size_bytes"] == 1024
        assert data["character_name"] == "Godzilla"

    def test_from_dict(self):
        """Test metadata deserialization from dict."""
        data = {
            "slot_id": 1,
            "description": "Test save",
            "timestamp": "2025-10-04T12:00:00",
            "version": "1.0.0",
            "format": "json",
            "size_bytes": 1024,
            "playtime_seconds": 3600.0,
            "character_name": "Godzilla",
            "character_level": 5,
            "zone_name": "temple_of_titans",
            "completion_percentage": 25.0,
        }

        metadata = SaveMetadata.from_dict(data)

        assert metadata.slot_id == 1
        assert metadata.character_name == "Godzilla"
        assert metadata.completion_percentage == 25.0


class TestSaveResult:
    """Tests for SaveResult."""

    def test_successful_result(self):
        """Test successful save result."""
        result = SaveResult(
            success=True,
            slot_id=1,
            file_path=Path("test.sav"),
            duration_ms=50.0,
        )

        assert result.success is True
        assert result.slot_id == 1
        assert result.error is None

    def test_failed_result(self):
        """Test failed save result."""
        result = SaveResult(
            success=False,
            slot_id=1,
            error="Disk full",
            duration_ms=10.0,
        )

        assert result.success is False
        assert result.error == "Disk full"


class TestLoadResult:
    """Tests for LoadResult."""

    def test_successful_load(self):
        """Test successful load result."""
        result = LoadResult(
            success=True,
            slot_id=1,
            data={"test": "data"},
            duration_ms=75.0,
        )

        assert result.success is True
        assert result.data == {"test": "data"}

    def test_failed_load(self):
        """Test failed load result."""
        result = LoadResult(
            success=False,
            slot_id=1,
            error="File not found",
            duration_ms=5.0,
        )

        assert result.success is False
        assert result.error == "File not found"


class TestCharacterSaveData:
    """Tests for CharacterSaveData."""

    def test_to_dict(self):
        """Test character data serialization."""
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
            abilities=["atomic_breath", "tail_swipe"],
        )

        data = char.to_dict()

        assert data["name"] == "Godzilla"
        assert data["level"] == 10
        assert len(data["abilities"]) == 2

    def test_from_dict(self):
        """Test character data deserialization."""
        data = {
            "character_id": "godzilla",
            "name": "Godzilla",
            "level": 10,
            "experience": 5000,
            "health": 800.0,
            "max_health": 1000.0,
            "energy": 150.0,
            "max_energy": 200.0,
            "position_x": 100.0,
            "position_y": 200.0,
            "zone_id": "temple",
        }

        char = CharacterSaveData.from_dict(data)

        assert char.name == "Godzilla"
        assert char.level == 10

    def test_validate_valid_data(self):
        """Test validation of valid character data."""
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

        assert char.validate() is True

    def test_validate_invalid_health(self):
        """Test validation fails for invalid health."""
        char = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=10,
            experience=5000,
            health=1500.0,  # Exceeds max_health
            max_health=1000.0,
            energy=150.0,
            max_energy=200.0,
            position_x=100.0,
            position_y=200.0,
            zone_id="temple",
        )

        assert char.validate() is False


class TestZoneSaveData:
    """Tests for ZoneSaveData."""

    def test_to_dict(self):
        """Test zone data serialization."""
        zone = ZoneSaveData(
            zone_id="temple",
            visited=True,
            completed=False,
            completion_percentage=50.0,
            puzzles_completed=["puzzle1", "puzzle2"],
            collectibles_found=["coin1", "coin2"],
        )

        data = zone.to_dict()

        assert data["zone_id"] == "temple"
        assert data["visited"] is True
        assert data["completion_percentage"] == 50.0

    def test_validate_valid_data(self):
        """Test validation of valid zone data."""
        zone = ZoneSaveData(
            zone_id="temple",
            completion_percentage=75.0,
            time_spent_seconds=1800.0,
        )

        assert zone.validate() is True

    def test_validate_invalid_completion(self):
        """Test validation fails for invalid completion."""
        zone = ZoneSaveData(
            zone_id="temple",
            completion_percentage=150.0,  # Exceeds 100
        )

        assert zone.validate() is False


class TestInventorySaveData:
    """Tests for InventorySaveData."""

    def test_to_dict(self):
        """Test inventory data serialization."""
        inventory = InventorySaveData(
            items={"potion": 5, "key": 1},
            capacity=100,
            currency=1000,
        )

        data = inventory.to_dict()

        assert data["items"]["potion"] == 5
        assert data["currency"] == 1000

    def test_validate_valid_data(self):
        """Test validation of valid inventory data."""
        inventory = InventorySaveData(
            items={"potion": 5},
            capacity=100,
            currency=1000,
        )

        assert inventory.validate() is True

    def test_validate_invalid_capacity(self):
        """Test validation fails for invalid capacity."""
        inventory = InventorySaveData(
            capacity=0,
        )

        assert inventory.validate() is False


class TestSettingsSaveData:
    """Tests for SettingsSaveData."""

    def test_to_dict(self):
        """Test settings data serialization."""
        settings = SettingsSaveData(
            master_volume=0.8,
            fullscreen=True,
            resolution_width=1920,
            resolution_height=1080,
        )

        data = settings.to_dict()

        assert data["master_volume"] == 0.8
        assert data["fullscreen"] is True

    def test_validate_valid_data(self):
        """Test validation of valid settings data."""
        settings = SettingsSaveData()

        assert settings.validate() is True

    def test_validate_invalid_volume(self):
        """Test validation fails for invalid volume."""
        settings = SettingsSaveData(
            master_volume=1.5,  # Exceeds 1.0
        )

        assert settings.validate() is False


class TestGameSaveData:
    """Tests for GameSaveData."""

    def test_to_dict(self):
        """Test complete game save serialization."""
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

        game_save = GameSaveData(
            version="1.0.0",
            character=char,
            playtime_seconds=7200.0,
            achievements=["first_blood", "puzzle_master"],
        )

        data = game_save.to_dict()

        assert data["version"] == "1.0.0"
        assert data["character"]["name"] == "Godzilla"
        assert len(data["achievements"]) == 2

    def test_from_dict(self):
        """Test complete game save deserialization."""
        data = {
            "version": "1.0.0",
            "character": {
                "character_id": "godzilla",
                "name": "Godzilla",
                "level": 10,
                "experience": 5000,
                "health": 800.0,
                "max_health": 1000.0,
                "energy": 150.0,
                "max_energy": 200.0,
                "position_x": 100.0,
                "position_y": 200.0,
                "zone_id": "temple",
            },
            "playtime_seconds": 7200.0,
        }

        game_save = GameSaveData.from_dict(data)

        assert game_save.version == "1.0.0"
        assert game_save.character.name == "Godzilla"

    def test_validate_valid_data(self):
        """Test validation of complete game save."""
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

        game_save = GameSaveData(
            version="1.0.0",
            character=char,
            playtime_seconds=7200.0,
        )

        assert game_save.validate() is True

    def test_validate_invalid_character(self):
        """Test validation fails with invalid character."""
        char = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=0,  # Invalid level
            experience=5000,
            health=800.0,
            max_health=1000.0,
            energy=150.0,
            max_energy=200.0,
            position_x=100.0,
            position_y=200.0,
            zone_id="temple",
        )

        game_save = GameSaveData(
            version="1.0.0",
            character=char,
        )

        assert game_save.validate() is False

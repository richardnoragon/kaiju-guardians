"""
Integration tests for save/load system end-to-end workflows.
"""

import asyncio
import shutil
import tempfile
from pathlib import Path

import pytest

from kaiju_guardians.save_system import (
    CharacterSaveData,
    GameSaveData,
    InventorySaveData,
    SaveConfig,
    SaveFormat,
    SaveManager,
    ZoneSaveData,
)


class TestSaveLoadWorkflows:
    """Integration tests for complete save/load workflows."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)

    @pytest.fixture
    def manager(self, temp_dir):
        """Create save manager."""
        config = SaveConfig(
            save_directory=temp_dir / "saves",
            auto_save_directory=temp_dir / "auto",
            backup_directory=temp_dir / "backups",
        )
        return SaveManager(config)

    @pytest.fixture
    def game_state(self):
        """Create complete game state."""
        character = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=25,
            experience=125000,
            health=2500.0,
            max_health=5000.0,
            energy=400.0,
            max_energy=500.0,
            position_x=1600.0,
            position_y=1200.0,
            zone_id="temple_of_titans",
            abilities=["atomic_breath", "tail_swipe", "roar"],
        )

        zones = {
            "temple_of_titans": ZoneSaveData(
                zone_id="temple_of_titans",
                visited=True,
                completed=False,
                completion_percentage=50.0,
                puzzles_completed=["tutorial", "chamber_1"],
            ),
            "crystal_caverns": ZoneSaveData(
                zone_id="crystal_caverns",
                visited=False,
            ),
        }

        inventory = InventorySaveData(
            items={"health_potion": 5, "energy_potion": 3, "key": 1},
            currency=1000,
        )

        return GameSaveData(
            version="1.0.0",
            character=character,
            zones=zones,
            inventory=inventory,
            playtime_seconds=7200.0,
            achievements=["first_blood", "explorer"],
        )

    @pytest.mark.asyncio
    async def test_complete_save_load_cycle(self, manager, game_state):
        """Test complete save and load cycle."""
        # Save
        save_result = await manager.save_game(
            slot_id=1,
            data=game_state,
            description="Integration test save",
        )

        assert save_result.success is True
        assert save_result.file_path.exists()

        # Load
        load_result = await manager.load_game(slot_id=1)

        assert load_result.success is True
        assert load_result.data is not None

        # Verify data integrity
        loaded = load_result.data
        assert loaded.character.name == game_state.character.name
        assert loaded.character.level == game_state.character.level
        assert len(loaded.zones) == len(game_state.zones)
        assert loaded.inventory.currency == game_state.inventory.currency

    @pytest.mark.asyncio
    async def test_progress_tracking(self, manager, game_state):
        """Test progress tracking throughout save operation."""
        progress_updates = []

        def track_progress(progress: float, message: str):
            progress_updates.append((progress, message))

        result = await manager.save_game(
            slot_id=1,
            data=game_state,
            progress_callback=track_progress,
        )

        assert result.success is True
        assert len(progress_updates) > 0

        # Check progress sequence
        assert progress_updates[0][0] > 0.0  # Started
        assert progress_updates[-1][0] == 1.0  # Completed

        # Check progress is monotonic
        for i in range(1, len(progress_updates)):
            assert progress_updates[i][0] >= progress_updates[i - 1][0]

    @pytest.mark.asyncio
    async def test_multiple_slots_workflow(self, manager, game_state):
        """Test saving to multiple slots and loading."""
        # Save to multiple slots with different data
        slots = [1, 2, 3]

        for slot_id in slots:
            # Modify character level for each slot
            game_state.character.level = 10 + slot_id * 10

            result = await manager.save_game(
                slot_id,
                game_state,
                description=f"Slot {slot_id}",
            )
            assert result.success is True

        # Verify all slots
        saves = manager.list_saves()
        assert len(saves) == 3

        # Load each and verify
        for slot_id in slots:
            result = await manager.load_game(slot_id)
            assert result.success is True
            expected_level = 10 + slot_id * 10
            assert result.data.character.level == expected_level

    @pytest.mark.asyncio
    async def test_auto_save_workflow(self, manager, game_state):
        """Test auto-save workflow."""
        # First auto-save
        result1 = await manager.auto_save(game_state)
        assert result1.success is True

        # Modify state
        game_state.character.level += 1

        # Second auto-save
        result2 = await manager.auto_save(game_state)
        assert result2.success is True

        # Verify auto-save files exist
        auto_saves = list(manager.config.auto_save_directory.glob("auto_save_*"))
        assert len(auto_saves) >= 1

    @pytest.mark.asyncio
    async def test_checkpoint_workflow(self, manager, game_state):
        """Test checkpoint save workflow."""
        checkpoints = ["temple_entrance", "puzzle_1_complete", "boss_defeated"]

        for checkpoint in checkpoints:
            game_state.character.level += 1

            result = await manager.auto_save(game_state, checkpoint)
            assert result.success is True
            assert checkpoint in str(result.file_path)

    @pytest.mark.asyncio
    async def test_overwrite_with_backup(self, manager, game_state):
        """Test overwriting save creates backup."""
        # First save
        game_state.character.level = 10
        result1 = await manager.save_game(1, game_state)
        assert result1.success is True

        # Second save (overwrite)
        game_state.character.level = 20
        result2 = await manager.save_game(1, game_state)
        assert result2.success is True

        # Verify backup created
        backups = list(manager.config.backup_directory.glob("backup_1_*"))
        assert len(backups) > 0

        # Verify current save has new data
        load_result = await manager.load_game(1)
        assert load_result.data.character.level == 20

    @pytest.mark.asyncio
    async def test_delete_and_recreate(self, manager, game_state):
        """Test deleting and recreating a save."""
        # Create save
        result = await manager.save_game(1, game_state)
        assert result.success is True

        # Verify exists
        metadata = manager.get_slot_metadata(1)
        assert metadata is not None

        # Delete
        deleted = await manager.delete_save(1)
        assert deleted is True

        # Verify deleted
        metadata = manager.get_slot_metadata(1)
        assert metadata is None

        # Recreate
        result = await manager.save_game(1, game_state)
        assert result.success is True

    @pytest.mark.asyncio
    async def test_format_interoperability(self, temp_dir, game_state):
        """Test saving and loading across different formats."""
        formats = [SaveFormat.JSON, SaveFormat.BINARY, SaveFormat.COMPRESSED]

        for format_type in formats:
            config = SaveConfig(
                save_directory=temp_dir / format_type.value,
                default_format=format_type,
            )
            manager = SaveManager(config)

            # Save
            save_result = await manager.save_game(1, game_state)
            assert save_result.success is True

            # Load
            load_result = await manager.load_game(1)
            assert load_result.success is True

            # Verify data integrity
            assert load_result.data.character.name == game_state.character.name

    @pytest.mark.asyncio
    async def test_concurrent_operations(self, manager, game_state):
        """Test concurrent save operations."""
        # Save to different slots concurrently
        tasks = []
        for slot_id in range(1, 4):
            game_state.character.level = slot_id * 10
            task = manager.save_game(slot_id, game_state)
            tasks.append(task)

        results = await asyncio.gather(*tasks)

        # All should succeed
        assert all(r.success for r in results)

        # Verify all saves exist
        saves = manager.list_saves()
        assert len(saves) == 3

    @pytest.mark.asyncio
    async def test_game_progression_scenario(self, manager, game_state):
        """Test realistic game progression scenario."""
        # Initial save
        game_state.character.level = 1
        result = await manager.save_game(
            1,
            game_state,
            "New game",
        )
        assert result.success is True

        # Progress through game
        for level in range(2, 11):
            # Update game state
            game_state.character.level = level
            game_state.character.experience = level * 1000
            game_state.playtime_seconds += 600  # 10 minutes

            # Complete zones
            if level >= 5:
                game_state.zones["temple_of_titans"].completed = True
                game_state.zones["temple_of_titans"].completion_percentage = 100.0

            # Auto-save periodically
            if level % 3 == 0:
                await manager.auto_save(game_state)

            # Manual save at milestones
            if level == 10:
                result = await manager.save_game(
                    1,
                    game_state,
                    "Temple complete",
                )
                assert result.success is True

        # Load final state
        result = await manager.load_game(1)
        assert result.success is True
        assert result.data.character.level == 10
        assert result.data.zones["temple_of_titans"].completed is True

    @pytest.mark.asyncio
    async def test_error_recovery_scenario(self, manager, game_state):
        """Test error recovery scenario."""
        # Save successfully
        result = await manager.save_game(1, game_state)
        assert result.success is True

        # Simulate error (invalid slot)
        result = await manager.save_game(999, game_state)
        assert result.success is False
        assert "Invalid slot" in result.error

        # Fallback to auto-save
        fallback = await manager.auto_save(game_state)
        assert fallback.success is True

        # Original save should still be intact
        load_result = await manager.load_game(1)
        assert load_result.success is True

    @pytest.mark.asyncio
    async def test_metadata_consistency(self, manager, game_state):
        """Test metadata consistency across operations."""
        # Save
        result = await manager.save_game(
            1,
            game_state,
            "Test save",
        )
        assert result.success is True

        # Get metadata
        metadata = manager.get_slot_metadata(1)
        assert metadata is not None
        assert metadata.slot_id == 1
        assert metadata.character_name == game_state.character.name
        assert metadata.character_level == game_state.character.level

        # List saves
        saves = manager.list_saves()
        assert len(saves) == 1
        assert saves[0].slot_id == 1

        # Available slots
        available = manager.get_available_slots()
        assert 1 not in available

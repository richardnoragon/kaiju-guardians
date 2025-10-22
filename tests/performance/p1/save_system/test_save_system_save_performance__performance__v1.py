"""
Performance benchmarks for save/load system.
"""

import asyncio
import shutil
import tempfile
import time
from pathlib import Path

import pytest

from kaiju_guardians.save_system import (
    CharacterSaveData,
    CompressionLevel,
    GameSaveData,
    SaveConfig,
    SaveFormat,
    SaveManager,
    ZoneSaveData,
)


class TestSaveLoadPerformance:
    """Performance tests for save/load operations."""

    @pytest.fixture
    def temp_dir(self):
        """Create temporary directory for tests."""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)

    @pytest.fixture
    def small_save_data(self):
        """Create small save data (~1KB)."""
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

    @pytest.fixture
    def medium_save_data(self):
        """Create medium save data (~10KB)."""
        char = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=50,
            experience=250000,
            health=5000.0,
            max_health=10000.0,
            energy=800.0,
            max_energy=1000.0,
            position_x=100.0,
            position_y=200.0,
            zone_id="temple",
            abilities=[f"ability_{i}" for i in range(20)],
            equipment={f"slot_{i}": f"item_{i}" for i in range(10)},
        )

        # Add multiple zones
        zones = {}
        for i in range(10):
            zones[f"zone_{i}"] = ZoneSaveData(
                zone_id=f"zone_{i}",
                visited=True,
                completed=i % 2 == 0,
                completion_percentage=float(i * 10),
                puzzles_completed=[f"puzzle_{j}" for j in range(5)],
                collectibles_found=[f"collectible_{j}" for j in range(10)],
            )

        return GameSaveData(
            version="1.0.0",
            character=char,
            zones=zones,
            achievements=[f"achievement_{i}" for i in range(50)],
        )

    @pytest.fixture
    def large_save_data(self):
        """Create large save data (~100KB)."""
        char = CharacterSaveData(
            character_id="godzilla",
            name="Godzilla",
            level=100,
            experience=10000000,
            health=50000.0,
            max_health=100000.0,
            energy=8000.0,
            max_energy=10000.0,
            position_x=100.0,
            position_y=200.0,
            zone_id="temple",
            abilities=[f"ability_{i}" for i in range(100)],
            equipment={f"slot_{i}": f"item_{i}" for i in range(50)},
        )

        # Add many zones
        zones = {}
        for i in range(50):
            zones[f"zone_{i}"] = ZoneSaveData(
                zone_id=f"zone_{i}",
                visited=True,
                completed=i % 2 == 0,
                completion_percentage=float(i * 2),
                puzzles_completed=[f"puzzle_{j}" for j in range(20)],
                collectibles_found=[f"collectible_{j}" for j in range(50)],
                npcs_met=[f"npc_{j}" for j in range(30)],
            )

        return GameSaveData(
            version="1.0.0",
            character=char,
            zones=zones,
            achievements=[f"achievement_{i}" for i in range(500)],
            flags={f"flag_{i}": i % 2 == 0 for i in range(200)},
        )

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_json_small(self, temp_dir, small_save_data, benchmark):
        """Benchmark saving small data in JSON format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.JSON,
        )
        manager = SaveManager(config)

        async def save_operation():
            return await manager.save_game(1, small_save_data)

        result = await save_operation()
        print(f"\nJSON Save (Small): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 50  # Target: < 50ms

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_binary_small(self, temp_dir, small_save_data):
        """Benchmark saving small data in binary format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.BINARY,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, small_save_data)
        print(f"\nBinary Save (Small): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 50

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_compressed_small(self, temp_dir, small_save_data):
        """Benchmark saving small data in compressed format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.COMPRESSED,
            compression_level=CompressionLevel.BALANCED,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, small_save_data)
        print(f"\nCompressed Save (Small): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 100

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_json_medium(self, temp_dir, medium_save_data):
        """Benchmark saving medium data in JSON format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.JSON,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, medium_save_data)
        print(f"\nJSON Save (Medium): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 200

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_binary_medium(self, temp_dir, medium_save_data):
        """Benchmark saving medium data in binary format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.BINARY,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, medium_save_data)
        print(f"\nBinary Save (Medium): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 150

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_compressed_medium(self, temp_dir, medium_save_data):
        """Benchmark saving medium data in compressed format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.COMPRESSED,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, medium_save_data)
        print(f"\nCompressed Save (Medium): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 250

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_json_large(self, temp_dir, large_save_data):
        """Benchmark saving large data in JSON format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.JSON,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, large_save_data)
        print(f"\nJSON Save (Large): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 500

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_binary_large(self, temp_dir, large_save_data):
        """Benchmark saving large data in binary format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.BINARY,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, large_save_data)
        print(f"\nBinary Save (Large): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 300

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_save_compressed_large(self, temp_dir, large_save_data):
        """Benchmark saving large data in compressed format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.COMPRESSED,
        )
        manager = SaveManager(config)

        result = await manager.save_game(1, large_save_data)
        print(f"\nCompressed Save (Large): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 500

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_load_json_medium(self, temp_dir, medium_save_data):
        """Benchmark loading medium data in JSON format."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.JSON,
        )
        manager = SaveManager(config)

        # First save
        await manager.save_game(1, medium_save_data)

        # Then load and measure
        result = await manager.load_game(1)
        print(f"\nJSON Load (Medium): {result.duration_ms:.2f}ms")
        assert result.success is True
        assert result.duration_ms < 200

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_compression_ratio(self, temp_dir, large_save_data):
        """Compare file sizes across formats."""
        formats_to_test = [
            (SaveFormat.JSON, "JSON"),
            (SaveFormat.BINARY, "Binary"),
            (SaveFormat.COMPRESSED, "Compressed"),
        ]

        print("\n\nCompression Comparison (Large Save):")
        print("-" * 50)

        for format_type, name in formats_to_test:
            config = SaveConfig(
                save_directory=temp_dir / format_type.value,
                default_format=format_type,
            )
            manager = SaveManager(config)

            result = await manager.save_game(1, large_save_data)
            file_size = result.file_path.stat().st_size

            print(
                f"{name:12} | Size: {file_size:8} bytes | "
                f"Time: {result.duration_ms:6.2f}ms"
            )

    @pytest.mark.asyncio
    @pytest.mark.benchmark
    async def test_multiple_sequential_saves(self, temp_dir, small_save_data):
        """Benchmark multiple sequential save operations."""
        config = SaveConfig(
            save_directory=temp_dir,
            default_format=SaveFormat.COMPRESSED,
        )
        manager = SaveManager(config)

        start_time = time.time()
        num_saves = 10

        for i in range(num_saves):
            small_save_data.character.level = i + 1
            result = await manager.save_game(1, small_save_data)
            assert result.success is True

        total_time = (time.time() - start_time) * 1000
        avg_time = total_time / num_saves

        print(
            f"\nSequential Saves (n={num_saves}): "
            f"Total={total_time:.2f}ms, Avg={avg_time:.2f}ms"
        )
        assert avg_time < 100

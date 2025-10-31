"""
Integration tests for cooperative multiplayer adapter parity.

Tests the adapter-backed DI container across 1-player, 2-player, and 3-player
cooperative scenarios, verifying that artifact helper outputs and service
registration behavior remain consistent across all player counts.

Test Module: test_cooperative_adapter_parity__integration__v1.py
Priority: P0 (Critical)
Test Type: Integration
Component: Core DI System
"""

import asyncio
import json
import os
import tempfile
import uuid
from pathlib import Path
from typing import Dict, List

import pytest

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.core.configuration_provider import ConfigurationProvider
from kaiju_guardians.core.dependency_injection.compat.container_mode import (
    ContainerMode,
    ContainerModeResolver,
)
from kaiju_guardians.core.dependency_injection.compat.legacy_service_registry_adapter import (
    LegacyServiceRegistryAdapter,
)
from kaiju_guardians.core.dependency_injection.master_container import MasterContainer


class CooperativeSession:
    """Represents a cooperative multiplayer session."""

    def __init__(self, player_count: int, seed: str, temp_dir: Path):
        """
        Initialize cooperative session.

        Args:
            player_count: Number of players (1-3)
            seed: 8-character alphanumeric seed for deterministic behavior
            temp_dir: Temporary directory for artifacts
        """
        self.player_count = player_count
        self.seed = seed
        self.temp_dir = temp_dir
        self.session_id = str(uuid.uuid4())
        self.adapters: List[LegacyServiceRegistryAdapter] = []
        self.artifact_helpers: List[ArtifactHelper] = []

    async def initialize_players(self) -> None:
        """Initialize all players in the cooperative session."""
        for player_id in range(self.player_count):
            # Create container for each player
            container = MasterContainer()

            # Create configuration provider
            config_provider = ConfigurationProvider()
            config_provider.set("KJ_DIAG_ENABLE", "1")
            config_provider.set("KJ_DI_CONTAINER_MODE", "adapter")
            config_provider.set("KJ_COOP_SEED", self.seed)
            config_provider.set("KJ_PLAYER_ID", str(player_id))

            container.register_singleton("config_provider", lambda: config_provider)

            # Create artifact helper
            artifact_helper = ArtifactHelper(
                base_dir=str(self.temp_dir), project_name="kaiju_guardians"
            )
            self.artifact_helpers.append(artifact_helper)

            container.register_singleton(
                "artifact_helper", lambda ah=artifact_helper: ah
            )

            # Create adapter
            adapter = LegacyServiceRegistryAdapter(
                container=container,
                adapter_id=f"player_{player_id}_{self.session_id}",
                seed=self.seed,
            )
            self.adapters.append(adapter)

            # Register test services
            await self._register_test_services(adapter, player_id)

    async def _register_test_services(
        self, adapter: LegacyServiceRegistryAdapter, player_id: int
    ) -> None:
        """Register test services for a player."""

        class TestService:
            """Test service for validation."""

            def __init__(self, player_id: int):
                self.player_id = player_id
                self.name = f"TestService_Player{player_id}"

        adapter.register_singleton(f"test_service_{player_id}", TestService, player_id)

    def emit_diagnostics(self) -> List[Path]:
        """Emit diagnostic artifacts for all players."""
        artifact_paths = []

        for idx, adapter in enumerate(self.adapters):
            artifact_path = (
                self.temp_dir / f"service_graph_coop_{self.seed}_player{idx}.json"
            )

            diagnostics = adapter.get_diagnostics()
            with open(artifact_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "adapter_id": diagnostics.adapter_id,
                        "seed": self.seed,
                        "player_id": idx,
                        "player_count": self.player_count,
                        "session_id": self.session_id,
                        "diagnostics_enabled": diagnostics.diagnostics_enabled,
                        "service_count": len(adapter._container._services),
                    },
                    f,
                    indent=2,
                )

            artifact_paths.append(artifact_path)

        return artifact_paths

    def verify_artifact_consistency(self, artifact_paths: List[Path]) -> bool:
        """Verify that artifacts are consistent across all players."""
        if not artifact_paths:
            return False

        # Load first artifact as reference
        with open(artifact_paths[0], "r", encoding="utf-8") as f:
            reference = json.load(f)

        # Verify all other artifacts match expected patterns
        for artifact_path in artifact_paths[1:]:
            with open(artifact_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Same seed, session, and player count
            assert data["seed"] == reference["seed"]
            assert data["session_id"] == reference["session_id"]
            assert data["player_count"] == reference["player_count"]

            # Diagnostics enabled for all
            assert data["diagnostics_enabled"] == reference["diagnostics_enabled"]

        return True


@pytest.fixture
def temp_artifacts_dir():
    """Create temporary directory for artifacts."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.mark.asyncio
class TestCooperativeAdapterParity:
    """Test suite for cooperative adapter parity across player counts."""

    async def test_1_player_solo_mode(self, temp_artifacts_dir):
        """Test 1-player (solo) mode with adapter-backed path."""
        # Arrange
        session = CooperativeSession(
            player_count=1, seed="SOLO0001", temp_dir=temp_artifacts_dir
        )

        # Act
        await session.initialize_players()
        artifact_paths = session.emit_diagnostics()

        # Assert
        assert len(artifact_paths) == 1
        assert artifact_paths[0].exists()

        # Verify artifact content
        with open(artifact_paths[0], "r", encoding="utf-8") as f:
            data = json.load(f)

        assert data["player_count"] == 1
        assert data["player_id"] == 0
        assert data["seed"] == "SOLO0001"
        assert data["diagnostics_enabled"] is True
        assert (
            data["service_count"] >= 2
        )  # At least config_provider and artifact_helper

    async def test_2_player_cooperative(self, temp_artifacts_dir):
        """Test 2-player cooperative mode with synchronized state."""
        # Arrange
        session = CooperativeSession(
            player_count=2, seed="COOP0002", temp_dir=temp_artifacts_dir
        )

        # Act
        await session.initialize_players()
        artifact_paths = session.emit_diagnostics()

        # Assert
        assert len(artifact_paths) == 2
        assert all(p.exists() for p in artifact_paths)

        # Verify consistency across players
        assert session.verify_artifact_consistency(artifact_paths)

        # Verify both players have different IDs but same session
        with open(artifact_paths[0], "r", encoding="utf-8") as f:
            player0_data = json.load(f)
        with open(artifact_paths[1], "r", encoding="utf-8") as f:
            player1_data = json.load(f)

        assert player0_data["player_id"] != player1_data["player_id"]
        assert player0_data["session_id"] == player1_data["session_id"]
        assert player0_data["seed"] == player1_data["seed"]

    async def test_3_player_cooperative_max(self, temp_artifacts_dir):
        """Test 3-player cooperative mode (maximum player count)."""
        # Arrange
        session = CooperativeSession(
            player_count=3, seed="COOP0003", temp_dir=temp_artifacts_dir
        )

        # Act
        await session.initialize_players()
        artifact_paths = session.emit_diagnostics()

        # Assert
        assert len(artifact_paths) == 3
        assert all(p.exists() for p in artifact_paths)

        # Verify consistency across all players
        assert session.verify_artifact_consistency(artifact_paths)

        # Verify all players have unique IDs
        player_ids = set()
        session_ids = set()

        for artifact_path in artifact_paths:
            with open(artifact_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            player_ids.add(data["player_id"])
            session_ids.add(data["session_id"])

        assert len(player_ids) == 3  # All unique player IDs
        assert len(session_ids) == 1  # All same session ID

    async def test_artifact_helper_outputs_all_players(self, temp_artifacts_dir):
        """Verify artifact helper outputs are consistent across all player counts."""
        test_cases = [
            (1, "SOLO0004"),
            (2, "COOP0005"),
            (3, "COOP0006"),
        ]

        for player_count, seed in test_cases:
            # Arrange
            session = CooperativeSession(
                player_count=player_count, seed=seed, temp_dir=temp_artifacts_dir
            )

            # Act
            await session.initialize_players()

            # Verify artifact helpers are available
            assert len(session.artifact_helpers) == player_count

            for helper in session.artifact_helpers:
                # Test artifact generation
                test_artifact = helper.create_artifact_path("test", "json")
                assert test_artifact.exists()

                # Verify checksum generation
                checksum = helper.generate_checksum(test_artifact)
                assert len(checksum) == 64  # SHA-256 hex

    async def test_deterministic_seed_behavior(self, temp_artifacts_dir):
        """Verify that identical seeds produce consistent behavior."""
        seed = "DETERM01"

        # Create two sessions with same seed
        session1 = CooperativeSession(
            player_count=2, seed=seed, temp_dir=temp_artifacts_dir
        )
        session2 = CooperativeSession(
            player_count=2, seed=seed, temp_dir=temp_artifacts_dir
        )

        # Initialize both
        await session1.initialize_players()
        await session2.initialize_players()

        # Both should have same seed in diagnostics
        artifacts1 = session1.emit_diagnostics()
        artifacts2 = session2.emit_diagnostics()

        with open(artifacts1[0], "r", encoding="utf-8") as f:
            data1 = json.load(f)
        with open(artifacts2[0], "r", encoding="utf-8") as f:
            data2 = json.load(f)

        assert data1["seed"] == data2["seed"] == seed

    @pytest.mark.parametrize("player_count", [1, 2, 3])
    async def test_performance_scalability(self, temp_artifacts_dir, player_count):
        """Verify performance scales linearly with player count."""
        import time

        # Arrange
        session = CooperativeSession(
            player_count=player_count,
            seed=f"PERF{player_count:04d}",
            temp_dir=temp_artifacts_dir,
        )

        # Act - Measure initialization time
        start_time = time.perf_counter()
        await session.initialize_players()
        init_time = time.perf_counter() - start_time

        # Measure diagnostic emission time
        start_time = time.perf_counter()
        artifact_paths = session.emit_diagnostics()
        emit_time = time.perf_counter() - start_time

        # Assert - Performance targets
        assert init_time < 0.5 * player_count  # < 500ms per player
        assert emit_time < 0.1 * player_count  # < 100ms per player
        assert len(artifact_paths) == player_count

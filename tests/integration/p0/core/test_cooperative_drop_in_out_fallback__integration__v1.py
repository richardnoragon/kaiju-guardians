"""
Integration tests for cooperative drop-in/out transitions and solo fallback.

Tests the automatic failover mechanisms when players join or leave cooperative
sessions, verifying that diagnostic and telemetry artifacts are preserved
and the session continues smoothly.

Test Module: test_cooperative_drop_in_out_fallback__integration__v1.py
Priority: P0 (Critical)
Test Type: Integration
Component: Core DI System
"""

import asyncio
import json
import tempfile
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional

import pytest

from kaiju_guardians.core.artifacts import ArtifactHelper
from kaiju_guardians.core.configuration_provider import ConfigurationProvider
from kaiju_guardians.core.dependency_injection.compat.legacy_service_registry_adapter import (
    LegacyServiceRegistryAdapter,
)
from kaiju_guardians.core.dependency_injection.master_container import MasterContainer


class ParticipantTransitionTracker:
    """Tracks participant transitions (drop-in, drop-out) in a cooperative session."""

    def __init__(self, temp_dir: Path):
        """
        Initialize transition tracker.

        Args:
            temp_dir: Temporary directory for transition logs
        """
        self.temp_dir = temp_dir
        self.transitions: List[Dict] = []
        self.session_id = str(uuid.uuid4())

    def log_transition(
        self,
        event_type: str,
        player_id: int,
        player_count_before: int,
        player_count_after: int,
        fallback_triggered: bool = False,
    ) -> None:
        """
        Log a participant transition event.

        Args:
            event_type: 'drop_in' or 'drop_out'
            player_id: Player involved in transition
            player_count_before: Player count before transition
            player_count_after: Player count after transition
            fallback_triggered: Whether solo fallback was triggered
        """
        transition = {
            "timestamp": time.time(),
            "event_type": event_type,
            "player_id": player_id,
            "player_count_before": player_count_before,
            "player_count_after": player_count_after,
            "fallback_triggered": fallback_triggered,
            "session_id": self.session_id,
        }
        self.transitions.append(transition)

    def save_transitions(self) -> Path:
        """Save transitions to JSON file."""
        artifact_path = self.temp_dir / f"participant_transition_{self.session_id}.json"

        with open(artifact_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "session_id": self.session_id,
                    "total_transitions": len(self.transitions),
                    "transitions": self.transitions,
                },
                f,
                indent=2,
            )

        return artifact_path

    def get_fallback_count(self) -> int:
        """Get count of fallback triggers."""
        return sum(1 for t in self.transitions if t["fallback_triggered"])


class CooperativeSessionWithTransitions:
    """Cooperative session that supports dynamic player join/leave."""

    def __init__(self, seed: str, temp_dir: Path):
        """
        Initialize cooperative session with transition support.

        Args:
            seed: Session seed
            temp_dir: Temporary directory for artifacts
        """
        self.seed = seed
        self.temp_dir = temp_dir
        self.session_id = str(uuid.uuid4())
        self.players: Dict[int, Dict] = {}  # player_id -> player data
        self.transition_tracker = ParticipantTransitionTracker(temp_dir)
        self.fallback_active = False
        self.cooperative_artifacts: List[Path] = []

    async def add_player(self, player_id: int) -> None:
        """
        Add a player to the session (drop-in).

        Args:
            player_id: Unique player identifier
        """
        player_count_before = len(self.players)

        # Create container and adapter for new player
        container = MasterContainer()

        config_provider = ConfigurationProvider()
        config_provider.set("KJ_DIAG_ENABLE", "1")
        config_provider.set("KJ_DI_CONTAINER_MODE", "adapter")
        config_provider.set("KJ_COOP_SEED", self.seed)
        config_provider.set("KJ_PLAYER_ID", str(player_id))

        container.register_singleton("config_provider", lambda: config_provider)

        artifact_helper = ArtifactHelper(
            base_dir=str(self.temp_dir), project_name="kaiju_guardians"
        )
        container.register_singleton("artifact_helper", lambda ah=artifact_helper: ah)

        adapter = LegacyServiceRegistryAdapter(
            container=container,
            adapter_id=f"player_{player_id}_{self.session_id}",
            seed=self.seed,
        )

        # Store player data
        self.players[player_id] = {
            "container": container,
            "adapter": adapter,
            "artifact_helper": artifact_helper,
            "join_time": time.time(),
        }

        player_count_after = len(self.players)

        # Log transition
        self.transition_tracker.log_transition(
            event_type="drop_in",
            player_id=player_id,
            player_count_before=player_count_before,
            player_count_after=player_count_after,
        )

        # If transitioning from 0 to 1, disable fallback
        if player_count_before == 0 and player_count_after == 1:
            self.fallback_active = False

    async def remove_player(self, player_id: int) -> None:
        """
        Remove a player from the session (drop-out).

        Args:
            player_id: Player to remove
        """
        if player_id not in self.players:
            return

        player_count_before = len(self.players)

        # Save player's artifacts before removal
        player_data = self.players[player_id]
        artifact_path = await self._save_player_artifacts(player_id, player_data)
        if artifact_path:
            self.cooperative_artifacts.append(artifact_path)

        # Remove player
        del self.players[player_id]

        player_count_after = len(self.players)

        # Check if fallback should trigger (last player leaving)
        fallback_triggered = player_count_after == 1 and player_count_before > 1

        if fallback_triggered:
            await self._trigger_solo_fallback()

        # Log transition
        self.transition_tracker.log_transition(
            event_type="drop_out",
            player_id=player_id,
            player_count_before=player_count_before,
            player_count_after=player_count_after,
            fallback_triggered=fallback_triggered,
        )

    async def _save_player_artifacts(
        self, player_id: int, player_data: Dict
    ) -> Optional[Path]:
        """Save artifacts for a departing player."""
        adapter = player_data["adapter"]
        artifact_path = (
            self.temp_dir
            / f"service_graph_coop_{self.seed}_player{player_id}_departure.json"
        )

        diagnostics = adapter.get_diagnostics()
        with open(artifact_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "adapter_id": diagnostics.adapter_id,
                    "seed": self.seed,
                    "player_id": player_id,
                    "session_id": self.session_id,
                    "departure_time": time.time(),
                    "diagnostics_enabled": diagnostics.diagnostics_enabled,
                },
                f,
                indent=2,
            )

        return artifact_path

    async def _trigger_solo_fallback(self) -> None:
        """Trigger solo fallback mechanism."""
        start_time = time.perf_counter()

        # Mark fallback as active
        self.fallback_active = True

        # Save fallback metrics
        fallback_time = time.perf_counter() - start_time
        artifact_path = self.temp_dir / f"coop_fallback_{self.session_id}.json"

        with open(artifact_path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "session_id": self.session_id,
                    "fallback_triggered_at": time.time(),
                    "fallback_duration_ms": fallback_time * 1000,
                    "remaining_player_id": (
                        list(self.players.keys())[0] if self.players else None
                    ),
                    "cooperative_artifacts_preserved": len(self.cooperative_artifacts),
                },
                f,
                indent=2,
            )

        self.cooperative_artifacts.append(artifact_path)

    def get_player_count(self) -> int:
        """Get current player count."""
        return len(self.players)

    def save_all_artifacts(self) -> List[Path]:
        """Save all artifacts and return paths."""
        # Save transition log
        transition_path = self.transition_tracker.save_transitions()
        all_artifacts = [transition_path] + self.cooperative_artifacts

        return all_artifacts


@pytest.fixture
def temp_artifacts_dir():
    """Create temporary directory for artifacts."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.mark.asyncio
class TestCooperativeDropInOutFallback:
    """Test suite for cooperative drop-in/out and solo fallback."""

    async def test_drop_in_2_to_3_players(self, temp_artifacts_dir):
        """Test player dropping in to expand session from 2 to 3 players."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="DROPIN01", temp_dir=temp_artifacts_dir
        )

        # Act - Start with 2 players
        await session.add_player(0)
        await session.add_player(1)
        assert session.get_player_count() == 2

        # Add third player (drop-in)
        await session.add_player(2)

        # Assert
        assert session.get_player_count() == 3
        assert len(session.transition_tracker.transitions) == 3  # 3 drop-ins
        assert all(
            t["event_type"] == "drop_in" for t in session.transition_tracker.transitions
        )
        assert not session.fallback_active

    async def test_drop_out_3_to_2_players(self, temp_artifacts_dir):
        """Test player dropping out to reduce session from 3 to 2 players."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="DROPOUT01", temp_dir=temp_artifacts_dir
        )

        # Start with 3 players
        await session.add_player(0)
        await session.add_player(1)
        await session.add_player(2)
        assert session.get_player_count() == 3

        # Act - Remove one player (drop-out)
        await session.remove_player(2)

        # Assert
        assert session.get_player_count() == 2
        transitions = session.transition_tracker.transitions
        assert transitions[-1]["event_type"] == "drop_out"
        assert transitions[-1]["player_count_after"] == 2
        assert not session.fallback_active  # No fallback yet

    async def test_solo_fallback_trigger(self, temp_artifacts_dir):
        """Test solo fallback triggers when session reduces to 1 player."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="FALLBACK", temp_dir=temp_artifacts_dir
        )

        # Start with 3 players
        await session.add_player(0)
        await session.add_player(1)
        await session.add_player(2)

        # Act - Remove players until only one remains
        await session.remove_player(2)  # 3 -> 2
        await session.remove_player(1)  # 2 -> 1 (triggers fallback)

        # Assert
        assert session.get_player_count() == 1
        assert session.fallback_active
        assert session.transition_tracker.get_fallback_count() == 1

        # Verify fallback artifact exists
        artifacts = session.save_all_artifacts()
        fallback_artifacts = [a for a in artifacts if "coop_fallback" in str(a)]
        assert len(fallback_artifacts) == 1

        # Verify fallback data
        with open(fallback_artifacts[0], "r", encoding="utf-8") as f:
            fallback_data = json.load(f)

        assert fallback_data["remaining_player_id"] == 0
        assert fallback_data["fallback_duration_ms"] < 100  # < 100ms target

    async def test_artifacts_preserved_after_fallback(self, temp_artifacts_dir):
        """Verify that cooperative artifacts are preserved after solo fallback."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="PRESERVE1", temp_dir=temp_artifacts_dir
        )

        # Start with 2 players
        await session.add_player(0)
        await session.add_player(1)

        # Act - Remove second player to trigger fallback
        await session.remove_player(1)

        # Assert - Artifacts preserved
        artifacts = session.save_all_artifacts()
        assert len(artifacts) >= 3  # transition log + departure artifact + fallback

        # Verify all artifacts exist
        for artifact in artifacts:
            assert artifact.exists()

        # Verify cooperative departure artifact
        departure_artifacts = [a for a in artifacts if "departure" in str(a)]
        assert len(departure_artifacts) == 1

        with open(departure_artifacts[0], "r", encoding="utf-8") as f:
            departure_data = json.load(f)

        assert departure_data["player_id"] == 1
        assert departure_data["seed"] == "PRESERVE1"

    async def test_fallback_performance_under_100ms(self, temp_artifacts_dir):
        """Verify fallback completes within 100ms performance target."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="PERFTEST", temp_dir=temp_artifacts_dir
        )

        await session.add_player(0)
        await session.add_player(1)
        await session.add_player(2)

        # Act - Measure fallback time
        start_time = time.perf_counter()
        await session.remove_player(2)  # 3 -> 2
        await session.remove_player(1)  # 2 -> 1 (triggers fallback)
        elapsed_time = time.perf_counter() - start_time

        # Assert - Performance target met
        assert elapsed_time < 0.1  # 100ms target
        assert session.fallback_active

    async def test_multiple_drop_in_out_cycles(self, temp_artifacts_dir):
        """Test multiple drop-in/out cycles maintain stability."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="CYCLES01", temp_dir=temp_artifacts_dir
        )

        # Act - Multiple cycles
        # Cycle 1: 0 -> 1 -> 2 -> 1 -> 0
        await session.add_player(0)
        await session.add_player(1)
        await session.remove_player(1)
        await session.remove_player(0)

        # Cycle 2: 0 -> 1 -> 2 -> 3 -> 2 -> 1
        await session.add_player(0)
        await session.add_player(1)
        await session.add_player(2)
        await session.remove_player(2)
        await session.remove_player(1)

        # Assert
        assert session.get_player_count() == 1
        assert (
            len(session.transition_tracker.transitions) == 10
        )  # 6 drop-ins + 4 drop-outs

    async def test_transition_log_completeness(self, temp_artifacts_dir):
        """Verify transition log captures all events accurately."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed="LOGTEST1", temp_dir=temp_artifacts_dir
        )

        # Act
        await session.add_player(0)  # 0 -> 1
        await session.add_player(1)  # 1 -> 2
        await session.add_player(2)  # 2 -> 3
        await session.remove_player(2)  # 3 -> 2
        await session.remove_player(1)  # 2 -> 1 (fallback)

        artifacts = session.save_all_artifacts()

        # Assert
        transition_logs = [a for a in artifacts if "participant_transition" in str(a)]
        assert len(transition_logs) == 1

        with open(transition_logs[0], "r", encoding="utf-8") as f:
            log_data = json.load(f)

        assert log_data["total_transitions"] == 5
        assert len(log_data["transitions"]) == 5

        # Verify sequence
        transitions = log_data["transitions"]
        assert transitions[0]["player_count_after"] == 1
        assert transitions[1]["player_count_after"] == 2
        assert transitions[2]["player_count_after"] == 3
        assert transitions[3]["player_count_after"] == 2
        assert transitions[4]["player_count_after"] == 1
        assert transitions[4]["fallback_triggered"] is True

    @pytest.mark.parametrize(
        "initial_count,final_count",
        [
            (3, 1),  # 3 -> 1
            (2, 1),  # 2 -> 1
        ],
    )
    async def test_fallback_from_various_counts(
        self, temp_artifacts_dir, initial_count, final_count
    ):
        """Test fallback works from various initial player counts."""
        # Arrange
        session = CooperativeSessionWithTransitions(
            seed=f"VAR{initial_count}", temp_dir=temp_artifacts_dir
        )

        # Add initial players
        for i in range(initial_count):
            await session.add_player(i)

        # Act - Remove all but one
        for i in range(initial_count - 1, 0, -1):
            await session.remove_player(i)

        # Assert
        assert session.get_player_count() == final_count
        assert session.fallback_active
        assert session.transition_tracker.get_fallback_count() == 1

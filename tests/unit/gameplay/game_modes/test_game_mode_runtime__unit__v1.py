"""Unit tests for gameplay.game_modes.runtime tutorial integration."""

from __future__ import annotations

import asyncio
import sys
import types
from pathlib import Path
from typing import Any, Dict, Tuple

import pytest

try:
    from kaiju_guardians.gameplay.game_modes.runtime import GameModeRuntime
    from kaiju_guardians.gameplay.tutorial import TutorialOutcome
except ModuleNotFoundError:
    container_pkg = "kaiju_guardians.core.state.container"
    sys.modules.setdefault(container_pkg, types.ModuleType(container_pkg))
    module_name = f"{container_pkg}.game_state_container"
    stub = types.ModuleType(module_name)
    stub.GameStateContainer = object  # type: ignore[attr-defined]
    sys.modules[module_name] = stub
    from kaiju_guardians.gameplay.game_modes.runtime import GameModeRuntime
    from kaiju_guardians.gameplay.tutorial import TutorialOutcome

from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.exporter import TelemetryExporter
from kaiju_guardians.telemetry.ux.session_tracker import SessionTracker


class StubStateManager:
    def __init__(self) -> None:
        self.is_initialized = False
        self.transitions: list[Tuple[Any, Dict[str, object], bool]] = []

    async def initialize(self) -> bool:
        await asyncio.sleep(0)
        self.is_initialized = True
        return True

    async def transition_to(
        self,
        new_state: Any,
        context: Dict[str, object] | None = None,
        *,
        force: bool = False,
    ) -> bool:
        await asyncio.sleep(0)
        self.transitions.append((new_state, dict(context or {}), force))
        return True


@pytest.fixture()
def telemetry(tmp_path: Path) -> UXTelemetryCollector:
    tracker = SessionTracker()
    exporter = TelemetryExporter(tmp_path)
    return UXTelemetryCollector(tracker, exporter)


@pytest.fixture()
def settings_manager(tmp_path: Path) -> SettingsManager:
    return SettingsManager(settings_dir=tmp_path / "settings")


@pytest.fixture()
def runtime(
    telemetry: UXTelemetryCollector, settings_manager: SettingsManager
) -> GameModeRuntime:
    state_manager = StubStateManager()
    return GameModeRuntime(
        telemetry=telemetry,
        settings_manager=settings_manager,
        state_manager=state_manager,  # type: ignore[arg-type]
    )


def test_launch_tutorial_runs_sequence_and_updates_metric(
    runtime: GameModeRuntime,
    telemetry: UXTelemetryCollector,
) -> None:
    assert runtime.launch_tutorial() is True

    metric = telemetry.active_metric
    assert metric is not None
    outcome = runtime.get_tutorial_outcome()
    assert outcome is not None
    assert metric.tutorial_completion_time_ms == outcome.duration_ms

    events = runtime.get_tutorial_events()
    names = [entry["name"] for entry in events]
    assert "tutorial_completed" in names

    state_manager = runtime.state_manager
    assert isinstance(state_manager, StubStateManager)
    assert len(state_manager.transitions) == 2
    assert [transition[0].name for transition in state_manager.transitions] == [
        "LOADING",
        "IN_GAME",
    ]


def test_launch_tutorial_records_failure_runtime_events(
    runtime: GameModeRuntime,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_launch_mode(
        *,
        mode: str,
        context: Dict[str, object],
    ) -> bool:  # noqa: ANN001
        assert mode == "tutorial"
        assert "tutorials_enabled" in context
        assert "hints_enabled" in context
        return False

    monkeypatch.setattr(runtime, "_launch_mode", fake_launch_mode)

    assert runtime.launch_tutorial() is False

    outcome = runtime.get_tutorial_outcome()
    assert outcome is not None
    assert outcome.completed is False

    events = runtime.get_tutorial_events()
    names = [entry["name"] for entry in events]
    assert "tutorial_loader_failed" in names
    assert "tutorial_completed" not in names

    metric = runtime.telemetry.active_metric
    assert metric is None


def test_launch_tutorial_clamps_zero_duration_for_telemetry(
    runtime: GameModeRuntime,
    telemetry: UXTelemetryCollector,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class ZeroDurationSequence:
        def run(self, loader: Any) -> TutorialOutcome:
            assert loader() is True
            return TutorialOutcome(completed=True, duration_ms=0)

    monkeypatch.setattr(runtime, "_get_tutorial_sequence", lambda: ZeroDurationSequence())

    assert runtime.launch_tutorial() is True

    outcome = runtime.get_tutorial_outcome()
    assert outcome is not None
    assert outcome.duration_ms == 0

    metric = telemetry.active_metric
    assert metric is not None
    assert metric.tutorial_completion_time_ms == 1

"""Helpers to build a lightweight game mode runtime for tests."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

from kaiju_guardians.core.state import GameState
from kaiju_guardians.gameplay.game_modes.runtime import GameModeRuntime
from kaiju_guardians.save_system.settings_manager import SettingsManager
from kaiju_guardians.telemetry.ux.collector import UXTelemetryCollector
from kaiju_guardians.telemetry.ux.exporter import TelemetryExporter
from kaiju_guardians.telemetry.ux.session_tracker import SessionTracker


@dataclass
class StubStateManager:
    """Async-friendly state manager stub that records transitions."""

    is_initialized: bool = False
    transitions: List[Tuple[GameState, Dict[str, object]]] = field(default_factory=list)

    async def initialize(self) -> bool:
        await asyncio.sleep(0)
        self.is_initialized = True
        return True

    async def transition_to(
        self,
        target_state: GameState,
        payload: Dict[str, object],
        *,
        force: bool = False,
    ) -> bool:
        del force
        await asyncio.sleep(0)
        self.transitions.append((target_state, dict(payload)))
        return True


def build_runtime(
    settings_dir: Path,
    telemetry_dir: Path,
) -> Tuple[
    GameModeRuntime,
    UXTelemetryCollector,
    TelemetryExporter,
    StubStateManager,
]:
    """Construct a runtime with isolated settings and telemetry directories."""

    settings_dir.mkdir(parents=True, exist_ok=True)
    telemetry_dir.mkdir(parents=True, exist_ok=True)

    settings_manager = SettingsManager(settings_dir=settings_dir)
    settings_manager.load_settings()

    exporter = TelemetryExporter(telemetry_dir)
    tracker = SessionTracker()
    collector = UXTelemetryCollector(tracker, exporter)
    state_manager = StubStateManager()

    runtime = GameModeRuntime(
        telemetry=collector,
        settings_manager=settings_manager,
        state_manager=state_manager,  # type: ignore[arg-type]
    )

    return runtime, collector, exporter, state_manager


__all__ = ["StubStateManager", "build_runtime"]

"""Integration tests for handler doubles and validation tooling."""

from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, cast

import pytest

from kaiju_guardians.core.events.fixtures.handler_doubles import (
    AsyncEventHandlerDouble,
    HandlerDoubleRegistry,
    SyncEventHandlerDouble,
)
from kaiju_guardians.core.events.implementations.event_dispatcher import (
    EventDispatcher,
)
from kaiju_guardians.core.events.interfaces.i_event import (
    EventPriority,
    IEvent,
)
from kaiju_guardians.core.events.interfaces.i_event_handler import (
    IEventHandler,
)


class _DiagnosticsEvent(IEvent):
    """Minimal diagnostics event for dispatch testing."""

    def __init__(self, event_type: str):
        super().__init__(event_type, priority=EventPriority.NORMAL)

    def validate(self) -> bool:
        return True

    def to_dict(self) -> dict[str, str]:
        return {"event_type": self.event_type}

    @classmethod
    def from_dict(
        cls,
        data: dict[str, str],
    ) -> "_DiagnosticsEvent":
        return cls(data["event_type"])


@pytest.mark.integration
class TestHandlerDoubles:
    """Validate default handler doubles integrate with dispatcher."""

    def test_default_handler_registration_and_metadata(self) -> None:
        registry = HandlerDoubleRegistry()
        default_map = registry.build_default_handlers()

        sync_handler = default_map["diagnostics.handler.sync"][0][0]
        async_handler = default_map["diagnostics.handler.async"][0][0]

        assert isinstance(sync_handler, SyncEventHandlerDouble)
        assert isinstance(async_handler, AsyncEventHandlerDouble)

        normalized_map: Dict[str, List[tuple[IEventHandler, int]]] = {
            event_type: [
                (cast(IEventHandler, handler), priority)
                for handler, priority in registrations
            ]
            for event_type, registrations in default_map.items()
        }

        dispatcher = EventDispatcher(default_handlers=normalized_map)
        dispatcher.start()

        sync_event = _DiagnosticsEvent("diagnostics.handler.sync")
        async_event = _DiagnosticsEvent("diagnostics.handler.async")

        loop = asyncio.new_event_loop()
        try:
            assert dispatcher.dispatch(sync_event) is True
            async_dispatch_success = loop.run_until_complete(
                dispatcher.dispatch_async(async_event)
            )
            assert async_dispatch_success is True
        finally:
            loop.close()
            dispatcher.stop()

        assert sync_handler.received_events[-1] is sync_event
        assert async_handler.received_events[-1] is async_event

        metadata = dispatcher.get_handler_metadata()
        sync_entries = metadata.get("diagnostics.handler.sync", [])
        async_entries = metadata.get("diagnostics.handler.async", [])

        assert sync_entries
        assert sync_entries[0]["metadata"]["fixture_id"] == (
            "core.events.fixtures.sync_noop"
        )
        assert async_entries
        assert async_entries[0]["metadata"]["fixture_id"] == (
            "core.events.fixtures.async_noop"
        )

    def test_fixture_validation_cli_reports_zero_violations(self) -> None:
        script_path = (
            Path(__file__).resolve().parents[4]
            / "scripts"
            / "validation"
            / "scan_event_handler_fixtures.py"
        )

        result = subprocess.run(  # nosec B603
            [sys.executable, str(script_path), "--non-strict"],
            capture_output=True,
            text=True,
            check=False,
        )

        assert result.returncode == 0, result.stderr

        output = json.loads(result.stdout)
        assert output["violations"] == []
        assert output["compliantHandlers"] >= 2

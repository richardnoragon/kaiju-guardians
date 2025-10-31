"""Reusable event handler doubles with metadata for remediation suites."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import (
    Any,
    Callable,
    Dict,
    List,
    Optional,
    Sequence,
    Tuple,
)

from ..interfaces.i_event import IEvent
from ..interfaces.i_event_handler import EventHandlerBase


@dataclass(frozen=True)
class EventHandlerMetadata:
    """Structured metadata describing a handler fixture."""

    fixture_id: str
    description: str
    domains: Tuple[str, ...] = ()
    tags: Tuple[str, ...] = ()
    version: str = "v1"

    def to_dict(self) -> Dict[str, Any]:
        """Return a serialisable metadata dictionary."""
        return {
            "fixture_id": self.fixture_id,
            "description": self.description,
            "domains": list(self.domains),
            "tags": list(self.tags),
            "version": self.version,
        }


class _BaseEventHandlerDouble(EventHandlerBase):
    """Common functionality shared by sync and async handler doubles."""

    def __init__(
        self,
        handler_name: str,
        handled_types: Optional[Sequence[str]],
        *,
        is_async: bool,
        metadata: Optional[EventHandlerMetadata],
        record_events: bool,
    ) -> None:
        handled: List[str] = list(handled_types or ("diagnostics.handler",))
        super().__init__(handler_name, handled, is_async=is_async)
        default_fixture_id = f"{handler_name}.fixture"
        default_metadata = EventHandlerMetadata(
            fixture_id=default_fixture_id,
            description="Generic event handler double",
            domains=("diagnostics",),
            tags=("fixture",),
        )
        self._metadata = metadata or default_metadata
        self._record_events = record_events
        self._received_events: List[IEvent] = []

    @property
    def metadata(self) -> Dict[str, Any]:
        """Expose fixture metadata for validation tooling."""
        return self._metadata.to_dict()

    @property
    def supports_async(self) -> bool:
        """Return whether this double operates asynchronously."""
        return self.is_async

    @property
    def received_events(self) -> Tuple[IEvent, ...]:
        """Return events captured by this handler double."""
        return tuple(self._received_events)

    def clear_events(self) -> None:
        """Reset internal event capture state."""
        self._received_events.clear()

    def _record(self, event: IEvent) -> None:
        if self._record_events:
            self._received_events.append(event)


class SyncEventHandlerDouble(_BaseEventHandlerDouble):
    """Synchronous handler double used by remediation fixtures."""

    def __init__(
        self,
        handler_name: str = "sync_handler_double",
        handled_types: Optional[Sequence[str]] = None,
        *,
        metadata: Optional[EventHandlerMetadata] = None,
        record_events: bool = True,
        acknowledge: bool = True,
    ) -> None:
        super().__init__(
            handler_name,
            handled_types,
            is_async=False,
            metadata=metadata,
            record_events=record_events,
        )
        self._acknowledge = acknowledge

    def _process_event(self, event: IEvent) -> bool:
        self._record(event)
        return self._acknowledge


class AsyncEventHandlerDouble(_BaseEventHandlerDouble):
    """Asynchronous handler double used by remediation fixtures."""

    def __init__(
        self,
        handler_name: str = "async_handler_double",
        handled_types: Optional[Sequence[str]] = None,
        *,
        metadata: Optional[EventHandlerMetadata] = None,
        record_events: bool = True,
        acknowledge: bool = True,
        delay_seconds: float = 0.0,
    ) -> None:
        super().__init__(
            handler_name,
            handled_types,
            is_async=True,
            metadata=metadata,
            record_events=record_events,
        )
        self._acknowledge = acknowledge
        self._delay_seconds = max(delay_seconds, 0.0)

    def _process_event(self, event: IEvent) -> bool:
        raise RuntimeError("Async handler double must not run synchronously")

    async def _process_event_async(self, event: IEvent) -> bool:
        if self._delay_seconds:
            await asyncio.sleep(self._delay_seconds)
        self._record(event)
        return self._acknowledge


@dataclass(frozen=True)
class HandlerFixtureSpec:
    """Descriptor used to register handler doubles with metadata."""

    name: str
    factory: Callable[[], _BaseEventHandlerDouble]
    event_types: Tuple[str, ...]
    priority: int = 0


class HandlerDoubleRegistry:
    """Registry supplying reusable handler doubles for tests and tooling."""

    def __init__(
        self,
        fixtures: Optional[Sequence[HandlerFixtureSpec]] = None,
    ) -> None:
        self._fixtures: List[HandlerFixtureSpec] = list(
            fixtures or _default_fixture_specs()
        )

    def register_fixture(self, spec: HandlerFixtureSpec) -> None:
        """Add a fixture specification to the registry."""
        self._fixtures.append(spec)

    def list_fixtures(self) -> Tuple[HandlerFixtureSpec, ...]:
        """Return registered fixture specifications."""
        return tuple(self._fixtures)

    def build_default_handlers(
        self,
    ) -> Dict[str, List[Tuple[_BaseEventHandlerDouble, int]]]:
        """Instantiate fixtures for auto-registration."""
        mapping: Dict[str, List[Tuple[_BaseEventHandlerDouble, int]]] = {}
        for spec in self._fixtures:
            handler = spec.factory()
            for event_type in spec.event_types:
                registration = (handler, spec.priority)
                mapping.setdefault(event_type, []).append(registration)
        return mapping


def _default_fixture_specs() -> List[HandlerFixtureSpec]:
    """Create default sync and async handler fixture specifications."""

    sync_metadata = EventHandlerMetadata(
        fixture_id="core.events.fixtures.sync_noop",
        description="Synchronous diagnostic handler double",
        domains=("diagnostics", "events"),
        tags=("sync", "fixture"),
    )
    async_metadata = EventHandlerMetadata(
        fixture_id="core.events.fixtures.async_noop",
        description="Asynchronous diagnostic handler double",
        domains=("diagnostics", "events"),
        tags=("async", "fixture"),
    )

    def build_sync() -> SyncEventHandlerDouble:
        return SyncEventHandlerDouble(
            handler_name="sync_diagnostics_noop",
            handled_types=("diagnostics.handler.sync",),
            metadata=sync_metadata,
        )

    def build_async() -> AsyncEventHandlerDouble:
        return AsyncEventHandlerDouble(
            handler_name="async_diagnostics_noop",
            handled_types=("diagnostics.handler.async",),
            metadata=async_metadata,
        )

    return [
        HandlerFixtureSpec(
            name="sync_diagnostics_noop",
            factory=build_sync,
            event_types=("diagnostics.handler.sync",),
        ),
        HandlerFixtureSpec(
            name="async_diagnostics_noop",
            factory=build_async,
            event_types=("diagnostics.handler.async",),
        ),
    ]


__all__ = [
    "AsyncEventHandlerDouble",
    "EventHandlerMetadata",
    "HandlerDoubleRegistry",
    "HandlerFixtureSpec",
    "SyncEventHandlerDouble",
]

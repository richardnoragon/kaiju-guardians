#!/usr/bin/env python3
"""Async-friendly facade for the core EventDispatcher implementation."""

from __future__ import annotations

import asyncio
from typing import Any, Callable, Dict, List, Optional, cast

from ..interfaces.i_event import IEvent
from ..interfaces.i_event_dispatcher import IEventDispatcher
from ..interfaces.i_event_handler import IEventHandler
from .event_dispatcher import EventDispatcher


class _AwaitableDispatchResult:
    """Awaitable wrapper that preserves bool semantics after awaiting."""

    def __init__(
        self,
        dispatcher: EventDispatcher,
        event: IEvent,
        loop: asyncio.AbstractEventLoop,
    ) -> None:
        self._dispatcher = dispatcher
        self._event = event
        self._loop = loop
        self._value: Optional[bool] = None

    async def _execute(self) -> bool:
        self._value = await self._loop.run_in_executor(
            None,
            self._dispatcher.dispatch,
            self._event,
        )
        return self._value

    def __await__(self) -> Any:
        return self._execute().__await__()

    def __bool__(self) -> bool:
        if self._value is None:
            raise RuntimeError("Dispatch result unavailable before awaiting")
        return bool(self._value)


class AsyncEventDispatcherFacade(IEventDispatcher):
    """Async-first adapter that still supports sync usage paths."""

    def __init__(self, dispatcher: EventDispatcher):
        self._dispatcher = dispatcher

    def subscribe(
        self,
        event_type: str,
        handler: IEventHandler | Callable[[IEvent], Any],
        priority: int = 0,
    ) -> str:
        return self._dispatcher.subscribe(event_type, handler, priority)

    def subscribe_function(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], bool],
        handler_name: str,
        priority: int = 0,
    ) -> str:
        return self._dispatcher.subscribe_function(
            event_type,
            handler_func,
            handler_name,
            priority,
        )

    def subscribe_async_function(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], Any],
        handler_name: str,
        priority: int = 0,
    ) -> str:
        return self._dispatcher.subscribe_async_function(
            event_type,
            handler_func,
            handler_name,
            priority,
        )

    def unsubscribe(self, subscription_id: str) -> bool:
        return self._dispatcher.unsubscribe(subscription_id)

    def unsubscribe_handler(self, handler: IEventHandler) -> int:
        return self._dispatcher.unsubscribe_handler(handler)

    def dispatch(self, event: IEvent) -> bool:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return self._dispatcher.dispatch(event)
        awaitable = _AwaitableDispatchResult(self._dispatcher, event, loop)
        return cast(bool, awaitable)

    async def dispatch_async(self, event: IEvent) -> bool:
        return await self._dispatcher.dispatch_async(event)

    def queue_event(self, event: IEvent) -> bool:
        return self._dispatcher.queue_event(event)

    def process_queued_events(self, max_events: Optional[int] = None) -> int:
        return self._dispatcher.process_queued_events(max_events)

    async def process_queued_events_async(
        self,
        max_events: Optional[int] = None,
    ) -> int:
        return await self._dispatcher.process_queued_events_async(max_events)

    def get_handlers(self, event_type: str) -> List[IEventHandler]:
        return self._dispatcher.get_handlers(event_type)

    def get_subscribed_types(self) -> List[str]:
        return self._dispatcher.get_subscribed_types()

    def has_handlers(self, event_type: str) -> bool:
        return self._dispatcher.has_handlers(event_type)

    def clear_handlers(self, event_type: Optional[str] = None) -> int:
        return self._dispatcher.clear_handlers(event_type)

    def get_statistics(self) -> Dict[str, Any]:
        return self._dispatcher.get_statistics()

    def start(self) -> bool:
        return self._dispatcher.start()

    def stop(self) -> bool:
        return self._dispatcher.stop()

    def is_running(self) -> bool:
        return self._dispatcher.is_running()

    def get_handler_metadata(self) -> Dict[str, List[Dict[str, Any]]]:
        return self._dispatcher.get_handler_metadata()

    def __getattr__(self, item: str) -> Any:
        return getattr(self._dispatcher, item)

    def get_underlying_dispatcher(self) -> EventDispatcher:
        """Expose the wrapped dispatcher for diagnostics when necessary."""
        return self._dispatcher

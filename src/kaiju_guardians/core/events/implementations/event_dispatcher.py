#!/usr/bin/env python3
"""
Event Dispatcher Implementation
High-performance event dispatcher with comprehensive features.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import asyncio
import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Awaitable, Callable, Dict, List, Optional

from ..interfaces.i_event import IEvent
from ..interfaces.i_event_dispatcher import (
    EventDispatcherConfig,
    IEventDispatcher,
)
from ..interfaces.i_event_handler import EventHandlerBase, IEventHandler
from .event_queue import PriorityEventQueue

# pylint: disable=too-many-branches,too-many-locals
# pylint: disable=too-many-return-statements,too-many-statements

logger = logging.getLogger(__name__)


class SyncFunctionEventHandler(EventHandlerBase):
    """Event handler wrapper for synchronous function-based handlers."""

    def __init__(
        self,
        handler_func: Callable[[IEvent], bool],
        handler_name: str,
        handled_types: List[str],
    ):
        """
        Initialize sync function handler.

        Args:
            handler_func: Synchronous function to handle events
            handler_name: Name of the handler
            handled_types: List of event types to handle
        """
        super().__init__(handler_name, handled_types, is_async=False)
        self._handler_func = handler_func

    def _process_event(self, event: IEvent) -> bool:
        """Process event using the wrapped function."""
        result = self._handler_func(event)
        return bool(result)


class AsyncFunctionEventHandler(EventHandlerBase):
    """Event handler wrapper for asynchronous function-based handlers."""

    def __init__(
        self,
        handler_func: Callable[[IEvent], Awaitable[bool]],
        handler_name: str,
        handled_types: List[str],
    ):
        """
        Initialize async function handler.

        Args:
            handler_func: Async function to handle events
            handler_name: Name of the handler
            handled_types: List of event types to handle
        """
        super().__init__(handler_name, handled_types, is_async=True)
        self._handler_func = handler_func

    def _process_event(self, event: IEvent) -> bool:
        """Process event synchronously (not recommended for async handlers)."""
        # This should not be called for async handlers
        raise RuntimeError("Async handler called synchronously")

    async def _process_event_async(self, event: IEvent) -> bool:
        """Process event asynchronously using the wrapped function."""
        result = await self._handler_func(event)
        return bool(result)


class EventDispatcher(IEventDispatcher):
    """
    High-performance event dispatcher implementation.

    Features:
    - Priority-based event processing
    - Synchronous and asynchronous dispatch
    - Event queuing with overflow protection
    - Handler subscription management
    - Performance monitoring and statistics
    - Error recovery and resilience
    """

    def __init__(
        self,
        config: Optional[EventDispatcherConfig] = None,
        default_handlers: Optional[Dict[str, List[tuple[IEventHandler, int]]]] = None,
    ):
        """
        Initialize the event dispatcher.

        Args:
            config: Configuration for the dispatcher
        """
        self._config = config or EventDispatcherConfig()
        self._event_type_aliases = {
            key: list(values) for key, values in self._config.event_type_aliases.items()
        }

        # Handler management
        self._handlers: Dict[str, List[tuple[IEventHandler, int, str]]] = {}
        self._handler_metadata: Dict[str, Dict[str, Dict[str, Any]]] = {}
        self._handler_lock = threading.RLock()
        self._subscription_counter = 0

        # Event queue
        self._event_queue = PriorityEventQueue(self._config.max_queue_size)

        # Threading
        self._executor = None
        if self._config.enable_async_processing:
            self._executor = ThreadPoolExecutor(
                max_workers=self._config.worker_threads,
                thread_name_prefix="EventDispatcher",
            )

        # State management
        self._is_running = False
        self._processing_lock = threading.RLock()

        # Statistics
        self._stats = {
            "events_dispatched": 0,
            "events_queued": 0,
            "events_processed": 0,
            "events_failed": 0,
            "handlers_registered": 0,
            "total_processing_time": 0.0,
            "start_time": None,
        }
        self._stats_lock = threading.RLock()

        self._default_handlers = default_handlers or {}

        logger.info("EventDispatcher initialized with configuration")

        if self._default_handlers:
            self._register_default_handlers()

    def _resolve_event_type_keys(self, event_type: str) -> List[str]:
        """Return event type keys including registered aliases."""
        keys = [event_type]
        alias_map = self._event_type_aliases
        alias_candidates = set(alias_map.get(event_type, []))

        for canonical, aliases in alias_map.items():
            if event_type == canonical:
                alias_candidates.update(aliases)
                continue
            if event_type in aliases:
                alias_candidates.add(canonical)
                alias_candidates.update(aliases)

        for alias in alias_candidates:
            if alias not in keys:
                keys.append(alias)

        return keys

    def _apply_alias_metadata(self, handler: IEventHandler, event_type: str) -> None:
        """Expand handler metadata so it recognizes alias event types."""
        if not isinstance(handler, EventHandlerBase):
            return

        expanded_types = self._resolve_event_type_keys(event_type)
        existing = handler.handled_event_types
        combined: List[str] = []

        for key in existing + expanded_types:
            if key not in combined:
                combined.append(key)

        handler._handled_types = combined  # type: ignore[attr-defined]

    def subscribe(
        self,
        event_type: str,
        handler: IEventHandler | Callable[[IEvent], Any],
        priority: int = 0,
    ) -> str:
        """
        Subscribe a handler to an event type.

        Args:
            event_type: Type of event to subscribe to
            handler: Handler to process the events
            priority: Handler priority (higher values processed first)

        Returns:
            Subscription ID for later unsubscription
        """
        handler_obj = (
            handler
            if isinstance(handler, IEventHandler)
            else self._wrap_callable_handler(event_type, handler)
        )

        self._apply_alias_metadata(handler_obj, event_type)

        with self._handler_lock:
            # Check handler limit
            if event_type in self._handlers:
                current_count = len(self._handlers[event_type])
                max_count = self._config.max_handlers_per_type
                if current_count >= max_count:
                    raise ValueError(
                        f"Maximum handlers ({max_count}) reached for "
                        f"event type: {event_type}"
                    )

            # Generate subscription ID
            counter = self._subscription_counter
            uuid_part = uuid.uuid4().hex[:8]
            subscription_id = f"sub_{counter}_{uuid_part}"
            self._subscription_counter += 1

            # Add handler to list
            if event_type not in self._handlers:
                self._handlers[event_type] = []

            handler_tuple = (handler_obj, priority, subscription_id)
            self._handlers[event_type].append(handler_tuple)

            # Sort by priority (higher priority first)
            self._handlers[event_type].sort(key=lambda x: x[1], reverse=True)

            # Update statistics
            with self._stats_lock:
                self._stats["handlers_registered"] += 1

            logger.debug(
                "Subscribed handler '%s' to '%s' with priority %s (ID: %s)",
                handler_obj.handler_name,
                event_type,
                priority,
                subscription_id,
            )

            self._record_handler_metadata(
                event_type,
                handler_obj,
                subscription_id,
            )

            return subscription_id

    def subscribe_function(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], bool],
        handler_name: str,
        priority: int = 0,
    ) -> str:
        """
        Subscribe a function as an event handler.

        Args:
            event_type: Type of event to subscribe to
            handler_func: Function to handle events
            handler_name: Name for the handler
            priority: Handler priority

        Returns:
            Subscription ID for later unsubscription
        """
        wrapper = SyncFunctionEventHandler(
            handler_func,
            handler_name,
            [event_type],
        )
        return self.subscribe(event_type, wrapper, priority)

    def subscribe_async_function(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], Awaitable[bool]],
        handler_name: str,
        priority: int = 0,
    ) -> str:
        """
        Subscribe an async function as an event handler.

        Args:
            event_type: Type of event to subscribe to
            handler_func: Async function to handle events
            handler_name: Name for the handler
            priority: Handler priority

        Returns:
            Subscription ID for later unsubscription
        """
        wrapper = AsyncFunctionEventHandler(
            handler_func,
            handler_name,
            [event_type],
        )
        return self.subscribe(event_type, wrapper, priority)

    def unsubscribe(self, subscription_id: str) -> bool:
        """
        Unsubscribe a handler using subscription ID.

        Args:
            subscription_id: ID returned from subscribe

        Returns:
            True if unsubscribed successfully
        """
        with self._handler_lock:
            for event_type, handlers in self._handlers.items():
                for i, (handler, priority, sub_id) in enumerate(handlers):
                    if sub_id == subscription_id:
                        del handlers[i]

                        self._remove_handler_metadata(event_type, sub_id)

                        # Clean up empty handler lists
                        if not handlers:
                            del self._handlers[event_type]

                        logger.debug(
                            "Unsubscribed handler subscription id=%s",
                            subscription_id,
                        )
                        return True

            logger.warning(f"Subscription ID not found: {subscription_id}")
            return False

    def _record_handler_metadata(
        self,
        event_type: str,
        handler: IEventHandler,
        subscription_id: str,
    ) -> None:
        """Track metadata for registered handlers."""
        handler_name = getattr(
            handler,
            "handler_name",
            handler.__class__.__name__,
        )
        supports_async = getattr(handler, "supports_async", handler.is_async)

        metadata_value = getattr(handler, "metadata", None)
        if callable(metadata_value):
            try:
                metadata_value = metadata_value()
            except TypeError:
                pass

        if hasattr(metadata_value, "to_dict"):
            metadata_payload = getattr(metadata_value, "to_dict")()
        elif isinstance(metadata_value, dict):
            metadata_payload = metadata_value
        else:
            metadata_payload = None

        entry = {
            "handlerName": handler_name,
            "supportsAsync": bool(supports_async),
            "subscriptionId": subscription_id,
        }
        if metadata_payload is not None:
            entry["metadata"] = metadata_payload

        with self._handler_lock:
            event_entries = self._handler_metadata.setdefault(event_type, {})
            event_entries[subscription_id] = entry

    def _remove_handler_metadata(
        self,
        event_type: str,
        subscription_id: str,
    ) -> None:
        """Remove metadata entries after unsubscription."""
        with self._handler_lock:
            event_entries = self._handler_metadata.get(event_type)
            if not event_entries:
                return
            event_entries.pop(subscription_id, None)
            if not event_entries:
                del self._handler_metadata[event_type]

    def _register_default_handlers(self) -> None:
        """Register handler doubles provided during construction."""
        for event_type, registrations in self._default_handlers.items():
            for handler, priority in registrations:
                self.subscribe(event_type, handler, priority)

    def _wrap_callable_handler(
        self,
        event_type: str,
        handler_func: Callable[[IEvent], Any],
        handler_name: Optional[str] = None,
        is_async_override: Optional[bool] = None,
    ) -> IEventHandler:
        """Wrap bare callables in the appropriate handler implementation."""

        if not callable(handler_func):
            raise TypeError("Handler must be callable or an IEventHandler instance")

        inferred_async = asyncio.iscoroutinefunction(handler_func)
        if is_async_override is not None and is_async_override != inferred_async:
            if is_async_override and not inferred_async:
                # Allow forcing async wrappers for explicitly async contracts
                inferred_async = True
            elif not is_async_override and inferred_async:
                raise TypeError(
                    "Async handler function cannot be wrapped as synchronous"
                )

        name = handler_name or getattr(handler_func, "__name__", "handler")

        if inferred_async:
            return AsyncFunctionEventHandler(handler_func, name, [event_type])

        return SyncFunctionEventHandler(handler_func, name, [event_type])

    def unsubscribe_handler(self, handler: IEventHandler) -> int:
        """
        Unsubscribe all subscriptions for a handler.

        Args:
            handler: Handler to unsubscribe

        Returns:
            Number of subscriptions removed
        """
        removed_count = 0

        with self._handler_lock:
            for event_type in tuple(self._handlers):
                handlers = self._handlers[event_type]
                retained: List[tuple[IEventHandler, int, str]] = []
                removed_ids: List[str] = []
                for registered_handler, priority, sub_id in handlers:
                    if registered_handler == handler:
                        removed_ids.append(sub_id)
                    else:
                        retained.append((registered_handler, priority, sub_id))

                self._handlers[event_type] = retained
                removed_count += len(removed_ids)

                for sub_id in removed_ids:
                    self._remove_handler_metadata(event_type, sub_id)

                # Clean up empty handler lists
                if not self._handlers[event_type]:
                    del self._handlers[event_type]

        handler_name = handler.handler_name
        logger.debug(
            "Removed %s subscriptions for handler %s",
            removed_count,
            handler_name,
        )
        return removed_count

    def dispatch(self, event: IEvent) -> bool:
        """
        Dispatch an event synchronously to all handlers.

        Args:
            event: Event to dispatch

        Returns:
            True if at least one handler processed the event
        """
        if not self._is_running:
            logger.warning("Cannot dispatch event - dispatcher not running")
            return False

        start_time = time.perf_counter()
        handlers_processed = 0

        try:
            # Get handlers for this event type
            handlers = self.get_handlers(event.event_type)

            if not handlers:
                logger.debug(
                    "No handlers found for event type %s",
                    event.event_type,
                )
                return False

            # Process handlers in priority order
            for handler in handlers:
                if not handler.can_handle(event):
                    continue

                try:
                    # Check processing timeout
                    processing_start = None
                    if self._config.max_processing_time_ms > 0:
                        processing_start = time.perf_counter()

                    success = handler.handle(event)

                    if (
                        processing_start is not None
                        and self._config.max_processing_time_ms > 0
                    ):
                        processing_time = (
                            time.perf_counter() - processing_start
                        ) * 1000
                        max_time = self._config.max_processing_time_ms
                        if processing_time > max_time:
                            handler_name = handler.handler_name
                            logger.warning(
                                "Handler %s exceeded processing time limit "
                                "(%.2fms > %.2fms)",
                                handler_name,
                                processing_time,
                                max_time,
                            )

                    if success:
                        handlers_processed += 1

                except Exception as e:
                    logger.error(
                        f"Handler '{handler.handler_name}' failed to process "
                        f"event {event.event_id}: {e}"
                    )

                    if self._config.enable_error_recovery:
                        handler_name = handler.handler_name
                        error_msg = f"{handler_name}: {str(e)}"
                        event.add_processing_error(error_msg)
                        continue
                    else:
                        raise

            # Mark event as processed if any handler succeeded
            if handlers_processed > 0:
                event.mark_processed()

            # Update statistics
            processing_time = (time.perf_counter() - start_time) * 1000
            with self._stats_lock:
                self._stats["events_dispatched"] += 1
                self._stats["total_processing_time"] += processing_time

                if handlers_processed > 0:
                    self._stats["events_processed"] += 1
                else:
                    self._stats["events_failed"] += 1

            event_id = event.event_id
            logger.debug(
                f"Dispatched event {event_id} to {handlers_processed} "
                f"handlers in {processing_time:.2f}ms"
            )

            return handlers_processed > 0

        except Exception as e:
            processing_time = (time.perf_counter() - start_time) * 1000
            logger.error(
                "Event dispatch failed after %.2fms: %s",
                processing_time,
                e,
            )

            with self._stats_lock:
                self._stats["events_failed"] += 1

            if not self._config.enable_error_recovery:
                raise

            return False

    async def dispatch_async(self, event: IEvent) -> bool:
        """
        Dispatch an event asynchronously to all handlers.

        Args:
            event: Event to dispatch

        Returns:
            True if at least one handler processed the event
        """
        if not self._is_running:
            logger.warning("Cannot dispatch event - dispatcher not running")
            return False

        start_time = time.perf_counter()
        handlers_processed = 0

        try:
            # Get handlers for this event type
            handlers = self.get_handlers(event.event_type)

            if not handlers:
                logger.debug(
                    "No handlers found for event type %s",
                    event.event_type,
                )
                return False

            # Process handlers concurrently
            tasks = []
            for handler in handlers:
                if not handler.can_handle(event):
                    continue

                if handler.is_async:
                    tasks.append(self._handle_async(handler, event))
                else:
                    # Run sync handlers in executor
                    if self._executor:
                        tasks.append(
                            asyncio.get_event_loop().run_in_executor(
                                self._executor, handler.handle, event
                            )
                        )
                    else:
                        # Fallback to sync processing
                        try:
                            success = handler.handle(event)
                            if success:
                                handlers_processed += 1
                        except Exception as e:
                            logger.error(
                                f"Handler '{handler.handler_name}' failed: {e}"
                            )

            # Wait for all async tasks
            if tasks:
                results = await asyncio.gather(*tasks, return_exceptions=True)

                for result in results:
                    if isinstance(result, Exception):
                        logger.error(f"Async handler failed: {result}")
                        if not self._config.enable_error_recovery:
                            raise result
                    elif result:
                        handlers_processed += 1

            # Mark event as processed if any handler succeeded
            if handlers_processed > 0:
                event.mark_processed()

            # Update statistics
            processing_time = (time.perf_counter() - start_time) * 1000
            with self._stats_lock:
                self._stats["events_dispatched"] += 1
                self._stats["total_processing_time"] += processing_time

                if handlers_processed > 0:
                    self._stats["events_processed"] += 1
                else:
                    self._stats["events_failed"] += 1

            event_id = event.event_id
            logger.debug(
                f"Async dispatched event {event_id} to "
                f"{handlers_processed} handlers in {processing_time:.2f}ms"
            )

            return handlers_processed > 0

        except Exception as e:
            elapsed = (time.perf_counter() - start_time) * 1000
            logger.error(
                "Async event dispatch failed after %.2fms: %s",
                elapsed,
                e,
            )
            with self._stats_lock:
                self._stats["events_failed"] += 1

            if not self._config.enable_error_recovery:
                raise

            return False

    async def _handle_async(
        self,
        handler: IEventHandler,
        event: IEvent,
    ) -> bool:
        """Handle an event asynchronously with timeout protection."""
        try:
            if self._config.max_processing_time_ms > 0:
                timeout = self._config.max_processing_time_ms / 1000.0
                return await asyncio.wait_for(
                    handler.handle_async(event), timeout=timeout
                )
            else:
                return await handler.handle_async(event)
        except asyncio.TimeoutError:
            logger.warning(
                f"Handler '{handler.handler_name}' timed out processing "
                f"event {event.event_id}"
            )
            return False
        except Exception as e:
            logger.error(f"Async handler '{handler.handler_name}' failed: {e}")
            if self._config.enable_error_recovery:
                event.add_processing_error(f"{handler.handler_name}: {str(e)}")
                return False
            else:
                raise

    def queue_event(self, event: IEvent) -> bool:
        """
        Queue an event for later processing.

        Args:
            event: Event to queue

        Returns:
            True if queued successfully
        """
        if not self._is_running:
            logger.warning("Cannot queue event - dispatcher not running")
            return False

        success = self._event_queue.enqueue(event)

        if success:
            with self._stats_lock:
                self._stats["events_queued"] += 1
            logger.debug(f"Queued event {event.event_id}")
        else:
            logger.warning(
                "Failed to queue event %s because the queue is full",
                event.event_id,
            )

        return success

    def process_queued_events(self, max_events: Optional[int] = None) -> int:
        """
        Process queued events.

        Args:
            max_events: Maximum number of events to process

        Returns:
            Number of events processed
        """
        if not self._is_running:
            return 0

        processed_count = 0
        default_batch = self._config.batch_size
        batch_size = min(max_events or default_batch, default_batch)

        with self._processing_lock:
            for _ in range(batch_size):
                event = self._event_queue.dequeue()
                if event is None:
                    break

                try:
                    self.dispatch(event)
                    processed_count += 1
                except Exception as e:
                    logger.error(
                        f"Failed to process queued event {event.event_id}: {e}"
                    )
                    if not self._config.enable_error_recovery:
                        break

        if processed_count > 0:
            logger.debug(f"Processed {processed_count} queued events")

        return processed_count

    async def process_queued_events_async(
        self, max_events: Optional[int] = None
    ) -> int:
        """
        Process queued events asynchronously.

        Args:
            max_events: Maximum number of events to process

        Returns:
            Number of events processed
        """
        if not self._is_running:
            return 0

        processed_count = 0
        default_batch = self._config.batch_size
        batch_size = min(max_events or default_batch, default_batch)

        # Process events in batches
        events_to_process = []
        for _ in range(batch_size):
            event = self._event_queue.dequeue()
            if event is None:
                break
            events_to_process.append(event)

        if not events_to_process:
            return 0

        # Process all events concurrently
        tasks = [self.dispatch_async(event) for event in events_to_process]

        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(
                        f"Failed to process queued event "
                        f"{events_to_process[i].event_id}: {result}"
                    )
                    if not self._config.enable_error_recovery:
                        break
                elif result:
                    processed_count += 1

        except Exception as e:
            logger.error(f"Batch processing failed: {e}")

        if processed_count > 0:
            logger.debug(f"Async processed {processed_count} queued events")

        return processed_count

    def get_handlers(self, event_type: str) -> List[IEventHandler]:
        """
        Get all handlers for an event type.

        Args:
            event_type: Event type to get handlers for

        Returns:
            List of handlers for the event type
        """
        with self._handler_lock:
            handlers_list: List[tuple[IEventHandler, int, str]] = []
            seen_ids: set[str] = set()

            for key in self._resolve_event_type_keys(event_type):
                for handler_entry in self._handlers.get(key, []):
                    if handler_entry[2] in seen_ids:
                        continue
                    handlers_list.append(handler_entry)
                    seen_ids.add(handler_entry[2])

            wildcard_handlers = self._handlers.get("*", [])
            for handler_entry in wildcard_handlers:
                if handler_entry[2] in seen_ids:
                    continue
                handlers_list.append(handler_entry)
                seen_ids.add(handler_entry[2])

            if not handlers_list:
                return []

            handlers_list.sort(key=lambda item: item[1], reverse=True)
            return [handler for handler, _, _ in handlers_list]

    def get_subscribed_types(self) -> List[str]:
        """
        Get all event types that have subscriptions.

        Returns:
            List of event types with handlers
        """
        with self._handler_lock:
            return list(self._handlers.keys())

    def has_handlers(self, event_type: str) -> bool:
        """
        Check if there are handlers for an event type.

        Args:
            event_type: Event type to check

        Returns:
            True if handlers exist for the event type
        """
        with self._handler_lock:
            for key in self._resolve_event_type_keys(event_type):
                if key in self._handlers and self._handlers[key]:
                    return True

            return bool(self._handlers.get("*"))

    def clear_handlers(self, event_type: Optional[str] = None) -> int:
        """
        Clear handlers for an event type or all handlers.

        Args:
            event_type: Event type to clear, or None for all

        Returns:
            Number of handlers removed
        """
        removed_count = 0

        with self._handler_lock:
            if event_type is None:
                # Clear all handlers
                for handlers in self._handlers.values():
                    removed_count += len(handlers)
                self._handlers.clear()
                self._handler_metadata.clear()
            else:
                # Clear handlers for specific event type
                if event_type in self._handlers:
                    removed_count = len(self._handlers[event_type])
                    del self._handlers[event_type]
                    self._handler_metadata.pop(event_type, None)

        logger.info(f"Cleared {removed_count} handlers")
        return removed_count

    def get_statistics(self) -> Dict[str, Any]:
        """
        Get dispatcher statistics.

        Returns:
            Dictionary containing statistics
        """
        with self._stats_lock:
            stats = self._stats.copy()

        # Add queue statistics
        queue_stats = self._event_queue.get_statistics()
        stats["queue"] = queue_stats

        # Add handler statistics
        with self._handler_lock:
            all_handlers = self._handlers.values()
            handler_count = sum(len(h) for h in all_handlers)
            stats["total_handlers"] = handler_count
            stats["subscribed_event_types"] = len(self._handlers)
            stats["handler_metadata"] = {
                event_type: list(entries.values())
                for event_type, entries in self._handler_metadata.items()
            }

        # Calculate derived statistics
        if stats["events_dispatched"] > 0:
            stats["average_processing_time_ms"] = (
                stats["total_processing_time"] / stats["events_dispatched"]
            )
            stats["success_rate"] = (
                stats["events_processed"] / stats["events_dispatched"]
            )
        else:
            stats["average_processing_time_ms"] = 0.0
            stats["success_rate"] = 0.0

        # Add uptime
        if stats["start_time"]:
            stats["uptime_seconds"] = time.time() - stats["start_time"]
        else:
            stats["uptime_seconds"] = 0.0

        stats["is_running"] = self._is_running
        stats["config"] = self._config.to_dict()

        return stats

    def get_handler_metadata(self) -> Dict[str, List[Dict[str, Any]]]:
        """Return a copy of handler metadata grouped by event type."""
        with self._handler_lock:
            return {
                event_type: list(entries.values())
                for event_type, entries in self._handler_metadata.items()
            }

    def start(self) -> bool:
        """
        Start the event dispatcher.

        Returns:
            True if started successfully
        """
        if self._is_running:
            logger.warning("Event dispatcher is already running")
            return True

        try:
            # Start the event queue
            self._event_queue.start()

            # Update state
            self._is_running = True

            with self._stats_lock:
                self._stats["start_time"] = time.time()

            logger.info("Event dispatcher started successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to start event dispatcher: {e}")
            return False

    def stop(self) -> bool:
        """
        Stop the event dispatcher.

        Returns:
            True if stopped successfully
        """
        if not self._is_running:
            logger.warning("Event dispatcher is not running")
            return True

        try:
            # Update state
            self._is_running = False

            # Stop the event queue
            self._event_queue.stop()

            # Shutdown executor
            if self._executor:
                self._executor.shutdown(wait=True)
                self._executor = None

            logger.info("Event dispatcher stopped successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to stop event dispatcher: {e}")
            return False

    def is_running(self) -> bool:
        """
        Check if the dispatcher is running.

        Returns:
            True if running, False otherwise
        """
        return self._is_running

    def __str__(self) -> str:
        """String representation of the dispatcher."""
        all_handlers = self._handlers.values()
        handler_count = sum(len(h) for h in all_handlers)
        queue_size = self._event_queue.size()
        return (
            f"EventDispatcher(running={self._is_running}, "
            f"handlers={handler_count}, queue_size={queue_size})"
        )

    def __repr__(self) -> str:
        """Detailed string representation of the dispatcher."""
        stats = self.get_statistics()
        return (
            f"EventDispatcher("
            f"running={self._is_running}, "
            f"handlers={stats['total_handlers']}, "
            f"event_types={stats['subscribed_event_types']}, "
            f"queue_size={stats['queue']['current_size']}, "
            f"dispatched={stats['events_dispatched']}, "
            f"processed={stats['events_processed']})"
        )

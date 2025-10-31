"""
State synchronization system for multiplayer gameplay.

This module handles synchronization of game state between all players,
including full state sync, delta updates, and interpolation.
"""

import asyncio
import copy
import logging
import time
from typing import Any, Dict, Optional

from .config import SyncConfig
from .interfaces import (
    IStateSynchronizer,
    MessageType,
    NetworkMessage,
    SyncMode,
)
from .network_transport import NetworkTransport

logger = logging.getLogger(__name__)


class StateSynchronizer(IStateSynchronizer):
    """
    Manages game state synchronization across multiplayer sessions.

    Implements full state sync, delta compression, and client-side
    prediction with server reconciliation.
    """

    def __init__(
        self, config: SyncConfig, transport: NetworkTransport, local_player_id: str
    ):
        """
        Initialize state synchronizer.

        Args:
            config: Synchronization configuration
            transport: Network transport
            local_player_id: Local player identifier
        """
        self.config = config
        self.transport = transport
        self.local_player_id = local_player_id

        # State tracking
        self._current_state: Dict[str, Any] = {}
        self._previous_state: Dict[str, Any] = {}
        self._state_history: list = []

        # Sync timing
        self._last_full_sync = 0.0
        self._last_delta_sync = 0.0
        self._last_position_sync = 0.0

        # Sync task
        self._sync_task: Optional[asyncio.Task] = None
        self._running = False

        logger.info("StateSynchronizer initialized")

    async def start(self) -> None:
        """Start the synchronization loop."""
        if self._running:
            return

        self._running = True
        self._sync_task = asyncio.create_task(self._sync_loop())

        logger.info("State synchronization started")

    async def stop(self) -> None:
        """Stop the synchronization loop."""
        if not self._running:
            return

        self._running = False

        if self._sync_task:
            self._sync_task.cancel()
            try:
                await self._sync_task
            except asyncio.CancelledError:
                pass

        logger.info("State synchronization stopped")

    async def synchronize_state(
        self, state_data: Dict[str, Any], mode: SyncMode
    ) -> None:
        """Synchronize game state with peers."""
        current_time = time.time()

        # Update current state
        self._current_state = copy.deepcopy(state_data)

        # Determine message type and data based on mode
        if mode == SyncMode.FULL_STATE:
            message_type = MessageType.STATE_FULL
            sync_data = state_data

        elif mode == SyncMode.DELTA_STATE:
            message_type = MessageType.STATE_DELTA
            sync_data = self.get_state_delta(self._previous_state, state_data)

        elif mode == SyncMode.EVENT_BASED:
            # Event-based sync uses game events, not state sync
            return

        else:
            raise ValueError(f"Unknown sync mode: {mode}")

        # Create sync message
        message = NetworkMessage(
            message_type=message_type,
            sender_id=self.local_player_id,
            timestamp=current_time,
            sequence=self.transport._get_next_sequence(),
            data={"state": sync_data},
        )

        # Broadcast to all peers
        await self.transport.broadcast_message(message)

        # Update sync history
        self._update_state_history(state_data, current_time)

        # Store as previous state for next delta
        self._previous_state = copy.deepcopy(state_data)

    async def request_state_sync(self, peer_id: str) -> Dict[str, Any]:
        """Request full state synchronization from a peer."""
        request_message = NetworkMessage(
            message_type=MessageType.STATE_REQUEST,
            sender_id=self.local_player_id,
            timestamp=time.time(),
            sequence=self.transport._get_next_sequence(),
            data={"requester_id": self.local_player_id},
        )

        await self.transport.send_message(peer_id, request_message)

        # Wait for response (with timeout)
        timeout = 5.0
        start_time = time.time()

        while time.time() - start_time < timeout:
            message = await self.transport.receive_message(timeout=0.1)

            if (
                message
                and message.message_type == MessageType.STATE_FULL
                and message.sender_id == peer_id
            ):
                return message.data.get("state", {})

            await asyncio.sleep(0.01)

        raise TimeoutError(f"State sync request to {peer_id} timed out")

    def get_state_delta(
        self, previous_state: Dict[str, Any], current_state: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate state delta between two states."""
        delta = {}

        # Find changes in current state
        for key, value in current_state.items():
            if key not in previous_state:
                # New key
                delta[key] = {"_op": "add", "value": value}
            elif previous_state[key] != value:
                # Changed value
                if isinstance(value, dict) and isinstance(previous_state[key], dict):
                    # Recursive delta for nested dicts
                    nested_delta = self.get_state_delta(previous_state[key], value)
                    if nested_delta:
                        delta[key] = nested_delta
                else:
                    delta[key] = {"_op": "update", "value": value}

        # Find removed keys
        for key in previous_state:
            if key not in current_state:
                delta[key] = {"_op": "remove"}

        return delta

    def apply_state_delta(
        self, current_state: Dict[str, Any], delta: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply state delta to current state."""
        result = copy.deepcopy(current_state)

        for key, change in delta.items():
            if isinstance(change, dict) and "_op" in change:
                operation = change["_op"]

                if operation == "add" or operation == "update":
                    result[key] = change["value"]
                elif operation == "remove":
                    result.pop(key, None)
            else:
                # Nested delta
                if key in result and isinstance(result[key], dict):
                    result[key] = self.apply_state_delta(result[key], change)
                else:
                    result[key] = change

        return result

    def set_sync_rate(self, rate_hz: float) -> None:
        """Set synchronization rate."""
        self.config.delta_sync_rate_hz = rate_hz

        logger.info(f"Sync rate set to {rate_hz} Hz")

    def _update_state_history(self, state: Dict[str, Any], timestamp: float) -> None:
        """Update state history for rollback."""
        self._state_history.append(
            {
                "state": copy.deepcopy(state),
                "timestamp": timestamp,
            }
        )

        # Trim history to max size
        max_size = self.config.state_history_size
        if len(self._state_history) > max_size:
            self._state_history = self._state_history[-max_size:]

    def _get_state_at_time(self, timestamp: float) -> Optional[Dict[str, Any]]:
        """Get historical state at a specific timestamp."""
        if not self._state_history:
            return None

        # Find closest state
        closest_state = None
        min_diff = float("inf")

        for entry in self._state_history:
            diff = abs(entry["timestamp"] - timestamp)
            if diff < min_diff:
                min_diff = diff
                closest_state = entry["state"]

        return closest_state

    async def _sync_loop(self) -> None:
        """Main synchronization loop."""
        while self._running:
            try:
                current_time = time.time()

                # Full state sync
                if (
                    current_time - self._last_full_sync
                    >= 1.0 / self.config.full_sync_rate_hz
                ):
                    if self._current_state:
                        await self.synchronize_state(
                            self._current_state, SyncMode.FULL_STATE
                        )
                        self._last_full_sync = current_time

                # Delta state sync
                elif (
                    current_time - self._last_delta_sync
                    >= 1.0 / self.config.delta_sync_rate_hz
                ):
                    if self._current_state and self._previous_state:
                        await self.synchronize_state(
                            self._current_state, SyncMode.DELTA_STATE
                        )
                        self._last_delta_sync = current_time

                # Sleep until next sync
                await asyncio.sleep(0.01)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Sync loop error: {e}")
                await asyncio.sleep(0.1)

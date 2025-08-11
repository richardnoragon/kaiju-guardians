#!/usr/bin/env python3
"""
Game State Manager Implementation
Main orchestrator for all state management operations.

Author: Kaiju Guardians Development Team
Version: 1.0.0
Date: 2025-08-11
"""

import time
import logging
import uuid
import asyncio
from typing import Dict, Any, Optional, List, Callable
from ..interfaces.i_game_state_manager import IGameStateManager
from ..interfaces.i_state_serializer import SerializationFormat
from ..models.game_state_data import GameState, GameStateData, StateContext
from ..models.validation_result import ValidationResult
from ..events.state_events import (
    StateValidationEvent,
    create_transition_event,
    create_save_event,
    create_load_event,
)
from ...dependency_injection.decorators import injectable

logger = logging.getLogger(__name__)


@injectable
class GameStateManager(IGameStateManager):
    """
    Main game state manager implementation.

    Orchestrates all state management operations including transitions,
    persistence, validation, history tracking, and event integration.
    """

    def __init__(
        self,
        serializer=None,
        persistence=None,
        validator=None,
        transition_manager=None,
        snapshot_manager=None,
        history_manager=None,
        compression_manager=None,
        event_bus=None,
    ):
        """
        Initialize the game state manager.

        Args:
            serializer: State serializer instance
            persistence: State persistence instance
            validator: State validator instance
            transition_manager: State transition manager instance
            snapshot_manager: State snapshot manager instance
            history_manager: State history manager instance
            compression_manager: State compression manager instance
            event_bus: Event bus for state events
        """
        # Core components (will be injected)
        self._serializer = serializer
        self._persistence = persistence
        self._validator = validator
        self._transition_manager = transition_manager
        self._snapshot_manager = snapshot_manager
        self._history_manager = history_manager
        self._compression_manager = compression_manager
        self._event_bus = event_bus

        # Current state data
        self._current_state_data = GameStateData()
        self._is_initialized = False
        self._is_saving = False
        self._is_loading = False

        # State change listeners
        self._state_listeners: Dict[str, Callable] = {}

        # Performance tracking
        self._operation_count = 0
        self._total_operation_time = 0.0
        self._save_count = 0
        self._load_count = 0
        self._transition_count = 0

        # Configuration
        self._auto_save_enabled = False
        self._auto_save_interval = 300.0  # 5 minutes
        self._auto_validation_enabled = True
        self._history_tracking_enabled = True

        logger.debug("GameStateManager initialized")

    async def initialize(self) -> bool:
        """
        Initialize the state manager.

        Returns:
            True if initialization successful, False otherwise
        """
        try:
            logger.info("Initializing GameStateManager...")

            # Initialize transition manager
            if self._transition_manager:
                await self._transition_manager.initialize(GameState.MENU)

            # Set initial state
            self._current_state_data = GameStateData()
            self._current_state_data.current_state = GameState.MENU

            # Add initial history entry if tracking enabled
            if self._history_manager and self._history_tracking_enabled:
                await self._history_manager.add_entry(
                    self._current_state_data,
                    {"event": "initialization", "timestamp": time.time()},
                )

            self._is_initialized = True
            logger.info("GameStateManager initialization completed successfully")
            return True

        except Exception as e:
            logger.error(f"GameStateManager initialization failed: {e}")
            self._is_initialized = False
            return False

    async def shutdown(self) -> None:
        """Shutdown the state manager and cleanup resources."""
        try:
            logger.info("Shutting down GameStateManager...")

            # Auto-save if enabled and state is dirty
            if self._auto_save_enabled and self._is_initialized:
                try:
                    await self.save_state("auto_save_shutdown")
                except Exception as e:
                    logger.warning(f"Auto-save during shutdown failed: {e}")

            # Shutdown transition manager
            if self._transition_manager:
                await self._transition_manager.shutdown()

            # Clear listeners
            self._state_listeners.clear()

            self._is_initialized = False
            logger.info("GameStateManager shutdown completed")

        except Exception as e:
            logger.error(f"GameStateManager shutdown failed: {e}")

    async def transition_to(
        self,
        new_state: GameState,
        context: Optional[Dict[str, Any]] = None,
        force: bool = False,
    ) -> bool:
        """
        Transition to a new game state.

        Args:
            new_state: Target state to transition to
            context: Optional context data for the transition
            force: Force transition even if validation fails

        Returns:
            True if transition successful, False otherwise
        """
        if not self._is_initialized:
            logger.error("Cannot transition - state manager not initialized")
            return False

        start_time = time.perf_counter()
        current_state = self._current_state_data.current_state

        try:
            # Check if transition is valid (unless forced)
            if not force and not self.can_transition_to(new_state):
                logger.warning(
                    f"Invalid transition: {current_state.value} -> "
                    f"{new_state.value}"
                )
                return False

            # Create state context
            state_context = StateContext(
                previous_state=current_state,
                transition_reason=context.get("reason", "") if context else "",
                metadata=context or {},
                user_initiated=(
                    context.get("user_initiated", True) if context else True
                ),
            )

            # Perform transition using transition manager
            if self._transition_manager:
                success = await self._transition_manager.transition_to(
                    current_state, new_state, context
                )
                if not success:
                    logger.error("Transition manager rejected transition")
                    return False

            # Update current state data
            self._current_state_data.current_state = new_state
            self._current_state_data.state_context = state_context
            self._current_state_data.update_modified_timestamp()

            # Add to history if tracking enabled
            if self._history_manager and self._history_tracking_enabled:
                await self._history_manager.add_entry(
                    self._current_state_data,
                    {
                        "event": "state_transition",
                        "from_state": current_state.value,
                        "to_state": new_state.value,
                        "context": context,
                    },
                )

            # Validate new state if auto-validation enabled
            if self._auto_validation_enabled and self._validator:
                validation_result = await self.validate_current_state()
                if not validation_result.is_valid:
                    logger.warning(
                        f"State validation failed after transition: "
                        f"{len(validation_result.issues)} issues"
                    )

            # Notify listeners
            await self._notify_state_change_listeners(current_state, new_state)

            # Update statistics
            transition_time = (time.perf_counter() - start_time) * 1000
            self._transition_count += 1
            self._operation_count += 1
            self._total_operation_time += transition_time

            # Emit successful transition event
            if self._event_bus:
                success_event = create_transition_event(
                    from_state=current_state,
                    to_state=new_state,
                    context=state_context,
                    success=True,
                    transition_time_ms=transition_time,
                )
                await self._event_bus.emit(success_event)

            logger.info(
                f"State transition completed: {current_state.value} -> "
                f"{new_state.value} in {transition_time:.2f}ms"
            )

            return True

        except Exception as e:
            transition_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"State transition failed after {transition_time:.2f}ms: {e}")

            # Emit failed transition event
            if self._event_bus:
                failed_event = create_transition_event(
                    from_state=current_state,
                    to_state=new_state,
                    context=StateContext(previous_state=current_state),
                    success=False,
                    transition_time_ms=transition_time,
                    error_message=str(e),
                )
                await self._event_bus.emit(failed_event)

            return False

    def get_current_state(self) -> GameState:
        """Get the current game state."""
        return self._current_state_data.current_state

    def get_previous_state(self) -> Optional[GameState]:
        """Get the previous game state."""
        if self._current_state_data.state_context:
            return self._current_state_data.state_context.previous_state
        return None

    def can_transition_to(self, target_state: GameState) -> bool:
        """
        Check if transition to target state is valid.

        Args:
            target_state: State to check transition validity for

        Returns:
            True if transition is valid, False otherwise
        """
        if not self._transition_manager:
            return True  # Allow all transitions if no transition manager

        current_state = self._current_state_data.current_state
        return self._transition_manager.can_transition(current_state, target_state)

    def get_state_data(self) -> GameStateData:
        """Get the complete current state data."""
        return self._current_state_data

    async def set_state_data(self, state_data: GameStateData) -> bool:
        """
        Set the complete state data.

        Args:
            state_data: New state data to set

        Returns:
            True if successful, False otherwise
        """
        try:
            # Validate new state data if validator available
            if self._validator:
                # Convert to dict for validation
                from dataclasses import asdict

                state_dict = asdict(state_data)
                validation_result = await self._validator.validate_state(state_dict)

                if not validation_result.is_valid:
                    logger.error(
                        f"Cannot set invalid state data: "
                        f"{len(validation_result.issues)} validation issues"
                    )
                    return False

            # Update current state data
            old_state = self._current_state_data.current_state
            self._current_state_data = state_data
            new_state = state_data.current_state

            # Add to history if tracking enabled
            if self._history_manager and self._history_tracking_enabled:
                await self._history_manager.add_entry(
                    state_data, {"event": "state_data_update", "timestamp": time.time()}
                )

            # Notify listeners if state changed
            if old_state != new_state:
                await self._notify_state_change_listeners(old_state, new_state)

            logger.debug("State data updated successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to set state data: {e}")
            return False

    async def save_state(
        self, slot_name: str, metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Save current game state to specified slot.

        Args:
            slot_name: Name of the save slot
            metadata: Optional metadata to include with save

        Returns:
            True if save successful, False otherwise
        """
        if not self._is_initialized:
            logger.error("Cannot save - state manager not initialized")
            return False

        if self._is_saving:
            logger.warning("Save operation already in progress")
            return False

        self._is_saving = True
        start_time = time.perf_counter()

        try:
            # Update save metadata
            self._current_state_data.save_count += 1
            self._current_state_data.last_save_time = time.time()
            self._current_state_data.update_modified_timestamp()

            # Serialize state data
            if self._serializer:
                from dataclasses import asdict

                state_dict = asdict(self._current_state_data)
                serialized_data = await self._serializer.serialize(
                    state_dict, SerializationFormat.COMPRESSED_JSON
                )
            else:
                # Fallback to basic serialization
                import json
                from dataclasses import asdict

                state_dict = asdict(self._current_state_data)
                serialized_data = json.dumps(state_dict).encode("utf-8")

            # Save using persistence manager
            if self._persistence:
                save_metadata = {
                    "save_timestamp": time.time(),
                    "game_version": "1.0.0",
                    "state_version": self._current_state_data.version,
                    **(metadata or {}),
                }

                success = await self._persistence.save(
                    slot_name, serialized_data, save_metadata
                )

                if not success:
                    logger.error(
                        f"Persistence layer failed to save to slot " f"'{slot_name}'"
                    )
                    return False

            # Create snapshot if snapshot manager available
            if self._snapshot_manager:
                try:
                    snapshot_id = await self._snapshot_manager.create_snapshot(
                        f"save_{slot_name}_{int(time.time())}",
                        self._current_state_data,
                        {"save_slot": slot_name, "auto_snapshot": True},
                    )
                    logger.debug(f"Created snapshot {snapshot_id} for save")
                except Exception as e:
                    logger.warning(f"Failed to create snapshot: {e}")

            # Update statistics
            save_time = (time.perf_counter() - start_time) * 1000
            self._save_count += 1
            self._operation_count += 1
            self._total_operation_time += save_time

            # Emit successful save event
            if self._event_bus:
                success_event = create_save_event(
                    slot_name=slot_name,
                    success=True,
                    save_time_ms=save_time,
                    file_size_bytes=len(serialized_data),
                )
                await self._event_bus.emit(success_event)

            logger.info(f"State saved to slot '{slot_name}' in {save_time:.2f}ms")
            return True

        except Exception as e:
            save_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Save operation failed after {save_time:.2f}ms: {e}")

            # Emit failed save event
            if self._event_bus:
                failed_event = create_save_event(
                    slot_name=slot_name,
                    success=False,
                    save_time_ms=save_time,
                    file_size_bytes=0,
                    error_message=str(e),
                )
                await self._event_bus.emit(failed_event)

            return False

        finally:
            self._is_saving = False

    async def load_state(self, slot_name: str) -> bool:
        """
        Load game state from specified slot.

        Args:
            slot_name: Name of the save slot to load

        Returns:
            True if load successful, False otherwise
        """
        if not self._is_initialized:
            logger.error("Cannot load - state manager not initialized")
            return False

        if self._is_loading:
            logger.warning("Load operation already in progress")
            return False

        self._is_loading = True
        start_time = time.perf_counter()

        try:
            # Load using persistence manager
            if not self._persistence:
                logger.error("No persistence manager available")
                return False

            serialized_data = await self._persistence.load(slot_name)
            if serialized_data is None:
                logger.error(f"No save data found in slot '{slot_name}'")
                return False

            # Deserialize state data
            if self._serializer:
                # Auto-detect format
                format_type = self._serializer.detect_format(serialized_data)
                state_dict = await self._serializer.deserialize(
                    serialized_data, format_type
                )
            else:
                # Fallback to basic deserialization
                import json

                state_dict = json.loads(serialized_data.decode("utf-8"))

            # Convert dict back to GameStateData
            loaded_state_data = self._dict_to_game_state_data(state_dict)

            # Validate loaded state if validator available
            if self._validator:
                validation_result = await self._validator.validate_state(state_dict)
                if not validation_result.is_valid:
                    logger.error(
                        f"Loaded state validation failed: "
                        f"{len(validation_result.issues)} issues"
                    )
                    return False

            # Store old state for transition notification
            old_state = self._current_state_data.current_state

            # Set loaded state data
            self._current_state_data = loaded_state_data
            new_state = loaded_state_data.current_state

            # Update transition manager state if available
            if self._transition_manager:
                # Force set the current state in transition manager
                await self._transition_manager.initialize(new_state)

            # Add to history if tracking enabled
            if self._history_manager and self._history_tracking_enabled:
                await self._history_manager.add_entry(
                    loaded_state_data,
                    {
                        "event": "state_load",
                        "slot_name": slot_name,
                        "timestamp": time.time(),
                    },
                )

            # Notify listeners of state change
            if old_state != new_state:
                await self._notify_state_change_listeners(old_state, new_state)

            # Update statistics
            load_time = (time.perf_counter() - start_time) * 1000
            self._load_count += 1
            self._operation_count += 1
            self._total_operation_time += load_time

            # Emit successful load event
            if self._event_bus:
                success_event = create_load_event(
                    slot_name=slot_name,
                    success=True,
                    load_time_ms=load_time,
                    state_version=loaded_state_data.version,
                )
                await self._event_bus.emit(success_event)

            logger.info(f"State loaded from slot '{slot_name}' in {load_time:.2f}ms")
            return True

        except Exception as e:
            load_time = (time.perf_counter() - start_time) * 1000
            logger.error(f"Load operation failed after {load_time:.2f}ms: {e}")

            # Emit failed load event
            if self._event_bus:
                failed_event = create_load_event(
                    slot_name=slot_name,
                    success=False,
                    load_time_ms=load_time,
                    state_version="1.0.0",
                    error_message=str(e),
                )
                await self._event_bus.emit(failed_event)

            return False

        finally:
            self._is_loading = False

    async def delete_save(self, slot_name: str) -> bool:
        """
        Delete a saved state.

        Args:
            slot_name: Name of the save slot to delete

        Returns:
            True if deletion successful, False otherwise
        """
        try:
            if not self._persistence:
                logger.error("No persistence manager available")
                return False

            success = await self._persistence.delete(slot_name)

            if success:
                logger.info(f"Save slot '{slot_name}' deleted successfully")
            else:
                logger.warning(f"Save slot '{slot_name}' not found or deletion failed")

            return success

        except Exception as e:
            logger.error(f"Failed to delete save slot '{slot_name}': {e}")
            return False

    async def list_saves(self) -> List[Dict[str, Any]]:
        """
        List all available save slots.

        Returns:
            List of save slot information dictionaries
        """
        try:
            if not self._persistence:
                logger.error("No persistence manager available")
                return []

            saves = await self._persistence.list_saves()
            logger.debug(f"Listed {len(saves)} save slots")
            return [save.to_dict() for save in saves]

        except Exception as e:
            logger.error(f"Failed to list saves: {e}")
            return []

    async def validate_current_state(self) -> ValidationResult:
        """
        Validate the integrity of current state.

        Returns:
            ValidationResult with details
        """
        try:
            if not self._validator:
                # Return success if no validator available
                return ValidationResult(is_valid=True, validation_time_ms=0.0)

            # Convert current state to dict for validation
            from dataclasses import asdict

            state_dict = asdict(self._current_state_data)

            validation_result = await self._validator.validate_state(state_dict)

            # Emit validation event if event bus available
            if self._event_bus:
                validation_event = StateValidationEvent(
                    validation_result=validation_result,
                    state=self._current_state_data.current_state,
                    validation_type="integrity",
                )
                await self._event_bus.emit(validation_event)

            return validation_result

        except Exception as e:
            logger.error(f"State validation failed: {e}")
            from ..models.validation_result import create_error_result

            return create_error_result(
                f"Validation error: {str(e)}", error_code="VALIDATION_ERROR"
            )

    def add_state_change_listener(
        self, listener: Callable[[GameState, GameState], None]
    ) -> str:
        """
        Add a state change listener.

        Args:
            listener: Function to call when state changes

        Returns:
            Listener ID for removal
        """
        listener_id = str(uuid.uuid4())
        self._state_listeners[listener_id] = listener
        logger.debug(f"Added state change listener: {listener_id}")
        return listener_id

    def remove_state_change_listener(self, listener_id: str) -> bool:
        """
        Remove a state change listener.

        Args:
            listener_id: ID of the listener to remove

        Returns:
            True if listener was removed, False otherwise
        """
        if listener_id in self._state_listeners:
            del self._state_listeners[listener_id]
            logger.debug(f"Removed state change listener: {listener_id}")
            return True
        return False

    def reset_to_default_state(self) -> None:
        """Reset the state manager to default state."""
        try:
            self._current_state_data = GameStateData()
            self._current_state_data.current_state = GameState.MENU

            # Reset transition manager if available
            if self._transition_manager:
                asyncio.create_task(self._transition_manager.initialize(GameState.MENU))

            logger.info("State manager reset to default state")

        except Exception as e:
            logger.error(f"Failed to reset to default state: {e}")

    def get_state_statistics(self) -> Dict[str, Any]:
        """
        Get performance and usage statistics.

        Returns:
            Dictionary containing statistics
        """
        avg_operation_time = (
            self._total_operation_time / self._operation_count
            if self._operation_count > 0
            else 0.0
        )

        stats = {
            "operation_count": self._operation_count,
            "save_count": self._save_count,
            "load_count": self._load_count,
            "transition_count": self._transition_count,
            "total_operation_time_ms": self._total_operation_time,
            "avg_operation_time_ms": avg_operation_time,
            "current_state": self._current_state_data.current_state.value,
            "is_initialized": self._is_initialized,
            "is_saving": self._is_saving,
            "is_loading": self._is_loading,
            "state_listeners_count": len(self._state_listeners),
            "auto_save_enabled": self._auto_save_enabled,
            "auto_validation_enabled": self._auto_validation_enabled,
            "history_tracking_enabled": self._history_tracking_enabled,
            "version": self.version,
        }

        # Add component statistics if available
        if self._transition_manager:
            stats["transition_manager"] = (
                self._transition_manager.get_transition_statistics()
            )

        if self._persistence:
            stats["persistence"] = self._persistence.get_persistence_statistics()

        if self._validator:
            stats["validator"] = self._validator.get_validation_statistics()

        if self._history_manager:
            stats["history"] = self._history_manager.get_history_statistics()

        if self._snapshot_manager:
            stats["snapshots"] = self._snapshot_manager.get_snapshot_statistics()

        if self._compression_manager:
            stats["compression"] = (
                self._compression_manager.get_compression_statistics()
            )

        return stats

    # Properties
    @property
    def is_initialized(self) -> bool:
        """Check if state manager is initialized."""
        return self._is_initialized

    @property
    def is_saving(self) -> bool:
        """Check if currently saving state."""
        return self._is_saving

    @property
    def is_loading(self) -> bool:
        """Check if currently loading state."""
        return self._is_loading

    @property
    def version(self) -> str:
        """Get the state manager version."""
        return "1.0.0"

    # Private helper methods
    async def _notify_state_change_listeners(
        self, old_state: GameState, new_state: GameState
    ) -> None:
        """Notify all state change listeners."""
        for listener_id, listener in self._state_listeners.items():
            try:
                listener(old_state, new_state)
            except Exception as e:
                logger.error(f"State listener {listener_id} failed: {e}")

    def _dict_to_game_state_data(self, state_dict: Dict[str, Any]) -> GameStateData:
        """Convert a dictionary back to GameStateData object."""
        # This is a simplified conversion - in a full implementation,
        # we would need to properly reconstruct all nested dataclass objects

        # Create base GameStateData
        game_state_data = GameStateData()

        # Update basic fields
        if "current_state" in state_dict:
            game_state_data.current_state = GameState(state_dict["current_state"])

        # Update other fields as needed
        for key, value in state_dict.items():
            if hasattr(game_state_data, key) and not key.startswith("_"):
                setattr(game_state_data, key, value)

        return game_state_data

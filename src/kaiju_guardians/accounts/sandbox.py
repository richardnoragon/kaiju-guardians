"""Sandbox Mode module for the Accounts system.

This module provides the SandboxManager class which enables safe testing
of developer and admin operations without affecting production data.
All changes made in sandbox mode are isolated and can be discarded.

Example:
    ```python
    from kaiju_guardians.accounts.sandbox import SandboxManager, SandboxConfig

    # Create sandbox manager
    sandbox = SandboxManager(
        production_data_dir=Path("data/accounts"),
        sandbox_data_dir=Path("data/accounts_sandbox"),
    )

    # Enter sandbox mode (copies production data to sandbox)
    await sandbox.enter_sandbox()

    # Make changes safely...
    # ...

    # Exit sandbox mode (deletes sandbox data)
    await sandbox.exit_sandbox(confirm=True)
    ```

Design Decision (UC-011):
    Developer console uses a **Hybrid Safety Approach** combining
    confirmation prompts for destructive commands AND sandbox-first default
    (console commands affect sandbox by default, require explicit flag for
    production changes).

Implementation Notes (2025-12-31):
    - Phase 10.1 of the accounts system implementation
    - Sandbox mode provides data isolation for safe testing
    - Supports both on-demand and automatic sandbox mode
    - Integrates with factory to redirect repository paths
    - UI indicator support via callback mechanism
"""

from __future__ import annotations

import asyncio
import json
import logging
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Protocol

if TYPE_CHECKING:
    from kaiju_guardians.accounts.config import AccountsConfig
    from kaiju_guardians.accounts.factory import AccountsFactory


logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time (Python 3.12+ compatible)."""
    return datetime.now(timezone.utc)


# ==============================================================================
# Enums
# ==============================================================================


class SandboxState(Enum):
    """State of the sandbox manager.

    Attributes:
        INACTIVE: Sandbox mode is not active (using production data)
        ACTIVATING: Currently copying data to sandbox
        ACTIVE: Sandbox mode is active (using sandbox data)
        DEACTIVATING: Currently cleaning up sandbox data
        ERROR: Sandbox is in error state
    """

    INACTIVE = auto()
    ACTIVATING = auto()
    ACTIVE = auto()
    DEACTIVATING = auto()
    ERROR = auto()


class SandboxOperation(Enum):
    """Types of sandbox operations for logging.

    Attributes:
        ENTER: Entering sandbox mode
        EXIT: Exiting sandbox mode
        RESET: Resetting sandbox data from production
        DISCARD: Discarding sandbox changes
        APPLY: Applying sandbox changes to production
        SYNC: Syncing specific files between sandbox and production
    """

    ENTER = auto()
    EXIT = auto()
    RESET = auto()
    DISCARD = auto()
    APPLY = auto()
    SYNC = auto()


# ==============================================================================
# Exceptions
# ==============================================================================


class SandboxError(Exception):
    """Base exception for sandbox operations."""

    pass


class SandboxAlreadyActiveError(SandboxError):
    """Raised when trying to enter sandbox mode while already active."""

    pass


class SandboxNotActiveError(SandboxError):
    """Raised when trying to exit sandbox mode while not active."""

    pass


class SandboxActivationError(SandboxError):
    """Raised when sandbox activation fails."""

    pass


class SandboxDeactivationError(SandboxError):
    """Raised when sandbox deactivation fails."""

    pass


class SandboxDataError(SandboxError):
    """Raised when there's an issue with sandbox data."""

    pass


class SandboxConfirmationRequiredError(SandboxError):
    """Raised when confirmation is required for a destructive operation."""

    def __init__(self, message: str, operation: SandboxOperation) -> None:
        """Initialize with message and operation type.

        Args:
            message: Description of what confirmation is needed for
            operation: The operation requiring confirmation
        """
        super().__init__(message)
        self.operation = operation


# ==============================================================================
# Protocols
# ==============================================================================


class SandboxStateCallback(Protocol):
    """Protocol for sandbox state change callbacks."""

    def __call__(self, state: SandboxState, metadata: dict[str, Any]) -> None:
        """Called when sandbox state changes.

        Args:
            state: The new sandbox state
            metadata: Additional information about the state change
        """
        ...


class SandboxIndicatorCallback(Protocol):
    """Protocol for UI sandbox indicator callbacks."""

    def __call__(self, is_active: bool, sandbox_path: Path | None) -> None:
        """Called when sandbox mode changes for UI updates.

        Args:
            is_active: Whether sandbox mode is currently active
            sandbox_path: Path to sandbox directory if active, None otherwise
        """
        ...


# ==============================================================================
# Data Classes
# ==============================================================================


@dataclass
class SandboxConfig:
    """Configuration for sandbox mode.

    Attributes:
        sandbox_data_dir: Path to sandbox data directory
        auto_copy_on_enter: Whether to copy production data when entering
        confirm_on_exit: Whether to require confirmation when exiting
        confirm_on_discard: Whether to require confirmation when discarding
        allow_apply_to_production: Whether applying sandbox changes is allowed
        max_sandbox_size_mb: Maximum sandbox directory size in MB
        cleanup_on_error: Whether to cleanup sandbox on error
        backup_before_apply: Whether to backup production before applying
    """

    sandbox_data_dir: Path = field(
        default_factory=lambda: Path("data/accounts_sandbox")
    )
    auto_copy_on_enter: bool = True
    confirm_on_exit: bool = True
    confirm_on_discard: bool = True
    allow_apply_to_production: bool = False  # Disabled by default for safety
    max_sandbox_size_mb: int = 100  # 100 MB default limit
    cleanup_on_error: bool = True
    backup_before_apply: bool = True

    def validate(self) -> None:
        """Validate the configuration.

        Raises:
            ValueError: If configuration values are invalid.
        """
        if self.max_sandbox_size_mb < 1:
            raise ValueError("max_sandbox_size_mb must be at least 1")


@dataclass
class SandboxMetadata:
    """Metadata about the current sandbox session.

    Attributes:
        sandbox_id: Unique identifier for this sandbox session
        created_at: When the sandbox was created
        last_modified: When sandbox data was last modified
        source_snapshot: Hash or timestamp of source data at creation
        files_copied: Number of files copied from production
        total_size_bytes: Total size of sandbox data in bytes
        operation_count: Number of operations performed in sandbox
        user_id: ID of user who created the sandbox (if known)
    """

    sandbox_id: str
    created_at: datetime
    last_modified: datetime
    source_snapshot: str
    files_copied: int = 0
    total_size_bytes: int = 0
    operation_count: int = 0
    user_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "sandbox_id": self.sandbox_id,
            "created_at": self.created_at.isoformat(),
            "last_modified": self.last_modified.isoformat(),
            "source_snapshot": self.source_snapshot,
            "files_copied": self.files_copied,
            "total_size_bytes": self.total_size_bytes,
            "operation_count": self.operation_count,
            "user_id": self.user_id,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "SandboxMetadata":
        """Create from dictionary."""
        return cls(
            sandbox_id=data["sandbox_id"],
            created_at=datetime.fromisoformat(data["created_at"]),
            last_modified=datetime.fromisoformat(data["last_modified"]),
            source_snapshot=data["source_snapshot"],
            files_copied=data.get("files_copied", 0),
            total_size_bytes=data.get("total_size_bytes", 0),
            operation_count=data.get("operation_count", 0),
            user_id=data.get("user_id"),
        )


@dataclass
class SandboxOperationResult:
    """Result of a sandbox operation.

    Attributes:
        success: Whether the operation succeeded
        operation: The type of operation performed
        message: Human-readable result message
        metadata: Additional operation-specific data
        duration_ms: Operation duration in milliseconds
        error: Error message if operation failed
    """

    success: bool
    operation: SandboxOperation
    message: str
    metadata: dict[str, Any] = field(default_factory=dict)
    duration_ms: float = 0.0
    error: str | None = None


@dataclass
class SandboxStatistics:
    """Statistics about sandbox usage.

    Attributes:
        total_enters: Total number of sandbox enters
        total_exits: Total number of sandbox exits
        total_discards: Total number of discards
        total_applies: Total number of applies to production
        current_size_bytes: Current sandbox size in bytes
        peak_size_bytes: Peak sandbox size observed
        current_file_count: Current number of files in sandbox
        last_activity: Timestamp of last sandbox activity
    """

    total_enters: int = 0
    total_exits: int = 0
    total_discards: int = 0
    total_applies: int = 0
    current_size_bytes: int = 0
    peak_size_bytes: int = 0
    current_file_count: int = 0
    last_activity: datetime | None = None


# ==============================================================================
# Sandbox Manager Class
# ==============================================================================


class SandboxManager:
    """Manager for sandbox mode operations.

    This class handles entering and exiting sandbox mode, which creates
    an isolated copy of account data for safe testing. All changes made
    in sandbox mode are isolated and can be discarded without affecting
    production data.

    Attributes:
        production_data_dir: Path to production data directory
        config: Sandbox configuration settings
        state: Current sandbox state
        metadata: Current sandbox session metadata

    Example:
        ```python
        sandbox = SandboxManager(Path("data/accounts"))

        # Enter sandbox mode
        await sandbox.enter_sandbox()
        assert sandbox.is_sandbox_mode()

        # Make changes...

        # Exit and discard changes
        await sandbox.exit_sandbox(confirm=True)
        ```
    """

    # Data files that are part of the accounts system
    ACCOUNT_DATA_FILES = [
        "users.json",
        "roles.json",
        "user_roles.json",
        "achievements.json",
        "user_achievements.json",
        "sessions.json",
        "feature_flags.json",
        "audit_log.json",
        "user_saves.json",
        "schema_version.json",
    ]

    METADATA_FILE = ".sandbox_metadata.json"

    def __init__(
        self,
        production_data_dir: Path,
        config: SandboxConfig | None = None,
    ) -> None:
        """Initialize the sandbox manager.

        Args:
            production_data_dir: Path to production data directory
            config: Sandbox configuration (uses defaults if None)
        """
        self.production_data_dir = Path(production_data_dir)
        self.config = config or SandboxConfig()

        # Validate config
        self.config.validate()

        # Internal state
        self._state = SandboxState.INACTIVE
        self._metadata: SandboxMetadata | None = None
        self._statistics = SandboxStatistics()
        self._state_callbacks: list[SandboxStateCallback] = []
        self._indicator_callbacks: list[SandboxIndicatorCallback] = []
        self._lock = asyncio.Lock()

        logger.debug(
            "SandboxManager initialized: production=%s, sandbox=%s",
            self.production_data_dir,
            self.config.sandbox_data_dir,
        )

    # ==========================================================================
    # Properties
    # ==========================================================================

    @property
    def state(self) -> SandboxState:
        """Get current sandbox state."""
        return self._state

    @property
    def metadata(self) -> SandboxMetadata | None:
        """Get current sandbox session metadata."""
        return self._metadata

    @property
    def statistics(self) -> SandboxStatistics:
        """Get sandbox usage statistics."""
        return self._statistics

    @property
    def sandbox_data_dir(self) -> Path:
        """Get sandbox data directory path."""
        return self.config.sandbox_data_dir

    def is_sandbox_mode(self) -> bool:
        """Check if sandbox mode is currently active.

        Returns:
            True if sandbox is active, False otherwise.
        """
        return self._state == SandboxState.ACTIVE

    def get_active_data_dir(self) -> Path:
        """Get the currently active data directory.

        Returns the sandbox directory if sandbox mode is active,
        otherwise returns the production directory.

        Returns:
            Path to the active data directory.
        """
        if self.is_sandbox_mode():
            return self.config.sandbox_data_dir
        return self.production_data_dir

    # ==========================================================================
    # Callback Management
    # ==========================================================================

    def add_state_callback(self, callback: SandboxStateCallback) -> None:
        """Add a callback for sandbox state changes.

        Args:
            callback: Function to call when state changes.
        """
        if callback not in self._state_callbacks:
            self._state_callbacks.append(callback)

    def remove_state_callback(self, callback: SandboxStateCallback) -> None:
        """Remove a state change callback.

        Args:
            callback: The callback to remove.
        """
        if callback in self._state_callbacks:
            self._state_callbacks.remove(callback)

    def add_indicator_callback(self, callback: SandboxIndicatorCallback) -> None:
        """Add a callback for UI indicator updates.

        Args:
            callback: Function to call when sandbox mode changes.
        """
        if callback not in self._indicator_callbacks:
            self._indicator_callbacks.append(callback)

    def remove_indicator_callback(self, callback: SandboxIndicatorCallback) -> None:
        """Remove an indicator callback.

        Args:
            callback: The callback to remove.
        """
        if callback in self._indicator_callbacks:
            self._indicator_callbacks.remove(callback)

    def _notify_state_change(self, metadata: dict[str, Any] | None = None) -> None:
        """Notify all callbacks of state change."""
        meta = metadata or {}
        for callback in self._state_callbacks:
            try:
                callback(self._state, meta)
            except Exception as e:
                logger.warning("State callback error: %s", e)

        # Notify indicator callbacks
        is_active = self.is_sandbox_mode()
        sandbox_path = self.config.sandbox_data_dir if is_active else None
        for callback in self._indicator_callbacks:
            try:
                callback(is_active, sandbox_path)
            except Exception as e:
                logger.warning("Indicator callback error: %s", e)

    # ==========================================================================
    # Core Operations
    # ==========================================================================

    async def enter_sandbox(
        self,
        *,
        copy_data: bool | None = None,
        user_id: str | None = None,
    ) -> SandboxOperationResult:
        """Enter sandbox mode.

        Creates an isolated sandbox environment for testing. If copy_data
        is True (or auto_copy_on_enter is enabled), copies production data
        to the sandbox directory.

        Args:
            copy_data: Whether to copy production data (uses config default if None)
            user_id: Optional user ID for tracking who created the sandbox

        Returns:
            Result of the operation.

        Raises:
            SandboxAlreadyActiveError: If sandbox is already active.
            SandboxActivationError: If activation fails.
        """
        async with self._lock:
            start_time = _utcnow()

            if self._state == SandboxState.ACTIVE:
                raise SandboxAlreadyActiveError(
                    "Sandbox mode is already active. Exit first before re-entering."
                )

            if self._state == SandboxState.ACTIVATING:
                raise SandboxActivationError("Sandbox activation already in progress.")

            try:
                self._state = SandboxState.ACTIVATING
                self._notify_state_change({"operation": "enter_starting"})

                # Determine whether to copy data
                should_copy = (
                    copy_data
                    if copy_data is not None
                    else self.config.auto_copy_on_enter
                )

                # Create sandbox directory
                self.config.sandbox_data_dir.mkdir(parents=True, exist_ok=True)

                files_copied = 0
                total_size = 0

                if should_copy:
                    # Copy production data to sandbox
                    files_copied, total_size = await self._copy_production_to_sandbox()

                # Generate sandbox metadata
                import uuid

                sandbox_id = str(uuid.uuid4())
                now = _utcnow()

                self._metadata = SandboxMetadata(
                    sandbox_id=sandbox_id,
                    created_at=now,
                    last_modified=now,
                    source_snapshot=self._get_production_snapshot(),
                    files_copied=files_copied,
                    total_size_bytes=total_size,
                    operation_count=0,
                    user_id=user_id,
                )

                # Save metadata to sandbox directory
                await self._save_metadata()

                # Update state and statistics
                self._state = SandboxState.ACTIVE
                self._statistics.total_enters += 1
                self._statistics.current_size_bytes = total_size
                self._statistics.current_file_count = files_copied
                self._statistics.last_activity = now

                if total_size > self._statistics.peak_size_bytes:
                    self._statistics.peak_size_bytes = total_size

                end_time = _utcnow()
                duration_ms = (end_time - start_time).total_seconds() * 1000

                self._notify_state_change(
                    {
                        "operation": "enter_complete",
                        "sandbox_id": sandbox_id,
                        "files_copied": files_copied,
                    }
                )

                logger.info(
                    "Entered sandbox mode: id=%s, files=%d, size=%d bytes",
                    sandbox_id,
                    files_copied,
                    total_size,
                )

                return SandboxOperationResult(
                    success=True,
                    operation=SandboxOperation.ENTER,
                    message=f"Sandbox mode activated (ID: {sandbox_id[:8]}...)",
                    metadata={
                        "sandbox_id": sandbox_id,
                        "files_copied": files_copied,
                        "total_size_bytes": total_size,
                        "copied_data": should_copy,
                    },
                    duration_ms=duration_ms,
                )

            except SandboxError:
                raise
            except Exception as e:
                self._state = SandboxState.ERROR
                self._notify_state_change(
                    {"operation": "enter_failed", "error": str(e)}
                )

                if self.config.cleanup_on_error:
                    await self._cleanup_sandbox()

                logger.error("Failed to enter sandbox mode: %s", e)
                raise SandboxActivationError(f"Failed to enter sandbox: {e}") from e

    async def exit_sandbox(
        self,
        *,
        confirm: bool = False,
        discard_changes: bool = True,
    ) -> SandboxOperationResult:
        """Exit sandbox mode.

        Exits sandbox mode and optionally discards all changes. By default,
        all changes are discarded and the sandbox directory is cleaned up.

        Args:
            confirm: Must be True to confirm the operation (if required by config)
            discard_changes: Whether to discard sandbox changes (default True)

        Returns:
            Result of the operation.

        Raises:
            SandboxNotActiveError: If sandbox is not active.
            SandboxConfirmationRequiredError: If confirmation is required but not given.
            SandboxDeactivationError: If deactivation fails.
        """
        async with self._lock:
            start_time = _utcnow()

            if self._state != SandboxState.ACTIVE:
                raise SandboxNotActiveError(
                    "Sandbox mode is not active. Nothing to exit."
                )

            # Check if confirmation is required
            if self.config.confirm_on_exit and not confirm:
                raise SandboxConfirmationRequiredError(
                    "Confirmation required to exit sandbox mode. "
                    "Set confirm=True to proceed.",
                    SandboxOperation.EXIT,
                )

            try:
                self._state = SandboxState.DEACTIVATING
                self._notify_state_change({"operation": "exit_starting"})

                sandbox_id = self._metadata.sandbox_id if self._metadata else "unknown"

                if discard_changes:
                    # Clean up sandbox directory
                    await self._cleanup_sandbox()

                # Update state and statistics
                self._state = SandboxState.INACTIVE
                self._metadata = None
                self._statistics.total_exits += 1
                self._statistics.current_size_bytes = 0
                self._statistics.current_file_count = 0
                self._statistics.last_activity = _utcnow()

                if discard_changes:
                    self._statistics.total_discards += 1

                end_time = _utcnow()
                duration_ms = (end_time - start_time).total_seconds() * 1000

                self._notify_state_change(
                    {
                        "operation": "exit_complete",
                        "sandbox_id": sandbox_id,
                        "discarded": discard_changes,
                    }
                )

                logger.info(
                    "Exited sandbox mode: id=%s, discarded=%s",
                    sandbox_id,
                    discard_changes,
                )

                return SandboxOperationResult(
                    success=True,
                    operation=SandboxOperation.EXIT,
                    message="Sandbox mode deactivated",
                    metadata={
                        "sandbox_id": sandbox_id,
                        "discarded_changes": discard_changes,
                    },
                    duration_ms=duration_ms,
                )

            except SandboxError:
                raise
            except Exception as e:
                self._state = SandboxState.ERROR
                self._notify_state_change({"operation": "exit_failed", "error": str(e)})
                logger.error("Failed to exit sandbox mode: %s", e)
                raise SandboxDeactivationError(f"Failed to exit sandbox: {e}") from e

    async def reset_sandbox(self, *, confirm: bool = False) -> SandboxOperationResult:
        """Reset sandbox to match production data.

        Re-copies all production data to the sandbox, discarding any
        changes made in the current sandbox session.

        Args:
            confirm: Must be True to confirm the operation.

        Returns:
            Result of the operation.

        Raises:
            SandboxNotActiveError: If sandbox is not active.
            SandboxConfirmationRequiredError: If confirmation not given.
            SandboxDataError: If reset fails.
        """
        async with self._lock:
            start_time = _utcnow()

            if self._state != SandboxState.ACTIVE:
                raise SandboxNotActiveError(
                    "Sandbox mode is not active. Nothing to reset."
                )

            if self.config.confirm_on_discard and not confirm:
                raise SandboxConfirmationRequiredError(
                    "Confirmation required to reset sandbox data. "
                    "Set confirm=True to proceed.",
                    SandboxOperation.RESET,
                )

            try:
                # Clear existing sandbox data
                await self._cleanup_sandbox_files()

                # Re-copy production data
                files_copied, total_size = await self._copy_production_to_sandbox()

                # Update metadata
                if self._metadata:
                    self._metadata.last_modified = _utcnow()
                    self._metadata.source_snapshot = self._get_production_snapshot()
                    self._metadata.files_copied = files_copied
                    self._metadata.total_size_bytes = total_size
                    self._metadata.operation_count += 1
                    await self._save_metadata()

                # Update statistics
                self._statistics.current_size_bytes = total_size
                self._statistics.current_file_count = files_copied
                self._statistics.last_activity = _utcnow()

                end_time = _utcnow()
                duration_ms = (end_time - start_time).total_seconds() * 1000

                logger.info("Sandbox reset complete: files=%d", files_copied)

                return SandboxOperationResult(
                    success=True,
                    operation=SandboxOperation.RESET,
                    message="Sandbox data reset to production state",
                    metadata={
                        "files_copied": files_copied,
                        "total_size_bytes": total_size,
                    },
                    duration_ms=duration_ms,
                )

            except Exception as e:
                logger.error("Failed to reset sandbox: %s", e)
                raise SandboxDataError(f"Failed to reset sandbox: {e}") from e

    async def apply_to_production(
        self, *, confirm: bool = False
    ) -> SandboxOperationResult:
        """Apply sandbox changes to production.

        WARNING: This overwrites production data with sandbox data.
        This operation is disabled by default in SandboxConfig.

        Args:
            confirm: Must be True to confirm this destructive operation.

        Returns:
            Result of the operation.

        Raises:
            SandboxNotActiveError: If sandbox is not active.
            SandboxConfirmationRequiredError: If confirmation not given.
            SandboxError: If apply is not allowed or fails.
        """
        async with self._lock:
            start_time = _utcnow()

            if self._state != SandboxState.ACTIVE:
                raise SandboxNotActiveError(
                    "Sandbox mode is not active. Nothing to apply."
                )

            if not self.config.allow_apply_to_production:
                raise SandboxError(
                    "Applying sandbox changes to production is disabled. "
                    "Set allow_apply_to_production=True in config to enable."
                )

            if not confirm:
                raise SandboxConfirmationRequiredError(
                    "WARNING: This will overwrite production data with sandbox data. "
                    "Set confirm=True to proceed.",
                    SandboxOperation.APPLY,
                )

            try:
                backup_path = None

                # Create backup of production data if configured
                if self.config.backup_before_apply:
                    backup_path = await self._backup_production()

                # Copy sandbox data to production
                files_copied, total_size = await self._copy_sandbox_to_production()

                # Update statistics
                self._statistics.total_applies += 1
                self._statistics.last_activity = _utcnow()

                if self._metadata:
                    self._metadata.operation_count += 1
                    await self._save_metadata()

                end_time = _utcnow()
                duration_ms = (end_time - start_time).total_seconds() * 1000

                logger.warning(
                    "Applied sandbox changes to production: files=%d",
                    files_copied,
                )

                return SandboxOperationResult(
                    success=True,
                    operation=SandboxOperation.APPLY,
                    message="Sandbox changes applied to production",
                    metadata={
                        "files_copied": files_copied,
                        "total_size_bytes": total_size,
                        "backup_path": str(backup_path) if backup_path else None,
                    },
                    duration_ms=duration_ms,
                )

            except SandboxError:
                raise
            except Exception as e:
                logger.error("Failed to apply sandbox to production: %s", e)
                raise SandboxDataError(f"Failed to apply sandbox changes: {e}") from e

    # ==========================================================================
    # Helper Methods
    # ==========================================================================

    async def get_sandbox_info(self) -> dict[str, Any]:
        """Get information about the current sandbox state.

        Returns:
            Dictionary with sandbox state information.
        """
        info: dict[str, Any] = {
            "state": self._state.name,
            "is_active": self.is_sandbox_mode(),
            "production_data_dir": str(self.production_data_dir),
            "sandbox_data_dir": str(self.config.sandbox_data_dir),
            "active_data_dir": str(self.get_active_data_dir()),
        }

        if self._metadata:
            info["metadata"] = self._metadata.to_dict()

        info["statistics"] = {
            "total_enters": self._statistics.total_enters,
            "total_exits": self._statistics.total_exits,
            "total_discards": self._statistics.total_discards,
            "total_applies": self._statistics.total_applies,
            "current_size_bytes": self._statistics.current_size_bytes,
            "current_file_count": self._statistics.current_file_count,
        }

        return info

    def get_file_path(self, filename: str) -> Path:
        """Get the path to a data file in the active directory.

        This method helps redirect file access to sandbox when active.

        Args:
            filename: Name of the data file.

        Returns:
            Full path to the file in the active data directory.
        """
        return self.get_active_data_dir() / filename

    async def record_operation(self) -> None:
        """Record that an operation was performed in sandbox.

        Call this when any data modification happens in sandbox mode
        to track operation count.
        """
        if self._metadata:
            self._metadata.operation_count += 1
            self._metadata.last_modified = _utcnow()
            self._statistics.last_activity = _utcnow()

    # ==========================================================================
    # Private Methods
    # ==========================================================================

    async def _copy_production_to_sandbox(self) -> tuple[int, int]:
        """Copy production data files to sandbox.

        Returns:
            Tuple of (files_copied, total_size_bytes).
        """
        files_copied = 0
        total_size = 0

        for filename in self.ACCOUNT_DATA_FILES:
            source = self.production_data_dir / filename
            dest = self.config.sandbox_data_dir / filename

            if source.exists():
                # Copy file
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, dest)

                file_size = dest.stat().st_size
                files_copied += 1
                total_size += file_size

                logger.debug("Copied %s to sandbox (%d bytes)", filename, file_size)

        return files_copied, total_size

    async def _copy_sandbox_to_production(self) -> tuple[int, int]:
        """Copy sandbox data files to production.

        Returns:
            Tuple of (files_copied, total_size_bytes).
        """
        files_copied = 0
        total_size = 0

        for filename in self.ACCOUNT_DATA_FILES:
            source = self.config.sandbox_data_dir / filename
            dest = self.production_data_dir / filename

            if source.exists():
                # Copy file
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, dest)

                file_size = dest.stat().st_size
                files_copied += 1
                total_size += file_size

                logger.debug("Copied %s to production (%d bytes)", filename, file_size)

        return files_copied, total_size

    async def _cleanup_sandbox(self) -> None:
        """Clean up the entire sandbox directory."""
        if self.config.sandbox_data_dir.exists():
            shutil.rmtree(self.config.sandbox_data_dir)
            logger.debug("Sandbox directory removed: %s", self.config.sandbox_data_dir)

    async def _cleanup_sandbox_files(self) -> None:
        """Clean up only sandbox data files (not the directory)."""
        for filename in self.ACCOUNT_DATA_FILES:
            filepath = self.config.sandbox_data_dir / filename
            if filepath.exists():
                filepath.unlink()
                logger.debug("Removed sandbox file: %s", filename)

        # Also remove metadata file
        metadata_path = self.config.sandbox_data_dir / self.METADATA_FILE
        if metadata_path.exists():
            metadata_path.unlink()

    async def _backup_production(self) -> Path:
        """Create a backup of production data.

        Returns:
            Path to the backup directory.
        """
        timestamp = _utcnow().strftime("%Y%m%d_%H%M%S")
        backup_dir = self.production_data_dir.parent / f"accounts_backup_{timestamp}"
        backup_dir.mkdir(parents=True, exist_ok=True)

        for filename in self.ACCOUNT_DATA_FILES:
            source = self.production_data_dir / filename
            if source.exists():
                shutil.copy2(source, backup_dir / filename)

        logger.info("Production backup created: %s", backup_dir)
        return backup_dir

    def _get_production_snapshot(self) -> str:
        """Get a snapshot identifier for production data.

        Returns a hash-like identifier representing the current state
        of production data.

        Returns:
            Snapshot identifier string.
        """
        # Simple implementation using modification times
        times = []
        for filename in self.ACCOUNT_DATA_FILES:
            filepath = self.production_data_dir / filename
            if filepath.exists():
                times.append(filepath.stat().st_mtime)

        if times:
            import hashlib

            data = str(sorted(times)).encode()
            return hashlib.md5(data).hexdigest()[:16]
        return "empty"

    async def _save_metadata(self) -> None:
        """Save sandbox metadata to file."""
        if self._metadata:
            metadata_path = self.config.sandbox_data_dir / self.METADATA_FILE
            with metadata_path.open("w", encoding="utf-8") as f:
                json.dump(self._metadata.to_dict(), f, indent=2)

    async def _load_metadata(self) -> SandboxMetadata | None:
        """Load sandbox metadata from file.

        Returns:
            Loaded metadata or None if not found.
        """
        metadata_path = self.config.sandbox_data_dir / self.METADATA_FILE
        if metadata_path.exists():
            with metadata_path.open("r", encoding="utf-8") as f:
                data = json.load(f)
                return SandboxMetadata.from_dict(data)
        return None


# ==============================================================================
# Factory Functions
# ==============================================================================


def create_sandbox_manager(
    production_data_dir: Path | str,
    config: SandboxConfig | None = None,
) -> SandboxManager:
    """Create a SandboxManager instance.

    Args:
        production_data_dir: Path to production data directory.
        config: Optional sandbox configuration.

    Returns:
        Configured SandboxManager instance.
    """
    return SandboxManager(
        production_data_dir=Path(production_data_dir),
        config=config,
    )


def create_sandbox_config(
    sandbox_data_dir: Path | str | None = None,
    **kwargs: Any,
) -> SandboxConfig:
    """Create a SandboxConfig with custom settings.

    Args:
        sandbox_data_dir: Optional custom sandbox directory.
        **kwargs: Additional config parameters.

    Returns:
        Configured SandboxConfig instance.
    """
    if sandbox_data_dir:
        kwargs["sandbox_data_dir"] = Path(sandbox_data_dir)
    return SandboxConfig(**kwargs)

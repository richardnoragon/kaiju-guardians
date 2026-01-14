"""Save system integration with user accounts.

This module provides the integration layer between the save system and the
accounts system, implementing hybrid save mapping with global slots and
ownership tracking as specified in UC-001 and UC-012.

Features:
- Global save slots (3 by default) shared across all accounts
- Ownership tracking via user_saves.json mapping file
- Ownership validation on save/load operations
- Orphaned save handling when users are deleted
- Save slot UI with ownership display

Design Decision:
    Hybrid Mapping with Global Slots + Ownership:
    - Save files remain in their current location
    - A `user_saves.json` mapping table links saves to user accounts
    - 3 global save slots are shared, each showing which account owns it

Example:
    ```python
    from kaiju_guardians.accounts.integration import (
        SaveAccountsIntegration,
        create_save_accounts_integration,
    )

    # Create integration
    integration = create_save_accounts_integration(
        saves_mapping_path=Path("data/accounts/user_saves.json"),
        save_manager=save_manager,
    )

    # Initialize
    await integration.initialize()

    # Get saves for a user
    user_saves = await integration.get_user_saves(user_id)

    # Check ownership before loading
    if await integration.can_load_save(user_id, slot_id):
        result = await save_manager.load_game(slot_id)

    # Save with ownership tracking
    result = await integration.save_game_for_user(user_id, slot_id, data)
    ```

Implementation Notes (2025-12-31):
    - Phase 8.4 of the accounts system implementation
    - Implements hybrid mapping pattern from fleeting_notes.md PA-001
    - Provides non-invasive integration with existing save system
    - Supports orphaned save recovery and cleanup
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Optional

if TYPE_CHECKING:
    from kaiju_guardians.accounts.repositories import IUserRepository
    from kaiju_guardians.accounts.services import AuditService
    from kaiju_guardians.save_system import ISaveData, ISaveManager, SaveMetadata

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    """Get current UTC time (Python 3.12+ compatible)."""
    return datetime.now(timezone.utc)


# ==============================================================================
# Enums
# ==============================================================================


class SaveOwnershipStatus(Enum):
    """Status of save slot ownership validation.

    Attributes:
        OWNED: User owns this save slot
        EMPTY: Slot is empty, available for any user
        ORPHANED: Original owner was deleted, can be claimed
        OTHER_USER: Another user owns this slot
        LOCKED: Slot is locked and cannot be modified
    """

    OWNED = "owned"
    EMPTY = "empty"
    ORPHANED = "orphaned"
    OTHER_USER = "other_user"
    LOCKED = "locked"


class SaveOperationType(Enum):
    """Types of save operations for audit logging.

    Attributes:
        SAVE: Normal save operation
        LOAD: Load operation
        DELETE: Delete save operation
        CLAIM: Claiming an orphaned save
        TRANSFER: Transferring ownership
        LOCK: Locking a save slot
        UNLOCK: Unlocking a save slot
    """

    SAVE = "save"
    LOAD = "load"
    DELETE = "delete"
    CLAIM = "claim"
    TRANSFER = "transfer"
    LOCK = "lock"
    UNLOCK = "unlock"


# ==============================================================================
# Exceptions
# ==============================================================================


class SaveIntegrationError(Exception):
    """Base exception for save integration errors."""

    pass


class SaveOwnershipError(SaveIntegrationError):
    """Raised when save ownership validation fails."""

    def __init__(
        self,
        message: str,
        slot_id: int,
        user_id: str,
        owner_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.slot_id = slot_id
        self.user_id = user_id
        self.owner_id = owner_id


class SaveSlotLockedError(SaveIntegrationError):
    """Raised when attempting to modify a locked save slot."""

    def __init__(self, slot_id: int) -> None:
        super().__init__(f"Save slot {slot_id} is locked")
        self.slot_id = slot_id


class SaveMappingNotFoundError(SaveIntegrationError):
    """Raised when user_saves.json mapping file is not found."""

    def __init__(self, path: Path) -> None:
        super().__init__(f"Save mapping file not found: {path}")
        self.path = path


class InvalidSlotIdError(SaveIntegrationError):
    """Raised when an invalid slot ID is provided."""

    def __init__(self, slot_id: int, max_slots: int) -> None:
        super().__init__(
            f"Invalid slot ID: {slot_id}. Must be between 1 and {max_slots}"
        )
        self.slot_id = slot_id
        self.max_slots = max_slots


# ==============================================================================
# Data Classes
# ==============================================================================


@dataclass
class SaveSlotMapping:
    """Mapping between a save slot and its owner.

    Attributes:
        slot_id: The save slot identifier (1-based)
        owner_id: UUID of the owning user account, None if empty
        owner_username: Username for display purposes
        created_at: When the save was first created
        updated_at: When the save was last updated
        is_locked: Whether the slot is locked for editing
    """

    slot_id: int
    owner_id: str | None = None
    owner_username: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    is_locked: bool = False

    def is_empty(self) -> bool:
        """Check if the slot is empty (no owner)."""
        return self.owner_id is None

    def is_owned_by(self, user_id: str) -> bool:
        """Check if the slot is owned by the given user."""
        return self.owner_id == user_id

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "slot_id": self.slot_id,
            "owner_id": self.owner_id,
            "owner_username": self.owner_username,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "is_locked": self.is_locked,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SaveSlotMapping:
        """Create from dictionary."""
        created_at = None
        if data.get("created_at"):
            created_at = datetime.fromisoformat(data["created_at"])

        updated_at = None
        if data.get("updated_at"):
            updated_at = datetime.fromisoformat(data["updated_at"])

        return cls(
            slot_id=data["slot_id"],
            owner_id=data.get("owner_id"),
            owner_username=data.get("owner_username"),
            created_at=created_at,
            updated_at=updated_at,
            is_locked=data.get("is_locked", False),
        )


@dataclass
class OrphanedSave:
    """Information about a save whose owner was deleted.

    Attributes:
        slot_id: The save slot identifier
        former_owner_id: UUID of the deleted user
        former_owner_username: Username of the deleted user
        orphaned_at: When the save became orphaned
    """

    slot_id: int
    former_owner_id: str
    former_owner_username: str | None = None
    orphaned_at: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "slot_id": self.slot_id,
            "former_owner_id": self.former_owner_id,
            "former_owner_username": self.former_owner_username,
            "orphaned_at": self.orphaned_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> OrphanedSave:
        """Create from dictionary."""
        orphaned_at = _utcnow()
        if data.get("orphaned_at"):
            orphaned_at = datetime.fromisoformat(data["orphaned_at"])

        return cls(
            slot_id=data["slot_id"],
            former_owner_id=data["former_owner_id"],
            former_owner_username=data.get("former_owner_username"),
            orphaned_at=orphaned_at,
        )


@dataclass
class SaveMappingMetadata:
    """Metadata for the save mapping system.

    Attributes:
        max_global_slots: Maximum number of global save slots
        allow_orphaned_access: Whether orphaned saves can be claimed
        last_cleanup: Last time orphaned saves were cleaned up
    """

    max_global_slots: int = 3
    allow_orphaned_access: bool = True
    last_cleanup: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "max_global_slots": self.max_global_slots,
            "allow_orphaned_access": self.allow_orphaned_access,
            "last_cleanup": (
                self.last_cleanup.isoformat() if self.last_cleanup else None
            ),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> SaveMappingMetadata:
        """Create from dictionary."""
        last_cleanup = None
        if data.get("last_cleanup"):
            last_cleanup = datetime.fromisoformat(data["last_cleanup"])

        return cls(
            max_global_slots=data.get("max_global_slots", 3),
            allow_orphaned_access=data.get("allow_orphaned_access", True),
            last_cleanup=last_cleanup,
        )


@dataclass
class UserSaveInfo:
    """Information about a user's save slot.

    This combines slot mapping with save metadata for display.

    Attributes:
        slot_id: The save slot identifier
        ownership_status: Current ownership status
        owner_username: Username of the owner (if any)
        is_current_user: Whether the current user owns this slot
        save_metadata: Metadata from the actual save file
        can_load: Whether the user can load this save
        can_save: Whether the user can save to this slot
        can_delete: Whether the user can delete this save
    """

    slot_id: int
    ownership_status: SaveOwnershipStatus
    owner_username: str | None = None
    is_current_user: bool = False
    save_metadata: SaveMetadata | None = None
    can_load: bool = False
    can_save: bool = False
    can_delete: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary."""
        return {
            "slot_id": self.slot_id,
            "ownership_status": self.ownership_status.value,
            "owner_username": self.owner_username,
            "is_current_user": self.is_current_user,
            "save_metadata": (
                self.save_metadata.to_dict() if self.save_metadata else None
            ),
            "can_load": self.can_load,
            "can_save": self.can_save,
            "can_delete": self.can_delete,
        }


@dataclass
class SaveOperationResult:
    """Result of a save operation.

    Attributes:
        success: Whether the operation succeeded
        slot_id: The affected slot ID
        operation: Type of operation performed
        message: Human-readable result message
        error: Error message if failed
        ownership_changed: Whether ownership changed
        previous_owner_id: Previous owner (if ownership changed)
    """

    success: bool
    slot_id: int
    operation: SaveOperationType
    message: str = ""
    error: str | None = None
    ownership_changed: bool = False
    previous_owner_id: str | None = None


@dataclass
class SaveIntegrationConfig:
    """Configuration for save accounts integration.

    Attributes:
        mapping_path: Path to user_saves.json file
        max_global_slots: Maximum number of global save slots
        allow_orphaned_access: Whether orphaned saves can be claimed
        auto_claim_orphaned: Automatically claim orphaned saves on load
        require_ownership_for_load: Require ownership to load saves
        require_ownership_for_save: Require ownership or empty to save
        require_ownership_for_delete: Require ownership to delete saves
        enable_audit_logging: Log save operations to audit service
        backup_mapping_on_write: Create backup before writing mapping
    """

    mapping_path: Path = field(
        default_factory=lambda: Path("data/accounts/user_saves.json")
    )
    max_global_slots: int = 3
    allow_orphaned_access: bool = True
    auto_claim_orphaned: bool = True
    require_ownership_for_load: bool = False
    require_ownership_for_save: bool = True
    require_ownership_for_delete: bool = True
    enable_audit_logging: bool = True
    backup_mapping_on_write: bool = True


# ==============================================================================
# Main Integration Class
# ==============================================================================


class SaveAccountsIntegration:
    """Integrates the save system with user accounts.

    This class provides the bridge between the save system and the
    accounts system, implementing hybrid save mapping with ownership
    tracking.

    Features:
    - Global save slots shared across accounts
    - Ownership tracking and validation
    - Orphaned save handling
    - UI helpers for save slot display

    Example:
        ```python
        integration = SaveAccountsIntegration(
            config=SaveIntegrationConfig(),
            save_manager=save_manager,
        )
        await integration.initialize()

        # Get all saves with ownership info
        saves = await integration.get_all_saves_for_user(user_id)

        # Save with ownership
        result = await integration.save_game_for_user(
            user_id=user.id,
            slot_id=1,
            data=game_data,
            username=user.username,
        )
        ```
    """

    def __init__(
        self,
        config: SaveIntegrationConfig | None = None,
        save_manager: ISaveManager | None = None,
        user_repository: IUserRepository | None = None,
        audit_service: AuditService | None = None,
    ) -> None:
        """Initialize the save accounts integration.

        Args:
            config: Integration configuration settings.
            save_manager: Optional save manager for save operations.
            user_repository: Optional user repository for user lookups.
            audit_service: Optional audit service for logging operations.
        """
        self._config = config or SaveIntegrationConfig()
        self._save_manager = save_manager
        self._user_repository = user_repository
        self._audit_service = audit_service

        # State
        self._initialized: bool = False
        self._slots: dict[int, SaveSlotMapping] = {}
        self._orphaned: list[OrphanedSave] = []
        self._metadata: SaveMappingMetadata = SaveMappingMetadata(
            max_global_slots=self._config.max_global_slots,
            allow_orphaned_access=self._config.allow_orphaned_access,
        )
        self._version: str = "1.0.0"

        # Callbacks for UI updates
        self._on_ownership_changed: (
            Callable[[int, str | None, str | None], None] | None
        ) = None

        logger.debug("SaveAccountsIntegration created")

    # --------------------------------------------------------------------------
    # Properties
    # --------------------------------------------------------------------------

    @property
    def config(self) -> SaveIntegrationConfig:
        """Get the integration configuration."""
        return self._config

    @property
    def is_initialized(self) -> bool:
        """Check if the integration is initialized."""
        return self._initialized

    @property
    def max_slots(self) -> int:
        """Get the maximum number of save slots."""
        return self._metadata.max_global_slots

    @property
    def slot_mappings(self) -> dict[int, SaveSlotMapping]:
        """Get all slot mappings (read-only copy)."""
        return dict(self._slots)

    @property
    def orphaned_saves(self) -> list[OrphanedSave]:
        """Get list of orphaned saves."""
        return list(self._orphaned)

    # --------------------------------------------------------------------------
    # Lifecycle Methods
    # --------------------------------------------------------------------------

    async def initialize(self) -> None:
        """Initialize the integration by loading mapping file.

        Creates the mapping file with default slots if it doesn't exist.

        Raises:
            SaveIntegrationError: If initialization fails.
        """
        if self._initialized:
            logger.warning("Save accounts integration already initialized")
            return

        try:
            logger.info("Initializing save accounts integration...")

            mapping_path = self._config.mapping_path
            if mapping_path.exists():
                await self._load_mapping()
            else:
                await self._create_default_mapping()

            self._initialized = True
            logger.info(
                f"Save accounts integration initialized with {len(self._slots)} slots"
            )

        except Exception as e:
            logger.error(f"Failed to initialize save accounts integration: {e}")
            raise SaveIntegrationError(f"Initialization failed: {e}") from e

    async def shutdown(self) -> None:
        """Shutdown the integration and save any pending changes."""
        if not self._initialized:
            return

        try:
            logger.info("Shutting down save accounts integration...")
            await self._save_mapping()
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

        self._initialized = False
        logger.info("Save accounts integration shutdown complete")

    # --------------------------------------------------------------------------
    # Ownership Validation
    # --------------------------------------------------------------------------

    def get_ownership_status(
        self,
        slot_id: int,
        user_id: str,
    ) -> SaveOwnershipStatus:
        """Get the ownership status for a slot and user.

        Args:
            slot_id: The save slot to check.
            user_id: The user to check ownership for.

        Returns:
            The ownership status for this user and slot.
        """
        self._validate_slot_id(slot_id)

        slot = self._slots.get(slot_id)
        if slot is None:
            return SaveOwnershipStatus.EMPTY

        if slot.is_locked:
            return SaveOwnershipStatus.LOCKED

        if slot.is_empty():
            # Check if orphaned
            for orphan in self._orphaned:
                if orphan.slot_id == slot_id:
                    return SaveOwnershipStatus.ORPHANED
            return SaveOwnershipStatus.EMPTY

        if slot.is_owned_by(user_id):
            return SaveOwnershipStatus.OWNED

        return SaveOwnershipStatus.OTHER_USER

    def can_load_save(self, user_id: str, slot_id: int) -> bool:
        """Check if a user can load a save slot.

        Args:
            user_id: The user requesting load.
            slot_id: The slot to load.

        Returns:
            True if the user can load the save.
        """
        status = self.get_ownership_status(slot_id, user_id)

        if not self._config.require_ownership_for_load:
            # Anyone can load if ownership not required
            return status not in (SaveOwnershipStatus.EMPTY, SaveOwnershipStatus.LOCKED)

        # Ownership required
        if status == SaveOwnershipStatus.OWNED:
            return True

        if status == SaveOwnershipStatus.ORPHANED:
            return self._config.allow_orphaned_access

        return False

    def can_save_to_slot(self, user_id: str, slot_id: int) -> bool:
        """Check if a user can save to a slot.

        Args:
            user_id: The user requesting save.
            slot_id: The slot to save to.

        Returns:
            True if the user can save to the slot.
        """
        status = self.get_ownership_status(slot_id, user_id)

        if status == SaveOwnershipStatus.LOCKED:
            return False

        if not self._config.require_ownership_for_save:
            return True

        # Can save to owned, empty, or orphaned (if allowed)
        if status in (SaveOwnershipStatus.OWNED, SaveOwnershipStatus.EMPTY):
            return True

        if status == SaveOwnershipStatus.ORPHANED:
            return self._config.allow_orphaned_access

        return False

    def can_delete_save(self, user_id: str, slot_id: int) -> bool:
        """Check if a user can delete a save slot.

        Args:
            user_id: The user requesting deletion.
            slot_id: The slot to delete.

        Returns:
            True if the user can delete the save.
        """
        status = self.get_ownership_status(slot_id, user_id)

        if status == SaveOwnershipStatus.LOCKED:
            return False

        if not self._config.require_ownership_for_delete:
            return status != SaveOwnershipStatus.EMPTY

        return status == SaveOwnershipStatus.OWNED

    # --------------------------------------------------------------------------
    # Save Operations with Ownership
    # --------------------------------------------------------------------------

    async def save_game_for_user(
        self,
        user_id: str,
        slot_id: int,
        data: ISaveData,
        username: str | None = None,
        description: str = "",
    ) -> SaveOperationResult:
        """Save game with ownership tracking.

        Args:
            user_id: The user performing the save.
            slot_id: The slot to save to.
            data: The game data to save.
            username: Username for display (optional).
            description: Save description.

        Returns:
            Result of the save operation.

        Raises:
            SaveOwnershipError: If user cannot save to this slot.
            SaveSlotLockedError: If the slot is locked.
        """
        self._require_initialized()
        self._validate_slot_id(slot_id)

        # Check ownership
        if not self.can_save_to_slot(user_id, slot_id):
            status = self.get_ownership_status(slot_id, user_id)
            slot = self._slots.get(slot_id)

            if status == SaveOwnershipStatus.LOCKED:
                raise SaveSlotLockedError(slot_id)

            raise SaveOwnershipError(
                f"User {user_id} cannot save to slot {slot_id}",
                slot_id=slot_id,
                user_id=user_id,
                owner_id=slot.owner_id if slot else None,
            )

        # Track ownership change
        old_owner_id = None
        ownership_changed = False
        slot = self._slots.get(slot_id)

        if slot is None or slot.is_empty():
            ownership_changed = True
        elif not slot.is_owned_by(user_id):
            old_owner_id = slot.owner_id
            ownership_changed = True

        # Perform save if save manager available
        if self._save_manager:
            result = await self._save_manager.save_game(
                slot_id=slot_id,
                data=data,
                description=description,
            )
            if not result.success:
                return SaveOperationResult(
                    success=False,
                    slot_id=slot_id,
                    operation=SaveOperationType.SAVE,
                    error=result.error,
                )

        # Update ownership mapping
        now = _utcnow()
        if slot is None:
            slot = SaveSlotMapping(slot_id=slot_id)
            self._slots[slot_id] = slot

        slot.owner_id = user_id
        slot.owner_username = username
        slot.updated_at = now
        if slot.created_at is None:
            slot.created_at = now

        # Remove from orphaned if applicable
        self._orphaned = [o for o in self._orphaned if o.slot_id != slot_id]

        # Persist mapping
        await self._save_mapping()

        # Notify callback
        if ownership_changed and self._on_ownership_changed:
            self._on_ownership_changed(slot_id, old_owner_id, user_id)

        # Audit log
        if self._config.enable_audit_logging and self._audit_service:
            await self._audit_service.log_event(
                event_type="SAVE_GAME",
                action="CREATE",
                actor_id=user_id,
                target_id=str(slot_id),
                target_type="save_slot",
                details={
                    "slot_id": slot_id,
                    "ownership_changed": ownership_changed,
                    "previous_owner": old_owner_id,
                },
            )

        return SaveOperationResult(
            success=True,
            slot_id=slot_id,
            operation=SaveOperationType.SAVE,
            message=f"Saved to slot {slot_id}",
            ownership_changed=ownership_changed,
            previous_owner_id=old_owner_id,
        )

    async def load_game_for_user(
        self,
        user_id: str,
        slot_id: int,
        auto_claim: bool | None = None,
    ) -> SaveOperationResult:
        """Load game with ownership validation.

        Args:
            user_id: The user performing the load.
            slot_id: The slot to load from.
            auto_claim: Override config for auto-claiming orphaned saves.

        Returns:
            Result of the load operation.

        Raises:
            SaveOwnershipError: If user cannot load this save.
        """
        self._require_initialized()
        self._validate_slot_id(slot_id)

        # Check ownership
        if not self.can_load_save(user_id, slot_id):
            status = self.get_ownership_status(slot_id, user_id)
            slot = self._slots.get(slot_id)

            raise SaveOwnershipError(
                f"User {user_id} cannot load slot {slot_id}",
                slot_id=slot_id,
                user_id=user_id,
                owner_id=slot.owner_id if slot else None,
            )

        # Check for auto-claim of orphaned saves
        status = self.get_ownership_status(slot_id, user_id)
        should_claim = (
            auto_claim if auto_claim is not None else self._config.auto_claim_orphaned
        )

        if status == SaveOwnershipStatus.ORPHANED and should_claim:
            await self._claim_orphaned_save(user_id, slot_id)

        # Audit log
        if self._config.enable_audit_logging and self._audit_service:
            await self._audit_service.log_event(
                event_type="LOAD_GAME",
                action="READ",
                actor_id=user_id,
                target_id=str(slot_id),
                target_type="save_slot",
                details={"slot_id": slot_id, "status": status.value},
            )

        return SaveOperationResult(
            success=True,
            slot_id=slot_id,
            operation=SaveOperationType.LOAD,
            message=f"Loaded from slot {slot_id}",
        )

    async def delete_save_for_user(
        self,
        user_id: str,
        slot_id: int,
    ) -> SaveOperationResult:
        """Delete a save with ownership validation.

        Args:
            user_id: The user performing deletion.
            slot_id: The slot to delete.

        Returns:
            Result of the delete operation.

        Raises:
            SaveOwnershipError: If user cannot delete this save.
        """
        self._require_initialized()
        self._validate_slot_id(slot_id)

        # Check ownership
        if not self.can_delete_save(user_id, slot_id):
            status = self.get_ownership_status(slot_id, user_id)
            slot = self._slots.get(slot_id)

            raise SaveOwnershipError(
                f"User {user_id} cannot delete slot {slot_id}",
                slot_id=slot_id,
                user_id=user_id,
                owner_id=slot.owner_id if slot else None,
            )

        # Delete actual save file if manager available
        if self._save_manager:
            await self._save_manager.delete_save(slot_id)

        # Clear ownership
        slot = self._slots.get(slot_id)
        if slot:
            slot.owner_id = None
            slot.owner_username = None
            slot.created_at = None
            slot.updated_at = None

        # Remove from orphaned
        self._orphaned = [o for o in self._orphaned if o.slot_id != slot_id]

        # Persist mapping
        await self._save_mapping()

        # Audit log
        if self._config.enable_audit_logging and self._audit_service:
            await self._audit_service.log_event(
                event_type="DELETE_SAVE",
                action="DELETE",
                actor_id=user_id,
                target_id=str(slot_id),
                target_type="save_slot",
                details={"slot_id": slot_id},
            )

        return SaveOperationResult(
            success=True,
            slot_id=slot_id,
            operation=SaveOperationType.DELETE,
            message=f"Deleted slot {slot_id}",
        )

    # --------------------------------------------------------------------------
    # User Save Queries
    # --------------------------------------------------------------------------

    async def get_user_saves(self, user_id: str) -> list[UserSaveInfo]:
        """Get save slots owned by a user.

        Args:
            user_id: The user to get saves for.

        Returns:
            List of save info for slots owned by the user.
        """
        self._require_initialized()

        user_saves = []
        for slot_id, slot in self._slots.items():
            if slot.is_owned_by(user_id):
                metadata = None
                if self._save_manager:
                    metadata = self._save_manager.get_slot_metadata(slot_id)

                user_saves.append(
                    UserSaveInfo(
                        slot_id=slot_id,
                        ownership_status=SaveOwnershipStatus.OWNED,
                        owner_username=slot.owner_username,
                        is_current_user=True,
                        save_metadata=metadata,
                        can_load=True,
                        can_save=not slot.is_locked,
                        can_delete=not slot.is_locked,
                    )
                )

        return user_saves

    async def get_all_saves_for_user(self, user_id: str) -> list[UserSaveInfo]:
        """Get all save slots with ownership info for a user.

        This returns all slots (owned, empty, orphaned, other) with
        permissions calculated for the specified user.

        Args:
            user_id: The user to check permissions for.

        Returns:
            List of save info for all slots.
        """
        self._require_initialized()

        all_saves = []
        for slot_id in range(1, self._metadata.max_global_slots + 1):
            status = self.get_ownership_status(slot_id, user_id)
            slot = self._slots.get(slot_id)

            owner_username = slot.owner_username if slot else None
            is_current_user = slot.is_owned_by(user_id) if slot else False

            metadata = None
            if self._save_manager:
                metadata = self._save_manager.get_slot_metadata(slot_id)

            all_saves.append(
                UserSaveInfo(
                    slot_id=slot_id,
                    ownership_status=status,
                    owner_username=owner_username,
                    is_current_user=is_current_user,
                    save_metadata=metadata,
                    can_load=self.can_load_save(user_id, slot_id),
                    can_save=self.can_save_to_slot(user_id, slot_id),
                    can_delete=self.can_delete_save(user_id, slot_id),
                )
            )

        return all_saves

    async def get_available_slots_for_user(self, user_id: str) -> list[int]:
        """Get slot IDs where user can save.

        Args:
            user_id: The user to check.

        Returns:
            List of slot IDs available for saving.
        """
        self._require_initialized()

        available = []
        for slot_id in range(1, self._metadata.max_global_slots + 1):
            if self.can_save_to_slot(user_id, slot_id):
                available.append(slot_id)

        return available

    # --------------------------------------------------------------------------
    # Orphaned Save Handling
    # --------------------------------------------------------------------------

    async def handle_user_deleted(
        self,
        user_id: str,
        username: str | None = None,
    ) -> list[int]:
        """Handle user deletion by orphaning their saves.

        This should be called when a user account is deleted to properly
        mark their saves as orphaned.

        Args:
            user_id: The deleted user's ID.
            username: The deleted user's username.

        Returns:
            List of slot IDs that were orphaned.
        """
        self._require_initialized()

        orphaned_slots = []
        now = _utcnow()

        for slot_id, slot in self._slots.items():
            if slot.is_owned_by(user_id):
                # Mark as orphaned
                self._orphaned.append(
                    OrphanedSave(
                        slot_id=slot_id,
                        former_owner_id=user_id,
                        former_owner_username=username or slot.owner_username,
                        orphaned_at=now,
                    )
                )

                # Clear ownership
                slot.owner_id = None
                slot.owner_username = None

                orphaned_slots.append(slot_id)

        if orphaned_slots:
            await self._save_mapping()
            logger.info(
                f"Orphaned {len(orphaned_slots)} saves for deleted user {user_id}"
            )

        return orphaned_slots

    async def claim_orphaned_save(
        self,
        user_id: str,
        slot_id: int,
        username: str | None = None,
    ) -> SaveOperationResult:
        """Claim an orphaned save slot.

        Args:
            user_id: The user claiming the save.
            slot_id: The orphaned slot to claim.
            username: Username for display.

        Returns:
            Result of the claim operation.
        """
        self._require_initialized()
        self._validate_slot_id(slot_id)

        if not self._config.allow_orphaned_access:
            return SaveOperationResult(
                success=False,
                slot_id=slot_id,
                operation=SaveOperationType.CLAIM,
                error="Orphaned save access is disabled",
            )

        status = self.get_ownership_status(slot_id, user_id)
        if status != SaveOwnershipStatus.ORPHANED:
            return SaveOperationResult(
                success=False,
                slot_id=slot_id,
                operation=SaveOperationType.CLAIM,
                error=f"Slot {slot_id} is not orphaned",
            )

        return await self._claim_orphaned_save(user_id, slot_id, username)

    async def cleanup_orphaned_saves(
        self,
        max_age_days: int = 30,
    ) -> int:
        """Clean up old orphaned saves.

        Args:
            max_age_days: Maximum age in days before deletion.

        Returns:
            Number of saves cleaned up.
        """
        self._require_initialized()

        now = _utcnow()
        cleaned = 0

        to_remove = []
        for orphan in self._orphaned:
            age = (now - orphan.orphaned_at).days
            if age >= max_age_days:
                to_remove.append(orphan)

        for orphan in to_remove:
            # Delete actual save file
            if self._save_manager:
                await self._save_manager.delete_save(orphan.slot_id)

            # Clear slot mapping
            slot = self._slots.get(orphan.slot_id)
            if slot:
                slot.created_at = None
                slot.updated_at = None

            self._orphaned.remove(orphan)
            cleaned += 1

        if cleaned > 0:
            self._metadata.last_cleanup = now
            await self._save_mapping()
            logger.info(
                f"Cleaned up {cleaned} orphaned saves older than {max_age_days} days"
            )

        return cleaned

    # --------------------------------------------------------------------------
    # Slot Locking
    # --------------------------------------------------------------------------

    async def lock_slot(self, slot_id: int, user_id: str) -> SaveOperationResult:
        """Lock a save slot to prevent modifications.

        Args:
            slot_id: The slot to lock.
            user_id: The user requesting lock (must own slot).

        Returns:
            Result of the lock operation.
        """
        self._require_initialized()
        self._validate_slot_id(slot_id)

        slot = self._slots.get(slot_id)
        if slot is None or not slot.is_owned_by(user_id):
            return SaveOperationResult(
                success=False,
                slot_id=slot_id,
                operation=SaveOperationType.LOCK,
                error="Only the owner can lock a slot",
            )

        slot.is_locked = True
        await self._save_mapping()

        return SaveOperationResult(
            success=True,
            slot_id=slot_id,
            operation=SaveOperationType.LOCK,
            message=f"Slot {slot_id} locked",
        )

    async def unlock_slot(self, slot_id: int, user_id: str) -> SaveOperationResult:
        """Unlock a save slot.

        Args:
            slot_id: The slot to unlock.
            user_id: The user requesting unlock (must own slot).

        Returns:
            Result of the unlock operation.
        """
        self._require_initialized()
        self._validate_slot_id(slot_id)

        slot = self._slots.get(slot_id)
        if slot is None or not slot.is_owned_by(user_id):
            return SaveOperationResult(
                success=False,
                slot_id=slot_id,
                operation=SaveOperationType.UNLOCK,
                error="Only the owner can unlock a slot",
            )

        slot.is_locked = False
        await self._save_mapping()

        return SaveOperationResult(
            success=True,
            slot_id=slot_id,
            operation=SaveOperationType.UNLOCK,
            message=f"Slot {slot_id} unlocked",
        )

    # --------------------------------------------------------------------------
    # Callbacks
    # --------------------------------------------------------------------------

    def set_ownership_changed_callback(
        self,
        callback: Callable[[int, str | None, str | None], None] | None,
    ) -> None:
        """Set callback for ownership changes.

        Args:
            callback: Function(slot_id, old_owner_id, new_owner_id)
        """
        self._on_ownership_changed = callback

    # --------------------------------------------------------------------------
    # Private Methods
    # --------------------------------------------------------------------------

    def _require_initialized(self) -> None:
        """Ensure the integration is initialized."""
        if not self._initialized:
            raise SaveIntegrationError(
                "Save accounts integration not initialized. Call initialize() first."
            )

    def _validate_slot_id(self, slot_id: int) -> None:
        """Validate slot ID is within range."""
        if not 1 <= slot_id <= self._metadata.max_global_slots:
            raise InvalidSlotIdError(slot_id, self._metadata.max_global_slots)

    async def _load_mapping(self) -> None:
        """Load mapping from file."""
        try:
            with open(self._config.mapping_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            self._version = data.get("version", "1.0.0")

            # Load slots
            self._slots = {}
            for slot_data in data.get("slots", []):
                slot = SaveSlotMapping.from_dict(slot_data)
                self._slots[slot.slot_id] = slot

            # Load orphaned saves
            self._orphaned = [
                OrphanedSave.from_dict(o) for o in data.get("orphaned_saves", [])
            ]

            # Load metadata
            if "metadata" in data:
                self._metadata = SaveMappingMetadata.from_dict(data["metadata"])

            logger.debug(
                f"Loaded mapping: {len(self._slots)} slots, "
                f"{len(self._orphaned)} orphaned"
            )

        except json.JSONDecodeError as e:
            raise SaveIntegrationError(f"Invalid JSON in mapping file: {e}") from e
        except Exception as e:
            raise SaveIntegrationError(f"Failed to load mapping: {e}") from e

    async def _save_mapping(self) -> None:
        """Save mapping to file."""
        try:
            # Create backup if enabled
            if (
                self._config.backup_mapping_on_write
                and self._config.mapping_path.exists()
            ):
                backup_path = self._config.mapping_path.with_suffix(".json.bak")
                import shutil

                shutil.copy2(self._config.mapping_path, backup_path)

            # Prepare data
            data = {
                "version": self._version,
                "slots": [slot.to_dict() for slot in self._slots.values()],
                "orphaned_saves": [o.to_dict() for o in self._orphaned],
                "metadata": self._metadata.to_dict(),
            }

            # Ensure directory exists
            self._config.mapping_path.parent.mkdir(parents=True, exist_ok=True)

            # Write file
            with open(self._config.mapping_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)

            logger.debug(f"Saved mapping to {self._config.mapping_path}")

        except Exception as e:
            raise SaveIntegrationError(f"Failed to save mapping: {e}") from e

    async def _create_default_mapping(self) -> None:
        """Create default mapping file with empty slots."""
        logger.info("Creating default save mapping file...")

        # Initialize empty slots
        for slot_id in range(1, self._config.max_global_slots + 1):
            self._slots[slot_id] = SaveSlotMapping(slot_id=slot_id)

        # Save to file
        await self._save_mapping()

    async def _claim_orphaned_save(
        self,
        user_id: str,
        slot_id: int,
        username: str | None = None,
    ) -> SaveOperationResult:
        """Internal method to claim an orphaned save."""
        # Find and remove from orphaned list
        orphan = None
        for o in self._orphaned:
            if o.slot_id == slot_id:
                orphan = o
                break

        if orphan is None:
            return SaveOperationResult(
                success=False,
                slot_id=slot_id,
                operation=SaveOperationType.CLAIM,
                error="Orphaned save not found",
            )

        self._orphaned.remove(orphan)

        # Update slot ownership
        slot = self._slots.get(slot_id)
        if slot is None:
            slot = SaveSlotMapping(slot_id=slot_id)
            self._slots[slot_id] = slot

        old_owner = orphan.former_owner_id
        slot.owner_id = user_id
        slot.owner_username = username
        slot.updated_at = _utcnow()

        await self._save_mapping()

        # Notify callback
        if self._on_ownership_changed:
            self._on_ownership_changed(slot_id, old_owner, user_id)

        # Audit log
        if self._config.enable_audit_logging and self._audit_service:
            await self._audit_service.log_event(
                event_type="CLAIM_SAVE",
                action="UPDATE",
                actor_id=user_id,
                target_id=str(slot_id),
                target_type="save_slot",
                details={
                    "slot_id": slot_id,
                    "former_owner": old_owner,
                },
            )

        return SaveOperationResult(
            success=True,
            slot_id=slot_id,
            operation=SaveOperationType.CLAIM,
            message=f"Claimed orphaned save in slot {slot_id}",
            ownership_changed=True,
            previous_owner_id=old_owner,
        )

    # --------------------------------------------------------------------------
    # String Representation
    # --------------------------------------------------------------------------

    def __str__(self) -> str:
        """String representation."""
        return f"SaveAccountsIntegration(initialized={self._initialized})"

    def __repr__(self) -> str:
        """Detailed string representation."""
        owned = sum(1 for s in self._slots.values() if not s.is_empty())
        return (
            f"SaveAccountsIntegration("
            f"initialized={self._initialized}, "
            f"slots={len(self._slots)}, "
            f"owned={owned}, "
            f"orphaned={len(self._orphaned)})"
        )


# ==============================================================================
# Factory Function
# ==============================================================================


def create_save_accounts_integration(
    config: SaveIntegrationConfig | None = None,
    save_manager: ISaveManager | None = None,
    user_repository: IUserRepository | None = None,
    audit_service: AuditService | None = None,
) -> SaveAccountsIntegration:
    """Create a SaveAccountsIntegration instance.

    This is the recommended way to create the integration.

    Args:
        config: Optional configuration settings.
        save_manager: Optional save manager for save operations.
        user_repository: Optional user repository for user lookups.
        audit_service: Optional audit service for logging.

    Returns:
        A new SaveAccountsIntegration instance.
    """
    return SaveAccountsIntegration(
        config=config,
        save_manager=save_manager,
        user_repository=user_repository,
        audit_service=audit_service,
    )


__all__ = [
    # Main integration class
    "SaveAccountsIntegration",
    # Enums
    "SaveOwnershipStatus",
    "SaveOperationType",
    # Exceptions
    "SaveIntegrationError",
    "SaveOwnershipError",
    "SaveSlotLockedError",
    "SaveMappingNotFoundError",
    "InvalidSlotIdError",
    # Data classes
    "SaveSlotMapping",
    "OrphanedSave",
    "SaveMappingMetadata",
    "UserSaveInfo",
    "SaveOperationResult",
    "SaveIntegrationConfig",
    # Factory function
    "create_save_accounts_integration",
]

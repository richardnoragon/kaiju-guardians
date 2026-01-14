"""Integration tests for save system and accounts integration.

This module provides comprehensive integration tests for the SaveAccountsIntegration
class, testing the hybrid mapping approach with global save slots and ownership
tracking as specified in UC-001 and UC-012.

Test Categories:
- Initialization and lifecycle
- Ownership validation
- Save operations with ownership
- Load operations with ownership
- Delete operations with ownership
- Orphaned save handling
- Slot locking
- User save queries
- Edge cases and error handling
- Full integration scenarios
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from kaiju_guardians.accounts.integration import (
    InvalidSlotIdError,
    OrphanedSave,
    SaveAccountsIntegration,
    SaveIntegrationConfig,
    SaveIntegrationError,
    SaveMappingMetadata,
    SaveMappingNotFoundError,
    SaveOperationResult,
    SaveOperationType,
    SaveOwnershipError,
    SaveOwnershipStatus,
    SaveSlotLockedError,
    SaveSlotMapping,
    UserSaveInfo,
    create_save_accounts_integration,
)

# ==============================================================================
# Fixtures
# ==============================================================================


@pytest.fixture
def temp_mapping_path(tmp_path: Path) -> Path:
    """Create a temporary path for user_saves.json."""
    return tmp_path / "data" / "accounts" / "user_saves.json"


@pytest.fixture
def config(temp_mapping_path: Path) -> SaveIntegrationConfig:
    """Create a test configuration."""
    return SaveIntegrationConfig(
        mapping_path=temp_mapping_path,
        max_global_slots=3,
        allow_orphaned_access=True,
        auto_claim_orphaned=True,
        require_ownership_for_load=False,
        require_ownership_for_save=True,
        require_ownership_for_delete=True,
        enable_audit_logging=False,
        backup_mapping_on_write=False,
    )


@pytest.fixture
def mock_save_manager() -> MagicMock:
    """Create a mock save manager."""
    manager = MagicMock()
    manager.save_game = AsyncMock(return_value=MagicMock(success=True, error=None))
    manager.load_game = AsyncMock(return_value=MagicMock(success=True))
    manager.delete_save = AsyncMock(return_value=True)
    manager.get_slot_metadata = MagicMock(
        return_value=MagicMock(
            slot_id=1,
            timestamp=datetime.now(timezone.utc),
            character_name="TestChar",
            character_level=10,
        )
    )
    return manager


@pytest.fixture
def user_id() -> str:
    """Create a test user ID."""
    return str(uuid.uuid4())


@pytest.fixture
def user_id_2() -> str:
    """Create a second test user ID."""
    return str(uuid.uuid4())


@pytest.fixture
async def integration(
    config: SaveIntegrationConfig,
    mock_save_manager: MagicMock,
) -> AsyncGenerator[SaveAccountsIntegration, None]:
    """Create and initialize an integration instance."""
    integration = SaveAccountsIntegration(
        config=config,
        save_manager=mock_save_manager,
    )
    await integration.initialize()
    yield integration
    await integration.shutdown()


# ==============================================================================
# Test: SaveIntegrationConfig
# ==============================================================================


class TestSaveIntegrationConfig:
    """Tests for SaveIntegrationConfig dataclass."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = SaveIntegrationConfig()

        assert config.mapping_path == Path("data/accounts/user_saves.json")
        assert config.max_global_slots == 3
        assert config.allow_orphaned_access is True
        assert config.auto_claim_orphaned is True
        assert config.require_ownership_for_load is False
        assert config.require_ownership_for_save is True
        assert config.require_ownership_for_delete is True
        assert config.enable_audit_logging is True
        assert config.backup_mapping_on_write is True

    def test_custom_values(self, temp_mapping_path: Path) -> None:
        """Test custom configuration values."""
        config = SaveIntegrationConfig(
            mapping_path=temp_mapping_path,
            max_global_slots=5,
            allow_orphaned_access=False,
        )

        assert config.mapping_path == temp_mapping_path
        assert config.max_global_slots == 5
        assert config.allow_orphaned_access is False


# ==============================================================================
# Test: SaveSlotMapping
# ==============================================================================


class TestSaveSlotMapping:
    """Tests for SaveSlotMapping dataclass."""

    def test_empty_slot(self) -> None:
        """Test empty slot detection."""
        slot = SaveSlotMapping(slot_id=1)

        assert slot.is_empty() is True
        assert slot.owner_id is None
        assert slot.is_locked is False

    def test_owned_slot(self, user_id: str) -> None:
        """Test owned slot."""
        slot = SaveSlotMapping(
            slot_id=1,
            owner_id=user_id,
            owner_username="TestUser",
        )

        assert slot.is_empty() is False
        assert slot.is_owned_by(user_id) is True

    def test_not_owned_by_other(self, user_id: str, user_id_2: str) -> None:
        """Test ownership check for different user."""
        slot = SaveSlotMapping(slot_id=1, owner_id=user_id)

        assert slot.is_owned_by(user_id_2) is False

    def test_to_dict(self, user_id: str) -> None:
        """Test dictionary serialization."""
        now = datetime.now(timezone.utc)
        slot = SaveSlotMapping(
            slot_id=1,
            owner_id=user_id,
            owner_username="TestUser",
            created_at=now,
            updated_at=now,
            is_locked=True,
        )

        data = slot.to_dict()

        assert data["slot_id"] == 1
        assert data["owner_id"] == user_id
        assert data["owner_username"] == "TestUser"
        assert data["is_locked"] is True
        assert data["created_at"] is not None
        assert data["updated_at"] is not None

    def test_from_dict(self, user_id: str) -> None:
        """Test dictionary deserialization."""
        now = datetime.now(timezone.utc)
        data = {
            "slot_id": 2,
            "owner_id": user_id,
            "owner_username": "TestUser",
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
            "is_locked": True,
        }

        slot = SaveSlotMapping.from_dict(data)

        assert slot.slot_id == 2
        assert slot.owner_id == user_id
        assert slot.owner_username == "TestUser"
        assert slot.is_locked is True


# ==============================================================================
# Test: OrphanedSave
# ==============================================================================


class TestOrphanedSave:
    """Tests for OrphanedSave dataclass."""

    def test_create_orphan(self, user_id: str) -> None:
        """Test orphan creation."""
        orphan = OrphanedSave(
            slot_id=1,
            former_owner_id=user_id,
            former_owner_username="DeletedUser",
        )

        assert orphan.slot_id == 1
        assert orphan.former_owner_id == user_id
        assert orphan.former_owner_username == "DeletedUser"
        assert orphan.orphaned_at is not None

    def test_to_dict(self, user_id: str) -> None:
        """Test dictionary serialization."""
        orphan = OrphanedSave(
            slot_id=1,
            former_owner_id=user_id,
            former_owner_username="DeletedUser",
        )

        data = orphan.to_dict()

        assert data["slot_id"] == 1
        assert data["former_owner_id"] == user_id
        assert data["former_owner_username"] == "DeletedUser"
        assert "orphaned_at" in data

    def test_from_dict(self, user_id: str) -> None:
        """Test dictionary deserialization."""
        now = datetime.now(timezone.utc)
        data = {
            "slot_id": 2,
            "former_owner_id": user_id,
            "former_owner_username": "DeletedUser",
            "orphaned_at": now.isoformat(),
        }

        orphan = OrphanedSave.from_dict(data)

        assert orphan.slot_id == 2
        assert orphan.former_owner_id == user_id


# ==============================================================================
# Test: SaveMappingMetadata
# ==============================================================================


class TestSaveMappingMetadata:
    """Tests for SaveMappingMetadata dataclass."""

    def test_defaults(self) -> None:
        """Test default metadata values."""
        metadata = SaveMappingMetadata()

        assert metadata.max_global_slots == 3
        assert metadata.allow_orphaned_access is True
        assert metadata.last_cleanup is None

    def test_to_dict(self) -> None:
        """Test dictionary serialization."""
        now = datetime.now(timezone.utc)
        metadata = SaveMappingMetadata(
            max_global_slots=5,
            allow_orphaned_access=False,
            last_cleanup=now,
        )

        data = metadata.to_dict()

        assert data["max_global_slots"] == 5
        assert data["allow_orphaned_access"] is False
        assert data["last_cleanup"] is not None

    def test_from_dict(self) -> None:
        """Test dictionary deserialization."""
        data = {
            "max_global_slots": 5,
            "allow_orphaned_access": False,
            "last_cleanup": None,
        }

        metadata = SaveMappingMetadata.from_dict(data)

        assert metadata.max_global_slots == 5
        assert metadata.allow_orphaned_access is False


# ==============================================================================
# Test: UserSaveInfo
# ==============================================================================


class TestUserSaveInfo:
    """Tests for UserSaveInfo dataclass."""

    def test_create_info(self) -> None:
        """Test creating user save info."""
        info = UserSaveInfo(
            slot_id=1,
            ownership_status=SaveOwnershipStatus.OWNED,
            owner_username="TestUser",
            is_current_user=True,
            can_load=True,
            can_save=True,
            can_delete=True,
        )

        assert info.slot_id == 1
        assert info.ownership_status == SaveOwnershipStatus.OWNED
        assert info.is_current_user is True
        assert info.can_load is True

    def test_to_dict(self) -> None:
        """Test dictionary serialization."""
        info = UserSaveInfo(
            slot_id=1,
            ownership_status=SaveOwnershipStatus.EMPTY,
        )

        data = info.to_dict()

        assert data["slot_id"] == 1
        assert data["ownership_status"] == "empty"


# ==============================================================================
# Test: Initialization and Lifecycle
# ==============================================================================


class TestInitialization:
    """Tests for integration initialization and lifecycle."""

    @pytest.mark.asyncio
    async def test_initialize_creates_default_mapping(
        self,
        config: SaveIntegrationConfig,
    ) -> None:
        """Test that initialization creates default mapping file."""
        integration = SaveAccountsIntegration(config=config)
        await integration.initialize()

        assert integration.is_initialized is True
        assert config.mapping_path.exists()
        assert len(integration.slot_mappings) == 3

        await integration.shutdown()

    @pytest.mark.asyncio
    async def test_initialize_loads_existing_mapping(
        self,
        config: SaveIntegrationConfig,
        user_id: str,
    ) -> None:
        """Test that initialization loads existing mapping file."""
        # Create a pre-existing mapping file
        config.mapping_path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": "1.0.0",
            "slots": [
                {"slot_id": 1, "owner_id": user_id, "owner_username": "TestUser"},
                {"slot_id": 2, "owner_id": None},
                {"slot_id": 3, "owner_id": None},
            ],
            "orphaned_saves": [],
            "metadata": {"max_global_slots": 3, "allow_orphaned_access": True},
        }
        with open(config.mapping_path, "w") as f:
            json.dump(data, f)

        integration = SaveAccountsIntegration(config=config)
        await integration.initialize()

        assert integration.slot_mappings[1].owner_id == user_id

        await integration.shutdown()

    @pytest.mark.asyncio
    async def test_double_initialize_warns(
        self,
        integration: SaveAccountsIntegration,
    ) -> None:
        """Test that double initialization logs warning."""
        # Already initialized by fixture
        await integration.initialize()  # Should warn but not fail
        assert integration.is_initialized is True

    @pytest.mark.asyncio
    async def test_shutdown(
        self,
        config: SaveIntegrationConfig,
    ) -> None:
        """Test shutdown saves mapping."""
        integration = SaveAccountsIntegration(config=config)
        await integration.initialize()
        await integration.shutdown()

        assert integration.is_initialized is False

    @pytest.mark.asyncio
    async def test_shutdown_without_initialize(
        self,
        config: SaveIntegrationConfig,
    ) -> None:
        """Test shutdown without initialization is safe."""
        integration = SaveAccountsIntegration(config=config)
        await integration.shutdown()  # Should not fail


# ==============================================================================
# Test: Ownership Validation
# ==============================================================================


class TestOwnershipValidation:
    """Tests for ownership status checking."""

    @pytest.mark.asyncio
    async def test_empty_slot_status(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test ownership status for empty slot."""
        status = integration.get_ownership_status(1, user_id)
        assert status == SaveOwnershipStatus.EMPTY

    @pytest.mark.asyncio
    async def test_owned_slot_status(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test ownership status for owned slot."""
        # Save to claim ownership
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data, "TestUser")

        status = integration.get_ownership_status(1, user_id)
        assert status == SaveOwnershipStatus.OWNED

    @pytest.mark.asyncio
    async def test_other_user_status(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test ownership status for slot owned by another user."""
        # User 1 saves to slot
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data, "User1")

        # User 2 checks status
        status = integration.get_ownership_status(1, user_id_2)
        assert status == SaveOwnershipStatus.OTHER_USER

    @pytest.mark.asyncio
    async def test_invalid_slot_id_raises(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test invalid slot ID raises exception."""
        with pytest.raises(InvalidSlotIdError):
            integration.get_ownership_status(0, user_id)

        with pytest.raises(InvalidSlotIdError):
            integration.get_ownership_status(99, user_id)


# ==============================================================================
# Test: Permission Checks
# ==============================================================================


class TestPermissionChecks:
    """Tests for can_load_save, can_save_to_slot, can_delete_save."""

    @pytest.mark.asyncio
    async def test_can_save_to_empty_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test user can save to empty slot."""
        assert integration.can_save_to_slot(user_id, 1) is True

    @pytest.mark.asyncio
    async def test_can_save_to_owned_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test user can save to their own slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        assert integration.can_save_to_slot(user_id, 1) is True

    @pytest.mark.asyncio
    async def test_cannot_save_to_other_user_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test user cannot save to another user's slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        assert integration.can_save_to_slot(user_id_2, 1) is False

    @pytest.mark.asyncio
    async def test_can_load_empty_slot_fails(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test cannot load from empty slot."""
        assert integration.can_load_save(user_id, 1) is False

    @pytest.mark.asyncio
    async def test_can_delete_owned_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test user can delete their own slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        assert integration.can_delete_save(user_id, 1) is True


# ==============================================================================
# Test: Save Operations
# ==============================================================================


class TestSaveOperations:
    """Tests for save_game_for_user."""

    @pytest.mark.asyncio
    async def test_save_to_empty_slot_claims_ownership(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test saving to empty slot claims ownership."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        result = await integration.save_game_for_user(
            user_id=user_id,
            slot_id=1,
            data=mock_data,
            username="TestUser",
        )

        assert result.success is True
        assert result.operation == SaveOperationType.SAVE
        assert result.ownership_changed is True
        assert integration.slot_mappings[1].owner_id == user_id

    @pytest.mark.asyncio
    async def test_save_to_owned_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test saving to own slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        # First save
        await integration.save_game_for_user(user_id, 1, mock_data)

        # Second save
        result = await integration.save_game_for_user(user_id, 1, mock_data)

        assert result.success is True
        assert result.ownership_changed is False

    @pytest.mark.asyncio
    async def test_save_to_other_user_slot_raises(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test saving to other user's slot raises."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        # User 1 saves
        await integration.save_game_for_user(user_id, 1, mock_data)

        # User 2 tries to save
        with pytest.raises(SaveOwnershipError):
            await integration.save_game_for_user(user_id_2, 1, mock_data)

    @pytest.mark.asyncio
    async def test_save_not_initialized_raises(
        self,
        config: SaveIntegrationConfig,
        user_id: str,
    ) -> None:
        """Test save without initialization raises."""
        integration = SaveAccountsIntegration(config=config)
        mock_data = MagicMock()

        with pytest.raises(SaveIntegrationError):
            await integration.save_game_for_user(user_id, 1, mock_data)


# ==============================================================================
# Test: Load Operations
# ==============================================================================


class TestLoadOperations:
    """Tests for load_game_for_user."""

    @pytest.mark.asyncio
    async def test_load_own_save(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test loading own save."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        result = await integration.load_game_for_user(user_id, 1)

        assert result.success is True
        assert result.operation == SaveOperationType.LOAD

    @pytest.mark.asyncio
    async def test_load_empty_slot_raises(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test loading empty slot raises."""
        with pytest.raises(SaveOwnershipError):
            await integration.load_game_for_user(user_id, 1)


# ==============================================================================
# Test: Delete Operations
# ==============================================================================


class TestDeleteOperations:
    """Tests for delete_save_for_user."""

    @pytest.mark.asyncio
    async def test_delete_own_save(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test deleting own save."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        result = await integration.delete_save_for_user(user_id, 1)

        assert result.success is True
        assert result.operation == SaveOperationType.DELETE
        assert integration.slot_mappings[1].owner_id is None

    @pytest.mark.asyncio
    async def test_delete_other_user_save_raises(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test deleting other user's save raises."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        with pytest.raises(SaveOwnershipError):
            await integration.delete_save_for_user(user_id_2, 1)

    @pytest.mark.asyncio
    async def test_delete_empty_slot_raises(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test deleting empty slot raises."""
        with pytest.raises(SaveOwnershipError):
            await integration.delete_save_for_user(user_id, 1)


# ==============================================================================
# Test: Orphaned Save Handling
# ==============================================================================


class TestOrphanedSaveHandling:
    """Tests for orphaned save handling."""

    @pytest.mark.asyncio
    async def test_handle_user_deleted(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test handling user deletion orphans saves."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data, "DeletedUser")

        orphaned = await integration.handle_user_deleted(user_id, "DeletedUser")

        assert 1 in orphaned
        assert len(integration.orphaned_saves) == 1
        assert integration.orphaned_saves[0].former_owner_id == user_id

    @pytest.mark.asyncio
    async def test_claim_orphaned_save(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test claiming orphaned save."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)
        await integration.handle_user_deleted(user_id)

        result = await integration.claim_orphaned_save(user_id_2, 1, "NewOwner")

        assert result.success is True
        assert result.operation == SaveOperationType.CLAIM
        assert integration.slot_mappings[1].owner_id == user_id_2
        assert len(integration.orphaned_saves) == 0

    @pytest.mark.asyncio
    async def test_orphaned_status(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test orphaned save status."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)
        await integration.handle_user_deleted(user_id)

        status = integration.get_ownership_status(1, user_id_2)
        assert status == SaveOwnershipStatus.ORPHANED

    @pytest.mark.asyncio
    async def test_cleanup_old_orphaned_saves(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test cleanup of old orphaned saves."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)
        await integration.handle_user_deleted(user_id)

        # Manually age the orphan
        integration._orphaned[0].orphaned_at = datetime.now(timezone.utc) - timedelta(
            days=31
        )

        cleaned = await integration.cleanup_orphaned_saves(max_age_days=30)

        assert cleaned == 1
        assert len(integration.orphaned_saves) == 0


# ==============================================================================
# Test: Slot Locking
# ==============================================================================


class TestSlotLocking:
    """Tests for slot locking functionality."""

    @pytest.mark.asyncio
    async def test_lock_owned_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test locking owned slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        result = await integration.lock_slot(1, user_id)

        assert result.success is True
        assert integration.slot_mappings[1].is_locked is True

    @pytest.mark.asyncio
    async def test_unlock_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test unlocking slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)
        await integration.lock_slot(1, user_id)

        result = await integration.unlock_slot(1, user_id)

        assert result.success is True
        assert integration.slot_mappings[1].is_locked is False

    @pytest.mark.asyncio
    async def test_cannot_save_to_locked_slot(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test cannot save to locked slot."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)
        await integration.lock_slot(1, user_id)

        with pytest.raises(SaveSlotLockedError):
            await integration.save_game_for_user(user_id, 1, mock_data)

    @pytest.mark.asyncio
    async def test_locked_slot_status(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test locked slot ownership status."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)
        await integration.lock_slot(1, user_id)

        status = integration.get_ownership_status(1, user_id)
        assert status == SaveOwnershipStatus.LOCKED


# ==============================================================================
# Test: User Save Queries
# ==============================================================================


class TestUserSaveQueries:
    """Tests for get_user_saves and get_all_saves_for_user."""

    @pytest.mark.asyncio
    async def test_get_user_saves_empty(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test get_user_saves with no saves."""
        saves = await integration.get_user_saves(user_id)
        assert len(saves) == 0

    @pytest.mark.asyncio
    async def test_get_user_saves_with_saves(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test get_user_saves with saved games."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data, "User1")
        await integration.save_game_for_user(user_id, 2, mock_data, "User1")

        saves = await integration.get_user_saves(user_id)

        assert len(saves) == 2
        assert all(s.is_current_user for s in saves)

    @pytest.mark.asyncio
    async def test_get_all_saves_for_user(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test get_all_saves_for_user shows all slots."""
        saves = await integration.get_all_saves_for_user(user_id)

        assert len(saves) == 3  # All slots
        assert all(s.ownership_status == SaveOwnershipStatus.EMPTY for s in saves)

    @pytest.mark.asyncio
    async def test_get_available_slots_for_user(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test get_available_slots_for_user."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        available = await integration.get_available_slots_for_user(user_id)

        # Slot 1 owned, slots 2-3 empty (available)
        assert 1 in available  # Can save to own slot
        assert 2 in available
        assert 3 in available


# ==============================================================================
# Test: Factory Function
# ==============================================================================


class TestFactoryFunction:
    """Tests for create_save_accounts_integration factory function."""

    def test_create_with_defaults(self) -> None:
        """Test factory with defaults."""
        integration = create_save_accounts_integration()

        assert integration is not None
        assert integration.is_initialized is False

    def test_create_with_config(self, config: SaveIntegrationConfig) -> None:
        """Test factory with config."""
        integration = create_save_accounts_integration(config=config)

        assert integration.config.mapping_path == config.mapping_path
        assert integration.config.max_global_slots == 3


# ==============================================================================
# Test: String Representations
# ==============================================================================


class TestStringRepresentations:
    """Tests for __str__ and __repr__."""

    @pytest.mark.asyncio
    async def test_str(self, integration: SaveAccountsIntegration) -> None:
        """Test string representation."""
        s = str(integration)
        assert "SaveAccountsIntegration" in s
        assert "initialized=True" in s

    @pytest.mark.asyncio
    async def test_repr(self, integration: SaveAccountsIntegration) -> None:
        """Test detailed representation."""
        r = repr(integration)
        assert "SaveAccountsIntegration" in r
        assert "slots=" in r
        assert "owned=" in r
        assert "orphaned=" in r


# ==============================================================================
# Test: Full Integration Scenarios
# ==============================================================================


class TestFullIntegrationScenarios:
    """Tests for complete user scenarios."""

    @pytest.mark.asyncio
    async def test_user_lifecycle(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test complete user save lifecycle."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        # 1. User saves to slot 1
        result = await integration.save_game_for_user(user_id, 1, mock_data, "TestUser")
        assert result.success is True

        # 2. User saves to slot 2
        result = await integration.save_game_for_user(user_id, 2, mock_data, "TestUser")
        assert result.success is True

        # 3. Check user saves
        saves = await integration.get_user_saves(user_id)
        assert len(saves) == 2

        # 4. Load from slot 1
        result = await integration.load_game_for_user(user_id, 1)
        assert result.success is True

        # 5. Delete slot 1
        result = await integration.delete_save_for_user(user_id, 1)
        assert result.success is True

        # 6. Verify only slot 2 remains
        saves = await integration.get_user_saves(user_id)
        assert len(saves) == 1
        assert saves[0].slot_id == 2

    @pytest.mark.asyncio
    async def test_multi_user_scenario(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test multiple users sharing slots."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        # User 1 takes slot 1
        await integration.save_game_for_user(user_id, 1, mock_data, "User1")

        # User 2 takes slot 2
        await integration.save_game_for_user(user_id_2, 2, mock_data, "User2")

        # Slot 3 remains available
        assert integration.can_save_to_slot(user_id, 3) is True
        assert integration.can_save_to_slot(user_id_2, 3) is True

        # Users can't use each other's slots
        assert integration.can_save_to_slot(user_id, 2) is False
        assert integration.can_save_to_slot(user_id_2, 1) is False

    @pytest.mark.asyncio
    async def test_orphan_and_claim_scenario(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
        user_id_2: str,
    ) -> None:
        """Test orphaned save claiming."""
        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        # User 1 saves
        await integration.save_game_for_user(user_id, 1, mock_data, "User1")

        # User 1 is deleted
        await integration.handle_user_deleted(user_id, "User1")

        # Slot 1 is now orphaned
        status = integration.get_ownership_status(1, user_id_2)
        assert status == SaveOwnershipStatus.ORPHANED

        # User 2 claims it
        result = await integration.claim_orphaned_save(user_id_2, 1, "User2")
        assert result.success is True

        # User 2 now owns slot 1
        assert integration.slot_mappings[1].owner_id == user_id_2


# ==============================================================================
# Test: Edge Cases
# ==============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_save_manager_failure_returns_error(
        self,
        config: SaveIntegrationConfig,
        user_id: str,
    ) -> None:
        """Test save manager failure is handled."""
        mock_manager = MagicMock()
        mock_manager.save_game = AsyncMock(
            return_value=MagicMock(success=False, error="Disk full")
        )

        integration = SaveAccountsIntegration(
            config=config,
            save_manager=mock_manager,
        )
        await integration.initialize()

        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}

        result = await integration.save_game_for_user(user_id, 1, mock_data)

        assert result.success is False
        assert result.error == "Disk full"

        await integration.shutdown()

    @pytest.mark.asyncio
    async def test_no_save_manager_still_tracks_ownership(
        self,
        config: SaveIntegrationConfig,
        user_id: str,
    ) -> None:
        """Test ownership tracking works without save manager."""
        integration = SaveAccountsIntegration(config=config)
        await integration.initialize()

        mock_data = MagicMock()

        result = await integration.save_game_for_user(user_id, 1, mock_data, "TestUser")

        assert result.success is True
        assert integration.slot_mappings[1].owner_id == user_id

        await integration.shutdown()

    @pytest.mark.asyncio
    async def test_ownership_callback(
        self,
        integration: SaveAccountsIntegration,
        user_id: str,
    ) -> None:
        """Test ownership changed callback."""
        callback_called = []

        def on_change(
            slot_id: int, old_owner: str | None, new_owner: str | None
        ) -> None:
            callback_called.append((slot_id, old_owner, new_owner))

        integration.set_ownership_changed_callback(on_change)

        mock_data = MagicMock()
        mock_data.validate.return_value = True
        mock_data.to_dict.return_value = {}
        await integration.save_game_for_user(user_id, 1, mock_data)

        assert len(callback_called) == 1
        assert callback_called[0] == (1, None, user_id)

    @pytest.mark.asyncio
    async def test_corrupt_mapping_file(
        self,
        config: SaveIntegrationConfig,
    ) -> None:
        """Test handling of corrupt mapping file."""
        config.mapping_path.parent.mkdir(parents=True, exist_ok=True)
        with open(config.mapping_path, "w") as f:
            f.write("not valid json")

        integration = SaveAccountsIntegration(config=config)

        with pytest.raises(SaveIntegrationError):
            await integration.initialize()


# ==============================================================================
# Test: Properties
# ==============================================================================


class TestProperties:
    """Tests for integration properties."""

    @pytest.mark.asyncio
    async def test_config_property(self, integration: SaveAccountsIntegration) -> None:
        """Test config property."""
        assert integration.config is not None
        assert integration.config.max_global_slots == 3

    @pytest.mark.asyncio
    async def test_max_slots_property(
        self, integration: SaveAccountsIntegration
    ) -> None:
        """Test max_slots property."""
        assert integration.max_slots == 3

    @pytest.mark.asyncio
    async def test_slot_mappings_property(
        self, integration: SaveAccountsIntegration
    ) -> None:
        """Test slot_mappings property returns copy."""
        mappings = integration.slot_mappings
        assert len(mappings) == 3
        # Verify it's a copy
        mappings[99] = SaveSlotMapping(slot_id=99)
        assert 99 not in integration.slot_mappings

    @pytest.mark.asyncio
    async def test_orphaned_saves_property(
        self, integration: SaveAccountsIntegration
    ) -> None:
        """Test orphaned_saves property returns copy."""
        orphans = integration.orphaned_saves
        assert len(orphans) == 0
        # Verify it's a copy
        orphans.append(OrphanedSave(slot_id=1, former_owner_id="test"))
        assert len(integration.orphaned_saves) == 0

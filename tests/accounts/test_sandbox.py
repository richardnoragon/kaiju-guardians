"""Unit tests for SandboxManager.

This module provides comprehensive unit tests for the SandboxManager,
including tests for:
- Sandbox initialization and configuration
- Entering sandbox mode
- Exiting sandbox mode
- Reset sandbox to production state
- Apply sandbox changes to production
- State management and transitions
- Callback notifications
- Statistics tracking
- Error handling and edge cases

Test Coverage:
    - SandboxConfig validation
    - SandboxManager initialization
    - enter_sandbox() with copy and without copy
    - exit_sandbox() with confirmation
    - reset_sandbox() functionality
    - apply_to_production() with confirmation
    - is_sandbox_mode() state checks
    - get_active_data_dir() path resolution
    - State transition callbacks
    - UI indicator callbacks
    - Statistics tracking
    - Error conditions and recovery
    - Metadata persistence
"""

import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from kaiju_guardians.accounts.sandbox import (
    SandboxAlreadyActiveError,
    SandboxConfig,
    SandboxConfirmationRequiredError,
    SandboxDataError,
    SandboxError,
    SandboxManager,
    SandboxMetadata,
    SandboxNotActiveError,
    SandboxOperation,
    SandboxOperationResult,
    SandboxState,
    SandboxStatistics,
    create_sandbox_config,
    create_sandbox_manager,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_data_dir(tmp_path: Path) -> Path:
    """Create a temporary production data directory with sample files."""
    data_dir = tmp_path / "data" / "accounts"
    data_dir.mkdir(parents=True)

    # Create sample data files
    sample_files = {
        "users.json": {"users": [{"id": "user1", "username": "test_user"}]},
        "roles.json": {"roles": [{"id": "role1", "name": "admin"}]},
        "sessions.json": {"sessions": []},
        "feature_flags.json": {"flags": []},
    }

    for filename, content in sample_files.items():
        filepath = data_dir / filename
        with filepath.open("w", encoding="utf-8") as f:
            json.dump(content, f)

    return data_dir


@pytest.fixture
def temp_sandbox_dir(tmp_path: Path) -> Path:
    """Create a temporary sandbox data directory."""
    sandbox_dir = tmp_path / "data" / "accounts_sandbox"
    return sandbox_dir


@pytest.fixture
def sandbox_config(temp_sandbox_dir: Path) -> SandboxConfig:
    """Create a sandbox configuration for testing."""
    return SandboxConfig(
        sandbox_data_dir=temp_sandbox_dir,
        auto_copy_on_enter=True,
        confirm_on_exit=False,  # Disable for easier testing
        confirm_on_discard=False,
        allow_apply_to_production=True,  # Enable for testing
        max_sandbox_size_mb=10,
        cleanup_on_error=True,
        backup_before_apply=False,  # Disable for faster tests
    )


@pytest.fixture
def sandbox_manager(
    temp_data_dir: Path,
    sandbox_config: SandboxConfig,
) -> SandboxManager:
    """Create a SandboxManager instance for testing."""
    return SandboxManager(
        production_data_dir=temp_data_dir,
        config=sandbox_config,
    )


@pytest.fixture
def default_config() -> SandboxConfig:
    """Create a default sandbox configuration."""
    return SandboxConfig()


# =============================================================================
# SandboxConfig Tests
# =============================================================================


class TestSandboxConfig:
    """Tests for SandboxConfig dataclass."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = SandboxConfig()

        assert config.sandbox_data_dir == Path("data/accounts_sandbox")
        assert config.auto_copy_on_enter is True
        assert config.confirm_on_exit is True
        assert config.confirm_on_discard is True
        assert config.allow_apply_to_production is False
        assert config.max_sandbox_size_mb == 100
        assert config.cleanup_on_error is True
        assert config.backup_before_apply is True

    def test_custom_values(self, tmp_path: Path) -> None:
        """Test configuration with custom values."""
        custom_dir = tmp_path / "custom_sandbox"
        config = SandboxConfig(
            sandbox_data_dir=custom_dir,
            auto_copy_on_enter=False,
            confirm_on_exit=False,
            allow_apply_to_production=True,
            max_sandbox_size_mb=50,
        )

        assert config.sandbox_data_dir == custom_dir
        assert config.auto_copy_on_enter is False
        assert config.confirm_on_exit is False
        assert config.allow_apply_to_production is True
        assert config.max_sandbox_size_mb == 50

    def test_validate_success(self) -> None:
        """Test validation passes for valid config."""
        config = SandboxConfig(max_sandbox_size_mb=1)
        config.validate()  # Should not raise

    def test_validate_invalid_size(self) -> None:
        """Test validation fails for invalid max_sandbox_size_mb."""
        config = SandboxConfig(max_sandbox_size_mb=0)
        with pytest.raises(ValueError, match="max_sandbox_size_mb must be at least 1"):
            config.validate()


# =============================================================================
# SandboxMetadata Tests
# =============================================================================


class TestSandboxMetadata:
    """Tests for SandboxMetadata dataclass."""

    def test_to_dict(self) -> None:
        """Test serialization to dictionary."""
        now = datetime.now(timezone.utc)
        metadata = SandboxMetadata(
            sandbox_id="test-id-123",
            created_at=now,
            last_modified=now,
            source_snapshot="abc123",
            files_copied=5,
            total_size_bytes=1024,
            operation_count=10,
            user_id="user123",
        )

        result = metadata.to_dict()

        assert result["sandbox_id"] == "test-id-123"
        assert result["source_snapshot"] == "abc123"
        assert result["files_copied"] == 5
        assert result["total_size_bytes"] == 1024
        assert result["operation_count"] == 10
        assert result["user_id"] == "user123"
        assert "created_at" in result
        assert "last_modified" in result

    def test_from_dict(self) -> None:
        """Test deserialization from dictionary."""
        now = datetime.now(timezone.utc)
        data = {
            "sandbox_id": "test-id-456",
            "created_at": now.isoformat(),
            "last_modified": now.isoformat(),
            "source_snapshot": "def456",
            "files_copied": 3,
            "total_size_bytes": 2048,
            "operation_count": 5,
            "user_id": "user456",
        }

        metadata = SandboxMetadata.from_dict(data)

        assert metadata.sandbox_id == "test-id-456"
        assert metadata.source_snapshot == "def456"
        assert metadata.files_copied == 3
        assert metadata.total_size_bytes == 2048
        assert metadata.operation_count == 5
        assert metadata.user_id == "user456"

    def test_roundtrip(self) -> None:
        """Test serialization roundtrip."""
        now = datetime.now(timezone.utc)
        original = SandboxMetadata(
            sandbox_id="roundtrip-test",
            created_at=now,
            last_modified=now,
            source_snapshot="xyz789",
        )

        restored = SandboxMetadata.from_dict(original.to_dict())

        assert restored.sandbox_id == original.sandbox_id
        assert restored.source_snapshot == original.source_snapshot


# =============================================================================
# SandboxManager Initialization Tests
# =============================================================================


class TestSandboxManagerInit:
    """Tests for SandboxManager initialization."""

    def test_init_with_path(self, temp_data_dir: Path) -> None:
        """Test initialization with production path."""
        manager = SandboxManager(production_data_dir=temp_data_dir)

        assert manager.production_data_dir == temp_data_dir
        assert manager.state == SandboxState.INACTIVE
        assert manager.metadata is None
        assert manager.is_sandbox_mode() is False

    def test_init_with_config(
        self,
        temp_data_dir: Path,
        sandbox_config: SandboxConfig,
    ) -> None:
        """Test initialization with custom config."""
        manager = SandboxManager(
            production_data_dir=temp_data_dir,
            config=sandbox_config,
        )

        assert manager.config == sandbox_config
        assert manager.sandbox_data_dir == sandbox_config.sandbox_data_dir

    def test_init_creates_default_config(self, temp_data_dir: Path) -> None:
        """Test that default config is created if none provided."""
        manager = SandboxManager(production_data_dir=temp_data_dir)

        assert manager.config is not None
        assert isinstance(manager.config, SandboxConfig)

    def test_init_with_invalid_config(self, temp_data_dir: Path) -> None:
        """Test initialization fails with invalid config."""
        invalid_config = SandboxConfig(max_sandbox_size_mb=0)

        with pytest.raises(ValueError):
            SandboxManager(
                production_data_dir=temp_data_dir,
                config=invalid_config,
            )


# =============================================================================
# SandboxManager Properties Tests
# =============================================================================


class TestSandboxManagerProperties:
    """Tests for SandboxManager properties."""

    def test_state_property(self, sandbox_manager: SandboxManager) -> None:
        """Test state property returns correct state."""
        assert sandbox_manager.state == SandboxState.INACTIVE

    def test_metadata_property_inactive(self, sandbox_manager: SandboxManager) -> None:
        """Test metadata is None when inactive."""
        assert sandbox_manager.metadata is None

    def test_statistics_property(self, sandbox_manager: SandboxManager) -> None:
        """Test statistics property returns statistics object."""
        stats = sandbox_manager.statistics

        assert isinstance(stats, SandboxStatistics)
        assert stats.total_enters == 0
        assert stats.total_exits == 0

    def test_sandbox_data_dir_property(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test sandbox_data_dir returns correct path."""
        assert sandbox_manager.sandbox_data_dir == temp_sandbox_dir

    def test_is_sandbox_mode_inactive(self, sandbox_manager: SandboxManager) -> None:
        """Test is_sandbox_mode returns False when inactive."""
        assert sandbox_manager.is_sandbox_mode() is False

    def test_get_active_data_dir_inactive(
        self,
        sandbox_manager: SandboxManager,
        temp_data_dir: Path,
    ) -> None:
        """Test get_active_data_dir returns production when inactive."""
        assert sandbox_manager.get_active_data_dir() == temp_data_dir


# =============================================================================
# Enter Sandbox Tests
# =============================================================================


class TestEnterSandbox:
    """Tests for enter_sandbox method."""

    @pytest.mark.asyncio
    async def test_enter_sandbox_success(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test successful sandbox entry."""
        result = await sandbox_manager.enter_sandbox()

        assert result.success is True
        assert result.operation == SandboxOperation.ENTER
        assert sandbox_manager.is_sandbox_mode() is True
        assert sandbox_manager.state == SandboxState.ACTIVE
        assert sandbox_manager.metadata is not None

    @pytest.mark.asyncio
    async def test_enter_sandbox_copies_data(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that sandbox entry copies production data."""
        await sandbox_manager.enter_sandbox(copy_data=True)

        # Verify files were copied
        assert (temp_sandbox_dir / "users.json").exists()
        assert (temp_sandbox_dir / "roles.json").exists()

    @pytest.mark.asyncio
    async def test_enter_sandbox_without_copy(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test sandbox entry without copying data."""
        result = await sandbox_manager.enter_sandbox(copy_data=False)

        assert result.success is True
        assert sandbox_manager.is_sandbox_mode() is True
        # Directory should be created but no files copied
        assert temp_sandbox_dir.exists()

    @pytest.mark.asyncio
    async def test_enter_sandbox_with_user_id(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test sandbox entry with user tracking."""
        await sandbox_manager.enter_sandbox(user_id="test_user_123")

        assert sandbox_manager.metadata is not None
        assert sandbox_manager.metadata.user_id == "test_user_123"

    @pytest.mark.asyncio
    async def test_enter_sandbox_already_active(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that entering sandbox while active raises error."""
        await sandbox_manager.enter_sandbox()

        with pytest.raises(SandboxAlreadyActiveError):
            await sandbox_manager.enter_sandbox()

    @pytest.mark.asyncio
    async def test_enter_sandbox_updates_statistics(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that sandbox entry updates statistics."""
        initial_enters = sandbox_manager.statistics.total_enters

        await sandbox_manager.enter_sandbox()

        assert sandbox_manager.statistics.total_enters == initial_enters + 1

    @pytest.mark.asyncio
    async def test_enter_sandbox_creates_metadata_file(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that metadata file is created."""
        await sandbox_manager.enter_sandbox()

        metadata_file = temp_sandbox_dir / ".sandbox_metadata.json"
        assert metadata_file.exists()

    @pytest.mark.asyncio
    async def test_enter_sandbox_result_metadata(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that result contains expected metadata."""
        result = await sandbox_manager.enter_sandbox()

        assert "sandbox_id" in result.metadata
        assert "files_copied" in result.metadata
        assert "total_size_bytes" in result.metadata


# =============================================================================
# Exit Sandbox Tests
# =============================================================================


class TestExitSandbox:
    """Tests for exit_sandbox method."""

    @pytest.mark.asyncio
    async def test_exit_sandbox_success(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test successful sandbox exit."""
        await sandbox_manager.enter_sandbox()
        result = await sandbox_manager.exit_sandbox()

        assert result.success is True
        assert result.operation == SandboxOperation.EXIT
        assert sandbox_manager.is_sandbox_mode() is False
        assert sandbox_manager.state == SandboxState.INACTIVE

    @pytest.mark.asyncio
    async def test_exit_sandbox_not_active(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that exiting when not active raises error."""
        with pytest.raises(SandboxNotActiveError):
            await sandbox_manager.exit_sandbox()

    @pytest.mark.asyncio
    async def test_exit_sandbox_requires_confirmation(
        self,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that confirmation is required when configured."""
        config = SandboxConfig(
            sandbox_data_dir=temp_sandbox_dir,
            confirm_on_exit=True,
        )
        manager = SandboxManager(
            production_data_dir=temp_data_dir,
            config=config,
        )

        await manager.enter_sandbox()

        with pytest.raises(SandboxConfirmationRequiredError):
            await manager.exit_sandbox(confirm=False)

    @pytest.mark.asyncio
    async def test_exit_sandbox_with_confirmation(
        self,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test exit succeeds with confirmation."""
        config = SandboxConfig(
            sandbox_data_dir=temp_sandbox_dir,
            confirm_on_exit=True,
        )
        manager = SandboxManager(
            production_data_dir=temp_data_dir,
            config=config,
        )

        await manager.enter_sandbox()
        result = await manager.exit_sandbox(confirm=True)

        assert result.success is True

    @pytest.mark.asyncio
    async def test_exit_sandbox_discards_changes(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that exit discards sandbox data by default."""
        await sandbox_manager.enter_sandbox()

        # Verify sandbox directory exists
        assert temp_sandbox_dir.exists()

        await sandbox_manager.exit_sandbox(discard_changes=True)

        # Verify sandbox directory was cleaned up
        assert not temp_sandbox_dir.exists()

    @pytest.mark.asyncio
    async def test_exit_sandbox_updates_statistics(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that exit updates statistics."""
        await sandbox_manager.enter_sandbox()
        initial_exits = sandbox_manager.statistics.total_exits

        await sandbox_manager.exit_sandbox()

        assert sandbox_manager.statistics.total_exits == initial_exits + 1

    @pytest.mark.asyncio
    async def test_exit_sandbox_clears_metadata(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that exit clears metadata."""
        await sandbox_manager.enter_sandbox()
        assert sandbox_manager.metadata is not None

        await sandbox_manager.exit_sandbox()
        assert sandbox_manager.metadata is None


# =============================================================================
# Reset Sandbox Tests
# =============================================================================


class TestResetSandbox:
    """Tests for reset_sandbox method."""

    @pytest.mark.asyncio
    async def test_reset_sandbox_success(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test successful sandbox reset."""
        await sandbox_manager.enter_sandbox()
        result = await sandbox_manager.reset_sandbox(confirm=True)

        assert result.success is True
        assert result.operation == SandboxOperation.RESET

    @pytest.mark.asyncio
    async def test_reset_sandbox_not_active(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that reset when not active raises error."""
        with pytest.raises(SandboxNotActiveError):
            await sandbox_manager.reset_sandbox(confirm=True)

    @pytest.mark.asyncio
    async def test_reset_sandbox_requires_confirmation(
        self,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that confirmation is required for reset."""
        config = SandboxConfig(
            sandbox_data_dir=temp_sandbox_dir,
            confirm_on_exit=False,
            confirm_on_discard=True,
        )
        manager = SandboxManager(
            production_data_dir=temp_data_dir,
            config=config,
        )

        await manager.enter_sandbox()

        with pytest.raises(SandboxConfirmationRequiredError):
            await manager.reset_sandbox(confirm=False)

    @pytest.mark.asyncio
    async def test_reset_sandbox_recopies_data(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that reset re-copies production data."""
        await sandbox_manager.enter_sandbox()

        # Modify a sandbox file
        users_file = temp_sandbox_dir / "users.json"
        with users_file.open("w", encoding="utf-8") as f:
            json.dump({"users": [{"id": "modified"}]}, f)

        # Reset sandbox
        await sandbox_manager.reset_sandbox(confirm=True)

        # Verify original data was restored
        with users_file.open("r", encoding="utf-8") as f:
            data = json.load(f)
            assert data["users"][0]["username"] == "test_user"

    @pytest.mark.asyncio
    async def test_reset_sandbox_updates_metadata(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that reset updates metadata."""
        await sandbox_manager.enter_sandbox()
        initial_op_count = sandbox_manager.metadata.operation_count

        await sandbox_manager.reset_sandbox(confirm=True)

        assert sandbox_manager.metadata.operation_count == initial_op_count + 1


# =============================================================================
# Apply to Production Tests
# =============================================================================


class TestApplyToProduction:
    """Tests for apply_to_production method."""

    @pytest.mark.asyncio
    async def test_apply_success(
        self,
        sandbox_manager: SandboxManager,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test successful apply to production."""
        await sandbox_manager.enter_sandbox()

        # Modify sandbox data
        sandbox_users = temp_sandbox_dir / "users.json"
        with sandbox_users.open("w", encoding="utf-8") as f:
            json.dump({"users": [{"id": "new_user", "username": "applied"}]}, f)

        result = await sandbox_manager.apply_to_production(confirm=True)

        assert result.success is True
        assert result.operation == SandboxOperation.APPLY

        # Verify production was updated
        prod_users = temp_data_dir / "users.json"
        with prod_users.open("r", encoding="utf-8") as f:
            data = json.load(f)
            assert data["users"][0]["username"] == "applied"

    @pytest.mark.asyncio
    async def test_apply_not_active(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that apply when not active raises error."""
        with pytest.raises(SandboxNotActiveError):
            await sandbox_manager.apply_to_production(confirm=True)

    @pytest.mark.asyncio
    async def test_apply_requires_confirmation(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that apply requires confirmation."""
        await sandbox_manager.enter_sandbox()

        with pytest.raises(SandboxConfirmationRequiredError):
            await sandbox_manager.apply_to_production(confirm=False)

    @pytest.mark.asyncio
    async def test_apply_disabled_by_default(
        self,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that apply is disabled by default."""
        config = SandboxConfig(
            sandbox_data_dir=temp_sandbox_dir,
            allow_apply_to_production=False,
            confirm_on_exit=False,
        )
        manager = SandboxManager(
            production_data_dir=temp_data_dir,
            config=config,
        )

        await manager.enter_sandbox()

        with pytest.raises(SandboxError, match="disabled"):
            await manager.apply_to_production(confirm=True)

    @pytest.mark.asyncio
    async def test_apply_updates_statistics(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that apply updates statistics."""
        await sandbox_manager.enter_sandbox()
        initial_applies = sandbox_manager.statistics.total_applies

        await sandbox_manager.apply_to_production(confirm=True)

        assert sandbox_manager.statistics.total_applies == initial_applies + 1


# =============================================================================
# Callback Tests
# =============================================================================


class TestCallbacks:
    """Tests for callback functionality."""

    @pytest.mark.asyncio
    async def test_state_callback_on_enter(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test state callback is called on enter."""
        callback_calls: list[tuple[SandboxState, dict]] = []

        def state_callback(state: SandboxState, metadata: dict) -> None:
            callback_calls.append((state, metadata))

        sandbox_manager.add_state_callback(state_callback)
        await sandbox_manager.enter_sandbox()

        # Should have been called during activation
        assert len(callback_calls) >= 2  # Starting and complete
        assert any(
            meta.get("operation") == "enter_complete" for _, meta in callback_calls
        )

    @pytest.mark.asyncio
    async def test_indicator_callback_on_enter(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test indicator callback is called on enter."""
        indicator_calls: list[tuple[bool, Path | None]] = []

        def indicator_callback(is_active: bool, path: Path | None) -> None:
            indicator_calls.append((is_active, path))

        sandbox_manager.add_indicator_callback(indicator_callback)
        await sandbox_manager.enter_sandbox()

        # Should have been called with active=True
        assert any(is_active for is_active, _ in indicator_calls)

    @pytest.mark.asyncio
    async def test_indicator_callback_on_exit(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test indicator callback is called on exit."""
        indicator_calls: list[tuple[bool, Path | None]] = []

        def indicator_callback(is_active: bool, path: Path | None) -> None:
            indicator_calls.append((is_active, path))

        await sandbox_manager.enter_sandbox()
        sandbox_manager.add_indicator_callback(indicator_callback)
        await sandbox_manager.exit_sandbox()

        # Should have been called with active=False
        assert any(not is_active for is_active, _ in indicator_calls)

    def test_remove_state_callback(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test removing state callback."""
        callback = MagicMock()
        sandbox_manager.add_state_callback(callback)
        sandbox_manager.remove_state_callback(callback)

        assert callback not in sandbox_manager._state_callbacks

    def test_remove_indicator_callback(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test removing indicator callback."""
        callback = MagicMock()
        sandbox_manager.add_indicator_callback(callback)
        sandbox_manager.remove_indicator_callback(callback)

        assert callback not in sandbox_manager._indicator_callbacks

    @pytest.mark.asyncio
    async def test_callback_error_handling(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that callback errors don't break sandbox operations."""

        def bad_callback(state: SandboxState, metadata: dict) -> None:
            raise RuntimeError("Callback error")

        sandbox_manager.add_state_callback(bad_callback)

        # Should not raise despite callback error
        result = await sandbox_manager.enter_sandbox()
        assert result.success is True


# =============================================================================
# Get Sandbox Info Tests
# =============================================================================


class TestGetSandboxInfo:
    """Tests for get_sandbox_info method."""

    @pytest.mark.asyncio
    async def test_info_when_inactive(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test info when sandbox is inactive."""
        info = await sandbox_manager.get_sandbox_info()

        assert info["state"] == "INACTIVE"
        assert info["is_active"] is False
        assert "metadata" not in info

    @pytest.mark.asyncio
    async def test_info_when_active(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test info when sandbox is active."""
        await sandbox_manager.enter_sandbox()
        info = await sandbox_manager.get_sandbox_info()

        assert info["state"] == "ACTIVE"
        assert info["is_active"] is True
        assert "metadata" in info
        assert "statistics" in info

    @pytest.mark.asyncio
    async def test_info_contains_paths(
        self,
        sandbox_manager: SandboxManager,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test info contains correct paths."""
        info = await sandbox_manager.get_sandbox_info()

        assert info["production_data_dir"] == str(temp_data_dir)
        assert info["sandbox_data_dir"] == str(temp_sandbox_dir)


# =============================================================================
# File Path Tests
# =============================================================================


class TestGetFilePath:
    """Tests for get_file_path method."""

    def test_file_path_when_inactive(
        self,
        sandbox_manager: SandboxManager,
        temp_data_dir: Path,
    ) -> None:
        """Test file path returns production path when inactive."""
        path = sandbox_manager.get_file_path("users.json")
        assert path == temp_data_dir / "users.json"

    @pytest.mark.asyncio
    async def test_file_path_when_active(
        self,
        sandbox_manager: SandboxManager,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test file path returns sandbox path when active."""
        await sandbox_manager.enter_sandbox()
        path = sandbox_manager.get_file_path("users.json")
        assert path == temp_sandbox_dir / "users.json"


# =============================================================================
# Record Operation Tests
# =============================================================================


class TestRecordOperation:
    """Tests for record_operation method."""

    @pytest.mark.asyncio
    async def test_record_operation_increments_count(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that record_operation increments operation count."""
        await sandbox_manager.enter_sandbox()
        initial_count = sandbox_manager.metadata.operation_count

        await sandbox_manager.record_operation()

        assert sandbox_manager.metadata.operation_count == initial_count + 1

    @pytest.mark.asyncio
    async def test_record_operation_updates_timestamp(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that record_operation updates last_modified."""
        await sandbox_manager.enter_sandbox()
        initial_time = sandbox_manager.metadata.last_modified

        # Small delay to ensure timestamp changes
        import asyncio

        await asyncio.sleep(0.01)

        await sandbox_manager.record_operation()

        assert sandbox_manager.metadata.last_modified >= initial_time


# =============================================================================
# Factory Function Tests
# =============================================================================


class TestFactoryFunctions:
    """Tests for factory functions."""

    def test_create_sandbox_manager(self, temp_data_dir: Path) -> None:
        """Test create_sandbox_manager function."""
        manager = create_sandbox_manager(temp_data_dir)

        assert isinstance(manager, SandboxManager)
        assert manager.production_data_dir == temp_data_dir

    def test_create_sandbox_manager_with_config(
        self,
        temp_data_dir: Path,
        sandbox_config: SandboxConfig,
    ) -> None:
        """Test create_sandbox_manager with custom config."""
        manager = create_sandbox_manager(
            temp_data_dir,
            config=sandbox_config,
        )

        assert manager.config == sandbox_config

    def test_create_sandbox_manager_with_string_path(
        self,
        temp_data_dir: Path,
    ) -> None:
        """Test create_sandbox_manager with string path."""
        manager = create_sandbox_manager(str(temp_data_dir))

        assert manager.production_data_dir == temp_data_dir

    def test_create_sandbox_config(self) -> None:
        """Test create_sandbox_config function."""
        config = create_sandbox_config()

        assert isinstance(config, SandboxConfig)

    def test_create_sandbox_config_with_custom_dir(
        self,
        tmp_path: Path,
    ) -> None:
        """Test create_sandbox_config with custom directory."""
        custom_dir = tmp_path / "custom"
        config = create_sandbox_config(sandbox_data_dir=custom_dir)

        assert config.sandbox_data_dir == custom_dir

    def test_create_sandbox_config_with_kwargs(self) -> None:
        """Test create_sandbox_config with additional kwargs."""
        config = create_sandbox_config(
            auto_copy_on_enter=False,
            max_sandbox_size_mb=50,
        )

        assert config.auto_copy_on_enter is False
        assert config.max_sandbox_size_mb == 50


# =============================================================================
# Edge Cases and Error Handling Tests
# =============================================================================


class TestEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_enter_exit_multiple_times(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test entering and exiting sandbox multiple times."""
        for _ in range(3):
            await sandbox_manager.enter_sandbox()
            assert sandbox_manager.is_sandbox_mode() is True

            await sandbox_manager.exit_sandbox()
            assert sandbox_manager.is_sandbox_mode() is False

        assert sandbox_manager.statistics.total_enters == 3
        assert sandbox_manager.statistics.total_exits == 3

    @pytest.mark.asyncio
    async def test_get_active_data_dir_after_enter_exit(
        self,
        sandbox_manager: SandboxManager,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test get_active_data_dir returns correct path after transitions."""
        # Initially production
        assert sandbox_manager.get_active_data_dir() == temp_data_dir

        # Enter sandbox
        await sandbox_manager.enter_sandbox()
        assert sandbox_manager.get_active_data_dir() == temp_sandbox_dir

        # Exit sandbox
        await sandbox_manager.exit_sandbox()
        assert sandbox_manager.get_active_data_dir() == temp_data_dir

    @pytest.mark.asyncio
    async def test_empty_production_directory(
        self,
        tmp_path: Path,
    ) -> None:
        """Test handling empty production directory."""
        empty_dir = tmp_path / "empty_production"
        empty_dir.mkdir()

        sandbox_dir = tmp_path / "sandbox"
        config = SandboxConfig(sandbox_data_dir=sandbox_dir, confirm_on_exit=False)
        manager = SandboxManager(production_data_dir=empty_dir, config=config)

        result = await manager.enter_sandbox()

        assert result.success is True
        assert result.metadata["files_copied"] == 0

    @pytest.mark.asyncio
    async def test_confirmation_error_contains_operation(
        self,
        temp_data_dir: Path,
        temp_sandbox_dir: Path,
    ) -> None:
        """Test that confirmation errors contain the operation type."""
        config = SandboxConfig(
            sandbox_data_dir=temp_sandbox_dir,
            confirm_on_exit=True,
        )
        manager = SandboxManager(production_data_dir=temp_data_dir, config=config)

        await manager.enter_sandbox()

        try:
            await manager.exit_sandbox(confirm=False)
            pytest.fail("Should have raised SandboxConfirmationRequiredError")
        except SandboxConfirmationRequiredError as e:
            assert e.operation == SandboxOperation.EXIT


# =============================================================================
# SandboxOperationResult Tests
# =============================================================================


class TestSandboxOperationResult:
    """Tests for SandboxOperationResult dataclass."""

    def test_successful_result(self) -> None:
        """Test creating a successful result."""
        result = SandboxOperationResult(
            success=True,
            operation=SandboxOperation.ENTER,
            message="Sandbox activated",
            metadata={"sandbox_id": "test-123"},
            duration_ms=150.5,
        )

        assert result.success is True
        assert result.operation == SandboxOperation.ENTER
        assert result.message == "Sandbox activated"
        assert result.metadata["sandbox_id"] == "test-123"
        assert result.duration_ms == 150.5
        assert result.error is None

    def test_failed_result(self) -> None:
        """Test creating a failed result."""
        result = SandboxOperationResult(
            success=False,
            operation=SandboxOperation.ENTER,
            message="Failed to activate",
            error="Permission denied",
        )

        assert result.success is False
        assert result.error == "Permission denied"


# =============================================================================
# SandboxStatistics Tests
# =============================================================================


class TestSandboxStatistics:
    """Tests for SandboxStatistics dataclass."""

    def test_default_values(self) -> None:
        """Test default statistics values."""
        stats = SandboxStatistics()

        assert stats.total_enters == 0
        assert stats.total_exits == 0
        assert stats.total_discards == 0
        assert stats.total_applies == 0
        assert stats.current_size_bytes == 0
        assert stats.peak_size_bytes == 0
        assert stats.current_file_count == 0
        assert stats.last_activity is None

    @pytest.mark.asyncio
    async def test_statistics_tracking(
        self,
        sandbox_manager: SandboxManager,
    ) -> None:
        """Test that statistics are tracked correctly."""
        # Initial state
        assert sandbox_manager.statistics.total_enters == 0

        # Enter sandbox
        await sandbox_manager.enter_sandbox()
        assert sandbox_manager.statistics.total_enters == 1
        assert sandbox_manager.statistics.current_size_bytes > 0

        # Exit sandbox
        await sandbox_manager.exit_sandbox()
        assert sandbox_manager.statistics.total_exits == 1
        assert sandbox_manager.statistics.total_discards == 1
        assert sandbox_manager.statistics.current_size_bytes == 0

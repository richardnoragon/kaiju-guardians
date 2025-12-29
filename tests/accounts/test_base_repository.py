"""Unit tests for BaseJSONRepository.

This module provides comprehensive tests for the BaseJSONRepository class
including file operations, caching, locking, schema validation, and backup management.

Test Classes:
    - TestUtcNowHelper: Tests for _utcnow() helper function
    - TestJSONFileLock: Tests for file locking mechanism
    - TestBaseJSONRepositoryInit: Tests for repository initialization
    - TestBaseJSONRepositoryFileOperations: Tests for load/save operations
    - TestBaseJSONRepositoryCRUD: Tests for create/read/update/delete operations
    - TestBaseJSONRepositorySearch: Tests for search and filter operations
    - TestBaseJSONRepositoryCache: Tests for cache management
    - TestBaseJSONRepositoryBackup: Tests for backup management
    - TestBaseJSONRepositoryValidation: Tests for schema validation
    - TestBaseJSONRepositoryConcurrency: Tests for concurrent access
    - TestBaseJSONRepositoryEdgeCases: Tests for edge cases and error handling
    - TestRepositoryExceptions: Tests for custom exception classes
"""

import asyncio
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from kaiju_guardians.accounts.exceptions import SchemaValidationError
from kaiju_guardians.accounts.repositories.base_repository import (
    BaseJSONRepository,
    DataCorruptionError,
    FileLockError,
    JSONFileLock,
    RepositoryError,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_file(temp_dir):
    """Create a temporary JSON file path."""
    return temp_dir / "test_data.json"


@pytest.fixture
def sample_items():
    """Sample items for testing."""
    return [
        {
            "id": "item-001",
            "name": "First Item",
            "value": 100,
            "is_active": True,
        },
        {
            "id": "item-002",
            "name": "Second Item",
            "value": 200,
            "is_active": False,
        },
        {
            "id": "item-003",
            "name": "Third Item",
            "value": 300,
            "is_active": True,
        },
    ]


@pytest.fixture
def populated_file(temp_file, sample_items):
    """Create a JSON file with sample data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_items, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a BaseJSONRepository instance."""
    return BaseJSONRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
        enable_validation=False,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return BaseJSONRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
        enable_validation=False,
    )


# =============================================================================
# Test _utcnow() Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for the _utcnow() helper function."""

    def test_returns_datetime(self):
        """_utcnow should return a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_has_utc_timezone(self):
        """_utcnow should return datetime with UTC timezone."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc

    def test_is_close_to_current_time(self):
        """_utcnow should return time close to current time."""
        before = datetime.now(timezone.utc)
        result = _utcnow()
        after = datetime.now(timezone.utc)
        assert before <= result <= after

    def test_returns_different_values_over_time(self):
        """_utcnow should return different values over time."""
        result1 = _utcnow()
        # Small delay to ensure different timestamp
        import time

        time.sleep(0.001)
        result2 = _utcnow()
        assert result1 <= result2


# =============================================================================
# Test JSONFileLock
# =============================================================================


class TestJSONFileLock:
    """Tests for JSONFileLock class."""

    def test_init_creates_lock_path(self, temp_file):
        """Lock should create a lock path with .lock suffix."""
        lock = JSONFileLock(temp_file)
        assert lock.lock_path == temp_file.with_suffix(".json.lock")

    def test_init_default_timeout(self, temp_file):
        """Lock should have default timeout of 10 seconds."""
        lock = JSONFileLock(temp_file)
        assert lock.timeout == 10.0

    def test_init_custom_timeout(self, temp_file):
        """Lock should accept custom timeout."""
        lock = JSONFileLock(temp_file, timeout=5.0)
        assert lock.timeout == 5.0

    def test_init_negative_timeout_raises(self, temp_file):
        """Lock should raise ValueError for negative timeout."""
        with pytest.raises(ValueError, match="non-negative"):
            JSONFileLock(temp_file, timeout=-1.0)

    @pytest.mark.asyncio
    async def test_acquire_creates_lock_file(self, temp_file):
        """Acquiring lock should create lock file."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        lock = JSONFileLock(temp_file)
        result = await lock.acquire()
        try:
            assert result is True
            assert lock.lock_path.exists()
            assert lock.is_locked is True
        finally:
            lock.release()

    @pytest.mark.asyncio
    async def test_release_removes_lock_file(self, temp_file):
        """Releasing lock should remove lock file."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        lock = JSONFileLock(temp_file)
        await lock.acquire()
        lock.release()
        assert not lock.lock_path.exists()
        assert lock.is_locked is False

    @pytest.mark.asyncio
    async def test_release_multiple_times_safe(self, temp_file):
        """Releasing lock multiple times should be safe."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        lock = JSONFileLock(temp_file)
        await lock.acquire()
        lock.release()
        lock.release()  # Should not raise
        assert lock.is_locked is False

    @pytest.mark.asyncio
    async def test_context_manager_acquires_and_releases(self, temp_file):
        """Context manager should acquire and release lock."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        lock = JSONFileLock(temp_file)
        async with lock:
            assert lock.is_locked is True
            assert lock.lock_path.exists()
        assert lock.is_locked is False
        assert not lock.lock_path.exists()

    @pytest.mark.asyncio
    async def test_context_manager_raises_on_timeout(self, temp_file):
        """Context manager should raise FileLockError on timeout."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        lock1 = JSONFileLock(temp_file, timeout=0.1)
        lock2 = JSONFileLock(temp_file, timeout=0.1)

        await lock1.acquire()
        try:
            with pytest.raises(FileLockError):
                async with lock2:
                    pass
        finally:
            lock1.release()

    @pytest.mark.asyncio
    async def test_stale_lock_is_removed(self, temp_file):
        """Stale locks (older than 60s) should be removed."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        lock = JSONFileLock(temp_file)

        # Create a stale lock file
        lock.lock_path.write_text("stale", encoding="utf-8")
        # Set modification time to old
        import os

        old_time = asyncio.get_event_loop().time() - 120  # 2 minutes ago
        os.utime(lock.lock_path, (old_time, old_time))

        # Should be able to acquire despite stale lock
        result = await lock.acquire()
        try:
            assert result is True
        finally:
            lock.release()


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestBaseJSONRepositoryInit:
    """Tests for BaseJSONRepository initialization."""

    def test_init_with_path(self, temp_file):
        """Repository should accept file path."""
        repo = BaseJSONRepository(temp_file)
        assert repo.file_path == temp_file

    def test_init_with_string_path(self, temp_dir):
        """Repository should accept string path."""
        path_str = str(temp_dir / "data.json")
        repo = BaseJSONRepository(Path(path_str))
        assert repo.file_path == Path(path_str)

    def test_init_with_schema_name(self, temp_file):
        """Repository should accept schema name."""
        repo = BaseJSONRepository(temp_file, schema_name="user")
        assert repo.schema_name == "user"

    def test_init_with_backup_count(self, temp_file):
        """Repository should accept backup count."""
        repo = BaseJSONRepository(temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_init_negative_backup_count_raises(self, temp_file):
        """Repository should raise ValueError for negative backup count."""
        with pytest.raises(ValueError, match="non-negative"):
            BaseJSONRepository(temp_file, backup_count=-1)

    def test_init_zero_backup_count_allowed(self, temp_file):
        """Repository should allow zero backup count."""
        repo = BaseJSONRepository(temp_file, backup_count=0)
        assert repo.backup_count == 0

    def test_init_default_values(self, temp_file):
        """Repository should have sensible defaults."""
        repo = BaseJSONRepository(temp_file)
        assert repo.backup_count == 5
        assert repo.enable_validation is True
        assert repo.schema_name is None
        assert repo._cache == []
        assert repo._cache_by_id == {}
        assert repo._dirty is False
        assert repo._cache_loaded is False

    def test_init_enable_validation(self, temp_file):
        """Repository should accept enable_validation flag."""
        repo = BaseJSONRepository(temp_file, enable_validation=False)
        assert repo.enable_validation is False

    def test_init_schema_directory(self, temp_file, temp_dir):
        """Repository should accept custom schema directory."""
        repo = BaseJSONRepository(temp_file, schema_directory=temp_dir)
        assert repo.schema_directory == temp_dir


# =============================================================================
# Test File Operations
# =============================================================================


class TestBaseJSONRepositoryFileOperations:
    """Tests for file load/save operations."""

    @pytest.mark.asyncio
    async def test_ensure_file_exists_creates_directory(self, temp_dir):
        """ensure_file_exists should create parent directories."""
        nested_path = temp_dir / "a" / "b" / "c" / "data.json"
        repo = BaseJSONRepository(nested_path)
        await repo.ensure_file_exists()
        assert nested_path.exists()

    @pytest.mark.asyncio
    async def test_ensure_file_exists_creates_empty_array(self, temp_file):
        """ensure_file_exists should create file with empty array."""
        repo = BaseJSONRepository(temp_file)
        await repo.ensure_file_exists()
        with open(temp_file, "r") as f:
            data = json.load(f)
        assert data == []

    @pytest.mark.asyncio
    async def test_ensure_file_exists_idempotent(self, populated_file, sample_items):
        """ensure_file_exists should not overwrite existing file."""
        repo = BaseJSONRepository(populated_file)
        await repo.ensure_file_exists()
        with open(populated_file, "r") as f:
            data = json.load(f)
        assert data == sample_items

    @pytest.mark.asyncio
    async def test_load_json_returns_data(self, populated_repository, sample_items):
        """_load_json should return file contents."""
        data = await populated_repository._load_json()
        assert data == sample_items

    @pytest.mark.asyncio
    async def test_load_json_returns_empty_for_missing_file(self, repository):
        """_load_json should return empty list for missing file."""
        data = await repository._load_json()
        assert data == []

    @pytest.mark.asyncio
    async def test_load_json_raises_on_invalid_json(self, temp_file):
        """_load_json should raise DataCorruptionError for invalid JSON."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        temp_file.write_text("not valid json{{{", encoding="utf-8")
        repo = BaseJSONRepository(temp_file)
        with pytest.raises(DataCorruptionError, match="Invalid JSON"):
            await repo._load_json()

    @pytest.mark.asyncio
    async def test_load_json_raises_on_non_array(self, temp_file):
        """_load_json should raise DataCorruptionError for non-array JSON."""
        temp_file.parent.mkdir(parents=True, exist_ok=True)
        temp_file.write_text('{"not": "array"}', encoding="utf-8")
        repo = BaseJSONRepository(temp_file)
        with pytest.raises(DataCorruptionError, match="Expected JSON array"):
            await repo._load_json()

    @pytest.mark.asyncio
    async def test_save_json_creates_file(self, repository, sample_items):
        """_save_json should create file with data."""
        await repository._save_json(sample_items)
        with open(repository.file_path, "r") as f:
            data = json.load(f)
        assert data == sample_items

    @pytest.mark.asyncio
    async def test_save_json_overwrites_file(self, populated_repository):
        """_save_json should overwrite existing file."""
        new_data = [{"id": "new-item", "name": "New"}]
        await populated_repository._save_json(new_data)
        with open(populated_repository.file_path, "r") as f:
            data = json.load(f)
        assert data == new_data


# =============================================================================
# Test CRUD Operations
# =============================================================================


class TestBaseJSONRepositoryCRUD:
    """Tests for create/read/update/delete operations."""

    @pytest.mark.asyncio
    async def test_create_adds_item(self, repository):
        """create should add item to repository."""
        await repository.ensure_file_exists()
        item = {"id": "test-001", "name": "Test Item"}
        result = await repository.create(item)
        assert result == item
        assert await repository.get_by_id("test-001") == item

    @pytest.mark.asyncio
    async def test_create_without_id_raises(self, repository):
        """create should raise ValueError for item without id."""
        await repository.ensure_file_exists()
        with pytest.raises(ValueError, match="'id' field"):
            await repository.create({"name": "No ID"})

    @pytest.mark.asyncio
    async def test_create_duplicate_id_raises(self, repository):
        """create should raise ValueError for duplicate id."""
        await repository.ensure_file_exists()
        item = {"id": "test-001", "name": "Test"}
        await repository.create(item)
        with pytest.raises(ValueError, match="already exists"):
            await repository.create({"id": "test-001", "name": "Duplicate"})

    @pytest.mark.asyncio
    async def test_get_by_id_returns_item(self, populated_repository):
        """get_by_id should return item if found."""
        item = await populated_repository.get_by_id("item-001")
        assert item is not None
        assert item["name"] == "First Item"

    @pytest.mark.asyncio
    async def test_get_by_id_returns_none_if_not_found(self, populated_repository):
        """get_by_id should return None if not found."""
        item = await populated_repository.get_by_id("nonexistent")
        assert item is None

    @pytest.mark.asyncio
    async def test_exists_returns_true_if_exists(self, populated_repository):
        """exists should return True if item exists."""
        assert await populated_repository.exists("item-001") is True

    @pytest.mark.asyncio
    async def test_exists_returns_false_if_not_exists(self, populated_repository):
        """exists should return False if item doesn't exist."""
        assert await populated_repository.exists("nonexistent") is False

    @pytest.mark.asyncio
    async def test_update_modifies_item(self, populated_repository):
        """update should modify existing item."""
        updated = {"id": "item-001", "name": "Updated Name", "value": 999}
        result = await populated_repository.update(updated)
        assert result["name"] == "Updated Name"
        assert result["value"] == 999

    @pytest.mark.asyncio
    async def test_update_returns_none_if_not_found(self, populated_repository):
        """update should return None if item not found."""
        result = await populated_repository.update({"id": "nonexistent"})
        assert result is None

    @pytest.mark.asyncio
    async def test_update_without_id_returns_none(self, populated_repository):
        """update should return None for item without id."""
        result = await populated_repository.update({"name": "No ID"})
        assert result is None

    @pytest.mark.asyncio
    async def test_upsert_creates_new_item(self, repository):
        """upsert should create new item if not exists."""
        await repository.ensure_file_exists()
        item = {"id": "new-001", "name": "New Item"}
        result = await repository.upsert(item)
        assert result == item
        assert await repository.get_by_id("new-001") == item

    @pytest.mark.asyncio
    async def test_upsert_updates_existing_item(self, populated_repository):
        """upsert should update existing item."""
        updated = {"id": "item-001", "name": "Upserted"}
        result = await populated_repository.upsert(updated)
        assert result["name"] == "Upserted"

    @pytest.mark.asyncio
    async def test_upsert_without_id_raises(self, repository):
        """upsert should raise ValueError for item without id."""
        await repository.ensure_file_exists()
        with pytest.raises(ValueError, match="'id' field"):
            await repository.upsert({"name": "No ID"})

    @pytest.mark.asyncio
    async def test_delete_removes_item(self, populated_repository):
        """delete should remove item from repository."""
        result = await populated_repository.delete("item-001")
        assert result is True
        assert await populated_repository.get_by_id("item-001") is None

    @pytest.mark.asyncio
    async def test_delete_returns_false_if_not_found(self, populated_repository):
        """delete should return False if item not found."""
        result = await populated_repository.delete("nonexistent")
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_many_removes_matching_items(self, populated_repository):
        """delete_many should remove all matching items."""
        count = await populated_repository.delete_many(
            lambda item: item.get("is_active") is True
        )
        assert count == 2
        remaining = await populated_repository.list_all()
        assert len(remaining) == 1
        assert remaining[0]["id"] == "item-002"

    @pytest.mark.asyncio
    async def test_delete_many_returns_zero_if_no_matches(self, populated_repository):
        """delete_many should return 0 if no items match."""
        count = await populated_repository.delete_many(
            lambda item: item.get("nonexistent") == "value"
        )
        assert count == 0

    @pytest.mark.asyncio
    async def test_clear_removes_all_items(self, populated_repository):
        """clear should remove all items."""
        await populated_repository.clear()
        items = await populated_repository.list_all()
        assert items == []


# =============================================================================
# Test Search Operations
# =============================================================================


class TestBaseJSONRepositorySearch:
    """Tests for search and filter operations."""

    @pytest.mark.asyncio
    async def test_list_all_returns_all_items(self, populated_repository, sample_items):
        """list_all should return all items."""
        items = await populated_repository.list_all()
        assert len(items) == len(sample_items)

    @pytest.mark.asyncio
    async def test_list_all_returns_copy(self, populated_repository):
        """list_all should return a copy of items."""
        items1 = await populated_repository.list_all()
        items2 = await populated_repository.list_all()
        assert items1 is not items2

    @pytest.mark.asyncio
    async def test_count_returns_item_count(self, populated_repository, sample_items):
        """count should return number of items."""
        count = await populated_repository.count()
        assert count == len(sample_items)

    @pytest.mark.asyncio
    async def test_count_returns_zero_for_empty(self, repository):
        """count should return 0 for empty repository."""
        await repository.ensure_file_exists()
        count = await repository.count()
        assert count == 0

    @pytest.mark.asyncio
    async def test_search_finds_matching_items(self, populated_repository):
        """search should find items matching query."""
        results = await populated_repository.search("First", field="name")
        assert len(results) == 1
        assert results[0]["id"] == "item-001"

    @pytest.mark.asyncio
    async def test_search_case_insensitive(self, populated_repository):
        """search should be case-insensitive."""
        results = await populated_repository.search("FIRST", field="name")
        assert len(results) == 1

    @pytest.mark.asyncio
    async def test_search_partial_match(self, populated_repository):
        """search should find partial matches."""
        results = await populated_repository.search("Item", field="name")
        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_search_no_matches(self, populated_repository):
        """search should return empty for no matches."""
        results = await populated_repository.search("Nonexistent", field="name")
        assert results == []

    @pytest.mark.asyncio
    async def test_find_returns_matching_items(self, populated_repository):
        """find should return items matching predicate."""
        results = await populated_repository.find(
            lambda item: item.get("value", 0) > 150
        )
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_find_one_returns_first_match(self, populated_repository):
        """find_one should return first matching item."""
        result = await populated_repository.find_one(
            lambda item: item.get("is_active") is True
        )
        assert result is not None
        assert result["id"] == "item-001"

    @pytest.mark.asyncio
    async def test_find_one_returns_none_if_no_match(self, populated_repository):
        """find_one should return None if no match."""
        result = await populated_repository.find_one(
            lambda item: item.get("nonexistent") == "value"
        )
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_field_returns_item(self, populated_repository):
        """get_by_field should return item with matching field."""
        result = await populated_repository.get_by_field("name", "Second Item")
        assert result is not None
        assert result["id"] == "item-002"

    @pytest.mark.asyncio
    async def test_get_by_field_returns_none_if_not_found(self, populated_repository):
        """get_by_field should return None if not found."""
        result = await populated_repository.get_by_field("name", "Nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_all_by_field_returns_all_matches(self, populated_repository):
        """get_all_by_field should return all matching items."""
        results = await populated_repository.get_all_by_field("is_active", True)
        assert len(results) == 2


# =============================================================================
# Test Cache Management
# =============================================================================


class TestBaseJSONRepositoryCache:
    """Tests for cache management."""

    @pytest.mark.asyncio
    async def test_cache_loaded_initially_false(self, repository):
        """is_cache_loaded should be False initially."""
        assert repository.is_cache_loaded is False

    @pytest.mark.asyncio
    async def test_cache_loaded_after_operation(self, populated_repository):
        """is_cache_loaded should be True after loading."""
        await populated_repository.list_all()
        assert populated_repository.is_cache_loaded is True

    @pytest.mark.asyncio
    async def test_is_dirty_initially_false(self, repository):
        """is_dirty should be False initially."""
        assert repository.is_dirty is False

    @pytest.mark.asyncio
    async def test_is_dirty_after_create(self, repository):
        """is_dirty should be False after create (auto-save)."""
        await repository.ensure_file_exists()
        await repository.create({"id": "test-001", "name": "Test"})
        # Note: create calls save_cache, so dirty should be False
        assert repository.is_dirty is False

    @pytest.mark.asyncio
    async def test_invalidate_cache_reloads_data(self, populated_repository):
        """_invalidate_cache should reload data from file."""
        # Load initial data
        await populated_repository.list_all()

        # Modify file directly
        with open(populated_repository.file_path, "w") as f:
            json.dump([{"id": "new-item", "name": "New"}], f)

        # Invalidate cache
        await populated_repository._invalidate_cache()

        # Should have new data
        items = await populated_repository.list_all()
        assert len(items) == 1
        assert items[0]["id"] == "new-item"

    @pytest.mark.asyncio
    async def test_reload_discards_changes(self, populated_repository):
        """reload should discard unsaved changes."""
        # Load and modify cache directly
        await populated_repository._ensure_cache()
        populated_repository._cache.append({"id": "temp", "name": "Temp"})
        populated_repository._mark_dirty()

        # Reload
        await populated_repository.reload()

        # Changes should be discarded
        assert await populated_repository.get_by_id("temp") is None

    @pytest.mark.asyncio
    async def test_flush_saves_changes(self, repository):
        """flush should save unsaved changes."""
        await repository.ensure_file_exists()
        await repository.create({"id": "test-001", "name": "Test"})

        # Modify cache directly
        repository._cache[0]["name"] = "Modified"
        repository._mark_dirty()

        await repository.flush()

        # Reload to verify persistence
        await repository.reload()
        item = await repository.get_by_id("test-001")
        assert item["name"] == "Modified"


# =============================================================================
# Test Backup Management
# =============================================================================


class TestBaseJSONRepositoryBackup:
    """Tests for backup management."""

    @pytest.mark.asyncio
    async def test_backup_created_on_save(self, populated_repository):
        """Backup should be created when saving."""
        # Ensure cache is loaded
        await populated_repository.list_all()

        # Modify and save
        await populated_repository.update({"id": "item-001", "name": "Modified"})

        # Check for backup files
        backups = populated_repository._get_backup_files()
        assert len(backups) >= 1

    @pytest.mark.asyncio
    async def test_backup_count_limit_respected(self, repository):
        """Should not create more backups than backup_count."""
        await repository.ensure_file_exists()

        # Create multiple saves
        for i in range(10):
            await repository.create({"id": f"item-{i:03d}", "name": f"Item {i}"})
            await repository.delete(f"item-{i:03d}")
            await repository._save_json(repository._cache, create_backup=True)

        backups = repository._get_backup_files()
        assert len(backups) <= repository.backup_count

    @pytest.mark.asyncio
    async def test_no_backup_when_disabled(self, temp_file):
        """No backup should be created when backup_count is 0."""
        repo = BaseJSONRepository(temp_file, backup_count=0)
        await repo.ensure_file_exists()

        # Make multiple changes
        for i in range(5):
            await repo.create({"id": f"item-{i}", "name": f"Item {i}"})

        backups = repo._get_backup_files()
        assert len(backups) == 0

    @pytest.mark.asyncio
    async def test_restore_from_backup(self, populated_repository, sample_items):
        """Should restore data from backup."""
        # Load and modify
        await populated_repository.list_all()
        await populated_repository.clear()

        # Wait for backup to exist
        backups = populated_repository._get_backup_files()
        if backups:
            result = await populated_repository.restore_from_backup(0)
            assert result is True
            items = await populated_repository.list_all()
            assert len(items) == len(sample_items)

    @pytest.mark.asyncio
    async def test_restore_from_invalid_index_returns_false(self, repository):
        """restore_from_backup should return False for invalid index."""
        await repository.ensure_file_exists()
        result = await repository.restore_from_backup(999)
        assert result is False


# =============================================================================
# Test Schema Validation
# =============================================================================


class TestBaseJSONRepositoryValidation:
    """Tests for schema validation."""

    @pytest.mark.asyncio
    async def test_validation_disabled_by_default_without_schema(self, repository):
        """Validation should be disabled without schema name."""
        await repository.ensure_file_exists()
        # Should not raise even with invalid data
        await repository.create({"id": "test", "invalid_field": "value"})

    @pytest.mark.asyncio
    async def test_get_schema_validator_returns_none_if_disabled(self, temp_file):
        """_get_schema_validator should return None if validation disabled."""
        repo = BaseJSONRepository(temp_file, enable_validation=False)
        assert repo._get_schema_validator() is None

    @pytest.mark.asyncio
    async def test_get_schema_validator_returns_none_without_schema_name(
        self, repository
    ):
        """_get_schema_validator should return None without schema_name."""
        assert repository._get_schema_validator() is None

    @pytest.mark.asyncio
    async def test_validation_with_mock_validator(self, temp_file):
        """Validation should use schema validator when enabled."""
        repo = BaseJSONRepository(
            temp_file,
            schema_name="user",
            enable_validation=True,
            schema_directory=Path("config/accounts/schemas"),
        )

        # Mock the validator
        mock_validator = MagicMock()
        mock_validator.validate.side_effect = SchemaValidationError("Invalid data")
        repo._schema_validator = mock_validator

        await repo.ensure_file_exists()

        with pytest.raises(SchemaValidationError):
            await repo.create({"id": "test", "name": "Test"})


# =============================================================================
# Test Concurrency
# =============================================================================


class TestBaseJSONRepositoryConcurrency:
    """Tests for concurrent access."""

    @pytest.mark.asyncio
    async def test_concurrent_reads(self, populated_repository):
        """Concurrent reads should not cause issues."""

        async def read_item(repo, item_id):
            return await repo.get_by_id(item_id)

        results = await asyncio.gather(
            read_item(populated_repository, "item-001"),
            read_item(populated_repository, "item-002"),
            read_item(populated_repository, "item-003"),
        )

        assert all(r is not None for r in results)

    @pytest.mark.asyncio
    async def test_concurrent_creates(self, repository):
        """Concurrent creates should not lose data."""
        await repository.ensure_file_exists()

        async def create_item(repo, item_id):
            await repo.create({"id": item_id, "name": f"Item {item_id}"})

        await asyncio.gather(
            create_item(repository, "item-001"),
            create_item(repository, "item-002"),
            create_item(repository, "item-003"),
        )

        count = await repository.count()
        assert count == 3


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestBaseJSONRepositoryEdgeCases:
    """Tests for edge cases and error handling."""

    @pytest.mark.asyncio
    async def test_empty_id_not_indexed(self, repository):
        """Items with empty id should not be indexed."""
        await repository.ensure_file_exists()
        # Write directly to file with empty id
        data = [{"id": "", "name": "Empty ID"}, {"name": "No ID"}]
        with open(repository.file_path, "w") as f:
            json.dump(data, f)

        await repository._invalidate_cache()
        assert "" not in repository._cache_by_id

    @pytest.mark.asyncio
    async def test_load_all_returns_copy(self, populated_repository):
        """load_all should return a copy of the cache."""
        items = await populated_repository.load_all()
        items.append({"id": "extra", "name": "Extra"})

        # Original cache should be unaffected
        original_items = await populated_repository.list_all()
        assert len(original_items) == 3

    @pytest.mark.asyncio
    async def test_unicode_content(self, repository):
        """Repository should handle Unicode content."""
        await repository.ensure_file_exists()
        item = {"id": "unicode-001", "name": "日本語テスト", "emoji": "🎮"}
        await repository.create(item)

        retrieved = await repository.get_by_id("unicode-001")
        assert retrieved["name"] == "日本語テスト"
        assert retrieved["emoji"] == "🎮"

    @pytest.mark.asyncio
    async def test_large_data_set(self, repository):
        """Repository should handle large data sets."""
        await repository.ensure_file_exists()

        # Create 1000 items
        for i in range(1000):
            await repository.create(
                {
                    "id": f"item-{i:04d}",
                    "name": f"Item {i}",
                    "value": i * 10,
                }
            )

        count = await repository.count()
        assert count == 1000

    def test_repr(self, repository):
        """__repr__ should return useful string."""
        repr_str = repr(repository)
        assert "BaseJSONRepository" in repr_str
        # Check file name is in repr (path separators may differ on Windows)
        assert repository.file_path.name in repr_str


# =============================================================================
# Test Custom Exceptions
# =============================================================================


class TestRepositoryExceptions:
    """Tests for custom exception classes."""

    def test_repository_error_message(self):
        """RepositoryError should store message."""
        error = RepositoryError("Test error", operation="test", file_path=Path("/test"))
        assert error.message == "Test error"
        assert error.operation == "test"
        assert error.file_path == Path("/test")
        assert str(error) == "Test error"

    def test_file_lock_error_timeout(self):
        """FileLockError should store timeout."""
        error = FileLockError("Lock failed", file_path=Path("/test"), timeout=5.0)
        assert error.timeout == 5.0
        assert error.operation == "lock"

    def test_data_corruption_error(self):
        """DataCorruptionError should have read operation."""
        error = DataCorruptionError("Corrupted", file_path=Path("/test"))
        assert error.operation == "read"


# =============================================================================
# Integration Tests
# =============================================================================


class TestBaseJSONRepositoryIntegration:
    """Integration tests for complete workflows."""

    @pytest.mark.asyncio
    async def test_full_lifecycle(self, temp_file):
        """Test complete create-read-update-delete lifecycle."""
        repo = BaseJSONRepository(temp_file)
        await repo.ensure_file_exists()

        # Create
        item = {"id": "lifecycle-001", "name": "Initial", "version": 1}
        created = await repo.create(item)
        assert created["name"] == "Initial"

        # Read
        retrieved = await repo.get_by_id("lifecycle-001")
        assert retrieved["name"] == "Initial"

        # Update
        retrieved["name"] = "Updated"
        retrieved["version"] = 2
        updated = await repo.update(retrieved)
        assert updated["name"] == "Updated"
        assert updated["version"] == 2

        # Delete
        deleted = await repo.delete("lifecycle-001")
        assert deleted is True

        # Verify deletion
        final = await repo.get_by_id("lifecycle-001")
        assert final is None

    @pytest.mark.asyncio
    async def test_persistence_across_instances(self, temp_file):
        """Data should persist across repository instances."""
        # First instance
        repo1 = BaseJSONRepository(temp_file)
        await repo1.ensure_file_exists()
        await repo1.create({"id": "persist-001", "name": "Persistent"})

        # Second instance
        repo2 = BaseJSONRepository(temp_file)
        item = await repo2.get_by_id("persist-001")
        assert item is not None
        assert item["name"] == "Persistent"

    @pytest.mark.asyncio
    async def test_backup_and_restore_workflow(self, temp_file):
        """Test backup creation and restoration workflow."""
        repo = BaseJSONRepository(temp_file, backup_count=3)
        await repo.ensure_file_exists()

        # Create initial data
        await repo.create({"id": "backup-001", "name": "Original"})

        # Modify data
        await repo.update({"id": "backup-001", "name": "Modified"})

        # Clear data
        await repo.clear()

        # Verify data is cleared
        items = await repo.list_all()
        assert len(items) == 0

        # Restore from backup
        backups = repo._get_backup_files()
        if backups:
            await repo.restore_from_backup(0)
            items = await repo.list_all()
            assert len(items) >= 1

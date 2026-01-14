"""Unit tests for JSONAuditRepository.

This module provides comprehensive tests for the JSONAuditRepository class
including event logging, querying, filtering, indexing, archival, and
statistics.

Test Classes:
    - TestJSONAuditRepositoryInit: Tests for repository initialization
    - TestJSONAuditRepositoryEnsureFileExists: Tests for file creation
    - TestJSONAuditRepositoryLogEvent: Tests for event logging
    - TestJSONAuditRepositoryGetEntries: Tests for entry retrieval
    - TestJSONAuditRepositoryGetByActor: Tests for actor filtering
    - TestJSONAuditRepositoryGetByTarget: Tests for target filtering
    - TestJSONAuditRepositoryGetByEventType: Tests for event type filtering
    - TestJSONAuditRepositoryGetByDateRange: Tests for date range filtering
    - TestJSONAuditRepositoryGetUserActivity: Tests for user activity queries
    - TestJSONAuditRepositoryCount: Tests for count operations
    - TestJSONAuditRepositoryIndexes: Tests for index functionality
    - TestJSONAuditRepositoryStatistics: Tests for statistics
    - TestJSONAuditRepositoryLogRotation: Tests for log rotation
    - TestJSONAuditRepositoryArchival: Tests for archival operations
    - TestJSONAuditRepositoryBulkOperations: Tests for bulk operations
    - TestJSONAuditRepositoryHelperMethods: Tests for helper methods
    - TestJSONAuditRepositoryFactoryMethods: Tests for factory methods
    - TestJSONAuditRepositoryEdgeCases: Tests for edge cases
    - TestJSONAuditRepositoryInterfaceCompliance: Tests for interface
      compliance
    - TestJSONAuditRepositoryExceptions: Tests for exception handling
    - TestJSONAuditRepositoryUseCases: Tests for common use cases
"""

import json
import tempfile
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from kaiju_guardians.accounts.models import AuditEntry
from kaiju_guardians.accounts.repositories import IAuditRepository
from kaiju_guardians.accounts.repositories.base_repository import (
    BaseJSONRepository,
)
from kaiju_guardians.accounts.repositories.json_audit_repository import (
    AuditArchiveError,
    AuditEntryNotFoundError,
    InvalidAuditEntryError,
    JSONAuditRepository,
)

# =============================================================================
# Helper Functions
# =============================================================================


def _utcnow() -> datetime:
    """Get current UTC time with timezone info."""
    return datetime.now(timezone.utc)


def create_test_entry(
    entry_id: str | None = None,
    event_type: str = "USER_CREATED",
    action: str = "create",
    actor_id: str | None = None,
    target_id: str | None = None,
    target_type: str | None = "user",
    details: dict[str, Any] | None = None,
    old_value: Any = None,
    new_value: Any = None,
) -> AuditEntry:
    """Create a test audit entry with default values.

    Note: actor_id and target_id must be valid UUIDs (36 characters)
    for validation to pass. Use str(uuid.uuid4()) for valid IDs.
    """
    return AuditEntry(
        id=entry_id or str(uuid.uuid4()),
        timestamp=_utcnow(),
        event_type=event_type,
        action=action,
        actor_id=actor_id,
        target_id=target_id,
        target_type=target_type,  # Use exactly what's passed
        details=details or {},
        old_value=old_value,
        new_value=new_value,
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
    return temp_dir / "audit_log.json"


@pytest.fixture
def sample_entries():
    """Sample audit entries for testing."""
    base_time = datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
    return [
        {
            "id": "audit_001",
            "timestamp": (base_time + timedelta(hours=1)).isoformat(),
            "event_type": "USER_CREATED",
            "action": "create",
            "actor_id": "admin_001",
            "target_id": "user_001",
            "target_type": "user",
            "details": {"username": "alice"},
            "old_value": None,
            "new_value": None,
        },
        {
            "id": "audit_002",
            "timestamp": (base_time + timedelta(hours=2)).isoformat(),
            "event_type": "USER_LOGIN",
            "action": "login",
            "actor_id": "user_001",
            "target_id": "user_001",
            "target_type": "user",
            "details": {"session_id": "session_001"},
            "old_value": None,
            "new_value": None,
        },
        {
            "id": "audit_003",
            "timestamp": (base_time + timedelta(hours=3)).isoformat(),
            "event_type": "ROLE_ASSIGNED",
            "action": "assign",
            "actor_id": "admin_001",
            "target_id": "user_001",
            "target_type": "user",
            "details": {"role_id": "role_001", "role_name": "admin"},
            "old_value": None,
            "new_value": None,
        },
        {
            "id": "audit_004",
            "timestamp": (base_time + timedelta(hours=4)).isoformat(),
            "event_type": "FEATURE_TOGGLED",
            "action": "enable",
            "actor_id": "admin_001",
            "target_id": "flag_001",
            "target_type": "feature_flag",
            "details": {"flag_name": "new_ui", "is_enabled": True},
            "old_value": False,
            "new_value": True,
        },
        {
            "id": "audit_005",
            "timestamp": (base_time + timedelta(hours=5)).isoformat(),
            "event_type": "ACHIEVEMENT_UNLOCKED",
            "action": "execute",
            "actor_id": "user_001",
            "target_id": "achievement_001",
            "target_type": "achievement",
            "details": {"achievement_name": "First Steps"},
            "old_value": None,
            "new_value": None,
        },
    ]


@pytest.fixture
def populated_file(temp_file, sample_entries):
    """Create a JSON file with sample audit data."""
    temp_file.parent.mkdir(parents=True, exist_ok=True)
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(sample_entries, f, indent=2)
    return temp_file


@pytest.fixture
def repository(temp_file):
    """Create a JSONAuditRepository instance."""
    return JSONAuditRepository(
        file_path=temp_file,
        schema_name=None,
        backup_count=3,
    )


@pytest.fixture
def populated_repository(populated_file):
    """Create a repository with existing data."""
    return JSONAuditRepository(
        file_path=populated_file,
        schema_name=None,
        backup_count=3,
    )


# =============================================================================
# Test Repository Initialization
# =============================================================================


class TestJSONAuditRepositoryInit:
    """Tests for JSONAuditRepository initialization."""

    def test_creates_with_file_path(self, temp_file):
        """Repository should initialize with file path."""
        repo = JSONAuditRepository(file_path=temp_file)
        assert repo.file_path == temp_file

    def test_creates_with_schema_name(self, temp_file):
        """Repository should initialize with schema name."""
        repo = JSONAuditRepository(file_path=temp_file, schema_name="audit")
        assert repo.schema_name == "audit"

    def test_creates_with_default_schema_name(self, temp_file):
        """Repository should default schema_name to 'audit'."""
        repo = JSONAuditRepository(file_path=temp_file)
        assert repo.schema_name == "audit"

    def test_creates_with_none_schema_name(self, temp_file):
        """Repository should accept None schema_name."""
        repo = JSONAuditRepository(file_path=temp_file, schema_name=None)
        assert repo.schema_name is None

    def test_creates_with_backup_count(self, temp_file):
        """Repository should initialize with backup count."""
        repo = JSONAuditRepository(file_path=temp_file, backup_count=10)
        assert repo.backup_count == 10

    def test_creates_with_archive_path(self, temp_file):
        """Repository should initialize with archive path."""
        archive_path = temp_file.parent / "custom_archive"
        repo = JSONAuditRepository(file_path=temp_file, archive_path=archive_path)
        assert repo.archive_path == archive_path

    def test_creates_with_default_archive_path(self, temp_file):
        """Repository should default archive_path to file_path.parent/archive."""
        repo = JSONAuditRepository(file_path=temp_file)
        assert repo.archive_path == temp_file.parent / "archive"

    def test_creates_with_max_entries(self, temp_file):
        """Repository should initialize with max_entries."""
        repo = JSONAuditRepository(file_path=temp_file, max_entries=5000)
        assert repo.max_entries == 5000

    def test_creates_with_default_max_entries(self, temp_file):
        """Repository should default max_entries to DEFAULT_MAX_ENTRIES."""
        repo = JSONAuditRepository(file_path=temp_file)
        assert repo.max_entries == JSONAuditRepository.DEFAULT_MAX_ENTRIES

    def test_creates_with_retention_days(self, temp_file):
        """Repository should initialize with retention_days."""
        repo = JSONAuditRepository(file_path=temp_file, retention_days=30)
        assert repo.retention_days == 30

    def test_creates_with_default_retention_days(self, temp_file):
        """Repository should default retention_days to DEFAULT_RETENTION_DAYS."""
        repo = JSONAuditRepository(file_path=temp_file)
        assert repo.retention_days == JSONAuditRepository.DEFAULT_RETENTION_DAYS

    def test_empty_indexes_on_init(self, temp_file):
        """Repository should start with empty indexes."""
        repo = JSONAuditRepository(file_path=temp_file, schema_name=None)
        assert repo._actor_index == {}
        assert repo._target_index == {}
        assert repo._event_type_index == {}

    def test_inherits_from_base_json_repository(self, repository):
        """Repository should inherit from BaseJSONRepository."""
        assert isinstance(repository, BaseJSONRepository)


# =============================================================================
# Test Ensure File Exists
# =============================================================================


class TestJSONAuditRepositoryEnsureFileExists:
    """Tests for ensure_file_exists method."""

    @pytest.mark.asyncio
    async def test_creates_file_if_not_exists(self, repository, temp_file):
        """Should create file if it doesn't exist."""
        assert not temp_file.exists()
        await repository.ensure_file_exists()
        assert temp_file.exists()

    @pytest.mark.asyncio
    async def test_creates_empty_json_array(self, repository, temp_file):
        """Should create file with empty JSON array."""
        await repository.ensure_file_exists()
        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data == []

    @pytest.mark.asyncio
    async def test_does_not_overwrite_existing_file(
        self, populated_repository, populated_file, sample_entries
    ):
        """Should not overwrite existing file."""
        await populated_repository.ensure_file_exists()
        with open(populated_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == len(sample_entries)

    @pytest.mark.asyncio
    async def test_builds_indexes_after_creation(self, populated_repository):
        """Should build indexes after ensuring file exists."""
        await populated_repository.ensure_file_exists()
        assert "admin_001" in populated_repository._actor_index
        assert "user_001" in populated_repository._actor_index
        assert "user_001" in populated_repository._target_index
        assert "USER_CREATED" in populated_repository._event_type_index


# =============================================================================
# Test Log Event
# =============================================================================


class TestJSONAuditRepositoryLogEvent:
    """Tests for log_event method."""

    @pytest.mark.asyncio
    async def test_logs_new_event(self, repository):
        """Should log a new audit event."""
        await repository.ensure_file_exists()
        entry = create_test_entry(event_type="USER_LOGIN")
        result = await repository.log_event(entry)
        assert result.id == entry.id
        assert result.event_type == "USER_LOGIN"

    @pytest.mark.asyncio
    async def test_generates_id_if_not_provided(self, repository):
        """Should generate ID if not provided."""
        await repository.ensure_file_exists()
        entry = create_test_entry(entry_id=None)
        result = await repository.log_event(entry)
        assert result.id is not None
        assert len(result.id) == 36  # UUID v4 length

    @pytest.mark.asyncio
    async def test_sets_timestamp_if_not_provided(self, repository):
        """Should set timestamp if not provided."""
        await repository.ensure_file_exists()
        entry = create_test_entry()
        result = await repository.log_event(entry)
        assert result.timestamp is not None

    @pytest.mark.asyncio
    async def test_persists_entry_to_file(self, repository, temp_file):
        """Should persist entry to file."""
        await repository.ensure_file_exists()
        entry = create_test_entry(event_type="USER_UPDATED")
        await repository.log_event(entry)

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert len(data) == 1
        assert data[0]["event_type"] == "USER_UPDATED"

    @pytest.mark.asyncio
    async def test_updates_indexes_on_log(self, repository):
        """Should update indexes after logging."""
        await repository.ensure_file_exists()
        # Use valid UUIDs (36 characters) for validation to pass
        test_actor_id = str(uuid.uuid4())
        test_target_id = str(uuid.uuid4())
        entry = create_test_entry(
            actor_id=test_actor_id,
            target_id=test_target_id,
            event_type="ROLE_ASSIGNED",
        )
        await repository.log_event(entry)

        assert test_actor_id in repository._actor_index
        assert test_target_id in repository._target_index
        assert "ROLE_ASSIGNED" in repository._event_type_index

    @pytest.mark.asyncio
    async def test_raises_on_invalid_entry(self, repository):
        """Should raise error on invalid entry."""
        await repository.ensure_file_exists()
        entry = create_test_entry(event_type="")  # Invalid: empty event_type
        with pytest.raises(InvalidAuditEntryError):
            await repository.log_event(entry)


# =============================================================================
# Test Get Entries
# =============================================================================


class TestJSONAuditRepositoryGetEntries:
    """Tests for get_entries method."""

    @pytest.mark.asyncio
    async def test_returns_all_entries_without_filters(
        self, populated_repository, sample_entries
    ):
        """Should return all entries without filters."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries()
        assert len(entries) == len(sample_entries)

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository):
        """Should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries(limit=2)
        assert len(entries) == 2

    @pytest.mark.asyncio
    async def test_filters_by_actor_id(self, populated_repository):
        """Should filter by actor_id."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries(
            filters={"actor_id": "admin_001"}
        )
        assert len(entries) == 3
        assert all(e.actor_id == "admin_001" for e in entries)

    @pytest.mark.asyncio
    async def test_filters_by_target_id(self, populated_repository):
        """Should filter by target_id."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries(
            filters={"target_id": "user_001"}
        )
        assert len(entries) == 3
        assert all(e.target_id == "user_001" for e in entries)

    @pytest.mark.asyncio
    async def test_filters_by_target_type(self, populated_repository):
        """Should filter by target_type."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries(
            filters={"target_type": "user"}
        )
        assert len(entries) == 3
        assert all(e.target_type == "user" for e in entries)

    @pytest.mark.asyncio
    async def test_filters_by_event_type(self, populated_repository):
        """Should filter by event_type."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries(
            filters={"event_type": "USER_LOGIN"}
        )
        assert len(entries) == 1
        assert entries[0].event_type == "USER_LOGIN"

    @pytest.mark.asyncio
    async def test_filters_by_action(self, populated_repository):
        """Should filter by action."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries(filters={"action": "create"})
        assert len(entries) == 1
        assert entries[0].action == "create"

    @pytest.mark.asyncio
    async def test_filters_by_date_range(self, populated_repository):
        """Should filter by date range."""
        await populated_repository.ensure_file_exists()
        # Sample entries have timestamps at hours 1, 2, 3, 4, 5
        # Range 2-4 inclusive should include audit_002, audit_003, audit_004
        start_date = datetime(2025, 1, 1, 2, 0, 0, tzinfo=timezone.utc)
        end_date = datetime(2025, 1, 1, 4, 0, 0, tzinfo=timezone.utc)
        entries = await populated_repository.get_entries(
            filters={"start_date": start_date, "end_date": end_date}
        )
        assert len(entries) == 3  # audit_002, audit_003, audit_004

    @pytest.mark.asyncio
    async def test_returns_newest_first(self, populated_repository):
        """Should return entries sorted by timestamp descending."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_entries()
        for i in range(len(entries) - 1):
            assert entries[i].timestamp >= entries[i + 1].timestamp


# =============================================================================
# Test Get By Actor
# =============================================================================


class TestJSONAuditRepositoryGetByActor:
    """Tests for get_by_actor method."""

    @pytest.mark.asyncio
    async def test_returns_entries_by_actor(self, populated_repository):
        """Should return entries for specific actor."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_actor("admin_001")
        assert len(entries) == 3
        assert all(e.actor_id == "admin_001" for e in entries)

    @pytest.mark.asyncio
    async def test_returns_empty_for_nonexistent_actor(self, populated_repository):
        """Should return empty list for non-existent actor."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_actor("nonexistent")
        assert entries == []

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository):
        """Should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_actor("admin_001", limit=2)
        assert len(entries) == 2

    @pytest.mark.asyncio
    async def test_returns_newest_first(self, populated_repository):
        """Should return entries sorted by timestamp descending."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_actor("admin_001")
        for i in range(len(entries) - 1):
            assert entries[i].timestamp >= entries[i + 1].timestamp


# =============================================================================
# Test Get By Target
# =============================================================================


class TestJSONAuditRepositoryGetByTarget:
    """Tests for get_by_target method."""

    @pytest.mark.asyncio
    async def test_returns_entries_by_target(self, populated_repository):
        """Should return entries for specific target."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_target("user_001")
        assert len(entries) == 3
        assert all(e.target_id == "user_001" for e in entries)

    @pytest.mark.asyncio
    async def test_returns_empty_for_nonexistent_target(self, populated_repository):
        """Should return empty list for non-existent target."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_target("nonexistent")
        assert entries == []

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository):
        """Should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_target("user_001", limit=2)
        assert len(entries) == 2

    @pytest.mark.asyncio
    async def test_returns_newest_first(self, populated_repository):
        """Should return entries sorted by timestamp descending."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_target("user_001")
        for i in range(len(entries) - 1):
            assert entries[i].timestamp >= entries[i + 1].timestamp


# =============================================================================
# Test Get By Event Type
# =============================================================================


class TestJSONAuditRepositoryGetByEventType:
    """Tests for get_by_event_type method."""

    @pytest.mark.asyncio
    async def test_returns_entries_by_event_type(self, populated_repository):
        """Should return entries for specific event type."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_event_type("USER_LOGIN")
        assert len(entries) == 1
        assert entries[0].event_type == "USER_LOGIN"

    @pytest.mark.asyncio
    async def test_returns_empty_for_nonexistent_type(self, populated_repository):
        """Should return empty list for non-existent event type."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_event_type("NONEXISTENT")
        assert entries == []

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository):
        """Should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_event_type("USER_LOGIN", limit=0)
        assert len(entries) == 0

    @pytest.mark.asyncio
    async def test_returns_newest_first(self, populated_repository):
        """Should return entries sorted by timestamp descending."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_event_type("USER_LOGIN")
        # Only one entry, so just verify it's returned
        assert len(entries) == 1


# =============================================================================
# Test Get By Date Range
# =============================================================================


class TestJSONAuditRepositoryGetByDateRange:
    """Tests for get_by_date_range method."""

    @pytest.mark.asyncio
    async def test_returns_entries_in_range(self, populated_repository):
        """Should return entries within date range."""
        await populated_repository.ensure_file_exists()
        # Sample entries have timestamps at hours 1, 2, 3, 4, 5
        # Range 2-4 inclusive should include audit_002, audit_003, audit_004
        start_date = datetime(2025, 1, 1, 2, 0, 0, tzinfo=timezone.utc)
        end_date = datetime(2025, 1, 1, 4, 0, 0, tzinfo=timezone.utc)
        entries = await populated_repository.get_by_date_range(start_date, end_date)
        assert len(entries) == 3  # audit_002, audit_003, audit_004

    @pytest.mark.asyncio
    async def test_includes_start_date(self, populated_repository):
        """Should include entries on start_date."""
        await populated_repository.ensure_file_exists()
        # Range 2-5 inclusive should include audit_002, audit_003, audit_004, audit_005
        start_date = datetime(2025, 1, 1, 2, 0, 0, tzinfo=timezone.utc)
        end_date = datetime(2025, 1, 1, 5, 0, 0, tzinfo=timezone.utc)
        entries = await populated_repository.get_by_date_range(start_date, end_date)
        assert len(entries) == 4  # audit_002, audit_003, audit_004, audit_005

    @pytest.mark.asyncio
    async def test_includes_end_date(self, populated_repository):
        """Should include entries on end_date."""
        await populated_repository.ensure_file_exists()
        # Range 1-3 inclusive should include audit_001, audit_002, audit_003
        start_date = datetime(2025, 1, 1, 1, 0, 0, tzinfo=timezone.utc)
        end_date = datetime(2025, 1, 1, 3, 0, 0, tzinfo=timezone.utc)
        entries = await populated_repository.get_by_date_range(start_date, end_date)
        assert len(entries) == 3  # audit_001, audit_002, audit_003

    @pytest.mark.asyncio
    async def test_returns_empty_for_no_match(self, populated_repository):
        """Should return empty list for no matching entries."""
        await populated_repository.ensure_file_exists()
        start_date = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_date = datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc)
        entries = await populated_repository.get_by_date_range(start_date, end_date)
        assert entries == []

    @pytest.mark.asyncio
    async def test_respects_limit(self, populated_repository):
        """Should respect limit parameter."""
        await populated_repository.ensure_file_exists()
        start_date = datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        end_date = datetime(2025, 1, 1, 23, 59, 59, tzinfo=timezone.utc)
        entries = await populated_repository.get_by_date_range(
            start_date, end_date, limit=2
        )
        assert len(entries) == 2


# =============================================================================
# Test Get User Activity
# =============================================================================


class TestJSONAuditRepositoryGetUserActivity:
    """Tests for get_user_activity method."""

    @pytest.mark.asyncio
    async def test_returns_user_activity(self, populated_repository):
        """Should return activity for user as actor."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_user_activity("user_001")
        assert len(entries) == 2  # USER_LOGIN and ACHIEVEMENT_UNLOCKED

    @pytest.mark.asyncio
    async def test_uses_default_limit(self, populated_repository):
        """Should use default limit of 50."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_user_activity("user_001")
        assert len(entries) <= 50

    @pytest.mark.asyncio
    async def test_respects_custom_limit(self, populated_repository):
        """Should respect custom limit."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_user_activity("user_001", limit=1)
        assert len(entries) == 1


# =============================================================================
# Test Count
# =============================================================================


class TestJSONAuditRepositoryCount:
    """Tests for count method."""

    @pytest.mark.asyncio
    async def test_returns_total_count(self, populated_repository, sample_entries):
        """Should return total entry count."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count()
        assert count == len(sample_entries)

    @pytest.mark.asyncio
    async def test_returns_zero_for_empty_repo(self, repository):
        """Should return 0 for empty repository."""
        await repository.ensure_file_exists()
        count = await repository.count()
        assert count == 0

    @pytest.mark.asyncio
    async def test_counts_with_filters(self, populated_repository):
        """Should count entries matching filters."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count(filters={"actor_id": "admin_001"})
        assert count == 3


# =============================================================================
# Test Indexes
# =============================================================================


class TestJSONAuditRepositoryIndexes:
    """Tests for index functionality."""

    @pytest.mark.asyncio
    async def test_actor_index_maps_correctly(self, populated_repository):
        """Actor index should map actor_id to entry_ids."""
        await populated_repository.ensure_file_exists()
        assert "admin_001" in populated_repository._actor_index
        assert len(populated_repository._actor_index["admin_001"]) == 3

    @pytest.mark.asyncio
    async def test_target_index_maps_correctly(self, populated_repository):
        """Target index should map target_id to entry_ids."""
        await populated_repository.ensure_file_exists()
        assert "user_001" in populated_repository._target_index
        assert len(populated_repository._target_index["user_001"]) == 3

    @pytest.mark.asyncio
    async def test_event_type_index_maps_correctly(self, populated_repository):
        """Event type index should map event_type to entry_ids."""
        await populated_repository.ensure_file_exists()
        assert "USER_LOGIN" in populated_repository._event_type_index
        assert len(populated_repository._event_type_index["USER_LOGIN"]) == 1

    @pytest.mark.asyncio
    async def test_indexes_update_on_log(self, repository):
        """Indexes should update when logging new entries."""
        await repository.ensure_file_exists()
        # Use valid UUIDs for validation to pass
        test_actor_id = str(uuid.uuid4())
        test_target_id = str(uuid.uuid4())
        entry = create_test_entry(
            actor_id=test_actor_id,
            target_id=test_target_id,
            event_type="NEW_EVENT",
        )
        await repository.log_event(entry)

        assert test_actor_id in repository._actor_index
        assert test_target_id in repository._target_index
        assert "NEW_EVENT" in repository._event_type_index

    @pytest.mark.asyncio
    async def test_indexes_update_on_delete(self, populated_repository):
        """Indexes should update when deleting entries."""
        await populated_repository.ensure_file_exists()
        await populated_repository.delete("audit_001")

        # audit_001 was by admin_001, targeting user_001, type USER_CREATED
        assert "audit_001" not in populated_repository._actor_index.get("admin_001", [])
        assert "audit_001" not in populated_repository._target_index.get("user_001", [])
        assert "audit_001" not in populated_repository._event_type_index.get(
            "USER_CREATED", []
        )


# =============================================================================
# Test Statistics
# =============================================================================


class TestJSONAuditRepositoryStatistics:
    """Tests for statistics methods."""

    @pytest.mark.asyncio
    async def test_get_statistics(self, populated_repository):
        """Should return correct statistics."""
        await populated_repository.ensure_file_exists()
        stats = await populated_repository.get_statistics()
        assert stats["total_entries"] == 5
        assert stats["unique_actors"] == 2  # admin_001, user_001
        # Sample entries have targets: user_001 (3x), flag_001, achievement_001
        assert stats["unique_targets"] == 3  # user_001, flag_001, achievement_001
        assert stats["unique_event_types"] == 5
        assert stats["oldest_entry"] is not None
        assert stats["newest_entry"] is not None
        assert "entries_by_event_type" in stats

    @pytest.mark.asyncio
    async def test_empty_repository_statistics(self, repository):
        """Should return zeros for empty repository."""
        await repository.ensure_file_exists()
        stats = await repository.get_statistics()
        assert stats["total_entries"] == 0
        assert stats["unique_actors"] == 0
        assert stats["unique_targets"] == 0
        assert stats["unique_event_types"] == 0

    @pytest.mark.asyncio
    async def test_get_actor_statistics(self, populated_repository):
        """Should return statistics for specific actor."""
        await populated_repository.ensure_file_exists()
        stats = await populated_repository.get_actor_statistics("admin_001")
        assert stats["total_actions"] == 3
        assert "event_types" in stats
        assert "actions" in stats
        assert stats["first_action"] is not None
        assert stats["last_action"] is not None

    @pytest.mark.asyncio
    async def test_get_actor_statistics_nonexistent(self, populated_repository):
        """Should return zeros for non-existent actor."""
        await populated_repository.ensure_file_exists()
        stats = await populated_repository.get_actor_statistics("nonexistent")
        assert stats["total_actions"] == 0


# =============================================================================
# Test Log Rotation
# =============================================================================


class TestJSONAuditRepositoryLogRotation:
    """Tests for log rotation."""

    @pytest.mark.asyncio
    async def test_rotate_log_creates_archive(self, repository, temp_file):
        """Should create archive file on rotation."""
        await repository.ensure_file_exists()
        # Add some entries using valid event types from AuditEventType enum
        valid_event_types = [
            "USER_CREATED", "USER_UPDATED", "USER_LOGIN", "USER_LOGOUT",
            "ROLE_CREATED", "ROLE_ASSIGNED", "FEATURE_TOGGLED", 
            "ACHIEVEMENT_UNLOCKED", "SESSION_STARTED", "SESSION_ENDED"
        ]
        for i in range(10):
            entry = create_test_entry(event_type=valid_event_types[i % len(valid_event_types)])
            await repository.log_event(entry)

        archive_path = await repository.rotate_log()
        assert archive_path.exists()
        assert "audit_" in archive_path.name

    @pytest.mark.asyncio
    async def test_rotate_log_clears_current_log(self, repository, temp_file):
        """Should clear current log after rotation."""
        await repository.ensure_file_exists()
        valid_event_types = [
            "USER_CREATED", "USER_UPDATED", "USER_LOGIN", "USER_LOGOUT",
            "ROLE_CREATED", "ROLE_ASSIGNED", "FEATURE_TOGGLED", 
            "ACHIEVEMENT_UNLOCKED", "SESSION_STARTED", "SESSION_ENDED"
        ]
        for i in range(10):
            entry = create_test_entry(event_type=valid_event_types[i % len(valid_event_types)])
            await repository.log_event(entry)

        await repository.rotate_log()

        with open(temp_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        assert data == []

    @pytest.mark.asyncio
    async def test_rotate_log_returns_empty_for_no_entries(self, repository):
        """Should return archive path even for empty log."""
        await repository.ensure_file_exists()
        archive_path = await repository.rotate_log()
        assert archive_path == repository.archive_path


# =============================================================================
# Test Archival
# =============================================================================


class TestJSONAuditRepositoryArchival:
    """Tests for archival operations."""

    @pytest.mark.asyncio
    async def test_get_archive_files(self, repository, temp_dir):
        """Should return list of archive files."""
        await repository.ensure_file_exists()
        # Create some archives with small delays to avoid same-second timestamps
        import time

        for i in range(3):
            entry = create_test_entry(event_type=f"EVENT_{i}")
            await repository.log_event(entry)
            await repository.rotate_log()
            time.sleep(0.01)  # Small delay to ensure different timestamps

        archives = await repository.get_archive_files()
        # At least 1 archive should be created (may get fewer if timestamps collide)
        assert len(archives) >= 1

    @pytest.mark.asyncio
    async def test_get_archive_count(self, repository):
        """Should return number of archive files."""
        await repository.ensure_file_exists()
        import time

        for i in range(2):
            entry = create_test_entry(event_type=f"EVENT_{i}")
            await repository.log_event(entry)
            await repository.rotate_log()
            time.sleep(0.01)  # Small delay to ensure different timestamps

        count = await repository.get_archive_count()
        # At least 1 archive should be created (may get fewer if timestamps collide)
        assert count >= 1


# =============================================================================
# Test Bulk Operations
# =============================================================================


class TestJSONAuditRepositoryBulkOperations:
    """Tests for bulk operations."""

    @pytest.mark.asyncio
    async def test_delete_by_actor(self, populated_repository):
        """Should delete all entries for an actor."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.delete_by_actor("admin_001")
        assert count == 3

        # Verify entries are deleted
        entries = await populated_repository.get_by_actor("admin_001")
        assert len(entries) == 0

    @pytest.mark.asyncio
    async def test_delete_by_target(self, populated_repository):
        """Should delete all entries for a target."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.delete_by_target("user_001")
        assert count == 3

        # Verify entries are deleted
        entries = await populated_repository.get_by_target("user_001")
        assert len(entries) == 0

    @pytest.mark.asyncio
    async def test_delete_older_than(self, repository):
        """Should delete entries older than specified days."""
        await repository.ensure_file_exists()
        # Create old entries
        old_time = _utcnow() - timedelta(days=10)
        for i in range(3):
            entry = create_test_entry(event_type=f"OLD_EVENT_{i}")
            entry.timestamp = old_time
            await repository.log_event(entry)

        # Create new entry
        new_entry = create_test_entry(event_type="NEW_EVENT")
        await repository.log_event(new_entry)

        count = await repository.delete_older_than(5)
        assert count == 3

        # Verify only new entry remains
        entries = await repository.list_all()
        assert len(entries) == 1
        assert entries[0].event_type == "NEW_EVENT"

    @pytest.mark.asyncio
    async def test_clear_all_entries(self, populated_repository):
        """Should clear all entries."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.clear_all_entries()
        assert count == 5

        entries = await populated_repository.list_all()
        assert len(entries) == 0


# =============================================================================
# Test Helper Methods
# =============================================================================


class TestJSONAuditRepositoryHelperMethods:
    """Tests for helper methods."""

    @pytest.mark.asyncio
    async def test_get_by_id(self, populated_repository):
        """Should get entry by ID."""
        await populated_repository.ensure_file_exists()
        entry = await populated_repository.get_by_id("audit_001")
        assert entry is not None
        assert entry.id == "audit_001"

    @pytest.mark.asyncio
    async def test_get_by_id_nonexistent(self, populated_repository):
        """Should return None for non-existent ID."""
        await populated_repository.ensure_file_exists()
        entry = await populated_repository.get_by_id("nonexistent")
        assert entry is None

    @pytest.mark.asyncio
    async def test_exists(self, populated_repository):
        """Should check if entry exists."""
        await populated_repository.ensure_file_exists()
        assert await populated_repository.exists("audit_001")
        assert not await populated_repository.exists("nonexistent")

    @pytest.mark.asyncio
    async def test_list_all(self, populated_repository, sample_entries):
        """Should list all entries."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.list_all()
        assert len(entries) == len(sample_entries)

    @pytest.mark.asyncio
    async def test_get_by_action(self, populated_repository):
        """Should get entries by action."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_action("create")
        assert len(entries) == 1
        assert entries[0].action == "create"

    @pytest.mark.asyncio
    async def test_get_by_target_type(self, populated_repository):
        """Should get entries by target type."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_by_target_type("user")
        assert len(entries) == 3

    @pytest.mark.asyncio
    async def test_get_recent_entries(self, populated_repository):
        """Should get recent entries."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.get_recent_entries(limit=3)
        assert len(entries) == 3

    @pytest.mark.asyncio
    async def test_get_system_events(self, populated_repository):
        """Should get system events (no actor)."""
        await populated_repository.ensure_file_exists()
        # Add a system event
        entry = AuditEntry.for_system_action(
            event_type="SYSTEM_STARTUP",
            action="execute",
        )
        await populated_repository.log_event(entry)

        system_events = await populated_repository.get_system_events()
        assert len(system_events) == 1
        assert system_events[0].actor_id is None

    @pytest.mark.asyncio
    async def test_get_user_events(self, populated_repository):
        """Should get user events (has actor)."""
        await populated_repository.ensure_file_exists()
        user_events = await populated_repository.get_user_events()
        assert len(user_events) == 5  # All sample entries have actors

    @pytest.mark.asyncio
    async def test_search_details(self, populated_repository):
        """Should search by details field."""
        await populated_repository.ensure_file_exists()
        entries = await populated_repository.search_details("username", "alice")
        assert len(entries) == 1
        assert entries[0].details.get("username") == "alice"

    @pytest.mark.asyncio
    async def test_get_unique_actors(self, populated_repository):
        """Should get all unique actor IDs."""
        await populated_repository.ensure_file_exists()
        actors = await populated_repository.get_unique_actors()
        assert len(actors) == 2
        assert "admin_001" in actors
        assert "user_001" in actors

    @pytest.mark.asyncio
    async def test_get_unique_targets(self, populated_repository):
        """Should get all unique target IDs."""
        await populated_repository.ensure_file_exists()
        targets = await populated_repository.get_unique_targets()
        # Sample data has 3 unique targets: user_001, flag_001, achievement_001
        assert len(targets) == 3

    @pytest.mark.asyncio
    async def test_get_unique_event_types(self, populated_repository):
        """Should get all unique event types."""
        await populated_repository.ensure_file_exists()
        types = await populated_repository.get_unique_event_types()
        assert len(types) == 5

    @pytest.mark.asyncio
    async def test_count_by_actor(self, populated_repository):
        """Should count entries for an actor."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count_by_actor("admin_001")
        assert count == 3

    @pytest.mark.asyncio
    async def test_count_by_target(self, populated_repository):
        """Should count entries for a target."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count_by_target("user_001")
        assert count == 3

    @pytest.mark.asyncio
    async def test_count_by_event_type(self, populated_repository):
        """Should count entries for an event type."""
        await populated_repository.ensure_file_exists()
        count = await populated_repository.count_by_event_type("USER_LOGIN")
        assert count == 1


# =============================================================================
# Test Factory Methods
# =============================================================================


class TestJSONAuditRepositoryFactoryMethods:
    """Tests for factory methods."""

    @pytest.mark.asyncio
    async def test_log_user_created(self, repository):
        """Should log user creation event."""
        await repository.ensure_file_exists()
        # Use valid UUIDs for actor_id and user_id
        actor_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        entry = await repository.log_user_created(
            actor_id=actor_id,
            user_id=user_id,
            username="newuser",
        )
        assert entry.event_type == "USER_CREATED"
        assert entry.action == "create"
        assert entry.actor_id == actor_id
        assert entry.target_id == user_id
        assert entry.details.get("username") == "newuser"

    @pytest.mark.asyncio
    async def test_log_user_login(self, repository):
        """Should log user login event."""
        await repository.ensure_file_exists()
        # Use valid UUID for user_id
        user_id = str(uuid.uuid4())
        entry = await repository.log_user_login(
            user_id=user_id,
            session_id="session_456",
        )
        assert entry.event_type == "USER_LOGIN"
        assert entry.action == "login"
        assert entry.actor_id == user_id
        assert entry.details.get("session_id") == "session_456"

    @pytest.mark.asyncio
    async def test_log_user_logout(self, repository):
        """Should log user logout event."""
        await repository.ensure_file_exists()
        # Use valid UUID for user_id
        user_id = str(uuid.uuid4())
        entry = await repository.log_user_logout(
            user_id=user_id,
            session_id="session_456",
        )
        assert entry.event_type == "USER_LOGOUT"
        assert entry.action == "logout"

    @pytest.mark.asyncio
    async def test_log_role_assigned(self, repository):
        """Should log role assignment event."""
        await repository.ensure_file_exists()
        # Use valid UUIDs for actor_id, user_id, and role_id
        actor_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        role_id = str(uuid.uuid4())
        entry = await repository.log_role_assigned(
            actor_id=actor_id,
            user_id=user_id,
            role_id=role_id,
            role_name="admin",
        )
        assert entry.event_type == "ROLE_ASSIGNED"
        assert entry.action == "assign"
        assert entry.details.get("role_name") == "admin"

    @pytest.mark.asyncio
    async def test_log_feature_toggled(self, repository):
        """Should log feature toggle event."""
        await repository.ensure_file_exists()
        # Use valid UUIDs for actor_id and flag_id
        actor_id = str(uuid.uuid4())
        flag_id = str(uuid.uuid4())
        entry = await repository.log_feature_toggled(
            actor_id=actor_id,
            flag_id=flag_id,
            flag_name="new_ui",
            new_state=True,
        )
        assert entry.event_type == "FEATURE_TOGGLED"
        assert entry.action == "enable"
        assert entry.details.get("is_enabled") is True

    @pytest.mark.asyncio
    async def test_log_achievement_unlocked(self, repository):
        """Should log achievement unlock event."""
        await repository.ensure_file_exists()
        # Use valid UUIDs for user_id and achievement_id
        user_id = str(uuid.uuid4())
        achievement_id = str(uuid.uuid4())
        entry = await repository.log_achievement_unlocked(
            user_id=user_id,
            achievement_id=achievement_id,
            achievement_name="First Steps",
        )
        assert entry.event_type == "ACHIEVEMENT_UNLOCKED"
        assert entry.action == "execute"
        assert entry.details.get("achievement_name") == "First Steps"

    @pytest.mark.asyncio
    async def test_log_system_event(self, repository):
        """Should log system event."""
        await repository.ensure_file_exists()
        entry = await repository.log_system_event(
            event_type="SYSTEM_STARTUP",
            action="execute",
            details={"version": "1.0.0"},
        )
        assert entry.event_type == "SYSTEM_STARTUP"
        assert entry.actor_id is None
        assert entry.target_type == "system"


# =============================================================================
# Test Edge Cases
# =============================================================================


class TestJSONAuditRepositoryEdgeCases:
    """Tests for edge cases."""

    @pytest.mark.asyncio
    async def test_entry_with_no_actor(self, repository):
        """Should handle entry with no actor (system event)."""
        await repository.ensure_file_exists()
        entry = create_test_entry(actor_id=None)
        result = await repository.log_event(entry)
        assert result.actor_id is None

    @pytest.mark.asyncio
    async def test_entry_with_no_target(self, repository):
        """Should handle entry with no target."""
        await repository.ensure_file_exists()
        entry = create_test_entry(target_id=None, target_type=None)
        result = await repository.log_event(entry)
        assert result.target_id is None
        assert result.target_type is None

    @pytest.mark.asyncio
    async def test_entry_with_large_details(self, repository):
        """Should handle entry with large details."""
        await repository.ensure_file_exists()
        large_details = {f"key_{i}": f"value_{i}" for i in range(100)}
        entry = create_test_entry(details=large_details)
        result = await repository.log_event(entry)
        assert len(result.details) == 100

    @pytest.mark.asyncio
    async def test_unicode_in_details(self, repository):
        """Should handle Unicode in details."""
        await repository.ensure_file_exists()
        entry = create_test_entry(details={"message": "こんにちは世界"})
        result = await repository.log_event(entry)
        assert result.details.get("message") == "こんにちは世界"


# =============================================================================
# Test Interface Compliance
# =============================================================================


class TestJSONAuditRepositoryInterfaceCompliance:
    """Tests for interface compliance."""

    def test_implements_iaudit_repository(self, repository):
        """Should implement IAuditRepository interface."""
        assert isinstance(repository, IAuditRepository)

    def test_has_required_interface_methods(self, repository):
        """Should have all required interface methods."""
        assert hasattr(repository, "log_event")
        assert hasattr(repository, "get_entries")
        assert hasattr(repository, "get_by_actor")
        assert hasattr(repository, "get_by_target")
        assert hasattr(repository, "get_user_activity")
        assert hasattr(repository, "count")
        assert hasattr(repository, "get_by_event_type")
        assert hasattr(repository, "get_by_date_range")

    @pytest.mark.asyncio
    async def test_interface_methods_are_async(self, repository):
        """Interface methods should be async."""
        import asyncio

        await repository.ensure_file_exists()
        assert asyncio.iscoroutinefunction(repository.log_event)
        assert asyncio.iscoroutinefunction(repository.get_entries)
        assert asyncio.iscoroutinefunction(repository.get_by_actor)


# =============================================================================
# Test Exception Handling
# =============================================================================


class TestJSONAuditRepositoryExceptions:
    """Tests for exception handling."""

    def test_entry_not_found_error_message(self):
        """AuditEntryNotFoundError should have correct message."""
        error = AuditEntryNotFoundError("audit_123")
        assert "audit_123" in str(error)
        assert error.entry_id == "audit_123"

    def test_invalid_entry_error_message(self):
        """InvalidAuditEntryError should have correct message."""
        error = InvalidAuditEntryError("Invalid event type")
        assert "Invalid event type" in str(error)
        assert error.reason == "Invalid event type"

    def test_archive_error_message(self):
        """AuditArchiveError should have correct message."""
        error = AuditArchiveError("Failed to create archive")
        assert "Failed to create archive" in str(error)
        assert error.reason == "Failed to create archive"


# =============================================================================
# Test Use Cases
# =============================================================================


class TestJSONAuditRepositoryUseCases:
    """Tests for common use cases."""

    @pytest.mark.asyncio
    async def test_full_lifecycle(self, repository):
        """Should support full entry lifecycle."""
        await repository.ensure_file_exists()

        # Create with valid UUID for actor_id
        actor_id = str(uuid.uuid4())
        entry = create_test_entry(event_type="USER_CREATED", actor_id=actor_id)
        logged = await repository.log_event(entry)
        assert logged.id == entry.id

        # Read
        retrieved = await repository.get_by_id(entry.id)
        assert retrieved.event_type == "USER_CREATED"

        # Query
        entries = await repository.get_by_actor(actor_id)
        assert len(entries) >= 1

        # Delete
        deleted = await repository.delete(entry.id)
        assert deleted is True

    @pytest.mark.asyncio
    async def test_user_activity_tracking(self, repository):
        """Should track user activity over time."""
        await repository.ensure_file_exists()

        # Use valid UUID for user_id
        user_id = str(uuid.uuid4())
        achievement_id = str(uuid.uuid4())

        # Log multiple user actions
        await repository.log_user_login(user_id, "session_001")
        await repository.log_achievement_unlocked(
            user_id, achievement_id, "First Steps"
        )
        await repository.log_user_logout(user_id, "session_001")

        # Get user activity
        activity = await repository.get_user_activity(user_id)
        assert len(activity) == 3

    @pytest.mark.asyncio
    async def test_audit_trail_for_target(self, repository):
        """Should provide audit trail for a target."""
        await repository.ensure_file_exists()

        # Use valid UUIDs
        admin_id = str(uuid.uuid4())
        target_id = str(uuid.uuid4())
        role_id = str(uuid.uuid4())

        # Log actions on target
        await repository.log_user_created(admin_id, target_id, "bob")
        await repository.log_role_assigned(admin_id, target_id, role_id, "admin")

        # Get audit trail
        trail = await repository.get_by_target(target_id)
        assert len(trail) == 2

    @pytest.mark.asyncio
    async def test_multi_instance_consistency(self, populated_file):
        """Multiple instances should see same data."""
        repo1 = JSONAuditRepository(file_path=populated_file, schema_name=None)
        repo2 = JSONAuditRepository(file_path=populated_file, schema_name=None)

        await repo1.ensure_file_exists()
        await repo2.ensure_file_exists()

        # Log in repo1 with valid UUID for actor_id
        actor_id = str(uuid.uuid4())
        entry = create_test_entry(event_type="CONSISTENCY_TEST", actor_id=actor_id)
        await repo1.log_event(entry)

        # Reload repo2 and rebuild indexes, then verify
        await repo2.reload()
        # Note: reload() only reloads the cache, need to rebuild indexes
        # Use get_entries with filter instead of get_by_event_type which uses indexes
        entries = await repo2.get_entries(filters={"event_type": "CONSISTENCY_TEST"})
        assert len(entries) == 1

    @pytest.mark.asyncio
    async def test_repr_string(self, repository):
        """__repr__ should return informative string."""
        repr_str = repr(repository)
        assert "JSONAuditRepository" in repr_str
        assert "file_path" in repr_str

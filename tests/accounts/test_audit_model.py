"""Unit tests for AuditEntry model.

Tests cover:
- AuditEventType enum values
- AuditAction enum values
- AuditEntry creation with default and custom values
- Serialization to dictionary (to_dict)
- Deserialization from dictionary (from_dict)
- Factory methods (create, for_user_action, for_system_action)
- Helper methods (is_user_action, is_system_action, has_changes)
- Data validation (validate method)
- Equality and hashing (__eq__, __hash__)
- Common use cases and edge cases
"""

import json
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from src.kaiju_guardians.accounts.models.audit import (
    AuditAction,
    AuditEntry,
    AuditEventType,
    _utcnow,
)

# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_entry_id() -> str:
    """Return a sample audit entry UUID."""
    return "11111111-2222-3333-4444-555555555555"


@pytest.fixture
def sample_actor_id() -> str:
    """Return a sample actor (user) UUID."""
    return "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


@pytest.fixture
def sample_target_id() -> str:
    """Return a sample target entity UUID."""
    return "99999999-8888-7777-6666-555555555555"


@pytest.fixture
def minimal_entry() -> AuditEntry:
    """Return a minimal AuditEntry instance."""
    return AuditEntry(
        event_type=AuditEventType.USER_LOGIN.value,
        action=AuditAction.LOGIN.value,
    )


@pytest.fixture
def full_entry(
    sample_entry_id: str, sample_actor_id: str, sample_target_id: str
) -> AuditEntry:
    """Return a fully populated AuditEntry instance."""
    return AuditEntry(
        id=sample_entry_id,
        timestamp=datetime(2025, 12, 26, 10, 0, 0, tzinfo=timezone.utc),
        event_type=AuditEventType.USER_UPDATED.value,
        action=AuditAction.UPDATE.value,
        actor_id=sample_actor_id,
        target_id=sample_target_id,
        target_type="user",
        details={"field": "level", "reason": "achievement unlock"},
        old_value={"level": 5},
        new_value={"level": 6},
    )


@pytest.fixture
def system_entry(sample_entry_id: str) -> AuditEntry:
    """Return a system-initiated AuditEntry instance."""
    return AuditEntry(
        id=sample_entry_id,
        event_type=AuditEventType.SYSTEM_STARTUP.value,
        action=AuditAction.EXECUTE.value,
        actor_id=None,
        target_type="system",
        details={"version": "1.0.0"},
    )


# =============================================================================
# Test _utcnow Helper
# =============================================================================


class TestUtcNowHelper:
    """Tests for the _utcnow helper function."""

    def test_returns_datetime(self) -> None:
        """Should return a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_is_timezone_aware(self) -> None:
        """Should return timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None
        assert result.tzinfo == timezone.utc

    def test_is_utc(self) -> None:
        """Should return UTC time."""
        result = _utcnow()
        assert result.tzinfo == timezone.utc

    def test_returns_current_time(self) -> None:
        """Should return approximately current time."""
        before = datetime.now(timezone.utc)
        result = _utcnow()
        after = datetime.now(timezone.utc)
        assert before <= result <= after


# =============================================================================
# Test AuditEventType Enum
# =============================================================================


class TestAuditEventType:
    """Tests for AuditEventType enum."""

    def test_user_events_exist(self) -> None:
        """Should have user-related event types."""
        assert AuditEventType.USER_CREATED.value == "USER_CREATED"
        assert AuditEventType.USER_UPDATED.value == "USER_UPDATED"
        assert AuditEventType.USER_DELETED.value == "USER_DELETED"
        assert AuditEventType.USER_LOGIN.value == "USER_LOGIN"
        assert AuditEventType.USER_LOGOUT.value == "USER_LOGOUT"

    def test_role_events_exist(self) -> None:
        """Should have role-related event types."""
        assert AuditEventType.ROLE_CREATED.value == "ROLE_CREATED"
        assert AuditEventType.ROLE_UPDATED.value == "ROLE_UPDATED"
        assert AuditEventType.ROLE_DELETED.value == "ROLE_DELETED"
        assert AuditEventType.ROLE_ASSIGNED.value == "ROLE_ASSIGNED"
        assert AuditEventType.ROLE_REMOVED.value == "ROLE_REMOVED"

    def test_feature_events_exist(self) -> None:
        """Should have feature flag event types."""
        assert AuditEventType.FEATURE_CREATED.value == "FEATURE_CREATED"
        assert AuditEventType.FEATURE_TOGGLED.value == "FEATURE_TOGGLED"
        assert AuditEventType.FEATURE_DELETED.value == "FEATURE_DELETED"

    def test_achievement_events_exist(self) -> None:
        """Should have achievement event types."""
        assert AuditEventType.ACHIEVEMENT_CREATED.value == "ACHIEVEMENT_CREATED"
        assert AuditEventType.ACHIEVEMENT_UNLOCKED.value == "ACHIEVEMENT_UNLOCKED"

    def test_session_events_exist(self) -> None:
        """Should have session event types."""
        assert AuditEventType.SESSION_STARTED.value == "SESSION_STARTED"
        assert AuditEventType.SESSION_ENDED.value == "SESSION_ENDED"

    def test_admin_events_exist(self) -> None:
        """Should have admin/debug event types."""
        assert AuditEventType.DEBUG_COMMAND.value == "DEBUG_COMMAND"
        assert AuditEventType.ADMIN_ACTION.value == "ADMIN_ACTION"

    def test_system_events_exist(self) -> None:
        """Should have system event types."""
        assert AuditEventType.SYSTEM_STARTUP.value == "SYSTEM_STARTUP"
        assert AuditEventType.SYSTEM_SHUTDOWN.value == "SYSTEM_SHUTDOWN"
        assert AuditEventType.DATA_MIGRATION.value == "DATA_MIGRATION"

    def test_is_string_enum(self) -> None:
        """Should be string-based enum for JSON serialization."""
        assert isinstance(AuditEventType.USER_LOGIN.value, str)
        assert str(AuditEventType.USER_LOGIN) == "AuditEventType.USER_LOGIN"


# =============================================================================
# Test AuditAction Enum
# =============================================================================


class TestAuditAction:
    """Tests for AuditAction enum."""

    def test_crud_actions_exist(self) -> None:
        """Should have CRUD action types."""
        assert AuditAction.CREATE.value == "create"
        assert AuditAction.READ.value == "read"
        assert AuditAction.UPDATE.value == "update"
        assert AuditAction.DELETE.value == "delete"

    def test_auth_actions_exist(self) -> None:
        """Should have authentication action types."""
        assert AuditAction.LOGIN.value == "login"
        assert AuditAction.LOGOUT.value == "logout"

    def test_other_actions_exist(self) -> None:
        """Should have other action types."""
        assert AuditAction.EXECUTE.value == "execute"
        assert AuditAction.ENABLE.value == "enable"
        assert AuditAction.DISABLE.value == "disable"
        assert AuditAction.ASSIGN.value == "assign"
        assert AuditAction.REVOKE.value == "revoke"

    def test_is_string_enum(self) -> None:
        """Should be string-based enum for JSON serialization."""
        assert isinstance(AuditAction.CREATE.value, str)


# =============================================================================
# Test AuditEntry Creation
# =============================================================================


class TestAuditEntryCreation:
    """Tests for AuditEntry creation and default values."""

    def test_create_with_defaults(self) -> None:
        """Should create entry with default values."""
        entry = AuditEntry()
        assert len(entry.id) == 36
        assert entry.event_type is None
        assert entry.action is None
        assert entry.actor_id is None
        assert entry.target_id is None
        assert entry.target_type is None
        assert entry.details == {}
        assert entry.old_value is None
        assert entry.new_value is None

    def test_create_with_default_id(self) -> None:
        """Should generate UUID v4 for id by default."""
        entry = AuditEntry()
        assert len(entry.id) == 36
        # Verify it's a valid UUID
        uuid.UUID(entry.id)

    def test_create_with_custom_id(self, sample_entry_id: str) -> None:
        """Should accept custom id."""
        entry = AuditEntry(id=sample_entry_id)
        assert entry.id == sample_entry_id

    def test_create_with_all_fields(self, full_entry: AuditEntry) -> None:
        """Should create entry with all fields populated."""
        assert full_entry.event_type == AuditEventType.USER_UPDATED.value
        assert full_entry.action == AuditAction.UPDATE.value
        assert full_entry.actor_id is not None
        assert full_entry.target_id is not None
        assert full_entry.target_type == "user"
        assert full_entry.details == {"field": "level", "reason": "achievement unlock"}
        assert full_entry.old_value == {"level": 5}
        assert full_entry.new_value == {"level": 6}

    def test_default_timestamp_is_timezone_aware(self) -> None:
        """Should set timezone-aware default timestamp."""
        entry = AuditEntry()
        assert entry.timestamp.tzinfo == timezone.utc

    def test_default_timestamp_is_current(self) -> None:
        """Should set timestamp to current time."""
        before = _utcnow()
        entry = AuditEntry()
        after = _utcnow()
        assert before <= entry.timestamp <= after

    def test_each_entry_gets_unique_id(self) -> None:
        """Should generate unique IDs for each entry."""
        entry1 = AuditEntry()
        entry2 = AuditEntry()
        assert entry1.id != entry2.id


# =============================================================================
# Test AuditEntry to_dict
# =============================================================================


class TestAuditEntryToDict:
    """Tests for AuditEntry.to_dict() method."""

    def test_to_dict_contains_all_fields(self, full_entry: AuditEntry) -> None:
        """Should contain all entry fields."""
        result = full_entry.to_dict()
        expected_keys = {
            "id",
            "timestamp",
            "event_type",
            "action",
            "actor_id",
            "target_id",
            "target_type",
            "details",
            "old_value",
            "new_value",
        }
        assert set(result.keys()) == expected_keys

    def test_to_dict_correct_values(self, full_entry: AuditEntry) -> None:
        """Should have correct values."""
        result = full_entry.to_dict()
        assert result["event_type"] == AuditEventType.USER_UPDATED.value
        assert result["action"] == AuditAction.UPDATE.value
        assert result["target_type"] == "user"
        assert result["old_value"] == {"level": 5}
        assert result["new_value"] == {"level": 6}

    def test_to_dict_datetime_as_isoformat(self, full_entry: AuditEntry) -> None:
        """Should serialize datetime as ISO format string."""
        result = full_entry.to_dict()
        assert result["timestamp"] == "2025-12-26T10:00:00+00:00"

    def test_to_dict_is_json_serializable(self, full_entry: AuditEntry) -> None:
        """Should be JSON serializable."""
        result = full_entry.to_dict()
        json_str = json.dumps(result)
        assert isinstance(json_str, str)

    def test_to_dict_minimal_entry(self, minimal_entry: AuditEntry) -> None:
        """Should work with minimal entry."""
        result = minimal_entry.to_dict()
        assert result["event_type"] == AuditEventType.USER_LOGIN.value
        assert result["action"] == AuditAction.LOGIN.value
        assert result["actor_id"] is None
        assert result["target_id"] is None
        assert result["details"] == {}
        assert result["old_value"] is None
        assert result["new_value"] is None


# =============================================================================
# Test AuditEntry from_dict
# =============================================================================


class TestAuditEntryFromDict:
    """Tests for AuditEntry.from_dict() classmethod."""

    def test_from_dict_full_data(
        self, sample_entry_id: str, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should create entry from complete dictionary."""
        data = {
            "id": sample_entry_id,
            "timestamp": "2025-12-26T10:00:00+00:00",
            "event_type": AuditEventType.ROLE_ASSIGNED.value,
            "action": AuditAction.ASSIGN.value,
            "actor_id": sample_actor_id,
            "target_id": sample_target_id,
            "target_type": "user_role",
            "details": {"role_name": "admin"},
            "old_value": None,
            "new_value": {"role_id": "role-123"},
        }
        entry = AuditEntry.from_dict(data)
        assert entry.id == sample_entry_id
        assert entry.event_type == AuditEventType.ROLE_ASSIGNED.value
        assert entry.action == AuditAction.ASSIGN.value
        assert entry.actor_id == sample_actor_id
        assert entry.target_id == sample_target_id
        assert entry.target_type == "user_role"
        assert entry.details == {"role_name": "admin"}
        assert entry.old_value is None
        assert entry.new_value == {"role_id": "role-123"}

    def test_from_dict_minimal_data(self) -> None:
        """Should create entry from minimal dictionary with defaults."""
        data = {
            "event_type": AuditEventType.USER_LOGIN.value,
            "action": AuditAction.LOGIN.value,
        }
        entry = AuditEntry.from_dict(data)
        assert entry.event_type == AuditEventType.USER_LOGIN.value
        assert entry.action == AuditAction.LOGIN.value
        assert entry.actor_id is None
        assert entry.target_id is None
        assert entry.details == {}

    def test_from_dict_generates_id_if_missing(self) -> None:
        """Should generate UUID if id not provided."""
        data = {"event_type": "TEST", "action": "test"}
        entry = AuditEntry.from_dict(data)
        assert len(entry.id) == 36
        uuid.UUID(entry.id)  # Should not raise

    def test_from_dict_parses_datetime(self) -> None:
        """Should parse datetime strings correctly."""
        data = {
            "event_type": "TEST",
            "action": "test",
            "timestamp": "2025-12-26T15:30:00+00:00",
        }
        entry = AuditEntry.from_dict(data)
        assert entry.timestamp == datetime(2025, 12, 26, 15, 30, 0, tzinfo=timezone.utc)

    def test_from_dict_defaults_timestamp_if_missing(self) -> None:
        """Should use current time if timestamp not provided."""
        before = _utcnow()
        data = {"event_type": "TEST", "action": "test"}
        entry = AuditEntry.from_dict(data)
        after = _utcnow()
        assert before <= entry.timestamp <= after

    def test_from_dict_roundtrip(self, full_entry: AuditEntry) -> None:
        """Should roundtrip through to_dict and from_dict."""
        data = full_entry.to_dict()
        restored = AuditEntry.from_dict(data)
        assert restored.id == full_entry.id
        assert restored.event_type == full_entry.event_type
        assert restored.action == full_entry.action
        assert restored.actor_id == full_entry.actor_id
        assert restored.target_id == full_entry.target_id
        assert restored.target_type == full_entry.target_type
        assert restored.details == full_entry.details
        assert restored.old_value == full_entry.old_value
        assert restored.new_value == full_entry.new_value


# =============================================================================
# Test AuditEntry Factory Methods
# =============================================================================


class TestAuditEntryFactoryMethods:
    """Tests for AuditEntry factory methods."""

    def test_create_factory_method(
        self, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should create entry using create() factory method."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_CREATED.value,
            action=AuditAction.CREATE.value,
            actor_id=sample_actor_id,
            target_id=sample_target_id,
            target_type="user",
            details={"username": "new_player"},
        )
        assert entry.event_type == AuditEventType.USER_CREATED.value
        assert entry.action == AuditAction.CREATE.value
        assert entry.actor_id == sample_actor_id
        assert entry.target_id == sample_target_id
        assert entry.target_type == "user"
        assert entry.details == {"username": "new_player"}

    def test_create_with_change_tracking(self) -> None:
        """Should create entry with old/new values."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_UPDATED.value,
            action=AuditAction.UPDATE.value,
            old_value={"name": "old_name"},
            new_value={"name": "new_name"},
        )
        assert entry.old_value == {"name": "old_name"}
        assert entry.new_value == {"name": "new_name"}

    def test_for_user_action_factory(
        self, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should create user action entry."""
        entry = AuditEntry.for_user_action(
            event_type=AuditEventType.USER_UPDATED.value,
            action=AuditAction.UPDATE.value,
            actor_id=sample_actor_id,
            target_id=sample_target_id,
            details={"field": "level"},
        )
        assert entry.actor_id == sample_actor_id
        assert entry.target_id == sample_target_id
        assert entry.target_type == "user"
        assert entry.details == {"field": "level"}

    def test_for_system_action_factory(self) -> None:
        """Should create system action entry."""
        entry = AuditEntry.for_system_action(
            event_type=AuditEventType.SYSTEM_STARTUP.value,
            action=AuditAction.EXECUTE.value,
            details={"version": "1.0.0"},
        )
        assert entry.actor_id is None
        assert entry.target_id is None
        assert entry.target_type == "system"
        assert entry.details == {"version": "1.0.0"}


# =============================================================================
# Test AuditEntry Helper Methods
# =============================================================================


class TestAuditEntryHelperMethods:
    """Tests for AuditEntry helper methods."""

    def test_is_user_action_true(self, full_entry: AuditEntry) -> None:
        """Should return True when actor_id is set."""
        assert full_entry.is_user_action() is True

    def test_is_user_action_false(self, system_entry: AuditEntry) -> None:
        """Should return False when actor_id is None."""
        assert system_entry.is_user_action() is False

    def test_is_system_action_true(self, system_entry: AuditEntry) -> None:
        """Should return True when actor_id is None."""
        assert system_entry.is_system_action() is True

    def test_is_system_action_false(self, full_entry: AuditEntry) -> None:
        """Should return False when actor_id is set."""
        assert full_entry.is_system_action() is False

    def test_has_changes_true_with_both(self, full_entry: AuditEntry) -> None:
        """Should return True when old_value and new_value are set."""
        assert full_entry.has_changes() is True

    def test_has_changes_true_with_old_only(self, sample_entry_id: str) -> None:
        """Should return True when only old_value is set."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type="TEST",
            action="test",
            old_value={"key": "value"},
        )
        assert entry.has_changes() is True

    def test_has_changes_true_with_new_only(self, sample_entry_id: str) -> None:
        """Should return True when only new_value is set."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type="TEST",
            action="test",
            new_value={"key": "value"},
        )
        assert entry.has_changes() is True

    def test_has_changes_false(self, minimal_entry: AuditEntry) -> None:
        """Should return False when no change values are set."""
        assert minimal_entry.has_changes() is False


# =============================================================================
# Test AuditEntry validate
# =============================================================================


class TestAuditEntryValidate:
    """Tests for AuditEntry.validate() method."""

    def test_validate_valid_entry(self, full_entry: AuditEntry) -> None:
        """Should return True for valid entry."""
        assert full_entry.validate() is True

    def test_validate_valid_minimal_entry(self, minimal_entry: AuditEntry) -> None:
        """Should return True for valid minimal entry."""
        assert minimal_entry.validate() is True

    def test_validate_invalid_id_length(self) -> None:
        """Should return False for invalid id length."""
        entry = AuditEntry(
            id="short",
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
        )
        assert entry.validate() is False

    def test_validate_empty_event_type(self, sample_entry_id: str) -> None:
        """Should return False for empty event_type."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type="",
            action=AuditAction.LOGIN.value,
        )
        assert entry.validate() is False

    def test_validate_empty_action(self, sample_entry_id: str) -> None:
        """Should return False for empty action."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action="",
        )
        assert entry.validate() is False

    def test_validate_invalid_actor_id_length(self, sample_entry_id: str) -> None:
        """Should return False for invalid actor_id length."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            actor_id="short",
        )
        assert entry.validate() is False

    def test_validate_valid_actor_id(
        self, sample_entry_id: str, sample_actor_id: str
    ) -> None:
        """Should return True for valid actor_id UUID."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            actor_id=sample_actor_id,
        )
        assert entry.validate() is True

    def test_validate_none_actor_id_valid(self, sample_entry_id: str) -> None:
        """Should return True when actor_id is None."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            actor_id=None,
        )
        assert entry.validate() is True

    def test_validate_invalid_target_id_length(self, sample_entry_id: str) -> None:
        """Should return False for invalid target_id length."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            target_id="short",
        )
        assert entry.validate() is False

    def test_validate_valid_target_id(
        self, sample_entry_id: str, sample_target_id: str
    ) -> None:
        """Should return True for valid target_id UUID."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            target_id=sample_target_id,
        )
        assert entry.validate() is True

    def test_validate_none_target_id_valid(self, sample_entry_id: str) -> None:
        """Should return True when target_id is None."""
        entry = AuditEntry(
            id=sample_entry_id,
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            target_id=None,
        )
        assert entry.validate() is True


# =============================================================================
# Test AuditEntry Equality
# =============================================================================


class TestAuditEntryEquality:
    """Tests for AuditEntry equality comparison."""

    def test_same_id_are_equal(self, sample_entry_id: str) -> None:
        """Should be equal if IDs match."""
        entry1 = AuditEntry(
            id=sample_entry_id,
            event_type="EVENT1",
            action="action1",
        )
        entry2 = AuditEntry(
            id=sample_entry_id,
            event_type="EVENT2",
            action="action2",
        )
        assert entry1 == entry2

    def test_different_ids_not_equal(self) -> None:
        """Should not be equal if IDs differ."""
        entry1 = AuditEntry(event_type="TEST", action="test")
        entry2 = AuditEntry(event_type="TEST", action="test")
        assert entry1 != entry2

    def test_not_equal_to_non_audit_entry(self, full_entry: AuditEntry) -> None:
        """Should not be equal to non-AuditEntry objects."""
        assert full_entry != "not-an-entry"
        assert full_entry != 123
        assert full_entry != {"id": full_entry.id}
        assert full_entry != None

    def test_reflexive_equality(self, full_entry: AuditEntry) -> None:
        """Should be equal to itself."""
        assert full_entry == full_entry


# =============================================================================
# Test AuditEntry Hashing
# =============================================================================


class TestAuditEntryHashing:
    """Tests for AuditEntry hashing."""

    def test_same_id_same_hash(self, sample_entry_id: str) -> None:
        """Should have same hash if IDs match."""
        entry1 = AuditEntry(id=sample_entry_id, event_type="E1", action="a1")
        entry2 = AuditEntry(id=sample_entry_id, event_type="E2", action="a2")
        assert hash(entry1) == hash(entry2)

    def test_can_be_used_in_set(self, full_entry: AuditEntry) -> None:
        """Should be usable in sets."""
        entry_set = {full_entry}
        assert full_entry in entry_set

    def test_can_be_used_as_dict_key(self, full_entry: AuditEntry) -> None:
        """Should be usable as dictionary key."""
        entry_dict = {full_entry: "value"}
        assert entry_dict[full_entry] == "value"

    def test_set_deduplicates_same_id(self, sample_entry_id: str) -> None:
        """Should deduplicate entries with same ID in sets."""
        entry1 = AuditEntry(id=sample_entry_id, event_type="E1", action="a1")
        entry2 = AuditEntry(id=sample_entry_id, event_type="E2", action="a2")
        entry_set = {entry1, entry2}
        assert len(entry_set) == 1

    def test_hash_is_consistent(self, full_entry: AuditEntry) -> None:
        """Should return consistent hash value."""
        hash1 = hash(full_entry)
        hash2 = hash(full_entry)
        assert hash1 == hash2


# =============================================================================
# Test AuditEntry Use Cases
# =============================================================================


class TestAuditEntryUseCases:
    """Tests for common use cases."""

    def test_log_user_login(self, sample_actor_id: str) -> None:
        """Should create login audit entry."""
        entry = AuditEntry.for_user_action(
            event_type=AuditEventType.USER_LOGIN.value,
            action=AuditAction.LOGIN.value,
            actor_id=sample_actor_id,
            target_id=sample_actor_id,
            details={"ip_address": "127.0.0.1", "device": "desktop"},
        )
        assert entry.validate() is True
        assert entry.is_user_action() is True
        assert entry.event_type == AuditEventType.USER_LOGIN.value

    def test_log_user_level_change(
        self, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should create level change audit entry with old/new values."""
        entry = AuditEntry.create(
            event_type=AuditEventType.USER_UPDATED.value,
            action=AuditAction.UPDATE.value,
            actor_id=sample_actor_id,
            target_id=sample_target_id,
            target_type="user",
            details={"field": "level"},
            old_value={"level": 10},
            new_value={"level": 11},
        )
        assert entry.validate() is True
        assert entry.has_changes() is True

    def test_log_system_startup(self) -> None:
        """Should create system startup audit entry."""
        entry = AuditEntry.for_system_action(
            event_type=AuditEventType.SYSTEM_STARTUP.value,
            action=AuditAction.EXECUTE.value,
            details={"version": "1.2.0", "environment": "production"},
        )
        assert entry.validate() is True
        assert entry.is_system_action() is True

    def test_log_feature_flag_toggle(
        self, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should create feature toggle audit entry."""
        entry = AuditEntry.create(
            event_type=AuditEventType.FEATURE_TOGGLED.value,
            action=AuditAction.ENABLE.value,
            actor_id=sample_actor_id,
            target_id=sample_target_id,
            target_type="feature_flag",
            details={"flag_name": "dark_mode"},
            old_value={"is_enabled": False},
            new_value={"is_enabled": True},
        )
        assert entry.validate() is True
        assert entry.has_changes() is True

    def test_log_role_assignment(
        self, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should create role assignment audit entry."""
        entry = AuditEntry.create(
            event_type=AuditEventType.ROLE_ASSIGNED.value,
            action=AuditAction.ASSIGN.value,
            actor_id=sample_actor_id,
            target_id=sample_target_id,
            target_type="user_role",
            details={"role_id": "admin-role-id", "role_name": "admin"},
        )
        assert entry.validate() is True

    def test_log_achievement_unlock(self, sample_actor_id: str) -> None:
        """Should create achievement unlock audit entry."""
        achievement_id = str(uuid.uuid4())
        entry = AuditEntry.create(
            event_type=AuditEventType.ACHIEVEMENT_UNLOCKED.value,
            action=AuditAction.CREATE.value,
            actor_id=sample_actor_id,
            target_id=achievement_id,
            target_type="user_achievement",
            details={"achievement_name": "First Victory", "points": 100},
        )
        assert entry.validate() is True

    def test_serialize_for_storage(self, full_entry: AuditEntry) -> None:
        """Should serialize for JSON storage."""
        data = full_entry.to_dict()
        json_str = json.dumps(data)

        # Restore from storage
        loaded_data = json.loads(json_str)
        restored = AuditEntry.from_dict(loaded_data)

        assert restored.id == full_entry.id
        assert restored.event_type == full_entry.event_type
        assert restored.action == full_entry.action

    def test_audit_trail_for_update_operation(
        self, sample_actor_id: str, sample_target_id: str
    ) -> None:
        """Should support complete audit trail for updates."""
        # Simulate updating a user's profile
        old_profile = {"display_name": "OldName", "avatar": "avatar1.png"}
        new_profile = {"display_name": "NewName", "avatar": "avatar2.png"}

        entry = AuditEntry.create(
            event_type=AuditEventType.USER_UPDATED.value,
            action=AuditAction.UPDATE.value,
            actor_id=sample_actor_id,
            target_id=sample_target_id,
            target_type="user",
            details={"fields_changed": ["display_name", "avatar"]},
            old_value=old_profile,
            new_value=new_profile,
        )

        assert entry.validate() is True
        assert entry.has_changes() is True
        assert entry.old_value["display_name"] == "OldName"
        assert entry.new_value["display_name"] == "NewName"

    def test_filter_entries_by_event_type(self) -> None:
        """Should support filtering by event type."""
        entries = [
            AuditEntry(
                event_type=AuditEventType.USER_LOGIN.value,
                action=AuditAction.LOGIN.value,
            ),
            AuditEntry(
                event_type=AuditEventType.USER_LOGOUT.value,
                action=AuditAction.LOGOUT.value,
            ),
            AuditEntry(
                event_type=AuditEventType.USER_LOGIN.value,
                action=AuditAction.LOGIN.value,
            ),
            AuditEntry(
                event_type=AuditEventType.USER_CREATED.value,
                action=AuditAction.CREATE.value,
            ),
        ]

        login_entries = [
            e for e in entries if e.event_type == AuditEventType.USER_LOGIN.value
        ]
        assert len(login_entries) == 2

    def test_filter_entries_by_actor(self, sample_actor_id: str) -> None:
        """Should support filtering by actor."""
        other_actor_id = str(uuid.uuid4())
        entries = [
            AuditEntry(event_type="E1", action="a1", actor_id=sample_actor_id),
            AuditEntry(event_type="E2", action="a2", actor_id=other_actor_id),
            AuditEntry(event_type="E3", action="a3", actor_id=sample_actor_id),
            AuditEntry(event_type="E4", action="a4", actor_id=None),  # System action
        ]

        actor_entries = [e for e in entries if e.actor_id == sample_actor_id]
        assert len(actor_entries) == 2

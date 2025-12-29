"""Unit tests for UserRole model.

Tests cover:
- UserRole creation with default and custom values
- Serialization to dictionary (to_dict)
- Deserialization from dictionary (from_dict)
- Data validation (validate method)
- Equality and hashing (__eq__, __hash__)
- Common use cases and edge cases
"""

import uuid
from datetime import datetime, timezone

import pytest

from src.kaiju_guardians.accounts.models.user_role import UserRole, _utcnow


# =============================================================================
# Test Fixtures
# =============================================================================


@pytest.fixture
def sample_user_id() -> str:
    """Return a sample user UUID."""
    return "a1b2c3d4-e5f6-7890-abcd-ef1234567890"


@pytest.fixture
def sample_role_id() -> str:
    """Return a sample role ID."""
    return "player"


@pytest.fixture
def sample_assigner_id() -> str:
    """Return a sample assigner UUID."""
    return "00000000-0000-0000-0000-000000000001"


@pytest.fixture
def sample_user_role(sample_user_id: str, sample_role_id: str) -> UserRole:
    """Return a sample UserRole instance."""
    return UserRole(
        user_id=sample_user_id,
        role_id=sample_role_id,
    )


@pytest.fixture
def full_user_role(
    sample_user_id: str, sample_role_id: str, sample_assigner_id: str
) -> UserRole:
    """Return a fully populated UserRole instance."""
    return UserRole(
        id="12345678-1234-1234-1234-123456789012",
        user_id=sample_user_id,
        role_id=sample_role_id,
        assigned_at=datetime(2025, 12, 26, 10, 30, 0, tzinfo=timezone.utc),
        assigned_by=sample_assigner_id,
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


# =============================================================================
# Test UserRole Creation
# =============================================================================


class TestUserRoleCreation:
    """Tests for UserRole instantiation."""

    def test_default_id_generated(self) -> None:
        """Should generate UUID for id by default."""
        user_role = UserRole(user_id="a" * 36, role_id="player")
        assert len(user_role.id) == 36
        # Verify it's a valid UUID format
        uuid.UUID(user_role.id)

    def test_custom_id(self) -> None:
        """Should accept custom id."""
        custom_id = "12345678-1234-1234-1234-123456789012"
        user_role = UserRole(id=custom_id, user_id="a" * 36, role_id="player")
        assert user_role.id == custom_id

    def test_user_id_required(self, sample_user_id: str) -> None:
        """Should store user_id correctly."""
        user_role = UserRole(user_id=sample_user_id, role_id="player")
        assert user_role.user_id == sample_user_id

    def test_role_id_required(self, sample_user_id: str) -> None:
        """Should store role_id correctly."""
        user_role = UserRole(user_id=sample_user_id, role_id="admin")
        assert user_role.role_id == "admin"

    def test_default_assigned_at(self) -> None:
        """Should set assigned_at to current UTC time by default."""
        before = _utcnow()
        user_role = UserRole(user_id="a" * 36, role_id="player")
        after = _utcnow()

        assert before <= user_role.assigned_at <= after
        assert user_role.assigned_at.tzinfo == timezone.utc

    def test_custom_assigned_at(self) -> None:
        """Should accept custom assigned_at."""
        custom_time = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        user_role = UserRole(
            user_id="a" * 36, role_id="player", assigned_at=custom_time
        )
        assert user_role.assigned_at == custom_time

    def test_default_assigned_by_none(self) -> None:
        """Should default assigned_by to None."""
        user_role = UserRole(user_id="a" * 36, role_id="player")
        assert user_role.assigned_by is None

    def test_custom_assigned_by(self, sample_assigner_id: str) -> None:
        """Should accept custom assigned_by."""
        user_role = UserRole(
            user_id="a" * 36, role_id="player", assigned_by=sample_assigner_id
        )
        assert user_role.assigned_by == sample_assigner_id


# =============================================================================
# Test to_dict Serialization
# =============================================================================


class TestUserRoleToDict:
    """Tests for UserRole.to_dict() method."""

    def test_includes_all_fields(self, full_user_role: UserRole) -> None:
        """Should include all fields in output."""
        result = full_user_role.to_dict()
        assert "id" in result
        assert "user_id" in result
        assert "role_id" in result
        assert "assigned_at" in result
        assert "assigned_by" in result

    def test_id_in_output(self, full_user_role: UserRole) -> None:
        """Should include id in output."""
        result = full_user_role.to_dict()
        assert result["id"] == "12345678-1234-1234-1234-123456789012"

    def test_user_id_in_output(
        self, full_user_role: UserRole, sample_user_id: str
    ) -> None:
        """Should include user_id in output."""
        result = full_user_role.to_dict()
        assert result["user_id"] == sample_user_id

    def test_role_id_in_output(
        self, full_user_role: UserRole, sample_role_id: str
    ) -> None:
        """Should include role_id in output."""
        result = full_user_role.to_dict()
        assert result["role_id"] == sample_role_id

    def test_assigned_at_iso_format(self, full_user_role: UserRole) -> None:
        """Should convert assigned_at to ISO format string."""
        result = full_user_role.to_dict()
        assert result["assigned_at"] == "2025-12-26T10:30:00+00:00"

    def test_assigned_by_in_output(
        self, full_user_role: UserRole, sample_assigner_id: str
    ) -> None:
        """Should include assigned_by in output."""
        result = full_user_role.to_dict()
        assert result["assigned_by"] == sample_assigner_id

    def test_assigned_by_none_preserved(self, sample_user_role: UserRole) -> None:
        """Should preserve None for assigned_by."""
        result = sample_user_role.to_dict()
        assert result["assigned_by"] is None

    def test_output_is_json_serializable(self, full_user_role: UserRole) -> None:
        """Should produce JSON-serializable output."""
        import json

        result = full_user_role.to_dict()
        # Should not raise
        json.dumps(result)


# =============================================================================
# Test from_dict Deserialization
# =============================================================================


class TestUserRoleFromDict:
    """Tests for UserRole.from_dict() classmethod."""

    def test_deserialize_full_data(self) -> None:
        """Should deserialize all fields from dictionary."""
        data = {
            "id": "12345678-1234-1234-1234-123456789012",
            "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "role_id": "player",
            "assigned_at": "2025-12-26T10:30:00+00:00",
            "assigned_by": "00000000-0000-0000-0000-000000000001",
        }
        result = UserRole.from_dict(data)

        assert result.id == data["id"]
        assert result.user_id == data["user_id"]
        assert result.role_id == data["role_id"]
        assert result.assigned_at == datetime(
            2025, 12, 26, 10, 30, 0, tzinfo=timezone.utc
        )
        assert result.assigned_by == data["assigned_by"]

    def test_generates_id_if_missing(self) -> None:
        """Should generate UUID if id not provided."""
        data = {
            "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "role_id": "player",
        }
        result = UserRole.from_dict(data)
        assert len(result.id) == 36
        uuid.UUID(result.id)  # Verify valid UUID format

    def test_defaults_user_id_to_empty(self) -> None:
        """Should default user_id to empty string if missing."""
        data = {"role_id": "player"}
        result = UserRole.from_dict(data)
        assert result.user_id == ""

    def test_defaults_role_id_to_empty(self) -> None:
        """Should default role_id to empty string if missing."""
        data = {"user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890"}
        result = UserRole.from_dict(data)
        assert result.role_id == ""

    def test_defaults_assigned_at_to_now(self) -> None:
        """Should default assigned_at to current UTC time if missing."""
        data = {
            "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "role_id": "player",
        }
        before = _utcnow()
        result = UserRole.from_dict(data)
        after = _utcnow()

        assert before <= result.assigned_at <= after

    def test_defaults_assigned_by_to_none(self) -> None:
        """Should default assigned_by to None if missing."""
        data = {
            "user_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            "role_id": "player",
        }
        result = UserRole.from_dict(data)
        assert result.assigned_by is None

    def test_roundtrip_serialization(self, full_user_role: UserRole) -> None:
        """Should preserve data through to_dict/from_dict roundtrip."""
        data = full_user_role.to_dict()
        restored = UserRole.from_dict(data)

        assert restored.id == full_user_role.id
        assert restored.user_id == full_user_role.user_id
        assert restored.role_id == full_user_role.role_id
        assert restored.assigned_at == full_user_role.assigned_at
        assert restored.assigned_by == full_user_role.assigned_by


# =============================================================================
# Test validate Method
# =============================================================================


class TestUserRoleValidate:
    """Tests for UserRole.validate() method."""

    def test_valid_user_role(self, full_user_role: UserRole) -> None:
        """Should return True for valid user role."""
        assert full_user_role.validate() is True

    def test_valid_without_assigned_by(self, sample_user_role: UserRole) -> None:
        """Should return True when assigned_by is None."""
        assert sample_user_role.validate() is True

    def test_invalid_id_too_short(self) -> None:
        """Should return False if id is not UUID length."""
        user_role = UserRole(id="short", user_id="a" * 36, role_id="player")
        assert user_role.validate() is False

    def test_invalid_id_too_long(self) -> None:
        """Should return False if id is too long."""
        user_role = UserRole(id="a" * 50, user_id="a" * 36, role_id="player")
        assert user_role.validate() is False

    def test_invalid_user_id_too_short(self) -> None:
        """Should return False if user_id is not UUID length."""
        user_role = UserRole(user_id="short", role_id="player")
        assert user_role.validate() is False

    def test_invalid_user_id_empty(self) -> None:
        """Should return False if user_id is empty."""
        user_role = UserRole(user_id="", role_id="player")
        assert user_role.validate() is False

    def test_invalid_role_id_empty(self) -> None:
        """Should return False if role_id is empty."""
        user_role = UserRole(user_id="a" * 36, role_id="")
        assert user_role.validate() is False

    def test_invalid_role_id_too_long(self) -> None:
        """Should return False if role_id exceeds 50 characters."""
        user_role = UserRole(user_id="a" * 36, role_id="a" * 51)
        assert user_role.validate() is False

    def test_valid_role_id_max_length(self) -> None:
        """Should return True if role_id is exactly 50 characters."""
        user_role = UserRole(user_id="a" * 36, role_id="a" * 50)
        assert user_role.validate() is True

    def test_invalid_assigned_by_wrong_length(self) -> None:
        """Should return False if assigned_by is not UUID length."""
        user_role = UserRole(
            user_id="a" * 36, role_id="player", assigned_by="short"
        )
        assert user_role.validate() is False

    def test_valid_assigned_by_correct_length(self) -> None:
        """Should return True if assigned_by is UUID length."""
        user_role = UserRole(
            user_id="a" * 36, role_id="player", assigned_by="b" * 36
        )
        assert user_role.validate() is True


# =============================================================================
# Test Equality and Hashing
# =============================================================================


class TestUserRoleEquality:
    """Tests for UserRole.__eq__() method."""

    def test_equal_same_id(self) -> None:
        """Should be equal if same id."""
        id1 = "12345678-1234-1234-1234-123456789012"
        user_role1 = UserRole(id=id1, user_id="a" * 36, role_id="player")
        user_role2 = UserRole(id=id1, user_id="b" * 36, role_id="admin")
        assert user_role1 == user_role2

    def test_not_equal_different_id(self) -> None:
        """Should not be equal if different id."""
        user_role1 = UserRole(
            id="12345678-1234-1234-1234-123456789012",
            user_id="a" * 36,
            role_id="player",
        )
        user_role2 = UserRole(
            id="87654321-4321-4321-4321-210987654321",
            user_id="a" * 36,
            role_id="player",
        )
        assert user_role1 != user_role2

    def test_not_equal_to_non_user_role(self) -> None:
        """Should not be equal to non-UserRole objects."""
        user_role = UserRole(user_id="a" * 36, role_id="player")
        assert user_role != "not a user role"
        assert user_role != 123
        assert user_role != {"id": user_role.id}
        assert user_role != None  # noqa: E711


class TestUserRoleHashing:
    """Tests for UserRole.__hash__() method."""

    def test_hash_based_on_id(self) -> None:
        """Should hash based on id."""
        id1 = "12345678-1234-1234-1234-123456789012"
        user_role = UserRole(id=id1, user_id="a" * 36, role_id="player")
        assert hash(user_role) == hash(id1)

    def test_equal_user_roles_same_hash(self) -> None:
        """Equal UserRoles should have same hash."""
        id1 = "12345678-1234-1234-1234-123456789012"
        user_role1 = UserRole(id=id1, user_id="a" * 36, role_id="player")
        user_role2 = UserRole(id=id1, user_id="b" * 36, role_id="admin")
        assert hash(user_role1) == hash(user_role2)

    def test_can_be_used_in_set(self) -> None:
        """Should be usable in sets."""
        id1 = "12345678-1234-1234-1234-123456789012"
        id2 = "87654321-4321-4321-4321-210987654321"
        user_role1 = UserRole(id=id1, user_id="a" * 36, role_id="player")
        user_role2 = UserRole(id=id2, user_id="a" * 36, role_id="admin")
        user_role3 = UserRole(id=id1, user_id="b" * 36, role_id="admin")  # Same id as 1

        user_role_set = {user_role1, user_role2, user_role3}
        assert len(user_role_set) == 2  # user_role1 and user_role3 have same id

    def test_can_be_used_as_dict_key(self) -> None:
        """Should be usable as dictionary key."""
        user_role = UserRole(user_id="a" * 36, role_id="player")
        d = {user_role: "test_value"}
        assert d[user_role] == "test_value"


# =============================================================================
# Test Use Cases
# =============================================================================


class TestUserRoleUseCases:
    """Tests for common UserRole use cases."""

    def test_system_assigned_role(self) -> None:
        """System-assigned roles have no assigned_by."""
        user_role = UserRole(
            user_id="a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            role_id="player",
        )
        assert user_role.assigned_by is None
        assert user_role.validate() is True

    def test_admin_assigned_role(self) -> None:
        """Admin-assigned roles have assigned_by set."""
        admin_id = "00000000-0000-0000-0000-000000000001"
        user_role = UserRole(
            user_id="a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            role_id="developer",
            assigned_by=admin_id,
        )
        assert user_role.assigned_by == admin_id
        assert user_role.validate() is True

    def test_multiple_roles_for_user(self) -> None:
        """User can have multiple role assignments."""
        user_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"
        player_role = UserRole(user_id=user_id, role_id="player")
        tester_role = UserRole(user_id=user_id, role_id="tester")

        # Different IDs mean they are different assignments
        assert player_role != tester_role
        assert player_role.user_id == tester_role.user_id

    def test_role_assignment_tracking(self) -> None:
        """Should track when and by whom role was assigned."""
        assigned_time = datetime(2025, 12, 26, 15, 0, 0, tzinfo=timezone.utc)
        admin_id = "00000000-0000-0000-0000-000000000001"

        user_role = UserRole(
            user_id="a1b2c3d4-e5f6-7890-abcd-ef1234567890",
            role_id="admin",
            assigned_at=assigned_time,
            assigned_by=admin_id,
        )

        assert user_role.assigned_at == assigned_time
        assert user_role.assigned_by == admin_id

    def test_predefined_role_ids(self) -> None:
        """Should work with predefined role IDs."""
        user_id = "a1b2c3d4-e5f6-7890-abcd-ef1234567890"

        # Common predefined roles
        role_ids = ["player", "admin", "developer", "guardian", "tester"]

        for role_id in role_ids:
            user_role = UserRole(user_id=user_id, role_id=role_id)
            assert user_role.validate() is True
            assert user_role.role_id == role_id

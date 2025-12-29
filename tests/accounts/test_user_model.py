"""Unit tests for the User model.

This module tests the User dataclass for the accounts system.
"""

import json
import uuid
from datetime import datetime, timezone

from kaiju_guardians.accounts.models.user import User, _utcnow


class TestUtcNowHelper:
    """Tests for the _utcnow helper function."""

    def test_utcnow_returns_datetime(self):
        """Verify _utcnow returns a datetime object."""
        result = _utcnow()
        assert isinstance(result, datetime)

    def test_utcnow_is_timezone_aware(self):
        """Verify _utcnow returns timezone-aware datetime."""
        result = _utcnow()
        assert result.tzinfo is not None
        assert result.tzinfo == timezone.utc

    def test_utcnow_is_approximately_now(self):
        """Verify _utcnow returns current time."""
        before = datetime.now(timezone.utc)
        result = _utcnow()
        after = datetime.now(timezone.utc)
        assert before <= result <= after


class TestUserCreation:
    """Tests for User creation and initialization."""

    def test_create_minimal_user(self):
        """Test creating a user with default values."""
        user = User()
        assert len(user.id) == 36  # UUID format
        assert user.username == ""
        assert user.level == 1
        assert user.last_login is None
        assert isinstance(user.created_at, datetime)
        assert isinstance(user.updated_at, datetime)
        assert user.pin_hash is None
        assert user.pin_salt is None
        assert user.profile_data == {}
        assert user.is_guest is False
        assert user.is_active is True
        assert user.is_developer is False
        assert user.session_count == 0
        assert user.total_playtime_seconds == 0.0

    def test_create_full_user(self):
        """Test creating a user with all fields specified."""
        user_id = str(uuid.uuid4())
        created_time = datetime(2025, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        updated_time = datetime(2025, 6, 15, 10, 30, 0, tzinfo=timezone.utc)
        last_login = datetime(2025, 6, 15, 10, 0, 0, tzinfo=timezone.utc)

        user = User(
            id=user_id,
            username="kaiju_master",
            level=50,
            last_login=last_login,
            created_at=created_time,
            updated_at=updated_time,
            pin_hash="hashed_pin_value",
            pin_salt="random_salt",
            profile_data={"avatar": "godzilla", "theme": "dark"},
            is_guest=False,
            is_active=True,
            is_developer=True,
            session_count=100,
            total_playtime_seconds=36000.5,
        )

        assert user.id == user_id
        assert user.username == "kaiju_master"
        assert user.level == 50
        assert user.last_login == last_login
        assert user.created_at == created_time
        assert user.updated_at == updated_time
        assert user.pin_hash == "hashed_pin_value"
        assert user.pin_salt == "random_salt"
        assert user.profile_data == {"avatar": "godzilla", "theme": "dark"}
        assert user.is_guest is False
        assert user.is_active is True
        assert user.is_developer is True
        assert user.session_count == 100
        assert user.total_playtime_seconds == 36000.5

    def test_default_id_is_unique(self):
        """Test that default IDs are unique for each user."""
        user1 = User()
        user2 = User()
        assert user1.id != user2.id

    def test_default_id_is_valid_uuid(self):
        """Test that default ID is a valid UUID."""
        user = User()
        # Should not raise
        uuid.UUID(user.id)

    def test_default_profile_data_is_separate_instance(self):
        """Test that each user gets separate profile_data dict."""
        user1 = User()
        user2 = User()
        user1.profile_data["key"] = "value"
        assert "key" not in user2.profile_data

    def test_created_at_and_updated_at_defaults(self):
        """Test that created_at and updated_at default to current time."""
        before = datetime.now(timezone.utc)
        user = User()
        after = datetime.now(timezone.utc)
        # Allow for timezone-naive comparison
        assert user.created_at.replace(tzinfo=None) >= before.replace(tzinfo=None)
        assert user.updated_at.replace(tzinfo=None) <= after.replace(tzinfo=None)


class TestUserToDict:
    """Tests for the to_dict method."""

    def test_to_dict_contains_all_fields(self):
        """Test to_dict includes all user fields."""
        user_id = str(uuid.uuid4())
        created_time = datetime(2025, 6, 15, 10, 30, 0, tzinfo=timezone.utc)
        updated_time = datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc)
        last_login = datetime(2025, 6, 15, 11, 0, 0, tzinfo=timezone.utc)

        user = User(
            id=user_id,
            username="test_user",
            level=25,
            last_login=last_login,
            created_at=created_time,
            updated_at=updated_time,
            pin_hash="hash123",
            pin_salt="salt456",
            profile_data={"name": "Test"},
            is_guest=True,
            is_active=False,
            is_developer=True,
            session_count=5,
            total_playtime_seconds=1800.0,
        )

        data = user.to_dict()

        assert data["id"] == user_id
        assert data["username"] == "test_user"
        assert data["level"] == 25
        assert data["last_login"] == "2025-06-15T11:00:00+00:00"
        assert data["created_at"] == "2025-06-15T10:30:00+00:00"
        assert data["updated_at"] == "2025-06-15T12:00:00+00:00"
        assert data["pin_hash"] == "hash123"
        assert data["pin_salt"] == "salt456"
        assert data["profile_data"] == {"name": "Test"}
        assert data["is_guest"] is True
        assert data["is_active"] is False
        assert data["is_developer"] is True
        assert data["session_count"] == 5
        assert data["total_playtime_seconds"] == 1800.0

    def test_to_dict_handles_none_last_login(self):
        """Test to_dict with None last_login."""
        user = User(username="no_login")
        data = user.to_dict()
        assert data["last_login"] is None

    def test_to_dict_datetime_is_iso_format(self):
        """Test that datetime fields are serialized as ISO format strings."""
        user = User()
        data = user.to_dict()
        # Should be valid ISO format strings
        datetime.fromisoformat(data["created_at"])
        datetime.fromisoformat(data["updated_at"])

    def test_to_dict_is_json_serializable(self):
        """Test that to_dict output is JSON serializable."""
        user = User(
            username="json_test",
            profile_data={"nested": {"key": "value"}},
        )
        data = user.to_dict()
        # Should not raise
        json_str = json.dumps(data)
        assert isinstance(json_str, str)


class TestUserFromDict:
    """Tests for the from_dict classmethod."""

    def test_from_dict_with_all_fields(self):
        """Test creating a User from a complete dictionary."""
        user_id = str(uuid.uuid4())
        data = {
            "id": user_id,
            "username": "from_dict_user",
            "level": 30,
            "last_login": "2025-03-20T08:00:00+00:00",
            "created_at": "2025-01-01T00:00:00+00:00",
            "updated_at": "2025-03-20T08:00:00+00:00",
            "pin_hash": "hashed_value",
            "pin_salt": "salt_value",
            "profile_data": {"theme": "light"},
            "is_guest": False,
            "is_active": True,
            "is_developer": True,
            "session_count": 50,
            "total_playtime_seconds": 7200.5,
        }

        user = User.from_dict(data)

        assert user.id == user_id
        assert user.username == "from_dict_user"
        assert user.level == 30
        assert user.last_login == datetime(2025, 3, 20, 8, 0, 0, tzinfo=timezone.utc)
        assert user.created_at == datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc)
        assert user.updated_at == datetime(2025, 3, 20, 8, 0, 0, tzinfo=timezone.utc)
        assert user.pin_hash == "hashed_value"
        assert user.pin_salt == "salt_value"
        assert user.profile_data == {"theme": "light"}
        assert user.is_guest is False
        assert user.is_active is True
        assert user.is_developer is True
        assert user.session_count == 50
        assert user.total_playtime_seconds == 7200.5

    def test_from_dict_with_minimal_fields(self):
        """Test creating a User with only some fields."""
        data = {"username": "minimal_user"}
        user = User.from_dict(data)

        assert len(user.id) == 36  # Generated UUID
        assert user.username == "minimal_user"
        assert user.level == 1
        assert user.last_login is None
        assert user.is_guest is False
        assert user.is_active is True
        assert user.is_developer is False

    def test_from_dict_handles_missing_optional_fields(self):
        """Test that from_dict handles missing optional fields gracefully."""
        data = {"id": str(uuid.uuid4())}
        user = User.from_dict(data)

        assert user.username == ""
        assert user.level == 1
        assert user.last_login is None
        assert user.pin_hash is None
        assert user.pin_salt is None
        assert user.profile_data == {}
        assert user.is_guest is False
        assert user.is_active is True
        assert user.is_developer is False
        assert user.session_count == 0
        assert user.total_playtime_seconds == 0.0

    def test_from_dict_with_naive_datetime(self):
        """Test from_dict with timezone-naive datetime strings."""
        data = {
            "username": "naive_test",
            "created_at": "2025-01-01T12:00:00",
            "updated_at": "2025-01-01T12:00:00",
        }
        user = User.from_dict(data)
        assert user.created_at == datetime(2025, 1, 1, 12, 0, 0)

    def test_from_dict_roundtrip(self):
        """Test that to_dict and from_dict are inverse operations."""
        original = User(
            id=str(uuid.uuid4()),
            username="roundtrip_user",
            level=42,
            last_login=datetime(2025, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
            created_at=datetime(2025, 1, 1, 0, 0, 0, tzinfo=timezone.utc),
            updated_at=datetime(2025, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
            pin_hash="hash123",
            pin_salt="salt456",
            profile_data={"key": "value"},
            is_guest=True,
            is_active=False,
            is_developer=True,
            session_count=10,
            total_playtime_seconds=3600.0,
        )

        data = original.to_dict()
        restored = User.from_dict(data)

        assert restored.id == original.id
        assert restored.username == original.username
        assert restored.level == original.level
        assert restored.last_login == original.last_login
        assert restored.created_at == original.created_at
        assert restored.updated_at == original.updated_at
        assert restored.pin_hash == original.pin_hash
        assert restored.pin_salt == original.pin_salt
        assert restored.profile_data == original.profile_data
        assert restored.is_guest == original.is_guest
        assert restored.is_active == original.is_active
        assert restored.is_developer == original.is_developer
        assert restored.session_count == original.session_count
        assert restored.total_playtime_seconds == original.total_playtime_seconds


class TestUserValidate:
    """Tests for the validate method."""

    def test_validate_valid_user(self):
        """Test validation passes for a valid user."""
        user = User(username="valid_user", level=50)
        assert user.validate() is True

    def test_validate_valid_user_at_boundaries(self):
        """Test validation at boundary values."""
        user_min = User(username="abc", level=1)  # Minimum valid
        user_max = User(username="a" * 32, level=999)  # Maximum valid
        assert user_min.validate() is True
        assert user_max.validate() is True

    def test_validate_fails_invalid_id_length(self):
        """Test validation fails for invalid UUID length."""
        user = User(id="invalid-id", username="test_user")
        assert user.validate() is False

    def test_validate_fails_username_too_short(self):
        """Test validation fails for username less than 3 chars."""
        user = User(username="ab")
        assert user.validate() is False

    def test_validate_fails_username_too_long(self):
        """Test validation fails for username more than 32 chars."""
        user = User(username="a" * 33)
        assert user.validate() is False

    def test_validate_fails_empty_username(self):
        """Test validation fails for empty username."""
        user = User(username="")
        assert user.validate() is False

    def test_validate_fails_level_too_low(self):
        """Test validation fails for level less than 1."""
        user = User(username="test_user", level=0)
        assert user.validate() is False

    def test_validate_fails_level_too_high(self):
        """Test validation fails for level greater than 999."""
        user = User(username="test_user", level=1000)
        assert user.validate() is False

    def test_validate_fails_negative_session_count(self):
        """Test validation fails for negative session count."""
        user = User(username="test_user", session_count=-1)
        assert user.validate() is False

    def test_validate_fails_negative_playtime(self):
        """Test validation fails for negative playtime."""
        user = User(username="test_user", total_playtime_seconds=-0.1)
        assert user.validate() is False


class TestUserEquality:
    """Tests for User equality and hashing."""

    def test_equal_users_same_id(self):
        """Test that users with same ID are equal."""
        user_id = str(uuid.uuid4())
        user1 = User(id=user_id, username="user1", level=10)
        user2 = User(id=user_id, username="user2", level=20)
        assert user1 == user2

    def test_unequal_users_different_id(self):
        """Test that users with different IDs are not equal."""
        user1 = User(username="user1")
        user2 = User(username="user1")  # Same username, different ID
        assert user1 != user2

    def test_not_equal_to_non_user(self):
        """Test that User is not equal to non-User objects."""
        user = User(username="test_user")
        assert user != "test_user"
        assert user != {"username": "test_user"}
        assert user != None  # noqa: E711
        assert user != 123

    def test_hash_same_for_equal_users(self):
        """Test that equal users have same hash."""
        user_id = str(uuid.uuid4())
        user1 = User(id=user_id, username="user1")
        user2 = User(id=user_id, username="user2")
        assert hash(user1) == hash(user2)

    def test_hash_different_for_unequal_users(self):
        """Test that unequal users have different hashes (usually)."""
        user1 = User(username="user1")
        user2 = User(username="user2")
        # Not guaranteed but highly likely
        assert hash(user1) != hash(user2)

    def test_users_can_be_used_in_set(self):
        """Test that users can be used in sets."""
        user_id = str(uuid.uuid4())
        user1 = User(id=user_id, username="user1")
        user2 = User(id=user_id, username="user2")  # Same ID as user1
        user3 = User(username="user3")  # Different ID

        users = {user1, user2, user3}
        # user1 and user2 are equal, so set should have 2 items
        assert len(users) == 2

    def test_users_can_be_used_as_dict_keys(self):
        """Test that users can be used as dictionary keys."""
        user = User(username="test_user")
        lookup = {user: "test value"}
        same_user = User(id=user.id, username="different_name")
        assert lookup[same_user] == "test value"


class TestUserFieldBehavior:
    """Tests for specific field behaviors."""

    def test_profile_data_is_mutable(self):
        """Test that profile_data can be modified."""
        user = User(username="test_user")
        user.profile_data["new_key"] = "new_value"
        assert user.profile_data["new_key"] == "new_value"

    def test_profile_data_serialization(self):
        """Test complex profile_data serialization."""
        user = User(
            username="complex_user",
            profile_data={
                "settings": {
                    "volume": 0.8,
                    "fullscreen": True,
                },
                "achievements_displayed": [1, 2, 3],
            },
        )
        data = user.to_dict()
        restored = User.from_dict(data)
        assert restored.profile_data == user.profile_data

    def test_guest_user_creation(self):
        """Test creating a guest user."""
        guest = User(
            username="Guest_12345",
            is_guest=True,
            is_active=True,
        )
        assert guest.is_guest is True
        assert guest.validate() is True

    def test_developer_user_creation(self):
        """Test creating a developer user."""
        dev = User(
            username="dev_user",
            is_developer=True,
            is_active=True,
        )
        assert dev.is_developer is True
        assert dev.validate() is True

    def test_inactive_user(self):
        """Test creating an inactive user."""
        inactive = User(username="inactive_user", is_active=False)
        assert inactive.is_active is False
        assert inactive.validate() is True

    def test_playtime_tracking(self):
        """Test playtime statistics."""
        user = User(
            username="gamer",
            session_count=100,
            total_playtime_seconds=360000.5,  # 100 hours
        )
        assert user.session_count == 100
        assert user.total_playtime_seconds == 360000.5
        assert user.validate() is True

    def test_pin_fields(self):
        """Test PIN hash and salt fields."""
        user = User(
            username="pin_user",
            pin_hash="sha256_hash_value",
            pin_salt="random_salt_bytes",
        )
        assert user.pin_hash == "sha256_hash_value"
        assert user.pin_salt == "random_salt_bytes"
        assert user.validate() is True

    def test_pin_fields_none_by_default(self):
        """Test that PIN fields are None by default."""
        user = User(username="no_pin_user")
        assert user.pin_hash is None
        assert user.pin_salt is None


class TestUserUseCases:
    """Tests for common user use cases."""

    def test_new_player_creation(self):
        """Test creating a new player account."""
        player = User(
            username="new_player",
            level=1,
            is_guest=False,
            is_active=True,
            is_developer=False,
        )
        assert player.validate() is True
        assert player.level == 1
        assert player.session_count == 0
        assert player.total_playtime_seconds == 0.0

    def test_returning_player(self):
        """Test a returning player with history."""
        player = User(
            username="veteran",
            level=75,
            session_count=250,
            total_playtime_seconds=900000.0,  # 250 hours
            last_login=datetime(2025, 6, 1, 12, 0, 0, tzinfo=timezone.utc),
            profile_data={
                "favorite_kaiju": "Mothra",
                "badges": ["first_win", "hundred_games"],
            },
        )
        assert player.validate() is True
        assert player.last_login is not None

    def test_admin_user(self):
        """Test admin user configuration."""
        admin = User(
            username="admin_user",
            is_developer=True,
            is_active=True,
            profile_data={"role": "system_admin"},
        )
        assert admin.is_developer is True
        assert admin.validate() is True

    def test_guest_to_registered_conversion(self):
        """Test converting guest to registered user."""
        guest = User(
            username="Guest_temp",
            is_guest=True,
        )

        # Simulate conversion
        guest.username = "registered_user"
        guest.is_guest = False
        guest.pin_hash = "new_pin_hash"
        guest.pin_salt = "new_salt"

        assert guest.is_guest is False
        assert guest.pin_hash is not None
        assert guest.validate() is True
